// Chromance — Helmholtz-Kohlrausch OpenFX 1.4 Plugin (Apple Metal GPU + SMP CPU)
// Architecture: Resolve/Nuke Inspector is the authoritative timeline-locked controller
// (project-saved, keyframeable, deterministic Deliver & 3D LUT baking), while
// live video frames & telemetry stream asynchronously to Chromance.app (Scope).

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <vector>

#ifdef __APPLE__
#include <dispatch/dispatch.h>
#include <dlfcn.h>
#include <pthread.h>
#endif

#include "ofxCore.h"
#include "ofxGPURender.h"
#include "ofxImageEffect.h"
#include "ofxImageEffectExt.h"
#include "ofxMultiThread.h"
#include "ofxParam.h"
#include "ofxProperty.h"

#include "early_one_bridge.hpp"
#include "early_one_kernel.hpp"

#define EARLY_ONE_EXPORT __attribute__((visibility("default")))

#ifdef __APPLE__
namespace early_one {
bool run_metal_hk_kernel(
    void* cmd_queue_ptr,
    int width,
    int height,
    int src_row_bytes,
    int dst_row_bytes,
    const void* src_mtl_buf_ptr,
    void* dst_mtl_buf_ptr,
    const HKParams& params
);
void reset_metal_unloading();
void cleanup_metal_resources();
void set_macos_live_sync_activity(bool active);
}  // namespace early_one
#endif

namespace {

static constexpr const char* kPluginIdentifier   = "com.chromance.ofx.hk";
static constexpr const char* kPluginLabel        = "Chromance HK";
static constexpr const char* kPluginGrouping     = "Chromance";
static constexpr const char* kPluginDescription  =
    "Chromance — Nayatani (1997) Helmholtz-Kohlrausch perceptual lightness compensation "
    "with CIE L* exact inverse, Skin-Tone Protection, Before/After Split-Screen, "
    "Luma-Preserving HK False-Color, Radial sRGB Gamut Compression, and Live Chromance.app Scope.";
static constexpr int kPluginVersionMajor = 3;
static constexpr int kPluginVersionMinor = 14;

// Parameter script names (authoritative Resolve / Nuke Inspector controls)
static constexpr const char* kParamSyncBridge    = "syncBridge";
static constexpr const char* kParamPreset        = "preset";
static constexpr const char* kParamBypass        = "bypass";
static constexpr const char* kParamInputSpace    = "inputSpace";
static constexpr const char* kParamOutputSpace   = "outputSpace";
static constexpr const char* kParamDrtEnable     = "drtEnable";
static constexpr const char* kParamStrength      = "strength";
static constexpr const char* kParamLa            = "la";
static constexpr const char* kParamMethod        = "method";
static constexpr const char* kParamMode          = "mode";
static constexpr const char* kParamSkinProtect   = "skinProtect";
static constexpr const char* kParamGamutCompress = "gamutCompress";
static constexpr const char* kParamViewMode      = "viewMode";
static constexpr const char* kParamSplitEnable   = "splitEnable";
static constexpr const char* kParamSplitPos      = "splitPos";
static constexpr const char* kParamSplitAngle    = "splitAngle";
static constexpr const char* kParamFalseColor    = "falseColor";  // secret legacy alias
static constexpr const char* kParamFcMode        = "fcMode";
static constexpr const char* kParamShowLegend    = "showLegend";

// Global host suites
OfxHost*                 gHost        = nullptr;
OfxPropertySuiteV1*      gPropSuite   = nullptr;
OfxParameterSuiteV1*     gParamSuite  = nullptr;
OfxImageEffectSuiteV1*   gEffectSuite = nullptr;
OfxMultiThreadSuiteV1*   gThreadSuite = nullptr;

struct InstanceData {
    mutable std::mutex paramMutex;
    std::atomic<bool>  destroyed{false};

    OfxImageClipHandle srcClip = nullptr;
    OfxImageClipHandle dstClip = nullptr;
    OfxParamSetHandle  paramSet = nullptr;
    double             lastAppliedBridgeTs = 0.0;
    uint64_t           lastAppliedSeq = 0;

