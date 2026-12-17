#version 300 es
precision highp float;
in vec2 v_uv;
out vec4 outColor;

uniform sampler2D u_tex;
uniform int u_inputSpace;
uniform int u_outputSpace;     // -1 = Same as Input (Pure HK), 0..6 = Output Space CST (1:1 Resolve!)
uniform int u_monMode;         // 0=comp, 1=orig, 2=falsecolor, 3=oog
uniform int u_splitEnable;     // 0/1 (works with HK-Comp, HK False-Color AND OOG Mask!)
uniform int u_fcSplitMode;     // 0 = Before Γ|After Γ (1:1 Resolve), 1 = Orig|ΔL* Impact, 2 = Map|HK-Comp, 3 = Orig|Map
uniform int u_method;          // 0=VCC, 1=VAC
uniform int u_mode;            // 0=object_lstar, 1=luminous_ratio, 2=legacy_linear
uniform int u_gamutCompress;   // 0/1
uniform int u_drtEnable;       // 0=raw matrix/clip, 1=C1 Filmic DRT + Soft Gamut Map (1:1 Resolve!)
uniform float u_kBr;
uniform float u_strength;
uniform float u_skinProtect;
uniform float u_wipe;
uniform float u_splitAngle;    // Split normal angle in degrees [0, 360): 0=L/R, 90=T/B, 45/135=Diag, 180=Flip

const float kD65_U = 0.1978300066428368;
const float kD65_V = 0.4683199949387910;
const float kCIE_E = 0.008856451679035631;
const float kCIE_K = 903.2962962962963;

float srgb_eotf1(float v) {
  float s = v < 0.0 ? -1.0 : 1.0;
  float a = abs(v);
  return s * (a <= 0.040449936 ? (a / 12.92) : pow((a + 0.055) / 1.055, 2.4));
}
float srgb_oetf1(float l) {
  float s = l < 0.0 ? -1.0 : 1.0;
  float a = abs(l);
  return s * (a <= 0.0031308 ? (12.92 * a) : (1.055 * pow(a, 1.0 / 2.4) - 0.055));
}
float g24_eotf1(float v) {
  float a = abs(v);
  return a <= 1e-8 ? 0.0 : (v < 0.0 ? -1.0 : 1.0) * pow(a, 2.4);
}
float di_eotf1(float v) { return v <= 0.02740668 ? (v / 10.44426855) : (exp2((v / 0.07329248) - 7.0) - 0.0075); }
float acescct_eotf1(float v) { return v <= 0.15525114 ? ((v - 0.07290553) / 10.54023774) : exp2(v * 17.52 - 9.72); }

vec3 rgb_lin_to_xyz(vec3 lin, int space) {
  if (space == 3) {
    return vec3(
       0.70062239 * lin.r + 0.14877482 * lin.g + 0.10105872 * lin.b,
       0.27411851 * lin.r + 0.87363190 * lin.g - 0.14775041 * lin.b,
      -0.09896291 * lin.r - 0.13789533 * lin.g + 1.32591599 * lin.b);
  }
  if (space == 4) {
    return vec3(
       0.48657095 * lin.r + 0.26566769 * lin.g + 0.19821729 * lin.b,
       0.22897456 * lin.r + 0.69173852 * lin.g + 0.07928691 * lin.b,
       0.04511338 * lin.g + 1.04394437 * lin.b);
  }
  if (space == 5) {
    return vec3(
       0.63695805 * lin.r + 0.14461690 * lin.g + 0.16888098 * lin.b,
       0.26270021 * lin.r + 0.67799807 * lin.g + 0.05930172 * lin.b,
       0.02807269 * lin.g + 1.06098506 * lin.b);
  }
  if (space == 6) {
    return vec3(
       0.65223754 * lin.r + 0.12823614 * lin.g + 0.16998225 * lin.b,
       0.26767218 * lin.r + 0.67433999 * lin.g + 0.05798783 * lin.b,
      -0.00538182 * lin.r + 0.00136906 * lin.g + 1.09307051 * lin.b);
  }
  return vec3(
    0.41239080 * lin.r + 0.35758434 * lin.g + 0.18048079 * lin.b,
    0.21263901 * lin.r + 0.71516868 * lin.g + 0.07219232 * lin.b,
    0.01933082 * lin.r + 0.11919478 * lin.g + 0.95053215 * lin.b);
}

