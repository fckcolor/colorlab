#ifndef EARLY_ONE_BRIDGE_HPP
#define EARLY_ONE_BRIDGE_HPP

#include <fcntl.h>
#include <pwd.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <mutex>
#include <sstream>
#include <string>

#ifdef __APPLE__
#include <dispatch/dispatch.h>
#endif

#include "early_one_kernel.hpp"

namespace early_one {

struct BridgeState {
    bool valid = false;
    bool from_studio = false;
    bool studio_alive = false;  // True when RAM SHM control block shows live Studio PID (<5.5s)
    uint64_t param_seq = 0;     // Monotonic RAM SHM sequence number (0 for JSON fallback)
    uint32_t studio_pid = 0;    // Active Studio backend PID for session-change detection
    uint64_t ctrl_ino = 0;      // Control SHM inode for reset/recreation detection
    double updated_at = 0.0;
    float la = 100.0f;
    float strength = 1.0f;
    float skin_protect = 0.0f;
    float split_pos = 0.5f;
    float split_angle = 0.0f;
    int32_t method = METHOD_VCC;
    int32_t mode = MODE_OBJECT_LSTAR;
    int32_t gamut_compress = 0;
    int32_t input_space = -1;   // -1 = keep host plugin selector
    int32_t output_space = -2;  // -2 = unset, -1 = Same as Input, 0..6 = Output Space CST
    int32_t drt_enable = -1;    // -1 = keep host plugin toggle, 0/1 = Filmic DRT
    int32_t view_mode = -1;     // -1 = unset, 0=HK-Comp, 1=Original, 2=False-Color, 3=OOG Mask
    int32_t false_color = -1;   // -1 = keep host plugin toggle
    int32_t fc_mode = -1;       // -1 = keep host plugin selector (0..3)
    int32_t split_enable = -1;  // -1 = keep host plugin toggle
    int32_t show_legend = -1;   // -1 = keep host plugin toggle
    int32_t bypass = -1;        // -1 = keep host plugin toggle
    int32_t overlay_sync = 1;   // 1 = mirror View/FC/Split to Resolve, 0 = clean Resolve output
    bool has_split_angle = false;
};

namespace detail {

inline std::string resolve_home_dir() {
    if (const char* home = std::getenv("HOME")) {
        if (home[0] != '\0') return std::string(home);
    }
    if (struct passwd* pw = ::getpwuid(::getuid())) {
        if (pw->pw_dir && pw->pw_dir[0] != '\0') return std::string(pw->pw_dir);
    }
    return "";
}

inline bool stat_mtime(const std::string& path, time_t& sec, long& nsec, off_t& size) {
    struct stat sb{};
    if (::stat(path.c_str(), &sb) != 0) return false;
#ifdef __APPLE__
    sec = sb.st_mtimespec.tv_sec;
    nsec = sb.st_mtimespec.tv_nsec;
#else
    sec = sb.st_mtime;
    nsec = 0;
#endif
    size = sb.st_size;
    return true;
}

inline std::string resolve_best_bridge_path(time_t& out_sec, long& out_nsec, off_t& out_size) {
    if (const char* override_path = std::getenv("CHROMANCE_BRIDGE_PATH")) {
        if (override_path[0] != '\0') {
            std::string p(override_path);
            if (stat_mtime(p, out_sec, out_nsec, out_size)) return p;
            return "";
        }
    }
    if (const char* override_path = std::getenv("EARLY_ONE_BRIDGE_PATH")) {
        if (override_path[0] != '\0') {
            std::string p(override_path);
            if (stat_mtime(p, out_sec, out_nsec, out_size)) return p;
            return "";
        }
    }

    const std::string home = resolve_home_dir();
    const std::string primary = home.empty() ? "" : (home + "/.chromance/live_params.json");
    const std::string mirror = "/tmp/chromance_live_params.json";

    time_t s1 = 0, s2 = 0;
    long n1 = 0, n2 = 0;
    off_t sz1 = -1, sz2 = -1;
    const bool ok1 = !primary.empty() && stat_mtime(primary, s1, n1, sz1);
    const bool ok2 = stat_mtime(mirror, s2, n2, sz2);

    if (ok1 && ok2) {
        if (s2 > s1 || (s2 == s1 && n2 > n1)) {
            out_sec = s2; out_nsec = n2; out_size = sz2;
            return mirror;
        }
        out_sec = s1; out_nsec = n1; out_size = sz1;
        return primary;
    }
    if (ok1) {
        out_sec = s1; out_nsec = n1; out_size = sz1;
        return primary;
    }
    if (ok2) {
        out_sec = s2; out_nsec = n2; out_size = sz2;
        return mirror;
    }
    return "";
}

inline bool extract_json_number(const std::string& json, const char* key, double& out) {
    const std::string pattern = std::string("\"") + key + "\"";
    size_t pos = json.find(pattern);
    if (pos == std::string::npos) return false;
    pos = json.find(':', pos + pattern.size());
    if (pos == std::string::npos) return false;
    ++pos;
    while (pos < json.size() && (json[pos] == ' ' || json[pos] == '\t' || json[pos] == '\n' || json[pos] == '\r')) {
        ++pos;
    }
    if (pos >= json.size()) return false;
    char* endptr = nullptr;
    const double val = std::strtod(json.c_str() + pos, &endptr);
    if (endptr == json.c_str() + pos || !std::isfinite(val)) return false;
    out = val;
    return true;
}

inline bool extract_json_bool(const std::string& json, const char* key, bool& out) {
    const std::string pattern = std::string("\"") + key + "\"";
    size_t pos = json.find(pattern);
    if (pos == std::string::npos) return false;
    pos = json.find(':', pos + pattern.size());
    if (pos == std::string::npos) return false;
    ++pos;
    while (pos < json.size() && (json[pos] == ' ' || json[pos] == '\t' || json[pos] == '\n' || json[pos] == '\r')) {
        ++pos;
    }
    if (json.compare(pos, 4, "true") == 0) {
        out = true;
        return true;
    }
    if (json.compare(pos, 5, "false") == 0) {
        out = false;
        return true;
    }
    return false;
}

inline bool extract_json_string(const std::string& json, const char* key, std::string& out) {
    const std::string pattern = std::string("\"") + key + "\"";
    size_t pos = json.find(pattern);
    if (pos == std::string::npos) return false;
    pos = json.find(':', pos + pattern.size());
    if (pos == std::string::npos) return false;
    ++pos;
    while (pos < json.size() && (json[pos] == ' ' || json[pos] == '\t' || json[pos] == '\n' || json[pos] == '\r')) {
        ++pos;
    }
    if (pos >= json.size() || json[pos] != '"') return false;
    const size_t start = pos + 1;
    const size_t end = json.find('"', start);
    if (end == std::string::npos) return false;
    out = json.substr(start, end - start);
    return true;
}

inline BridgeState parse_bridge_json(const std::string& text) {
    BridgeState st{};
    double num = 0.0;
    std::string str;
    bool flag = false;
    int matched = 0;

    if (extract_json_number(text, "la", num) && num > 0.0) {
        st.la = static_cast<float>(std::clamp(num, 0.5, 5000.0));
        ++matched;
    }
    if (extract_json_number(text, "strength", num)) {
        st.strength = static_cast<float>(std::clamp(num, 0.0, 3.0));
        ++matched;
    }
    if (extract_json_number(text, "skin_protect", num)) {
        st.skin_protect = static_cast<float>(std::clamp(num, 0.0, 1.0));
        ++matched;
    }
    if (extract_json_number(text, "split_pos", num)) {
        st.split_pos = static_cast<float>(std::clamp(num, 0.0, 1.0));
    }
    if (extract_json_number(text, "split_angle", num)) {
        double a = std::fmod(num, 360.0);
        if (a < 0.0) a += 360.0;
        st.split_angle = static_cast<float>(a);
        st.has_split_angle = true;
    }
    if (extract_json_number(text, "fc_mode", num)) {
        st.fc_mode = static_cast<int32_t>(std::clamp(num, 0.0, 3.0));
    }
    if (extract_json_number(text, "view_mode", num)) {
        st.view_mode = static_cast<int32_t>(std::clamp(num, 0.0, 3.0));
    }
    if (extract_json_number(text, "param_seq", num) && num > 0.0) {
        st.param_seq = static_cast<uint64_t>(num);
    }
    if (extract_json_number(text, "updated_at", num)) {
        st.updated_at = num;
    }
    if (extract_json_string(text, "source", str)) {
        st.from_studio = (str == "CHROMANCE_STUDIO" || str == "EARLY_ONE_STUDIO");
    }
    if (extract_json_string(text, "method", str)) {
        if (str == "VAC") st.method = METHOD_VAC;
        else st.method = METHOD_VCC;
        ++matched;
    }
    if (extract_json_string(text, "mode", str)) {
        if (str == "luminous_ratio") st.mode = MODE_LUMINOUS_RATIO;
        else if (str == "legacy_linear") st.mode = MODE_LEGACY_LINEAR;
        else st.mode = MODE_OBJECT_LSTAR;
        ++matched;
    }
    if (extract_json_string(text, "gamut", str)) {
        st.gamut_compress = (str == "chroma_compress") ? 1 : 0;
        ++matched;
    } else if (extract_json_bool(text, "gamut_compress", flag)) {
        st.gamut_compress = flag ? 1 : 0;
        ++matched;
    }
    if (extract_json_string(text, "input_space", str)) {
        if (str == "srgb") st.input_space = INPUT_SRGB_IEC;
        else if (str == "rec709") st.input_space = INPUT_REC709_G24;
        else if (str == "linear") st.input_space = INPUT_LINEAR_SRGB;
        else if (str == "dwg") st.input_space = INPUT_DAVINCI_WG_INT;
        else if (str == "p3") st.input_space = INPUT_DISPLAY_P3;
        else if (str == "rec2020") st.input_space = INPUT_REC2020_G24;
        else if (str == "acescct") st.input_space = INPUT_ACESCCT;
    }
    if (extract_json_string(text, "output_space", str)) {
        if (str == "same") st.output_space = -1;
        else if (str == "srgb") st.output_space = INPUT_SRGB_IEC;
        else if (str == "rec709") st.output_space = INPUT_REC709_G24;
        else if (str == "linear") st.output_space = INPUT_LINEAR_SRGB;
        else if (str == "dwg") st.output_space = INPUT_DAVINCI_WG_INT;
        else if (str == "p3") st.output_space = INPUT_DISPLAY_P3;
        else if (str == "rec2020") st.output_space = INPUT_REC2020_G24;
        else if (str == "acescct") st.output_space = INPUT_ACESCCT;
    }
    if (extract_json_bool(text, "drt_enable", flag)) {
        st.drt_enable = flag ? 1 : 0;
    }
    if (extract_json_bool(text, "false_color", flag)) {
        st.false_color = flag ? 1 : 0;
        if (st.view_mode < 0) st.view_mode = flag ? VIEW_FALSE_COLOR : VIEW_HK_COMP;
    }
    if (extract_json_bool(text, "split_enable", flag)) {
        st.split_enable = flag ? 1 : 0;
    }
    if (extract_json_bool(text, "show_legend", flag)) {
        st.show_legend = flag ? 1 : 0;
    }
    if (extract_json_bool(text, "bypass", flag)) {
        st.bypass = flag ? 1 : 0;
    }
    if (extract_json_bool(text, "overlay_sync", flag)) {
        st.overlay_sync = flag ? 1 : 0;
    }

    st.valid = (matched > 0);
    return st;
}

inline void write_bytes_atomic(const std::string& path, const void* data, size_t nbytes) {
    if (path.empty() || !data || nbytes == 0) return;
    static std::atomic<uint64_t> s_tmp_counter{0};
    const uint64_t cid = s_tmp_counter.fetch_add(1, std::memory_order_relaxed);
    const std::string tmp = path + ".tmp." + std::to_string(static_cast<unsigned long>(::getpid())) + "." + std::to_string(cid);
    std::ofstream ofs(tmp, std::ios::out | std::ios::binary | std::ios::trunc);
    if (!ofs.is_open()) return;
    ofs.write(reinterpret_cast<const char*>(data), static_cast<std::streamsize>(nbytes));
    ofs.close();
    if (ofs.good()) {
        ::rename(tmp.c_str(), path.c_str());
    } else {
        ::unlink(tmp.c_str());
    }
}

inline void write_text_atomic(const std::string& path, const std::string& content) {
    write_bytes_atomic(path, content.data(), content.size());
}

}  // namespace detail

static constexpr uint32_t kLiveFrameSampleW = 960;
static constexpr uint32_t kLiveFrameSampleH = 540;
static constexpr const char* kDefaultShmFramePath = "/tmp/chromance_frame_v4.shm";
static constexpr const char* kDefaultCtrlShmPath  = "/tmp/chromance_ctrl_v1.shm";
static constexpr const char* kDefaultHbShmPath    = "/tmp/chromance_hb_v1.shm";
static constexpr const char* kChromancePluginVersion = "3.14.0";

// 128-byte Lock-Free Seqlock RAM Control Block (bit-exact with Python CTRL_SHM_FMT)
struct ShmControlBlock {
    char     magic[4];         // "CHCT"
    uint32_t version;          // 2 (v3.12+ adds output_space & drt_enable inside reserved bytes)
    uint64_t seq;              // Seqlock: odd = writing, even = committed; param_seq = seq / 2
    uint64_t studio_alive_ms;  // Epoch ms heartbeat from Chromance.app
    double   updated_at;       // Epoch sec of last edit
    uint32_t studio_pid;       // Chromance Python backend PID
    float    la;
    float    strength;
    float    skin_protect;
    float    split_pos;
    float    split_angle;
    int32_t  input_space;      // -1 = host, 0..6 = sRGB..ACEScct
    int32_t  method;           // 0=VCC, 1=VAC
    int32_t  mode;             // 0=object_lstar, 1=luminous_ratio, 2=legacy_linear
    int32_t  gamut_compress;   // 0/1
    int32_t  view_mode;        // 0=HK-Comp, 1=Original, 2=False-Color, 3=OOG Mask
    int32_t  fc_mode;          // 0=Residual, 1=Delta L*, 2=Map|Comp, 3=Orig|Map
    int32_t  split_enable;     // 0/1
    int32_t  show_legend;      // 0/1
    int32_t  bypass;           // 0/1
    int32_t  overlay_sync;     // 0/1
    int32_t  output_space;     // -1 = Same as Input (Pure HK), 0..6 = Output Space CST
    int32_t  drt_enable;       // 0 = off, 1 = C^1 Filmic DRT + Soft Constant-Y Gamut Map
    uint8_t  reserved[24];
};
static_assert(sizeof(ShmControlBlock) == 128, "ShmControlBlock must be 128 bytes");

// 128-byte Lock-Free Seqlock RAM Heartbeat Block (bit-exact with Python HB_SHM_FMT)
// Zero SSD I/O on DaVinci Resolve's main thread -> sub-20ms SYNC round-trip!
struct ShmHeartbeatBlock {
    char     magic[4];           // "CHHB"
    uint32_t version;            // 1
    uint64_t seq;                // Seqlock: odd = writing, even = committed
    double   last_render_at;     // Epoch sec
    double   applied_bridge_ts;  // Epoch sec
    uint64_t applied_bridge_seq; // Monotonic param_seq confirmed applied by Resolve
    double   last_host_edit_at;  // Epoch sec of genuine manual Resolve Inspector edit
    float    timeline_fps;
    float    resolve_fps;
    float    la;
    float    strength;
    float    skin_protect;
    float    split_pos;
    float    split_angle;
    int32_t  width;
    int32_t  height;
    int32_t  input_space;
    int32_t  output_space;
    int32_t  method;
    int32_t  mode;
    int32_t  view_mode;
    int32_t  fc_mode;
    uint32_t flags;              // b0=en, b1=sync, b2=gamut, b3=split, b4=legend, b5=bypass, b6=drt, b7=metal
    uint32_t host_pid;
    char     plugin_version[12]; // Null-terminated SemVer e.g. "3.12.0"
};
static_assert(sizeof(ShmHeartbeatBlock) == 128, "ShmHeartbeatBlock must be 128 bytes");

enum ShmPixelFormat : uint32_t {
    SHM_FMT_RGB32F  = 0,
    SHM_FMT_RGBA16F = 1,
    SHM_FMT_RGB10A2 = 2,
};

struct LiveFrameHeader {
    char     magic[4];     // "CHFR"
    uint32_t version;      // 1
    uint32_t sample_w;
    uint32_t sample_h;
    uint32_t full_w;
    uint32_t full_h;
    int32_t  input_space;  // InputSpace enum
    uint32_t reserved;
    double   timestamp;
};
static_assert(sizeof(LiveFrameHeader) == 40, "LiveFrameHeader must be 40 bytes");

struct ShmFrameHeader {
    char     magic[4];         // "CHSM"
    uint32_t version;          // 4 (64-byte header with atomic alive_epoch_ms)
    uint64_t seq;              // Seqlock: odd = writing, even = valid & complete
    uint32_t sample_w;
    uint32_t sample_h;
    uint32_t full_w;
    uint32_t full_h;
    int32_t  input_space;
    uint32_t pixel_format;     // 0 = RGB32F, 1 = RGBA16F, 2 = RGB10A2
    double   timestamp;        // Wall-clock render time of this frame
    uint64_t alive_epoch_ms;   // Atomic node-presence heartbeat (ms); expires naturally after 3.5s
    uint32_t active_instances; // Count of live Chromance HK nodes attached in host
    uint32_t host_pid;         // Host process PID (DaVinci Resolve / Nuke) for instant quit detection
};
static_assert(sizeof(ShmFrameHeader) == 64, "ShmFrameHeader must be 64 bytes");

static constexpr size_t kShmMaxPayloadBytes =
    static_cast<size_t>(kLiveFrameSampleW) * kLiveFrameSampleH * 4 * sizeof(uint16_t);
static constexpr size_t kShmTotalBytes = sizeof(ShmFrameHeader) + kShmMaxPayloadBytes;

inline uint16_t float_to_f16_bits(float f) {
#if defined(__aarch64__) || defined(__FLT16_MANT_DIG__)
    __fp16 h = static_cast<__fp16>(f);
    uint16_t bits = 0;
    std::memcpy(&bits, &h, sizeof(bits));
    return bits;
#else
    uint32_t x = 0;
    std::memcpy(&x, &f, sizeof(x));
    uint32_t sign = (x >> 16) & 0x8000u;
    int32_t exp = static_cast<int32_t>((x >> 23) & 0xFFu) - 127 + 15;
    uint32_t mant = x & 0x007FFFFFu;
    if (exp <= 0) return static_cast<uint16_t>(sign);
    if (exp >= 31) return static_cast<uint16_t>(sign | 0x7C00u);
    return static_cast<uint16_t>(sign | (static_cast<uint32_t>(exp) << 10) | (mant >> 13));
#endif
}

inline float f16_bits_to_float(uint16_t bits) {
#if defined(__aarch64__) || defined(__FLT16_MANT_DIG__)
    __fp16 h;
    std::memcpy(&h, &bits, sizeof(h));
    return static_cast<float>(h);
#else
    uint32_t sign = (static_cast<uint32_t>(bits & 0x8000u)) << 16;
    uint32_t exp = (bits >> 10) & 0x1Fu;
    uint32_t mant = bits & 0x03FFu;
    uint32_t out = 0;
    if (exp == 0) out = sign;
    else if (exp == 31) out = sign | 0x7F800000u | (mant << 13);
    else out = sign | ((exp + 112u) << 23) | (mant << 13);
    float f = 0.0f;
    std::memcpy(&f, &out, sizeof(f));
    return f;
#endif
}

namespace detail {

// Single shared mutex protecting all SHM frame header + payload mutations across RGB10A2/RGBA16F/RGB32F/pulse
inline std::mutex& frame_shm_write_mutex() {
    static std::mutex s_mu;
    return s_mu;
}

#ifdef __APPLE__
// Private serial utility queue + dispatch group for async JSON mirror writes (drainable on kOfxActionUnload!)
inline dispatch_queue_t hb_json_queue() {
    static dispatch_queue_t s_q = []() {
        dispatch_queue_attr_t attr = dispatch_queue_attr_make_with_qos_class(
            DISPATCH_QUEUE_SERIAL, QOS_CLASS_UTILITY, 0);
        return dispatch_queue_create("com.chromance.ofx.hb_json", attr);
    }();
    return s_q;
}
inline dispatch_group_t hb_json_group() {
    static dispatch_group_t s_g = dispatch_group_create();
    return s_g;
}
#endif

inline void* map_frame_shm() {
    static std::mutex s_shm_mutex;
    static void* s_mapped = nullptr;
    static std::string s_mapped_path;
    static ino_t s_mapped_ino = 0;

    std::lock_guard<std::mutex> lock(s_shm_mutex);
    std::string path = kDefaultShmFramePath;
    if (const char* env_path = std::getenv("CHROMANCE_SHM_PATH")) {
        if (env_path[0] != '\0') path = env_path;
    }
    struct stat cur_sb{};
    const bool exists = (::stat(path.c_str(), &cur_sb) == 0);
    if (s_mapped && s_mapped_path == path && exists && cur_sb.st_ino == s_mapped_ino &&
        static_cast<size_t>(cur_sb.st_size) >= kShmTotalBytes) {
        return s_mapped;
    }

    int fd = ::open(path.c_str(), O_CREAT | O_RDWR, 0600);
    if (fd < 0) return nullptr;
    ::fchmod(fd, 0600);

    struct stat sb{};
    if (::fstat(fd, &sb) != 0) {
        ::close(fd);
        return nullptr;
    }
    if (static_cast<size_t>(sb.st_size) < kShmTotalBytes) {
        if (::ftruncate(fd, static_cast<off_t>(kShmTotalBytes)) != 0) {
            ::close(fd);
            return nullptr;
        }
    }
    void* ptr = ::mmap(nullptr, kShmTotalBytes, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    ::close(fd);
    if (ptr == MAP_FAILED || !ptr) return nullptr;

    if (s_mapped) {
        ::munmap(s_mapped, kShmTotalBytes);
    }
    s_mapped = ptr;
    s_mapped_path = path;
    s_mapped_ino = sb.st_ino;
    return s_mapped;
}

}  // namespace detail

inline uint32_t pack_rgb10a2(float r, float g, float b) {
    const uint32_t ir = static_cast<uint32_t>(std::clamp(r, 0.0f, 1.0f) * 1023.0f + 0.5f);
    const uint32_t ig = static_cast<uint32_t>(std::clamp(g, 0.0f, 1.0f) * 1023.0f + 0.5f);
    const uint32_t ib = static_cast<uint32_t>(std::clamp(b, 0.0f, 1.0f) * 1023.0f + 0.5f);
    return (ir & 0x3FFu) | ((ig & 0x3FFu) << 10) | ((ib & 0x3FFu) << 20) | (3u << 30);
}

inline std::atomic<double>& resolve_fps_store() {
    static std::atomic<double> s_val{0.0};
    return s_val;
}

inline uint64_t now_epoch_ms() {
    const auto now_tp = std::chrono::system_clock::now();
    return static_cast<uint64_t>(
        std::chrono::duration_cast<std::chrono::milliseconds>(now_tp.time_since_epoch()).count()
    );
}

inline std::atomic<bool>& force_capture_flag() {
    static std::atomic<bool> s_force{true};
    return s_force;
}

inline void request_immediate_frame_capture() {
    force_capture_flag().store(true, std::memory_order_release);
}

inline void pulse_ofx_alive(uint32_t active_count) {
    std::lock_guard<std::mutex> lock(detail::frame_shm_write_mutex());
    if (void* base = detail::map_frame_shm()) {
        auto* hdr = reinterpret_cast<ShmFrameHeader*>(base);
        if (hdr->magic[0] != 'C' || hdr->magic[1] != 'H' || hdr->magic[2] != 'S' || hdr->magic[3] != 'M') {
            hdr->magic[0] = 'C'; hdr->magic[1] = 'H'; hdr->magic[2] = 'S'; hdr->magic[3] = 'M';
            hdr->version = 4;
        }
        auto* alive_at = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->alive_epoch_ms);
        auto* inst_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->active_instances);
        auto* pid_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->host_pid);
        pid_at->store(static_cast<uint32_t>(::getpid()), std::memory_order_release);
        inst_at->store(active_count, std::memory_order_release);
        if (active_count > 0) {
            alive_at->store(now_epoch_ms(), std::memory_order_release);
        }
    }
}