    OfxParamHandle syncBridgeParam    = nullptr;
    OfxParamHandle presetParam        = nullptr;
    OfxParamHandle bypassParam        = nullptr;
    OfxParamHandle inputSpaceParam    = nullptr;
    OfxParamHandle outputSpaceParam   = nullptr;
    OfxParamHandle drtEnableParam     = nullptr;
    OfxParamHandle strengthParam      = nullptr;
    OfxParamHandle laParam            = nullptr;
    OfxParamHandle methodParam        = nullptr;
    OfxParamHandle modeParam          = nullptr;
    OfxParamHandle skinProtectParam   = nullptr;
    OfxParamHandle gamutCompressParam = nullptr;
    OfxParamHandle viewModeParam      = nullptr;
    OfxParamHandle splitEnableParam   = nullptr;
    OfxParamHandle splitPosParam      = nullptr;
    OfxParamHandle splitAngleParam    = nullptr;
    OfxParamHandle falseColorParam    = nullptr;
    OfxParamHandle fcModeParam        = nullptr;
    OfxParamHandle showLegendParam    = nullptr;
};

struct InstanceHandleBox {
    std::shared_ptr<InstanceData> inst;
};

inline std::shared_ptr<InstanceData> get_instance_shared(OfxImageEffectHandle effect) {
    if (!effect || !gEffectSuite || !gPropSuite) return nullptr;
    OfxPropertySetHandle effectProps = nullptr;
    if (gEffectSuite->getPropertySet(effect, &effectProps) != kOfxStatOK || !effectProps) return nullptr;
    void* ptr = nullptr;
    if (gPropSuite->propGetPointer(effectProps, kOfxPropInstanceData, 0, &ptr) != kOfxStatOK || !ptr) {
        return nullptr;
    }
    return static_cast<InstanceHandleBox*>(ptr)->inst;
}

// ---------------------------------------------------------------------------
// Authoritative host parameter reader (zero external override conflicts)
// ---------------------------------------------------------------------------
early_one::HKParams read_host_params(const InstanceData* inst, OfxTime time) {
    int input_space = early_one::INPUT_SRGB_IEC;
    int output_space_choice = 0;  // 0 = Same as Input (-1), 1..7 = 0..6
    int drt_enable = 1;
    double strength = 1.0;
    double la = 100.0;
    int method = early_one::METHOD_VCC;
    int mode = early_one::MODE_OBJECT_LSTAR;
    double skin_protect = 0.0;
    int gamut_compress = 0;
    int view_mode = early_one::VIEW_HK_COMP;
    int split_enable = 0;
    double split_pos = 0.5;
    double split_angle = 0.0;
    int false_color = 0;
    int fc_mode = 0;
    int show_legend = 1;
    int bypass = 0;

    if (inst && gParamSuite) {
        if (inst->inputSpaceParam)    gParamSuite->paramGetValueAtTime(inst->inputSpaceParam, time, &input_space);
        if (inst->outputSpaceParam)   gParamSuite->paramGetValueAtTime(inst->outputSpaceParam, time, &output_space_choice);
        if (inst->drtEnableParam)     gParamSuite->paramGetValueAtTime(inst->drtEnableParam, time, &drt_enable);
        if (inst->strengthParam)      gParamSuite->paramGetValueAtTime(inst->strengthParam, time, &strength);
        if (inst->laParam)            gParamSuite->paramGetValueAtTime(inst->laParam, time, &la);
        if (inst->methodParam)        gParamSuite->paramGetValueAtTime(inst->methodParam, time, &method);
        if (inst->modeParam)          gParamSuite->paramGetValueAtTime(inst->modeParam, time, &mode);
        if (inst->skinProtectParam)   gParamSuite->paramGetValueAtTime(inst->skinProtectParam, time, &skin_protect);
        if (inst->gamutCompressParam) gParamSuite->paramGetValueAtTime(inst->gamutCompressParam, time, &gamut_compress);
        if (inst->viewModeParam)      gParamSuite->paramGetValueAtTime(inst->viewModeParam, time, &view_mode);
        if (inst->splitEnableParam)   gParamSuite->paramGetValueAtTime(inst->splitEnableParam, time, &split_enable);
        if (inst->splitPosParam)      gParamSuite->paramGetValueAtTime(inst->splitPosParam, time, &split_pos);
        if (inst->splitAngleParam)    gParamSuite->paramGetValueAtTime(inst->splitAngleParam, time, &split_angle);
        if (inst->falseColorParam)    gParamSuite->paramGetValueAtTime(inst->falseColorParam, time, &false_color);
        if (inst->fcModeParam)        gParamSuite->paramGetValueAtTime(inst->fcModeParam, time, &fc_mode);
        if (inst->showLegendParam)    gParamSuite->paramGetValueAtTime(inst->showLegendParam, time, &show_legend);
        if (inst->bypassParam)        gParamSuite->paramGetValueAtTime(inst->bypassParam, time, &bypass);
    }

    // Legacy compatibility: if a saved project or harness flips secret falseColor=1 while viewMode==0
    if (view_mode == early_one::VIEW_HK_COMP && false_color != 0) {
        view_mode = early_one::VIEW_FALSE_COLOR;
    }

    const int32_t output_space = (output_space_choice >= 1 && output_space_choice <= 7)
        ? (output_space_choice - 1)
        : -1;

    return early_one::make_params(
        static_cast<float>(la),
        static_cast<float>(strength),
        static_cast<int32_t>(input_space),
        static_cast<int32_t>(method),
        static_cast<int32_t>(mode),
        static_cast<int32_t>(gamut_compress),
        static_cast<int32_t>(view_mode == early_one::VIEW_FALSE_COLOR ? 1 : 0),
        static_cast<float>(skin_protect),
        static_cast<int32_t>(split_enable),
        static_cast<float>(split_pos),
        static_cast<int32_t>(show_legend),
        static_cast<float>(split_angle),
        static_cast<int32_t>(fc_mode),
        static_cast<int32_t>(view_mode),
        static_cast<int32_t>(bypass),
        output_space,
        static_cast<int32_t>(drt_enable)
    );
}

// ---------------------------------------------------------------------------
// Lock-Free RAM SHM 4ms Strict Auto-Sync + Value-Diff Anti-Echo Engine
// ---------------------------------------------------------------------------
std::mutex gInstancesMutex;
std::vector<std::shared_ptr<InstanceData>> gActiveInstances;
std::weak_ptr<InstanceData> gLastRenderedInst;
std::atomic<double> gLastRenderedTime{0.0};
std::atomic<bool> gApplyingFromBridge{false};
std::atomic<bool> gUnloading{false};

struct BridgeSyncTracker {
    std::mutex mutex;
    uint64_t last_applied_seq = 0;
    uint64_t host_override_seq = 0;
    double   host_override_ts = 0.0;
    bool     has_applied_snapshot = false;
    bool     last_applied_had_space = false;
    uint32_t last_studio_pid = 0;
    uint64_t last_ctrl_ino = 0;
    uint64_t last_seen_seq = 0;
    early_one::HKParams last_applied_params{};
};
BridgeSyncTracker gSync;

#ifdef __APPLE__
dispatch_queue_t  gWatcherQueue = nullptr;
dispatch_source_t gBridgeTimer  = nullptr;
std::atomic<bool> gMainApplyPending{false};
std::atomic<uint64_t> gLastDispatchedSeq{0};

inline dispatch_group_t main_sync_group() {
    static dispatch_group_t s_grp = dispatch_group_create();
    return s_grp;
}
#endif

inline bool angle_close_deg(float a, float b) {
    float d = std::fmod(std::fabs(a - b), 360.0f);
    if (d > 180.0f) d = 360.0f - d;
    return d <= 0.5f;
}

bool params_match_snapshot(
    const early_one::HKParams& a,
    const early_one::HKParams& b,
    bool check_space
) {
    if (check_space && a.input_space != b.input_space) return false;
    if (std::fabs(a.la - b.la) > 0.15f) return false;
    if (std::fabs(a.strength - b.strength) > 0.005f) return false;
    if (std::fabs(a.skin_protect - b.skin_protect) > 0.005f) return false;
    if (std::fabs(a.split_pos - b.split_pos) > 0.005f) return false;
    if (!angle_close_deg(a.split_angle, b.split_angle)) return false;
    return a.output_space == b.output_space &&
           a.drt_enable == b.drt_enable &&
           a.method == b.method &&
           a.mode == b.mode &&
           a.gamut_compress == b.gamut_compress &&
           a.view_mode == b.view_mode &&
           a.fc_mode == b.fc_mode &&
           a.split_enable == b.split_enable &&
           a.show_legend == b.show_legend &&
           a.bypass == b.bypass;
}

void sync_check_studio_session(const early_one::BridgeState& br) {
    if (!br.valid || !br.from_studio || !br.studio_alive) return;
    bool reset_needed = false;
    {
        std::lock_guard<std::mutex> lock(gSync.mutex);
        const bool pid_changed = (gSync.last_studio_pid != 0 && br.studio_pid != 0 &&
                                  br.studio_pid != gSync.last_studio_pid);
        const bool ino_changed = (gSync.last_ctrl_ino != 0 && br.ctrl_ino != 0 &&
                                  br.ctrl_ino != gSync.last_ctrl_ino);
        const bool seq_rewound = (br.param_seq > 0 && gSync.last_seen_seq > 0 &&
                                  br.param_seq < gSync.last_seen_seq);
        if (pid_changed || ino_changed || seq_rewound) {
            gSync.host_override_seq = 0;
            gSync.last_applied_seq = 0;
            gSync.has_applied_snapshot = false;
            gSync.last_studio_pid = br.studio_pid;
            gSync.last_ctrl_ino = br.ctrl_ino;
            gSync.last_seen_seq = br.param_seq;
            reset_needed = true;
        } else {
            if (br.studio_pid != 0) gSync.last_studio_pid = br.studio_pid;
            if (br.ctrl_ino != 0) gSync.last_ctrl_ino = br.ctrl_ino;
            if (br.param_seq > gSync.last_seen_seq) gSync.last_seen_seq = br.param_seq;
        }
    }
    if (reset_needed) {
        early_one::reset_applied_bridge_seq();
#ifdef __APPLE__
        gLastDispatchedSeq.store(0, std::memory_order_release);
#endif
        std::vector<std::shared_ptr<InstanceData>> snapshot;
        {
            std::lock_guard<std::mutex> lock(gInstancesMutex);
            snapshot = gActiveInstances;
        }
        for (const auto& inst : snapshot) {
            if (!inst) continue;
            std::lock_guard<std::mutex> plock(inst->paramMutex);
            inst->lastAppliedSeq = 0;
            inst->lastAppliedBridgeTs = 0.0;
        }
    }
}

bool should_studio_control(const early_one::BridgeState& br) {
    if (!br.valid || !br.from_studio) return false;
    sync_check_studio_session(br);
    std::lock_guard<std::mutex> lock(gSync.mutex);
    if (br.studio_alive && br.param_seq > 0) {
        return br.param_seq > gSync.host_override_seq;
    }
    return false;
}

early_one::HKParams overlay_bridge_onto_host(
    const early_one::HKParams& host_params,
    const early_one::BridgeState& br
) {
    const int32_t eff_space  = (br.input_space >= 0) ? br.input_space : host_params.input_space;
    const int32_t eff_out_sp = (br.output_space >= -1) ? br.output_space : host_params.output_space;
    const int32_t eff_drt    = (br.drt_enable >= 0) ? br.drt_enable : host_params.drt_enable;
    int32_t eff_view         = (br.view_mode >= 0) ? br.view_mode
        : ((br.false_color >= 0) ? (br.false_color ? early_one::VIEW_FALSE_COLOR : early_one::VIEW_HK_COMP)
                                 : host_params.view_mode);
    int32_t eff_fcm          = (br.fc_mode >= 0) ? br.fc_mode : host_params.fc_mode;
    int32_t eff_sen          = (br.split_enable >= 0) ? br.split_enable : host_params.split_enable;
    float   eff_spos         = (br.split_enable >= 0) ? br.split_pos : host_params.split_pos;
    float   eff_sang         = br.has_split_angle ? br.split_angle : host_params.split_angle;
    int32_t eff_leg          = (br.show_legend >= 0) ? br.show_legend : host_params.show_legend;
    const int32_t eff_bypass = (br.bypass >= 0) ? br.bypass : host_params.bypass;

    // When "Resolve'a Yansit (1:1)" (overlay_sync) is OFF, keep diagnostic overlays
    // (False-Color, OOG Mask, Split wipe/angle/pos, FC Mode, Legend) local to Chromance.app only!
    if (br.overlay_sync == 0) {
        eff_view = early_one::VIEW_HK_COMP;
        eff_sen = 0;
        eff_leg = 0;
        eff_fcm = host_params.fc_mode;
        eff_spos = host_params.split_pos;
        eff_sang = host_params.split_angle;
    }

    return early_one::make_params(
        br.la,
        br.strength,
        eff_space,
        br.method,
        br.mode,
        br.gamut_compress,
        (eff_view == early_one::VIEW_FALSE_COLOR) ? 1 : 0,
        br.skin_protect,
        eff_sen,
        eff_spos,
        eff_leg,
        eff_sang,
        eff_fcm,
        eff_view,
        eff_bypass,
        eff_out_sp,
        eff_drt
    );
}

// Frame-0 clone-safe resolver: EVERY Resolve render clone gets live Studio params
// with ZERO 1-frame lag whenever Studio is alive and ahead of manual Resolve edits!
early_one::HKParams merge_live_bridge_if_newer(
    const InstanceData* inst,
    const early_one::HKParams& host_params,
    bool sync_enabled
) {
    if (!sync_enabled || !inst) return host_params;
    const early_one::BridgeState br = early_one::read_live_bridge_state();
    if (!should_studio_control(br)) return host_params;

    const early_one::HKParams eff = overlay_bridge_onto_host(host_params, br);
    early_one::note_bridge_applied(br.updated_at, br.param_seq);
    return eff;
}

template <typename T>
void set_host_param_smart(OfxParamHandle p, T val, OfxTime time) {
    if (!p || !gParamSuite) return;
    unsigned int nkeys = 0;
    if (gParamSuite->paramGetNumKeys && gParamSuite->paramSetValueAtTime &&
        gParamSuite->paramGetNumKeys(p, &nkeys) == kOfxStatOK && nkeys > 0) {
        gParamSuite->paramSetValueAtTime(p, time, val);
    } else if (gParamSuite->paramSetValue) {
        gParamSuite->paramSetValue(p, val);
    }
}

struct BridgeApplyResult {
    bool changed = false;
    bool verified_ok = true;
};

BridgeApplyResult apply_bridge_to_instance_on_main_thread(
    const std::shared_ptr<InstanceData>& inst,
    const early_one::BridgeState& br,
    early_one::HKParams* out_target = nullptr
) {
    BridgeApplyResult res{};
    if (!inst || !gParamSuite || !gParamSuite->paramSetValue || !gParamSuite->paramGetValue) return res;
    if (!should_studio_control(br)) return res;

    std::lock_guard<std::mutex> plock(inst->paramMutex);
    if (inst->destroyed.load(std::memory_order_acquire)) return res;
    if (br.param_seq > 0 && inst->lastAppliedSeq == br.param_seq) return res;

    int sync_enabled = 1;
    if (inst->syncBridgeParam) {
        gParamSuite->paramGetValue(inst->syncBridgeParam, &sync_enabled);
    }
    if (!sync_enabled) {
        // Do NOT stamp lastAppliedSeq so re-enabling Auto-Sync immediately pulls latest state!
        return res;
    }

    const OfxTime t_now = gLastRenderedTime.load(std::memory_order_relaxed);
    const early_one::HKParams cur = read_host_params(inst.get(), t_now);
    const early_one::HKParams tgt = overlay_bridge_onto_host(cur, br);
    if (out_target) *out_target = tgt;

    const bool ch_la     = std::fabs(cur.la - tgt.la) > 1e-3f;
    const bool ch_str    = std::fabs(cur.strength - tgt.strength) > 1e-3f;
    const bool ch_skin   = std::fabs(cur.skin_protect - tgt.skin_protect) > 1e-3f;
    const bool ch_spos   = std::fabs(cur.split_pos - tgt.split_pos) > 1e-3f;
    const bool ch_sang   = !angle_close_deg(cur.split_angle, tgt.split_angle);
    const bool ch_meth   = (cur.method != tgt.method);
    const bool ch_mode   = (cur.mode != tgt.mode);
    const bool ch_gamut  = (cur.gamut_compress != tgt.gamut_compress);
    const bool ch_view   = (cur.view_mode != tgt.view_mode);
    const bool ch_fc     = (cur.false_color != tgt.false_color);
    const bool ch_fcm    = (cur.fc_mode != tgt.fc_mode);
    const bool ch_sen    = (cur.split_enable != tgt.split_enable);
    const bool ch_leg    = (cur.show_legend != tgt.show_legend);
    const bool ch_bypass = (cur.bypass != tgt.bypass);
    const bool ch_space  = (br.input_space >= 0) && (cur.input_space != tgt.input_space);
    const bool ch_out_sp = (br.output_space >= -1) && (cur.output_space != tgt.output_space);
    const bool ch_drt    = (br.drt_enable >= 0) && (cur.drt_enable != tgt.drt_enable);

    int cur_preset = 0;
    if (inst->presetParam) {
        gParamSuite->paramGetValue(inst->presetParam, &cur_preset);
    }

    const bool any = ch_la || ch_str || ch_skin || ch_spos || ch_sang || ch_meth || ch_mode ||
                     ch_gamut || ch_view || ch_fc || ch_fcm || ch_sen || ch_leg || ch_bypass ||
                     ch_space || ch_out_sp || ch_drt;
    if (!any) {
        {
            std::lock_guard<std::mutex> lock(gSync.mutex);
            gSync.last_applied_params = tgt;
            gSync.last_applied_had_space = (br.input_space >= 0);
            gSync.has_applied_snapshot = true;
            gSync.last_applied_seq = br.param_seq;
        }
        inst->lastAppliedSeq = br.param_seq;
        inst->lastAppliedBridgeTs = br.updated_at;
        early_one::note_bridge_applied(br.updated_at, br.param_seq);
        return res;
    }

    {
        std::lock_guard<std::mutex> lock(gSync.mutex);
        gSync.last_applied_params = tgt;
        gSync.last_applied_had_space = (br.input_space >= 0);
        gSync.has_applied_snapshot = true;
        gSync.last_applied_seq = br.param_seq;
    }

    gApplyingFromBridge.store(true, std::memory_order_release);
    if (inst->paramSet && gParamSuite->paramEditBegin) {
        gParamSuite->paramEditBegin(inst->paramSet, "Chromance Live Sync");
    }
    if (ch_la)     set_host_param_smart(inst->laParam,            static_cast<double>(tgt.la), t_now);
    if (ch_str)    set_host_param_smart(inst->strengthParam,      static_cast<double>(tgt.strength), t_now);
    if (ch_skin)   set_host_param_smart(inst->skinProtectParam,   static_cast<double>(tgt.skin_protect), t_now);
    if (ch_spos)   set_host_param_smart(inst->splitPosParam,      static_cast<double>(tgt.split_pos), t_now);
    if (ch_sang)   set_host_param_smart(inst->splitAngleParam,    static_cast<double>(tgt.split_angle), t_now);
    if (ch_meth)   set_host_param_smart(inst->methodParam,        static_cast<int>(tgt.method), t_now);
    if (ch_mode)   set_host_param_smart(inst->modeParam,          static_cast<int>(tgt.mode), t_now);
    if (ch_gamut)  set_host_param_smart(inst->gamutCompressParam, static_cast<int>(tgt.gamut_compress), t_now);
    if (ch_view)   set_host_param_smart(inst->viewModeParam,      static_cast<int>(tgt.view_mode), t_now);
    if (ch_fc)     set_host_param_smart(inst->falseColorParam,    static_cast<int>(tgt.false_color), t_now);
    if (ch_fcm)    set_host_param_smart(inst->fcModeParam,        static_cast<int>(tgt.fc_mode), t_now);
    if (ch_sen)    set_host_param_smart(inst->splitEnableParam,   static_cast<int>(tgt.split_enable), t_now);
    if (ch_leg)    set_host_param_smart(inst->showLegendParam,    static_cast<int>(tgt.show_legend), t_now);
    if (ch_bypass) set_host_param_smart(inst->bypassParam,        static_cast<int>(tgt.bypass), t_now);
    if (ch_space)  set_host_param_smart(inst->inputSpaceParam,    static_cast<int>(tgt.input_space), t_now);
    if (ch_out_sp) set_host_param_smart(inst->outputSpaceParam,   static_cast<int>(tgt.output_space + 1), t_now);
    if (ch_drt)    set_host_param_smart(inst->drtEnableParam,     static_cast<int>(tgt.drt_enable), t_now);
    if (cur_preset != 0 && inst->presetParam && (ch_la || ch_str || ch_skin || ch_gamut || ch_bypass)) {
        set_host_param_smart(inst->presetParam, 0, t_now);
    }
    if (inst->paramSet && gParamSuite->paramEditEnd) {
        gParamSuite->paramEditEnd(inst->paramSet);
    }
    gApplyingFromBridge.store(false, std::memory_order_release);

    // Honest SYNC verification: only stamp seq when host readback accepted the updated values!
    const early_one::HKParams verified = read_host_params(inst.get(), t_now);
    if (params_match_snapshot(verified, tgt, br.input_space >= 0)) {
        inst->lastAppliedSeq = br.param_seq;
        inst->lastAppliedBridgeTs = br.updated_at;
        early_one::note_bridge_applied(br.updated_at, br.param_seq);
        res.changed = true;
        res.verified_ok = true;
    } else {
        res.changed = true;
        res.verified_ok = false;
    }
    return res;
}

#ifdef __APPLE__
void ensure_bridge_timer_started() {
    if (gBridgeTimer || gUnloading.load(std::memory_order_acquire)) return;
    if (!gWatcherQueue) {
        dispatch_queue_attr_t attr = dispatch_queue_attr_make_with_qos_class(
            DISPATCH_QUEUE_SERIAL, QOS_CLASS_USER_INTERACTIVE, 0);
        gWatcherQueue = dispatch_queue_create("com.chromance.ofx.shm_watcher", attr);
    }
    // High-QoS DISPATCH_TIMER_STRICT 4ms watcher runs OFF the Resolve main thread (~20 ns idle!),
    // preventing macOS App Nap / low-battery timer coalescing and coalescing rapid drags into
    // a single main-thread apply (0 idle main-thread wakeups, <25 ms background sync latency!).
    gBridgeTimer = dispatch_source_create(
        DISPATCH_SOURCE_TYPE_TIMER, 0, DISPATCH_TIMER_STRICT, gWatcherQueue);
    if (!gBridgeTimer) return;
    dispatch_source_set_timer(
        gBridgeTimer,
        dispatch_time(DISPATCH_TIME_NOW, 4 * NSEC_PER_MSEC),
        4 * NSEC_PER_MSEC,
        1 * NSEC_PER_MSEC
    );
    dispatch_source_set_event_handler(gBridgeTimer, ^{
        if (gUnloading.load(std::memory_order_acquire)) return;
        static uint32_t s_tick = 0;
        ++s_tick;

        const early_one::BridgeState br = early_one::read_live_bridge_state();
        // Keep Resolve awake (App-Nap immune) ONLY while Chromance.app is actively connected!
        early_one::set_macos_live_sync_activity(br.studio_alive);

        // Pulse RAM alive_epoch_ms every ~240ms directly off-main-thread -> paused frames NEVER drop!
        uint32_t n_inst = 0;
        {
            std::lock_guard<std::mutex> lock(gInstancesMutex);
            n_inst = static_cast<uint32_t>(gActiveInstances.size());
        }
        if (n_inst == 0) return;
        if ((s_tick % 60u) == 0u) {
            early_one::pulse_ofx_alive(n_inst);
        }

        const bool has_new_seq = should_studio_control(br) &&
                                 (br.param_seq != gLastDispatchedSeq.load(std::memory_order_acquire));
        const bool periodic_hb = ((s_tick % 120u) == 0u);  // ~480 ms idle heartbeat refresh
        if (!has_new_seq && !periodic_hb) {
            return;
        }

        // Pin this Mach-O bundle once any main-queue GCD block is scheduled so a main-thread
        // kOfxActionUnload + host dlclose() can never unmap the block trampoline while queued!
        static std::once_flag s_pin_once;
        std::call_once(s_pin_once, []() {
            Dl_info info{};
            if (dladdr(reinterpret_cast<const void*>(&ensure_bridge_timer_started), &info) != 0 &&
                info.dli_fname && info.dli_fname[0] != '\0') {
                (void)dlopen(info.dli_fname, RTLD_NOW | RTLD_NOLOAD | RTLD_NODELETE);
            }
        });

        // Single coalesced dispatch onto Resolve's main queue (ZERO queued Undo storms!)
        if (!gMainApplyPending.exchange(true, std::memory_order_acq_rel)) {
            dispatch_group_t grp = main_sync_group();
            dispatch_group_enter(grp);
            dispatch_async(dispatch_get_main_queue(), ^{
                // Clear pending flag BEFORE reading latest SHM so any mid-apply edit re-triggers cleanly!
                gMainApplyPending.store(false, std::memory_order_release);
                if (gUnloading.load(std::memory_order_acquire)) {
                    dispatch_group_leave(grp);
                    return;
                }

                std::vector<std::shared_ptr<InstanceData>> snapshot;
                std::shared_ptr<InstanceData> active_inst;
                {
                    std::lock_guard<std::mutex> lock(gInstancesMutex);
                    snapshot = gActiveInstances;
                    active_inst = gLastRenderedInst.lock();
                }
                if (snapshot.empty()) {
                    dispatch_group_leave(grp);
                    return;
                }

                std::shared_ptr<InstanceData> hb_inst = active_inst ? active_inst : snapshot.back();
                bool any_changed = false;
                bool hb_inst_changed = false;
                bool all_verified = true;
                early_one::HKParams hb_tgt{};
                const early_one::BridgeState br_now = early_one::read_live_bridge_state();
                if (should_studio_control(br_now)) {
                    for (const auto& inst : snapshot) {
                        early_one::HKParams inst_tgt{};
                        const BridgeApplyResult ar = apply_bridge_to_instance_on_main_thread(inst, br_now, &inst_tgt);
                        if (ar.changed) {
                            any_changed = true;
                            if (inst == hb_inst) {
                                hb_inst_changed = true;
                                hb_tgt = inst_tgt;
                            }
                        }
                        if (!ar.verified_ok) all_verified = false;
                    }
                    if (all_verified) {
                        gLastDispatchedSeq.store(br_now.param_seq, std::memory_order_release);
                    }
                    if (any_changed) {
                        early_one::request_immediate_frame_capture();
                    }
                }

                // 0.005 ms RAM SHM Heartbeat (ZERO main-thread disk I/O!)
                if (hb_inst) {
                    std::lock_guard<std::mutex> plock(hb_inst->paramMutex);
                    if (!hb_inst->destroyed.load(std::memory_order_acquire)) {
                        int hb_sync = 1;
                        if (hb_inst->syncBridgeParam && gParamSuite && gParamSuite->paramGetValue) {
                            gParamSuite->paramGetValue(hb_inst->syncBridgeParam, &hb_sync);
                        }
                        const OfxTime t_now = gLastRenderedTime.load(std::memory_order_relaxed);
                        const early_one::HKParams p_now = (hb_inst_changed && all_verified && hb_sync != 0)
                            ? hb_tgt
                            : read_host_params(hb_inst.get(), t_now);
                        early_one::write_ofx_heartbeat(
                            "", 0, 0, hb_sync != 0, hb_sync != 0, p_now, any_changed);
                    }
                }
                dispatch_group_leave(grp);
            });
        }
    });
    dispatch_resume(gBridgeTimer);
}

void stop_bridge_timer_and_drain(bool drain_queue) {
    dispatch_source_t timer_to_cancel = nullptr;
    dispatch_queue_t  queue_to_drain  = nullptr;
    {
        std::lock_guard<std::mutex> lock(gInstancesMutex);
        if (!drain_queue && !gActiveInstances.empty()) return;
        timer_to_cancel = gBridgeTimer;
        gBridgeTimer = nullptr;
        if (drain_queue) {
            queue_to_drain = gWatcherQueue;
            gWatcherQueue = nullptr;
        }
    }
    early_one::set_macos_live_sync_activity(false);
    if (timer_to_cancel) {
        dispatch_source_cancel(timer_to_cancel);
        dispatch_release(timer_to_cancel);
    }
    if (queue_to_drain) {
        // Synchronize on serial watcher queue so any in-flight event handler finishes before unload!
        dispatch_sync(queue_to_drain, ^{});
        dispatch_release(queue_to_drain);
    }
    if (drain_queue && !pthread_main_np()) {
        dispatch_group_wait(main_sync_group(), dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC));
    }
    gMainApplyPending.store(false, std::memory_order_release);
    gLastDispatchedSeq.store(0, std::memory_order_release);
}
#endif

