#import <Foundation/Foundation.h>
#import <Metal/Metal.h>

#include <atomic>
#include <cstdio>
#include <mutex>
#include <unordered_map>

#include "early_one_bridge.hpp"
#include "early_one_kernel.hpp"

namespace {

struct MetalUniforms {
    int32_t width;
    int32_t height;
    int32_t src_stride_floats;
    int32_t dst_stride_floats;
    float la;
    float strength;
    float skin_protect;
    float split_pos;
    float split_angle;
    float k_br;
    int32_t input_space;
    int32_t output_space;
    int32_t drt_enable;
    int32_t method;
    int32_t mode;
    int32_t gamut_compress;
    int32_t false_color;
    int32_t view_mode;
    int32_t fc_mode;
    int32_t split_enable;
    int32_t show_legend;
    int32_t bypass;
};

static const char* kEarlyOneMetalSource = R"MSL(
#include <metal_stdlib>
using namespace metal;

struct EarlyOneUniforms {
    int width;
    int height;
    int src_stride_floats;
    int dst_stride_floats;
    float la;
    float strength;
    float skin_protect;
    float split_pos;
    float split_angle;
    float k_br;
    int input_space;
    int output_space;
    int drt_enable;
    int method;
    int mode;
    int gamut_compress;
    int false_color;
    int view_mode;
    int fc_mode;
    int split_enable;
    int show_legend;
    int bypass;
};

constant float kD65_U_PRIME = 0.1978300066428368f;
constant float kD65_V_PRIME = 0.4683199949387910f;
constant float kCIE_E       = 0.008856451679035631f;
constant float kCIE_K       = 903.2962962962963f;

constant float kDI_A        = 0.0075f;
constant float kDI_B        = 7.0f;
constant float kDI_C        = 0.07329248f;
constant float kDI_M        = 10.44426855f;
constant float kDI_LIN_CUT  = 0.00262409f;
constant float kDI_LOG_CUT  = 0.02740668f;

constant float kACES_X_BRK  = 0.0078125f;
constant float kACES_Y_BRK  = 0.15525114f;
constant float kACES_A      = 10.54023774f;
constant float kACES_B      = 0.07290553f;

inline float srgb_eotf_1(float v) {
    float s = (v < 0.0f) ? -1.0f : 1.0f;
    float av = fabs(v);
    float lin = (av <= 0.040449936f) ? (av / 12.92f) : pow((av + 0.055f) / 1.055f, 2.4f);
    return s * lin;
}

inline float srgb_oetf_1(float l) {
    float s = (l < 0.0f) ? -1.0f : 1.0f;
    float al = fabs(l);
    float enc = (al <= 0.0031308f) ? (12.92f * al) : (1.055f * pow(al, 1.0f / 2.4f) - 0.055f);
    return s * enc;
}

inline float gamma24_eotf_1(float v) {
    float s = (v < 0.0f) ? -1.0f : 1.0f;
    return s * pow(fabs(v), 2.4f);
}

inline float gamma24_oetf_1(float l) {
    float s = (l < 0.0f) ? -1.0f : 1.0f;
    return s * pow(fabs(l), 1.0f / 2.4f);
}

inline float di_eotf_1(float v) {
    return (v <= kDI_LOG_CUT) ? (v / kDI_M) : (exp2((v / kDI_C) - kDI_B) - kDI_A);
}

inline float di_oetf_1(float l) {
    return (l <= kDI_LIN_CUT) ? (l * kDI_M) : ((log2(l + kDI_A) + kDI_B) * kDI_C);
}

inline float acescct_eotf_1(float v) {
    return (v <= kACES_Y_BRK) ? ((v - kACES_B) / kACES_A) : exp2(v * 17.52f - 9.72f);
}

inline float acescct_oetf_1(float l) {
    return (l <= kACES_X_BRK) ? (kACES_A * l + kACES_B) : ((log2(max(l, 1e-12f)) + 9.72f) / 17.52f);
}

inline float3 rgb_lin_to_xyz(float3 lin, int space) {
    if (space == 3) {
        return float3(
             0.70062239f * lin.x + 0.14877482f * lin.y + 0.10105872f * lin.z,
             0.27411851f * lin.x + 0.87363190f * lin.y - 0.14775041f * lin.z,
            -0.09896291f * lin.x - 0.13789533f * lin.y + 1.32591599f * lin.z);
    }
    if (space == 4) {
        return float3(
             0.48657095f * lin.x + 0.26566769f * lin.y + 0.19821729f * lin.z,
             0.22897456f * lin.x + 0.69173852f * lin.y + 0.07928691f * lin.z,
             0.04511338f * lin.y + 1.04394437f * lin.z);
    }
    if (space == 5) {
        return float3(
             0.63695805f * lin.x + 0.14461690f * lin.y + 0.16888098f * lin.z,
             0.26270021f * lin.x + 0.67799807f * lin.y + 0.05930172f * lin.z,
             0.02807269f * lin.y + 1.06098506f * lin.z);
    }
    if (space == 6) {
        return float3(
             0.65223754f * lin.x + 0.12823614f * lin.y + 0.16998225f * lin.z,
             0.26767218f * lin.x + 0.67433999f * lin.y + 0.05798783f * lin.z,
            -0.00538182f * lin.x + 0.00136906f * lin.y + 1.09307051f * lin.z);
    }
    return float3(
        0.41239080f * lin.x + 0.35758434f * lin.y + 0.18048079f * lin.z,
        0.21263901f * lin.x + 0.71516868f * lin.y + 0.07219232f * lin.z,
        0.01933082f * lin.x + 0.11919478f * lin.y + 0.95053215f * lin.z);
}

inline float3 xyz_to_rgb_lin(float3 xyz, int space) {
    if (space == 3) {
        return float3(
             1.51667204f * xyz.x - 0.28147805f * xyz.y - 0.14696363f * xyz.z,
            -0.46491710f * xyz.x + 1.25142378f * xyz.y + 0.17488461f * xyz.z,
             0.06484905f * xyz.x + 0.10913934f * xyz.y + 0.76141462f * xyz.z);
    }
    if (space == 4) {
        return float3(
             2.49349691f * xyz.x - 0.93138362f * xyz.y - 0.40271078f * xyz.z,
            -0.82948897f * xyz.x + 1.76266406f * xyz.y + 0.02362469f * xyz.z,
             0.03584583f * xyz.x - 0.07617239f * xyz.y + 0.95688452f * xyz.z);
    }
    if (space == 5) {
        return float3(
             1.71665119f * xyz.x - 0.35567078f * xyz.y - 0.25336628f * xyz.z,
            -0.66668435f * xyz.x + 1.61648124f * xyz.y + 0.01576855f * xyz.z,
             0.01763986f * xyz.x - 0.04277061f * xyz.y + 0.94210312f * xyz.z);
    }
    if (space == 6) {
        return float3(
             1.66058533f * xyz.x - 0.31529556f * xyz.y - 0.24150933f * xyz.z,
            -0.65992606f * xyz.x + 1.60839147f * xyz.y + 0.01729859f * xyz.z,
             0.00900257f * xyz.x - 0.00356688f * xyz.y + 0.91364331f * xyz.z);
    }
    return float3(
         3.24096994f * xyz.x - 1.53738318f * xyz.y - 0.49861076f * xyz.z,
        -0.96924364f * xyz.x + 1.87596750f * xyz.y + 0.04155506f * xyz.z,
         0.05563008f * xyz.x - 0.20397696f * xyz.y + 1.05697151f * xyz.z);
}

inline float3 decode_working_transfer(float3 rgb, int space) {
    if (space == 0 || space == 4) return float3(srgb_eotf_1(rgb.x), srgb_eotf_1(rgb.y), srgb_eotf_1(rgb.z));
    if (space == 1 || space == 5) return float3(gamma24_eotf_1(rgb.x), gamma24_eotf_1(rgb.y), gamma24_eotf_1(rgb.z));
    if (space == 3) return float3(di_eotf_1(rgb.x), di_eotf_1(rgb.y), di_eotf_1(rgb.z));
    if (space == 6) return float3(acescct_eotf_1(rgb.x), acescct_eotf_1(rgb.y), acescct_eotf_1(rgb.z));
    return rgb;
}

inline float3 encode_working_transfer(float3 lin, int space) {
    if (space == 0 || space == 4) return float3(srgb_oetf_1(lin.x), srgb_oetf_1(lin.y), srgb_oetf_1(lin.z));
    if (space == 1 || space == 5) return float3(gamma24_oetf_1(lin.x), gamma24_oetf_1(lin.y), gamma24_oetf_1(lin.z));
    if (space == 3) return float3(di_oetf_1(lin.x), di_oetf_1(lin.y), di_oetf_1(lin.z));
    if (space == 6) return float3(acescct_oetf_1(lin.x), acescct_oetf_1(lin.y), acescct_oetf_1(lin.z));
    return lin;
}

inline float3 luma_weights_for_space(int space) {
    if (space == 4) return float3(0.22897456f, 0.69173852f, 0.07928691f);
    if (space == 5) return float3(0.26270021f, 0.67799807f, 0.05930172f);
    return float3(0.21263901f, 0.71516868f, 0.07219232f);
}

inline float3 radial_compress_linear_rgb(float3 lin, int target_space) {
    float3 lw = luma_weights_for_space(target_space);
    float g = clamp(dot(lin, lw), 0.0f, 1.0f);
    float3 d = lin - float3(g);
    float a = 1.0f;
    const float tol = 1e-7f;
    if (d.x < -tol) a = min(a, -g / d.x); else if (d.x > tol) a = min(a, (1.0f - g) / d.x);
    if (d.y < -tol) a = min(a, -g / d.y); else if (d.y > tol) a = min(a, (1.0f - g) / d.y);
    if (d.z < -tol) a = min(a, -g / d.z); else if (d.z > tol) a = min(a, (1.0f - g) / d.z);
    return clamp(float3(g) + clamp(a, 0.0f, 1.0f) * d, 0.0f, 1.0f);
}

inline float3 compute_output_linear_rgb(
    float3 xyz_c, int in_space, int out_space, int drt_enable, int gamut_compress
) {
    float3 out_lin = xyz_to_rgb_lin(xyz_c, out_space);
    bool in_scene = (in_space == 2 || in_space == 3 || in_space == 6);
    bool out_scene = (out_space == 2 || out_space == 3 || out_space == 6);
    bool out_unbounded = (out_space == 3 || out_space == 6);

    if (out_space != in_space && drt_enable != 0 && !out_scene) {
        if (in_scene) {
            float yc = max(xyz_c.y, 0.0f);
            float y_disp = (yc <= 0.18f) ? yc : (0.18f + (0.82f * (yc - 0.18f)) / ((yc - 0.18f) + 0.82f));
            float sc = (yc > 1e-6f) ? (y_disp / yc) : 0.0f;
            out_lin *= sc;
            float desat = smoothstep(0.55f, 0.98f, y_disp) * 0.65f;
            out_lin = mix(out_lin, float3(y_disp), desat);
        }
        out_lin = radial_compress_linear_rgb(out_lin, out_space);
    } else if (gamut_compress != 0 && !out_unbounded) {
        out_lin = radial_compress_linear_rgb(out_lin, out_space);
    }
    return out_lin;
}

inline float3 encode_xyz_to_output_space(
    float3 xyz_c, int in_space, int out_space, int drt_enable, int gamut_compress
) {
    float3 out_lin = compute_output_linear_rgb(xyz_c, in_space, out_space, drt_enable, gamut_compress);
    return encode_working_transfer(out_lin, out_space);
}

inline float safe_cbrt(float x) {
    return (x <= 0.0f) ? 0.0f : pow(x, 1.0f / 3.0f);
}

inline float y_to_lstar(float y) {
    float cy = max(y, 0.0f);
    return (cy <= kCIE_E) ? (kCIE_K * cy) : (116.0f * safe_cbrt(cy) - 16.0f);
}

inline float lstar_to_y(float lstar) {
    float cls = max(lstar, 0.0f);
    if (cls <= 8.0f) return cls / kCIE_K;
    float f = (cls + 16.0f) / 116.0f;
    return f * f * f;
}

// C^1-continuous HDR display luma shoulder at y0 = 0.80 (h = 0.20)
inline float y_vis_c1(float y) {
    if (y <= 0.0f) return 0.0f;
    if (y <= 0.80f) return y;
    float t = y - 0.80f;
    return 0.80f + (0.20f * t) / (t + 0.20f);
}

inline float shadow_rolloff_w(float y) {
    return smoothstep(0.002f, 0.018f, y);
}

inline float nayatani_gamma_xyz(float3 xyz, int method, float k_br, thread float& out_theta, thread float& out_s_uv) {
    float denom = xyz.x + 15.0f * xyz.y + 3.0f * xyz.z;
    if (!(xyz.y > 1e-6f && denom > 1e-6f)) {
        out_theta = 0.0f;
        out_s_uv = 0.0f;
        return 1.0f;
    }
    float u_p = (4.0f * xyz.x) / denom;
    float v_p = (9.0f * xyz.y) / denom;
    float du = u_p - kD65_U_PRIME;
    float dv = v_p - kD65_V_PRIME;
    float s_uv = 13.0f * length(float2(du, dv));
    float theta = (fabs(du) + fabs(dv) > 1e-9f) ? atan2(dv, du) : 0.0f;
    out_theta = theta;
    out_s_uv = s_uv;
    float q = -0.01585f
              - 0.03017f * cos(theta)
              - 0.04556f * cos(2.0f * theta)
              - 0.02667f * cos(3.0f * theta)
              - 0.00295f * cos(4.0f * theta)
              + 0.14592f * sin(theta)
              + 0.05084f * sin(2.0f * theta)
              - 0.01900f * sin(3.0f * theta)
              - 0.00764f * sin(4.0f * theta);
    float a_method = (method == 1) ? -0.134f : -0.866f;
    return max(0.25f, 1.0f + (a_method * q + 0.0872f * k_br) * s_uv);
}

inline float3 encode_srgb_display_to_working_space(float3 sr, int input_space) {
    float3 c = clamp(sr, 0.0f, 1.0f);
    if (input_space == 0) return c;
    float3 lin = float3(srgb_eotf_1(c.x), srgb_eotf_1(c.y), srgb_eotf_1(c.z));
    if (input_space == 1) {
        return float3(gamma24_oetf_1(lin.x), gamma24_oetf_1(lin.y), gamma24_oetf_1(lin.z));
    }
    if (input_space == 2) {
        return lin;
    }
    float3 xyz = rgb_lin_to_xyz(lin, 0);
    float3 dst_lin = xyz_to_rgb_lin(xyz, input_space);
    return encode_working_transfer(dst_lin, input_space);
}

// Single-Scale Metrology HK False-Color (1:1 identical with C++ & WebGL2)
//   Gamma < 0.98:         Blue -> Deep Navy (negative HK / over-comp ONLY)
//   0.98 <= Gamma <= 1.02: Neutral Gray (+/-2% deadband)
//   Gamma > 1.02:         Gold -> Orange -> Crimson -> Magenta
inline float3 gamma_false_color_srgb(float gamma_val, float Y_luma, bool crisp_after_base = false) {
    float luma_srgb = clamp(srgb_oetf_1(y_vis_c1(Y_luma)), 0.0f, 1.0f);
    float3 gray = float3((crisp_after_base ? 0.88f : 0.82f) * luma_srgb);
    float shade = 0.10f * smoothstep(0.0f, 0.12f, luma_srgb) + 0.90f * luma_srgb;

    float d = gamma_val - 1.0f;
    float ad = fabs(d);
    float w = smoothstep(0.020f, 0.050f, ad);
    if (w <= 1e-5f) return gray;

    float3 col;
    if (d < 0.0f) {
        float t = clamp((ad - 0.020f) / 0.120f, 0.0f, 1.0f);
        col = mix(float3(0.18f, 0.43f, 0.90f), float3(0.12f, 0.17f, 0.60f), t) * shade;
    } else if (d < 0.12f) {
        float t = clamp((d - 0.020f) / 0.100f, 0.0f, 1.0f);
        col = mix(float3(0.96f, 0.82f, 0.18f), float3(0.98f, 0.53f, 0.10f), t) * shade;
    } else if (d < 0.22f) {
        float t = (d - 0.12f) / 0.100f;
        col = mix(float3(0.98f, 0.53f, 0.10f), float3(0.91f, 0.14f, 0.17f), t) * shade;
    } else {
        float t = clamp((d - 0.22f) / 0.120f, 0.0f, 1.0f);
        col = mix(float3(0.91f, 0.14f, 0.17f), float3(0.91f, 0.12f, 0.77f), t) * shade;
    }
    return clamp(mix(gray, col, w), 0.0f, 1.0f);
}

inline float3 delta_lstar_false_color_srgb(float l_delta, float Y_orig) {
    float luma_srgb = clamp(srgb_oetf_1(y_vis_c1(Y_orig)), 0.0f, 1.0f);
    float3 gray = float3(0.88f * luma_srgb);
    float shade = 0.10f * smoothstep(0.0f, 0.12f, luma_srgb) + 0.90f * luma_srgb;
    float ad = fabs(l_delta);
    float w = smoothstep(0.4f, 2.0f, ad) * shadow_rolloff_w(Y_orig);
    if (w <= 1e-5f) return gray;
    float3 col;
    if (l_delta > 0.0f) {
        float t = clamp((ad - 0.4f) / 7.6f, 0.0f, 1.0f);
        col = mix(float3(0.11f, 0.77f, 0.85f), float3(0.41f, 0.94f, 1.00f), t) * shade;
    } else if (ad < 4.5f) {
        float t = clamp((ad - 0.4f) / 4.1f, 0.0f, 1.0f);
        col = mix(float3(0.42f, 0.18f, 0.84f), float3(0.83f, 0.28f, 0.61f), t) * shade;
    } else {
        float t = clamp((ad - 4.5f) / 7.5f, 0.0f, 1.0f);
        col = mix(float3(0.83f, 0.28f, 0.61f), float3(0.99f, 0.89f, 0.30f), t) * shade;
    }
    return clamp(mix(gray, col, w), 0.0f, 1.0f);
}

inline float3 oog_mask_srgb(float3 sr_lin, float Y_luma, int input_space) {
    bool scene_ref = (input_space == 2 || input_space == 3 || input_space == 6);
    if (scene_ref) {
        if (sr_lin.x < -1e-4f || sr_lin.y < -1e-4f || sr_lin.z < -1e-4f) {
            return float3(1.0f, 0.14f, 0.58f);
        }
        if (Y_luma > 1.0001f) {
            return float3(0.18f, 0.85f, 1.0f);
        }
        float gv = clamp(srgb_oetf_1(y_vis_c1(Y_luma)), 0.0f, 1.0f) * 0.78f;
        return float3(gv);
    }
    bool true_oog = (sr_lin.x < -1e-4f || sr_lin.y < -1e-4f || sr_lin.z < -1e-4f ||
                     sr_lin.x > 1.0001f || sr_lin.y > 1.0001f || sr_lin.z > 1.0001f);
    if (true_oog) return float3(1.0f, 0.14f, 0.58f);
    float c_max = max(sr_lin.x, max(sr_lin.y, sr_lin.z));
    float c_min = min(sr_lin.x, min(sr_lin.y, sr_lin.z));
    if (c_max >= 0.992f && (c_max - c_min) > 0.04f) return float3(1.0f, 0.72f, 0.14f);
    float gv = clamp(srgb_oetf_1(y_vis_c1(Y_luma)), 0.0f, 1.0f) * 0.78f;
    return float3(gv);
}

inline int eval_split_plane(float u, float v_top, int w, int h, float split_pos, float split_angle_deg) {
    float rad = split_angle_deg * (3.14159265f / 180.0f);
    float nx = cos(rad);
    float ny = sin(rad);
    float half_ext = 0.5f * (fabs(nx) + fabs(ny));
    float thresh = (2.0f * clamp(split_pos, 0.0f, 1.0f) - 1.0f) * half_ext;
    float dist = (u - 0.5f) * nx + (v_top - 0.5f) * ny - thresh;
    float grad = length(float2(nx / float(max(1, w)), ny / float(max(1, h))));
    if (fabs(dist) <= 1.5f * grad) return 0;
    return (dist < 0.0f) ? 1 : 2;
}

inline bool eval_false_color_legend_pixel(
    int x_rel, int y_rel, int frame_w, int frame_h, int output_space, int fc_mode, thread float3& out_col
) {
    if (frame_w < 240 || frame_h < 120) return false;
    int margin_x = max(12, frame_w / 50);
    int margin_y = max(10, frame_h / 50);
    int bar_w = min(max(180, (frame_w * 42) / 100), 540);
    int bar_h = clamp(frame_h / 42, 12, 26);
    int pad = 3;
    if (x_rel < margin_x - pad || x_rel >= margin_x + bar_w + pad ||
        y_rel < margin_y - pad || y_rel >= margin_y + bar_h + pad) {
        return false;
    }
    if (x_rel < margin_x || x_rel >= margin_x + bar_w ||
        y_rel < margin_y || y_rel >= margin_y + bar_h) {
        out_col = encode_srgb_display_to_working_space(float3(0.051f, 0.067f, 0.094f), output_space);
        return true;
    }
    int lx = x_rel - margin_x;
    int seg = clamp((lx * 6) / bar_w, 0, 5);
    int seg_end = ((seg + 1) * bar_w) / 6;
    if (lx >= seg_end - 2 && seg < 5) {
        out_col = encode_srgb_display_to_working_space(float3(0.051f, 0.067f, 0.094f), output_space);
        return true;
    }
    float3 c_srgb = float3(0.60f, 0.63f, 0.67f);
    if (fc_mode == 1) {
        if (seg == 0)      c_srgb = float3(0.99f, 0.89f, 0.30f);
        else if (seg == 1) c_srgb = float3(0.83f, 0.28f, 0.61f);
        else if (seg == 2) c_srgb = float3(0.42f, 0.18f, 0.84f);
        else if (seg == 3) c_srgb = float3(0.60f, 0.63f, 0.67f);
        else if (seg == 4) c_srgb = float3(0.11f, 0.77f, 0.85f);
        else               c_srgb = float3(0.41f, 0.94f, 1.00f);
    } else {
        if (seg == 0)      c_srgb = float3(0.18f, 0.43f, 0.90f);
        else if (seg == 1) c_srgb = float3(0.60f, 0.63f, 0.67f);
        else if (seg == 2) c_srgb = float3(0.96f, 0.82f, 0.18f);
        else if (seg == 3) c_srgb = float3(0.98f, 0.53f, 0.10f);
        else if (seg == 4) c_srgb = float3(0.91f, 0.14f, 0.17f);
        else               c_srgb = float3(0.91f, 0.12f, 0.77f);
    }
    out_col = encode_srgb_display_to_working_space(c_srgb, output_space);
    return true;
}

kernel void EarlyOneHKKernel(
    const device float* p_Input   [[buffer(0)]],
    device float*       p_Output  [[buffer(1)]],
    constant EarlyOneUniforms& u  [[buffer(2)]],
    uint2 gid                     [[thread_position_in_grid]]
) {
    if (int(gid.x) >= u.width || int(gid.y) >= u.height) return;

    const int src_idx = int(gid.y) * u.src_stride_floats + int(gid.x) * 4;
    const int dst_idx = int(gid.y) * u.dst_stride_floats + int(gid.x) * 4;

    float3 rgb = float3(p_Input[src_idx + 0], p_Input[src_idx + 1], p_Input[src_idx + 2]);
    float alpha = p_Input[src_idx + 3];

    // View Mode 1 == Original: exact passthrough
    if (u.view_mode == 1) {
        p_Output[dst_idx + 0] = rgb.x;
        p_Output[dst_idx + 1] = rgb.y;
        p_Output[dst_idx + 2] = rgb.z;
        p_Output[dst_idx + 3] = alpha;
        return;
    }

    const bool is_fc = (u.view_mode == 2 || u.false_color != 0);
    const bool is_oog = (u.view_mode == 3);
    const float active_strength = (u.bypass != 0) ? 0.0f : u.strength;
    const int out_space = (u.output_space >= 0 && u.output_space <= 6) ? u.output_space : u.input_space;
    const bool cst_active = (out_space != u.input_space);

    if (is_fc && u.show_legend != 0) {
        float3 leg_col;
        if (eval_false_color_legend_pixel(int(gid.x), int(gid.y), u.width, u.height, out_space, u.fc_mode, leg_col)) {
            p_Output[dst_idx + 0] = leg_col.x;
            p_Output[dst_idx + 1] = leg_col.y;
            p_Output[dst_idx + 2] = leg_col.z;
            p_Output[dst_idx + 3] = alpha;
            return;
        }
    }

    bool is_split_before = false;
    if (u.split_enable != 0) {
        float u_coord = (float(gid.x) + 0.5f) / float(max(1, u.width));
        float v_top = 1.0f - (float(gid.y) + 0.5f) / float(max(1, u.height));
        int sp = eval_split_plane(u_coord, v_top, u.width, u.height, u.split_pos, u.split_angle);
        if (sp == 0) {
            float3 div_col = encode_srgb_display_to_working_space(float3(0.35f, 0.78f, 0.98f), out_space);
            p_Output[dst_idx + 0] = div_col.x;
            p_Output[dst_idx + 1] = div_col.y;
            p_Output[dst_idx + 2] = div_col.z;
            p_Output[dst_idx + 3] = alpha;
            return;
        }
        is_split_before = (sp == 1);
        if (is_split_before && !is_oog && (!is_fc || u.fc_mode == 1 || u.fc_mode == 3)) {
            p_Output[dst_idx + 0] = rgb.x;
            p_Output[dst_idx + 1] = rgb.y;
            p_Output[dst_idx + 2] = rgb.z;
            p_Output[dst_idx + 3] = alpha;
            return;
        }
    }

    if (!all(isfinite(rgb)) || (active_strength <= 0.0f && !is_fc && !is_oog && u.gamut_compress == 0 && !cst_active)) {
        p_Output[dst_idx + 0] = rgb.x;
        p_Output[dst_idx + 1] = rgb.y;
        p_Output[dst_idx + 2] = rgb.z;
        p_Output[dst_idx + 3] = alpha;
        return;
    }

    float3 lin = decode_working_transfer(rgb, u.input_space);
    float3 xyz = rgb_lin_to_xyz(lin, u.input_space);

    float denom = xyz.x + 15.0f * xyz.y + 3.0f * xyz.z;
    float gamma_obj = 1.0f;
    float scale = 1.0f;
    float theta = 0.0f;
    float s_uv = 0.0f;

    if (xyz.y > 1e-6f && denom > 1e-6f) {
        gamma_obj = nayatani_gamma_xyz(xyz, u.method, u.k_br, theta, s_uv);

        float y_comp = xyz.y;
        if (u.mode == 0) {
            y_comp = lstar_to_y(y_to_lstar(xyz.y) / gamma_obj);
        } else if (u.mode == 1) {
            float gb = gamma_obj + 0.3086f;
            float gamma_lum = max(0.1f, 0.4462f * gb * gb * gb);
            y_comp = xyz.y / gamma_lum;
        } else {
            y_comp = xyz.y / gamma_obj;
        }
        float eff_strength = active_strength;
        if (u.skin_protect > 0.0f) {
            float dtheta = theta - 0.585f;
            if (dtheta > 3.14159265f) dtheta -= 6.2831853f;
            if (dtheta < -3.14159265f) dtheta += 6.2831853f;
            float w_hue = exp(-0.5f * (dtheta / 0.250f) * (dtheta / 0.250f));
            float w_sat_lo = smoothstep(0.08f, 0.22f, s_uv);
            float sat_ex = max(0.0f, s_uv - 0.68f);
            float w_sat_hi = exp(-0.5f * (sat_ex / 0.28f) * (sat_ex / 0.28f));
            eff_strength *= (1.0f - u.skin_protect * w_hue * w_sat_lo * w_sat_hi);
        }
        scale = clamp(1.0f + eff_strength * ((y_comp / xyz.y) - 1.0f), 0.05f, 2.5f);
    }

    float3 xyz_c = xyz * scale;
    const bool out_unbounded = (out_space == 3 || out_space == 6);

    if (is_oog) {
        float3 sr_orig = xyz_to_rgb_lin(xyz, 0);
        float3 oog_srgb;
        if (is_split_before) {
            oog_srgb = oog_mask_srgb(sr_orig, xyz.y, u.input_space);
        } else {
            float3 out_lin = compute_output_linear_rgb(xyz_c, u.input_space, out_space, u.drt_enable, u.gamut_compress);
            float3 xyz_after = rgb_lin_to_xyz(out_lin, out_space);
            float3 sr_after = xyz_to_rgb_lin(xyz_after, 0);
            oog_srgb = oog_mask_srgb(sr_after, xyz_after.y, out_space);
        }
        float3 oog_out = encode_srgb_display_to_working_space(oog_srgb, out_space);
        p_Output[dst_idx + 0] = oog_out.x;
        p_Output[dst_idx + 1] = oog_out.y;
        p_Output[dst_idx + 2] = oog_out.z;
        p_Output[dst_idx + 3] = alpha;
        return;
    }

    if (is_fc) {
        // False-Color Modes (1:1 identical with C++ & WebGL2):
        //   Mode 0 (Residual Gamma):   Split ON -> Before=Gamma_orig | After=Gamma_after; Split OFF -> live Gamma_after
        //   Mode 1 (Applied Delta L*): Split ON -> Before=Original RGB | After=Delta L*;  Split OFF -> live Delta L*
        //   Mode 2 (HK Map | HK-Comp): Split ON -> Before=Gamma_orig | After=HK-Comp RGB; Split OFF -> raw Gamma_orig
        //   Mode 3 (Orig | HK Map):    Split ON -> Before=Original RGB | After=Gamma_orig; Split OFF -> raw Gamma_orig
        bool show_rgb_after = (u.split_enable != 0 && !is_split_before && u.fc_mode == 2);
        if (!show_rgb_after) {
            float w_sh = shadow_rolloff_w(xyz.y);
            bool show_before_map =
                (u.split_enable != 0 && is_split_before) ||
                (u.split_enable == 0 && (u.fc_mode == 2 || u.fc_mode == 3)) ||
                (u.split_enable != 0 && !is_split_before && u.fc_mode == 3);
            float3 fc_srgb;
            if (!show_before_map) {
                float g_out = gamma_obj;
                float y_out = xyz_c.y;
                if (u.gamut_compress != 0 && !out_unbounded && y_out > 1e-6f) {
                    float3 comp_lin = radial_compress_linear_rgb(xyz_to_rgb_lin(xyz_c, out_space), out_space);
                    float3 xyz_out = rgb_lin_to_xyz(comp_lin, out_space);
                    float th2 = 0.0f, suv2 = 0.0f;
                    g_out = nayatani_gamma_xyz(xyz_out, u.method, u.k_br, th2, suv2);
                    y_out = xyz_out.y;
                }
                float l_orig = y_to_lstar(xyz.y);
                float l_after = y_to_lstar(y_out);
                if (u.fc_mode == 1) {
                    fc_srgb = delta_lstar_false_color_srgb(l_after - l_orig, xyz.y);
                } else {
                    float gamma_after = 1.0f;
                    if (xyz.y > 1e-5f && l_orig > 1e-5f) {
                        float raw_ratio = (l_after * g_out) / l_orig;
                        float clamped = isfinite(raw_ratio) ? clamp(raw_ratio, 0.25f, 2.5f) : 1.0f;
                        gamma_after = mix(1.0f, clamped, w_sh);
                    }
                    fc_srgb = gamma_false_color_srgb(gamma_after, xyz.y, true);
                }
            } else {
                fc_srgb = gamma_false_color_srgb(mix(1.0f, gamma_obj, w_sh), xyz.y, false);
            }
            float3 fc_out = encode_srgb_display_to_working_space(fc_srgb, out_space);
            p_Output[dst_idx + 0] = fc_out.x;
            p_Output[dst_idx + 1] = fc_out.y;
            p_Output[dst_idx + 2] = fc_out.z;
            p_Output[dst_idx + 3] = alpha;
            return;
        }
    }

    float3 out_enc = encode_xyz_to_output_space(xyz_c, u.input_space, out_space, u.drt_enable, u.gamut_compress);

    p_Output[dst_idx + 0] = out_enc.x;
    p_Output[dst_idx + 1] = out_enc.y;
    p_Output[dst_idx + 2] = out_enc.z;
    p_Output[dst_idx + 3] = alpha;
}

struct SampleUniforms {
    int width;
    int height;
    int src_stride_floats;
    int sample_w;
    int sample_h;
};

kernel void EarlyOneSampleKernel(
    const device float* p_Input         [[buffer(0)]],
    device uint*        p_SampleRgb10A2 [[buffer(1)]],
    constant SampleUniforms& s          [[buffer(2)]],
    uint2 gid                           [[thread_position_in_grid]]
) {
    if (int(gid.x) >= s.sample_w || int(gid.y) >= s.sample_h) return;
    // 4-tap (2x2) area-averaged box downsample packed into 10-bit RGB10A2 (2.07 MB -> 60+ FPS!)
    // OpenFX image origin is bottom-left; flip Y so output is top-to-bottom.
    float step_x = float(s.width) / float(s.sample_w);
    float step_y = float(s.height) / float(s.sample_h);
    float x0f = (float(gid.x) + 0.25f) * step_x;
    float x1f = (float(gid.x) + 0.75f) * step_x;
    float y0f = float(s.height) - (float(gid.y) + 0.25f) * step_y;
    float y1f = float(s.height) - (float(gid.y) + 0.75f) * step_y;

    int x0 = clamp(int(x0f), 0, s.width - 1);
    int x1 = clamp(int(x1f), 0, s.width - 1);
    int y0 = clamp(int(y0f), 0, s.height - 1);
    int y1 = clamp(int(y1f), 0, s.height - 1);

    int i00 = y0 * s.src_stride_floats + x0 * 4;
    int i10 = y0 * s.src_stride_floats + x1 * 4;
    int i01 = y1 * s.src_stride_floats + x0 * 4;
    int i11 = y1 * s.src_stride_floats + x1 * 4;

    float3 rgb = 0.25f * (
        float3(p_Input[i00 + 0], p_Input[i00 + 1], p_Input[i00 + 2]) +
        float3(p_Input[i10 + 0], p_Input[i10 + 1], p_Input[i10 + 2]) +
        float3(p_Input[i01 + 0], p_Input[i01 + 1], p_Input[i01 + 2]) +
        float3(p_Input[i11 + 0], p_Input[i11 + 1], p_Input[i11 + 2])
    );

    uint ir = uint(clamp(rgb.x, 0.0f, 1.0f) * 1023.0f + 0.5f);
    uint ig = uint(clamp(rgb.y, 0.0f, 1.0f) * 1023.0f + 0.5f);
    uint ib = uint(clamp(rgb.z, 0.0f, 1.0f) * 1023.0f + 0.5f);
    int dst_idx = int(gid.y) * s.sample_w + int(gid.x);
    p_SampleRgb10A2[dst_idx] = (ir & 0x3FFu) | ((ig & 0x3FFu) << 10) | ((ib & 0x3FFu) << 20) | (3u << 30);
}

kernel void EarlyOneSampleKernelRGBA16F(
    const device float* p_Input         [[buffer(0)]],
    device half4*       p_SampleRgba16F [[buffer(1)]],
    constant SampleUniforms& s          [[buffer(2)]],
    uint2 gid                           [[thread_position_in_grid]]
) {
    if (int(gid.x) >= s.sample_w || int(gid.y) >= s.sample_h) return;
    // Unclamped 4-tap box downsample into IEEE half-float RGBA16F for Scene-Linear HDR (>1.0)
    float step_x = float(s.width) / float(s.sample_w);
    float step_y = float(s.height) / float(s.sample_h);
    float x0f = (float(gid.x) + 0.25f) * step_x;
    float x1f = (float(gid.x) + 0.75f) * step_x;
    float y0f = float(s.height) - (float(gid.y) + 0.25f) * step_y;
    float y1f = float(s.height) - (float(gid.y) + 0.75f) * step_y;

    int x0 = clamp(int(x0f), 0, s.width - 1);
    int x1 = clamp(int(x1f), 0, s.width - 1);
    int y0 = clamp(int(y0f), 0, s.height - 1);
    int y1 = clamp(int(y1f), 0, s.height - 1);

    int i00 = y0 * s.src_stride_floats + x0 * 4;
    int i10 = y0 * s.src_stride_floats + x1 * 4;
    int i01 = y1 * s.src_stride_floats + x0 * 4;
    int i11 = y1 * s.src_stride_floats + x1 * 4;

    float3 rgb = 0.25f * (
        float3(p_Input[i00 + 0], p_Input[i00 + 1], p_Input[i00 + 2]) +
        float3(p_Input[i10 + 0], p_Input[i10 + 1], p_Input[i10 + 2]) +
        float3(p_Input[i01 + 0], p_Input[i01 + 1], p_Input[i01 + 2]) +
        float3(p_Input[i11 + 0], p_Input[i11 + 1], p_Input[i11 + 2])
    );
    rgb = clamp(rgb, float3(-65000.0f), float3(65000.0f));
    int dst_idx = int(gid.y) * s.sample_w + int(gid.x);
    p_SampleRgba16F[dst_idx] = half4(half(rgb.x), half(rgb.y), half(rgb.z), half(1.0f));
}
)MSL";