inline void note_instance_count(uint32_t active_count) {
    // Update active_instances WITHOUT slamming alive_epoch_ms = 0!
    // Prevents flicker when DaVinci Resolve tears down temporary render clones during playback;
    // truly removed nodes expire cleanly after the 3.5s grace window.
    pulse_ofx_alive(active_count);
}

inline void mark_ofx_offline() {
    std::lock_guard<std::mutex> lock(detail::frame_shm_write_mutex());
    if (void* base = detail::map_frame_shm()) {
        auto* hdr = reinterpret_cast<ShmFrameHeader*>(base);
        auto* alive_at = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->alive_epoch_ms);
        auto* inst_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->active_instances);
        inst_at->store(0u, std::memory_order_release);
        alive_at->store(0ULL, std::memory_order_release);
    }
}

inline bool is_test_frame_override_active() {
    const char* a = std::getenv("CHROMANCE_SHM_PATH");
    const char* b = std::getenv("CHROMANCE_FRAME_PATH");
    const char* c = std::getenv("EARLY_ONE_FRAME_PATH");
    return (a && a[0] != '\0') || (b && b[0] != '\0') || (c && c[0] != '\0');
}

inline std::atomic<double>& host_timeline_fps_store() {
    static std::atomic<double> s_tl_fps{0.0};
    return s_tl_fps;
}