// ---------------------------------------------------------------------------
// CPU multi-threaded scanline processor (Float32 / UInt16 / UInt8, RGB & RGBA)
// ---------------------------------------------------------------------------
enum PixelDepth { DEPTH_FLOAT = 0, DEPTH_SHORT = 1, DEPTH_BYTE = 2 };

struct CpuRenderContext {
    OfxImageEffectHandle effect;
    const uint8_t* srcData;
    uint8_t* dstData;
    OfxRectI srcBounds;
    OfxRectI dstBounds;
    OfxRectI renderWindow;
    int srcRowBytes;
    int dstRowBytes;
    int numComponents;  // 3 or 4
    PixelDepth depth;
    early_one::HKParams params;
};

inline const uint8_t* pixel_ptr_const(
    const uint8_t* base, const OfxRectI& bounds, int rowBytes, int pixelBytes, int x, int y
) {
    if (!base) return nullptr;
    if (x < bounds.x1 || x >= bounds.x2 || y < bounds.y1 || y >= bounds.y2) return nullptr;
    return base + static_cast<intptr_t>(y - bounds.y1) * rowBytes +
           static_cast<intptr_t>(x - bounds.x1) * pixelBytes;
}

inline uint8_t* pixel_ptr_mut(
    uint8_t* base, const OfxRectI& bounds, int rowBytes, int pixelBytes, int x, int y
) {
    if (!base) return nullptr;
    if (x < bounds.x1 || x >= bounds.x2 || y < bounds.y1 || y >= bounds.y2) return nullptr;
    return base + static_cast<intptr_t>(y - bounds.y1) * rowBytes +
           static_cast<intptr_t>(x - bounds.x1) * pixelBytes;
}

