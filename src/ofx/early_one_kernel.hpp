#ifndef EARLY_ONE_KERNEL_HPP
#define EARLY_ONE_KERNEL_HPP

#include <cmath>
#include <algorithm>
#include <cstdint>

namespace early_one {

// ---------------------------------------------------------------------------
// Enums matching Python colorlab & OpenFX choice indices
// ---------------------------------------------------------------------------
enum InputSpace : int32_t {
    INPUT_SRGB_IEC       = 0,  // IEC 61966-2-1 piecewise sRGB (D65)
    INPUT_REC709_G24     = 1,  // Rec.709 / BT.1886 Gamma 2.4 (D65)
    INPUT_LINEAR_SRGB    = 2,  // Scene-linear Rec.709 / sRGB (D65)
    INPUT_DAVINCI_WG_INT = 3,  // DaVinci Wide Gamut + DaVinci Intermediate (D65)
    INPUT_DISPLAY_P3     = 4,  // Apple Display P3 (D65, IEC sRGB transfer curve)
    INPUT_REC2020_G24    = 5,  // ITU-R BT.2020 Gamma 2.4 (D65)
    INPUT_ACESCCT        = 6,  // AMPAS ACEScct (AP1 primaries, Bradford D60->D65)
};

inline bool is_scene_referred_space(int32_t space) {
    return space == INPUT_LINEAR_SRGB || space == INPUT_DAVINCI_WG_INT || space == INPUT_ACESCCT;
}

inline bool is_unbounded_wide_gamut(int32_t space) {
    return space == INPUT_DAVINCI_WG_INT || space == INPUT_ACESCCT;
}

enum HKMethod : int32_t {
    METHOD_VCC = 0,  // Variable Chromatic Color (-0.866)
    METHOD_VAC = 1,  // Variable Achromatic Color (-0.134)
};

enum HKMode : int32_t {
    MODE_OBJECT_LSTAR   = 0,  // Exact CIE L* inverse: L*_comp = L*(Y) / Gamma_obj
    MODE_LUMINOUS_RATIO = 1,  // Nayatani Eq. 15: Y_comp = Y / Gamma_lum
    MODE_LEGACY_LINEAR  = 2,  // Diagnostic legacy: Y_comp = Y / Gamma_obj
};

enum ViewMode : int32_t {
    VIEW_HK_COMP     = 0,  // HK-Compensated output
    VIEW_ORIGINAL    = 1,  // Original passthrough
    VIEW_FALSE_COLOR = 2,  // HK False-Color visualization
    VIEW_OOG_MASK    = 3,  // sRGB Out-of-Gamut diagnostic mask
};

struct HKParams {
    float la;              // Adapting luminance L_a in cd/m^2 (> 0)
    float strength;        // Compensation blend in [0, 3]
    float skin_protect;    // Smooth skin-tone protection in [0, 1]
    float split_pos;       // Before/after split divider position in [0, 1]
    float split_angle;     // Split normal angle in degrees [0, 360): 0=L/R, 90=T/B, 45/135=Diagonal, 180=Flip
    int32_t input_space;   // InputSpace (0..6)
    int32_t output_space;  // -1 = Same as Input (Pure HK), 0..6 = Output Space CST
    int32_t drt_enable;    // 0 = raw matrix/clip, 1 = C^1 Filmic Luminance DRT + Soft Constant-Y Gamut Map
    int32_t method;        // HKMethod
    int32_t mode;          // HKMode
    int32_t gamut_compress;// 0 = off, 1 = constant-Y radial gamut compression
    int32_t false_color;   // 0 = off, 1 = HK False-Color map (synced with view_mode == VIEW_FALSE_COLOR)
    int32_t view_mode;     // ViewMode (0=HK-Comp, 1=Original, 2=False-Color, 3=OOG Mask)
    int32_t fc_mode;       // 0=Residual Gamma, 1=Applied Delta L*, 2=HK Map|HK-Comp, 3=Original|HK Map
    int32_t split_enable;  // 0 = full frame, 1 = Before/After split-screen
    int32_t show_legend;   // 0 = off, 1 = draw bottom False-Color scale legend bar when false_color==1
    int32_t bypass;        // 0 = active, 1 = bypass HK compensation (preserves Strength & Output CST)
    float k_br;            // Precomputed Nayatani K_Br(L_a)
};

inline int32_t effective_output_space(const HKParams& p) {
    return (p.output_space >= 0 && p.output_space <= 6) ? p.output_space : p.input_space;
}

// ---------------------------------------------------------------------------
// Exact CIE 1931 2-deg D65 constants (matching colorlab.core.color_spaces)
// ---------------------------------------------------------------------------
static constexpr double kD65_U_PRIME = 0.1978300066428368;
static constexpr double kD65_V_PRIME = 0.4683199949387910;

static constexpr double kCIE_E = 216.0 / 24389.0;    // (6/29)^3
static constexpr double kCIE_K = 24389.0 / 27.0;     // (29/3)^3

// Exact float64-derived sRGB/Rec.709 <-> CIE XYZ (D65 [0.3127, 0.3290])
static constexpr double kSRGB_TO_XYZ[3][3] = {
    {0.4123907992659594,  0.35758433938387796, 0.1804807884018343},
    {0.2126390058715103,  0.7151686787677559,  0.07219231536073371},
    {0.019330818715591825, 0.11919477979462596, 0.9505321522496607},
};
static constexpr double kXYZ_TO_SRGB[3][3] = {
    { 3.2409699419045213, -1.5373831775700937, -0.4986107602930034},
    {-0.9692436362808797,  1.8759675015077206,  0.04155505740717558},
    { 0.05563007969699364, -0.20397695888897657, 1.0569715142428786},
};

// DaVinci Wide Gamut (D65) <-> CIE XYZ
static constexpr double kDWG_TO_XYZ[3][3] = {
    { 0.7006223920936715,  0.14877481512319676,  0.10105871983480325},
    { 0.27411851090664896, 0.8736318959404367,  -0.14775040684708576},
    {-0.09896291288323114, -0.1378953250755433,  1.3259159887186527},
};
static constexpr double kXYZ_TO_DWG[3][3] = {
    { 1.5166720420240436, -0.2814780478789692, -0.146963633236778},
    {-0.4649171012332758,  1.2514237756817124,  0.17488460886509075},
    { 0.06484904706715997, 0.10913934371056988, 0.7614146215498789},
};

// DaVinci Intermediate constants (Blackmagic Design White Paper)
static constexpr double kDI_A       = 0.0075;
static constexpr double kDI_B       = 7.0;
static constexpr double kDI_C       = 0.07329248;
static constexpr double kDI_M       = 10.44426855;
static constexpr double kDI_LIN_CUT = 0.00262409;
static constexpr double kDI_LOG_CUT = 0.02740668;

// Display P3 (D65) <-> CIE XYZ (derived exact float64 from colour-science)
static constexpr double kP3_TO_XYZ[3][3] = {
    { 0.4865709486482161,  0.2656676931690930,  0.1982172852343625},
    { 0.2289745640697487,  0.6917385218365062,  0.0792869140937450},
    { 0.0,                 0.04511338185890263, 1.0439443689009757},
};
static constexpr double kXYZ_TO_P3[3][3] = {
    { 2.4934969119414254, -0.9313836179191240, -0.4027107844507169},
    {-0.8294889695615747,  1.7626640603183465,  0.0236246858419436},
    { 0.0358458302437845, -0.0761723892680418,  0.9568845240076874},
};

// ITU-R BT.2020 (D65) <-> CIE XYZ (exact float64)
static constexpr double k2020_TO_XYZ[3][3] = {
    { 0.6369580483012912,  0.14461690358620843, 0.1688809751641721},
    { 0.2627002120112670,  0.6779980715188712,  0.0593017164698620},
    { 0.0,                 0.02807269304908744, 1.0609850577107911},
};
static constexpr double kXYZ_TO_2020[3][3] = {
    { 1.7166511879712680, -0.3556707837763925, -0.2533662813736599},
    {-0.6666843518324890,  1.6164812366349388,  0.0157685458139111},
    { 0.0176398574453108, -0.0427706132578085,  0.9421031212354739},
};

// AMPAS ACES AP1 (D60 -> CIE D65 via Bradford CAT) <-> CIE XYZ (D65)
static constexpr double kAP1_TO_XYZ[3][3] = {
    { 0.6522375418862884,  0.1282361359997125,  0.1699822491656705},
    { 0.2676721801253367,  0.6743399888015505,  0.0579878310731124},
    {-0.0053818157663876,  0.0013690602090959,  1.0930705063171702},
};
static constexpr double kXYZ_TO_AP1[3][3] = {
    { 1.6605853264911836, -0.3152955608258708, -0.2415093276083769},
    {-0.6599260632241548,  1.6083914695660555,  0.0172985947054455},
    { 0.0090025691378341, -0.0035668763903373,  0.9136433127631044},
};

// Official AMPAS ACEScct S-2016-001 transfer constants
static constexpr double kACES_X_BRK = 0.0078125;
static constexpr double kACES_Y_BRK = 0.155251141552511;
static constexpr double kACES_A     = 10.5402377416545;
static constexpr double kACES_B     = 0.0729055341958355;

// ---------------------------------------------------------------------------
// Precomputation helper
// ---------------------------------------------------------------------------
inline float compute_k_br(float la) {
    const double clamped = std::max(0.1, static_cast<double>(la));
    const double p = std::pow(clamped, 0.4495);
    return static_cast<float>(0.2717 * (6.469 + 6.362 * p) / (6.469 + p));
}

inline HKParams make_params(
    float la,
    float strength,
    int32_t input_space,
    int32_t method,
    int32_t mode,
    int32_t gamut_compress,
    int32_t false_color,
    float skin_protect = 0.0f,
    int32_t split_enable = 0,
    float split_pos = 0.5f,
    int32_t show_legend = 1,
    float split_angle = 0.0f,
    int32_t fc_mode = 0,
    int32_t view_mode = -1,
    int32_t bypass = 0,
    int32_t output_space = -1,
    int32_t drt_enable = 1
) {
    HKParams p{};
    p.la = std::max(0.1f, la);
    p.strength = std::clamp(strength, 0.0f, 3.0f);
    p.skin_protect = std::clamp(skin_protect, 0.0f, 1.0f);
    p.split_pos = std::clamp(split_pos, 0.0f, 1.0f);
    float ang = std::fmod(split_angle, 360.0f);
    if (ang < 0.0f) ang += 360.0f;
    p.split_angle = ang;
    p.input_space = input_space;
    p.output_space = (output_space >= 0 && output_space <= 6) ? output_space : -1;
    p.drt_enable = drt_enable ? 1 : 0;
    p.method = method;
    p.mode = mode;
    p.gamut_compress = gamut_compress ? 1 : 0;
    const int32_t resolved_view = (view_mode >= 0 && view_mode <= 3)
        ? view_mode
        : (false_color ? VIEW_FALSE_COLOR : VIEW_HK_COMP);
    p.view_mode = resolved_view;
    p.false_color = (resolved_view == VIEW_FALSE_COLOR) ? 1 : 0;
    p.fc_mode = std::clamp(fc_mode, 0, 3);
    p.split_enable = split_enable ? 1 : 0;
    p.show_legend = show_legend ? 1 : 0;
    p.bypass = bypass ? 1 : 0;
    p.k_br = compute_k_br(p.la);
    return p;
}

// Omnidirectional 360-degree Before/After split-plane evaluator (top-left UV convention,
// matching WebGL2 1:1; OpenFX callers pass v_top = 1.0 - (y + 0.5) / frame_h).
// Returns: 0 = divider line pixel, 1 = Before side, 2 = After side.
inline int eval_split_plane(
    double u, double v_top, int frame_w, int frame_h, float split_pos, float split_angle_deg
) {
    static constexpr double kDegToRad = 3.14159265358979323846 / 180.0;
    const double rad = static_cast<double>(split_angle_deg) * kDegToRad;
    const double nx = std::cos(rad);
    const double ny = std::sin(rad);
    const double half_ext = 0.5 * (std::fabs(nx) + std::fabs(ny));
    const double thresh = (2.0 * std::clamp(static_cast<double>(split_pos), 0.0, 1.0) - 1.0) * half_ext;
    const double dist = (u - 0.5) * nx + (v_top - 0.5) * ny - thresh;
    const double grad = std::hypot(
        nx / static_cast<double>(std::max(1, frame_w)),
        ny / static_cast<double>(std::max(1, frame_h))
    );
    if (std::fabs(dist) <= 1.5 * grad) return 0;
    return (dist < 0.0) ? 1 : 2;
}

// Calibrated I-Line Gaussian skin-tone protection weight in CIE 1976 u'v' space.
// Centered on ColorChecker Light/Dark skin (theta = +33.5 deg = +0.585 rad, sigma = +/-14.3 deg)
// with soft lower-saturation gate [0.08..0.22] and tighter upper roll-off (0.68, sigma = 0.28)
// so warm yellow/orange signs and neon props stay outside the skin mask.
inline double compute_skin_weight(double theta, double s_uv) {
    static constexpr double kPi = 3.14159265358979323846;
    static constexpr double kSkinCenterRad = 0.585;  // +33.5 deg
    static constexpr double kSkinSigmaRad  = 0.250;  // +/- 14.3 deg
    double dtheta = theta - kSkinCenterRad;
    if (dtheta > kPi) dtheta -= 2.0 * kPi;
    if (dtheta < -kPi) dtheta += 2.0 * kPi;
    const double w_hue = std::exp(-0.5 * (dtheta / kSkinSigmaRad) * (dtheta / kSkinSigmaRad));
    const double u_lo = std::clamp((s_uv - 0.08) / (0.22 - 0.08), 0.0, 1.0);
    const double w_sat_lo = u_lo * u_lo * (3.0 - 2.0 * u_lo);
    const double sat_excess = std::max(0.0, s_uv - 0.68);
    const double w_sat_hi = std::exp(-0.5 * (sat_excess / 0.28) * (sat_excess / 0.28));
    return w_hue * w_sat_lo * w_sat_hi;
}

// ---------------------------------------------------------------------------
// Transfer functions (signed-safe, zero-NaN)
// ---------------------------------------------------------------------------
inline double srgb_eotf_1(double v) {
    const double s = (v < 0.0) ? -1.0 : 1.0;
    const double av = std::fabs(v);
    const double lin = (av <= 0.040449936)
        ? (av / 12.92)
        : std::pow((av + 0.055) / 1.055, 2.4);
    return s * lin;
}

inline double srgb_oetf_1(double l) {
    const double s = (l < 0.0) ? -1.0 : 1.0;
    const double al = std::fabs(l);
    const double enc = (al <= 0.0031308)
        ? (12.92 * al)
        : (1.055 * std::pow(al, 1.0 / 2.4) - 0.055);
    return s * enc;
}

inline double gamma24_eotf_1(double v) {
    const double s = (v < 0.0) ? -1.0 : 1.0;
    return s * std::pow(std::fabs(v), 2.4);
}

inline double gamma24_oetf_1(double l) {
    const double s = (l < 0.0) ? -1.0 : 1.0;
    return s * std::pow(std::fabs(l), 1.0 / 2.4);
}

inline double di_eotf_1(double v) {
    if (v <= kDI_LOG_CUT) {
        return v / kDI_M;
    }
    return std::exp2((v / kDI_C) - kDI_B) - kDI_A;
}

inline double di_oetf_1(double l) {
    if (l <= kDI_LIN_CUT) {
        return l * kDI_M;
    }
    return (std::log2(l + kDI_A) + kDI_B) * kDI_C;
}

inline double acescct_eotf_1(double v) {
    if (v <= kACES_Y_BRK) {
        return (v - kACES_B) / kACES_A;
    }
    return std::exp2(v * 17.52 - 9.72);
}

inline double acescct_oetf_1(double l) {
    if (l <= kACES_X_BRK) {
        return kACES_A * l + kACES_B;
    }
    return (std::log2(l) + 9.72) / 17.52;
}

inline const double (&matrix_to_xyz_for_space(int32_t space))[3][3] {
    if (space == INPUT_DAVINCI_WG_INT) return kDWG_TO_XYZ;
    if (space == INPUT_DISPLAY_P3)     return kP3_TO_XYZ;
    if (space == INPUT_REC2020_G24)    return k2020_TO_XYZ;
    if (space == INPUT_ACESCCT)        return kAP1_TO_XYZ;
    return kSRGB_TO_XYZ;
}

inline const double (&matrix_from_xyz_for_space(int32_t space))[3][3] {
    if (space == INPUT_DAVINCI_WG_INT) return kXYZ_TO_DWG;
    if (space == INPUT_DISPLAY_P3)     return kXYZ_TO_P3;
    if (space == INPUT_REC2020_G24)    return kXYZ_TO_2020;
    if (space == INPUT_ACESCCT)        return kXYZ_TO_AP1;
    return kXYZ_TO_SRGB;
}

inline double encode_transfer_1(double l, int32_t space) {
    switch (space) {
        case INPUT_SRGB_IEC:
        case INPUT_DISPLAY_P3:
            return srgb_oetf_1(l);
        case INPUT_REC709_G24:
        case INPUT_REC2020_G24:
            return gamma24_oetf_1(l);
        case INPUT_DAVINCI_WG_INT:
            return di_oetf_1(l);
        case INPUT_ACESCCT:
            return acescct_oetf_1(l);
        case INPUT_LINEAR_SRGB:
        default:
            return l;
    }
}

inline double decode_transfer_1(double v, int32_t space) {
    switch (space) {
        case INPUT_SRGB_IEC:
        case INPUT_DISPLAY_P3:
            return srgb_eotf_1(v);
        case INPUT_REC709_G24:
        case INPUT_REC2020_G24:
            return gamma24_eotf_1(v);
        case INPUT_DAVINCI_WG_INT:
            return di_eotf_1(v);
        case INPUT_ACESCCT:
            return acescct_eotf_1(v);
        case INPUT_LINEAR_SRGB:
        default:
            return v;
    }
}

// ---------------------------------------------------------------------------
// CIE L* <-> Y (exact CIE 1976 rational constants, strictly non-negative safe)
// ---------------------------------------------------------------------------
inline double y_to_lstar(double y) {
    const double cy = (y > 0.0) ? y : 0.0;
    if (cy <= kCIE_E) {
        return kCIE_K * cy;
    }
    return 116.0 * std::cbrt(cy) - 16.0;
}

inline double lstar_to_y(double lstar) {
    const double cls = (lstar > 0.0) ? lstar : 0.0;
    if (cls <= 8.0) {
        return cls / kCIE_K;
    }
    const double f = (cls + 16.0) / 116.0;
    return f * f * f;
}

// C^1-continuous HDR display luma shoulder at y0 = 0.80 (h = 0.20):
//   Y_vis(0.80-) = 0.80 = Y_vis(0.80+),  Y_vis'(0.80-) = 1.0 = Y_vis'(0.80+)
// Maps [0, inf) smoothly into [0, 1) with zero discontinuity or banding.
inline double y_vis_c1(double y) {
    if (y <= 0.0) return 0.0;
    if (y <= 0.80) return y;
    const double t = y - 0.80;
    return 0.80 + (0.20 * t) / (t + 0.20);
}

inline double shadow_rolloff_w(double y) {
    // Video 4:2:0 shadow chromaticity noise gate: Y in [0.002, 0.018] (~sRGB 2.5% -> 14%)
    const double u = std::clamp((y - 0.002) / (0.018 - 0.002), 0.0, 1.0);
    return u * u * (3.0 - 2.0 * u);
}

inline double nayatani_gamma_from_xyz(double X, double Y, double Z, const HKParams& params, double& out_theta, double& out_s_uv) {
    const double denom = X + 15.0 * Y + 3.0 * Z;
    if (!(Y > 1e-6 && denom > 1e-6)) {
        out_theta = 0.0;
        out_s_uv = 0.0;
        return 1.0;
    }
    const double u_p = (4.0 * X) / denom;
    const double v_p = (9.0 * Y) / denom;
    const double du = u_p - kD65_U_PRIME;
    const double dv = v_p - kD65_V_PRIME;
    const double s_uv = 13.0 * std::hypot(du, dv);
    const double theta = (std::fabs(du) + std::fabs(dv) > 1e-12) ? std::atan2(dv, du) : 0.0;
    out_theta = theta;
    out_s_uv = s_uv;
    const double q =
        -0.01585
        - 0.03017 * std::cos(theta)
        - 0.04556 * std::cos(2.0 * theta)
        - 0.02667 * std::cos(3.0 * theta)
        - 0.00295 * std::cos(4.0 * theta)
        + 0.14592 * std::sin(theta)
        + 0.05084 * std::sin(2.0 * theta)
        - 0.01900 * std::sin(3.0 * theta)
        - 0.00764 * std::sin(4.0 * theta);
    const double a_method = (params.method == METHOD_VAC) ? -0.134 : -0.866;
    const double g = 1.0 + (a_method * q + 0.0872 * static_cast<double>(params.k_br)) * s_uv;
    return (g < 0.25) ? 0.25 : g;
}

// ---------------------------------------------------------------------------
// Single-Scale Metrology HK False-Color (1:1 identical across C++, Metal, WebGL2)
//   - Gamma < 0.98:         Blue -> Deep Navy (#2E6EE6 -> #1E2B99) [negative HK / over-comp ONLY]
//   - 0.98 <= Gamma <= 1.02: Neutral Gray luma (+/-2% deadband, zero hue tint)
//   - 1.02 < Gamma <= 1.12: Gold -> Orange (#F5D22E -> #FA8819)
//   - 1.12 < Gamma <= 1.22: Orange -> Crimson (#FA8819 -> #E8242C)
//   - Gamma > 1.22:         Crimson -> Magenta (#E8242C -> #E81EC4)
// ---------------------------------------------------------------------------
inline void encode_srgb_display_to_working_space(
    double sr, double sg, double sb,
    int32_t input_space,
    float& out_r, float& out_g, float& out_b
) {
    const double cr = std::clamp(sr, 0.0, 1.0);
    const double cg = std::clamp(sg, 0.0, 1.0);
    const double cb = std::clamp(sb, 0.0, 1.0);
    if (input_space == INPUT_SRGB_IEC) {
        out_r = static_cast<float>(cr);
        out_g = static_cast<float>(cg);
        out_b = static_cast<float>(cb);
        return;
    }
    const double lr = srgb_eotf_1(cr);
    const double lg = srgb_eotf_1(cg);
    const double lb = srgb_eotf_1(cb);
    if (input_space == INPUT_REC709_G24) {
        out_r = static_cast<float>(gamma24_oetf_1(lr));
        out_g = static_cast<float>(gamma24_oetf_1(lg));
        out_b = static_cast<float>(gamma24_oetf_1(lb));
        return;
    }
    if (input_space == INPUT_LINEAR_SRGB) {
        out_r = static_cast<float>(lr);
        out_g = static_cast<float>(lg);
        out_b = static_cast<float>(lb);
        return;
    }
    // Wide-gamut spaces (DWG/DI, Display P3, Rec.2020, ACEScct): sRGB linear -> XYZ -> Target linear -> OETF
    const double X = kSRGB_TO_XYZ[0][0] * lr + kSRGB_TO_XYZ[0][1] * lg + kSRGB_TO_XYZ[0][2] * lb;
    const double Y = kSRGB_TO_XYZ[1][0] * lr + kSRGB_TO_XYZ[1][1] * lg + kSRGB_TO_XYZ[1][2] * lb;
    const double Z = kSRGB_TO_XYZ[2][0] * lr + kSRGB_TO_XYZ[2][1] * lg + kSRGB_TO_XYZ[2][2] * lb;
    const auto& M = matrix_from_xyz_for_space(input_space);
    const double dr = M[0][0] * X + M[0][1] * Y + M[0][2] * Z;
    const double dg = M[1][0] * X + M[1][1] * Y + M[1][2] * Z;
    const double db = M[2][0] * X + M[2][1] * Y + M[2][2] * Z;
    out_r = static_cast<float>(encode_transfer_1(dr, input_space));
    out_g = static_cast<float>(encode_transfer_1(dg, input_space));
    out_b = static_cast<float>(encode_transfer_1(db, input_space));
}

inline void gamma_false_color_srgb(
    double gamma_val, double Y_luma, double& sr, double& sg, double& sb, bool crisp_after_base = false
) {
    const double yv = y_vis_c1(Y_luma);
    const double luma_srgb = std::clamp(srgb_oetf_1(yv), 0.0, 1.0);
    const double gray = (crisp_after_base ? 0.88 : 0.82) * luma_srgb;
    // Luma-proportional shade: eliminates the 26x shadow brightness jump (zero salt-and-pepper noise!)
    const double us = std::clamp(luma_srgb / 0.12, 0.0, 1.0);
    const double shade = 0.10 * (us * us * (3.0 - 2.0 * us)) + 0.90 * luma_srgb;

    const double d = gamma_val - 1.0;
    const double ad = std::fabs(d);
    const double u_fade = std::clamp((ad - 0.020) / (0.050 - 0.020), 0.0, 1.0);
    const double w = u_fade * u_fade * (3.0 - 2.0 * u_fade);
    if (w <= 1e-6) {
        sr = gray;
        sg = gray;
        sb = gray;
        return;
    }

    double tr = gray, tg = gray, tb = gray;
    if (d < 0.0) {
        const double t = std::clamp((ad - 0.020) / 0.120, 0.0, 1.0);
        tr = (0.18 + t * (0.12 - 0.18)) * shade;
        tg = (0.43 + t * (0.17 - 0.43)) * shade;
        tb = (0.90 + t * (0.60 - 0.90)) * shade;
    } else if (d < 0.12) {
        const double t = std::clamp((d - 0.020) / 0.100, 0.0, 1.0);
        tr = (0.96 + t * (0.98 - 0.96)) * shade;
        tg = (0.82 + t * (0.53 - 0.82)) * shade;
        tb = (0.18 + t * (0.10 - 0.18)) * shade;
    } else if (d < 0.22) {
        const double t = (d - 0.12) / 0.100;
        tr = (0.98 + t * (0.91 - 0.98)) * shade;
        tg = (0.53 + t * (0.14 - 0.53)) * shade;
        tb = (0.10 + t * (0.17 - 0.10)) * shade;
    } else {
        const double t = std::clamp((d - 0.22) / 0.120, 0.0, 1.0);
        tr = 0.91 * shade;
        tg = (0.14 + t * (0.12 - 0.14)) * shade;
        tb = (0.17 + t * (0.77 - 0.17)) * shade;
    }

    sr = std::clamp(gray + w * (tr - gray), 0.0, 1.0);
    sg = std::clamp(gray + w * (tg - gray), 0.0, 1.0);
    sb = std::clamp(gray + w * (tb - gray), 0.0, 1.0);
}

inline void gamma_false_color(
    double gamma_val, double Y_luma, float& out_r, float& out_g, float& out_b,
    int32_t input_space = INPUT_SRGB_IEC, bool crisp_after_base = false
) {
    double sr = 0.0, sg = 0.0, sb = 0.0;
    gamma_false_color_srgb(gamma_val, Y_luma, sr, sg, sb, crisp_after_base);
    encode_srgb_display_to_working_space(sr, sg, sb, input_space, out_r, out_g, out_b);
}

// Bidirectional Colorblind-Safe Applied Delta L* Impact Map (Mode 1, zero shadow jump):
//   Delta L* < 0 (HK darkening): Purple -> Pink -> Bright Gold (-0.4 .. -12+ L*)
//   Delta L* > 0 (HK lift):      Cyan -> Bright Aqua (+0.4 .. +8+ L*)
inline void delta_lstar_false_color(
    double l_delta, double Y_orig, float& out_r, float& out_g, float& out_b,
    int32_t input_space = INPUT_SRGB_IEC
) {
    const double yv = y_vis_c1(Y_orig);
    const double luma_srgb = std::clamp(srgb_oetf_1(yv), 0.0, 1.0);
    const double gray = 0.88 * luma_srgb;
    const double us = std::clamp(luma_srgb / 0.12, 0.0, 1.0);
    const double shade = 0.10 * (us * us * (3.0 - 2.0 * us)) + 0.90 * luma_srgb;

    const double ad = std::fabs(l_delta);
    const double u_fade = std::clamp((ad - 0.4) / (2.0 - 0.4), 0.0, 1.0);
    const double w = (u_fade * u_fade * (3.0 - 2.0 * u_fade)) * shadow_rolloff_w(Y_orig);
    if (w <= 1e-6) {
        encode_srgb_display_to_working_space(gray, gray, gray, input_space, out_r, out_g, out_b);
        return;
    }

    double tr = gray, tg = gray, tb = gray;
    if (l_delta > 0.0) {
        const double t = std::clamp((ad - 0.4) / 7.6, 0.0, 1.0);
        tr = (0.11 + t * (0.41 - 0.11)) * shade;
        tg = (0.77 + t * (0.94 - 0.77)) * shade;
        tb = (0.85 + t * (1.00 - 0.85)) * shade;
    } else if (ad < 4.5) {
        const double t = std::clamp((ad - 0.4) / 4.1, 0.0, 1.0);
        tr = (0.42 + t * (0.83 - 0.42)) * shade;
        tg = (0.18 + t * (0.28 - 0.18)) * shade;
        tb = (0.84 + t * (0.61 - 0.84)) * shade;
    } else {
        const double t = std::clamp((ad - 4.5) / 7.5, 0.0, 1.0);
        tr = (0.83 + t * (0.99 - 0.83)) * shade;
        tg = (0.28 + t * (0.89 - 0.28)) * shade;
        tb = (0.61 + t * (0.30 - 0.61)) * shade;
    }
    const double sr = std::clamp(gray + w * (tr - gray), 0.0, 1.0);
    const double sg = std::clamp(gray + w * (tg - gray), 0.0, 1.0);
    const double sb = std::clamp(gray + w * (tb - gray), 0.0, 1.0);
    encode_srgb_display_to_working_space(sr, sg, sb, input_space, out_r, out_g, out_b);
}

// Optional bottom-left False-Color Legend bar (6 exact stops, working/output-space encoded)
// OpenFX origin: y_rel = 0 is the bottom edge of the frame.
// Supports both Mode 0/2/3 (Residual Gamma) and Mode 1 (Bidirectional Applied Delta L*).
inline bool eval_false_color_legend_pixel(
    int x_rel, int y_rel, int frame_w, int frame_h,
    int32_t output_space,
    float& out_r, float& out_g, float& out_b,
    int32_t fc_mode = 0
) {
    if (frame_w < 240 || frame_h < 120) return false;
    const int margin_x = std::max(12, frame_w / 50);
    const int margin_y = std::max(10, frame_h / 50);
    const int bar_w = std::min(std::max(180, (frame_w * 42) / 100), 540);
    const int bar_h = std::clamp(frame_h / 42, 12, 26);
    const int pad = 3;

    if (x_rel < margin_x - pad || x_rel >= margin_x + bar_w + pad ||
        y_rel < margin_y - pad || y_rel >= margin_y + bar_h + pad) {
        return false;
    }
    if (x_rel < margin_x || x_rel >= margin_x + bar_w ||
        y_rel < margin_y || y_rel >= margin_y + bar_h) {
        // Dark border frame (#0D1118)
        encode_srgb_display_to_working_space(0.051, 0.067, 0.094, output_space, out_r, out_g, out_b);
        return true;
    }
    const int lx = x_rel - margin_x;
    const int seg = std::clamp((lx * 6) / bar_w, 0, 5);
    const int seg_end = ((seg + 1) * bar_w) / 6;
    if (lx >= seg_end - 2 && seg < 5) {
        encode_srgb_display_to_working_space(0.051, 0.067, 0.094, output_space, out_r, out_g, out_b);
        return true;
    }
    static constexpr double kLegendGammaRgb[6][3] = {
        {0.18, 0.43, 0.90},  // < 0.98 Blue (over-comp / negative HK)
        {0.60, 0.63, 0.67},  // 0.98 - 1.02 Neutral Gray (balanced)
        {0.96, 0.82, 0.18},  // 1.05 Gold
        {0.98, 0.53, 0.10},  // 1.12 Orange
        {0.91, 0.14, 0.17},  // 1.22 Crimson
        {0.91, 0.12, 0.77},  // 1.34+ Magenta
    };
    static constexpr double kLegendDeltaLstarRgb[6][3] = {
        {0.99, 0.89, 0.30},  // -12 L* Bright Gold (strong HK darken)
        {0.83, 0.28, 0.61},  // -5 L* Pink
        {0.42, 0.18, 0.84},  // -1.5 L* Purple
        {0.60, 0.63, 0.67},  // 0 L* Neutral Gray
        {0.11, 0.77, 0.85},  // +2 L* Cyan (HK lift)
        {0.41, 0.94, 1.00},  // +8 L* Bright Aqua
    };
    const auto& pal = (fc_mode == 1) ? kLegendDeltaLstarRgb : kLegendGammaRgb;
    encode_srgb_display_to_working_space(
        pal[seg][0], pal[seg][1], pal[seg][2],
        output_space, out_r, out_g, out_b
    );
    return true;
}

// Broadcast Out-of-Gamut & HDR/Clip-Ceiling Diagnostic Mask (1:1 identical with WebGL2 & Metal GPU)
//   Display-referred: Hot Magenta = sRGB OOG (<0 or >1), Amber Gold = Near-Clip Ceiling (>=99.2%)
//   Scene-referred:   Hot Magenta = True Chromaticity OOG (negative sRGB primary!), Ice Cyan = HDR Highlight (Y > 1.0)
inline void oog_mask_color(
    double sr_lin, double sg_lin, double sb_lin, double Y_luma,
    int32_t input_space, float& out_r, float& out_g, float& out_b,
    int32_t encode_space = -1
) {
    const int32_t enc_sp = (encode_space >= 0 && encode_space <= 6) ? encode_space : input_space;
    const bool scene_ref = is_scene_referred_space(input_space);
    if (scene_ref) {
        if (sr_lin < -1e-4 || sg_lin < -1e-4 || sb_lin < -1e-4) {
            encode_srgb_display_to_working_space(1.0, 0.14, 0.58, enc_sp, out_r, out_g, out_b);
            return;
        }
        if (Y_luma > 1.0001) {
            encode_srgb_display_to_working_space(0.18, 0.85, 1.0, enc_sp, out_r, out_g, out_b);
            return;
        }
        const double gv = std::clamp(srgb_oetf_1(y_vis_c1(Y_luma)), 0.0, 1.0) * 0.78;
        encode_srgb_display_to_working_space(gv, gv, gv, enc_sp, out_r, out_g, out_b);
        return;
    }
    const bool true_oog = (sr_lin < -1e-4 || sg_lin < -1e-4 || sb_lin < -1e-4 ||
                           sr_lin > 1.0001 || sg_lin > 1.0001 || sb_lin > 1.0001);
    if (true_oog) {
        encode_srgb_display_to_working_space(1.0, 0.14, 0.58, enc_sp, out_r, out_g, out_b);
        return;
    }
    const double c_max = std::max({sr_lin, sg_lin, sb_lin});
    const double c_min = std::min({sr_lin, sg_lin, sb_lin});
    if (c_max >= 0.992 && (c_max - c_min) > 0.04) {
        encode_srgb_display_to_working_space(1.0, 0.72, 0.14, enc_sp, out_r, out_g, out_b);
        return;
    }
    const double gv = std::clamp(srgb_oetf_1(y_vis_c1(Y_luma)), 0.0, 1.0) * 0.78;
    encode_srgb_display_to_working_space(gv, gv, gv, enc_sp, out_r, out_g, out_b);
}

// Constant-Y radial gamut compression on linear RGB in the given target display space ([0,1]^3)
inline void radial_compress_linear_rgb(
    double r, double g_ch, double b, int32_t target_space,
    double& out_r, double& out_g, double& out_b
) {
    const auto& M_to = matrix_to_xyz_for_space(target_space);
    const double y_luma = M_to[1][0] * r + M_to[1][1] * g_ch + M_to[1][2] * b;
    const double gray = std::clamp(y_luma, 0.0, 1.0);
    const double dr = r - gray, dg = g_ch - gray, db = b - gray;
    double alpha = 1.0;
    const double tol = 1e-9;
    auto shrink = [&](double d) {
        if (d < -tol) alpha = std::min(alpha, -gray / d);
        else if (d > tol) alpha = std::min(alpha, (1.0 - gray) / d);
    };
    shrink(dr); shrink(dg); shrink(db);
    alpha = std::clamp(alpha, 0.0, 1.0);
    out_r = std::clamp(gray + alpha * dr, 0.0, 1.0);
    out_g = std::clamp(gray + alpha * dg, 0.0, 1.0);
    out_b = std::clamp(gray + alpha * db, 0.0, 1.0);
}

// Constant-Y radial gamut compression into the active display working space ([0,1]^3):
//   sRGB / Rec.709 / Linear -> sRGB gamut; Display P3 -> P3 gamut; Rec.2020 -> Rec.2020 gamut.
inline void radial_compress_working_space(
    double Xc, double Yc, double Zc, int32_t target_space,
    double& out_r, double& out_g, double& out_b
) {
    const auto& M_from = matrix_from_xyz_for_space(target_space);
    const double r = M_from[0][0] * Xc + M_from[0][1] * Yc + M_from[0][2] * Zc;
    const double g_ch = M_from[1][0] * Xc + M_from[1][1] * Yc + M_from[1][2] * Zc;
    const double b = M_from[2][0] * Xc + M_from[2][1] * Yc + M_from[2][2] * Zc;
    radial_compress_linear_rgb(r, g_ch, b, target_space, out_r, out_g, out_b);
}

// Unified Output Space Transform linear stage (CST + Optional C^1 Filmic Luminance DRT + Soft Constant-Y Gamut Map)
inline void compute_output_linear_rgb(
    double Xc, double Yc, double Zc,
    int32_t in_space, int32_t out_space,
    int32_t drt_enable, int32_t gamut_compress,
    double& out_r, double& out_g, double& out_b
) {
    const auto& M_from = matrix_from_xyz_for_space(out_space);
    double r = M_from[0][0] * Xc + M_from[0][1] * Yc + M_from[0][2] * Zc;
    double g = M_from[1][0] * Xc + M_from[1][1] * Yc + M_from[1][2] * Zc;
    double b = M_from[2][0] * Xc + M_from[2][1] * Yc + M_from[2][2] * Zc;

    if (out_space != in_space && drt_enable != 0 && !is_scene_referred_space(out_space)) {
        if (is_scene_referred_space(in_space)) {
            const double yc = std::max(Yc, 0.0);
            const double y_disp = (yc <= 0.18) ? yc : (0.18 + (0.82 * (yc - 0.18)) / ((yc - 0.18) + 0.82));
            const double sc = (yc > 1e-6) ? (y_disp / yc) : 0.0;
            r *= sc; g *= sc; b *= sc;
            const double u_des = std::clamp((y_disp - 0.55) / (0.98 - 0.55), 0.0, 1.0);
            const double desat = (u_des * u_des * (3.0 - 2.0 * u_des)) * 0.65;
            r += desat * (y_disp - r);
            g += desat * (y_disp - g);
            b += desat * (y_disp - b);
        }
        radial_compress_linear_rgb(r, g, b, out_space, r, g, b);
    } else if (gamut_compress != 0 && !is_unbounded_wide_gamut(out_space)) {
        radial_compress_linear_rgb(r, g, b, out_space, r, g, b);
    }

    out_r = r;
    out_g = g;
    out_b = b;
}

// Unified Output Space Transform (CST + Optional C^1 Filmic Luminance DRT + Soft Constant-Y Gamut Map)
//   - When out_space == in_space (Pure HK): bit-exact with v3.11.0 (no unwanted tone curve).
//   - When out_space != in_space: exact CIE XYZ CST + optional Filmic DRT (1:1 Metal / WebGL2 / .cube LUT).
inline void encode_xyz_to_output_space(
    double Xc, double Yc, double Zc,
    int32_t in_space, int32_t out_space,
    int32_t drt_enable, int32_t gamut_compress,
    float& out_r, float& out_g, float& out_b
) {
    double r = 0.0, g = 0.0, b = 0.0;
    compute_output_linear_rgb(Xc, Yc, Zc, in_space, out_space, drt_enable, gamut_compress, r, g, b);
    out_r = static_cast<float>(encode_transfer_1(r, out_space));
    out_g = static_cast<float>(encode_transfer_1(g, out_space));
    out_b = static_cast<float>(encode_transfer_1(b, out_space));
}

// ---------------------------------------------------------------------------
// Core single-pixel HK processor (bit-exact with Python colorlab float64)
// ---------------------------------------------------------------------------
inline void process_pixel_rgb(
    float in_r, float in_g, float in_b,
    const HKParams& params,
    float& out_r, float& out_g, float& out_b,
    bool false_color_after = false
) {
    // Guard non-finite inputs
    if (!std::isfinite(in_r) || !std::isfinite(in_g) || !std::isfinite(in_b)) {
        out_r = in_r;
        out_g = in_g;
        out_b = in_b;
        return;
    }

    // View Mode == Original: exact passthrough
    if (params.view_mode == VIEW_ORIGINAL) {
        out_r = in_r;
        out_g = in_g;
        out_b = in_b;
        return;
    }

    const float active_strength = params.bypass ? 0.0f : params.strength;
    const int32_t out_space = effective_output_space(params);
    const bool cst_active = (out_space != params.input_space);

    // Fast path: zero strength and normal HK-Comp output without gamut compression or Output CST
    if (active_strength <= 0.0f && params.view_mode == VIEW_HK_COMP && !params.gamut_compress && !cst_active) {
        out_r = in_r;
        out_g = in_g;
        out_b = in_b;
        return;
    }

    // 1. Decode to linear RGB in the selected input space
    const double lr = decode_transfer_1(static_cast<double>(in_r), params.input_space);
    const double lg = decode_transfer_1(static_cast<double>(in_g), params.input_space);
    const double lb = decode_transfer_1(static_cast<double>(in_b), params.input_space);

    // 2. Linear RGB -> CIE XYZ (D65)
    const auto& M_to_xyz = matrix_to_xyz_for_space(params.input_space);
    const double X = M_to_xyz[0][0] * lr + M_to_xyz[0][1] * lg + M_to_xyz[0][2] * lb;
    const double Y = M_to_xyz[1][0] * lr + M_to_xyz[1][1] * lg + M_to_xyz[1][2] * lb;
    const double Z = M_to_xyz[2][0] * lr + M_to_xyz[2][1] * lg + M_to_xyz[2][2] * lb;

    const double denom = X + 15.0 * Y + 3.0 * Z;
    double gamma_obj = 1.0;
    double scale = 1.0;
    double theta = 0.0, s_uv = 0.0;

    if (Y > 1e-6 && denom > 1e-6) {
        gamma_obj = nayatani_gamma_from_xyz(X, Y, Z, params, theta, s_uv);

        // 5. Compute luminance compensation ratio Y_comp / Y
        double y_comp = Y;
        if (params.mode == MODE_OBJECT_LSTAR) {
            const double lstar = y_to_lstar(Y);
            const double lstar_comp = lstar / gamma_obj;
            y_comp = lstar_to_y(lstar_comp);
        } else if (params.mode == MODE_LUMINOUS_RATIO) {
            const double g_base = gamma_obj + 0.3086;
            const double gamma_lum = std::max(0.1, 0.4462 * g_base * g_base * g_base);
            y_comp = Y / gamma_lum;
        } else {
            // MODE_LEGACY_LINEAR
            y_comp = Y / gamma_obj;
        }

        double eff_strength = static_cast<double>(active_strength);
        if (params.skin_protect > 0.0f) {
            const double w_skin = compute_skin_weight(theta, s_uv);
            eff_strength *= (1.0 - static_cast<double>(params.skin_protect) * w_skin);
        }

        const double full_scale = y_comp / Y;
        scale = std::clamp(1.0 + eff_strength * (full_scale - 1.0), 0.05, 2.5);
    }

    // OOG Mask mode (false_color_after == false -> Before pre-HK OOG, true -> After post-HK/CST/DRT/compress OOG)
    if (params.view_mode == VIEW_OOG_MASK) {
        if (!false_color_after) {
            const double sr0 = kXYZ_TO_SRGB[0][0] * X + kXYZ_TO_SRGB[0][1] * Y + kXYZ_TO_SRGB[0][2] * Z;
            const double sg0 = kXYZ_TO_SRGB[1][0] * X + kXYZ_TO_SRGB[1][1] * Y + kXYZ_TO_SRGB[1][2] * Z;
            const double sb0 = kXYZ_TO_SRGB[2][0] * X + kXYZ_TO_SRGB[2][1] * Y + kXYZ_TO_SRGB[2][2] * Z;
            oog_mask_color(sr0, sg0, sb0, Y, params.input_space, out_r, out_g, out_b, out_space);
            return;
        }
        double lr1 = 0.0, lg1 = 0.0, lb1 = 0.0;
        compute_output_linear_rgb(
            X * scale, Y * scale, Z * scale,
            params.input_space, out_space,
            params.drt_enable, params.gamut_compress,
            lr1, lg1, lb1
        );
        const auto& M_out_to_xyz = matrix_to_xyz_for_space(out_space);
        const double Xc0 = M_out_to_xyz[0][0] * lr1 + M_out_to_xyz[0][1] * lg1 + M_out_to_xyz[0][2] * lb1;
        const double Yc0 = M_out_to_xyz[1][0] * lr1 + M_out_to_xyz[1][1] * lg1 + M_out_to_xyz[1][2] * lb1;
        const double Zc0 = M_out_to_xyz[2][0] * lr1 + M_out_to_xyz[2][1] * lg1 + M_out_to_xyz[2][2] * lb1;
        const double sr1 = kXYZ_TO_SRGB[0][0] * Xc0 + kXYZ_TO_SRGB[0][1] * Yc0 + kXYZ_TO_SRGB[0][2] * Zc0;
        const double sg1 = kXYZ_TO_SRGB[1][0] * Xc0 + kXYZ_TO_SRGB[1][1] * Yc0 + kXYZ_TO_SRGB[1][2] * Zc0;
        const double sb1 = kXYZ_TO_SRGB[2][0] * Xc0 + kXYZ_TO_SRGB[2][1] * Yc0 + kXYZ_TO_SRGB[2][2] * Zc0;
        oog_mask_color(sr1, sg1, sb1, Yc0, out_space, out_r, out_g, out_b, out_space);
        return;
    }

    // False-color visualization mode:
    //   false_color_after == false -> Before raw Gamma_orig heatmap (e.g. Left side of Split Mode 0/2, or Full Mode 2)
    //   false_color_after == true  -> After live map (Mode 0 = Residual Gamma_after with crisp Y_orig backdrop,
    //                                                 Mode 1 = Applied Delta L* Impact)
    if (params.false_color && !false_color_after) {
        const double w_sh = shadow_rolloff_w(Y);
        const double g_vis = 1.0 + w_sh * (gamma_obj - 1.0);
        gamma_false_color(g_vis, Y, out_r, out_g, out_b, out_space, false);
        return;
    }

    // 6. Chromaticity-preserving radial XYZ scaling
    double Xc = X * scale;
    double Yc = Y * scale;
    double Zc = Z * scale;

    if (params.false_color && false_color_after) {
        double g_out = gamma_obj;
        double y_out = Yc;
        if (params.gamut_compress && !is_unbounded_wide_gamut(out_space) && Yc > 1e-6) {
            double wr, wg, wb;
            radial_compress_working_space(Xc, Yc, Zc, out_space, wr, wg, wb);
            const auto& M_out_to_xyz = matrix_to_xyz_for_space(out_space);
            const double Xg = M_out_to_xyz[0][0] * wr + M_out_to_xyz[0][1] * wg + M_out_to_xyz[0][2] * wb;
            const double Yg = M_out_to_xyz[1][0] * wr + M_out_to_xyz[1][1] * wg + M_out_to_xyz[1][2] * wb;
            const double Zg = M_out_to_xyz[2][0] * wr + M_out_to_xyz[2][1] * wg + M_out_to_xyz[2][2] * wb;
            double th2 = 0.0, suv2 = 0.0;
            g_out = nayatani_gamma_from_xyz(Xg, Yg, Zg, params, th2, suv2);
            y_out = Yg;
        }
        const double l_orig = y_to_lstar(Y);
        const double l_after = y_to_lstar(y_out);
        if (params.fc_mode == 1) {
            delta_lstar_false_color(l_after - l_orig, Y, out_r, out_g, out_b, out_space);
            return;
        }
        double gamma_after = 1.0;
        const double w_sh = shadow_rolloff_w(Y);
        if (Y > 1e-5 && l_orig > 1e-5) {
            const double raw_ratio = (l_after * g_out) / l_orig;
            const double clamped = std::isfinite(raw_ratio) ? std::clamp(raw_ratio, 0.25, 2.5) : 1.0;
            gamma_after = 1.0 + w_sh * (clamped - 1.0);
        }
        // Use reference Y (with 0.88 crisp neutral backdrop) so balanced After regions stay legible
        gamma_false_color(gamma_after, Y, out_r, out_g, out_b, out_space, true);
        return;
    }

    // 7-9. Output Space Transform (Pure HK when out_space == input_space; CST + Optional Filmic DRT otherwise)
    encode_xyz_to_output_space(
        Xc, Yc, Zc, params.input_space, out_space,
        params.drt_enable, params.gamut_compress,
        out_r, out_g, out_b
    );
}

}  // namespace early_one

#endif  // EARLY_ONE_KERNEL_HPP