inline std::atomic<double>& host_user_edit_ts_store() {
    static std::atomic<double> s_edit_ts{0.0};
    return s_edit_ts;
}

inline std::atomic<double>& applied_bridge_ts_store() {
    static std::atomic<double> s_applied_ts{0.0};
    return s_applied_ts;
}

inline std::atomic<uint64_t>& applied_bridge_seq_store() {
    static std::atomic<uint64_t> s_applied_seq{0};
    return s_applied_seq;
}

inline void note_host_user_edit(double now_sec) {
    host_user_edit_ts_store().store(now_sec, std::memory_order_release);
}

inline void note_bridge_applied(double bridge_ts, uint64_t bridge_seq = 0) {
    double prev = applied_bridge_ts_store().load(std::memory_order_relaxed);
    if (bridge_ts > prev) {
        applied_bridge_ts_store().store(bridge_ts, std::memory_order_release);
    }
    if (bridge_seq > 0) {
        uint64_t prev_s = applied_bridge_seq_store().load(std::memory_order_relaxed);
        if (bridge_seq > prev_s) {
            applied_bridge_seq_store().store(bridge_seq, std::memory_order_release);
        }
    }
}

inline void reset_applied_bridge_seq() {
    applied_bridge_seq_store().store(0ULL, std::memory_order_release);
    applied_bridge_ts_store().store(0.0, std::memory_order_release);
}