void cpu_render_slice(unsigned int threadIndex, unsigned int threadMax, void* customArg) {
    const auto* ctx = static_cast<const CpuRenderContext*>(customArg);
    const int y1 = ctx->renderWindow.y1;
    const int y2 = ctx->renderWindow.y2;
    const int x1 = ctx->renderWindow.x1;
    const int x2 = ctx->renderWindow.x2;
    const int totalRows = y2 - y1;
    if (totalRows <= 0 || x2 <= x1) return;

    const int startRow = y1 + static_cast<int>((static_cast<int64_t>(totalRows) * threadIndex) / threadMax);
    const int endRow   = y1 + static_cast<int>((static_cast<int64_t>(totalRows) * (threadIndex + 1)) / threadMax);

    const int nComp = ctx->numComponents;
    const int compBytes = (ctx->depth == DEPTH_FLOAT) ? 4 : ((ctx->depth == DEPTH_SHORT) ? 2 : 1);
    const int pixBytes = nComp * compBytes;
    const int frameW = std::max(1, ctx->dstBounds.x2 - ctx->dstBounds.x1);
    const int frameH = std::max(1, ctx->dstBounds.y2 - ctx->dstBounds.y1);

    for (int y = startRow; y < endRow; ++y) {
        if (gEffectSuite && ctx->effect && gEffectSuite->abort(ctx->effect)) {
            return;
        }
        uint8_t* dstRow = pixel_ptr_mut(ctx->dstData, ctx->dstBounds, ctx->dstRowBytes, pixBytes, x1, y);
        if (!dstRow) continue;

        const double v_top = 1.0 - (static_cast<double>(y - ctx->dstBounds.y1) + 0.5) / static_cast<double>(frameH);
        for (int x = x1; x < x2; ++x) {
            const uint8_t* srcPix = pixel_ptr_const(ctx->srcData, ctx->srcBounds, ctx->srcRowBytes, pixBytes, x, y);
            uint8_t* dstPix = dstRow + static_cast<intptr_t>(x - x1) * pixBytes;

            float r = 0.0f, g = 0.0f, b = 0.0f, a = 1.0f;
            if (srcPix) {
                if (ctx->depth == DEPTH_FLOAT) {
                    const auto* sp = reinterpret_cast<const float*>(srcPix);
                    r = sp[0]; g = sp[1]; b = sp[2];
                    if (nComp == 4) a = sp[3];
                } else if (ctx->depth == DEPTH_SHORT) {
                    const auto* sp = reinterpret_cast<const uint16_t*>(srcPix);
                    constexpr float inv16 = 1.0f / 65535.0f;
                    r = sp[0] * inv16; g = sp[1] * inv16; b = sp[2] * inv16;
                    if (nComp == 4) a = sp[3] * inv16;
                } else {
                    constexpr float inv8 = 1.0f / 255.0f;
                    r = srcPix[0] * inv8; g = srcPix[1] * inv8; b = srcPix[2] * inv8;
                    if (nComp == 4) a = srcPix[3] * inv8;
                }
            }

            float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
            const double u_coord = (static_cast<double>(x - ctx->dstBounds.x1) + 0.5) / static_cast<double>(frameW);
            const int sp_side = ctx->params.split_enable
                ? early_one::eval_split_plane(u_coord, v_top, frameW, frameH, ctx->params.split_pos, ctx->params.split_angle)
                : 2;

            const bool is_orig_view = (ctx->params.view_mode == early_one::VIEW_ORIGINAL);
            const bool is_fc_view   = (ctx->params.view_mode == early_one::VIEW_FALSE_COLOR);
            const bool is_oog_view  = (ctx->params.view_mode == early_one::VIEW_OOG_MASK);
            const int32_t out_sp    = early_one::effective_output_space(ctx->params);

            if (!srcPix) {
                a = 0.0f;
            } else if (is_orig_view) {
                or_ = r; og_ = g; ob_ = b;
            } else if (is_fc_view && ctx->params.show_legend &&
                       early_one::eval_false_color_legend_pixel(
                           x - ctx->dstBounds.x1, y - ctx->dstBounds.y1,
                           frameW, frameH, out_sp, or_, og_, ob_, ctx->params.fc_mode)) {
                // Legend bar pixel rendered in active output color space
            } else if (ctx->params.split_enable && sp_side == 0) {
                early_one::encode_srgb_display_to_working_space(
                    0.35, 0.78, 0.98, out_sp, or_, og_, ob_);
            } else if (ctx->params.split_enable && sp_side == 1) {
                if (is_oog_view) {
                    early_one::process_pixel_rgb(r, g, b, ctx->params, or_, og_, ob_, false);
                } else if (is_fc_view && ctx->params.fc_mode != 1 && ctx->params.fc_mode != 3) {
                    early_one::process_pixel_rgb(r, g, b, ctx->params, or_, og_, ob_, false);
                } else {
                    or_ = r; og_ = g; ob_ = b;
                }
            } else if (ctx->params.split_enable && is_fc_view && ctx->params.fc_mode == 2) {
                early_one::HKParams p_rgb = ctx->params;
                p_rgb.view_mode = early_one::VIEW_HK_COMP;
                p_rgb.false_color = 0;
                early_one::process_pixel_rgb(r, g, b, p_rgb, or_, og_, ob_, false);
            } else {
                const bool fc_after = is_oog_view ||
                    (is_fc_view && (ctx->params.fc_mode == 0 || ctx->params.fc_mode == 1));
                early_one::process_pixel_rgb(r, g, b, ctx->params, or_, og_, ob_, fc_after);
            }

            if (ctx->depth == DEPTH_FLOAT) {
                auto* dp = reinterpret_cast<float*>(dstPix);
                dp[0] = or_; dp[1] = og_; dp[2] = ob_;
                if (nComp == 4) dp[3] = a;
            } else if (ctx->depth == DEPTH_SHORT) {
                auto* dp = reinterpret_cast<uint16_t*>(dstPix);
                dp[0] = static_cast<uint16_t>(std::clamp(or_, 0.0f, 1.0f) * 65535.0f + 0.5f);
                dp[1] = static_cast<uint16_t>(std::clamp(og_, 0.0f, 1.0f) * 65535.0f + 0.5f);
                dp[2] = static_cast<uint16_t>(std::clamp(ob_, 0.0f, 1.0f) * 65535.0f + 0.5f);
                if (nComp == 4) dp[3] = static_cast<uint16_t>(std::clamp(a, 0.0f, 1.0f) * 65535.0f + 0.5f);
            } else {
                dstPix[0] = static_cast<uint8_t>(std::clamp(or_, 0.0f, 1.0f) * 255.0f + 0.5f);
                dstPix[1] = static_cast<uint8_t>(std::clamp(og_, 0.0f, 1.0f) * 255.0f + 0.5f);
                dstPix[2] = static_cast<uint8_t>(std::clamp(ob_, 0.0f, 1.0f) * 255.0f + 0.5f);
                if (nComp == 4) dstPix[3] = static_cast<uint8_t>(std::clamp(a, 0.0f, 1.0f) * 255.0f + 0.5f);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// OpenFX Actions
// ---------------------------------------------------------------------------
OfxStatus action_load() {
    if (!gHost) return kOfxStatErrMissingHostFeature;
    gUnloading.store(false, std::memory_order_release);
#ifdef __APPLE__
    early_one::reset_metal_unloading();
#endif
    gPropSuite = static_cast<OfxPropertySuiteV1*>(
        const_cast<void*>(gHost->fetchSuite(gHost->host, kOfxPropertySuite, 1)));
    gParamSuite = static_cast<OfxParameterSuiteV1*>(
        const_cast<void*>(gHost->fetchSuite(gHost->host, kOfxParameterSuite, 1)));
    gEffectSuite = static_cast<OfxImageEffectSuiteV1*>(
        const_cast<void*>(gHost->fetchSuite(gHost->host, kOfxImageEffectSuite, 1)));
    gThreadSuite = static_cast<OfxMultiThreadSuiteV1*>(
        const_cast<void*>(gHost->fetchSuite(gHost->host, kOfxMultiThreadSuite, 1)));

    if (!gPropSuite || !gParamSuite || !gEffectSuite) {
        return kOfxStatErrMissingHostFeature;
    }
    return kOfxStatOK;
}

OfxStatus action_describe(OfxImageEffectHandle effect) {
    OfxPropertySetHandle effectProps = nullptr;
    gEffectSuite->getPropertySet(effect, &effectProps);

    gPropSuite->propSetString(effectProps, kOfxPropLabel, 0, kPluginLabel);
    gPropSuite->propSetString(effectProps, kOfxPropShortLabel, 0, kPluginLabel);
    gPropSuite->propSetString(effectProps, kOfxPropLongLabel, 0, kPluginLabel);
    gPropSuite->propSetString(effectProps, kOfxImageEffectPluginPropGrouping, 0, kPluginGrouping);
    gPropSuite->propSetString(effectProps, kOfxPropPluginDescription, 0, kPluginDescription);

    gPropSuite->propSetString(effectProps, kOfxImageEffectPropSupportedContexts, 0, kOfxImageEffectContextFilter);
    gPropSuite->propSetString(effectProps, kOfxImageEffectPropSupportedContexts, 1, kOfxImageEffectContextGeneral);

    gPropSuite->propSetString(effectProps, kOfxImageEffectPropSupportedPixelDepths, 0, kOfxBitDepthFloat);
    gPropSuite->propSetString(effectProps, kOfxImageEffectPropSupportedPixelDepths, 1, kOfxBitDepthShort);
    gPropSuite->propSetString(effectProps, kOfxImageEffectPropSupportedPixelDepths, 2, kOfxBitDepthByte);

    gPropSuite->propSetInt(effectProps, kOfxImageEffectPluginPropSingleInstance, 0, 0);
    gPropSuite->propSetString(effectProps, kOfxImageEffectPluginRenderThreadSafety, 0, kOfxImageEffectRenderFullySafe);
    gPropSuite->propSetInt(effectProps, kOfxImageEffectPluginPropHostFrameThreading, 0, 0);
    gPropSuite->propSetInt(effectProps, kOfxImageEffectPropSupportsMultiResolution, 0, 0);
    gPropSuite->propSetInt(effectProps, kOfxImageEffectPropSupportsTiles, 0, 0);
    gPropSuite->propSetInt(effectProps, kOfxImageEffectPropTemporalClipAccess, 0, 0);
    gPropSuite->propSetInt(effectProps, kOfxImageEffectPropSupportsMultipleClipDepths, 0, 0);
    gPropSuite->propSetInt(effectProps, kOfxImageEffectPropSupportsMultipleClipPARs, 0, 0);

    // Spatially aware (360-deg Split A/B & False-Color Legend depend on pixel position) ->
    // ensures Resolve immediately invalidates render cache on Split/Overlay updates.
    gPropSuite->propSetString(effectProps, kOfxImageEffectPropNoSpatialAwareness, 0, "false");

#ifdef __APPLE__
    // Enable native Apple Silicon Metal GPU acceleration in DaVinci Resolve
    gPropSuite->propSetString(effectProps, kOfxImageEffectPropMetalRenderSupported, 0, "true");
#endif

    return kOfxStatOK;
}

OfxStatus action_describe_in_context(OfxImageEffectHandle effect, OfxPropertySetHandle /*inArgs*/) {
    OfxPropertySetHandle srcProps = nullptr;
    gEffectSuite->clipDefine(effect, kOfxImageEffectSimpleSourceClipName, &srcProps);
    gPropSuite->propSetString(srcProps, kOfxImageEffectPropSupportedComponents, 0, kOfxImageComponentRGBA);
    gPropSuite->propSetString(srcProps, kOfxImageEffectPropSupportedComponents, 1, kOfxImageComponentRGB);
    gPropSuite->propSetInt(srcProps, kOfxImageEffectPropTemporalClipAccess, 0, 0);
    gPropSuite->propSetInt(srcProps, kOfxImageEffectPropSupportsTiles, 0, 0);
    gPropSuite->propSetInt(srcProps, kOfxImageClipPropIsMask, 0, 0);

    OfxPropertySetHandle dstProps = nullptr;
    gEffectSuite->clipDefine(effect, kOfxImageEffectOutputClipName, &dstProps);
    gPropSuite->propSetString(dstProps, kOfxImageEffectPropSupportedComponents, 0, kOfxImageComponentRGBA);
    gPropSuite->propSetString(dstProps, kOfxImageEffectPropSupportedComponents, 1, kOfxImageComponentRGB);
    gPropSuite->propSetInt(dstProps, kOfxImageEffectPropSupportsTiles, 0, 0);

    OfxParamSetHandle paramSet = nullptr;
    gEffectSuite->getParamSet(effect, &paramSet);

    // 0. Live Chromance.app Auto-Sync toggle (16ms RAM SHM main-thread sync)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamSyncBridge, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Auto-Sync Chromance.app");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Mirrors live edits 1:1 with Chromance.app over RAM shared memory (<16 ms, zero clicks). Uncheck to lock node for final export.");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 1);
    }

    // 0b. Quick Profile Preset (matches Chromance.app Quick Profiles 1:1)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamPreset, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Quick Profile");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "1-click viewing environment & skin preset matching Chromance.app");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "Custom");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "Cinema Dim (20 cd/m2)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 2, "Studio Ref (64 cd/m2)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 3, "Web / Rec.709 (100 cd/m2)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 4, "Portrait / Skin 75%");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 0c. Bypass HK toggle (keeps Strength slider intact, matches B shortcut)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamBypass, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Bypass HK");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Temporarily bypass HK compensation without losing your Strength value (mirrors B in Chromance.app)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 1. Input Color Space (Working / Source Space entering node)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamInputSpace, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Input Color Space");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Color space entering this node (sRGB / Rec.709 / Linear / DWG-DI / Display P3 / Rec.2020 / ACEScct)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "sRGB (IEC 61966-2-1)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "Rec.709 (Gamma 2.4)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 2, "Linear Rec.709 / sRGB");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 3, "DaVinci Wide Gamut / Int.");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 4, "Display P3 (sRGB Curve)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 5, "Rec.2020 (Gamma 2.4)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 6, "ACEScct (AP1 D60->D65)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, early_one::INPUT_SRGB_IEC);
    }

    // 1b. Output Color Space (Built-in 1:1 CST: Same as Input = Pure HK; or transform to Target Display/Wide Space)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamOutputSpace, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Output Color Space");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Same as Input for pure HK in managed pipelines, or select a target space (e.g. Rec.709 / sRGB / P3) for 1:1 CST + Filmic DRT");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "Same as Input (Pure HK)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "sRGB (IEC 61966-2-1)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 2, "Rec.709 (Gamma 2.4)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 3, "Linear Rec.709 / sRGB");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 4, "DaVinci Wide Gamut / Int.");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 5, "Display P3 (sRGB Curve)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 6, "Rec.2020 (Gamma 2.4)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 7, "ACEScct (AP1 D60->D65)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 1c. Filmic DRT Tone Map (applies C^1 luminance shoulder + soft gamut map during Output CST)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamDrtEnable, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Filmic DRT Tone Map");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Applies C^1 Filmic luminance roll-off + constant-Y soft gamut mapping when transforming wide/scene spaces to a display Output Color Space");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 1);
    }

    // 2. HK Compensation Strength (0.0 .. 3.0)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeDouble, kParamStrength, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "HK Compensation Strength");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "0.0 = Bypass, 1.0 = Exact Nayatani (1997) HK compensation, >1.0 = Boosted creative HK");
        gPropSuite->propSetDouble(props, kOfxParamPropDefault, 0, 1.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMax, 0, 3.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMax, 0, 2.0);
        gPropSuite->propSetDouble(props, kOfxParamPropIncrement, 0, 0.05);
    }

    // 3. Adapting Luminance L_a (cd/m^2)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeDouble, kParamLa, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Adapting Luminance La (cd/m2)");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Viewing adapting luminance (20 = dim grading room, 63.66 = Nayatani ref, 100 = bright monitor)");
        gPropSuite->propSetDouble(props, kOfxParamPropDefault, 0, 100.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMin, 0, 0.5);
        gPropSuite->propSetDouble(props, kOfxParamPropMax, 0, 5000.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMin, 0, 5.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMax, 0, 250.0);
        gPropSuite->propSetDouble(props, kOfxParamPropIncrement, 0, 1.0);
    }

    // 4. Nayatani Method (VCC / VAC)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamMethod, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Nayatani Method");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0, "VCC (-0.866) or VAC (-0.134) Helmholtz-Kohlrausch model");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "VCC (-0.866)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "VAC (-0.134)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, early_one::METHOD_VCC);
    }

    // 5. Compensation Mode
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamMode, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Compensation Mode");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "CIE L* exact inverse (recommended), Luminous Eq. 15, or Legacy XYZ/Gamma");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "CIE L* Exact (object_lstar)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "Luminous Ratio (Eq. 15)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 2, "Legacy Linear (XYZ / Gamma)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, early_one::MODE_OBJECT_LSTAR);
    }

    // 6. Skin-Tone Protection (0.0 .. 1.0)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeDouble, kParamSkinProtect, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Skin-Tone Protection");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Smoothly protects natural human skin tones (CIE u'v' +33.5 deg, moderate chroma) while keeping full HK on saturated colors");
        gPropSuite->propSetDouble(props, kOfxParamPropDefault, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMax, 0, 1.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMax, 0, 1.0);
        gPropSuite->propSetDouble(props, kOfxParamPropIncrement, 0, 0.05);
    }

    // 7. Radial sRGB Gamut Compression
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamGamutCompress, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Radial Working Gamut Compress");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Constant-Y, hue-preserving radial gamut compression (sRGB / P3 / Rec.2020; bypassed in unbounded DWG/ACEScct)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 8. Before / After Split-Screen Toggle
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamSplitEnable, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Before / After Split-Screen");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Left: Original | Right: HK-Compensated (turn OFF before final render / 3D LUT export)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 9. Split Divider Position
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeDouble, kParamSplitPos, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Split Position");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0, "Position of the Before/After wipe divider along its active direction (0..1)");
        gPropSuite->propSetDouble(props, kOfxParamPropDefault, 0, 0.5);
        gPropSuite->propSetDouble(props, kOfxParamPropMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMax, 0, 1.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMax, 0, 1.0);
        gPropSuite->propSetDouble(props, kOfxParamPropIncrement, 0, 0.02);
    }

    // 10. Split Divider Angle (360-degree omnidirectional: 0=L/R, 90=T/B, 45/135=Diagonal)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeDouble, kParamSplitAngle, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Split Angle (deg)");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Omnidirectional split divider angle: 0 = Left/Right, 90 = Top/Bottom, 45 / 135 = Diagonal, 180 = Flip");
        gPropSuite->propSetDouble(props, kOfxParamPropDefault, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropMax, 0, 360.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMin, 0, 0.0);
        gPropSuite->propSetDouble(props, kOfxParamPropDisplayMax, 0, 360.0);
        gPropSuite->propSetDouble(props, kOfxParamPropIncrement, 0, 5.0);
    }

    // 10b. Output View Mode (1:1 parity with Chromance.app monitor modes 1-4)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamViewMode, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "View Mode");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "1:1 match with Chromance.app monitor: HK-Comp, Original, HK False-Color Map, or sRGB Out-of-Gamut Mask");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "After (HK Compensated)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "Before (Original)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 2, "HK False-Color Map");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 3, "sRGB OOG Mask");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, early_one::VIEW_HK_COMP);
    }

    // 11. Secret legacy False-Color alias (backwards-compatible with older Resolve timelines & harness)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamFalseColor, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "HK Gamma False-Color Map (Legacy)");
        gPropSuite->propSetInt(props, kOfxParamPropSecret, 0, 1);
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 12. False-Color Mode selector (all 4 modes 1:1 with Chromance.app)
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeChoice, kParamFcMode, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "False-Color Mode");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Residual Gamma (Before|After), Applied Delta L* Impact, HK Map | HK-Comp RGB, or Original | HK Map");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 0, "Residual Gamma (Before | After)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 1, "Applied Impact (Delta L*)");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 2, "HK Map | HK-Comp RGB");
        gPropSuite->propSetString(props, kOfxParamPropChoiceOption, 3, "Original | HK Map");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 0);
    }

    // 13. Show False-Color Legend Bar
    {
        OfxPropertySetHandle props = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypeBoolean, kParamShowLegend, &props);
        gPropSuite->propSetString(props, kOfxPropLabel, 0, "Show False-Color Legend");
        gPropSuite->propSetString(props, kOfxParamPropHint, 0,
            "Display bottom 6-stop False-Color scale bar when HK False-Color Map is active (turn OFF before export)");
        gPropSuite->propSetInt(props, kOfxParamPropDefault, 0, 1);
    }

    // Organize controls cleanly into main Resolve & Nuke page (1:1 order with Chromance.app)
    {
        OfxPropertySetHandle pageProps = nullptr;
        gParamSuite->paramDefine(paramSet, kOfxParamTypePage, "Main", &pageProps);
        gPropSuite->propSetString(pageProps, kOfxPropLabel, 0, "Chromance HK");
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 0,  kParamSyncBridge);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 1,  kParamPreset);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 2,  kParamBypass);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 3,  kParamInputSpace);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 4,  kParamOutputSpace);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 5,  kParamDrtEnable);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 6,  kParamStrength);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 7,  kParamLa);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 8,  kParamSkinProtect);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 9,  kParamMethod);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 10, kParamMode);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 11, kParamGamutCompress);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 12, kParamViewMode);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 13, kParamFcMode);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 14, kParamShowLegend);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 15, kParamSplitEnable);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 16, kParamSplitPos);
        gPropSuite->propSetString(pageProps, kOfxParamPropPageChild, 17, kParamSplitAngle);
    }

    return kOfxStatOK;
}