vec3 xyz_to_srgb_lin(vec3 xyz) {
  return vec3(
     3.24096994 * xyz.x - 1.53738318 * xyz.y - 0.49861076 * xyz.z,
    -0.96924364 * xyz.x + 1.87596750 * xyz.y + 0.04155506 * xyz.z,
     0.05563008 * xyz.x - 0.20397696 * xyz.y + 1.05697151 * xyz.z);
}

vec3 xyz_to_rgb_lin(vec3 xyz, int space) {
  if (space == 3) {
    return vec3(
       1.51667204 * xyz.x - 0.28147805 * xyz.y - 0.14696363 * xyz.z,
      -0.46491710 * xyz.x + 1.25142378 * xyz.y + 0.17488461 * xyz.z,
       0.06484905 * xyz.x + 0.10913934 * xyz.y + 0.76141462 * xyz.z);
  }
  if (space == 4) {
    return vec3(
       2.49349691 * xyz.x - 0.93138362 * xyz.y - 0.40271078 * xyz.z,
      -0.82948897 * xyz.x + 1.76266406 * xyz.y + 0.02362469 * xyz.z,
       0.03584583 * xyz.x - 0.07617239 * xyz.y + 0.95688452 * xyz.z);
  }
  if (space == 5) {
    return vec3(
       1.71665119 * xyz.x - 0.35567078 * xyz.y - 0.25336628 * xyz.z,
      -0.66668435 * xyz.x + 1.61648124 * xyz.y + 0.01576855 * xyz.z,
       0.01763986 * xyz.x - 0.04277061 * xyz.y + 0.94210312 * xyz.z);
  }
  if (space == 6) {
    return vec3(
       1.66058533 * xyz.x - 0.31529556 * xyz.y - 0.24150933 * xyz.z,
      -0.65992606 * xyz.x + 1.60839147 * xyz.y + 0.01729859 * xyz.z,
       0.00900257 * xyz.x - 0.00356688 * xyz.y + 0.91364331 * xyz.z);
  }
  return xyz_to_srgb_lin(xyz);
}

vec3 luma_weights_for_space(int space) {
  if (space == 4) return vec3(0.22897456, 0.69173852, 0.07928691);
  if (space == 5) return vec3(0.26270021, 0.67799807, 0.05930172);
  return vec3(0.21263901, 0.71516868, 0.07219232);
}

vec3 radial_compress_space_lin(vec3 c, int space) {
  float g = clamp(dot(c, luma_weights_for_space(space)), 0.0, 1.0);
  vec3 d = c - vec3(g);
  float a = 1.0;
  if (d.r < -1e-7) a = min(a, -g / d.r); else if (d.r > 1e-7) a = min(a, (1.0 - g) / d.r);
  if (d.g < -1e-7) a = min(a, -g / d.g); else if (d.g > 1e-7) a = min(a, (1.0 - g) / d.g);
  if (d.b < -1e-7) a = min(a, -g / d.b); else if (d.b > 1e-7) a = min(a, (1.0 - g) / d.b);
  return clamp(vec3(g) + clamp(a, 0.0, 1.0) * d, 0.0, 1.0);
}