struct SampleUniformsHost {
    int32_t width;
    int32_t height;
    int32_t src_stride_floats;
    int32_t sample_w;
    int32_t sample_h;
};

struct MetalQueueResources {
    id<MTLComputePipelineState> hk_pipeline = nil;
    id<MTLComputePipelineState> sample_pipeline = nil;
    id<MTLComputePipelineState> sample_f16_pipeline = nil;
    id<MTLBuffer> sample_buf[2] = {nil, nil};
};

std::mutex g_metal_mutex;
std::unordered_map<void*, MetalQueueResources> g_pipeline_cache;
std::atomic<bool> g_slot_in_flight[2] = {false, false};
std::atomic<uint32_t> g_next_slot{0};
std::atomic<bool> g_metal_unloading{false};

inline dispatch_group_t metal_inflight_group() {
    static dispatch_group_t s_grp = dispatch_group_create();
    return s_grp;
}

}  // namespace

namespace early_one {

void reset_metal_unloading() {
    std::lock_guard<std::mutex> lock(g_metal_mutex);
    g_metal_unloading.store(false, std::memory_order_release);
}

void cleanup_metal_resources() {
    {
        std::lock_guard<std::mutex> lock(g_metal_mutex);
        g_metal_unloading.store(true, std::memory_order_release);
    }
    dispatch_group_wait(metal_inflight_group(), dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC));
    std::lock_guard<std::mutex> lock(g_metal_mutex);
    for (auto& kv : g_pipeline_cache) {
        MetalQueueResources& r = kv.second;
        if (r.hk_pipeline)         { [r.hk_pipeline release]; r.hk_pipeline = nil; }
        if (r.sample_pipeline)     { [r.sample_pipeline release]; r.sample_pipeline = nil; }
        if (r.sample_f16_pipeline) { [r.sample_f16_pipeline release]; r.sample_f16_pipeline = nil; }
        if (r.sample_buf[0])       { [r.sample_buf[0] release]; r.sample_buf[0] = nil; }
        if (r.sample_buf[1])       { [r.sample_buf[1] release]; r.sample_buf[1] = nil; }
    }
    g_pipeline_cache.clear();
    g_slot_in_flight[0].store(false, std::memory_order_release);
    g_slot_in_flight[1].store(false, std::memory_order_release);
}