inline void drain_async_bridge_tasks() {
#ifdef __APPLE__
    dispatch_group_wait(detail::hb_json_group(), dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC));
#endif
}

inline void set_host_timeline_fps(double fps) {
    if (fps >= 1.0 && fps <= 240.0) {
        host_timeline_fps_store().store(fps, std::memory_order_relaxed);
    }
}

inline bool should_capture_live_frame(int frame_w = 0, int frame_h = 0) {
    // Filter out tiny DaVinci Resolve Effect Library thumbnail previews (unless in unit tests)
    if (frame_w > 0 && frame_h > 0 && !is_test_frame_override_active()) {
        if (frame_w < 256 || frame_h < 144) {
            return false;
        }
    }
    static std::mutex s_cap_mutex;
    static double s_last_cap = 0.0;
    static double s_last_steady = 0.0;
    static double s_ema_fps = 0.0;
    static int s_last_w = 0;
    static int s_last_h = 0;
    const auto now_tp = std::chrono::steady_clock::now();
    const double now_sec = std::chrono::duration<double>(now_tp.time_since_epoch()).count();
    std::lock_guard<std::mutex> lock(s_cap_mutex);
    if (s_last_steady > 0.0) {
        const double dt = now_sec - s_last_steady;
        if (dt >= 0.004 && dt <= 0.5) {
            const double inst = 1.0 / dt;
            s_ema_fps = (s_ema_fps <= 0.0) ? inst : (0.82 * s_ema_fps + 0.18 * inst);
            resolve_fps_store().store(s_ema_fps, std::memory_order_relaxed);
        } else if (dt > 0.5) {
            s_ema_fps = 0.0;
            resolve_fps_store().store(0.0, std::memory_order_relaxed);
        }
    }
    s_last_steady = now_sec;
    const bool forced = force_capture_flag().exchange(false, std::memory_order_acq_rel);
    const bool dims_changed = (frame_w > 0 && frame_h > 0 && (frame_w != s_last_w || frame_h != s_last_h));
    // Lock capture pacing strictly to host timeline frame rate (no hardcoded 60 FPS!)
    const double tl_fps = host_timeline_fps_store().load(std::memory_order_relaxed);
    const double gate_sec = (tl_fps >= 1.0) ? std::max(0.004, 0.85 / tl_fps) : 0.004;
    if (!forced && !dims_changed && (now_sec - s_last_cap < gate_sec)) {
        return false;
    }
    s_last_cap = now_sec;
    if (frame_w > 0 && frame_h > 0) {
        s_last_w = frame_w;
        s_last_h = frame_h;
    }
    return true;
}