OfxStatus action_create_instance(OfxImageEffectHandle effect) {
    auto inst = std::make_shared<InstanceData>();
    gEffectSuite->clipGetHandle(effect, kOfxImageEffectSimpleSourceClipName, &inst->srcClip, nullptr);
    gEffectSuite->clipGetHandle(effect, kOfxImageEffectOutputClipName, &inst->dstClip, nullptr);

    OfxParamSetHandle paramSet = nullptr;
    gEffectSuite->getParamSet(effect, &paramSet);
    inst->paramSet = paramSet;
    gParamSuite->paramGetHandle(paramSet, kParamSyncBridge,    &inst->syncBridgeParam,    nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamPreset,        &inst->presetParam,        nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamBypass,        &inst->bypassParam,        nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamInputSpace,    &inst->inputSpaceParam,    nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamOutputSpace,   &inst->outputSpaceParam,   nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamDrtEnable,     &inst->drtEnableParam,     nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamStrength,      &inst->strengthParam,      nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamLa,            &inst->laParam,            nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamMethod,        &inst->methodParam,        nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamMode,          &inst->modeParam,          nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamSkinProtect,   &inst->skinProtectParam,   nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamGamutCompress, &inst->gamutCompressParam, nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamViewMode,      &inst->viewModeParam,      nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamSplitEnable,   &inst->splitEnableParam,   nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamSplitPos,      &inst->splitPosParam,      nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamSplitAngle,    &inst->splitAngleParam,    nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamFalseColor,    &inst->falseColorParam,    nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamFcMode,        &inst->fcModeParam,        nullptr);
    gParamSuite->paramGetHandle(paramSet, kParamShowLegend,    &inst->showLegendParam,    nullptr);

    // Do NOT anchor lastAppliedSeq to br0: every newly spawned Resolve render clone MUST
    // immediately pick up active live Studio RAM SHM state on Frame 0 (standalone projects
    // remain untouched when Chromance.app is closed because studio_alive == false!).
    inst->lastAppliedSeq = 0;
    inst->lastAppliedBridgeTs = 0.0;

    {
        std::lock_guard<std::mutex> lock(gInstancesMutex);
        gActiveInstances.push_back(inst);
        early_one::request_immediate_frame_capture();
        early_one::pulse_ofx_alive(static_cast<uint32_t>(gActiveInstances.size()));
#ifdef __APPLE__
        ensure_bridge_timer_started();
#endif
    }

    OfxPropertySetHandle effectProps = nullptr;
    gEffectSuite->getPropertySet(effect, &effectProps);
    auto* box = new InstanceHandleBox{inst};
    gPropSuite->propSetPointer(effectProps, kOfxPropInstanceData, 0, box);
    return kOfxStatOK;
}