vec3 compress_srgb_radial(vec3 c, float yGray) {
  float g = clamp(yGray, 0.0, 1.0);
  vec3 d = c - vec3(g);
  float a = 1.0;
  if (d.r < -1e-7) a = min(a, -g / d.r); else if (d.r > 1e-7) a = min(a, (1.0 - g) / d.r);
  if (d.g < -1e-7) a = min(a, -g / d.g); else if (d.g > 1e-7) a = min(a, (1.0 - g) / d.g);
  if (d.b < -1e-7) a = min(a, -g / d.b); else if (d.b > 1e-7) a = min(a, (1.0 - g) / d.b);
  return clamp(vec3(g) + clamp(a, 0.0, 1.0) * d, 0.0, 1.0);
}

// Scene-to-Display C^1 Filmic Luminance DRT + Soft Constant-Y Gamut Map for wide-gamut monitoring.
// Leaves HK metrology 100% untouched on raw physical XYZ; only maps display pixels cleanly to sRGB!
vec3 display_render_srgb(vec3 linSrgb, float Y, int space) {
  bool sceneRef = (space == 2 || space == 3 || space == 6);
  bool wideDisp = (space == 4 || space == 5);
  if (u_drtEnable != 0 && sceneRef) {
    float yc = max(Y, 0.0);
    float yDisp = (yc <= 0.18) ? yc : (0.18 + (0.82 * (yc - 0.18)) / ((yc - 0.18) + 0.82));
    float sc = (yc > 1e-6) ? (yDisp / yc) : 0.0;
    vec3 tm = linSrgb * sc;
    float desat = smoothstep(0.55, 0.98, yDisp) * 0.65;
    tm = mix(tm, vec3(yDisp), desat);
    vec3 c = compress_srgb_radial(tm, yDisp);
    return vec3(srgb_oetf1(c.r), srgb_oetf1(c.g), srgb_oetf1(c.b));
  }
  if (u_drtEnable != 0 && wideDisp) {
    vec3 c = compress_srgb_radial(linSrgb, Y);
    return vec3(srgb_oetf1(c.r), srgb_oetf1(c.g), srgb_oetf1(c.b));
  }
  vec3 c = clamp(linSrgb, 0.0, 1.0);
  return vec3(srgb_oetf1(c.r), srgb_oetf1(c.g), srgb_oetf1(c.b));
}
float y_to_lstar(float y) {
  float cy = max(y, 0.0);
  return cy <= kCIE_E ? (kCIE_K * cy) : (116.0 * pow(cy, 1.0 / 3.0) - 16.0);
}
float lstar_to_y(float ls) {
  float cls = max(ls, 0.0);
  if (cls <= 8.0) return cls / kCIE_K;
  float f = (cls + 16.0) / 116.0;
  return f * f * f;
}
// C^1-continuous HDR display luma shoulder at y0 = 0.80 (h = 0.20)
float y_vis_c1(float y) {
  if (y <= 0.0) return 0.0;
  if (y <= 0.80) return y;
  float t = y - 0.80;
  return 0.80 + (0.20 * t) / (t + 0.20);
}
float shadow_rolloff_w(float y) {
  return smoothstep(0.002, 0.018, y);
}
float nayatani_gamma_xyz(vec3 xyz, out float out_th, out float out_suv) {
  float denom = xyz.x + 15.0 * xyz.y + 3.0 * xyz.z;
  if (!(xyz.y > 1e-6 && denom > 1e-6)) {
    out_th = 0.0; out_suv = 0.0; return 1.0;
  }
  float up = (4.0 * xyz.x) / denom;
  float vp = (9.0 * xyz.y) / denom;
  float du = up - kD65_U;
  float dv = vp - kD65_V;
  float s_uv = 13.0 * length(vec2(du, dv));
  float th = (abs(du) + abs(dv) > 1e-9) ? atan(dv, du) : 0.0;
  out_th = th; out_suv = s_uv;
  float q = -0.01585 - 0.03017*cos(th) - 0.04556*cos(2.0*th) - 0.02667*cos(3.0*th) - 0.00295*cos(4.0*th)
            + 0.14592*sin(th) + 0.05084*sin(2.0*th) - 0.01900*sin(3.0*th) - 0.00764*sin(4.0*th);
  float aM = (u_method == 1) ? -0.134 : -0.866;
  return max(0.25, 1.0 + (aM * q + 0.0872 * u_kBr) * s_uv);
}

