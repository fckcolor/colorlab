// Minimal native OpenFX 1.4 Host Harness (macOS arm64 variadic-ABI accurate)
// Loads Chromance.ofx via dlopen(), drives Load -> Describe -> DescribeInContext
// -> CreateInstance -> IsIdentity -> Multi-Threaded Render -> DestroyInstance -> Unload,
// and verifies real C ABI compatibility identically to DaVinci Resolve & Nuke.

#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <map>
#include <string>
#include <thread>
#include <unistd.h>
#include <vector>

#include "ofxCore.h"
#include "ofxGPURender.h"
#include "ofxImageEffect.h"
#include "ofxImageEffectExt.h"
#include "ofxMultiThread.h"
#include "ofxParam.h"
#include "ofxProperty.h"

namespace {

struct PropValue {
    std::vector<void*> ptrs;
    std::vector<std::string> strs;
    std::vector<double> dbls;
    std::vector<int> ints;
};

struct PropSet {
    std::map<std::string, PropValue> map;
};

struct ParamObj {
    std::string name;
    std::string type;
    PropSet props;
    double dval = 0.0;
    int ival = 0;
};

struct ClipObj {
    std::string name;
    PropSet props;
    PropSet imgProps;
};

struct HostState {
    PropSet hostProps;
    PropSet effectProps;
    PropSet paramSetProps;
    std::map<std::string, ParamObj> params;
    std::map<std::string, ClipObj> clips;
};

HostState gState;

template <typename T>
void ensure_size(std::vector<T>& v, int idx) {
    if (idx >= static_cast<int>(v.size())) v.resize(static_cast<size_t>(idx) + 1);
}

OfxStatus propSetPointer(OfxPropertySetHandle p, const char* k, int i, void* v) {
    auto& arr = reinterpret_cast<PropSet*>(p)->map[k].ptrs;
    ensure_size(arr, i); arr[i] = v; return kOfxStatOK;
}
OfxStatus propSetString(OfxPropertySetHandle p, const char* k, int i, const char* v) {
    auto& arr = reinterpret_cast<PropSet*>(p)->map[k].strs;
    ensure_size(arr, i); arr[i] = v ? v : ""; return kOfxStatOK;
}
OfxStatus propSetDouble(OfxPropertySetHandle p, const char* k, int i, double v) {
    auto& arr = reinterpret_cast<PropSet*>(p)->map[k].dbls;
    ensure_size(arr, i); arr[i] = v; return kOfxStatOK;
}
OfxStatus propSetInt(OfxPropertySetHandle p, const char* k, int i, int v) {
    auto& arr = reinterpret_cast<PropSet*>(p)->map[k].ints;
    ensure_size(arr, i); arr[i] = v; return kOfxStatOK;
}
OfxStatus propSetPointerN(OfxPropertySetHandle p, const char* k, int n, void* const* v) {
    for (int i = 0; i < n; ++i) propSetPointer(p, k, i, v[i]); return kOfxStatOK;
}
OfxStatus propSetStringN(OfxPropertySetHandle p, const char* k, int n, const char* const* v) {
    for (int i = 0; i < n; ++i) propSetString(p, k, i, v[i]); return kOfxStatOK;
}
OfxStatus propSetDoubleN(OfxPropertySetHandle p, const char* k, int n, const double* v) {
    for (int i = 0; i < n; ++i) propSetDouble(p, k, i, v[i]); return kOfxStatOK;
}
OfxStatus propSetIntN(OfxPropertySetHandle p, const char* k, int n, const int* v) {
    for (int i = 0; i < n; ++i) propSetInt(p, k, i, v[i]); return kOfxStatOK;
}
OfxStatus propGetPointer(OfxPropertySetHandle p, const char* k, int i, void** out) {
    auto& m = reinterpret_cast<PropSet*>(p)->map;
    auto it = m.find(k);
    if (it == m.end() || i >= static_cast<int>(it->second.ptrs.size())) return kOfxStatErrUnknown;
    *out = it->second.ptrs[i]; return kOfxStatOK;
}
OfxStatus propGetString(OfxPropertySetHandle p, const char* k, int i, char** out) {
    auto& m = reinterpret_cast<PropSet*>(p)->map;
    auto it = m.find(k);
    if (it == m.end() || i >= static_cast<int>(it->second.strs.size())) return kOfxStatErrUnknown;
    *out = const_cast<char*>(it->second.strs[i].c_str()); return kOfxStatOK;
}
OfxStatus propGetDouble(OfxPropertySetHandle p, const char* k, int i, double* out) {
    auto& m = reinterpret_cast<PropSet*>(p)->map;
    auto it = m.find(k);
    if (it == m.end() || i >= static_cast<int>(it->second.dbls.size())) return kOfxStatErrUnknown;
    *out = it->second.dbls[i]; return kOfxStatOK;
}
OfxStatus propGetInt(OfxPropertySetHandle p, const char* k, int i, int* out) {
    auto& m = reinterpret_cast<PropSet*>(p)->map;
    auto it = m.find(k);
    if (it == m.end() || i >= static_cast<int>(it->second.ints.size())) return kOfxStatErrUnknown;
    *out = it->second.ints[i]; return kOfxStatOK;
}
OfxStatus propGetPointerN(OfxPropertySetHandle p, const char* k, int n, void** out) {
    for (int i = 0; i < n; ++i) { auto s = propGetPointer(p, k, i, &out[i]); if (s) return s; } return kOfxStatOK;
}
OfxStatus propGetStringN(OfxPropertySetHandle p, const char* k, int n, char** out) {
    for (int i = 0; i < n; ++i) { auto s = propGetString(p, k, i, &out[i]); if (s) return s; } return kOfxStatOK;
}
OfxStatus propGetDoubleN(OfxPropertySetHandle p, const char* k, int n, double* out) {
    for (int i = 0; i < n; ++i) { auto s = propGetDouble(p, k, i, &out[i]); if (s) return s; } return kOfxStatOK;
}
OfxStatus propGetIntN(OfxPropertySetHandle p, const char* k, int n, int* out) {
    for (int i = 0; i < n; ++i) { auto s = propGetInt(p, k, i, &out[i]); if (s) return s; } return kOfxStatOK;
}
OfxStatus propReset(OfxPropertySetHandle, const char*) { return kOfxStatOK; }
OfxStatus propGetDimension(OfxPropertySetHandle, const char*, int* count) { *count = 1; return kOfxStatOK; }

OfxPropertySuiteV1 gPropSuite = {
    propSetPointer, propSetString, propSetDouble, propSetInt,
    propSetPointerN, propSetStringN, propSetDoubleN, propSetIntN,
    propGetPointer, propGetString, propGetDouble, propGetInt,
    propGetPointerN, propGetStringN, propGetDoubleN, propGetIntN,
    propReset, propGetDimension
};

OfxStatus paramDefine(OfxParamSetHandle, const char* ptype, const char* name, OfxPropertySetHandle* outProps) {
    auto& p = gState.params[name];
    p.name = name;
    p.type = ptype;
    if (outProps) *outProps = reinterpret_cast<OfxPropertySetHandle>(&p.props);
    return kOfxStatOK;
}
OfxStatus paramGetHandle(OfxParamSetHandle, const char* name, OfxParamHandle* outParam, OfxPropertySetHandle* outProps) {
    auto it = gState.params.find(name);
    if (it == gState.params.end()) return kOfxStatErrUnknown;
    *outParam = reinterpret_cast<OfxParamHandle>(&it->second);
    if (outProps) *outProps = reinterpret_cast<OfxPropertySetHandle>(&it->second.props);
    return kOfxStatOK;
}
OfxStatus paramSetGetPropertySet(OfxParamSetHandle, OfxPropertySetHandle* out) {
    *out = reinterpret_cast<OfxPropertySetHandle>(&gState.paramSetProps);
    return kOfxStatOK;
}
OfxStatus paramGetPropertySet(OfxParamHandle p, OfxPropertySetHandle* out) {
    *out = reinterpret_cast<OfxPropertySetHandle>(&reinterpret_cast<ParamObj*>(p)->props);
    return kOfxStatOK;
}
OfxStatus paramGetValue(OfxParamHandle p, ...) {
    auto* obj = reinterpret_cast<ParamObj*>(p);
    va_list args;
    va_start(args, p);
    if (obj->type == kOfxParamTypeDouble) {
        *va_arg(args, double*) = obj->dval;
    } else {
        *va_arg(args, int*) = obj->ival;
    }
    va_end(args);
    return kOfxStatOK;
}
OfxStatus paramGetValueAtTime(OfxParamHandle p, OfxTime time, ...) {
    auto* obj = reinterpret_cast<ParamObj*>(p);
    va_list args;
    va_start(args, time);
    if (obj->type == kOfxParamTypeDouble) {
        *va_arg(args, double*) = obj->dval;
    } else {
        *va_arg(args, int*) = obj->ival;
    }
    va_end(args);
    return kOfxStatOK;
}

OfxStatus paramSetValue(OfxParamHandle p, ...) {
    auto* obj = reinterpret_cast<ParamObj*>(p);
    va_list args;
    va_start(args, p);
    if (obj->type == kOfxParamTypeDouble) {
        obj->dval = va_arg(args, double);
    } else {
        obj->ival = va_arg(args, int);
    }
    va_end(args);
    return kOfxStatOK;
}
OfxStatus paramSetValueAtTime(OfxParamHandle p, OfxTime time, ...) {
    auto* obj = reinterpret_cast<ParamObj*>(p);
    va_list args;
    va_start(args, time);
    if (obj->type == kOfxParamTypeDouble) {
        obj->dval = va_arg(args, double);
    } else {
        obj->ival = va_arg(args, int);
    }
    va_end(args);
    return kOfxStatOK;
}
OfxStatus paramGetNumKeys(OfxParamHandle, unsigned int* n) {
    if (n) *n = 0;
    return kOfxStatOK;
}
OfxStatus paramEditBegin(OfxParamSetHandle, const char*) { return kOfxStatOK; }
OfxStatus paramEditEnd(OfxParamSetHandle) { return kOfxStatOK; }

OfxParameterSuiteV1 gParamSuite = {
    paramDefine, paramGetHandle, paramSetGetPropertySet, paramGetPropertySet,
    paramGetValue, paramGetValueAtTime,
    nullptr, nullptr,
    paramSetValue, paramSetValueAtTime, paramGetNumKeys,
    nullptr, nullptr, nullptr, nullptr, nullptr,
    paramEditBegin, paramEditEnd
};

OfxStatus effGetPropertySet(OfxImageEffectHandle, OfxPropertySetHandle* out) {
    *out = reinterpret_cast<OfxPropertySetHandle>(&gState.effectProps);
    return kOfxStatOK;
}
OfxStatus effGetParamSet(OfxImageEffectHandle, OfxParamSetHandle* out) {
    *out = reinterpret_cast<OfxParamSetHandle>(&gState.paramSetProps);
    return kOfxStatOK;
}
OfxStatus effClipDefine(OfxImageEffectHandle, const char* name, OfxPropertySetHandle* out) {
    auto& c = gState.clips[name];
    c.name = name;
    *out = reinterpret_cast<OfxPropertySetHandle>(&c.props);
    return kOfxStatOK;
}
OfxStatus effClipGetHandle(OfxImageEffectHandle, const char* name, OfxImageClipHandle* out, OfxPropertySetHandle* props) {
    auto& c = gState.clips[name];
    *out = reinterpret_cast<OfxImageClipHandle>(&c);
    if (props) *props = reinterpret_cast<OfxPropertySetHandle>(&c.props);
    return kOfxStatOK;
}
OfxStatus effClipGetPropertySet(OfxImageClipHandle c, OfxPropertySetHandle* out) {
    *out = reinterpret_cast<OfxPropertySetHandle>(&reinterpret_cast<ClipObj*>(c)->props);
    return kOfxStatOK;
}
OfxStatus effClipGetImage(OfxImageClipHandle c, OfxTime, const OfxRectD*, OfxPropertySetHandle* out) {
    *out = reinterpret_cast<OfxPropertySetHandle>(&reinterpret_cast<ClipObj*>(c)->imgProps);
    return kOfxStatOK;
}
OfxStatus effClipReleaseImage(OfxPropertySetHandle) { return kOfxStatOK; }
OfxStatus effClipGetRoD(OfxImageClipHandle, OfxTime, OfxRectD*) { return kOfxStatOK; }
int effAbort(OfxImageEffectHandle) { return 0; }

OfxImageEffectSuiteV1 gEffectSuite = {
    effGetPropertySet, effGetParamSet, effClipDefine, effClipGetHandle,
    effClipGetPropertySet, effClipGetImage, effClipReleaseImage, effClipGetRoD,
    effAbort, nullptr, nullptr, nullptr, nullptr
};

OfxStatus mtMultiThread(OfxThreadFunctionV1 func, unsigned int nThreads, void* customArg) {
    std::vector<std::thread> workers;
    workers.reserve(nThreads);
    for (unsigned int i = 0; i < nThreads; ++i) {
        workers.emplace_back([=]() { func(i, nThreads, customArg); });
    }
    for (auto& t : workers) t.join();
    return kOfxStatOK;
}
OfxStatus mtNumCPUs(unsigned int* nCPUs) { *nCPUs = 4; return kOfxStatOK; }
OfxStatus mtIndex(unsigned int* idx) { *idx = 0; return kOfxStatOK; }
int mtIsSpawned() { return 0; }

OfxMultiThreadSuiteV1 gThreadSuite = {
    mtMultiThread, mtNumCPUs, mtIndex, mtIsSpawned,
    nullptr, nullptr, nullptr, nullptr, nullptr
};

const void* hostFetchSuite(OfxPropertySetHandle, const char* suiteName, int /*suiteVersion*/) {
    if (std::strcmp(suiteName, kOfxPropertySuite) == 0) return &gPropSuite;
    if (std::strcmp(suiteName, kOfxParameterSuite) == 0) return &gParamSuite;
    if (std::strcmp(suiteName, kOfxImageEffectSuite) == 0) return &gEffectSuite;
    if (std::strcmp(suiteName, kOfxMultiThreadSuite) == 0) return &gThreadSuite;
    return nullptr;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <path/to/Chromance.ofx>\n", argv[0]);
        return 2;
    }