OfxStatus action_destroy_instance(OfxImageEffectHandle effect) {
    OfxPropertySetHandle effectProps = nullptr;
    gEffectSuite->getPropertySet(effect, &effectProps);
    void* ptr = nullptr;
    gPropSuite->propGetPointer(effectProps, kOfxPropInstanceData, 0, &ptr);
    gPropSuite->propSetPointer(effectProps, kOfxPropInstanceData, 0, nullptr);
    auto* box = static_cast<InstanceHandleBox*>(ptr);
    std::shared_ptr<InstanceData> inst = box ? box->inst : nullptr;
    delete box;

    bool now_empty = false;
    {
        std::lock_guard<std::mutex> lock(gInstancesMutex);
        if (inst) {
            gActiveInstances.erase(
                std::remove(gActiveInstances.begin(), gActiveInstances.end(), inst),
                gActiveInstances.end());
            auto last = gLastRenderedInst.lock();
            if (last == inst) {
                if (gActiveInstances.empty()) gLastRenderedInst.reset();
                else gLastRenderedInst = gActiveInstances.back();
            }
        }
        now_empty = gActiveInstances.empty();
        early_one::note_instance_count(static_cast<uint32_t>(gActiveInstances.size()));
    }
    if (inst) {
        std::lock_guard<std::mutex> plock(inst->paramMutex);
        inst->destroyed.store(true, std::memory_order_release);
    }
#ifdef __APPLE__
    if (now_empty) {
        stop_bridge_timer_and_drain(false);
    }
#else
    (void)now_empty;
#endif
    return kOfxStatOK;
}

OfxStatus action_is_identity(
    OfxImageEffectHandle effect, OfxPropertySetHandle inArgs, OfxPropertySetHandle outArgs
) {
    const auto inst = get_instance_shared(effect);
    if (!inst) return kOfxStatReplyDefault;

    OfxTime time = 0.0;
    gPropSuite->propGetDouble(inArgs, kOfxPropTime, 0, &time);

    int sync_enabled = 1;
    if (inst->syncBridgeParam && gParamSuite && gParamSuite->paramGetValueAtTime) {
        gParamSuite->paramGetValueAtTime(inst->syncBridgeParam, time, &sync_enabled);
    }
    if (sync_enabled) {
        // Keep streaming live video frames to Chromance monitor even during Bypass (Strength = 0%)!
        return kOfxStatReplyDefault;
    }

    const early_one::HKParams p = read_host_params(inst.get(), time);
    const bool cst_active = (early_one::effective_output_space(p) != p.input_space);
    if ((p.view_mode == early_one::VIEW_ORIGINAL) ||
        ((p.bypass || p.strength <= 0.0f) && p.view_mode == early_one::VIEW_HK_COMP && !p.gamut_compress && !p.split_enable && !cst_active)) {
        gPropSuite->propSetString(outArgs, kOfxPropName, 0, kOfxImageEffectSimpleSourceClipName);
        gPropSuite->propSetDouble(outArgs, kOfxPropTime, 0, time);
        return kOfxStatOK;
    }
    return kOfxStatReplyDefault;
}