// Single-Scale Metrology HK False-Color (1:1 identical with Metal GPU & C++ kernel)
//   Gamma < 0.98:         Blue -> Deep Navy (#2E6EE6 -> #1E2B99) [negative HK / over-comp ONLY]
//   0.98 <= Gamma <= 1.02: Neutral Gray (+/-2% deadband)
//   Gamma > 1.02:         Gold -> Orange -> Crimson -> Magenta
vec3 gamma_false_color(float gObj, float Y, bool crispAfterBase) {
  float luma = clamp(srgb_oetf1(y_vis_c1(Y)), 0.0, 1.0);
  vec3 gray = vec3((crispAfterBase ? 0.88 : 0.82) * luma);
  float shade = 0.10 * smoothstep(0.0, 0.12, luma) + 0.90 * luma;

  float d = gObj - 1.0;
  float ad = abs(d);
  float w = smoothstep(0.020, 0.050, ad);
  if (w <= 1e-5) return gray;

  vec3 col;
  if (d < 0.0) {
    float t = clamp((ad - 0.020) / 0.120, 0.0, 1.0);
    col = mix(vec3(0.18, 0.43, 0.90), vec3(0.12, 0.17, 0.60), t) * shade;
  } else if (d < 0.12) {
    float t = clamp((d - 0.020) / 0.100, 0.0, 1.0);
    col = mix(vec3(0.96, 0.82, 0.18), vec3(0.98, 0.53, 0.10), t) * shade;
  } else if (d < 0.22) {
    float t = (d - 0.12) / 0.100;
    col = mix(vec3(0.98, 0.53, 0.10), vec3(0.91, 0.14, 0.17), t) * shade;
  } else {
    float t = clamp((d - 0.22) / 0.120, 0.0, 1.0);
    col = mix(vec3(0.91, 0.14, 0.17), vec3(0.91, 0.12, 0.77), t) * shade;
  }
  return clamp(mix(gray, col, w), 0.0, 1.0);
}

// Bidirectional Colorblind-Safe Applied ΔL* Impact Map (Mode 1, zero shadow jump):
//   ΔL* < 0 (HK darkening): Purple -> Pink -> Bright Gold (-0.4 .. -12+ L*)
//   ΔL* > 0 (HK lift):      Cyan -> Bright Aqua (+0.4 .. +8+ L*)
vec3 delta_lstar_map(float lDelta, float Y) {
  float luma = clamp(srgb_oetf1(y_vis_c1(Y)), 0.0, 1.0);
  vec3 gray = vec3(0.88 * luma);
  float shade = 0.10 * smoothstep(0.0, 0.12, luma) + 0.90 * luma;
  float ad = abs(lDelta);
  float w = smoothstep(0.4, 2.0, ad) * shadow_rolloff_w(Y);
  if (w <= 1e-5) return gray;
  vec3 col;
  if (lDelta > 0.0) {
    col = mix(vec3(0.11, 0.77, 0.85), vec3(0.41, 0.94, 1.00), clamp((ad - 0.4) / 7.6, 0.0, 1.0)) * shade;
  } else if (ad < 4.5) {
    col = mix(vec3(0.42, 0.18, 0.84), vec3(0.83, 0.28, 0.61), clamp((ad - 0.4) / 4.1, 0.0, 1.0)) * shade;
  } else {
    col = mix(vec3(0.83, 0.28, 0.61), vec3(0.99, 0.89, 0.30), clamp((ad - 4.5) / 7.5, 0.0, 1.0)) * shade;
  }
  return clamp(mix(gray, col, w), 0.0, 1.0);
}