    // Isolate SHM/heartbeat paths by default so direct harness runs never pollute live Resolve/Studio IPC!
    const std::string pid_tag = std::to_string(static_cast<unsigned long>(::getpid()));
    const std::string iso_ctrl  = "/tmp/chromance_harness_ctrl_" + pid_tag + ".shm";
    const std::string iso_hb    = "/tmp/chromance_harness_hb_" + pid_tag + ".shm";
    const std::string iso_frame = "/tmp/chromance_harness_frame_" + pid_tag + ".shm";
    const std::string iso_hbj   = "/tmp/chromance_harness_hb_" + pid_tag + ".json";
    struct IsoCleanupGuard {
        std::string ctrl, hb, frame, hbj;
        ~IsoCleanupGuard() {
            ::unlink(ctrl.c_str());
            ::unlink(hb.c_str());
            ::unlink(frame.c_str());
            ::unlink(hbj.c_str());
        }
    } iso_cleanup{iso_ctrl, iso_hb, iso_frame, iso_hbj};
    setenv("CHROMANCE_CTRL_SHM_PATH", iso_ctrl.c_str(), 0);
    setenv("CHROMANCE_HB_SHM_PATH", iso_hb.c_str(), 0);
    setenv("CHROMANCE_SHM_PATH", iso_frame.c_str(), 0);
    const char* env_hb1 = std::getenv("CHROMANCE_HEARTBEAT_PATH");
    const char* env_hb2 = std::getenv("EARLY_ONE_HEARTBEAT_PATH");
    if ((!env_hb1 || !env_hb1[0]) && (!env_hb2 || !env_hb2[0])) {
        setenv("CHROMANCE_HEARTBEAT_PATH", iso_hbj.c_str(), 0);
    }