inline void write_live_frame_rgb10a2(
    const uint32_t* rgb10a2,
    uint32_t sample_w,
    uint32_t sample_h,
    uint32_t full_w,
    uint32_t full_h,
    int32_t input_space
) {
    if (!rgb10a2 || sample_w == 0 || sample_h == 0) return;

    const auto now_tp = std::chrono::system_clock::now();
    const double now_sec = std::chrono::duration<double>(now_tp.time_since_epoch()).count();
    const size_t n_pix = static_cast<size_t>(sample_w) * sample_h;
    const size_t payload_bytes = n_pix * sizeof(uint32_t);

    // Explicit legacy file override path (used by pytest unit tests)
    const char* override_fr = std::getenv("CHROMANCE_FRAME_PATH");
    if (!override_fr || override_fr[0] == '\0') {
        override_fr = std::getenv("EARLY_ONE_FRAME_PATH");
    }
    if (override_fr && override_fr[0] != '\0') {
        LiveFrameHeader hdr{};
        hdr.magic[0] = 'C'; hdr.magic[1] = 'H'; hdr.magic[2] = 'F'; hdr.magic[3] = 'R';
        hdr.version = 1;
        hdr.sample_w = sample_w; hdr.sample_h = sample_h;
        hdr.full_w = full_w;     hdr.full_h = full_h;
        hdr.input_space = input_space;
        hdr.reserved = 0;
        hdr.timestamp = now_sec;
        const size_t f32_bytes = n_pix * 3 * sizeof(float);
        std::string blob(sizeof(LiveFrameHeader) + f32_bytes, '\0');
        std::memcpy(&blob[0], &hdr, sizeof(LiveFrameHeader));
        auto* dst = reinterpret_cast<float*>(&blob[sizeof(LiveFrameHeader)]);
        constexpr float inv10 = 1.0f / 1023.0f;
        for (size_t i = 0; i < n_pix; ++i) {
            const uint32_t p = rgb10a2[i];
            dst[i * 3 + 0] = static_cast<float>(p & 0x3FFu) * inv10;
            dst[i * 3 + 1] = static_cast<float>((p >> 10) & 0x3FFu) * inv10;
            dst[i * 3 + 2] = static_cast<float>((p >> 20) & 0x3FFu) * inv10;
        }
        detail::write_bytes_atomic(override_fr, blob.data(), blob.size());
        return;
    }

    // Fast path: 10-bit broadcast RGB10A2 into Lock-Free Seqlock RAM SHM (2.07 MB -> 60+ FPS!)
    if (payload_bytes <= kShmMaxPayloadBytes) {
        std::lock_guard<std::mutex> lock(detail::frame_shm_write_mutex());
        if (void* base = detail::map_frame_shm()) {
            auto* hdr = reinterpret_cast<ShmFrameHeader*>(base);
            auto* seq_atomic = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->seq);
            uint64_t cur = seq_atomic->load(std::memory_order_relaxed);
            if (cur & 1ULL) ++cur;
            seq_atomic->store(cur + 1ULL, std::memory_order_relaxed);
            std::atomic_thread_fence(std::memory_order_acq_rel);

            hdr->magic[0] = 'C'; hdr->magic[1] = 'H'; hdr->magic[2] = 'S'; hdr->magic[3] = 'M';
            hdr->version = 4;
            hdr->sample_w = sample_w; hdr->sample_h = sample_h;
            hdr->full_w = full_w;     hdr->full_h = full_h;
            hdr->input_space = input_space;
            hdr->pixel_format = SHM_FMT_RGB10A2;
            hdr->timestamp = now_sec;
            std::memcpy(reinterpret_cast<uint8_t*>(base) + sizeof(ShmFrameHeader), rgb10a2, payload_bytes);

            auto* alive_at = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->alive_epoch_ms);
            auto* inst_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->active_instances);
            auto* pid_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->host_pid);
            pid_at->store(static_cast<uint32_t>(::getpid()), std::memory_order_release);
            // Do not resurrect active_instances if last node was already destroyed while GPU ran
            if (inst_at->load(std::memory_order_acquire) > 0) {
                alive_at->store(now_epoch_ms(), std::memory_order_release);
            }
            seq_atomic->store(cur + 2ULL, std::memory_order_release);
            return;
        }
    }
}

inline void write_live_frame_rgba16f(
    const uint16_t* rgba_f16,
    uint32_t sample_w,
    uint32_t sample_h,
    uint32_t full_w,
    uint32_t full_h,
    int32_t input_space
) {
    if (!rgba_f16 || sample_w == 0 || sample_h == 0) return;

    const auto now_tp = std::chrono::system_clock::now();
    const double now_sec = std::chrono::duration<double>(now_tp.time_since_epoch()).count();
    const size_t n_pix = static_cast<size_t>(sample_w) * sample_h;
    const size_t payload_bytes = n_pix * 4 * sizeof(uint16_t);

    // Explicit legacy file override path (used by pytest unit tests)
    const char* override_fr = std::getenv("CHROMANCE_FRAME_PATH");
    if (!override_fr || override_fr[0] == '\0') {
        override_fr = std::getenv("EARLY_ONE_FRAME_PATH");
    }
    if (override_fr && override_fr[0] != '\0') {
        LiveFrameHeader hdr{};
        hdr.magic[0] = 'C'; hdr.magic[1] = 'H'; hdr.magic[2] = 'F'; hdr.magic[3] = 'R';
        hdr.version = 1;
        hdr.sample_w = sample_w; hdr.sample_h = sample_h;
        hdr.full_w = full_w;     hdr.full_h = full_h;
        hdr.input_space = input_space;
        hdr.reserved = 0;
        hdr.timestamp = now_sec;
        const size_t f32_bytes = n_pix * 3 * sizeof(float);
        std::string blob(sizeof(LiveFrameHeader) + f32_bytes, '\0');
        std::memcpy(&blob[0], &hdr, sizeof(LiveFrameHeader));
        auto* dst = reinterpret_cast<float*>(&blob[sizeof(LiveFrameHeader)]);
        for (size_t i = 0; i < n_pix; ++i) {
            dst[i * 3 + 0] = f16_bits_to_float(rgba_f16[i * 4 + 0]);
            dst[i * 3 + 1] = f16_bits_to_float(rgba_f16[i * 4 + 1]);
            dst[i * 3 + 2] = f16_bits_to_float(rgba_f16[i * 4 + 2]);
        }
        detail::write_bytes_atomic(override_fr, blob.data(), blob.size());
        return;
    }

    // Fast path: Lock-free Seqlock Memory-Mapped Shared Memory in RAM (960x540 RGBA16F, ZERO SSD writes!)
    if (payload_bytes <= kShmMaxPayloadBytes) {
        std::lock_guard<std::mutex> lock(detail::frame_shm_write_mutex());
        if (void* base = detail::map_frame_shm()) {
            auto* hdr = reinterpret_cast<ShmFrameHeader*>(base);
            auto* seq_atomic = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->seq);
            uint64_t cur = seq_atomic->load(std::memory_order_relaxed);
            if (cur & 1ULL) ++cur;
            seq_atomic->store(cur + 1ULL, std::memory_order_relaxed);
            std::atomic_thread_fence(std::memory_order_acq_rel);

            hdr->magic[0] = 'C'; hdr->magic[1] = 'H'; hdr->magic[2] = 'S'; hdr->magic[3] = 'M';
            hdr->version = 4;
            hdr->sample_w = sample_w; hdr->sample_h = sample_h;
            hdr->full_w = full_w;     hdr->full_h = full_h;
            hdr->input_space = input_space;
            hdr->pixel_format = SHM_FMT_RGBA16F;
            hdr->timestamp = now_sec;
            std::memcpy(reinterpret_cast<uint8_t*>(base) + sizeof(ShmFrameHeader), rgba_f16, payload_bytes);

            auto* alive_at = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->alive_epoch_ms);
            auto* inst_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->active_instances);
            auto* pid_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->host_pid);
            pid_at->store(static_cast<uint32_t>(::getpid()), std::memory_order_release);
            if (inst_at->load(std::memory_order_acquire) > 0) {
                alive_at->store(now_epoch_ms(), std::memory_order_release);
            }
            seq_atomic->store(cur + 2ULL, std::memory_order_release);
            return;
        }
    }
}