bool is_split_before(vec2 uv, float wipePos, float angleDeg) {
  float rad = angleDeg * (3.14159265 / 180.0);
  float nx = cos(rad);
  float ny = sin(rad);
  float halfExt = 0.5 * (abs(nx) + abs(ny));
  float thresh = (2.0 * clamp(wipePos, 0.0, 1.0) - 1.0) * halfExt;
  float dist = (uv.x - 0.5) * nx + (uv.y - 0.5) * ny - thresh;
  return dist < 0.0;
}

// Broadcast Out-of-Gamut & HDR/Clip-Ceiling Diagnostic Mask
//   Display-referred: Hot Magenta = sRGB OOG (<0 or >1), Amber Gold = Near-Clip Ceiling (>=99.2%)
//   Scene-referred:   Hot Magenta = True Chromaticity OOG (negative sRGB primary), Ice Cyan = HDR Highlight (Y > 1.0)
vec3 oog_mask_color(vec3 rgb, float Y, int space) {
  bool sceneRef = (space == 2 || space == 3 || space == 6);
  if (sceneRef) {
    if (any(lessThan(rgb, vec3(-1e-4)))) return vec3(1.0, 0.14, 0.58);
    if (Y > 1.0001) return vec3(0.18, 0.85, 1.0);
    float gv = clamp(srgb_oetf1(y_vis_c1(Y)), 0.0, 1.0) * 0.78;
    return vec3(gv, gv, gv);
  }
  bool trueOog = any(lessThan(rgb, vec3(-1e-4))) || any(greaterThan(rgb, vec3(1.0001)));
  if (trueOog) return vec3(1.0, 0.14, 0.58);
  float cMax = max(rgb.r, max(rgb.g, rgb.b));
  float cMin = min(rgb.r, min(rgb.g, rgb.b));
  if (cMax >= 0.992 && (cMax - cMin) > 0.04) return vec3(1.0, 0.72, 0.14);
  float gv = clamp(srgb_oetf1(y_vis_c1(Y)), 0.0, 1.0) * 0.78;
  return vec3(gv, gv, gv);
}

// Unified Output Space Transform linear stage (1:1 identical with Metal GPU & C++17 kernel!)
vec3 compute_output_linear_rgb(vec3 xyzC, int inSpace, int outSpace) {
  vec3 outLin = xyz_to_rgb_lin(xyzC, outSpace);
  bool inScene = (inSpace == 2 || inSpace == 3 || inSpace == 6);
  bool outScene = (outSpace == 2 || outSpace == 3 || outSpace == 6);
  bool outUnbounded = (outSpace == 3 || outSpace == 6);
  if (outSpace != inSpace && u_drtEnable != 0 && !outScene) {
    if (inScene) {
      float yc = max(xyzC.y, 0.0);
      float yDisp = (yc <= 0.18) ? yc : (0.18 + (0.82 * (yc - 0.18)) / ((yc - 0.18) + 0.82));
      float sc = (yc > 1e-6) ? (yDisp / yc) : 0.0;
      outLin *= sc;
      float desat = smoothstep(0.55, 0.98, yDisp) * 0.65;
      outLin = mix(outLin, vec3(yDisp), desat);
    }
    outLin = radial_compress_space_lin(outLin, outSpace);
  } else if (u_gamutCompress != 0 && !outUnbounded) {
    outLin = radial_compress_space_lin(outLin, outSpace);
  }
  return outLin;
}

// 1:1 Output Space Transform + Display Rendering (matches Metal GPU & C++17 kernel!)
vec3 render_output_to_monitor(vec3 xyzC, int inSpace, int outSpace) {
  bool cstActive = (outSpace >= 0 && outSpace <= 6 && outSpace != inSpace);
  vec3 outLin = compute_output_linear_rgb(xyzC, inSpace, outSpace);
  if (!cstActive) {
    vec3 xyzMapped = rgb_lin_to_xyz(outLin, inSpace);
    return display_render_srgb(xyz_to_srgb_lin(xyzMapped), xyzMapped.y, inSpace);
  }
  if (outSpace == 0 || outSpace == 1) {
    // Both sRGB and Rec.709 share identical BT.709/sRGB primaries; encode for sRGB monitor display
    vec3 c = clamp(outLin, 0.0, 1.0);
    return vec3(srgb_oetf1(c.r), srgb_oetf1(c.g), srgb_oetf1(c.b));
  }
  vec3 xyzMapped = rgb_lin_to_xyz(outLin, outSpace);
  return display_render_srgb(xyz_to_srgb_lin(xyzMapped), xyzMapped.y, outSpace);
}