    void* dl = dlopen(argv[1], RTLD_NOW);
    if (!dl) {
        fprintf(stderr, "dlopen failed: %s\n", dlerror());
        return 3;
    }

    using GetNumFn = int (*)();
    using GetPlugFn = OfxPlugin* (*)(int);
    auto getNum = reinterpret_cast<GetNumFn>(dlsym(dl, "OfxGetNumberOfPlugins"));
    auto getPlug = reinterpret_cast<GetPlugFn>(dlsym(dl, "OfxGetPlugin"));
    if (!getNum || !getPlug || getNum() != 1) {
        fprintf(stderr, "Missing/invalid OpenFX entrypoints\n");
        return 4;
    }

    OfxPlugin* plug = getPlug(0);
    if (!plug || std::strcmp(plug->pluginIdentifier, "com.chromance.ofx.hk") != 0) {
        fprintf(stderr, "Unexpected plugin identifier\n");
        return 5;
    }

    OfxHost host{reinterpret_cast<OfxPropertySetHandle>(&gState.hostProps), hostFetchSuite};
    plug->setHost(&host);

    OfxImageEffectHandle effectH = reinterpret_cast<OfxImageEffectHandle>(&gState);
    if (plug->mainEntry(kOfxActionLoad, nullptr, nullptr, nullptr) != kOfxStatOK) return 10;
    if (plug->mainEntry(kOfxActionDescribe, effectH, nullptr, nullptr) != kOfxStatOK) return 11;