inline void write_live_frame_rgb_f32(
    const float* rgb_f32,
    uint32_t sample_w,
    uint32_t sample_h,
    uint32_t full_w,
    uint32_t full_h,
    int32_t input_space
) {
    if (!rgb_f32 || sample_w == 0 || sample_h == 0) return;

    const auto now_tp = std::chrono::system_clock::now();
    const double now_sec = std::chrono::duration<double>(now_tp.time_since_epoch()).count();
    const size_t payload_bytes = static_cast<size_t>(sample_w) * sample_h * 3 * sizeof(float);

    const char* override_fr = std::getenv("CHROMANCE_FRAME_PATH");
    if (!override_fr || override_fr[0] == '\0') {
        override_fr = std::getenv("EARLY_ONE_FRAME_PATH");
    }
    if (override_fr && override_fr[0] != '\0') {
        LiveFrameHeader hdr{};
        hdr.magic[0] = 'C'; hdr.magic[1] = 'H'; hdr.magic[2] = 'F'; hdr.magic[3] = 'R';
        hdr.version = 1;
        hdr.sample_w = sample_w; hdr.sample_h = sample_h;
        hdr.full_w = full_w;     hdr.full_h = full_h;
        hdr.input_space = input_space;
        hdr.reserved = 0;
        hdr.timestamp = now_sec;
        std::string blob(sizeof(LiveFrameHeader) + payload_bytes, '\0');
        std::memcpy(&blob[0], &hdr, sizeof(LiveFrameHeader));
        std::memcpy(&blob[sizeof(LiveFrameHeader)], rgb_f32, payload_bytes);
        detail::write_bytes_atomic(override_fr, blob.data(), blob.size());
        return;
    }

    if (payload_bytes <= kShmMaxPayloadBytes) {
        std::lock_guard<std::mutex> lock(detail::frame_shm_write_mutex());
        if (void* base = detail::map_frame_shm()) {
            auto* hdr = reinterpret_cast<ShmFrameHeader*>(base);
            auto* seq_atomic = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->seq);
            uint64_t cur = seq_atomic->load(std::memory_order_relaxed);
            if (cur & 1ULL) ++cur;
            seq_atomic->store(cur + 1ULL, std::memory_order_relaxed);
            std::atomic_thread_fence(std::memory_order_acq_rel);

            hdr->magic[0] = 'C'; hdr->magic[1] = 'H'; hdr->magic[2] = 'S'; hdr->magic[3] = 'M';
            hdr->version = 4;
            hdr->sample_w = sample_w; hdr->sample_h = sample_h;
            hdr->full_w = full_w;     hdr->full_h = full_h;
            hdr->input_space = input_space;
            hdr->pixel_format = SHM_FMT_RGB32F;
            hdr->timestamp = now_sec;
            std::memcpy(reinterpret_cast<uint8_t*>(base) + sizeof(ShmFrameHeader), rgb_f32, payload_bytes);

            auto* alive_at = reinterpret_cast<std::atomic<uint64_t>*>(&hdr->alive_epoch_ms);
            auto* inst_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->active_instances);
            auto* pid_at = reinterpret_cast<std::atomic<uint32_t>*>(&hdr->host_pid);
            pid_at->store(static_cast<uint32_t>(::getpid()), std::memory_order_release);
            if (inst_at->load(std::memory_order_acquire) > 0) {
                alive_at->store(now_epoch_ms(), std::memory_order_release);
            }
            seq_atomic->store(cur + 2ULL, std::memory_order_release);
            return;
        }
    }
}