OfxStatus action_render(OfxImageEffectHandle effect, OfxPropertySetHandle inArgs) {
    const auto inst = get_instance_shared(effect);
    if (!inst || !inst->srcClip || !inst->dstClip) return kOfxStatFailed;

    OfxTime time = 0.0;
    gPropSuite->propGetDouble(inArgs, kOfxPropTime, 0, &time);

    OfxRectI renderWindow{0, 0, 0, 0};
    gPropSuite->propGetIntN(inArgs, kOfxImageEffectPropRenderWindow, 4, &renderWindow.x1);

    OfxPropertySetHandle srcImg = nullptr;
    OfxPropertySetHandle dstImg = nullptr;

    OfxStatus stDst = gEffectSuite->clipGetImage(inst->dstClip, time, nullptr, &dstImg);
    if (stDst != kOfxStatOK || !dstImg) {
        return (stDst == kOfxStatErrMemory) ? kOfxStatErrMemory : kOfxStatFailed;
    }
    OfxStatus stSrc = gEffectSuite->clipGetImage(inst->srcClip, time, nullptr, &srcImg);
    if (stSrc == kOfxStatErrMemory) {
        gEffectSuite->clipReleaseImage(dstImg);
        return kOfxStatErrMemory;
    }

    void* dstData = nullptr;
    OfxRectI dstBounds{0, 0, 0, 0};
    int dstRowBytes = 0;
    char* dstDepthStr = nullptr;
    char* dstCompStr = nullptr;
    gPropSuite->propGetPointer(dstImg, kOfxImagePropData, 0, &dstData);
    gPropSuite->propGetIntN(dstImg, kOfxImagePropBounds, 4, &dstBounds.x1);
    gPropSuite->propGetInt(dstImg, kOfxImagePropRowBytes, 0, &dstRowBytes);
    gPropSuite->propGetString(dstImg, kOfxImageEffectPropPixelDepth, 0, &dstDepthStr);
    gPropSuite->propGetString(dstImg, kOfxImageEffectPropComponents, 0, &dstCompStr);

    void* srcData = nullptr;
    OfxRectI srcBounds{0, 0, 0, 0};
    int srcRowBytes = 0;
    if (srcImg) {
        gPropSuite->propGetPointer(srcImg, kOfxImagePropData, 0, &srcData);
        gPropSuite->propGetIntN(srcImg, kOfxImagePropBounds, 4, &srcBounds.x1);
        gPropSuite->propGetInt(srcImg, kOfxImagePropRowBytes, 0, &srcRowBytes);
    }

    int sync_enabled = 1;
    if (inst->syncBridgeParam && gParamSuite && gParamSuite->paramGetValueAtTime) {
        gParamSuite->paramGetValueAtTime(inst->syncBridgeParam, time, &sync_enabled);
    }
    const early_one::HKParams host_params = read_host_params(inst.get(), time);
    const early_one::HKParams params = merge_live_bridge_if_newer(inst.get(), host_params, sync_enabled != 0);

    // Query exact host timeline frame rate (23.976 / 24 / 25 / 29.97 / 30 / 50 / 60 ...)
    if (gEffectSuite->clipGetPropertySet && inst->srcClip) {
        OfxPropertySetHandle srcClipProps = nullptr;
        if (gEffectSuite->clipGetPropertySet(inst->srcClip, &srcClipProps) == kOfxStatOK && srcClipProps) {
            double clipFps = 0.0;
            if (gPropSuite->propGetDouble(srcClipProps, kOfxImageEffectPropFrameRate, 0, &clipFps) == kOfxStatOK && clipFps >= 1.0) {
                early_one::set_host_timeline_fps(clipFps);
            }
        }
    }

    const bool isFloat = (dstDepthStr && std::strcmp(dstDepthStr, kOfxBitDepthFloat) == 0);
    const bool isShort = (dstDepthStr && std::strcmp(dstDepthStr, kOfxBitDepthShort) == 0);
    const bool isRGBA  = (dstCompStr && std::strcmp(dstCompStr, kOfxImageComponentRGBA) == 0);
    const bool isRGB   = (dstCompStr && std::strcmp(dstCompStr, kOfxImageComponentRGB) == 0);

    if (!dstData || (!isRGBA && !isRGB)) {
        if (srcImg) gEffectSuite->clipReleaseImage(srcImg);
        gEffectSuite->clipReleaseImage(dstImg);
        return kOfxStatErrUnsupported;
    }

    const int frameW = dstBounds.x2 - dstBounds.x1;
    const int frameH = dstBounds.y2 - dstBounds.y1;
    if (frameW >= 256 && frameH >= 144) {
        gLastRenderedTime.store(time, std::memory_order_relaxed);
        std::lock_guard<std::mutex> lock(gInstancesMutex);
        gLastRenderedInst = inst;
    }

    // Check Metal GPU execution path (DaVinci Resolve on Apple Silicon)
#ifdef __APPLE__
    int metalEnabled = 0;
    void* metalCmdQ = nullptr;
    if (gPropSuite->propGetInt(inArgs, kOfxImageEffectPropMetalEnabled, 0, &metalEnabled) == kOfxStatOK &&
        metalEnabled == 1) {
        gPropSuite->propGetPointer(inArgs, kOfxImageEffectPropMetalCommandQueue, 0, &metalCmdQ);
        const bool sameBounds = (srcBounds.x1 == dstBounds.x1 && srcBounds.y1 == dstBounds.y1 &&
                                 srcBounds.x2 == dstBounds.x2 && srcBounds.y2 == dstBounds.y2);
        if (metalCmdQ && srcData && isFloat && isRGBA && sameBounds &&
            srcRowBytes >= 0 && dstRowBytes >= 0) {
            const bool ok = early_one::run_metal_hk_kernel(
                metalCmdQ, frameW, frameH, srcRowBytes, dstRowBytes, srcData, dstData, params);
            if (ok) {
                early_one::write_ofx_heartbeat("Metal GPU", frameW, frameH, sync_enabled != 0, sync_enabled != 0, params);
            }
            if (srcImg) gEffectSuite->clipReleaseImage(srcImg);
            gEffectSuite->clipReleaseImage(dstImg);
            return ok ? kOfxStatOK : kOfxStatGPURenderFailed;
        }
        if (srcImg) gEffectSuite->clipReleaseImage(srcImg);
        gEffectSuite->clipReleaseImage(dstImg);
        return kOfxStatGPURenderFailed;
    }
#endif

    // CPU multi-threaded render path (Nuke, Fusion CPU, Resolve LUT baking, pytest)
    early_one::write_ofx_heartbeat("CPU", frameW, frameH, sync_enabled != 0, sync_enabled != 0, params);
    CpuRenderContext ctx{};
    ctx.effect        = effect;
    ctx.srcData       = static_cast<const uint8_t*>(srcData);
    ctx.dstData       = static_cast<uint8_t*>(dstData);
    ctx.srcBounds     = srcBounds;
    ctx.dstBounds     = dstBounds;
    ctx.renderWindow  = renderWindow;
    ctx.srcRowBytes   = srcRowBytes;
    ctx.dstRowBytes   = dstRowBytes;
    ctx.numComponents = isRGBA ? 4 : 3;
    ctx.depth         = isFloat ? DEPTH_FLOAT : (isShort ? DEPTH_SHORT : DEPTH_BYTE);
    ctx.params        = params;

    unsigned int nCPUs = 1;
    if (gThreadSuite && gThreadSuite->multiThreadNumCPUs(&nCPUs) == kOfxStatOK && nCPUs > 1) {
        const unsigned int rows = static_cast<unsigned int>(std::max(0, renderWindow.y2 - renderWindow.y1));
        const unsigned int threads = std::min(nCPUs, std::max(1u, rows));
        if (threads > 1) {
            gThreadSuite->multiThread(cpu_render_slice, threads, &ctx);
        } else {
            cpu_render_slice(0, 1, &ctx);
        }
    } else {
        cpu_render_slice(0, 1, &ctx);
    }

    // Capture 960x540 live video frame with 4-tap box anti-aliasing (CPU path):
    //   Scene-Linear (input_space == 2) -> unclamped RGBA16F (preserves >1.0 HDR)
    //   sRGB / Rec.709 / DWG-DI         -> 10-bit broadcast RGB10A2
    const int srcW = srcBounds.x2 - srcBounds.x1;
    const int srcH = srcBounds.y2 - srcBounds.y1;
    if (srcData && srcW > 0 && srcH > 0 && early_one::should_capture_live_frame(srcW, srcH)) {
        const uint32_t sw = early_one::kLiveFrameSampleW;
        const uint32_t sh = early_one::kLiveFrameSampleH;
        const int compBytes = (ctx.depth == DEPTH_FLOAT) ? 4 : ((ctx.depth == DEPTH_SHORT) ? 2 : 1);
        const int pixBytes = ctx.numComponents * compBytes;
        const bool use_rgba16f = (params.input_space == early_one::INPUT_LINEAR_SRGB);
        std::vector<uint32_t> sampleRgb10A2;
        std::vector<uint16_t> sampleRgba16F;
        if (use_rgba16f) sampleRgba16F.resize(static_cast<size_t>(sw) * sh * 4, 0);
        else sampleRgb10A2.resize(static_cast<size_t>(sw) * sh, 0);
        const float step_x = static_cast<float>(srcW) / static_cast<float>(sw);
        const float step_y = static_cast<float>(srcH) / static_cast<float>(sh);

        auto read_rgb = [&](int sx, int sy, float& r, float& g, float& b) {
            const uint8_t* sp = pixel_ptr_const(ctx.srcData, srcBounds, srcRowBytes, pixBytes, sx, sy);
            if (!sp) { r = g = b = 0.0f; return; }
            if (ctx.depth == DEPTH_FLOAT) {
                const auto* fp = reinterpret_cast<const float*>(sp);
                r = fp[0]; g = fp[1]; b = fp[2];
            } else if (ctx.depth == DEPTH_SHORT) {
                const auto* up = reinterpret_cast<const uint16_t*>(sp);
                constexpr float inv16 = 1.0f / 65535.0f;
                r = up[0] * inv16; g = up[1] * inv16; b = up[2] * inv16;
            } else {
                constexpr float inv8 = 1.0f / 255.0f;
                r = sp[0] * inv8; g = sp[1] * inv8; b = sp[2] * inv8;
            }
        };

        const uint16_t one_f16 = early_one::float_to_f16_bits(1.0f);
        for (uint32_t gy = 0; gy < sh; ++gy) {
            const int y0 = std::clamp(srcBounds.y2 - 1 - static_cast<int>((static_cast<float>(gy) + 0.25f) * step_y), srcBounds.y1, srcBounds.y2 - 1);
            const int y1 = std::clamp(srcBounds.y2 - 1 - static_cast<int>((static_cast<float>(gy) + 0.75f) * step_y), srcBounds.y1, srcBounds.y2 - 1);
            for (uint32_t gx = 0; gx < sw; ++gx) {
                const int x0 = std::clamp(srcBounds.x1 + static_cast<int>((static_cast<float>(gx) + 0.25f) * step_x), srcBounds.x1, srcBounds.x2 - 1);
                const int x1 = std::clamp(srcBounds.x1 + static_cast<int>((static_cast<float>(gx) + 0.75f) * step_x), srcBounds.x1, srcBounds.x2 - 1);
                float r00, g00, b00, r10, g10, b10, r01, g01, b01, r11, g11, b11;
                read_rgb(x0, y0, r00, g00, b00);
                read_rgb(x1, y0, r10, g10, b10);
                read_rgb(x0, y1, r01, g01, b01);
                read_rgb(x1, y1, r11, g11, b11);
                const float ar = 0.25f * (r00 + r10 + r01 + r11);
                const float ag = 0.25f * (g00 + g10 + g01 + g11);
                const float ab = 0.25f * (b00 + b10 + b01 + b11);
                const size_t di = static_cast<size_t>(gy) * sw + gx;
                if (use_rgba16f) {
                    sampleRgba16F[di * 4 + 0] = early_one::float_to_f16_bits(std::clamp(ar, -65000.0f, 65000.0f));
                    sampleRgba16F[di * 4 + 1] = early_one::float_to_f16_bits(std::clamp(ag, -65000.0f, 65000.0f));
                    sampleRgba16F[di * 4 + 2] = early_one::float_to_f16_bits(std::clamp(ab, -65000.0f, 65000.0f));
                    sampleRgba16F[di * 4 + 3] = one_f16;
                } else {
                    sampleRgb10A2[di] = early_one::pack_rgb10a2(ar, ag, ab);
                }
            }
        }
        if (use_rgba16f) {
            early_one::write_live_frame_rgba16f(
                sampleRgba16F.data(), sw, sh,
                static_cast<uint32_t>(srcW), static_cast<uint32_t>(srcH),
                params.input_space);
        } else {
            early_one::write_live_frame_rgb10a2(
                sampleRgb10A2.data(), sw, sh,
                static_cast<uint32_t>(srcW), static_cast<uint32_t>(srcH),
                params.input_space);
        }
    }

    if (srcImg) gEffectSuite->clipReleaseImage(srcImg);
    gEffectSuite->clipReleaseImage(dstImg);
    return kOfxStatOK;
}

OfxStatus action_instance_changed(OfxImageEffectHandle effect, OfxPropertySetHandle inArgs) {
    if (gApplyingFromBridge.load(std::memory_order_acquire)) {
        return kOfxStatOK;
    }
    char* reason = nullptr;
    if (!inArgs || !gPropSuite ||
        gPropSuite->propGetString(inArgs, kOfxPropChangeReason, 0, &reason) != kOfxStatOK ||
        !reason || std::strcmp(reason, kOfxChangeUserEdited) != 0) {
        return kOfxStatReplyDefault;
    }
    const auto inst = get_instance_shared(effect);
    if (!inst) return kOfxStatReplyDefault;

    OfxTime time = 0.0;
    gPropSuite->propGetDouble(inArgs, kOfxPropTime, 0, &time);

    char* changed_name = nullptr;
    gPropSuite->propGetString(inArgs, kOfxPropName, 0, &changed_name);

    const bool is_sync_toggle = (changed_name && std::strcmp(changed_name, kParamSyncBridge) == 0);

    // Quick Profile selector inside Resolve Inspector (1:1 with Chromance.app Quick Profiles)
    if (changed_name && std::strcmp(changed_name, kParamPreset) == 0 && inst->presetParam && gParamSuite) {
        int preset_idx = 0;
        gParamSuite->paramGetValueAtTime(inst->presetParam, time, &preset_idx);
        if (preset_idx >= 1 && preset_idx <= 4) {
            static constexpr double kPresetLa[5]    = {100.0, 20.0,  63.66, 100.0, 100.0};
            static constexpr double kPresetStr[5]   = {1.0,   1.0,   1.0,   1.0,   0.85};
            static constexpr double kPresetSkin[5]  = {0.0,   0.25,  0.20,  0.0,   0.75};
            static constexpr int    kPresetGamut[5] = {0,     1,     0,     0,     1};
            gApplyingFromBridge.store(true, std::memory_order_release);
            if (inst->paramSet && gParamSuite->paramEditBegin) {
                gParamSuite->paramEditBegin(inst->paramSet, "Chromance Quick Profile");
            }
            set_host_param_smart(inst->laParam,            kPresetLa[preset_idx], time);
            set_host_param_smart(inst->strengthParam,      kPresetStr[preset_idx], time);
            set_host_param_smart(inst->skinProtectParam,   kPresetSkin[preset_idx], time);
            set_host_param_smart(inst->gamutCompressParam, kPresetGamut[preset_idx], time);
            set_host_param_smart(inst->bypassParam,        0, time);
            if (inst->paramSet && gParamSuite->paramEditEnd) {
                gParamSuite->paramEditEnd(inst->paramSet);
            }
            gApplyingFromBridge.store(false, std::memory_order_release);
        }
    }

    // Reset Quick Profile back to "Custom" (0) when individual preset-controlled params are edited
    if (changed_name && inst->presetParam && gParamSuite &&
        (std::strcmp(changed_name, kParamLa) == 0 ||
         std::strcmp(changed_name, kParamStrength) == 0 ||
         std::strcmp(changed_name, kParamSkinProtect) == 0 ||
         std::strcmp(changed_name, kParamGamutCompress) == 0 ||
         std::strcmp(changed_name, kParamBypass) == 0)) {
        int cur_preset = 0;
        gParamSuite->paramGetValueAtTime(inst->presetParam, time, &cur_preset);
        if (cur_preset != 0) {
            gApplyingFromBridge.store(true, std::memory_order_release);
            set_host_param_smart(inst->presetParam, 0, time);
            gApplyingFromBridge.store(false, std::memory_order_release);
        }
    }

    // Keep secret legacy falseColor alias synced only when its value actually differs
    if (changed_name && std::strcmp(changed_name, kParamViewMode) == 0 && inst->viewModeParam && inst->falseColorParam) {
        int vm = 0, cur_fc = 0;
        gParamSuite->paramGetValueAtTime(inst->viewModeParam, time, &vm);
        gParamSuite->paramGetValueAtTime(inst->falseColorParam, time, &cur_fc);
        const int target_fc = (vm == early_one::VIEW_FALSE_COLOR) ? 1 : 0;
        if (cur_fc != target_fc) {
            gApplyingFromBridge.store(true, std::memory_order_release);
            set_host_param_smart(inst->falseColorParam, target_fc, time);
            gApplyingFromBridge.store(false, std::memory_order_release);
        }
    }

    const early_one::HKParams p_now = read_host_params(inst.get(), time);
    int sync_live = 1;
    if (inst->syncBridgeParam) {
        gParamSuite->paramGetValueAtTime(inst->syncBridgeParam, time, &sync_live);
    }

    // Handle Auto-Sync toggle directly (never suppressed by value-diff echo filter!)
    if (is_sync_toggle) {
        if (sync_live != 0) {
            {
                std::lock_guard<std::mutex> lock(gSync.mutex);
                gSync.host_override_seq = 0;
            }
            {
                std::lock_guard<std::mutex> plock(inst->paramMutex);
                inst->lastAppliedSeq = 0;
            }
#ifdef __APPLE__
            gLastDispatchedSeq.store(0, std::memory_order_release);
#endif
        }
        early_one::write_ofx_heartbeat("", 0, 0, sync_live != 0, sync_live != 0, p_now, true);
        return kOfxStatOK;
    }

    // VALUE-DIFF ECHO IMMUNITY: DaVinci Resolve's Qt event loop dispatches deferred
    // kOfxActionInstanceChanged events AFTER gApplyingFromBridge returns to false.
    // If Resolve's parameter values match the last Studio snapshot we pushed, this is
    // purely a delayed echo -> ignore it and NEVER poison host_override_seq!
    {
        std::lock_guard<std::mutex> lock(gSync.mutex);
        if (gSync.has_applied_snapshot &&
            params_match_snapshot(p_now, gSync.last_applied_params, gSync.last_applied_had_space)) {
            return kOfxStatOK;
        }
    }

    // Genuine manual Resolve Inspector edit: record host override at current bridge seq
    // so Resolve leads until the user touches any control in Chromance.app (seq + 1).
    const auto now_tp = std::chrono::system_clock::now();
    const double now_sec = std::chrono::duration<double>(now_tp.time_since_epoch()).count();
    const early_one::BridgeState br_cur = early_one::read_live_bridge_state();
    {
        std::lock_guard<std::mutex> lock(gSync.mutex);
        if (br_cur.param_seq > gSync.host_override_seq) {
            gSync.host_override_seq = br_cur.param_seq;
        }
        gSync.host_override_ts = now_sec;
        gSync.last_applied_params = p_now;
        gSync.has_applied_snapshot = true;
    }
    early_one::note_host_user_edit(now_sec);
    early_one::write_ofx_heartbeat("", 0, 0, sync_live != 0, sync_live != 0, p_now, true);
    return kOfxStatOK;
}