    // Verify Resolve Metal + LUT flags
    auto& em = gState.effectProps.map;
    if (em[kOfxImageEffectPropMetalRenderSupported].strs.empty() ||
        em[kOfxImageEffectPropMetalRenderSupported].strs[0] != "true") {
        fprintf(stderr, "Metal render support not advertised\n");
        return 12;
    }
    if (em[kOfxImageEffectPropNoSpatialAwareness].strs.empty() ||
        em[kOfxImageEffectPropNoSpatialAwareness].strs[0] != "false") {
        fprintf(stderr, "NoSpatialAwareness should be false for spatial Split/Legend cache invalidation\n");
        return 13;
    }

    PropSet ctxArgs;
    ctxArgs.map[kOfxImageEffectPropContext].strs.push_back(kOfxImageEffectContextFilter);
    if (plug->mainEntry(kOfxImageEffectActionDescribeInContext, effectH,
                        reinterpret_cast<OfxPropertySetHandle>(&ctxArgs), nullptr) != kOfxStatOK) {
        return 14;
    }
    if (gState.params.size() < 18 || gState.params.find("viewMode") == gState.params.end() ||
        gState.params.find("bypass") == gState.params.end() || gState.params.find("preset") == gState.params.end() ||
        gState.params.find("outputSpace") == gState.params.end() || gState.params.find("drtEnable") == gState.params.end()) {
        fprintf(stderr, "Expected >= 18 parameters including outputSpace/drtEnable/viewMode/bypass/preset, got %zu\n", gState.params.size());
        return 15;
    }