namespace detail {

inline bool read_ctrl_shm_state(BridgeState& out) {
    static std::mutex s_ctrl_mutex;
    static void* s_mapped = nullptr;
    static std::string s_mapped_path;
    static ino_t s_mapped_ino = 0;

    std::string path = kDefaultCtrlShmPath;
    if (const char* env_ctrl = std::getenv("CHROMANCE_CTRL_SHM_PATH")) {
        if (env_ctrl[0] != '\0') path = env_ctrl;
    }

    std::lock_guard<std::mutex> lock(s_ctrl_mutex);
    struct stat sb{};
    if (::stat(path.c_str(), &sb) != 0 || sb.st_size < static_cast<off_t>(sizeof(ShmControlBlock))) {
        return false;
    }
    if (!s_mapped || s_mapped_path != path || s_mapped_ino != sb.st_ino) {
        if (s_mapped) {
            ::munmap(s_mapped, sizeof(ShmControlBlock));
            s_mapped = nullptr;
        }
        int fd = ::open(path.c_str(), O_RDONLY);
        if (fd < 0) return false;
        struct stat fd_sb{};
        if (::fstat(fd, &fd_sb) != 0 || fd_sb.st_size < static_cast<off_t>(sizeof(ShmControlBlock))) {
            ::close(fd);
            return false;
        }
        void* ptr = ::mmap(nullptr, sizeof(ShmControlBlock), PROT_READ, MAP_SHARED, fd, 0);
        ::close(fd);
        if (ptr == MAP_FAILED || !ptr) return false;
        s_mapped = ptr;
        s_mapped_path = path;
        s_mapped_ino = fd_sb.st_ino;
    }

    const auto* blk = reinterpret_cast<const ShmControlBlock*>(s_mapped);
    ShmControlBlock snap{};
    bool ok = false;
    for (int attempt = 0; attempt < 8; ++attempt) {
        const auto* seq_at = reinterpret_cast<const std::atomic<uint64_t>*>(&blk->seq);
        const uint64_t s1 = seq_at->load(std::memory_order_acquire);
        if (s1 == 0 || (s1 & 1ULL)) {
            continue;
        }
        std::memcpy(&snap, blk, sizeof(ShmControlBlock));
        std::atomic_thread_fence(std::memory_order_acquire);
        const uint64_t s2 = seq_at->load(std::memory_order_acquire);
        if (s1 == s2) {
            ok = true;
            break;
        }
    }
    if (!ok) return false;
    if (snap.magic[0] != 'C' || snap.magic[1] != 'H' || snap.magic[2] != 'C' || snap.magic[3] != 'T' ||
        (snap.version != 1 && snap.version != 2)) {
        return false;
    }

    const int64_t now_ms = static_cast<int64_t>(now_epoch_ms());
    const int64_t age_ms = now_ms - static_cast<int64_t>(snap.studio_alive_ms);
    bool alive = false;
    if (snap.studio_alive_ms > 0 && age_ms > -2000 && age_ms < 5500) {
        if (snap.studio_pid > 0) {
            alive = (::kill(static_cast<pid_t>(snap.studio_pid), 0) == 0 || errno == EPERM);
        }
    }
    if (!alive) return false;

    BridgeState st{};
    st.valid = true;
    st.from_studio = true;
    st.studio_alive = true;
    st.param_seq = snap.seq / 2ULL;
    st.studio_pid = snap.studio_pid;
    st.ctrl_ino = static_cast<uint64_t>(s_mapped_ino);
    st.updated_at = snap.updated_at;
    st.la = std::clamp(snap.la, 0.5f, 5000.0f);
    st.strength = std::clamp(snap.strength, 0.0f, 3.0f);
    st.skin_protect = std::clamp(snap.skin_protect, 0.0f, 1.0f);
    st.split_pos = std::clamp(snap.split_pos, 0.0f, 1.0f);
    float ang = std::fmod(snap.split_angle, 360.0f);
    if (ang < 0.0f) ang += 360.0f;
    st.split_angle = ang;
    st.has_split_angle = true;
    st.input_space = (snap.input_space >= 0 && snap.input_space <= 6) ? snap.input_space : -1;
    if (snap.version >= 2) {
        st.output_space = (snap.output_space >= 0 && snap.output_space <= 6) ? snap.output_space : -1;
        st.drt_enable = snap.drt_enable ? 1 : 0;
    } else {
        st.output_space = -2;
        st.drt_enable = -1;
    }
    st.method = (snap.method == METHOD_VAC) ? METHOD_VAC : METHOD_VCC;
    st.mode = (snap.mode >= 0 && snap.mode <= 2) ? snap.mode : MODE_OBJECT_LSTAR;
    st.gamut_compress = snap.gamut_compress ? 1 : 0;
    st.view_mode = std::clamp(snap.view_mode, 0, 3);
    st.false_color = (st.view_mode == VIEW_FALSE_COLOR) ? 1 : 0;
    st.fc_mode = std::clamp(snap.fc_mode, 0, 3);
    st.split_enable = snap.split_enable ? 1 : 0;
    st.show_legend = snap.show_legend ? 1 : 0;
    st.bypass = snap.bypass ? 1 : 0;
    st.overlay_sync = snap.overlay_sync ? 1 : 0;
    out = st;
    return true;
}

inline void* map_hb_shm() {
    static std::mutex s_hb_shm_mutex;
    static void* s_mapped = nullptr;
    static std::string s_mapped_path;
    static ino_t s_mapped_ino = 0;

    std::lock_guard<std::mutex> lock(s_hb_shm_mutex);
    std::string path = kDefaultHbShmPath;
    if (const char* env_hb = std::getenv("CHROMANCE_HB_SHM_PATH")) {
        if (env_hb[0] != '\0') path = env_hb;
    }
    struct stat cur_sb{};
    const bool exists = (::stat(path.c_str(), &cur_sb) == 0);
    if (s_mapped && s_mapped_path == path && exists && cur_sb.st_ino == s_mapped_ino &&
        static_cast<size_t>(cur_sb.st_size) >= sizeof(ShmHeartbeatBlock)) {
        return s_mapped;
    }
    int fd = ::open(path.c_str(), O_CREAT | O_RDWR, 0600);
    if (fd < 0) return nullptr;
    ::fchmod(fd, 0600);
    struct stat sb{};
    if (::fstat(fd, &sb) != 0) {
        ::close(fd);
        return nullptr;
    }
    if (static_cast<size_t>(sb.st_size) < sizeof(ShmHeartbeatBlock)) {
        if (::ftruncate(fd, static_cast<off_t>(sizeof(ShmHeartbeatBlock))) != 0) {
            ::close(fd);
            return nullptr;
        }
    }
    void* ptr = ::mmap(nullptr, sizeof(ShmHeartbeatBlock), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    ::close(fd);
    if (ptr == MAP_FAILED || !ptr) return nullptr;
    if (s_mapped) {
        ::munmap(s_mapped, sizeof(ShmHeartbeatBlock));
    }
    s_mapped = ptr;
    s_mapped_path = path;
    s_mapped_ino = sb.st_ino;
    return s_mapped;
}

inline void write_hb_shm(
    bool is_metal,
    int width,
    int height,
    bool bridge_enabled,
    bool bridge_synced,
    const HKParams& params,
    double tl_fps,
    double r_fps,
    double applied_br_ts,
    uint64_t applied_br_seq,
    double host_edit_ts,
    double now_sec
) {
    static std::mutex s_hb_wr_mutex;
    std::lock_guard<std::mutex> lock(s_hb_wr_mutex);
    void* base = map_hb_shm();
    if (!base) return;
    auto* blk = reinterpret_cast<ShmHeartbeatBlock*>(base);
    auto* seq_at = reinterpret_cast<std::atomic<uint64_t>*>(&blk->seq);
    uint64_t cur = seq_at->load(std::memory_order_relaxed);
    if (cur & 1ULL) ++cur;
    seq_at->store(cur + 1ULL, std::memory_order_relaxed);
    std::atomic_thread_fence(std::memory_order_acq_rel);

    blk->magic[0] = 'C'; blk->magic[1] = 'H'; blk->magic[2] = 'H'; blk->magic[3] = 'B';
    blk->version = 1;
    blk->last_render_at = now_sec;
    blk->applied_bridge_ts = applied_br_ts;
    blk->applied_bridge_seq = applied_br_seq;
    blk->last_host_edit_at = host_edit_ts;
    blk->timeline_fps = static_cast<float>(tl_fps);
    blk->resolve_fps = static_cast<float>(r_fps);
    blk->la = params.la;
    blk->strength = params.strength;
    blk->skin_protect = params.skin_protect;
    blk->split_pos = params.split_pos;
    blk->split_angle = params.split_angle;
    blk->width = width;
    blk->height = height;
    blk->input_space = params.input_space;
    blk->output_space = params.output_space;
    blk->method = params.method;
    blk->mode = params.mode;
    blk->view_mode = params.view_mode;
    blk->fc_mode = params.fc_mode;
    uint32_t fl = 0;
    if (bridge_enabled)        fl |= (1u << 0);
    if (bridge_synced)         fl |= (1u << 1);
    if (params.gamut_compress) fl |= (1u << 2);
    if (params.split_enable)   fl |= (1u << 3);
    if (params.show_legend)    fl |= (1u << 4);
    if (params.bypass)         fl |= (1u << 5);
    if (params.drt_enable)     fl |= (1u << 6);
    if (is_metal)              fl |= (1u << 7);
    blk->flags = fl;
    blk->host_pid = static_cast<uint32_t>(::getpid());
    std::memset(blk->plugin_version, 0, sizeof(blk->plugin_version));
    std::strncpy(blk->plugin_version, kChromancePluginVersion, sizeof(blk->plugin_version) - 1);

    seq_at->store(cur + 2ULL, std::memory_order_release);
}

}  // namespace detail

// Lock-free RAM SHM control block reader (~0.2 us, zero disk I/O) with JSON fallback
inline BridgeState read_live_bridge_state() {
    const char* env_json_a = std::getenv("CHROMANCE_BRIDGE_PATH");
    const char* env_json_b = std::getenv("EARLY_ONE_BRIDGE_PATH");
    const char* env_ctrl   = std::getenv("CHROMANCE_CTRL_SHM_PATH");
    const bool explicit_json_only =
        ((env_json_a && env_json_a[0] != '\0') || (env_json_b && env_json_b[0] != '\0')) &&
        !(env_ctrl && env_ctrl[0] != '\0');

    if (!explicit_json_only) {
        BridgeState shm_st{};
        if (detail::read_ctrl_shm_state(shm_st)) {
            return shm_st;
        }
    }

    static std::mutex s_mutex;
    static std::string s_cached_path;
    static time_t s_cached_mtime = 0;
    static long s_cached_nsec = 0;
    static off_t s_cached_size = -1;
    static BridgeState s_cached_state{};

    std::lock_guard<std::mutex> lock(s_mutex);
    time_t mtime_sec = 0;
    long mtime_nsec = 0;
    off_t fsize = -1;
    const std::string path = detail::resolve_best_bridge_path(mtime_sec, mtime_nsec, fsize);
    if (path.empty()) {
        s_cached_state = BridgeState{};
        s_cached_size = -1;
        return s_cached_state;
    }

    if (path == s_cached_path &&
        mtime_sec == s_cached_mtime &&
        mtime_nsec == s_cached_nsec &&
        fsize == s_cached_size) {
        return s_cached_state;
    }

    std::ifstream ifs(path);
    if (!ifs.is_open()) {
        return s_cached_state;
    }
    std::ostringstream oss;
    oss << ifs.rdbuf();
    BridgeState parsed = detail::parse_bridge_json(oss.str());
    if (parsed.valid) {
        s_cached_path = path;
        s_cached_mtime = mtime_sec;
        s_cached_nsec = mtime_nsec;
        s_cached_size = fsize;
        s_cached_state = parsed;
    }
    return s_cached_state;
}

inline const char* space_code_to_str(int32_t code, const char* fallback = "srgb") {
    if (code == INPUT_SRGB_IEC)       return "srgb";
    if (code == INPUT_REC709_G24)     return "rec709";
    if (code == INPUT_LINEAR_SRGB)    return "linear";
    if (code == INPUT_DAVINCI_WG_INT) return "dwg";
    if (code == INPUT_DISPLAY_P3)     return "p3";
    if (code == INPUT_REC2020_G24)    return "rec2020";
    if (code == INPUT_ACESCCT)        return "acescct";
    return fallback;
}

// Ultra-fast RAM SHM Heartbeat writer (0.005 ms, ZERO main-thread disk I/O!) + async JSON diagnostic mirror
inline void write_ofx_heartbeat(
    const char* renderer,
    int width,
    int height,
    bool bridge_enabled,
    bool bridge_synced,
    const HKParams& params,
    bool force_write = false
) {
    static std::mutex s_hb_mutex;
    static double s_last_written = 0.0;
    static double s_last_json_written = 0.0;
    static std::string s_last_renderer = "OFX";
    static int s_last_w = 0, s_last_h = 0;

    const auto now_tp = std::chrono::system_clock::now();
    const double now_sec = std::chrono::duration<double>(now_tp.time_since_epoch()).count();

    std::string ren_copy;
    int w_copy = 0, h_copy = 0;
    bool write_json_now = false;
    const char* override_hb = std::getenv("CHROMANCE_HEARTBEAT_PATH");
    if (!override_hb || override_hb[0] == '\0') {
        override_hb = std::getenv("EARLY_ONE_HEARTBEAT_PATH");
    }
    const bool has_explicit_json = (override_hb && override_hb[0] != '\0');
    {
        std::lock_guard<std::mutex> lock(s_hb_mutex);
        const bool first_or_dims = (s_last_w == 0 && width > 0) || (width > 0 && height > 0 && (width != s_last_w || height != s_last_h));
        if (!force_write && !first_or_dims && (now_sec - s_last_written < 0.04)) {
            return;
        }
        s_last_written = now_sec;
        if (renderer && renderer[0] != '\0') s_last_renderer = renderer;
        if (width > 0 && height > 0) { s_last_w = width; s_last_h = height; }
        ren_copy = s_last_renderer;
        w_copy = s_last_w;
        h_copy = s_last_h;
        if (has_explicit_json || first_or_dims || (now_sec - s_last_json_written >= 0.45)) {
            s_last_json_written = now_sec;
            write_json_now = true;
        }
    }

    const double r_fps = resolve_fps_store().load(std::memory_order_relaxed);
    const double tl_fps = host_timeline_fps_store().load(std::memory_order_relaxed);
    const double host_edit_ts = host_user_edit_ts_store().load(std::memory_order_acquire);
    const double applied_br_ts = applied_bridge_ts_store().load(std::memory_order_acquire);
    const uint64_t applied_br_seq = applied_bridge_seq_store().load(std::memory_order_acquire);

    // 1. Instant 0.005 ms RAM SHM Heartbeat (zero SSD blocking on Resolve main thread!)
    if (!has_explicit_json || (std::getenv("CHROMANCE_HB_SHM_PATH") && std::getenv("CHROMANCE_HB_SHM_PATH")[0] != '\0')) {
        const bool is_metal = (ren_copy.find("Metal") != std::string::npos);
        detail::write_hb_shm(
            is_metal, w_copy, h_copy, bridge_enabled, bridge_synced, params,
            tl_fps, r_fps, applied_br_ts, applied_br_seq, host_edit_ts, now_sec
        );
    }

    if (!write_json_now) return;

    const char* method_str = (params.method == METHOD_VAC) ? "VAC" : "VCC";
    const char* mode_str = (params.mode == MODE_LUMINOUS_RATIO)
        ? "luminous_ratio"
        : ((params.mode == MODE_LEGACY_LINEAR) ? "legacy_linear" : "object_lstar");
    const char* space_str = space_code_to_str(params.input_space, "srgb");
    const char* out_space_str = space_code_to_str(params.output_space, "same");

    char buf[1408];
    std::snprintf(
        buf, sizeof(buf),
        "{\n"
        "  \"plugin\": \"CHROMANCE_OFX\",\n"
        "  \"plugin_version\": \"%s\",\n"
        "  \"renderer\": \"%s\",\n"
        "  \"width\": %d,\n"
        "  \"height\": %d,\n"
        "  \"sample_w\": %u,\n"
        "  \"sample_h\": %u,\n"
        "  \"timeline_fps\": %.3f,\n"
        "  \"resolve_fps\": %.1f,\n"
        "  \"bridge_enabled\": %s,\n"
        "  \"bridge_synced\": %s,\n"
        "  \"input_space\": \"%s\",\n"
        "  \"output_space\": \"%s\",\n"
        "  \"drt_enable\": %s,\n"
        "  \"la\": %.2f,\n"
        "  \"strength\": %.3f,\n"
        "  \"skin_protect\": %.3f,\n"
        "  \"method\": \"%s\",\n"
        "  \"mode\": \"%s\",\n"
        "  \"gamut_compress\": %s,\n"
        "  \"view_mode\": %d,\n"
        "  \"false_color\": %s,\n"
        "  \"fc_mode\": %d,\n"
        "  \"split_enable\": %s,\n"
        "  \"split_pos\": %.3f,\n"
        "  \"split_angle\": %.1f,\n"
        "  \"show_legend\": %s,\n"
        "  \"bypass\": %s,\n"
        "  \"applied_bridge_ts\": %.4f,\n"
        "  \"applied_bridge_seq\": %llu,\n"
        "  \"last_host_edit_at\": %.4f,\n"
        "  \"last_render_at\": %.4f\n"
        "}\n",
        kChromancePluginVersion,
        ren_copy.c_str(),
        w_copy, h_copy,
        kLiveFrameSampleW, kLiveFrameSampleH,
        tl_fps,
        r_fps,
        bridge_enabled ? "true" : "false",
        bridge_synced ? "true" : "false",
        space_str,
        out_space_str,
        params.drt_enable ? "true" : "false",
        static_cast<double>(params.la),
        static_cast<double>(params.strength),
        static_cast<double>(params.skin_protect),
        method_str,
        mode_str,
        params.gamut_compress ? "true" : "false",
        params.view_mode,
        params.false_color ? "true" : "false",
        params.fc_mode,
        params.split_enable ? "true" : "false",
        static_cast<double>(params.split_pos),
        static_cast<double>(params.split_angle),
        params.show_legend ? "true" : "false",
        params.bypass ? "true" : "false",
        applied_br_ts,
        static_cast<unsigned long long>(applied_br_seq),
        host_edit_ts,
        now_sec
    );

    const std::string content(buf);
    if (has_explicit_json) {
        detail::write_text_atomic(override_hb, content);
        return;
    }
#ifdef __APPLE__
    dispatch_group_async(detail::hb_json_group(), detail::hb_json_queue(), ^{
        const std::string home = detail::resolve_home_dir();
        if (!home.empty()) {
            const std::string dir = home + "/.chromance";
            ::mkdir(dir.c_str(), 0755);
            detail::write_text_atomic(dir + "/ofx_heartbeat.json", content);
        }
        detail::write_text_atomic("/tmp/chromance_ofx_heartbeat.json", content);
    });
#else
    const std::string home = detail::resolve_home_dir();
    if (!home.empty()) {
        const std::string dir = home + "/.chromance";
        ::mkdir(dir.c_str(), 0755);
        detail::write_text_atomic(dir + "/ofx_heartbeat.json", content);
    }
    detail::write_text_atomic("/tmp/chromance_ofx_heartbeat.json", content);
#endif
}

}  // namespace early_one

#endif  // EARLY_ONE_BRIDGE_HPP