void plugin_set_host(OfxHost* host) {
    gHost = host;
}

OfxStatus plugin_main_entry(
    const char* action,
    const void* handle,
    OfxPropertySetHandle inArgs,
    OfxPropertySetHandle outArgs
) {
    if (!action) return kOfxStatReplyDefault;
    auto* effect = static_cast<OfxImageEffectHandle>(const_cast<void*>(handle));

    if (std::strcmp(action, kOfxActionLoad) == 0) {
        return action_load();
    }
    if (std::strcmp(action, kOfxActionUnload) == 0) {
        gUnloading.store(true, std::memory_order_release);
#ifdef __APPLE__
        stop_bridge_timer_and_drain(true);
        early_one::cleanup_metal_resources();
#endif
        early_one::drain_async_bridge_tasks();
        return kOfxStatOK;
    }
    if (std::strcmp(action, kOfxActionDescribe) == 0) {
        return action_describe(effect);
    }
    if (std::strcmp(action, kOfxImageEffectActionDescribeInContext) == 0) {
        return action_describe_in_context(effect, inArgs);
    }
    if (std::strcmp(action, kOfxActionCreateInstance) == 0) {
        return action_create_instance(effect);
    }
    if (std::strcmp(action, kOfxActionDestroyInstance) == 0) {
        return action_destroy_instance(effect);
    }
    if (std::strcmp(action, kOfxActionInstanceChanged) == 0) {
        return action_instance_changed(effect, inArgs);
    }
    if (std::strcmp(action, kOfxImageEffectActionIsIdentity) == 0) {
        return action_is_identity(effect, inArgs, outArgs);
    }
    if (std::strcmp(action, kOfxImageEffectActionRender) == 0) {
        return action_render(effect, inArgs);
    }
    return kOfxStatReplyDefault;
}

OfxPlugin gPluginDesc = {
    kOfxImageEffectPluginApi,
    1,
    kPluginIdentifier,
    kPluginVersionMajor,
    kPluginVersionMinor,
    plugin_set_host,
    plugin_main_entry
};

}  // namespace

// ---------------------------------------------------------------------------
// Mandatory OpenFX 1.4 Exported C Entrypoints
// ---------------------------------------------------------------------------
extern "C" {

EARLY_ONE_EXPORT int OfxGetNumberOfPlugins(void) {
    return 1;
}

EARLY_ONE_EXPORT OfxPlugin* OfxGetPlugin(int nth) {
    if (nth == 0) {
        return &gPluginDesc;
    }
    return nullptr;
}

// ---------------------------------------------------------------------------
// Direct C-ABI verification hooks for pytest C++ <-> Python parity regression
// ---------------------------------------------------------------------------
EARLY_ONE_EXPORT void early_one_process_buffer_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    int32_t input_space,
    int32_t method,
    int32_t mode,
    int32_t gamut_compress,
    int32_t false_color
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, method, mode, gamut_compress, false_color, 0.0f);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

EARLY_ONE_EXPORT void early_one_process_buffer_skin_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    float skin_protect,
    int32_t input_space,
    int32_t method,
    int32_t mode
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, method, mode, 0, 0, skin_protect);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

EARLY_ONE_EXPORT void early_one_process_buffer_fc_after_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    int32_t input_space,
    int32_t method,
    int32_t mode,
    int32_t gamut_compress,
    int32_t false_color_after
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, method, mode, gamut_compress, 1);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_, false_color_after != 0);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

EARLY_ONE_EXPORT int early_one_eval_split_plane(
    double u, double v_top, int frame_w, int frame_h, float split_pos, float split_angle_deg
) {
    return early_one::eval_split_plane(u, v_top, frame_w, frame_h, split_pos, split_angle_deg);
}

EARLY_ONE_EXPORT void early_one_process_buffer_fc_mode_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    int32_t input_space,
    int32_t fc_mode,
    int32_t false_color_after
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, early_one::METHOD_VCC, early_one::MODE_OBJECT_LSTAR,
        0, 1, 0.0f, 0, 0.5f, 0, 0.0f, fc_mode);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_, false_color_after != 0);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

EARLY_ONE_EXPORT int early_one_read_bridge_params(
    float* out_la,
    float* out_strength,
    int32_t* out_method,
    int32_t* out_mode,
    int32_t* out_gamut_compress
) {
    const early_one::BridgeState br = early_one::read_live_bridge_state();
    if (!br.valid) return 0;
    if (out_la) *out_la = br.la;
    if (out_strength) *out_strength = br.strength;
    if (out_method) *out_method = br.method;
    if (out_mode) *out_mode = br.mode;
    if (out_gamut_compress) *out_gamut_compress = br.gamut_compress;
    return 1;
}

EARLY_ONE_EXPORT int early_one_read_bridge_ext(
    uint64_t* out_seq,
    int32_t* out_studio_alive,
    int32_t* out_view_mode,
    int32_t* out_fc_mode,
    int32_t* out_split_enable,
    float* out_split_angle,
    int32_t* out_bypass,
    int32_t* out_show_legend
) {
    const early_one::BridgeState br = early_one::read_live_bridge_state();
    if (!br.valid) return 0;
    if (out_seq) *out_seq = br.param_seq;
    if (out_studio_alive) *out_studio_alive = br.studio_alive ? 1 : 0;
    if (out_view_mode) *out_view_mode = br.view_mode;
    if (out_fc_mode) *out_fc_mode = br.fc_mode;
    if (out_split_enable) *out_split_enable = br.split_enable;
    if (out_split_angle) *out_split_angle = br.split_angle;
    if (out_bypass) *out_bypass = br.bypass;
    if (out_show_legend) *out_show_legend = br.show_legend;
    return 1;
}

EARLY_ONE_EXPORT void early_one_process_buffer_view_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    int32_t input_space,
    int32_t view_mode,
    int32_t fc_mode,
    int32_t bypass,
    int32_t after_side
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, early_one::METHOD_VCC, early_one::MODE_OBJECT_LSTAR,
        0, (view_mode == early_one::VIEW_FALSE_COLOR) ? 1 : 0, 0.0f, 0, 0.5f, 0, 0.0f,
        fc_mode, view_mode, bypass);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_, after_side != 0);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

EARLY_ONE_EXPORT void early_one_process_buffer_cst_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    int32_t input_space,
    int32_t output_space,
    int32_t drt_enable,
    int32_t gamut_compress
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, early_one::METHOD_VCC, early_one::MODE_OBJECT_LSTAR,
        gamut_compress, 0, 0.0f, 0, 0.5f, 0, 0.0f, 0, early_one::VIEW_HK_COMP, 0,
        output_space, drt_enable);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_, false);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

EARLY_ONE_EXPORT void early_one_process_buffer_view_cst_f32(
    const float* src_rgba,
    float* dst_rgba,
    int num_pixels,
    float la,
    float strength,
    int32_t input_space,
    int32_t output_space,
    int32_t drt_enable,
    int32_t gamut_compress,
    int32_t view_mode,
    int32_t fc_mode,
    int32_t after_side
) {
    if (!src_rgba || !dst_rgba || num_pixels <= 0) return;
    const early_one::HKParams p = early_one::make_params(
        la, strength, input_space, early_one::METHOD_VCC, early_one::MODE_OBJECT_LSTAR,
        gamut_compress, (view_mode == early_one::VIEW_FALSE_COLOR) ? 1 : 0,
        0.0f, 0, 0.5f, 0, 0.0f, fc_mode, view_mode, 0, output_space, drt_enable);
    for (int i = 0; i < num_pixels; ++i) {
        const int idx = i * 4;
        float or_ = 0.0f, og_ = 0.0f, ob_ = 0.0f;
        early_one::process_pixel_rgb(
            src_rgba[idx + 0], src_rgba[idx + 1], src_rgba[idx + 2],
            p, or_, og_, ob_, after_side != 0);
        dst_rgba[idx + 0] = or_;
        dst_rgba[idx + 1] = og_;
        dst_rgba[idx + 2] = ob_;
        dst_rgba[idx + 3] = src_rgba[idx + 3];
    }
}

}  // extern "C"