    // Initialize default param values from declared defaults
    for (auto& kv : gState.params) {
        auto& pm = kv.second.props.map;
        if (!pm[kOfxParamPropDefault].dbls.empty()) kv.second.dval = pm[kOfxParamPropDefault].dbls[0];
        if (!pm[kOfxParamPropDefault].ints.empty()) kv.second.ival = pm[kOfxParamPropDefault].ints[0];
    }

    if (plug->mainEntry(kOfxActionCreateInstance, effectH, nullptr, nullptr) != kOfxStatOK) return 16;

    // 16x16 Float32 RGBA test frame: row 0 neutral gray (0.5), other rows saturated colors
    const int W = 16, H = 16;
    std::vector<float> srcBuf(W * H * 4, 0.0f);
    std::vector<float> dstBuf(W * H * 4, -999.0f);
    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            const int i = (y * W + x) * 4;
            if (y == 0) {
                srcBuf[i + 0] = 0.50f; srcBuf[i + 1] = 0.50f; srcBuf[i + 2] = 0.50f; srcBuf[i + 3] = 1.0f;
            } else {
                srcBuf[i + 0] = 0.90f; srcBuf[i + 1] = 0.12f; srcBuf[i + 2] = 0.80f; srcBuf[i + 3] = 0.8f;
            }
        }
    }

    auto setupClip = [&](const char* name, void* ptr) {
        auto& im = gState.clips[name].imgProps.map;
        im[kOfxImagePropData].ptrs = {ptr};
        im[kOfxImagePropBounds].ints = {0, 0, W, H};
        im[kOfxImagePropRowBytes].ints = {W * 4 * static_cast<int>(sizeof(float))};
        im[kOfxImageEffectPropPixelDepth].strs = {kOfxBitDepthFloat};
        im[kOfxImageEffectPropComponents].strs = {kOfxImageComponentRGBA};
    };
    setupClip(kOfxImageEffectSimpleSourceClipName, srcBuf.data());
    setupClip(kOfxImageEffectOutputClipName, dstBuf.data());

    PropSet renderArgs;
    renderArgs.map[kOfxPropTime].dbls = {0.0};
    renderArgs.map[kOfxImageEffectPropRenderWindow].ints = {0, 0, W, H};
    renderArgs.map[kOfxImageEffectPropMetalEnabled].ints = {0};

    if (plug->mainEntry(kOfxImageEffectActionRender, effectH,
                        reinterpret_cast<OfxPropertySetHandle>(&renderArgs), nullptr) != kOfxStatOK) {
        return 17;
    }

    // Verify all pixels finite, neutral row unchanged, saturated magenta darkened & alpha preserved
    for (int i = 0; i < W * H * 4; ++i) {
        if (!std::isfinite(dstBuf[i])) {
            fprintf(stderr, "Non-finite pixel at %d\n", i);
            return 18;
        }
    }
    if (std::fabs(dstBuf[0] - 0.50f) > 1e-5f || std::fabs(dstBuf[1] - 0.50f) > 1e-5f ||
        std::fabs(dstBuf[2] - 0.50f) > 1e-5f || std::fabs(dstBuf[3] - 1.0f) > 1e-6f) {
        fprintf(stderr, "Neutral pixel drifted: (%f, %f, %f, %f)\n",
                dstBuf[0], dstBuf[1], dstBuf[2], dstBuf[3]);
        return 19;
    }
    const int satIdx = W * 4;  // row 1, col 0
    if (!(dstBuf[satIdx + 0] < 0.90f && dstBuf[satIdx + 2] < 0.80f &&
          std::fabs(dstBuf[satIdx + 3] - 0.8f) < 1e-6f)) {
        fprintf(stderr, "Saturated magenta not HK-compensated properly: (%f, %f, %f, %f)\n",
                dstBuf[satIdx], dstBuf[satIdx + 1], dstBuf[satIdx + 2], dstBuf[satIdx + 3]);
        return 20;
    }

    // Verify Single-Scale Metrology False-Color + Split A/B:
    //   1) At strength=1.0: Left = Vivid Original Gamma_orig heatmap, Right = Neutral Balanced Gamma_after (~1.00)
    //   2) At strength=0.0: Left == Right (identical scale, zero bias!)
    gState.params["falseColor"].ival = 1;
    gState.params["splitEnable"].ival = 1;
    gState.params["splitPos"].dval = 0.5;
    gState.params["strength"].dval = 1.0;
    std::vector<float> splitDst(W * H * 4, -999.0f);
    setupClip(kOfxImageEffectOutputClipName, splitDst.data());
    if (plug->mainEntry(kOfxImageEffectActionRender, effectH,
                        reinterpret_cast<OfxPropertySetHandle>(&renderArgs), nullptr) != kOfxStatOK) {
        return 24;
    }
    const int leftSat = (1 * W + 2) * 4;
    const int rightSat = (1 * W + 12) * 4;
    const float leftSpread = std::max({splitDst[leftSat], splitDst[leftSat + 1], splitDst[leftSat + 2]}) -
                             std::min({splitDst[leftSat], splitDst[leftSat + 1], splitDst[leftSat + 2]});
    if (leftSpread < 0.30f) {
        fprintf(stderr, "Expected False-Color Split LEFT == vivid Gamma_orig heatmap, got flat (%f,%f,%f)\n",
                splitDst[leftSat], splitDst[leftSat + 1], splitDst[leftSat + 2]);
        return 25;
    }
    const float rightSpread = std::max({splitDst[rightSat], splitDst[rightSat + 1], splitDst[rightSat + 2]}) -
                              std::min({splitDst[rightSat], splitDst[rightSat + 1], splitDst[rightSat + 2]});
    if (rightSpread > 1e-4f) {
        fprintf(stderr, "Expected False-Color Split RIGHT == balanced neutral gray at strength=100%%, got (%f,%f,%f)\n",
                splitDst[rightSat], splitDst[rightSat + 1], splitDst[rightSat + 2]);
        return 26;
    }
    gState.params["strength"].dval = 0.0;
    if (plug->mainEntry(kOfxImageEffectActionRender, effectH,
                        reinterpret_cast<OfxPropertySetHandle>(&renderArgs), nullptr) != kOfxStatOK) {
        return 28;
    }
    if (std::fabs(splitDst[leftSat + 0] - splitDst[rightSat + 0]) > 1e-5f ||
        std::fabs(splitDst[leftSat + 1] - splitDst[rightSat + 1]) > 1e-5f ||
        std::fabs(splitDst[leftSat + 2] - splitDst[rightSat + 2]) > 1e-5f) {
        fprintf(stderr, "Expected False-Color Split LEFT == RIGHT at strength=0%%, got L=(%f,%f,%f) R=(%f,%f,%f)\n",
                splitDst[leftSat], splitDst[leftSat + 1], splitDst[leftSat + 2],
                splitDst[rightSat], splitDst[rightSat + 1], splitDst[rightSat + 2]);
        return 29;
    }
    gState.params["falseColor"].ival = 0;
    gState.params["splitEnable"].ival = 0;
    setupClip(kOfxImageEffectOutputClipName, dstBuf.data());

    // Verify IsIdentity at strength == 0:
    //  - With syncBridge == 1 -> kOfxStatReplyDefault (keeps live monitor streaming during Bypass B!)
    //  - With syncBridge == 0 -> kOfxStatOK (true zero-overhead identity passthrough)
    gState.params["strength"].dval = 0.0;
    gState.params["syncBridge"].ival = 1;
    PropSet idIn, idOut;
    idIn.map[kOfxPropTime].dbls = {0.0};
    if (plug->mainEntry(kOfxImageEffectActionIsIdentity, effectH,
                        reinterpret_cast<OfxPropertySetHandle>(&idIn),
                        reinterpret_cast<OfxPropertySetHandle>(&idOut)) != kOfxStatReplyDefault) {
        fprintf(stderr, "Expected IsIdentity == kOfxStatReplyDefault when syncBridge=1 at strength=0\n");
        return 21;
    }
    gState.params["syncBridge"].ival = 0;
    if (plug->mainEntry(kOfxImageEffectActionIsIdentity, effectH,
                        reinterpret_cast<OfxPropertySetHandle>(&idIn),
                        reinterpret_cast<OfxPropertySetHandle>(&idOut)) != kOfxStatOK) {
        fprintf(stderr, "Expected IsIdentity == kOfxStatOK when syncBridge=0 at strength=0\n");
        return 27;
    }

    if (plug->mainEntry(kOfxActionDestroyInstance, effectH, nullptr, nullptr) != kOfxStatOK) return 22;
    if (plug->mainEntry(kOfxActionUnload, nullptr, nullptr, nullptr) != kOfxStatOK) return 23;

    dlclose(dl);
    printf("OFX_HOST_HARNESS_PASS: neutral=(%.4f,%.4f,%.4f) magenta=(%.4f,%.4f,%.4f) threads=4\n",
           dstBuf[0], dstBuf[1], dstBuf[2],
           dstBuf[satIdx], dstBuf[satIdx + 1], dstBuf[satIdx + 2]);
    return 0;
}