void main() {
  vec3 raw = texture(u_tex, v_uv).rgb;
  if (any(isnan(raw)) || any(isinf(raw))) {
    outColor = vec4(0.0, 0.0, 0.0, 1.0);
    return;
  }
  vec3 lin = raw;
  if (u_inputSpace == 0 || u_inputSpace == 4) lin = vec3(srgb_eotf1(raw.r), srgb_eotf1(raw.g), srgb_eotf1(raw.b));
  else if (u_inputSpace == 1 || u_inputSpace == 5) lin = vec3(g24_eotf1(raw.r), g24_eotf1(raw.g), g24_eotf1(raw.b));
  else if (u_inputSpace == 3) lin = vec3(di_eotf1(raw.r), di_eotf1(raw.g), di_eotf1(raw.b));
  else if (u_inputSpace == 6) lin = vec3(acescct_eotf1(raw.r), acescct_eotf1(raw.g), acescct_eotf1(raw.b));

  vec3 xyz = rgb_lin_to_xyz(lin, u_inputSpace);
  vec3 linSrgb = xyz_to_srgb_lin(xyz);
  int effOutSpace = (u_outputSpace >= 0 && u_outputSpace <= 6) ? u_outputSpace : u_inputSpace;
  bool cstActive = (effOutSpace != u_inputSpace);

  bool isFC = (u_monMode == 2);
  bool isBefore = (u_splitEnable != 0 && is_split_before(v_uv, u_wipe, u_splitAngle));

  // Pure Original mode OR Before side of Split in HK-Comp mode
  // When Output CST is active, Before shows raw timeline source (1:1 DaVinci Resolve Split!)
  if (u_monMode == 1 || (isBefore && !isFC && u_monMode == 0)) {
    outColor = vec4(cstActive ? clamp(raw, 0.0, 1.0) : display_render_srgb(linSrgb, xyz.y, u_inputSpace), 1.0);
    return;
  }

  float denom = xyz.x + 15.0 * xyz.y + 3.0 * xyz.z;
  float gObj = 1.0;
  float scale = 1.0;
  float th = 0.0, s_uv = 0.0;

  if (xyz.y > 1e-6 && denom > 1e-6) {
    gObj = nayatani_gamma_xyz(xyz, th, s_uv);

    float yc = xyz.y;
    if (u_mode == 0) yc = lstar_to_y(y_to_lstar(xyz.y) / gObj);
    else if (u_mode == 1) { float gb = gObj + 0.3086; yc = xyz.y / max(0.1, 0.4462 * gb * gb * gb); }
    else yc = xyz.y / gObj;

    float effStr = u_strength;
    if (u_skinProtect > 0.0) {
      float dt = th - 0.585;
      if (dt > 3.14159265) dt -= 6.2831853;
      if (dt < -3.14159265) dt += 6.2831853;
      float wH = exp(-0.5 * (dt / 0.250) * (dt / 0.250));
      float wSLo = smoothstep(0.08, 0.22, s_uv);
      float sEx = max(0.0, s_uv - 0.68);
      float wSHi = exp(-0.5 * (sEx / 0.28) * (sEx / 0.28));
      effStr *= (1.0 - u_skinProtect * wH * wSLo * wSHi);
    }
    scale = clamp(1.0 + effStr * ((yc / xyz.y) - 1.0), 0.05, 2.5);
  }

  vec3 xyzComp = xyz * scale;
  vec3 xyzOut = xyzComp;
  bool unboundedOut = (effOutSpace == 3 || effOutSpace == 6);
  if (u_gamutCompress != 0 && !unboundedOut) {
    vec3 outWorkLin = radial_compress_space_lin(xyz_to_rgb_lin(xyzComp, effOutSpace), effOutSpace);
    xyzOut = rgb_lin_to_xyz(outWorkLin, effOutSpace);
  }

  // OOG Mask mode (POST-HK, POST-CST/DRT & POST-GAMUT-COMPRESS! 1:1 with Metal & C++)
  if (u_monMode == 3 && !isFC) {
    if (isBefore) {
      outColor = vec4(oog_mask_color(linSrgb, xyz.y, u_inputSpace), 1.0);
    } else {
      vec3 afterWorkLin = compute_output_linear_rgb(xyzComp, u_inputSpace, effOutSpace);
      vec3 xyzAfter = rgb_lin_to_xyz(afterWorkLin, effOutSpace);
      outColor = vec4(oog_mask_color(xyz_to_srgb_lin(xyzAfter), xyzAfter.y, effOutSpace), 1.0);
    }
    return;
  }

  // HK False-Color (1:1 synchronized with C++ & Metal OFX):
  if (isFC) {
    float wSh = shadow_rolloff_w(xyz.y);
    float gOut = gObj;
    float yOut = xyzOut.y;
    if (u_gamutCompress != 0 && !unboundedOut && yOut > 1e-6) {
      float th2 = 0.0, suv2 = 0.0;
      gOut = nayatani_gamma_xyz(xyzOut, th2, suv2);
    }
    float lOrig = y_to_lstar(xyz.y);
    float lAfter = y_to_lstar(yOut);
    float gAfter = 1.0;
    if (xyz.y > 1e-5 && lOrig > 1e-5) {
      float rawRatio = (lAfter * gOut) / lOrig;
      float clamped = clamp(rawRatio, 0.25, 2.5);
      gAfter = mix(1.0, clamped, wSh);
    }

    if (u_splitEnable != 0) {
      if (u_fcSplitMode == 0) {
        if (isBefore) {
          outColor = vec4(gamma_false_color(mix(1.0, gObj, wSh), xyz.y, false), 1.0);
          return;
        }
        outColor = vec4(gamma_false_color(gAfter, xyz.y, true), 1.0);
        return;
      }
      if (u_fcSplitMode == 1) {
        if (isBefore) {
          outColor = vec4(cstActive ? clamp(raw, 0.0, 1.0) : display_render_srgb(linSrgb, xyz.y, u_inputSpace), 1.0);
          return;
        }
        outColor = vec4(delta_lstar_map(lAfter - lOrig, xyz.y), 1.0);
        return;
      }
      if (u_fcSplitMode == 2) {
        if (isBefore) {
          outColor = vec4(gamma_false_color(mix(1.0, gObj, wSh), xyz.y, false), 1.0);
          return;
        }
        outColor = vec4(render_output_to_monitor(xyzComp, u_inputSpace, effOutSpace), 1.0);
        return;
      }
      if (isBefore) {
        outColor = vec4(cstActive ? clamp(raw, 0.0, 1.0) : display_render_srgb(linSrgb, xyz.y, u_inputSpace), 1.0);
        return;
      }
      outColor = vec4(gamma_false_color(mix(1.0, gObj, wSh), xyz.y, false), 1.0);
      return;
    }

    if (u_fcSplitMode == 1) {
      outColor = vec4(delta_lstar_map(lAfter - lOrig, xyz.y), 1.0);
    } else if (u_fcSplitMode == 0) {
      outColor = vec4(gamma_false_color(gAfter, xyz.y, true), 1.0);
    } else {
      outColor = vec4(gamma_false_color(mix(1.0, gObj, wSh), xyz.y, false), 1.0);
    }
    return;
  }

  outColor = vec4(render_output_to_monitor(xyzComp, u_inputSpace, effOutSpace), 1.0);
}