bool run_metal_hk_kernel(
    void* cmd_queue_ptr,
    int width,
    int height,
    int src_row_bytes,
    int dst_row_bytes,
    const void* src_mtl_buf_ptr,
    void* dst_mtl_buf_ptr,
    const HKParams& params
) {
    if (!cmd_queue_ptr || !src_mtl_buf_ptr || !dst_mtl_buf_ptr || width <= 0 || height <= 0) {
        return false;
    }
    if (src_row_bytes < 0 || dst_row_bytes < 0) {
        return false;
    }
    const int src_stride_floats =
        (src_row_bytes > 0 && (src_row_bytes % static_cast<int>(sizeof(float))) == 0)
            ? (src_row_bytes / static_cast<int>(sizeof(float)))
            : (width * 4);
    const int dst_stride_floats =
        (dst_row_bytes > 0 && (dst_row_bytes % static_cast<int>(sizeof(float))) == 0)
            ? (dst_row_bytes / static_cast<int>(sizeof(float)))
            : (width * 4);

    @autoreleasepool {
        id<MTLCommandQueue> queue = reinterpret_cast<id<MTLCommandQueue>>(cmd_queue_ptr);
        id<MTLDevice> device = queue.device;
        if (!device) return false;
        void* device_key = reinterpret_cast<void*>(device);

        struct InflightGroupGuard {
            dispatch_group_t grp = nullptr;
            void enter(dispatch_group_t g) { grp = g; dispatch_group_enter(grp); }
            dispatch_group_t release() { dispatch_group_t g = grp; grp = nullptr; return g; }
            ~InflightGroupGuard() { if (grp) dispatch_group_leave(grp); }
        } inflight_guard;

        MetalQueueResources res{};
        {
            std::lock_guard<std::mutex> lock(g_metal_mutex);
            if (g_metal_unloading.load(std::memory_order_acquire)) {
                return false;
            }
            // Enter inflight group under g_metal_mutex so cleanup_metal_resources() cannot race!
            inflight_guard.enter(metal_inflight_group());
            auto it = g_pipeline_cache.find(device_key);
            if (it != g_pipeline_cache.end()) {
                res = it->second;
            } else {
                NSError* err = nil;
                MTLCompileOptions* opts = [[MTLCompileOptions alloc] init];
#if defined(__MAC_OS_X_VERSION_MAX_ALLOWED) && __MAC_OS_X_VERSION_MAX_ALLOWED >= 150000
                if (@available(macOS 15.0, *)) {
                    opts.mathMode = MTLMathModeSafe;
                } else
#endif
                {
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
                    opts.fastMathEnabled = NO;
#pragma clang diagnostic pop
                }
                id<MTLLibrary> lib = [device newLibraryWithSource:@(kEarlyOneMetalSource)
                                                          options:opts
                                                            error:&err];
                [opts release];
                if (!lib) {
                    fprintf(stderr, "[EARLY_ONE OFX] Metal compile error: %s\n",
                            err ? err.localizedDescription.UTF8String : "unknown");
                    return false;
                }
                id<MTLFunction> fn = [lib newFunctionWithName:@"EarlyOneHKKernel"];
                id<MTLFunction> sample_fn = [lib newFunctionWithName:@"EarlyOneSampleKernel"];
                id<MTLFunction> sample_f16_fn = [lib newFunctionWithName:@"EarlyOneSampleKernelRGBA16F"];
                [lib release];
                if (!fn) {
                    if (sample_fn) [sample_fn release];
                    if (sample_f16_fn) [sample_f16_fn release];
                    return false;
                }
                res.hk_pipeline = [device newComputePipelineStateWithFunction:fn error:&err];
                [fn release];
                if (!res.hk_pipeline) {
                    if (sample_fn) [sample_fn release];
                    if (sample_f16_fn) [sample_f16_fn release];
                    fprintf(stderr, "[EARLY_ONE OFX] Metal pipeline error: %s\n",
                            err ? err.localizedDescription.UTF8String : "unknown");
                    return false;
                }
                if (sample_fn) {
                    res.sample_pipeline = [device newComputePipelineStateWithFunction:sample_fn error:&err];
                    [sample_fn release];
                }
                if (sample_f16_fn) {
                    res.sample_f16_pipeline = [device newComputePipelineStateWithFunction:sample_f16_fn error:&err];
                    [sample_f16_fn release];
                }
                // Allocate full RGBA16F capacity (4.15 MB) so each slot supports both 10-bit RGB10A2 and Scene-Linear RGBA16F
                const NSUInteger sample_bytes = static_cast<NSUInteger>(kShmMaxPayloadBytes);
                res.sample_buf[0] = [device newBufferWithLength:sample_bytes options:MTLResourceStorageModeShared];
                res.sample_buf[1] = [device newBufferWithLength:sample_bytes options:MTLResourceStorageModeShared];
                g_pipeline_cache[device_key] = res;
            }
            // Retain local handles into this autoreleasepool so concurrent unload cannot release mid-encode
            if (res.hk_pipeline)         res.hk_pipeline         = [[res.hk_pipeline retain] autorelease];
            if (res.sample_pipeline)     res.sample_pipeline     = [[res.sample_pipeline retain] autorelease];
            if (res.sample_f16_pipeline) res.sample_f16_pipeline = [[res.sample_f16_pipeline retain] autorelease];
            if (res.sample_buf[0])       res.sample_buf[0]       = [[res.sample_buf[0] retain] autorelease];
            if (res.sample_buf[1])       res.sample_buf[1]       = [[res.sample_buf[1] retain] autorelease];
        }
        id<MTLComputePipelineState> pipeline = res.hk_pipeline;

        MetalUniforms u{};
        u.width = width;
        u.height = height;
        u.src_stride_floats = src_stride_floats;
        u.dst_stride_floats = dst_stride_floats;
        u.la = params.la;
        u.strength = params.strength;
        u.skin_protect = params.skin_protect;
        u.split_pos = params.split_pos;
        u.split_angle = params.split_angle;
        u.k_br = params.k_br;
        u.input_space = params.input_space;
        u.output_space = params.output_space;
        u.drt_enable = params.drt_enable;
        u.method = params.method;
        u.mode = params.mode;
        u.gamut_compress = params.gamut_compress;
        u.false_color = params.false_color;
        u.view_mode = params.view_mode;
        u.fc_mode = params.fc_mode;
        u.split_enable = params.split_enable;
        u.show_legend = params.show_legend;
        u.bypass = params.bypass;

        id<MTLBuffer> src_buf = reinterpret_cast<id<MTLBuffer>>(const_cast<void*>(src_mtl_buf_ptr));
        id<MTLBuffer> dst_buf = reinterpret_cast<id<MTLBuffer>>(dst_mtl_buf_ptr);

        id<MTLCommandBuffer> cmd_buf = [queue commandBuffer];
        if (!cmd_buf) return false;
        cmd_buf.label = @"EarlyOneHKKernel";

        id<MTLComputeCommandEncoder> enc = [cmd_buf computeCommandEncoder];
        if (!enc) return false;
        [enc setComputePipelineState:pipeline];
        [enc setBuffer:src_buf offset:0 atIndex:0];
        [enc setBuffer:dst_buf offset:0 atIndex:1];
        [enc setBytes:&u length:sizeof(u) atIndex:2];

        const NSUInteger w_exec = std::max<NSUInteger>(1, pipeline.threadExecutionWidth);
        const NSUInteger h_exec = std::max<NSUInteger>(1, pipeline.maxTotalThreadsPerThreadgroup / w_exec);
        const NSUInteger tg_h = std::min<NSUInteger>(h_exec, 16);
        MTLSize threads_per_group = MTLSizeMake(w_exec, tg_h, 1);
        MTLSize grid_groups = MTLSizeMake(
            (static_cast<NSUInteger>(width) + w_exec - 1) / w_exec,
            (static_cast<NSUInteger>(height) + tg_h - 1) / tg_h,
            1
        );

        [enc dispatchThreadgroups:grid_groups threadsPerThreadgroup:threads_per_group];

        // Double-buffered ping-pong 960x540 live capture:
        //   Scene-Linear (input_space == 2) -> unclamped RGBA16F (4.15 MB, preserves >1.0 HDR)
        //   sRGB / Rec.709 / DWG-DI         -> 10-bit broadcast RGB10A2 (2.07 MB)
        const bool use_rgba16f = (params.input_space == INPUT_LINEAR_SRGB && res.sample_f16_pipeline != nil);
        id<MTLComputePipelineState> active_sample_pipe = use_rgba16f ? res.sample_f16_pipeline : res.sample_pipeline;
        int cap_slot = -1;
        if (active_sample_pipe && res.sample_buf[0] && res.sample_buf[1] && should_capture_live_frame(width, height)) {
            const int try0 = static_cast<int>(g_next_slot.fetch_add(1, std::memory_order_relaxed) & 1u);
            const int try1 = 1 - try0;
            bool expected = false;
            if (g_slot_in_flight[try0].compare_exchange_strong(expected, true)) {
                cap_slot = try0;
            } else {
                expected = false;
                if (g_slot_in_flight[try1].compare_exchange_strong(expected, true)) {
                    cap_slot = try1;
                }
            }
            if (cap_slot >= 0) {
                SampleUniformsHost su{};
                su.width = width;
                su.height = height;
                su.src_stride_floats = src_stride_floats;
                su.sample_w = static_cast<int32_t>(kLiveFrameSampleW);
                su.sample_h = static_cast<int32_t>(kLiveFrameSampleH);

                [enc setComputePipelineState:active_sample_pipe];
                [enc setBuffer:src_buf offset:0 atIndex:0];
                [enc setBuffer:res.sample_buf[cap_slot] offset:0 atIndex:1];
                [enc setBytes:&su length:sizeof(su) atIndex:2];
                const NSUInteger sw_exec = std::max<NSUInteger>(1, active_sample_pipe.threadExecutionWidth);
                const NSUInteger sh_exec = std::max<NSUInteger>(
                    1, active_sample_pipe.maxTotalThreadsPerThreadgroup / sw_exec);
                const NSUInteger s_tg_h = std::min<NSUInteger>(sh_exec, 16);
                MTLSize s_tg = MTLSizeMake(sw_exec, s_tg_h, 1);
                MTLSize s_grid = MTLSizeMake(
                    (static_cast<NSUInteger>(kLiveFrameSampleW) + sw_exec - 1) / sw_exec,
                    (static_cast<NSUInteger>(kLiveFrameSampleH) + s_tg_h - 1) / s_tg_h,
                    1
                );
                [enc dispatchThreadgroups:s_grid threadsPerThreadgroup:s_tg];
            } else {
                // Both ping-pong slots momentarily busy: re-arm immediate capture for next frame
                request_immediate_frame_capture();
            }
        }

        [enc endEncoding];
        if (cap_slot >= 0) {
            id<MTLBuffer> sbuf = [res.sample_buf[cap_slot] retain];
            const int slot_idx = cap_slot;
            const uint32_t fw = static_cast<uint32_t>(width);
            const uint32_t fh = static_cast<uint32_t>(height);
            const int32_t isp = params.input_space;
            const bool is_f16 = use_rgba16f;
            dispatch_group_t grp = inflight_guard.release();
            [cmd_buf addCompletedHandler:^(id<MTLCommandBuffer> completed) {
                if (!g_metal_unloading.load(std::memory_order_acquire) &&
                    completed.status == MTLCommandBufferStatusCompleted) {
                    if (is_f16) {
                        const auto* ptr16 = static_cast<const uint16_t*>([sbuf contents]);
                        if (ptr16) {
                            write_live_frame_rgba16f(ptr16, kLiveFrameSampleW, kLiveFrameSampleH, fw, fh, isp);
                        }
                    } else {
                        const auto* ptr32 = static_cast<const uint32_t*>([sbuf contents]);
                        if (ptr32) {
                            write_live_frame_rgb10a2(ptr32, kLiveFrameSampleW, kLiveFrameSampleH, fw, fh, isp);
                        }
                    }
                }
                [sbuf release];
                g_slot_in_flight[slot_idx].store(false, std::memory_order_release);
                if (grp) dispatch_group_leave(grp);
            }];
        }
        [cmd_buf commit];
        return true;
    }
}

// Dynamic macOS App-Nap immunity for DaVinci Resolve ONLY while Chromance.app is actively connected!
// Eliminates the 1-4s background timer coalescing / Qt event-loop pause when Chromance.app is focused
// or when running on low battery, and releases immediately when Chromance.app quits.
void set_macos_live_sync_activity(bool active) {
    static std::mutex s_act_mutex;
    static id<NSObject> s_act_token = nil;
    std::lock_guard<std::mutex> lock(s_act_mutex);
    if (active && s_act_token == nil) {
        @autoreleasepool {
            id<NSObject> tok = [[NSProcessInfo processInfo]
                beginActivityWithOptions:(NSActivityUserInitiatedAllowingIdleSystemSleep | NSActivityLatencyCritical)
                                  reason:@"Chromance Live OpenFX RAM SHM Sync"];
            if (tok != nil) {
                s_act_token = [tok retain];
            }
        }
    } else if (!active && s_act_token != nil) {
        @autoreleasepool {
            [[NSProcessInfo processInfo] endActivity:s_act_token];
            [s_act_token release];
            s_act_token = nil;
        }
    }
}

}  // namespace early_one
