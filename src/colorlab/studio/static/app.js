// ============================================================================
// Chromance v3.14 — Bilingual EN/TR OpenFX/Metal/WebGL2 1:1 CST + Filmic DRT Studio
// ============================================================================
const EXPECTED_PLUGIN_VERSION = window.__CHROMANCE_VERSION__ || "3.14.0";
const INSTALL_OFX_CMD = window.__CHROMANCE_INSTALL_CMD__ || "sudo ./scripts/build_ofx_plugin.sh --install-only";

// ============================================================================
// Bilingual I18N (English / Türkçe) — Zero-Reload Live Switcher
// ============================================================================
const I18N = {
  en: {
    tip_ui_mode: "Daily colorist interface or full scientific laboratory view (L)",
    tip_lang_switch: "Switch interface language (English / Türkçe)",
    tip_val_pill: "Scientific validation status (details in Lab mode)",
    tip_bypass: "Toggle HK Compensation instantly (B)",
    tip_export_lut: "Export active HK settings as a 33³ .cube 3D LUT (E)",
    btn_float: "Always on Top",
    tip_float: "Keep window floating above DaVinci Resolve (⌘⇧T)",
    btn_lock: "Lock (Space)",
    btn_locked: "Locked (Space)",
    tip_lock: "Lock/unlock pixel readout (Space)",
    tip_help: "Keyboard shortcuts guide (? or H)",
    btn_reset: "Reset",
    tip_reset: "Reset all parameters (R)",
    btn_copy_cmd: "Copy Command",
    copied_ok: "Copied ✓",
    sec_profiles: "Quick Profiles",
    meta_one_click: "1-Click",
    pre_cinema: "Cinema",
    pre_cinema_sub: "Dim 20 · HK 100%",
    pre_studio: "Studio Ref",
    pre_studio_sub: "Ref 64 · HK 100%",
    pre_web: "Web / Rec.709",
    pre_web_sub: "Bright 100 · HK 100%",
    pre_portrait: "Portrait / Skin",
    pre_portrait_sub: "Skin 75% · Soft",
    tip_slot_a: "Load Slot A (Alt+1) · Double-click or Save: update",
    tip_slot_b: "Load Slot B (Alt+2) · Double-click or Save: update",
    btn_save_slot: "Save Slot",
    slot_saved: "Slot {s} Saved ✓",
    tip_save_slot: "Save active settings to selected A/B slot",
    sec_hk_ctrl: "HK Color Control",
    lbl_in_space: "Input Color Space",
    opt_from_resolve: "From Resolve (Auto)",
    lbl_out_space: "Output Space (Resolve CST)",
    tip_out_space: "Same as Input: pure HK compensation. Selecting a target space (e.g. Rec.709 / sRGB) applies 1:1 CST + Filmic DRT across Resolve, Monitor & .cube LUT.",
    opt_same_space: "Same as Input (Pure HK)",
    lbl_strength: "HK Compensation Strength",
    tip_sl_strength: "Double-click: reset to 100%",
    lbl_la: "Viewing Environment (L_a)",
    tip_sl_la: "Double-click: reset to 100 cd/m²",
    la_dim: "Dim 20",
    la_ref: "Ref 64",
    la_bright: "Bright 100",
    lbl_skin: "Skin-Tone Protection",
    tip_sl_skin: "Double-click: reset to 0%",
    opt_flag_only: "flag_only (Flag OOG)",
    opt_chroma_compress: "chroma_compress (Const-Y Compress)",
    opt_max_chroma: "max_in_gamut_chroma (C_max Limit)",
    lbl_split_pos: "Split A/B Position",
    tip_sl_wipe: "Double-click: reset to 50% (← / →)",
    lbl_split_angle: "Split Angle / Direction",
    tip_sl_angle: "Double-click: reset to 0° (W / [ / ] / X)",
    tip_overlay_sync: "Mirrors View Mode (HK-Comp / Original / False-Color / OOG Mask) and 360° Split A/B 1:1 to DaVinci Resolve output (O). Turn off for clean HK grading output only.",
    tog_overlay_sync: "Mirror to Resolve (1:1)",
    tip_show_legend: "Show/hide the bottom 6-stop scale legend when False-Color is active",
    tog_legend: "False-Color Legend",
    tog_gamut_soft: "Soft Gamut Protect",
    tog_video_cloud: "Video Color Cloud",
    tog_contours: "Iso-Γ Contours",
    tog_oog: "OOG Boundary",
    sec_ref_grid: "Reference Grid (Standalone)",
    lbl_peak_hue: "Peak Diff Hue",
    tip_drt: "C¹ Filmic DRT + Constant-Y Gamut Mapping (1:1 synced with Resolve Output CST & Monitor)",
    tip_split_toggle: "Before/After Split View inside False-Color / OOG Mask [S]",
    tip_split_dirs: "Split direction: L/R (0°), Top/Bottom (90°), Diagonal (45°/135°), Flip (X) · Drag ring handle or Alt+Drag to rotate",
    tip_dir_0: "Left / Right (0°)",
    tip_dir_90: "Top / Bottom (90°)",
    tip_dir_45: "Diagonal (45°)",
    tip_dir_135: "Anti-Diagonal (135°)",
    tip_dir_flip: "Flip Before / After (+180°) [X]",
    tip_fc_mode: "Cycle False-Color mode [Shift+F]: Residual Γ, Applied ΔL*, HK Map | HK-Comp, Original | HK Map",
    tip_v_orig: "Pure Original (Before) [1]",
    tip_v_split: "Before / After Split Comparison [2 or S]",
    tip_v_comp: "Full-Screen After (HK Compensated) [3]",
    tip_v_fc: "HK False-Color Map [4 or F]",
    tip_v_oog: "Out-of-Gamut & HDR OOG Mask [5]",
    btn_test_grid: "Test Grid",
    tip_test_grid: "Show reference Oklab test grid when offline",
    tip_hist: "Live Video Γ Distribution",
    tip_wave: "Live Perceptual L* vs HK L*_eq Waveform",
    sec_diag: "Smart Scene Diagnostics",
    tag_ready: "READY",
    diag_wait_title: "Waiting for Resolve",
    diag_wait_msg: "Add the Chromance HK OpenFX node in DaVinci Resolve (even while paused!) to start live analysis.",
    sec_telemetry: "Live Frame & Pixel Readout",
    lbl_hk_effect: "HK Effect (Γ)",
    lbl_lstar_ba: "Lightness L* (Before→After)",
    sec_val: "Scientific Validation (8-Check)",
    val_checking: "Validating...",
    sc_header: "Keyboard Shortcuts & 360° Split Controls",
    btn_close_esc: "Close (Esc)",
    sc_sec_mon: "Monitor & View",
    sc_1_5: "Original · Before|After · After (HK) · False-Color · OOG Mask",
    sc_b: "Bypass HK Compensation (0% ↔ active)",
    sc_f: "Toggle HK False-Color on / off",
    sc_sf: "Cycle False-Color mode (Residual Γ · ΔL* · Map|Comp · Orig|Map)",
    sc_l: "Toggle Grading ↔ Lab workspace",
    sc_space: "Lock / unlock pixel measurement",
    sc_sec_split: "360° Split A/B & Parameters",
    sc_s: "Toggle Split A/B on / off",
    sc_w: "Cycle Split direction: L/R → Top/Bottom → 45° → 135°",
    sc_x: "Flip Before / After sides (+180°)",
    sc_br: "Rotate Split angle −15° / +15° (or drag ring handle)",
    sc_lr: "Nudge Split line −5% / +5% (0: 50% center)",
    sc_ud: "HK Strength +5% / −5% (Shift for ±1%)",
    sc_g: "Soft Gamut Protection · O: Mirror to Resolve",
    sc_k: "Skin Protection: 0% → 50% → 75% → 100%",
    sc_e: "Export 33³ .cube 3D LUT · ⌥1 / ⌥2: A/B Slots",
    sc_r: "Reset all parameters · ? / H: This overlay",
    // Dynamic strings
    resolve_waiting: "RESOLVE: WAITING",
    paused: "Paused",
    live_word: "Live",
    no_signal: "No Signal",
    mon_meta_waiting: " · Waiting for signal (DaVinci Resolve → Chromance HK)",
    no_signal_banner: "NO SIGNAL — Waiting for DaVinci Resolve",
    no_signal_hint: "Add  Effects → Chromance → Chromance HK  to a Color page node to start live timeline-FPS analysis.",
    lab_grid_foot: "Lab Test Grid · Live video streaming activates automatically at timeline FPS once DaVinci Resolve connects",
    webgl_lost: "WebGL2 context temporarily lost — restoring...",
    webgl_fail: "WebGL2 Monitor Failed to Initialize",
    webgl_err_fallback: "GPU shader initialization error",
    waiting_video: "Waiting for live video frame...",
    computing_hellwig: "Computing Hellwig 2022 data...",
    all_clean_title: "No Anomalies",
    all_clean_msg: "All HK and gamut checks are clean.",
    applied_ok: "Applied ✓",
    lut_prep: "Building LUT…",
    lut_ready: "LUT Ready ✓",
    lut_err: "LUT Error",
    before_oog: "BEFORE OOG / CLIP",
    after_oog_gamut: "AFTER OOG (GAMUT PROTECT)",
    after_oog_prefix: "AFTER OOG",
    before_gamma: "BEFORE (Γ_orig)",
    after_gamma_prefix: "AFTER (Γ_after · ",
    applied_dl_prefix: "APPLIED EFFECT (ΔL* · ",
    hk_map_label: "HK MAP (Γ_orig)",
    live_after_prefix: "LIVE AFTER (Γ_after · ",
    raw_hk_map: "RAW HK MAP (BEFORE Γ_orig)",
    sum_before: "BEFORE",
    sum_after: "AFTER",
    sum_balanced: "Balanced",
    leg_neutral: "Neutral",
    leg_safe_sdr: "Safe SDR",
    leg_safe_srgb: "Safe sRGB",
    leg_clip99: "Clip ≥99%",
    leg_oog: "Out-of-Gamut",
    mean_gamma_short: "Mean Γ",
    wave_title: "Perceptual Waveform (L* vs HK L*_eq)",
    wave_phys: "■ Physical L*",
    wave_perc: "■ Perceptual HK L*_eq",
    fc_labels: ["Residual Γ (Before|After)", "Applied Effect ΔL*", "HK Map | HK-Comp", "Original | HK Map"],
    dir_0: "0° (L/R)",
    dir_90: "90° (Top/Bot)",
    dir_45: "45° (Diag)",
    dir_135: "135° (Anti-Diag)",
    dir_180: "180° (Flip L/R)",
    dir_270: "270° (Flip T/B)",
    outdated_prefix: "⚠️ DaVinci Resolve is running an older OpenFX plugin (v",
    outdated_suffix: "). Run in Terminal for the latest RAM SHM sync & 1:1 CST/View Mode parity: ",
    ref_source: "Reference",
  },
  tr: {
    tip_ui_mode: "Günlük renkçi arayüzü veya tam bilimsel laboratuvar görünümü (L)",
    tip_lang_switch: "Arayüz dilini değiştir (English / Türkçe)",
    tip_val_pill: "Bilimsel doğrulama durumu (Lab modunda detay)",
    tip_bypass: "HK Dengelemeyi anında aç/kapa (B)",
    tip_export_lut: "Aktif HK ayarlarını 33³ .cube 3D LUT olarak dışa aktar (E)",
    btn_float: "Üstte Tut",
    tip_float: "Pencereyi DaVinci Resolve üzerinde tut (⌘⇧T)",
    btn_lock: "Kilit (Space)",
    btn_locked: "Kilitli (Space)",
    tip_lock: "Piksel ölçümünü kilitle (Space)",
    tip_help: "Klavye kısayolları rehberi (? veya H)",
    btn_reset: "Sıfırla",
    tip_reset: "Tüm ayarları sıfırla (R)",
    btn_copy_cmd: "Komutu Kopyala",
    copied_ok: "Kopyalandı ✓",
    sec_profiles: "Hızlı Profiller",
    meta_one_click: "Tek Tık",
    pre_cinema: "Sinema Salonu",
    pre_cinema_sub: "Dim 20 · HK 100%",
    pre_studio: "Stüdyo Referans",
    pre_studio_sub: "Ref 64 · HK 100%",
    pre_web: "Web / Rec.709",
    pre_web_sub: "Bright 100 · HK 100%",
    pre_portrait: "Portre / Ten",
    pre_portrait_sub: "Skin 75% · Yumuşak",
    tip_slot_a: "Slot A ayarlarını yükle (Alt+1) · Çift tık veya Kaydet: güncelle",
    tip_slot_b: "Slot B ayarlarını yükle (Alt+2) · Çift tık veya Kaydet: güncelle",
    btn_save_slot: "Slotu Kaydet",
    slot_saved: "Slot {s} Kaydedildi ✓",
    tip_save_slot: "Aktif ayarları seçili A/B slotuna kaydet",
    sec_hk_ctrl: "HK Renk Kontrolü",
    lbl_in_space: "Giriş Renk Uzayı",
    opt_from_resolve: "Resolve'dan Al (Otomatik)",
    lbl_out_space: "Çıkış Uzayı (Resolve CST)",
    tip_out_space: "Girişle Aynı: saf HK telafisi. Hedef uzay (ör. Rec.709 / sRGB) seçildiğinde DaVinci Resolve + Monitör + .cube LUT birebir 1:1 renk uzayı dönüşümü (CST) ve Filmic DRT uygular.",
    opt_same_space: "Girişle Aynı (Saf HK)",
    lbl_strength: "HK Dengeleme Gücü",
    tip_sl_strength: "Çift tık: %100 sıfırla",
    lbl_la: "İzleme Ortamı (L_a)",
    tip_sl_la: "Çift tık: 100 cd/m² sıfırla",
    la_dim: "Karanlık 20",
    la_ref: "Referans 64",
    la_bright: "Aydınlık 100",
    lbl_skin: "Ten Rengi Koruması",
    tip_sl_skin: "Çift tık: %0 sıfırla",
    opt_flag_only: "flag_only (OOG Göster)",
    opt_chroma_compress: "chroma_compress (Sabit-Y Sıkıştır)",
    opt_max_chroma: "max_in_gamut_chroma (C_max Sınırı)",
    lbl_split_pos: "Split A/B Çizgisi",
    tip_sl_wipe: "Çift tık: %50 sıfırla (← / →)",
    lbl_split_angle: "Split Yönü / Açısı",
    tip_sl_angle: "Çift tık: 0° sıfırla (W / [ / ] / X)",
    tip_overlay_sync: "Monitördeki View Mode (HK-Comp / Original / False-Color / OOG Mask) ve 360° Split A/B görünümünü DaVinci Resolve çıkışına birebir yansıtır (O). Kapatırsanız Resolve yalnızca temiz HK renk telafisi verir.",
    tog_overlay_sync: "Resolve'a Yansıt (1:1)",
    tip_show_legend: "DaVinci Resolve'da False-Color açıkken alttaki 6-duraklı ölçek çubuğunu göster/gizle",
    tog_legend: "False-Color Legend",
    tog_gamut_soft: "Yumuşak Gamut Koruma",
    tog_video_cloud: "Video Renk Bulutu",
    tog_contours: "Iso-Γ Kontur",
    tog_oog: "OOG Sınırı",
    sec_ref_grid: "Referans Izgara (Standalone)",
    lbl_peak_hue: "Peak Fark Tonu",
    tip_drt: "C¹ Filmic DRT + Sabit-Y Gamut Eşleme (Resolve Output CST + Monitör ile 1:1 senkron)",
    tip_split_toggle: "False-Color / OOG Mask içinde Before/After Bölünmüş Görünüm [S]",
    tip_split_dirs: "Split yönü: Sağ/Sol (0°), Üst/Alt (90°), Çapraz (45°/135°), Ters Çevir (X) · Döndürmek için uç halkadan sürükle veya Alt+Sürükle",
    tip_dir_0: "Sağ / Sol (0°)",
    tip_dir_90: "Üst / Alt — İleri/Geri (90°)",
    tip_dir_45: "Çapraz (45°)",
    tip_dir_135: "Ters Çapraz (135°)",
    tip_dir_flip: "Önce / Sonra ters çevir (+180°) [X]",
    tip_fc_mode: "False-Color modu değiştir [Shift+F]: Artık Γ, Uygulanan Etki ΔL*, HK Haritası | HK-Comp, Orijinal | HK Haritası",
    tip_v_orig: "Saf Orijinal (Önce) [1]",
    tip_v_split: "Önce / Sonra Bölünmüş Karşılaştırma [2 veya S]",
    tip_v_comp: "Tam Ekran Düz Sonra (HK Telafili) [3]",
    tip_v_fc: "HK False-Color Haritası [4 veya F]",
    tip_v_oog: "Gamut Dışı & HDR OOG Maskesi [5]",
    btn_test_grid: "Test Izgarası",
    tip_test_grid: "Sinyal yokken referans Oklab test ızgarasını göster",
    tip_hist: "Canlı Video Γ Dağılımı",
    tip_wave: "Canlı Algısal L* vs HK L*_eq Waveform",
    sec_diag: "Akıllı Sahne Teşhisi",
    tag_ready: "HAZIR",
    diag_wait_title: "Sinyal Bekleniyor",
    diag_wait_msg: "DaVinci Resolve'da Chromance HK düğümü eklendiğinde (oynatmasan bile!) canlı kare otomatik analiz edilir.",
    sec_telemetry: "Canlı Kare & Piksel Ölçümü",
    lbl_hk_effect: "HK Etkisi (Γ)",
    lbl_lstar_ba: "Parlaklık L* (Önce→Sonra)",
    sec_val: "Bilimsel Doğrulama (8-Check)",
    val_checking: "Doğrulanıyor...",
    sc_header: "Klavye Kısayolları & 360° Split Kontrolleri",
    btn_close_esc: "Kapat (Esc)",
    sc_sec_mon: "Monitör & Görünüm",
    sc_1_5: "Original · Before|After · After (HK) · False-Color · OOG Mask",
    sc_b: "Bypass HK Dengeleme (0% ↔ aktif)",
    sc_f: "HK False-Color aç / kapa",
    sc_sf: "False-Color modunu değiştir (Artık Γ · ΔL* · Harita|Comp · Orijinal|Harita)",
    sc_l: "Grading ↔ Lab çalışma modu",
    sc_space: "Piksel ölçümünü kilitle / çöz",
    sc_sec_split: "360° Split A/B & Parametreler",
    sc_s: "Split A/B aç / kapa",
    sc_w: "Split yönü: Sağ/Sol → Üst/Alt → Çapraz 45° → 135°",
    sc_x: "Önce / Sonra taraflarını ters çevir (+180°)",
    sc_br: "Split açısını −15° / +15° döndür (veya uç halka sürükle)",
    sc_lr: "Split çizgisini −5% / +5% kaydır (0: %50 orta)",
    sc_ud: "HK Gücü +5% / −5% (Shift ile ±1%)",
    sc_g: "Yumuşak Gamut Koruma · O: Resolve'a Yansıt",
    sc_k: "Ten Koruması: 0% → 50% → 75% → 100%",
    sc_e: "33³ .cube 3D LUT dışa aktar · ⌥1 / ⌥2: A/B Slot",
    sc_r: "Tüm ayarları sıfırla · ? / H: Bu pencere",
    // Dynamic strings
    resolve_waiting: "RESOLVE: BEKLENİYOR",
    paused: "Duraklatıldı",
    live_word: "Canlı",
    no_signal: "Sinyal Yok",
    mon_meta_waiting: " · Sinyal bekleniyor (DaVinci Resolve → Chromance HK)",
    no_signal_banner: "SİNYAL YOK — DaVinci Resolve Bekleniyor",
    no_signal_hint: "Color sayfasında bir düğüme  Effects → Chromance → Chromance HK  eklediğinde timeline FPS ile canlı analiz başlar.",
    lab_grid_foot: "Lab Test Izgarası · DaVinci Resolve bağlandığında timeline FPS ile canlı video akışı otomatik devreye girer",
    webgl_lost: "WebGL2 bağlamı geçici olarak kayboldu — yeniden başlatılıyor...",
    webgl_fail: "WebGL2 Monitör Başlatılamadı",
    webgl_err_fallback: "GPU shader başlatma hatası",
    waiting_video: "Canlı video karesi bekleniyor...",
    computing_hellwig: "Hellwig 2022 verisi hesaplanıyor...",
    all_clean_title: "Anomali Yok",
    all_clean_msg: "Tüm HK ve gamut kontrolleri temiz.",
    applied_ok: "Uygulandı ✓",
    lut_prep: "LUT Hazırlanıyor…",
    lut_ready: "LUT Hazır ✓",
    lut_err: "LUT Hata",
    before_oog: "ÖNCE OOG / CLIP",
    after_oog_gamut: "SONRA OOG (GAMUT KORUMA)",
    after_oog_prefix: "SONRA OOG",
    before_gamma: "ÖNCE (Γ_orig)",
    after_gamma_prefix: "SONRA (Γ_after · ",
    applied_dl_prefix: "UYGULANAN ETKİ (ΔL* · ",
    hk_map_label: "HK HARİTASI (Γ_orig)",
    live_after_prefix: "CANLI SONRA (Γ_after · ",
    raw_hk_map: "HAM HK HARİTASI (ÖNCE Γ_orig)",
    sum_before: "ÖNCE",
    sum_after: "SONRA",
    sum_balanced: "Dengeli",
    leg_neutral: "Nötr",
    leg_safe_sdr: "Güvenli SDR",
    leg_safe_srgb: "Güvenli sRGB",
    leg_clip99: "Kırpılma ≥99%",
    leg_oog: "Gamut Dışı OOG",
    mean_gamma_short: "Ort. Γ",
    wave_title: "Algısal Waveform (L* vs HK L*_eq)",
    wave_phys: "■ Fiziksel L*",
    wave_perc: "■ Algısal HK L*_eq",
    fc_labels: ["Artık Γ (Önce|Sonra)", "Uygulanan Etki ΔL*", "HK Haritası | HK-Comp", "Orijinal | HK Haritası"],
    dir_0: "0° (Sağ/Sol)",
    dir_90: "90° (Üst/Alt)",
    dir_45: "45° (Çapraz)",
    dir_135: "135° (Ters Çapraz)",
    dir_180: "180° (Ters Sağ/Sol)",
    dir_270: "270° (Ters Üst/Alt)",
    outdated_prefix: "⚠️ DaVinci Resolve eski OpenFX eklentisini (v",
    outdated_suffix: ") kullanıyor. Güncel RAM SHM senkron ve 1:1 CST/View Mode paritesi için Terminal'de çalıştır: ",
    ref_source: "Referans",
  },
};

function detectInitialLang() {
  try {
    const saved = window.localStorage && window.localStorage.getItem("chromance_lang");
    if (saved === "en" || saved === "tr") return saved;
  } catch (_) {}
  const nav = ((navigator && navigator.language) || "en").toLowerCase();
  return nav.startsWith("tr") ? "tr" : "en";
}

let LANG = detectInitialLang();
function t(key) {
  return (I18N[LANG] && I18N[LANG][key] !== undefined) ? I18N[LANG][key] : (I18N.en[key] ?? key);
}

function applyLanguage(lang, opts = {}) {
  LANG = (lang === "en") ? "en" : "tr";
  if (opts.persist !== false) {
    try { window.localStorage && window.localStorage.setItem("chromance_lang", LANG); } catch (_) {}
  }
  document.documentElement.lang = LANG;
  document.querySelectorAll("#langSwitch button").forEach(b => {
    b.classList.toggle("active", b.dataset.lang === LANG);
  });
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.dataset.i18n;
    if (k && I18N[LANG][k] !== undefined) el.textContent = I18N[LANG][k];
  });
  document.querySelectorAll("[data-i18n-title]").forEach(el => {
    const k = el.dataset.i18nTitle;
    if (k && I18N[LANG][k] !== undefined) el.title = I18N[LANG][k];
  });
  syncSplitAngleUI();
  syncFcModeUI();
  updateLockUI();
  if (!LIVE_ACTIVE) {
    const pill = document.getElementById("pillBridge");
    if (pill && !WAS_RESOLVE_CONNECTED) pill.textContent = t("resolve_waiting");
    const monMeta = document.getElementById("monMeta");
    if (monMeta) monMeta.textContent = t("mon_meta_waiting");
  }
  if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.chromance) {
    window.webkit.messageHandlers.chromance.postMessage({ action: "setLanguage", value: LANG });
  }
  if (opts.refresh !== false && INIT) {
    renderDiagnostics();
    drawMonitor();
    drawCurves();
    if (LIVE_ACTIVE) maybePullAnalytics(true);
  }
}
let INIT = null;
let STATE_RES = null;
let LIVE_META = null;        // JSON cloud, histogram, stats, diagnostics (decoupled ~8 Hz)
let LIVE_RAW_F32 = null;     // Float32Array (RGB32F fallback)
let LIVE_RAW_U16 = null;     // Uint16Array (RGBA16F)
let LIVE_RAW_U32 = null;     // Uint32Array (10-bit RGB10A2 native timeline-locked fast path!)
let LIVE_FMT = 2;            // 0 = RGB32F, 1 = RGBA16F, 2 = RGB10A2
let LIVE_ACTIVE = false;     // True while Chromance HK node is attached in Resolve (even when PAUSED!)
let SHOW_LAB_GRID = false;   // Optional offline test grid in Lab mode only
let LIVE_W = 0, LIVE_H = 0, LIVE_FULL_W = 0, LIVE_FULL_H = 0, LIVE_SPACE = 0;
let TIMELINE_FPS = 0.0;      // Exact host timeline FPS from OpenFX kOfxImageEffectPropFrameRate
let RESOLVE_FPS = 0.0;
let LAST_FRAME_RX_MS = 0;
let WAS_RESOLVE_CONNECTED = false;
let LAST_HOST_EDIT_TS = 0;   // Tracks ONLY genuine Value-Diff verified Resolve Inspector edits
let LAST_PUSHED_BRIDGE_TS = 0;
let LAST_APPLIED_BRIDGE_TS = 0;
let LAST_PUSHED_SEQ = 0;
let LAST_APPLIED_SEQ = 0;
let PUSH_IN_FLIGHT = false;
let PUSH_QUEUED = false;
const PUSH_SENT_TIMES = new Map();
let SYNC_RTT_MS = null;
let FAST_PUSH_TIMER = null;
let ANALYTICS_DEBOUNCE_TIMER = null;
let ANALYTICS_IN_FLIGHT = false;
let LAST_ANALYTICS_MS = 0;
let FPS_COUNT = 0, FPS_VAL = 0, FPS_LAST_MS = performance.now(), GPU_DRAW_MS = 0;
let WIPE_DRAG_MODE = null;   // null | "slide" | "rotate"
let ROTATE_PIVOT = null;     // Fixed {x, y} handle center during a rotate gesture
let ROTATE_ANGLE_OFFSET = 0; // Preserves seamless drag from either r1 or r2 handle (0 deg jump!)
let BYPASSED = false;
let PRE_FC_SPLIT = true;
let RAF_SCHEDULED = false;

// A / B Instant Memory Comparison Slots
let ACTIVE_AB_SLOT = "A";
let PRE_CLICK_RECIPE = null;
const AB_SLOTS = {
  A: { la: 100.0, strength: 1.0, skinProtect: 0.0, method: "VCC", mode: "object_lstar", gamut: "flag_only", ofxInputSpace: "host", ofxOutputSpace: "same", drtEnable: true },
  B: { la: 63.66, strength: 0.85, skinProtect: 0.75, method: "VCC", mode: "object_lstar", gamut: "chroma_compress", ofxInputSpace: "host", ofxOutputSpace: "same", drtEnable: true },
};

// Double-buffered ping-pong 6.5 MB buffers: covers RGB10A2 (2.07 MB), RGBA16F (4.15 MB), and legacy RGB32F (6.22 MB)
const STREAM_BUF_BYTES = 6 * 1024 * 1024 + 512 * 1024;
const STREAM_BUFS = [new Uint8Array(STREAM_BUF_BYTES), new Uint8Array(STREAM_BUF_BYTES)];
const STREAM_DVS = [new DataView(STREAM_BUFS[0].buffer), new DataView(STREAM_BUFS[1].buffer)];
let STREAM_WRITE_IDX = 0;

// Keyed DOM cache for 0ms lag-free Smart Diagnostics (NEVER destroys buttons mid-click!)
const DIAG_CARDS = new Map();

// WebGL2 (Apple ANGLE-Metal) GPU Monitor State
let GL_CTX = null, GL_PROG = null, GL_TEX = null, GL_VAO = null, GL_LOCS = null, GL_INIT_ERR = "";
let GL_TEX_W = 0, GL_TEX_H = 0, GL_TEX_FMT = -1, GL_TEX_DIRTY = false, GL_HAS_F32_LINEAR = false;

function f16ToF32(h) {
  const s = (h & 0x8000) >> 15;
  const e = (h & 0x7C00) >> 10;
  const m = h & 0x03FF;
  let v;
  if (e === 0) v = (m === 0) ? 0.0 : (m / 1024.0) * Math.pow(2, -14);
  else if (e === 31) v = (m === 0) ? Infinity : NaN;
  else v = (1.0 + m / 1024.0) * Math.pow(2, e - 15);
  return s ? -v : v;
}

const cfg = {
  la: 100.0,
  yTarget: 0.18,
  cMax: 0.18,
  method: "VCC",
  mode: "object_lstar",
  gamut: "flag_only",
  wipe: 0.50,
  splitAngle: 0.0,      // 0=L/R, 90=T/B, 45/135=Diagonal, 180=Flip
  strength: 1.0,
  skinProtect: 0.0,
  ofxOverlaySync: true, // Mirror monitor View Mode & 360° Split 1:1 to DaVinci Resolve (OFF = Resolve clean graded output)
  showLegend: true,     // Mirror Resolve's bottom False-Color Legend scale bar
  drtEnable: true,      // C^1 Filmic Luminance DRT + Soft Gamut Map (1:1 Resolve Output CST + Monitor!)
  ofxInputSpace: "host",
  ofxOutputSpace: "same", // "same" (Pure HK) | "srgb" | "rec709" | "linear" | "dwg" | "p3" | "rec2020" | "acescct"
  monMode: "comp",      // "comp" | "orig" | "falsecolor" | "oog"
  monSplit: true,       // Before/After split state (Before|After button = comp+split, After (HK) = comp+no-split!)
  fcSplitMode: 0,       // 0 = Artık Γ (Önce|Sonra), 1 = Uygulanan Etki ΔL*, 2 = HK Haritası|HK-Comp, 3 = Orijinal|HK Haritası
  showVideoCloud: true,
  cieMode: "uv",        // "uv" | "xy"
  wheelMode: "split",   // "split" | "orig" | "comp"
  curveMode: "hist",    // "hist" | "wave" | "gamma" | "ycomp" | "hellwig"
  showContours: true,
  showWideGamut: true,
  showOog: true,
  locked: false,
  floating: false,
};

let cursorSample = null;
let offCIE = null, offWheel = null;

const CIE_E = Math.pow(6 / 29, 3);
const CIE_K = Math.pow(29 / 3, 3);

function mul3(M, v) {
  return [
    M[0][0]*v[0] + M[0][1]*v[1] + M[0][2]*v[2],
    M[1][0]*v[0] + M[1][1]*v[1] + M[1][2]*v[2],
    M[2][0]*v[0] + M[2][1]*v[1] + M[2][2]*v[2],
  ];
}
function cbrtSigned(x) { return x < 0 ? -Math.cbrt(-x) : Math.cbrt(x); }
function yToLstar(y) { const cy = Math.max(y, 0); return cy > CIE_E ? 116 * Math.cbrt(cy) - 16 : CIE_K * cy; }
function lstarToY(ls) { const cls = Math.max(ls, 0); return cls > 8 ? Math.pow((cls + 16) / 116, 3) : cls / CIE_K; }
function srgbOetf1(L) {
  const s = L < 0 ? -1 : 1, a = Math.abs(L);
  return s * (a <= 0.0031308 ? 12.92 * a : 1.055 * Math.pow(a, 1 / 2.4) - 0.055);
}
function clamp01(x) { return x < 0 ? 0 : (x > 1 ? 1 : x); }
function toHex(rgb) {
  const h = v => Math.round(clamp01(v) * 255).toString(16).padStart(2, "0");
  return `#${h(rgb[0])}${h(rgb[1])}${h(rgb[2])}`.toUpperCase();
}
function inUnitCube(rgb, tol = 1e-6) {
  return rgb[0] >= -tol && rgb[1] >= -tol && rgb[2] >= -tol && rgb[0] <= 1+tol && rgb[1] <= 1+tol && rgb[2] <= 1+tol;
}
function xyzToUv(xyz) {
  const d = xyz[0] + 15 * xyz[1] + 3 * xyz[2];
  return d > 1e-15 ? [4 * xyz[0] / d, 9 * xyz[1] / d] : [INIT.d65_uv[0], INIT.d65_uv[1]];
}
function xyzToXy(xyz) {
  const s = xyz[0] + xyz[1] + xyz[2];
  return s > 1e-15 ? [xyz[0] / s, xyz[1] / s] : [INIT.d65_xy[0], INIT.d65_xy[1]];
}
function uvToXy(u, v) {
  const d = 6 * u - 16 * v + 12;
  return Math.abs(d) > 1e-12 ? [9 * u / d, 4 * v / d] : [INIT.d65_xy[0], INIT.d65_xy[1]];
}
function xyYToXyz(x, y, Y) {
  return y > 1e-9 ? [(x / y) * Y, Y, ((1 - x - y) / y) * Y] : [0, 0, 0];
}
function oklabToXyz(L, a, b) {
  const lms_ = mul3(INIT.matrices.m2_inv, [L, a, b]);
  return mul3(INIT.matrices.m1_inv, [lms_[0]**3, lms_[1]**3, lms_[2]**3]);
}
function xyzToOklab(xyz) {
  const lms = mul3(INIT.matrices.m1, xyz);
  return mul3(INIT.matrices.m2, [cbrtSigned(lms[0]), cbrtSigned(lms[1]), cbrtSigned(lms[2])]);
}
function kBr(la) {
  const p = Math.pow(Math.max(la, 0.1), 0.4495);
  return 0.2717 * (6.469 + 6.362 * p) / (6.469 + p);
}
function nayataniQ(t) {
  return -0.01585 - 0.03017*Math.cos(t) - 0.04556*Math.cos(2*t) - 0.02667*Math.cos(3*t)
         - 0.00295*Math.cos(4*t) + 0.14592*Math.sin(t) + 0.05084*Math.sin(2*t)
         - 0.01900*Math.sin(3*t) - 0.00764*Math.sin(4*t);
}
function nayataniFromUv(u, v) {
  const du = u - INIT.d65_uv[0], dv = v - INIT.d65_uv[1];
  const s_uv = 13 * Math.hypot(du, dv);
  const theta = Math.atan2(dv, du);
  const q = nayataniQ(theta);
  const aM = cfg.method === "VAC" ? -0.134 : -0.866;
  const g_obj = Math.max(0.25, 1 + (aM * q + 0.0872 * kBr(cfg.la)) * s_uv);
  const g_lum = Math.max(0.1, 0.4462 * Math.pow(g_obj + 0.3086, 3));
  return { s_uv, theta, theta_deg: theta * 180 / Math.PI, q, g_obj, g_lum };
}
function skinWeight(theta, s_uv) {
  let dt = theta - 0.585;
  if (dt > Math.PI) dt -= 2 * Math.PI;
  if (dt < -Math.PI) dt += 2 * Math.PI;
  const wH = Math.exp(-0.5 * (dt / 0.250) ** 2);
  const uLo = clamp01((s_uv - 0.08) / 0.14);
  const wSLo = uLo * uLo * (3.0 - 2.0 * uLo);
  const sEx = Math.max(0, s_uv - 0.68);
  const wSHi = Math.exp(-0.5 * (sEx / 0.28) ** 2);
  return wH * wSLo * wSHi;
}
const MAT_P3_TO_XYZ = [
  [0.4865709486, 0.2656676932, 0.1982172852],
  [0.2289745641, 0.6917385218, 0.0792869141],
  [0.0,          0.0451133819, 1.0439443689],
];
const MAT_2020_TO_XYZ = [
  [0.6369580483, 0.1446169036, 0.1688809752],
  [0.2627002120, 0.6779980715, 0.0593017165],
  [0.0,          0.0280726930, 1.0609850577],
];

function compressSpaceXyz(xyz, spaceCode = 0) {
  let mFrom = INIT.matrices.xyz_to_srgb;
  let mTo = INIT.matrices.srgb_to_xyz;
  if (spaceCode === 4) { mFrom = INIT.matrices.xyz_to_p3; mTo = MAT_P3_TO_XYZ; }
  else if (spaceCode === 5) { mFrom = INIT.matrices.xyz_to_rec2020; mTo = MAT_2020_TO_XYZ; }
  const lin = mul3(mFrom, xyz);
  const w = mTo[1];
  const g = clamp01(lin[0]*w[0] + lin[1]*w[1] + lin[2]*w[2]);
  const d = [lin[0] - g, lin[1] - g, lin[2] - g];
  let a = 1;
  for (let i = 0; i < 3; i++) {
    if (d[i] < -1e-9) a = Math.min(a, -g / d[i]);
    else if (d[i] > 1e-9) a = Math.min(a, (1 - g) / d[i]);
  }
  a = clamp01(a);
  return mul3(mTo, [clamp01(g + a*d[0]), clamp01(g + a*d[1]), clamp01(g + a*d[2])]);
}
function compressSrgbXyz(xyz) { return compressSpaceXyz(xyz, 0); }

function displayRenderSrgbJs(linSrgb, Y, spaceCode) {
  const sceneRef = (spaceCode === 2 || spaceCode === 3 || spaceCode === 6);
  const wideDisp = (spaceCode === 4 || spaceCode === 5);
  let c = linSrgb.slice();
  if (cfg.drtEnable && sceneRef) {
    const yc = Math.max(Y, 0);
    const yDisp = yc <= 0.18 ? yc : (0.18 + (0.82 * (yc - 0.18)) / ((yc - 0.18) + 0.82));
    const sc = yc > 1e-6 ? (yDisp / yc) : 0;
    c = [c[0]*sc, c[1]*sc, c[2]*sc];
    const uDes = clamp01((yDisp - 0.55) / (0.98 - 0.55));
    const desat = (uDes * uDes * (3 - 2 * uDes)) * 0.65;
    c = [c[0] + desat * (yDisp - c[0]), c[1] + desat * (yDisp - c[1]), c[2] + desat * (yDisp - c[2])];
    const g = clamp01(yDisp);
    const d = [c[0] - g, c[1] - g, c[2] - g];
    let a = 1;
    for (let i = 0; i < 3; i++) {
      if (d[i] < -1e-7) a = Math.min(a, -g / d[i]);
      else if (d[i] > 1e-7) a = Math.min(a, (1 - g) / d[i]);
    }
    a = clamp01(a);
    c = [clamp01(g + a*d[0]), clamp01(g + a*d[1]), clamp01(g + a*d[2])];
  } else if (cfg.drtEnable && wideDisp) {
    const g = clamp01(Y);
    const d = [c[0] - g, c[1] - g, c[2] - g];
    let a = 1;
    for (let i = 0; i < 3; i++) {
      if (d[i] < -1e-7) a = Math.min(a, -g / d[i]);
      else if (d[i] > 1e-7) a = Math.min(a, (1 - g) / d[i]);
    }
    a = clamp01(a);
    c = [clamp01(g + a*d[0]), clamp01(g + a*d[1]), clamp01(g + a*d[2])];
  } else {
    c = [clamp01(c[0]), clamp01(c[1]), clamp01(c[2])];
  }
  return [srgbOetf1(c[0]), srgbOetf1(c[1]), srgbOetf1(c[2])];
}

// Bidirectional Colorblind-Safe Applied Delta L* Impact Map (1:1 with monitor.glsl & C++)
function deltaLstarRgb(lDelta, Y) {
  const yv = Y <= 0 ? 0 : (Y <= 0.80 ? Y : 0.80 + (0.20 * (Y - 0.80)) / ((Y - 0.80) + 0.20));
  const luma = clamp01(srgbOetf1(yv));
  const gray = 0.88 * luma;
  const us = clamp01(luma / 0.12);
  const shade = 0.10 * (us * us * (3.0 - 2.0 * us)) + 0.90 * luma;
  const ad = Math.abs(lDelta);
  const uw = clamp01((ad - 0.4) / 1.6);
  const uSh = clamp01((Y - 0.002) / (0.018 - 0.002));
  const wSh = uSh * uSh * (3.0 - 2.0 * uSh);
  const w = (uw * uw * (3.0 - 2.0 * uw)) * wSh;
  if (w <= 1e-5) {
    const gv = Math.round(gray * 255);
    return [gv, gv, gv];
  }
  let cr = gray, cg = gray, cb = gray;
  if (lDelta > 0) {
    const t = clamp01((ad - 0.4) / 7.6);
    cr = (0.11 + t * (0.41 - 0.11)) * shade;
    cg = (0.77 + t * (0.94 - 0.77)) * shade;
    cb = (0.85 + t * (1.00 - 0.85)) * shade;
  } else if (ad < 4.5) {
    const t = clamp01((ad - 0.4) / 4.1);
    cr = (0.42 + t * (0.83 - 0.42)) * shade;
    cg = (0.18 + t * (0.28 - 0.18)) * shade;
    cb = (0.84 + t * (0.61 - 0.84)) * shade;
  } else {
    const t = clamp01((ad - 4.5) / 7.5);
    cr = (0.83 + t * (0.99 - 0.83)) * shade;
    cg = (0.28 + t * (0.89 - 0.28)) * shade;
    cb = (0.61 + t * (0.30 - 0.61)) * shade;
  }
  return [
    Math.round(clamp01(gray + w * (cr - gray)) * 255),
    Math.round(clamp01(gray + w * (cg - gray)) * 255),
    Math.round(clamp01(gray + w * (cb - gray)) * 255),
  ];
}

// Single-Scale Metrology HK False-Color (1:1 identical with Metal GPU, C++ kernel & WebGL2)
function lumaFalseColorRgb(gObj, Y) {
  const yv = Y <= 0 ? 0 : (Y <= 0.80 ? Y : 0.80 + (0.20 * (Y - 0.80)) / ((Y - 0.80) + 0.20));
  const luma = clamp01(srgbOetf1(yv));
  const gray = 0.82 * luma;
  const us = clamp01(luma / 0.12);
  const shade = 0.10 * (us * us * (3.0 - 2.0 * us)) + 0.90 * luma;
  const d = gObj - 1.0, ad = Math.abs(d);
  const uf = clamp01((ad - 0.020) / 0.030);
  const w = uf * uf * (3.0 - 2.0 * uf);
  if (w <= 1e-5) {
    const gv = Math.round(gray * 255);
    return [gv, gv, gv];
  }
  let cr = gray, cg = gray, cb = gray;
  if (d < 0) {
    const t = clamp01((ad - 0.020) / 0.120);
    cr = (0.18 + t * (0.12 - 0.18)) * shade;
    cg = (0.43 + t * (0.17 - 0.43)) * shade;
    cb = (0.90 + t * (0.60 - 0.90)) * shade;
  } else if (d < 0.12) {
    const t = clamp01((d - 0.020) / 0.100);
    cr = (0.96 + t * (0.98 - 0.96)) * shade;
    cg = (0.82 + t * (0.53 - 0.82)) * shade;
    cb = (0.18 + t * (0.10 - 0.18)) * shade;
  } else if (d < 0.22) {
    const t = (d - 0.12) / 0.100;
    cr = (0.98 + t * (0.91 - 0.98)) * shade;
    cg = (0.53 + t * (0.14 - 0.53)) * shade;
    cb = (0.10 + t * (0.17 - 0.10)) * shade;
  } else {
    const t = clamp01((d - 0.22) / 0.120);
    cr = 0.91 * shade;
    cg = (0.14 + t * (0.12 - 0.14)) * shade;
    cb = (0.17 + t * (0.77 - 0.17)) * shade;
  }
  return [
    Math.round(clamp01(gray + w * (cr - gray)) * 255),
    Math.round(clamp01(gray + w * (cg - gray)) * 255),
    Math.round(clamp01(gray + w * (cb - gray)) * 255),
  ];
}

function effectiveInputSpaceCode() {
  if (cfg.ofxInputSpace === "srgb") return 0;
  if (cfg.ofxInputSpace === "rec709") return 1;
  if (cfg.ofxInputSpace === "linear") return 2;
  if (cfg.ofxInputSpace === "dwg") return 3;
  if (cfg.ofxInputSpace === "p3") return 4;
  if (cfg.ofxInputSpace === "rec2020") return 5;
  if (cfg.ofxInputSpace === "acescct") return 6;
  return LIVE_SPACE;
}

function effectiveOutputSpaceCode() {
  if (cfg.ofxOutputSpace === "srgb") return 0;
  if (cfg.ofxOutputSpace === "rec709") return 1;
  if (cfg.ofxOutputSpace === "linear") return 2;
  if (cfg.ofxOutputSpace === "dwg") return 3;
  if (cfg.ofxOutputSpace === "p3") return 4;
  if (cfg.ofxOutputSpace === "rec2020") return 5;
  if (cfg.ofxOutputSpace === "acescct") return 6;
  return -1;
}

function evaluateXyzSample(xyzIn, sourceLabel, chromaNominal = null, rawRgb = null) {
  // Keep original XYZ unmodified (1:1 parity with C++/Metal/WebGL2: gamut
  // compression targets active output/working space and is bypassed in unbounded DWG/ACEScct).
  const xyz = xyzIn.slice();
  const uv = xyzToUv(xyz), xy = xyzToXy(xyz);
  const nay = nayataniFromUv(uv[0], uv[1]);

  let yComp = xyz[1];
  if (xyz[1] > 1e-6) {
    if (cfg.mode === "object_lstar") yComp = lstarToY(yToLstar(xyz[1]) / nay.g_obj);
    else if (cfg.mode === "luminous_ratio") yComp = xyz[1] / nay.g_lum;
    else yComp = xyz[1] / nay.g_obj;
  }
  let effStr = BYPASSED ? 0.0 : cfg.strength;
  if (cfg.skinProtect > 0) effStr *= (1 - cfg.skinProtect * skinWeight(nay.theta, nay.s_uv));
  const fullSc = xyz[1] > 1e-6 ? yComp / xyz[1] : 1;
  const sc = Math.min(2.5, Math.max(0.05, 1 + effStr * (fullSc - 1)));
  let xyzComp = [xyz[0]*sc, xyz[1]*sc, xyz[2]*sc];
  const spCode = effectiveInputSpaceCode();
  const effOutReq = effectiveOutputSpaceCode();
  const targetSp = effOutReq >= 0 ? effOutReq : spCode;
  const effTargetSp = rawRgb ? targetSp : 0;
  const inScene = (spCode === 2 || spCode === 3 || spCode === 6);
  const outScene = (effTargetSp === 2 || effTargetSp === 3 || effTargetSp === 6);
  const cstActive = Boolean(rawRgb && effOutReq >= 0 && effOutReq !== spCode);
  const isUnboundedOut = (effTargetSp === 3 || effTargetSp === 6);

  if (cstActive && cfg.drtEnable && !outScene) {
    if (inScene) {
      const yc = Math.max(xyzComp[1], 0);
      const yDisp = yc <= 0.18 ? yc : (0.18 + (0.82 * (yc - 0.18)) / ((yc - 0.18) + 0.82));
      const scDrt = yc > 1e-6 ? (yDisp / yc) : 0;
      xyzComp = [xyzComp[0] * scDrt, xyzComp[1] * scDrt, xyzComp[2] * scDrt];
      const uDes = clamp01((yDisp - 0.55) / (0.98 - 0.55));
      const desat = (uDes * uDes * (3 - 2 * uDes)) * 0.65;
      const d65 = [0.9504559270516716 * yDisp, yDisp, 1.0890577507598784 * yDisp];
      xyzComp = [
        xyzComp[0] + desat * (d65[0] - xyzComp[0]),
        xyzComp[1] + desat * (d65[1] - xyzComp[1]),
        xyzComp[2] + desat * (d65[2] - xyzComp[2]),
      ];
    }
    xyzComp = compressSpaceXyz(xyzComp, effTargetSp);
  } else if (cfg.gamut === "chroma_compress" && !isUnboundedOut) {
    xyzComp = compressSpaceXyz(xyzComp, effTargetSp);
  }

  const linO = mul3(INIT.matrices.xyz_to_srgb, xyz);
  const linC = mul3(INIT.matrices.xyz_to_srgb, xyzComp);
  const linP3 = mul3(INIT.matrices.xyz_to_p3, xyz);
  const lin2020 = mul3(INIT.matrices.xyz_to_rec2020, xyz);
  const dispSp = rawRgb ? spCode : 0;
  const srgbO = displayRenderSrgbJs(linO, xyz[1], dispSp);
  const srgbC = displayRenderSrgbJs(linC, xyzComp[1], effTargetSp);
  const labO = xyzToOklab(xyz);
  const cO = Math.hypot(labO[1], labO[2]);
  const hO = (Math.atan2(labO[2], labO[1]) * 180 / Math.PI + 360) % 360;
  const isSceneRef = rawRgb && (spCode === 2 || spCode === 3 || spCode === 6);
  const inGamut = (lin) => isSceneRef
    ? (lin[0] >= -1e-4 && lin[1] >= -1e-4 && lin[2] >= -1e-4)
    : inUnitCube(lin, 1e-4);

  return {
    source: sourceLabel, rawRgb: rawRgb ? rawRgb.slice() : null,
    xyzO: xyz, xyzC: xyzComp, xy, uv, nay,
    labO, cO, hO, cNom: chromaNominal !== null ? chromaNominal : cO,
    lsO: yToLstar(xyz[1]), lsC: yToLstar(xyzComp[1]),
    linO, linC, srgbO, srgbC, hexO: toHex(srgbO), hexC: toHex(srgbC),
    inSrgb: inGamut(linO), inP3: inGamut(linP3), in2020: inGamut(lin2020),
  };
}

function refreshCursorTelemetry() {
  if (!cursorSample) return;
  if (cursorSample.rawRgb) {
    const [r, g, b] = cursorSample.rawRgb;
    const xyz = decodeSinglePixelToXyz(r, g, b, effectiveInputSpaceCode());
    updateTelemetry(evaluateXyzSample(xyz, cursorSample.source, null, cursorSample.rawRgb), { fromParam: true });
  } else {
    updateTelemetry(evaluateXyzSample(cursorSample.xyzO, cursorSample.source, cursorSample.cNom), { fromParam: true });
  }
}

function sampleFromOklch(hueDeg, chroma, src = "Oklab") {
  let c = Math.max(0, chroma);
  const h = ((hueDeg % 360) + 360) % 360;
  if (cfg.gamut === "max_in_gamut_chroma" && STATE_RES) {
    const b = STATE_RES.srgb_boundary_oklab_180;
    c = Math.min(c, b[Math.floor((h / 360) * b.length) % b.length] * 0.999);
  }
  const r = h * Math.PI / 180;
  const xyz0 = oklabToXyz(0.6, c * Math.cos(r), c * Math.sin(r));
  const sc = xyz0[1] > 1e-15 ? cfg.yTarget / xyz0[1] : 0;
  return evaluateXyzSample([xyz0[0]*sc, xyz0[1]*sc, xyz0[2]*sc], src, c);
}

function pointInPoly(px, py, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
    if (((yi > py) !== (yj > py)) && (px < (xj - xi) * (py - yi) / (yj - yi + 1e-15) + xi)) inside = !inside;
  }
  return inside;
}

function prepCanvas(id) {
  const cv = document.getElementById(id);
  const rect = cv.parentElement.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(10, Math.floor(rect.width)), h = Math.max(10, Math.floor(rect.height));
  if (cv.width !== Math.floor(w * dpr) || cv.height !== Math.floor(h * dpr)) {
    cv.width = Math.floor(w * dpr); cv.height = Math.floor(h * dpr);
  }
  const ctx = cv.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h };
}

// ============================================================================
// 1. HERO 16:9 LIVE TIME PLAYBACK MONITOR — WebGL2 (ANGLE-Metal) Timeline-Locked GPU Shader
// ============================================================================
const GL_VS_SRC = `#version 300 es
out vec2 v_uv;
void main() {
  const vec2 pos[3] = vec2[3](vec2(-1.0, -1.0), vec2(3.0, -1.0), vec2(-1.0, 3.0));
  vec2 p = pos[gl_VertexID];
  v_uv = vec2(0.5 * (p.x + 1.0), 0.5 * (1.0 - p.y));
  gl_Position = vec4(p, 0.0, 1.0);
}`;

const GL_FS_SRC = window.__CHROMANCE_FS_SRC__;

function initMonitorWebGL() {
  const cv = document.getElementById("cvMonitorGL");
  const gl = cv.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: "high-performance" });
  if (!gl) { GL_INIT_ERR = "WebGL2 context unavailable"; return false; }
  if (typeof GL_FS_SRC !== "string" || !GL_FS_SRC.includes("#version 300 es")) {
    GL_INIT_ERR = "Fragment shader source missing";
    console.error("GLSL:", GL_INIT_ERR);
    return false;
  }
  const compile = (type, src) => {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      GL_INIT_ERR = gl.getShaderInfoLog(sh) || "Shader compile error";
      console.error("GLSL:", GL_INIT_ERR);
      return null;
    }
    return sh;
  };
  const vs = compile(gl.VERTEX_SHADER, GL_VS_SRC), fs = compile(gl.FRAGMENT_SHADER, GL_FS_SRC);
  if (!vs || !fs) return false;
  const prog = gl.createProgram();
  gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    GL_INIT_ERR = gl.getProgramInfoLog(prog) || "Program link error";
    console.error("GL link:", GL_INIT_ERR);
    return false;
  }

  GL_HAS_F32_LINEAR = Boolean(gl.getExtension("OES_texture_float_linear"));
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);

  GL_INIT_ERR = "";
  GL_CTX = gl; GL_PROG = prog; GL_TEX = tex; GL_VAO = gl.createVertexArray();
  GL_TEX_W = 0; GL_TEX_H = 0; GL_TEX_FMT = -1;
  if (!cv.__chromanceCtxWired) {
    cv.__chromanceCtxWired = true;
    cv.addEventListener("webglcontextlost", e => {
      e.preventDefault();
      GL_CTX = null;
      GL_INIT_ERR = t("webgl_lost");
    });
    cv.addEventListener("webglcontextrestored", () => {
      if (initMonitorWebGL()) {
        GL_TEX_DIRTY = true;
        drawMonitor();
      }
    });
  }
  GL_LOCS = {
    u_tex: gl.getUniformLocation(prog, "u_tex"),
    u_inputSpace: gl.getUniformLocation(prog, "u_inputSpace"),
    u_outputSpace: gl.getUniformLocation(prog, "u_outputSpace"),
    u_monMode: gl.getUniformLocation(prog, "u_monMode"),
    u_splitEnable: gl.getUniformLocation(prog, "u_splitEnable"),
    u_fcSplitMode: gl.getUniformLocation(prog, "u_fcSplitMode"),
    u_method: gl.getUniformLocation(prog, "u_method"),
    u_mode: gl.getUniformLocation(prog, "u_mode"),
    u_gamutCompress: gl.getUniformLocation(prog, "u_gamutCompress"),
    u_drtEnable: gl.getUniformLocation(prog, "u_drtEnable"),
    u_kBr: gl.getUniformLocation(prog, "u_kBr"),
    u_strength: gl.getUniformLocation(prog, "u_strength"),
    u_skinProtect: gl.getUniformLocation(prog, "u_skinProtect"),
    u_wipe: gl.getUniformLocation(prog, "u_wipe"),
    u_splitAngle: gl.getUniformLocation(prog, "u_splitAngle"),
  };
  return true;
}

function normAngleDeg(deg) {
  let a = deg % 360;
  if (a < 0) a += 360;
  return a;
}

function formatSplitAngleLabel(deg) {
  const a = Math.round(normAngleDeg(deg));
  if (a === 0 || a === 360) return t("dir_0");
  if (a === 90) return t("dir_90");
  if (a === 45) return t("dir_45");
  if (a === 135) return t("dir_135");
  if (a === 180) return t("dir_180");
  if (a === 270) return t("dir_270");
  return `${a}°`;
}

function formatFpsNumber(fps) {
  if (!fps || fps < 1) return "";
  const r = Math.round(fps);
  return Math.abs(fps - r) < 0.08 ? `${r}` : fps.toFixed(2);
}

function splitLineGeom(mx, my, mw, mh, wipePos, angleDeg) {
  const rad = normAngleDeg(angleDeg) * Math.PI / 180;
  const nx = Math.cos(rad), ny = Math.sin(rad);
  const halfExt = 0.5 * (Math.abs(nx) + Math.abs(ny));
  const thresh = (2 * clamp01(wipePos) - 1) * halfExt;
  const c = thresh + 0.5 * (nx + ny);
  const pts = [];
  const addPt = (u, v) => {
    if (u < -1e-4 || u > 1 + 1e-4 || v < -1e-4 || v > 1 + 1e-4) return;
    const cu = clamp01(u), cv = clamp01(v);
    if (!pts.some(p => Math.hypot(p[0] - cu, p[1] - cv) < 1e-3)) pts.push([cu, cv]);
  };
  if (Math.abs(ny) > 1e-5) { addPt(0, c / ny); addPt(1, (c - nx) / ny); }
  if (Math.abs(nx) > 1e-5) { addPt(c / nx, 0); addPt((c - ny) / nx, 1); }
  let x0, y0, x1, y1;
  if (pts.length >= 2) {
    x0 = mx + pts[0][0] * mw; y0 = my + pts[0][1] * mh;
    x1 = mx + pts[1][0] * mw; y1 = my + pts[1][1] * mh;
  } else {
    x0 = mx + clamp01(wipePos) * mw; y0 = my;
    x1 = x0; y1 = my + mh;
  }
  const hx = 0.5 * (x0 + x1), hy = 0.5 * (y0 + y1);
  const r1x = hx + 0.56 * (x0 - hx), r1y = hy + 0.56 * (y0 - hy);
  const r2x = hx + 0.56 * (x1 - hx), r2y = hy + 0.56 * (y1 - hy);
  return { x0, y0, x1, y1, hx, hy, r1x, r1y, r2x, r2y, nx, ny, halfExt };
}

function pointSegDist(px, py, x0, y0, x1, y1) {
  const dx = x1 - x0, dy = y1 - y0, len2 = dx * dx + dy * dy;
  if (len2 < 1e-6) return Math.hypot(px - x0, py - y0);
  const t = clamp01(((px - x0) * dx + (py - y0) * dy) / len2);
  return Math.hypot(px - (x0 + t * dx), py - (y0 + t * dy));
}

function isUvBefore(u, v, wipePos, angleDeg) {
  const rad = normAngleDeg(angleDeg) * Math.PI / 180;
  const nx = Math.cos(rad), ny = Math.sin(rad);
  const halfExt = 0.5 * (Math.abs(nx) + Math.abs(ny));
  const thresh = (2 * clamp01(wipePos) - 1) * halfExt;
  return ((u - 0.5) * nx + (v - 0.5) * ny - thresh) < 0;
}

function decodeSinglePixelToXyz(r, g, b, space) {
  let lr = r, lg = g, lb = b;
  const srgbE = v => { const s = v < 0 ? -1 : 1, a = Math.abs(v); return s * (a <= 0.040449936 ? a / 12.92 : Math.pow((a + 0.055) / 1.055, 2.4)); };
  const g24E = v => (v < 0 ? -1 : 1) * Math.pow(Math.abs(v), 2.4);
  const diE = v => v <= 0.02740668 ? v / 10.44426855 : Math.pow(2, (v / 0.07329248) - 7.0) - 0.0075;
  const acesE = v => v <= 0.155251141552511 ? (v - 0.0729055341958355) / 10.5402377416545 : Math.pow(2, v * 17.52 - 9.72);
  if (space === 0 || space === 4) { lr = srgbE(r); lg = srgbE(g); lb = srgbE(b); }
  else if (space === 1 || space === 5) { lr = g24E(r); lg = g24E(g); lb = g24E(b); }
  else if (space === 3) {
    lr = diE(r); lg = diE(g); lb = diE(b);
    return [
      0.7006223921*lr + 0.1487748151*lg + 0.1010587198*lb,
      0.2741185109*lr + 0.8736318959*lg - 0.1477504068*lb,
     -0.0989629129*lr - 0.1378953251*lg + 1.3259159887*lb,
    ];
  } else if (space === 6) {
    lr = acesE(r); lg = acesE(g); lb = acesE(b);
    return [
      0.6522375419*lr + 0.1282361360*lg + 0.1699822492*lb,
      0.2676721801*lr + 0.6743399888*lg + 0.0579878311*lb,
     -0.0053818158*lr + 0.0013690602*lg + 1.0930705063*lb,
    ];
  }
  if (space === 4) {
    return [
      0.4865709486*lr + 0.2656676932*lg + 0.1982172852*lb,
      0.2289745641*lr + 0.6917385218*lg + 0.0792869141*lb,
      0.0451133819*lg + 1.0439443689*lb,
    ];
  }
  if (space === 5) {
    return [
      0.6369580483*lr + 0.1446169036*lg + 0.1688809752*lb,
      0.2627002120*lr + 0.6779980715*lg + 0.0593017165*lb,
      0.0280726930*lg + 1.0609850577*lb,
    ];
  }
  return mul3(INIT.matrices.srgb_to_xyz, [lr, lg, lb]);
}

function monitorRect(w, h) {
  const pad = 12;
  const availW = Math.max(80, w - 2 * pad), availH = Math.max(60, h - 2 * pad - 18);
  const aspect = (LIVE_FULL_W > 0 && LIVE_FULL_H > 0) ? (LIVE_FULL_W / LIVE_FULL_H) : (16 / 9);
  let mw = availW, mh = Math.floor(availW / aspect);
  if (mh > availH) { mh = availH; mw = Math.floor(availH * aspect); }
  const mx = Math.floor((w - mw) * 0.5), my = Math.floor((availH - mh) * 0.5) + pad;
  return { mx, my, mw, mh };
}

function drawMonitor() {
  const { ctx, w, h } = prepCanvas("cvMonitor");
  const { mx, my, mw, mh } = monitorRect(w, h);
  const mode = cfg.monMode;

  const hasVideo = LIVE_ACTIVE && LIVE_W > 0 && LIVE_H > 0 && (
    (LIVE_FMT === 2 && Boolean(LIVE_RAW_U32)) ||
    (LIVE_FMT === 1 && Boolean(LIVE_RAW_U16)) ||
    (LIVE_FMT === 0 && Boolean(LIVE_RAW_F32))
  );
  if (!hasVideo || !GL_CTX) {
    ctx.fillStyle = "#0b0e14";
    ctx.fillRect(0, 0, w, h);
    if (hasVideo && !GL_CTX) {
      ctx.fillStyle = "#191016"; ctx.fillRect(mx, my, mw, mh);
      ctx.strokeStyle = "#ff5c66"; ctx.lineWidth = 1.5; ctx.strokeRect(mx, my, mw, mh);
      const cx = mx + mw * 0.5, cy = my + mh * 0.5;
      ctx.fillStyle = "#ff5c66"; ctx.font = "700 14px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(t("webgl_fail"), cx, cy - 10);
      ctx.fillStyle = "#cbd5e1"; ctx.font = "11.5px Menlo, monospace";
      ctx.fillText(GL_INIT_ERR || t("webgl_err_fallback"), cx, cy + 12);
      ctx.textAlign = "left";
      return;
    }
    if (!SHOW_LAB_GRID) {
      // Clean broadcast standby screen: NO stale ghost video & NO unsolicited test grid!
      ctx.fillStyle = "#0f141e";
      ctx.fillRect(mx, my, mw, mh);
      ctx.strokeStyle = "#222b3b"; ctx.lineWidth = 1; ctx.strokeRect(mx, my, mw, mh);
      // Subtle center crosshair badge
      const cx = mx + mw * 0.5, cy = my + mh * 0.5;
      ctx.strokeStyle = "rgba(78,161,255,0.22)"; ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(cx - 26, cy); ctx.lineTo(cx + 26, cy);
      ctx.moveTo(cx, cy - 26); ctx.lineTo(cx, cy + 26);
      ctx.stroke();
      ctx.fillStyle = "#edf2f8"; ctx.font = "600 14px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(t("no_signal_banner"), cx, cy - 12);
      ctx.fillStyle = "#8a99b0"; ctx.font = "12px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.fillText(t("no_signal_hint"), cx, cy + 12);
      ctx.textAlign = "left";
      return;
    }
    const nH = 36, nC = 14, cw = mw / nH, ch = mh / nC;
    const gLab = splitLineGeom(mx, my, mw, mh, cfg.wipe, cfg.splitAngle);
    for (let ih = 0; ih < nH; ih++) {
      const hue = (ih + 0.5) * (360 / nH);
      for (let ic = 0; ic < nC; ic++) {
        const chroma = ((nC - 1 - ic) / (nC - 1)) * cfg.cMax;
        const s = sampleFromOklch(hue, chroma);
        const px = mx + ih * cw, py = my + ic * ch;
        const isBef = cfg.monSplit && isUvBefore((ih + 0.5) / nH, (ic + 0.5) / nC, cfg.wipe, cfg.splitAngle);
        let col = s.hexC;
        if (mode === "orig" || (mode === "comp" && isBef)) col = s.hexO;
        else if (mode === "falsecolor") {
          if (isBef && (cfg.fcSplitMode === 1 || cfg.fcSplitMode === 3)) {
            col = s.hexO;
          } else if (!isBef && cfg.monSplit && cfg.fcSplitMode === 2) {
            col = s.hexC;
          } else if (cfg.fcSplitMode === 1) {
            const dl = deltaLstarRgb(s.lsC - s.lsO, s.xyzO[1]);
            col = `rgb(${dl[0]},${dl[1]},${dl[2]})`;
          } else {
            const isAfter = (cfg.monSplit && !isBef && cfg.fcSplitMode === 0) || (!cfg.monSplit && cfg.fcSplitMode === 0);
            const gVal = isAfter ? Math.max(0.25, Math.min(2.5, (s.lsC * s.nay.g_obj) / Math.max(s.lsO, 1e-5))) : s.nay.g_obj;
            const fc = lumaFalseColorRgb(gVal, s.xyzO[1]);
            col = `rgb(${fc[0]},${fc[1]},${fc[2]})`;
          }
        }
        else if (mode === "oog") {
          const linChk = isBef ? s.linO : s.linC;
          const isIn = inUnitCube(linChk, 1e-4);
          const gv = Math.round(srgbOetf1(isBef ? s.xyzO[1] : s.xyzC[1]) * 180);
          col = isIn ? `rgb(${gv},${gv},${gv})` : "#ff2494";
        }
        ctx.fillStyle = col;
        ctx.fillRect(px, py, Math.ceil(cw)+0.5, Math.ceil(ch)+0.5);
      }
    }
    if (cfg.monSplit && mode !== "orig") {
      ctx.strokeStyle = "#4ea1ff"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(gLab.x0, gLab.y0); ctx.lineTo(gLab.x1, gLab.y1); ctx.stroke();
    }
    ctx.strokeStyle = "#262f40"; ctx.lineWidth = 1; ctx.strokeRect(mx, my, mw, mh);
    ctx.fillStyle = "#7f8da3"; ctx.font = "11px Menlo, monospace";
    ctx.fillText(t("lab_grid_foot"), mx, h - 7);
    return;
  }

  // 1. WebGL2 (ANGLE-Metal) Native 10-bit RGB10A2 / RGBA16F GPU Draw (< 0.3 ms, hardware gl.LINEAR!)
  const tDraw0 = performance.now();
  const glCv = document.getElementById("cvMonitorGL");
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const gw = Math.floor(w * dpr), gh = Math.floor(h * dpr);
  if (glCv.width !== gw || glCv.height !== gh) { glCv.width = gw; glCv.height = gh; }

  const gl = GL_CTX;
  gl.bindTexture(gl.TEXTURE_2D, GL_TEX);
  if (GL_TEX_DIRTY) {
    if (LIVE_FMT === 2 && LIVE_RAW_U32) {
      // 10-bit Broadcast RGB10A2 (2.07 MB -> 2x faster, guaranteed hardware LINEAR!)
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
      if (GL_TEX_W !== LIVE_W || GL_TEX_H !== LIVE_H || GL_TEX_FMT !== 2) {
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB10_A2, LIVE_W, LIVE_H, 0, gl.RGBA, gl.UNSIGNED_INT_2_10_10_10_REV, LIVE_RAW_U32);
        GL_TEX_W = LIVE_W; GL_TEX_H = LIVE_H; GL_TEX_FMT = 2;
      } else {
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, LIVE_W, LIVE_H, gl.RGBA, gl.UNSIGNED_INT_2_10_10_10_REV, LIVE_RAW_U32);
      }
    } else if (LIVE_FMT === 1 && LIVE_RAW_U16) {
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2);
      if (GL_TEX_W !== LIVE_W || GL_TEX_H !== LIVE_H || GL_TEX_FMT !== 1) {
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, LIVE_W, LIVE_H, 0, gl.RGBA, gl.HALF_FLOAT, LIVE_RAW_U16);
        GL_TEX_W = LIVE_W; GL_TEX_H = LIVE_H; GL_TEX_FMT = 1;
      } else {
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, LIVE_W, LIVE_H, gl.RGBA, gl.HALF_FLOAT, LIVE_RAW_U16);
      }
    } else if (LIVE_RAW_F32) {
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      if (GL_TEX_W !== LIVE_W || GL_TEX_H !== LIVE_H || GL_TEX_FMT !== 0) {
        const filt = GL_HAS_F32_LINEAR ? gl.LINEAR : gl.NEAREST;
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB32F, LIVE_W, LIVE_H, 0, gl.RGB, gl.FLOAT, LIVE_RAW_F32);
        GL_TEX_W = LIVE_W; GL_TEX_H = LIVE_H; GL_TEX_FMT = 0;
      } else {
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, LIVE_W, LIVE_H, gl.RGB, gl.FLOAT, LIVE_RAW_F32);
      }
    }
    GL_TEX_DIRTY = false;
  }

  gl.viewport(0, 0, gw, gh);
  gl.clearColor(0.043, 0.055, 0.078, 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT);

  gl.viewport(Math.floor(mx * dpr), Math.floor((h - my - mh) * dpr), Math.floor(mw * dpr), Math.floor(mh * dpr));
  gl.useProgram(GL_PROG);
  gl.bindVertexArray(GL_VAO);
  const monMap = { comp: 0, orig: 1, falsecolor: 2, oog: 3 };
  const modeMap = { object_lstar: 0, luminous_ratio: 1, legacy_linear: 2 };
  const splitOn = cfg.monSplit && mode !== "orig";
  const isFCView = (mode === "falsecolor");
  const effSp = effectiveInputSpaceCode();
  const effOutSp = effectiveOutputSpaceCode();
  const targetSp = effOutSp >= 0 ? effOutSp : effSp;
  const cstActive = (effOutSp >= 0 && effOutSp !== effSp);
  const spShort = ["sRGB", "Rec.709", "Lin", "DWG", "P3", "2020", "ACES"];
  gl.uniform1i(GL_LOCS.u_tex, 0);
  gl.uniform1i(GL_LOCS.u_inputSpace, effSp);
  gl.uniform1i(GL_LOCS.u_outputSpace, effOutSp);
  gl.uniform1i(GL_LOCS.u_monMode, monMap[mode] ?? 0);
  gl.uniform1i(GL_LOCS.u_splitEnable, splitOn ? 1 : 0);
  gl.uniform1i(GL_LOCS.u_fcSplitMode, cfg.fcSplitMode);
  gl.uniform1i(GL_LOCS.u_method, cfg.method === "VAC" ? 1 : 0);
  gl.uniform1i(GL_LOCS.u_mode, modeMap[cfg.mode] ?? 0);
  gl.uniform1i(GL_LOCS.u_gamutCompress, cfg.gamut === "chroma_compress" ? 1 : 0);
  gl.uniform1i(GL_LOCS.u_drtEnable, cfg.drtEnable ? 1 : 0);
  gl.uniform1f(GL_LOCS.u_kBr, kBr(cfg.la));
  gl.uniform1f(GL_LOCS.u_strength, BYPASSED ? 0.0 : cfg.strength);
  gl.uniform1f(GL_LOCS.u_skinProtect, cfg.skinProtect);
  gl.uniform1f(GL_LOCS.u_wipe, cfg.wipe);
  gl.uniform1f(GL_LOCS.u_splitAngle, cfg.splitAngle);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  GPU_DRAW_MS = performance.now() - tDraw0;

  // 2. Transparent Canvas2D HUD Overlay (360-deg divider, handles, orientation-aware labels, legend)
  ctx.clearRect(0, 0, w, h);
  let leftPillW = 0, rightPillW = 0;
  const skinTag = (!BYPASSED && cfg.skinProtect > 0.01) ? ` · Skin ${Math.round(cfg.skinProtect*100)}%` : "";
  const strTag = BYPASSED ? "BYPASS" : `${Math.round(cfg.strength*100)}%`;
  const cstTag = cstActive ? ` · →${spShort[effOutSp] || ""}${cfg.drtEnable ? " DRT" : ""}` : "";
  if (splitOn) {
    const sg = splitLineGeom(mx, my, mw, mh, cfg.wipe, cfg.splitAngle);
    ctx.strokeStyle = "#4ea1ff"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(sg.x0, sg.y0); ctx.lineTo(sg.x1, sg.y1); ctx.stroke();

    // Two rotation ring handles near the endpoints
    [[sg.r1x, sg.r1y], [sg.r2x, sg.r2y]].forEach(([rx, ry]) => {
      ctx.fillStyle = "rgba(8,16,28,0.85)";
      ctx.beginPath(); ctx.arc(rx, ry, 5, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#4ea1ff"; ctx.lineWidth = 1.6; ctx.stroke();
    });
    // Center slide handle
    ctx.fillStyle = "#4ea1ff";
    ctx.beginPath(); ctx.arc(sg.hx, sg.hy, 6.5, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#08101c"; ctx.lineWidth = 1.5; ctx.stroke();
    if (Math.abs(normAngleDeg(cfg.splitAngle)) > 0.5) {
      const angTxt = `${Math.round(normAngleDeg(cfg.splitAngle))}°`;
      ctx.font = "bold 9px Menlo, monospace";
      const aw = Math.ceil(ctx.measureText(angTxt).width) + 8;
      ctx.fillStyle = "rgba(10,13,18,0.86)"; ctx.fillRect(sg.hx + 10, sg.hy - 8, aw, 15);
      ctx.fillStyle = "#4ea1ff"; ctx.fillText(angTxt, sg.hx + 14, sg.hy + 3);
    }

    let befLbl = "ORIGINAL";
    let aftLbl = `HK-COMP ${strTag}${skinTag}${cstTag}`;
    if (mode === "oog" && !isFCView) {
      befLbl = t("before_oog");
      aftLbl = cfg.gamut === "chroma_compress"
        ? `${t("after_oog_gamut")}${cstTag}`
        : `${t("after_oog_prefix")} (${BYPASSED ? "BYPASS" : "HK " + strTag})${cstTag}`;
    } else if (isFCView) {
      if (cfg.fcSplitMode === 0) { befLbl = t("before_gamma"); aftLbl = `${t("after_gamma_prefix")}${strTag}${skinTag})`; }
      else if (cfg.fcSplitMode === 1) { befLbl = "ORIGINAL"; aftLbl = `${t("applied_dl_prefix")}${strTag})`; }
      else if (cfg.fcSplitMode === 2) { befLbl = t("hk_map_label"); aftLbl = `HK-COMP ${strTag}${skinTag}${cstTag}`; }
      else { befLbl = "ORIGINAL"; aftLbl = t("hk_map_label"); }
    }
    ctx.font = "bold 10px Menlo, monospace";
    const ang = normAngleDeg(cfg.splitAngle);
    const befW = Math.ceil(ctx.measureText(befLbl).width) + 14;
    const aftW = Math.ceil(ctx.measureText(aftLbl).width) + 14;
    const drawBadge = (bx, by, bw, txt, fg) => {
      ctx.fillStyle = "rgba(10,13,18,0.84)"; ctx.fillRect(bx, by, bw, 19);
      ctx.fillStyle = fg; ctx.fillText(txt, bx + 7, by + 13);
    };
    const botBadgeY = my + mh - ((isFCView && cfg.showLegend) || mode === "oog" ? 56 : 27);
    if (ang >= 45 && ang < 135) {
      // Top = Before, Bottom = After
      if (cfg.wipe > 0.08) { drawBadge(mx + 8, my + 8, befW, befLbl, "#edf2f8"); leftPillW = befW; }
      if (cfg.wipe < 0.92) { drawBadge(mx + 8, botBadgeY, aftW, aftLbl, BYPASSED ? "#f0b429" : "#4ea1ff"); }
    } else if (ang >= 135 && ang < 225) {
      // Flipped: Right = Before, Left = After
      if (cfg.wipe < 0.92) { drawBadge(mx + 8, my + 8, aftW, aftLbl, BYPASSED ? "#f0b429" : "#4ea1ff"); leftPillW = aftW; }
      if (cfg.wipe > 0.08) { drawBadge(mx + mw - befW - 8, my + 8, befW, befLbl, "#edf2f8"); rightPillW = befW; }
    } else if (ang >= 225 && ang < 315) {
      // Flipped vertical: Top = After, Bottom = Before
      if (cfg.wipe < 0.92) { drawBadge(mx + 8, my + 8, aftW, aftLbl, BYPASSED ? "#f0b429" : "#4ea1ff"); leftPillW = aftW; }
      if (cfg.wipe > 0.08) { drawBadge(mx + 8, botBadgeY, befW, befLbl, "#edf2f8"); }
    } else {
      // Standard: Left = Before, Right = After
      if (cfg.wipe > 0.08) { drawBadge(mx + 8, my + 8, befW, befLbl, "#edf2f8"); leftPillW = befW; }
      if (cfg.wipe < 0.92) { drawBadge(mx + mw - aftW - 8, my + 8, aftW, aftLbl, BYPASSED ? "#f0b429" : "#4ea1ff"); rightPillW = aftW; }
    }
  } else if (isFCView) {
    const fullLbl = cfg.fcSplitMode === 1
      ? `${t("applied_dl_prefix")}${strTag}${skinTag})`
      : (cfg.fcSplitMode === 0
          ? `${t("live_after_prefix")}${strTag}${skinTag})`
          : t("raw_hk_map"));
    ctx.font = "bold 10px Menlo, monospace";
    leftPillW = Math.ceil(ctx.measureText(fullLbl).width) + 14;
    ctx.fillStyle = "rgba(10,13,18,0.84)"; ctx.fillRect(mx + 8, my + 8, leftPillW, 19);
    ctx.fillStyle = BYPASSED ? "#f0b429" : "#4ea1ff"; ctx.fillText(fullLbl, mx + 15, my + 21);
  } else if (mode === "comp" && (BYPASSED || cstActive)) {
    const fullLbl = `HK-COMP ${strTag}${skinTag}${cstTag}`;
    ctx.font = "bold 10px Menlo, monospace";
    rightPillW = Math.ceil(ctx.measureText(fullLbl).width) + 14;
    ctx.fillStyle = "rgba(10,13,18,0.84)"; ctx.fillRect(mx + mw - rightPillW - 8, my + 8, rightPillW, 19);
    ctx.fillStyle = BYPASSED ? "#f0b429" : "#4ea1ff"; ctx.fillText(fullLbl, mx + mw - rightPillW - 1, my + 21);
  }

  const st = LIVE_META && LIVE_META.stats;
  if (isFCView) {
    if (st && typeof st.mean_gamma_after === "number" && mw >= 340) {
      const balPct = LANG === "en" ? `${st.balanced_after_pct.toFixed(0)}%` : `%${st.balanced_after_pct.toFixed(0)}`;
      const sumTxt = `${t("sum_before")} Γ=${st.mean_gamma.toFixed(2)} → ${t("sum_after")} Γ=${st.mean_gamma_after.toFixed(2)} · ΔL*=${st.mean_delta_lstar.toFixed(1)} · ${t("sum_balanced")}=${balPct}`;
      ctx.font = "bold 9.5px Menlo, monospace";
      const swTxt = Math.ceil(ctx.measureText(sumTxt).width) + 14;
      const fitsTop = (mx + 8 + leftPillW + 10 + swTxt + 10 < mx + mw - rightPillW - 8);
      const sy = fitsTop ? (my + 8) : (my + 31);
      const sx2 = Math.floor(mx + (mw - swTxt) * 0.5);
      ctx.fillStyle = "rgba(10,13,18,0.86)"; ctx.fillRect(sx2, sy, swTxt, 19);
      ctx.fillStyle = "#e2eaf5"; ctx.fillText(sumTxt, sx2 + 7, sy + 13);
    }
    if (cfg.showLegend) {
      const lw = Math.min(286, Math.max(190, Math.floor(mw * 0.42)));
      const lx = mx + 8, ly = my + mh - 18;
      ctx.fillStyle = "rgba(10,13,18,0.86)"; ctx.fillRect(lx - 4, ly - 12, lw + 8, 25);
      const segs = (cfg.fcSplitMode === 1) ? [
        { l: "-12+", c: "#fce34d" }, { l: "-5 L*", c: "#d4479b" }, { l: "-1.5", c: "#6a2fd6" },
        { l: "0 L*", c: "#9aa0aa" }, { l: "+2 L*", c: "#1cc4d9" }, { l: "+8 L*", c: "#69f0ff" },
      ] : [
        { l: "<0.98", c: "#2e6ee6" }, { l: t("leg_neutral"), c: "#9aa0aa" },
        { l: "1.05", c: "#f5d22e" }, { l: "1.12", c: "#fa8819" },
        { l: "1.22", c: "#e8242c" }, { l: "1.34+", c: "#e81ec4" },
      ];
      const sw = lw / segs.length;
      segs.forEach((s, idx) => {
        ctx.fillStyle = s.c; ctx.fillRect(lx + idx*sw, ly, sw - 2, 7);
        ctx.fillStyle = "#edf2f8"; ctx.font = "8.5px Menlo, monospace"; ctx.fillText(s.l, lx + idx*sw, ly - 3);
      });
    }
  } else if (mode === "oog") {
    const lx = mx + 8, ly = my + mh - 18, lw = Math.min(276, mw - 20);
    ctx.fillStyle = "rgba(10,13,18,0.86)"; ctx.fillRect(lx - 4, ly - 12, lw + 8, 25);
    const oogSceneRef = (targetSp === 2 || targetSp === 3 || targetSp === 6);
    const segs = oogSceneRef ? [
      { l: t("leg_safe_sdr"), c: "#9aa0aa" },
      { l: "HDR Y > 1.0", c: "#2ed9ff" },
      { l: t("leg_oog"), c: "#ff2494" },
    ] : [
      { l: t("leg_safe_srgb"), c: "#9aa0aa" },
      { l: t("leg_clip99"), c: "#ffb824" },
      { l: t("leg_oog"), c: "#ff2494" },
    ];
    const sw = lw / segs.length;
    segs.forEach((s, idx) => {
      ctx.fillStyle = s.c; ctx.fillRect(lx + idx*sw, ly, sw - 2, 7);
      ctx.fillStyle = "#edf2f8"; ctx.font = "8.5px Menlo, monospace"; ctx.fillText(s.l, lx + idx*sw, ly - 3);
    });
  }

  ctx.strokeStyle = "#262f40"; ctx.lineWidth = 1; ctx.strokeRect(mx, my, mw, mh);
  ctx.fillStyle = "#8a99b0"; ctx.font = "10.5px Menlo, monospace";
  const fmtTag = LIVE_FMT === 2 ? "10-bit" : (LIVE_FMT === 1 ? "RGBA16F" : "RGB32F");
  const isPlaying = (performance.now() - LAST_FRAME_RX_MS) < 1200 && FPS_VAL > 0;
  const tlFpsNum = TIMELINE_FPS >= 1 ? TIMELINE_FPS : (RESOLVE_FPS >= 1 ? RESOLVE_FPS : 0);
  const tlLabel = tlFpsNum >= 1 ? `Timeline ${formatFpsNumber(tlFpsNum)} FPS` : "";
  const rateTxt = isPlaying
    ? (tlLabel ? `${tlLabel} · ${t("live_word")} ${FPS_VAL} FPS` : `${t("live_word")} ${FPS_VAL} FPS`)
    : (tlLabel ? `${tlLabel} · ${t("paused")}` : t("paused"));
  const footFull =
    `Resolve ${LIVE_FULL_W}×${LIVE_FULL_H} · ${rateTxt} · ${LIVE_W}×${LIVE_H} ${fmtTag} · GPU ${GPU_DRAW_MS.toFixed(1)}ms` +
    (st ? ` · ${t("mean_gamma_short")}=${st.mean_gamma.toFixed(3)}` : "");
  const footCompact =
    `${LIVE_FULL_W}×${LIVE_FULL_H} · ${isPlaying ? FPS_VAL + " FPS" : t("paused")} · ${fmtTag} · ${GPU_DRAW_MS.toFixed(1)}ms` +
    (st ? ` · Γ=${st.mean_gamma.toFixed(2)}` : "");
  ctx.fillText(mw < 620 ? footCompact : footFull, mx, h - 6);
}

// ============================================================================
// 2. CIE 1976 (u', v') / CIE 1931 (x, y) Spectral Horseshoe + Video Cloud
// ============================================================================
function cieBounds() {
  return cfg.cieMode === "uv" ? { x0: 0.0, x1: 0.64, y0: 0.0, y1: 0.60 } : { x0: 0.0, x1: 0.76, y0: 0.0, y1: 0.86 };
}
function cieToPx(cx, cy, w, h) {
  const b = cieBounds(), padL = 28, padR = 10, padT = 10, padB = 20;
  return [padL + ((cx - b.x0) / (b.x1 - b.x0)) * (w - padL - padR), h - padB - ((cy - b.y0) / (b.y1 - b.y0)) * (h - padT - padB)];
}
function pxToCie(px, py, w, h) {
  const b = cieBounds(), padL = 28, padR = 10, padT = 10, padB = 20;
  return [b.x0 + ((px - padL) / (w - padL - padR)) * (b.x1 - b.x0), b.y0 + ((h - padB - py) / (h - padT - padB)) * (b.y1 - b.y0)];
}

function buildOffscreenCIE(w, h) {
  const off = document.createElement("canvas");
  off.width = w; off.height = h;
  const ctx = off.getContext("2d");
  ctx.fillStyle = "#0c1017"; ctx.fillRect(0, 0, w, h);

  const poly = cfg.cieMode === "uv" ? INIT.uv : INIT.xy;
  const img = ctx.getImageData(0, 0, w, h), d = img.data;
  const levels = [1.10, 1.20, 1.30, 1.45];

  for (let py = 0; py < h; py++) {
    for (let px = 0; px < w; px++) {
      const [cx, cy] = pxToCie(px, py, w, h);
      if (cx < 0 || cy < 0 || !pointInPoly(cx, cy, poly)) continue;
      let x, y;
      if (cfg.cieMode === "uv") [x, y] = uvToXy(cx, cy); else { x = cx; y = cy; }
      if (y <= 0.002) continue;
      const xyz = xyYToXyz(x, y, cfg.yTarget);
      const lin = mul3(INIT.matrices.xyz_to_srgb, xyz);
      const oog = !inUnitCube(lin);
      let r = srgbOetf1(clamp01(lin[0])) * 255, g = srgbOetf1(clamp01(lin[1])) * 255, bl = srgbOetf1(clamp01(lin[2])) * 255;
      if (oog) { r *= 0.42; g *= 0.42; bl *= 0.42; }
      if (cfg.showContours) {
        const uv = cfg.cieMode === "uv" ? [cx, cy] : xyzToUv(xyz);
        const gObj = nayataniFromUv(uv[0], uv[1]).g_obj;
        for (let lv of levels) {
          if (Math.abs(gObj - lv) < 0.008) { r = r*0.45 + 140; g = g*0.45 + 140; bl = bl*0.45 + 140; break; }
        }
      }
      const idx = (py * w + px) * 4;
      d[idx] = r; d[idx+1] = g; d[idx+2] = bl; d[idx+3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);

  ctx.beginPath();
  poly.forEach((p, i) => { const [px, py] = cieToPx(p[0], p[1], w, h); if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py); });
  ctx.closePath(); ctx.strokeStyle = "rgba(255,255,255,0.55)"; ctx.lineWidth = 1.2; ctx.stroke();

  const gamuts = cfg.cieMode === "uv" ? INIT.gamuts_uv : INIT.gamuts_xy;
  const drawTri = (pts, stroke, dash, label, dyOff = 3) => {
    ctx.save(); ctx.setLineDash(dash); ctx.strokeStyle = stroke; ctx.lineWidth = 1.3;
    ctx.beginPath();
    pts.forEach((p, i) => { const [px, py] = cieToPx(p[0], p[1], w, h); if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py); });
    ctx.closePath(); ctx.stroke(); ctx.restore();
    const [lx, ly] = cieToPx(pts[0][0], pts[0][1], w, h);
    ctx.fillStyle = stroke; ctx.font = "bold 9px Menlo, monospace";
    const tx = Math.max(4, Math.min(w - 30, lx + 3));
    const ty = Math.max(11, Math.min(h - 6, ly + dyOff));
    ctx.fillText(label, tx, ty);
  };
  if (cfg.showWideGamut) {
    drawTri(gamuts.Rec2020, "rgba(78,161,255,0.7)", [4, 3], "2020", -8);
    drawTri(gamuts.P3, "rgba(240,180,41,0.8)", [3, 2], "P3", 2);
  }
  drawTri(gamuts.sRGB, "#ffffff", [], "sRGB", 13);

  const wp = cfg.cieMode === "uv" ? INIT.d65_uv : INIT.d65_xy;
  const [wx, wy] = cieToPx(wp[0], wp[1], w, h);
  ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.moveTo(wx - 4, wy); ctx.lineTo(wx + 4, wy); ctx.moveTo(wx, wy - 4); ctx.lineTo(wx, wy + 4); ctx.stroke();
  return off;
}

function drawCIE() {
  const { ctx, w, h } = prepCanvas("cvCIE");
  if (!offCIE || offCIE.width !== w || offCIE.height !== h) offCIE = buildOffscreenCIE(w, h);
  ctx.drawImage(offCIE, 0, 0);

  if (cfg.showVideoCloud && LIVE_META && LIVE_META.available && LIVE_META.cloud) {
    const pts = cfg.cieMode === "uv" ? LIVE_META.cloud.uv : LIVE_META.cloud.xy;
    const cols = LIVE_META.cloud.rgb8, gs = LIVE_META.cloud.gamma;
    for (let i = 0; i < pts.length; i++) {
      const [px, py] = cieToPx(pts[i][0], pts[i][1], w, h);
      const c = cols[i];
      ctx.fillStyle = gs[i] > 1.20 ? "rgba(255,255,255,0.92)" : `rgba(${c[0]},${c[1]},${c[2]},0.78)`;
      ctx.fillRect(px - 1, py - 1, gs[i] > 1.20 ? 2.4 : 1.8, gs[i] > 1.20 ? 2.4 : 1.8);
    }
  }
  if (cursorSample) {
    const pt = cfg.cieMode === "uv" ? cursorSample.uv : cursorSample.xy;
    const [px, py] = cieToPx(pt[0], pt[1], w, h);
    ctx.beginPath(); ctx.arc(px, py, 5.5, 0, Math.PI * 2);
    ctx.fillStyle = cursorSample.hexO; ctx.fill();
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2; ctx.stroke();
  }
}

// ============================================================================
// 3. 360° Oklab Polar Vectorscope + Live Video Cloud
// ============================================================================
function wheelGeom(w, h) {
  return { cx: w * 0.5, cy: h * 0.5, R: Math.max(36, Math.min(w, h) * 0.43) };
}
function buildOffscreenWheel(w, h) {
  const off = document.createElement("canvas");
  off.width = w; off.height = h;
  const ctx = off.getContext("2d");
  ctx.fillStyle = "#0c1017"; ctx.fillRect(0, 0, w, h);
  const { cx, cy, R } = wheelGeom(w, h);
  const splitX = cx - R + 2 * R * cfg.wipe;
  const img = ctx.getImageData(0, 0, w, h), d = img.data;
  const y0 = Math.max(0, Math.floor(cy - R - 1)), y1 = Math.min(h, Math.ceil(cy + R + 1));
  const x0 = Math.max(0, Math.floor(cx - R - 1)), x1 = Math.min(w, Math.ceil(cx + R + 1));

  for (let py = y0; py < y1; py++) {
    const dy = -(py - cy);
    for (let px = x0; px < x1; px++) {
      const dx = px - cx, dist = Math.hypot(dx, dy);
      if (dist > R) continue;
      const c = (dist / R) * cfg.cMax;
      let xyz = oklabToXyz(0.6, c * (dx / (dist || 1)), c * (dy / (dist || 1)));
      const sc0 = xyz[1] > 1e-15 ? cfg.yTarget / xyz[1] : 0;
      xyz = [xyz[0]*sc0, xyz[1]*sc0, xyz[2]*sc0];
      const isCompSide = (cfg.wheelMode === "comp" || (cfg.wheelMode === "split" && px >= splitX));
      if (isCompSide) {
        const uv = xyzToUv(xyz), nay = nayataniFromUv(uv[0], uv[1]);
        const yc = cfg.mode === "object_lstar" ? lstarToY(yToLstar(xyz[1]) / nay.g_obj)
                 : (cfg.mode === "luminous_ratio" ? xyz[1] / nay.g_lum : xyz[1] / nay.g_obj);
        let effStr = BYPASSED ? 0.0 : cfg.strength;
        if (cfg.skinProtect > 0) effStr *= (1 - cfg.skinProtect * skinWeight(nay.theta, nay.s_uv));
        const sc1 = Math.min(2.5, Math.max(0.05, 1 + effStr * ((xyz[1] > 1e-6 ? yc / xyz[1] : 1) - 1)));
        xyz = [xyz[0]*sc1, xyz[1]*sc1, xyz[2]*sc1];
        if (cfg.gamut === "chroma_compress") xyz = compressSrgbXyz(xyz);
      }
      const lin = mul3(INIT.matrices.xyz_to_srgb, xyz);
      const srgb = [srgbOetf1(clamp01(lin[0])), srgbOetf1(clamp01(lin[1])), srgbOetf1(clamp01(lin[2]))];
      const idx = (py * w + px) * 4;
      d[idx] = srgb[0]*255; d[idx+1] = srgb[1]*255; d[idx+2] = srgb[2]*255; d[idx+3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 1;
  [0.5, 1.0].forEach(f => { ctx.beginPath(); ctx.arc(cx, cy, R*f, 0, Math.PI*2); ctx.stroke(); });
  if (cfg.showOog && STATE_RES && STATE_RES.srgb_boundary_oklab_180) {
    const b = STATE_RES.srgb_boundary_oklab_180;
    ctx.beginPath();
    for (let i = 0; i < b.length; i++) {
      const rad = (i / b.length) * Math.PI * 2, rPx = Math.min(1, b[i] / cfg.cMax) * R;
      const px = cx + Math.cos(rad)*rPx, py = cy - Math.sin(rad)*rPx;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath(); ctx.strokeStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 1.4; ctx.setLineDash([3,3]); ctx.stroke(); ctx.setLineDash([]);
  }
  if (cfg.wheelMode === "split") {
    ctx.strokeStyle = "#4ea1ff"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(splitX, cy - R); ctx.lineTo(splitX, cy + R); ctx.stroke();
  }
  return off;
}

function drawWheel() {
  const { ctx, w, h } = prepCanvas("cvWheel");
  if (!offWheel || offWheel.width !== w || offWheel.height !== h) offWheel = buildOffscreenWheel(w, h);
  ctx.drawImage(offWheel, 0, 0);
  if (cfg.showVideoCloud && LIVE_META && LIVE_META.available && LIVE_META.cloud) {
    const { cx, cy, R } = wheelGeom(w, h);
    const ab = LIVE_META.cloud.ab, gs = LIVE_META.cloud.gamma;
    for (let i = 0; i < ab.length; i++) {
      const px = cx + (ab[i][0] / cfg.cMax) * R, py = cy - (ab[i][1] / cfg.cMax) * R;
      if (Math.hypot(px - cx, py - cy) > R * 1.02) continue;
      ctx.fillStyle = gs[i] > 1.20 ? "rgba(255,255,255,0.92)" : "rgba(10,13,18,0.62)";
      ctx.fillRect(px - 1, py - 1, 2.0, 2.0);
    }
  }
  if (cursorSample) {
    const { cx, cy, R } = wheelGeom(w, h);
    const rad = cursorSample.hO * Math.PI / 180, rPx = Math.min(1, cursorSample.cNom / cfg.cMax) * R;
    const px = cx + Math.cos(rad)*rPx, py = cy - Math.sin(rad)*rPx;
    ctx.beginPath(); ctx.arc(px, py, 5.5, 0, Math.PI * 2);
    ctx.fillStyle = cursorSample.hexO; ctx.fill();
    ctx.strokeStyle = "#4ea1ff"; ctx.lineWidth = 2; ctx.stroke();
  }
}

// ============================================================================
// 4. Live Video Gamma Histogram & Theoretical HK Curves
// ============================================================================
function drawCurves() {
  const { ctx, w, h } = prepCanvas("cvCurves");
  ctx.fillStyle = "#0c1017"; ctx.fillRect(0, 0, w, h);
  const padL = 38, padR = 12, padT = 16, padB = 24;
  const pw = w - padL - padR, ph = h - padT - padB;

  if (cfg.curveMode === "hist") {
    document.getElementById("curveTitle").textContent = "Live Video Γ_obj Histogram";
    if (!LIVE_META || !LIVE_META.available || !LIVE_META.gamma_histogram) {
      ctx.fillStyle = "#7f8da3"; ctx.font = "11px Menlo, monospace"; ctx.textAlign = "center";
      ctx.fillText(t("waiting_video"), w/2, h/2); ctx.textAlign = "left";
      return;
    }
    const hist = LIVE_META.gamma_histogram;
    const counts = hist.counts, n = counts.length;
    const bw = pw / n;
    for (let i = 0; i < n; i++) {
      const gMid = hist.min + ((i + 0.5) / n) * (hist.max - hist.min);
      const fc = lumaFalseColorRgb(gMid, 0.45);
      const bh = counts[i] * ph;
      ctx.fillStyle = `rgb(${fc[0]},${fc[1]},${fc[2]})`;
      ctx.fillRect(padL + i*bw + 1, padT + ph - bh, Math.max(2, bw - 2), bh);
    }
    // Neutral Γ=1.00 line
    const x1 = padL + ((1.0 - hist.min) / (hist.max - hist.min)) * pw;
    ctx.strokeStyle = "rgba(255,255,255,0.55)"; ctx.setLineDash([3,3]);
    ctx.beginPath(); ctx.moveTo(x1, padT); ctx.lineTo(x1, padT + ph); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = "#8a99b0"; ctx.font = "9.5px Menlo, monospace";
    let lastTickX = -999;
    [0.95, 1.00, 1.10, 1.25, 1.40].forEach(g => {
      const gx = padL + ((g - hist.min) / (hist.max - hist.min)) * pw;
      const tx = Math.max(padL, Math.min(w - padR - 24, gx - 10));
      if (tx - lastTickX >= 28) {
        ctx.fillText(g.toFixed(2), tx, h - 7);
        lastTickX = tx;
      }
    });
    return;
  }

  if (cfg.curveMode === "wave") {
    document.getElementById("curveTitle").textContent = t("wave_title");
    const hasRaw = LIVE_ACTIVE && LIVE_W > 0 && LIVE_H > 0 && (
      (LIVE_FMT === 2 && Boolean(LIVE_RAW_U32)) ||
      (LIVE_FMT === 1 && Boolean(LIVE_RAW_U16)) ||
      (LIVE_FMT === 0 && Boolean(LIVE_RAW_F32))
    );
    if (!hasRaw) {
      ctx.fillStyle = "#7f8da3"; ctx.font = "11px Menlo, monospace"; ctx.textAlign = "center";
      ctx.fillText(t("waiting_video"), w/2, h/2); ctx.textAlign = "left";
      return;
    }
    // Horizontal CIE L* reference grid (0, 25, 50, 75, 100)
    ctx.strokeStyle = "rgba(255,255,255,0.08)"; ctx.lineWidth = 1;
    ctx.fillStyle = "#6e7d94"; ctx.font = "9px Menlo, monospace";
    [0, 25, 50, 75, 100].forEach(lv => {
      const y = padT + (1 - lv / 115) * ph;
      ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(w - padR, y); ctx.stroke();
      ctx.fillText(`${lv}`, 8, y + 3);
    });
    const cols = Math.min(120, Math.max(48, Math.floor(pw / 3)));
    const rows = 28;
    const inv10 = 1 / 1023;
    for (let c = 0; c < cols; c++) {
      const gx = Math.min(LIVE_W - 1, Math.floor((c / cols) * LIVE_W));
      const xPx = padL + (c / cols) * pw;
      for (let rIdx = 0; rIdx < rows; rIdx++) {
        const gy = Math.min(LIVE_H - 1, Math.floor(((rIdx + 0.5) / rows) * LIVE_H));
        let rv = 0, gv = 0, bv = 0;
        if (LIVE_FMT === 2 && LIVE_RAW_U32) {
          const pk = LIVE_RAW_U32[gy * LIVE_W + gx];
          rv = (pk & 0x3FF) * inv10; gv = ((pk >>> 10) & 0x3FF) * inv10; bv = ((pk >>> 20) & 0x3FF) * inv10;
        } else if (LIVE_FMT === 1 && LIVE_RAW_U16) {
          const idx = (gy * LIVE_W + gx) * 4;
          rv = f16ToF32(LIVE_RAW_U16[idx]); gv = f16ToF32(LIVE_RAW_U16[idx+1]); bv = f16ToF32(LIVE_RAW_U16[idx+2]);
        } else if (LIVE_RAW_F32) {
          const idx = (gy * LIVE_W + gx) * 3;
          rv = LIVE_RAW_F32[idx]; gv = LIVE_RAW_F32[idx+1]; bv = LIVE_RAW_F32[idx+2];
        }
        const xyz = decodeSinglePixelToXyz(rv, gv, bv, effectiveInputSpaceCode());
        const ls = yToLstar(xyz[1]);
        const uv = xyzToUv(xyz);
        const gObj = xyz[1] > 1e-6 ? nayataniFromUv(uv[0], uv[1]).g_obj : 1.0;
        const lsEq = Math.min(115, ls * gObj);
        const yPhys = padT + (1 - Math.min(115, ls) / 115) * ph;
        const yEq = padT + (1 - lsEq / 115) * ph;
        // Physical L* trace (cool slate/white)
        ctx.fillStyle = "rgba(180,198,220,0.28)";
        ctx.fillRect(xPx, yPhys, 2.2, 1.8);
        // Perceived HK L*_eq lift (warm orange where HK pushes perceived brightness above physical L*)
        if (Math.abs(lsEq - ls) > 1.2) {
          ctx.fillStyle = lsEq > ls ? "rgba(250,140,38,0.48)" : "rgba(56,189,248,0.45)";
          ctx.fillRect(xPx, yEq, 2.2, 1.8);
        }
      }
    }
    ctx.font = "9.5px Menlo, monospace";
    ctx.fillStyle = "#b4c6dc"; ctx.fillText(t("wave_phys"), padL + 4, padT + 10);
    ctx.fillStyle = "#fa8c26"; ctx.fillText(t("wave_perc"), padL + 104, padT + 10);
    return;
  }

  if (cfg.curveMode === "hellwig") {
    document.getElementById("curveTitle").textContent = "Hellwig 2022 vs Nayatani 1997";
    if (!STATE_RES || !STATE_RES.toolchain || !STATE_RES.toolchain.scipy_hellwig_comparison) {
      ctx.fillStyle = "#7f8da3"; ctx.font = "11px Menlo, monospace"; ctx.textAlign = "center";
      ctx.fillText(t("computing_hellwig"), w / 2, h / 2); ctx.textAlign = "left";
      return;
    }
    const hc = STATE_RES.toolchain.scipy_hellwig_comparison;
    const hues = hc.hues_deg;
    const gN = hc.nayatani_gamma_max_c || hc.nayatani_gamma_obj || [];
    const gH = hc.hellwig_gamma_max_c || hc.hellwig_gamma_j || [];
    if (!hues || !gN.length || !gH.length) return;
    const yMin = 0.88, yMax = Math.max(1.55, Math.max(...gN, ...gH) + 0.06);
    const toX = deg => padL + (deg / 360) * pw;
    const toY = v => padT + (1 - (v - yMin) / (yMax - yMin)) * ph;
    const plot = (arr, col) => {
      ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath();
      hues.forEach((deg, i) => { const x = toX(deg), y = toY(arr[i]); if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); });
      ctx.stroke();
    };
    plot(gN, "#4ea1ff"); plot(gH, "#34d378");
    ctx.font = "9.5px Menlo, monospace";
    ctx.fillStyle = "#4ea1ff"; ctx.fillText("— Nayatani", padL + 4, padT + 10);
    ctx.fillStyle = "#34d378"; ctx.fillText(`— Hellwig (r=${hc.pearson_r.toFixed(3)})`, padL + 84, padT + 10);
    return;
  }

  if (cfg.curveMode === "gamma") {
    const hue = cursorSample ? cursorSample.hO : 270;
    document.getElementById("curveTitle").textContent = `Γ vs Chroma (Hue ${hue.toFixed(0)}°)`;
    const yMin = 0.90, yMax = 1.60;
    const toX = c => padL + (c / cfg.cMax) * pw;
    const toY = g => padT + (1 - (g - yMin) / (yMax - yMin)) * ph;
    ctx.strokeStyle = "#4ea1ff"; ctx.lineWidth = 2; ctx.beginPath();
    for (let i = 0; i <= 40; i++) {
      const c = (i / 40) * cfg.cMax, s = sampleFromOklch(hue, c);
      const x = toX(c), y = toY(s.nay.g_obj);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.fillStyle = "#8a99b0"; ctx.font = "9.5px Menlo, monospace";
    ctx.fillText("1.00", 6, toY(1.0) + 3); ctx.fillText("1.40", 6, toY(1.4) + 3);
    return;
  }

  // ycomp vs hue
  document.getElementById("curveTitle").textContent = `Y_comp vs Hue (C=${cfg.cMax.toFixed(2)})`;
  const yMax = Math.max(0.28, cfg.yTarget * 1.25);
  const toX = deg => padL + (deg / 360) * pw;
  const toY = y => padT + (1 - y / yMax) * ph;
  ctx.strokeStyle = "#34d378"; ctx.lineWidth = 2; ctx.beginPath();
  for (let i = 0; i <= 72; i++) {
    const deg = i * 5, s = sampleFromOklch(deg, cfg.cMax);
    const x = toX(deg), y = toY(s.xyzC[1]);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.strokeStyle = "rgba(255,255,255,0.35)"; ctx.setLineDash([3,3]);
  ctx.beginPath(); ctx.moveTo(padL, toY(cfg.yTarget)); ctx.lineTo(w - padR, toY(cfg.yTarget)); ctx.stroke(); ctx.setLineDash([]);
}

// ============================================================================
// Telemetry, Smart Diagnostics & 8-Check Validation Rendering
// ============================================================================
function updateTelemetry(s, opts = {}) {
  cursorSample = s;
  document.getElementById("lblSrc").textContent = s.source;
  document.getElementById("swOrig").style.background = s.hexO;
  document.getElementById("swComp").style.background = s.hexC;
  document.getElementById("swOrigY").textContent = `Y=${s.xyzO[1].toFixed(3)}`;
  document.getElementById("swCompY").textContent = `Y=${s.xyzC[1].toFixed(3)}`;
  document.getElementById("swOrigHex").textContent = s.hexO;
  document.getElementById("swCompHex").textContent = s.hexC;

  document.getElementById("rGammas").textContent = `${s.nay.g_obj.toFixed(4)} / ${s.nay.g_lum.toFixed(3)}`;
  document.getElementById("rLstar").textContent = `${s.lsO.toFixed(1)} → ${s.lsC.toFixed(1)}`;
  document.getElementById("rOklab").textContent = `${s.labO[0].toFixed(3)} · ${s.cO.toFixed(3)} · ${s.hO.toFixed(1)}°`;
  document.getElementById("rUvXy").textContent = `${s.uv[0].toFixed(3)},${s.uv[1].toFixed(3)} / ${s.xy[0].toFixed(3)},${s.xy[1].toFixed(3)}`;
  const linEl = document.getElementById("rLinRgb");
  linEl.textContent = `${s.linO[0].toFixed(3)}, ${s.linO[1].toFixed(3)}, ${s.linO[2].toFixed(3)}`;
  linEl.className = `r-v ${s.inSrgb ? "" : "neg"}`;

  const setB = (id, ok, lbl) => { const e = document.getElementById(id); e.className = `g-badge ${ok ? "in" : "out"}`; e.textContent = ok ? `${lbl} ✓` : `${lbl} OOG`; };
  setB("bSrgb", s.inSrgb, "sRGB"); setB("bP3", s.inP3, "P3"); setB("b2020", s.in2020, "2020");

  drawCIE(); drawWheel();
  // Skip expensive waveform/histogram redraws on pure cursor hover (neither depends on cursor!)
  if (opts.fromParam || (cfg.curveMode !== "wave" && cfg.curveMode !== "hist")) {
    drawCurves();
  }
}

// Keyed DOM Reconciliation for 0ms Lag-Free Smart Diagnostics (ZERO fake WARN when Standby!)
function renderDiagnostics() {
  const panel = document.getElementById("diagPanel");
  const now = performance.now();
  const incoming = [];
  if (LIVE_ACTIVE && LIVE_META && LIVE_META.available && LIVE_META.diagnostics) {
    LIVE_META.diagnostics.forEach((d, idx) => incoming.push({
      key: d.code || `LIVE_${idx}`,
      severity: d.severity, title: d.title, message: d.detail,
      fix: d.fix || null,
    }));
  } else if (SHOW_LAB_GRID && STATE_RES && STATE_RES.warnings) {
    STATE_RES.warnings.forEach((w, idx) => incoming.push({
      key: w.code || `STATE_${idx}`,
      severity: w.severity, title: w.title, message: w.message,
      fix: (w.fixes && w.fixes.length > 0) ? w.fixes[0] : null,
    }));
  } else if (!LIVE_ACTIVE) {
    incoming.push({
      key: "STANDBY_WAIT",
      severity: "INFO", title: t("diag_wait_title"),
      message: t("diag_wait_msg"),
      fix: null,
    });
  } else {
    incoming.push({
      key: "ALL_CLEAN",
      severity: "PASS", title: t("all_clean_title"),
      message: t("all_clean_msg"),
      fix: null,
    });
  }

  // Remove initial placeholder if still present
  const placeholder = panel.querySelector(".diag-placeholder");
  if (placeholder) placeholder.remove();

  const seenKeys = new Set();
  incoming.forEach(it => {
    seenKeys.add(it.key);
    let rec = DIAG_CARDS.get(it.key);
    if (!rec) {
      const el = document.createElement("div");
      el.className = `diag-item ${it.severity}`;
      el.dataset.key = it.key;
      const head = document.createElement("div");
      head.className = "diag-head";
      const tagEl = document.createElement("span");
      tagEl.className = "diag-tag";
      tagEl.textContent = it.severity;
      const titleEl = document.createElement("span");
      titleEl.className = "diag-title";
      titleEl.textContent = it.title;
      head.appendChild(tagEl);
      head.appendChild(titleEl);
      const msgEl = document.createElement("div");
      msgEl.className = "diag-msg";
      msgEl.textContent = it.message;
      el.appendChild(head);
      el.appendChild(msgEl);
      let btnEl = null;
      if (it.fix) {
        const row = document.createElement("div");
        row.className = "fix-row";
        btnEl = document.createElement("button");
        btnEl.className = "fix-btn";
        btnEl.type = "button";
        btnEl.dataset.key = it.key;
        btnEl.textContent = it.fix.label;
        row.appendChild(btnEl);
        el.appendChild(row);
      }
      panel.appendChild(el);
      rec = { el, tagEl, titleEl, msgEl, btnEl, fix: it.fix, lastSeenMs: now, appliedAt: 0 };
      DIAG_CARDS.set(it.key, rec);
    } else {
      // Update text IN-PLACE without touching the button DOM node!
      rec.lastSeenMs = now;
      rec.fix = it.fix;
      rec.el.className = `diag-item ${it.severity}`;
      rec.tagEl.textContent = it.severity;
      rec.titleEl.textContent = it.title;
      rec.msgEl.textContent = it.message;
      if (rec.btnEl && it.fix && (now - rec.appliedAt) > 900) {
        rec.btnEl.classList.remove("applied");
        rec.btnEl.textContent = it.fix.label;
      }
    }
  });

  // Hysteresis (1200ms hold) prevents cards from flickering on/off at thresholds
  for (const [k, rec] of DIAG_CARDS.entries()) {
    if (!seenKeys.has(k)) {
      const holdMs = (rec.appliedAt > 0) ? 450 : 1200;
      if (now - rec.lastSeenMs > holdMs) {
        rec.el.remove();
        DIAG_CARDS.delete(k);
      }
    }
  }
}

function applyQuickFix(fix, btnEl = null) {
  if (!fix) return;
  if (fix.gamut) {
    cfg.gamut = fix.gamut;
    document.getElementById("selGamut").value = fix.gamut;
    document.getElementById("chkGamutSoft").checked = (fix.gamut === "chroma_compress");
  }
  if (fix.mode) {
    cfg.mode = fix.mode;
    document.querySelectorAll("#segMode button").forEach(b => b.classList.toggle("active", b.dataset.v === fix.mode));
  }
  if (fix.input_space) {
    cfg.ofxInputSpace = fix.input_space;
    document.getElementById("selOfxSpace").value = fix.input_space;
  }
  if (fix.output_space) {
    cfg.ofxOutputSpace = fix.output_space;
    const selOut = document.getElementById("selOutputSpace");
    if (selOut) selOut.value = fix.output_space;
  }
  if (typeof fix.drt_enable === "boolean") {
    cfg.drtEnable = fix.drt_enable;
    const btnDrt = document.getElementById("btnMonDrt");
    if (btnDrt) btnDrt.classList.toggle("active", cfg.drtEnable);
  }
  if (typeof fix.strength === "number") {
    BYPASSED = false;
    document.getElementById("btnBypass").classList.remove("bypass-on");
    cfg.strength = fix.strength;
    document.getElementById("slStrength").value = Math.round(fix.strength * 100);
    document.getElementById("valStrength").textContent = `${Math.round(fix.strength * 100)}%`;
  }
  if (typeof fix.skin_protect === "number") {
    cfg.skinProtect = fix.skin_protect;
    document.getElementById("slSkin").value = Math.round(fix.skin_protect * 100);
    document.getElementById("valSkin").textContent = `${Math.round(fix.skin_protect * 100)}%`;
  }
  if (btnEl) {
    btnEl.classList.add("applied");
    btnEl.textContent = t("applied_ok");
  }
  document.querySelectorAll("#presetGrid button").forEach(b => b.classList.remove("active"));
  syncMonModeButtonsUI();
  // 0ms immediate push to DaVinci Resolve + instant GPU monitor update!
  pushBridgeNow();
  invalidateOffscreens();
  drawMonitor();
  refreshCursorTelemetry();
  maybePullAnalytics(true);
  schedulePythonValidation();
}

// ============================================================================
// Ordered Single-Flight RAM SHM Bridge Push (< 16ms) + Full Validation + SSE
// ============================================================================
function buildBridgeQuery() {
  const viewMap = { comp: 0, orig: 1, falsecolor: 2, oog: 3 };
  const effViewMode = cfg.ofxOverlaySync ? (viewMap[cfg.monMode] ?? 0) : 0;
  const mirrorFC = (effViewMode === 2);
  const mirrorSplit = cfg.ofxOverlaySync && cfg.monSplit && (effViewMode !== 1);
  return new URLSearchParams({
    la: cfg.la, y: cfg.yTarget, cmax: cfg.cMax,
    method: cfg.method, mode: cfg.mode, gamut: cfg.gamut,
    strength: cfg.strength, skin: cfg.skinProtect,
    view_mode: effViewMode,
    false_color: mirrorFC ? "1" : "0",
    fc_mode: Math.max(0, Math.min(3, cfg.fcSplitMode)),
    split: mirrorSplit ? "1" : "0",
    split_pos: cfg.wipe,
    split_angle: cfg.splitAngle,
    show_legend: cfg.showLegend ? "1" : "0",
    bypass: BYPASSED ? "1" : "0",
    overlay_sync: cfg.ofxOverlaySync ? "1" : "0",
    input_space: cfg.ofxInputSpace,
    output_space: cfg.ofxOutputSpace,
    drt: cfg.drtEnable ? "1" : "0",
  });
}
function _flushBridgePush() {
  if (PUSH_IN_FLIGHT) {
    PUSH_QUEUED = true;
    return;
  }
  PUSH_IN_FLIGHT = true;
  PUSH_QUEUED = false;
  const tSent = performance.now();
  fetch(`/api/bridge-push?${buildBridgeQuery().toString()}`, { method: "POST", cache: "no-store" })
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (d) {
        if (typeof d.updated_at === "number" && d.updated_at > LAST_PUSHED_BRIDGE_TS) {
          LAST_PUSHED_BRIDGE_TS = d.updated_at;
        }
        if (typeof d.param_seq === "number" && d.param_seq > 0) {
          if (d.param_seq < LAST_PUSHED_SEQ) {
            // Backend restarted / sequence rewound: reset local RTT tracking cleanly
            LAST_PUSHED_SEQ = d.param_seq;
            LAST_APPLIED_SEQ = 0;
            PUSH_SENT_TIMES.clear();
          } else if (d.param_seq > LAST_PUSHED_SEQ) {
            LAST_PUSHED_SEQ = d.param_seq;
          }
          if (LAST_APPLIED_SEQ >= d.param_seq) {
            // SSE heartbeat already delivered this seq before HTTP response resolved: record RTT now!
            const rtt = Math.round(performance.now() - tSent);
            if (rtt >= 0 && rtt < 5000) SYNC_RTT_MS = rtt;
          } else {
            PUSH_SENT_TIMES.set(d.param_seq, tSent);
            if (PUSH_SENT_TIMES.size > 64) {
              const firstKey = PUSH_SENT_TIMES.keys().next().value;
              if (firstKey !== undefined) PUSH_SENT_TIMES.delete(firstKey);
            }
          }
        }
      }
    })
    .catch(() => {})
    .finally(() => {
      PUSH_IN_FLIGHT = false;
      if (PUSH_QUEUED) _flushBridgePush();
    });
}
function pushBridgeNow() {
  if (FAST_PUSH_TIMER) { clearTimeout(FAST_PUSH_TIMER); FAST_PUSH_TIMER = null; }
  _flushBridgePush();
}
function pushBridgeFast() {
  if (FAST_PUSH_TIMER) return;
  FAST_PUSH_TIMER = setTimeout(() => {
    FAST_PUSH_TIMER = null;
    _flushBridgePush();
  }, 24);
}
function scheduleAnalytics(delayMs = 140) {
  if (!LIVE_ACTIVE) return;
  if (ANALYTICS_DEBOUNCE_TIMER) clearTimeout(ANALYTICS_DEBOUNCE_TIMER);
  ANALYTICS_DEBOUNCE_TIMER = setTimeout(() => {
    ANALYTICS_DEBOUNCE_TIMER = null;
    maybePullAnalytics(true);
  }, delayMs);
}
let valTimer = null;
function schedulePythonValidation(skipBridge = false) {
  if (!skipBridge) pushBridgeFast();
  clearTimeout(valTimer);
  valTimer = setTimeout(fetchValidation, 120);
}

function updateValPill() {
  const pVal = document.getElementById("pillVal");
  if (!LIVE_ACTIVE && !SHOW_LAB_GRID) {
    pVal.textContent = "HAZIR";
    pVal.className = "pill accent";
    return;
  }
  if (!STATE_RES) return;
  pVal.textContent = `${STATE_RES.overall === "PASS" ? "OK" : STATE_RES.overall} ${STATE_RES.pass_count}/8`;
  pVal.className = `pill ${STATE_RES.overall.toLowerCase()}`;
}

async function fetchValidation() {
  try {
    const res = await fetch(`/api/state?${buildBridgeQuery().toString()}`);
    if (!res.ok) return;
    STATE_RES = await res.json();
    updateValPill();
    document.getElementById("pillGamma").textContent = `Γ: ${STATE_RES.summary.g_min.toFixed(3)}–${STATE_RES.summary.g_max.toFixed(3)}`;
    document.getElementById("valCycle").textContent = `#${STATE_RES.cycle_id} · ${STATE_RES.elapsed_ms}ms`;
    const ban = document.getElementById("valBanner");
    ban.textContent = `${STATE_RES.overall} · ${STATE_RES.pass_count} pass · ${STATE_RES.warn_count} warn · ${STATE_RES.fail_count} fail`;
    ban.className = `val-banner ${STATE_RES.overall}`;
    const valList = document.getElementById("valList");
    valList.textContent = "";
    const frag = document.createDocumentFragment();
    (STATE_RES.checks || []).forEach(c => {
      const row = document.createElement("div");
      row.className = "chk-row";
      const badge = document.createElement("div");
      const stCls = (c.status === "PASS" || c.status === "WARN" || c.status === "FAIL") ? c.status : "INFO";
      badge.className = `chk-badge ${stCls}`;
      badge.textContent = String(c.status || "");
      const body = document.createElement("div");
      const nameEl = document.createElement("div");
      nameEl.className = "chk-name";
      nameEl.textContent = String(c.name || "");
      const detEl = document.createElement("div");
      detEl.className = "chk-det";
      detEl.textContent = String(c.detail || "");
      body.appendChild(nameEl);
      body.appendChild(detEl);
      row.appendChild(badge);
      row.appendChild(body);
      frag.appendChild(row);
    });
    valList.appendChild(frag);
    if (STATE_RES.toolchain) {
      const tc = STATE_RES.toolchain, v = tc.versions, hc = tc.scipy_hellwig_comparison, sy = tc.sympy;
      document.getElementById("tcVersions").textContent = `np ${v.numpy} · sp ${v.scipy}`;
      document.getElementById("tcCorr").textContent = `${hc.pearson_r.toFixed(4)} / ${hc.spearman_rho.toFixed(4)}`;
      document.getElementById("tcRmse").textContent = `${hc.rmse.toFixed(4)} / ${hc.max_abs_diff.toFixed(4)}`;
      document.getElementById("tcPeakHue").textContent = `${hc.peak_diff_hue_deg.toFixed(0)}°`;
      document.getElementById("tcSymKbr").textContent = `${sy.dk_br_dl_a.toExponential(2)}`;
    }
    renderDiagnostics();
    invalidateOffscreens();
    refreshCursorTelemetry();
  } catch (_) {}
}

function handleHeartbeat(hb) {
  const pill = document.getElementById("pillBridge");
  if (!hb) return;
  if (typeof hb.timeline_fps === "number" && hb.timeline_fps >= 1) TIMELINE_FPS = hb.timeline_fps;
  RESOLVE_FPS = typeof hb.resolve_fps === "number" ? hb.resolve_fps : 0;
  if (typeof hb.applied_bridge_ts === "number" && hb.applied_bridge_ts > LAST_APPLIED_BRIDGE_TS) {
    LAST_APPLIED_BRIDGE_TS = hb.applied_bridge_ts;
  }
  if (typeof hb.applied_bridge_seq === "number" && hb.applied_bridge_seq > 0) {
    if (hb.applied_bridge_seq < LAST_APPLIED_SEQ || hb.applied_bridge_seq > LAST_APPLIED_SEQ) {
      LAST_APPLIED_SEQ = hb.applied_bridge_seq;
      if (LAST_PUSHED_SEQ > 0 && LAST_APPLIED_SEQ >= LAST_PUSHED_SEQ) {
        const sentAt = PUSH_SENT_TIMES.get(LAST_PUSHED_SEQ);
        if (typeof sentAt === "number") {
          const rtt = Math.round(performance.now() - sentAt);
          if (rtt >= 0 && rtt < 5000) SYNC_RTT_MS = rtt;
        }
        for (const k of PUSH_SENT_TIMES.keys()) {
          if (k <= LAST_APPLIED_SEQ) PUSH_SENT_TIMES.delete(k);
        }
      }
    }
  }

  const isConn = Boolean(hb.connected || LIVE_ACTIVE);
  if (isConn && !WAS_RESOLVE_CONNECTED) {
    // First-connect push: immediately mirror the active Chromance panel 1:1 into Resolve!
    WAS_RESOLVE_CONNECTED = true;
    pushBridgeNow();
  } else if (!isConn) {
    WAS_RESOLVE_CONNECTED = false;
  }

  const dims = (hb.width > 0 && hb.height > 0) ? `${hb.width}×${hb.height}` : "";
  if (isConn) {
    const isPlaying = (performance.now() - LAST_FRAME_RX_MS) < 1200 && FPS_VAL > 0;
    const tlNum = TIMELINE_FPS >= 1 ? TIMELINE_FPS : (RESOLVE_FPS >= 1 ? RESOLVE_FPS : 0);
    const fpsStr = isPlaying
      ? (tlNum >= 1 ? ` · TL ${formatFpsNumber(tlNum)} FPS (${FPS_VAL})` : ` · ${FPS_VAL} FPS`)
      : (LIVE_ACTIVE ? (tlNum >= 1 ? ` · TL ${formatFpsNumber(tlNum)} FPS · ${t("paused")}` : ` · ${t("paused")}`) : "");
    const synced = LAST_PUSHED_SEQ > 0
      ? (LAST_APPLIED_SEQ >= LAST_PUSHED_SEQ)
      : (LAST_PUSHED_BRIDGE_TS <= 0 || (LAST_APPLIED_BRIDGE_TS >= LAST_PUSHED_BRIDGE_TS - 0.05));
    const syncTag = synced
      ? (SYNC_RTT_MS !== null ? ` · SYNC ✓ ${SYNC_RTT_MS}ms` : " · SYNC ✓")
      : " · SYNC…";
    pill.textContent = `RESOLVE: ${hb.renderer || "Metal GPU"}${dims ? " · " + dims : ""}${fpsStr}${syncTag}`;
    pill.className = "pill pass";
  } else {
    pill.textContent = t("resolve_waiting");
    pill.className = "pill accent";
  }

  // Automatic OFX version mismatch detector (DOM-safe, zero innerHTML injection)
  const verBan = document.getElementById("verBanner");
  if (verBan) {
    const outdated = hb.connected && hb.plugin_version !== EXPECTED_PLUGIN_VERSION;
    verBan.classList.toggle("show", Boolean(outdated));
    if (outdated) {
      const msgEl = document.getElementById("verBannerMsg");
      if (msgEl) {
        msgEl.textContent =
          `${t("outdated_prefix")}${String(hb.plugin_version || "2.0")}${t("outdated_suffix")}`;
        const codeEl = document.createElement("code");
        codeEl.textContent = INSTALL_OFX_CMD;
        msgEl.appendChild(codeEl);
      }
    }
  }

  // Echo-free reverse sync: ONLY follow Value-Diff verified manual Resolve Inspector edits
  // (tagged by kOfxActionInstanceChanged -> last_host_edit_at).
  const hostEditTs = typeof hb.last_host_edit_at === "number" ? hb.last_host_edit_at : 0;
  if (hb.connected && hostEditTs > 0 && hostEditTs > LAST_HOST_EDIT_TS && hostEditTs > LAST_PUSHED_BRIDGE_TS) {
    LAST_HOST_EDIT_TS = hostEditTs;
    let ch = false;
    if (typeof hb.la === "number" && Math.abs(hb.la - cfg.la) > 0.1) {
      cfg.la = hb.la;
      document.getElementById("slLa").value = cfg.la;
      document.getElementById("valLa").textContent = `${cfg.la.toFixed(1)} cd/m²`;
      document.getElementById("lblKbr").textContent = `K_Br=${kBr(cfg.la).toFixed(3)}`;
      document.querySelectorAll("#laPresets button").forEach(b => b.classList.toggle("active", Math.abs(parseFloat(b.dataset.la) - cfg.la) < 1));
      ch = true;
    }
    if (typeof hb.strength === "number" && Math.abs(hb.strength - cfg.strength) > 0.01) { cfg.strength = hb.strength; document.getElementById("slStrength").value = Math.round(cfg.strength*100); document.getElementById("valStrength").textContent = `${Math.round(cfg.strength*100)}%`; ch = true; }
    if (typeof hb.skin_protect === "number" && Math.abs(hb.skin_protect - cfg.skinProtect) > 0.01) { cfg.skinProtect = hb.skin_protect; document.getElementById("slSkin").value = Math.round(cfg.skinProtect*100); document.getElementById("valSkin").textContent = `${Math.round(cfg.skinProtect*100)}%`; ch = true; }
    if (hb.method && hb.method !== cfg.method) { cfg.method = hb.method; document.querySelectorAll("#segMethod button").forEach(b => b.classList.toggle("active", b.dataset.v === cfg.method)); ch = true; }
    if (hb.mode && hb.mode !== cfg.mode) { cfg.mode = hb.mode; document.querySelectorAll("#segMode button").forEach(b => b.classList.toggle("active", b.dataset.v === cfg.mode)); ch = true; }
    if (typeof hb.gamut_compress === "boolean") {
      const targetG = hb.gamut_compress ? "chroma_compress" : (cfg.gamut === "chroma_compress" ? "flag_only" : cfg.gamut);
      if (targetG !== cfg.gamut) { cfg.gamut = targetG; document.getElementById("selGamut").value = cfg.gamut; document.getElementById("chkGamutSoft").checked = hb.gamut_compress; ch = true; }
    }
    if (typeof hb.bypass === "boolean" && hb.bypass !== BYPASSED) {
      BYPASSED = hb.bypass;
      document.getElementById("btnBypass").classList.toggle("bypass-on", BYPASSED);
      ch = true;
    }
    if (typeof hb.show_legend === "boolean" && hb.show_legend !== cfg.showLegend) {
      cfg.showLegend = hb.show_legend;
      const chkL = document.getElementById("chkShowLegend");
      if (chkL) chkL.checked = cfg.showLegend;
      ch = true;
    }
    if (hb.input_space && cfg.ofxInputSpace !== "host" && hb.input_space !== cfg.ofxInputSpace) {
      cfg.ofxInputSpace = hb.input_space;
      document.getElementById("selOfxSpace").value = cfg.ofxInputSpace;
      ch = true;
    }
    if (hb.output_space && hb.output_space !== cfg.ofxOutputSpace) {
      cfg.ofxOutputSpace = hb.output_space;
      const selOut = document.getElementById("selOutputSpace");
      if (selOut) selOut.value = cfg.ofxOutputSpace;
      ch = true;
    }
    if (typeof hb.drt_enable === "boolean" && hb.drt_enable !== cfg.drtEnable) {
      cfg.drtEnable = hb.drt_enable;
      const btnDrt = document.getElementById("btnMonDrt");
      if (btnDrt) btnDrt.classList.toggle("active", cfg.drtEnable);
      ch = true;
    }
    if (cfg.ofxOverlaySync) {
      const vmNames = ["comp", "orig", "falsecolor", "oog"];
      if (typeof hb.view_mode === "number" && hb.view_mode >= 0 && hb.view_mode <= 3) {
        const wantMode = vmNames[hb.view_mode];
        if (wantMode !== cfg.monMode) {
          cfg.monMode = wantMode;
          ch = true;
        }
      } else if (typeof hb.false_color === "boolean") {
        const wantMode = hb.false_color ? "falsecolor" : (cfg.monMode === "falsecolor" ? "comp" : cfg.monMode);
        if (wantMode !== cfg.monMode) {
          cfg.monMode = wantMode;
          ch = true;
        }
      }
      if (typeof hb.fc_mode === "number" && hb.fc_mode >= 0 && hb.fc_mode <= 3 && hb.fc_mode !== cfg.fcSplitMode) { cfg.fcSplitMode = hb.fc_mode; syncFcModeUI(); ch = true; }
      if (typeof hb.split_enable === "boolean" && hb.split_enable !== cfg.monSplit) { cfg.monSplit = hb.split_enable; ch = true; }
      if (typeof hb.split_pos === "number" && Math.abs(hb.split_pos - cfg.wipe) > 0.005) { cfg.wipe = clamp01(hb.split_pos); document.getElementById("slWipe").value = Math.round(cfg.wipe*100); document.getElementById("valWipe").textContent = `${Math.round(cfg.wipe*100)}%`; ch = true; }
      if (typeof hb.split_angle === "number" && Math.abs(normAngleDeg(hb.split_angle) - normAngleDeg(cfg.splitAngle)) > 0.5) { cfg.splitAngle = normAngleDeg(hb.split_angle); syncSplitAngleUI(); ch = true; }
    }
    if (ch) {
      document.querySelectorAll("#presetGrid button").forEach(b => b.classList.remove("active"));
      syncMonModeButtonsUI();
      invalidateOffscreens();
      drawMonitor();
      refreshCursorTelemetry();
      drawCIE(); drawWheel(); drawCurves();
      if (LIVE_ACTIVE) maybePullAnalytics(true);
      schedulePythonValidation(true);
    }
  }
}

function scheduleMonitorPaint() {
  if (RAF_SCHEDULED) return;
  RAF_SCHEDULED = true;
  requestAnimationFrame(() => {
    RAF_SCHEDULED = false;
    drawMonitor();
  });
}

// Persistent Zero-GC 60+ FPS Binary Video Stream (/api/video-stream)
// Zero per-frame HTTP requests, zero 4MB GC allocations, 2ms kernel mmap wakeup!
async function connectVideoStream() {
  while (true) {
    try {
      const res = await fetch("/api/video-stream", { cache: "no-store" });
      if (!res.ok || !res.body) { await new Promise(r => setTimeout(r, 400)); continue; }
      const reader = res.body.getReader();
      let need = 4, readingLen = true, pos = 0;
      const lenBuf = new Uint8Array(4);
      const lenDv = new DataView(lenBuf.buffer);

      readLoop: while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        let off = 0;
        while (off < value.byteLength) {
          const take = Math.min(need - pos, value.byteLength - off);
          const wBuf = STREAM_BUFS[STREAM_WRITE_IDX];
          if (readingLen) {
            lenBuf.set(value.subarray(off, off + take), pos);
          } else if (pos + take <= wBuf.byteLength) {
            wBuf.set(value.subarray(off, off + take), pos);
          }
          pos += take;
          off += take;
          if (pos === need) {
            if (readingLen) {
              const frameLen = lenDv.getUint32(0, true);
              pos = 0;
              if (frameLen === 0) {
                // Confirmed Resolve offline standby signal -> clear ghost frame & badge cleanly!
                if (LIVE_ACTIVE) {
                  LIVE_ACTIVE = false; LIVE_META = null; FPS_VAL = 0; LIVE_SPACE = 0;
                  document.getElementById("vidRes").textContent = t("no_signal");
                  document.getElementById("monMeta").textContent = t("mon_meta_waiting");
                  syncMonModeButtonsUI();
                  updateValPill();
                  renderDiagnostics(); drawMonitor(); drawCIE(); drawWheel(); drawCurves();
                }
                need = 4; readingLen = true;
              } else if (frameLen >= 32 && frameLen <= STREAM_BUF_BYTES) {
                need = frameLen; readingLen = false;
              } else {
                // Resync stream on unexpected packet size: cancel reader & reconnect cleanly!
                reader.cancel().catch(() => {});
                break readLoop;
              }
            } else {
              // Complete GPU binary packet arrived in back buffer STREAM_BUFS[STREAM_WRITE_IDX]!
              const dv = STREAM_DVS[STREAM_WRITE_IDX];
              const doneBuf = STREAM_BUFS[STREAM_WRITE_IDX].buffer;
              const prevSpace = LIVE_SPACE;
              LIVE_W = dv.getUint32(0, true);
              LIVE_H = dv.getUint32(4, true);
              LIVE_FULL_W = dv.getUint32(8, true);
              LIVE_FULL_H = dv.getUint32(12, true);
              LIVE_SPACE = dv.getInt32(16, true);
              LIVE_FMT = dv.getUint32(20, true);
              const nPix = LIVE_W * LIVE_H;
              if (LIVE_FMT === 2) {
                LIVE_RAW_U32 = new Uint32Array(doneBuf, 32, nPix);
                LIVE_RAW_U16 = null; LIVE_RAW_F32 = null;
              } else if (LIVE_FMT === 1) {
                LIVE_RAW_U16 = new Uint16Array(doneBuf, 32, nPix * 4);
                LIVE_RAW_U32 = null; LIVE_RAW_F32 = null;
              } else {
                LIVE_RAW_F32 = new Float32Array(doneBuf, 32, nPix * 3);
                LIVE_RAW_U32 = null; LIVE_RAW_U16 = null;
              }
              // Flip write index so incoming packets NEVER overwrite the buffer WebGL2 is about to upload!
              STREAM_WRITE_IDX ^= 1;
              const wasOffline = !LIVE_ACTIVE;
              LIVE_ACTIVE = true;
              GL_TEX_DIRTY = true;
              LAST_FRAME_RX_MS = performance.now();
              FPS_COUNT++;
              const now = LAST_FRAME_RX_MS;
              if (now - FPS_LAST_MS >= 1000) {
                FPS_VAL = Math.round((FPS_COUNT * 1000) / (now - FPS_LAST_MS));
                FPS_COUNT = 0; FPS_LAST_MS = now;
              }
              if (wasOffline || LIVE_SPACE !== prevSpace) {
                syncMonModeButtonsUI();
                updateValPill();
              }
              scheduleMonitorPaint();
              maybePullAnalytics(wasOffline);
              pos = 0; need = 4; readingLen = true;
            }
          }
        }
      }
    } catch (_) {}
    await new Promise(r => setTimeout(r, 350));
  }
}

// Decoupled ~8 Hz Analytics Path (CIE Cloud, Oklab Cloud, Histogram, Smart Diagnostics)
async function maybePullAnalytics(force = false) {
  const now = performance.now();
  if (!LIVE_ACTIVE || ANALYTICS_IN_FLIGHT || (!force && now - LAST_ANALYTICS_MS < 125)) return;
  ANALYTICS_IN_FLIGHT = true;
  LAST_ANALYTICS_MS = now;
  try {
    const metaRes = await fetch(
      `/api/live-frame?la=${encodeURIComponent(cfg.la)}&method=${encodeURIComponent(cfg.method)}` +
      `&skin=${encodeURIComponent(cfg.skinProtect)}&strength=${encodeURIComponent(BYPASSED ? 0.0 : cfg.strength)}` +
      `&mode=${encodeURIComponent(cfg.mode)}&gamut=${cfg.gamut === "chroma_compress" ? 1 : 0}` +
      `&input_space=${encodeURIComponent(cfg.ofxInputSpace)}&output_space=${encodeURIComponent(cfg.ofxOutputSpace)}&lang=${encodeURIComponent(LANG)}&nob64=1`
    );
    if (metaRes.ok) {
      const m = await metaRes.json();
      if (m.available) {
        LIVE_META = m;
        document.getElementById("vidRes").textContent = `${m.full_w}×${m.full_h}`;
        const tlNum = TIMELINE_FPS >= 1 ? TIMELINE_FPS : (RESOLVE_FPS >= 1 ? RESOLVE_FPS : 0);
        const tlTxt = tlNum >= 1 ? `Timeline ${formatFpsNumber(tlNum)} FPS · ` : "";
        document.getElementById("monMeta").textContent = ` · ${m.full_w}×${m.full_h} (${m.input_space_name}) · ${tlTxt}${FPS_VAL > 0 ? FPS_VAL + " FPS" : t("paused")}`;
        document.getElementById("kMeanG").textContent = m.stats.mean_gamma.toFixed(3);
        document.getElementById("kPeakG").textContent = m.stats.max_gamma.toFixed(3);
        document.getElementById("kOog").textContent = `${m.stats.srgb_oog_pct.toFixed(1)}%`;
        renderDiagnostics();
        drawMonitor(); drawCIE(); drawWheel(); drawCurves();
      }
    }
  } catch (_) {} finally {
    ANALYTICS_IN_FLIGHT = false;
  }
}

function connectLiveSSE() {
  const es = new EventSource("/api/stream");
  es.addEventListener("tick", ev => {
    try {
      const data = JSON.parse(ev.data);
      if (data.heartbeat) handleHeartbeat(data.heartbeat);
    } catch (_) {}
  });
  es.onerror = () => {
    es.close();
    setTimeout(connectLiveSSE, 1200);
  };
}

function invalidateOffscreens() { offCIE = null; offWheel = null; }

// ============================================================================
// Event Wiring
// ============================================================================
function wireEvents() {
  const bindInspect = (id, handler) => {
    const cv = document.getElementById(id);
    const run = e => {
      const r = cv.getBoundingClientRect();
      handler(e.clientX - r.left, e.clientY - r.top, r.width, r.height, e);
    };
    cv.addEventListener("mousemove", e => { if (!cfg.locked) run(e); });
    cv.addEventListener("mousedown", run);
  };

  // Interactive Monitor: draggable Split A/B handle + live pixel inspection
  const monCv = document.getElementById("cvMonitor");
  const inspectMon = (px, py, w, h) => {
    const { mx, my, mw, mh } = monitorRect(w, h);
    if (px < mx || px > mx + mw || py < my || py > my + mh) return;
    if (LIVE_ACTIVE && LIVE_W > 0 && LIVE_H > 0 && (LIVE_RAW_U32 || LIVE_RAW_U16 || LIVE_RAW_F32)) {
      const gx = Math.max(0, Math.min(LIVE_W - 1, Math.floor(((px - mx) / mw) * LIVE_W)));
      const gy = Math.max(0, Math.min(LIVE_H - 1, Math.floor(((py - my) / mh) * LIVE_H)));
      let r = 0, g = 0, b = 0;
      if (LIVE_FMT === 2 && LIVE_RAW_U32) {
        const p = LIVE_RAW_U32[gy * LIVE_W + gx];
        r = (p & 0x3FF) / 1023.0; g = ((p >>> 10) & 0x3FF) / 1023.0; b = ((p >>> 20) & 0x3FF) / 1023.0;
      } else if (LIVE_FMT === 1 && LIVE_RAW_U16) {
        const idx = (gy * LIVE_W + gx) * 4;
        r = f16ToF32(LIVE_RAW_U16[idx]); g = f16ToF32(LIVE_RAW_U16[idx+1]); b = f16ToF32(LIVE_RAW_U16[idx+2]);
      } else if (LIVE_RAW_F32) {
        const idx = (gy * LIVE_W + gx) * 3;
        r = LIVE_RAW_F32[idx]; g = LIVE_RAW_F32[idx+1]; b = LIVE_RAW_F32[idx+2];
      }
      const xyz = decodeSinglePixelToXyz(r, g, b, effectiveInputSpaceCode());
      updateTelemetry(evaluateXyzSample(xyz, `Video (${gx},${gy})`, null, [r, g, b]));
    } else if (SHOW_LAB_GRID) {
      const hue = ((px - mx) / mw) * 360, chroma = (1 - (py - my) / mh) * cfg.cMax;
      updateTelemetry(sampleFromOklch(hue, chroma, "Referans"));
    }
  };
  monCv.addEventListener("mousedown", e => {
    const r = monCv.getBoundingClientRect();
    const px = e.clientX - r.left, py = e.clientY - r.top;
    const { mx, my, mw, mh } = monitorRect(r.width, r.height);
    if (cfg.monSplit && cfg.monMode !== "orig") {
      const sg = splitLineGeom(mx, my, mw, mh, cfg.wipe, cfg.splitAngle);
      const nearRot = Math.hypot(px - sg.r1x, py - sg.r1y) < 15 || Math.hypot(px - sg.r2x, py - sg.r2y) < 15;
      const distLine = pointSegDist(px, py, sg.x0, sg.y0, sg.x1, sg.y1);
      if (nearRot || (e.altKey && distLine < 24)) {
        WIPE_DRAG_MODE = "rotate";
        ROTATE_PIVOT = { x: sg.hx, y: sg.hy };
        const ux0 = (px - sg.hx) / Math.max(1, mw), uy0 = (py - sg.hy) / Math.max(1, mh);
        const rawInit = normAngleDeg((Math.atan2(uy0, ux0) * 180 / Math.PI) + 90);
        ROTATE_ANGLE_OFFSET = cfg.splitAngle - rawInit;
        monCv.style.cursor = "grabbing";
        return;
      }
      if (distLine < 16 || Math.hypot(px - sg.hx, py - sg.hy) < 18) {
        WIPE_DRAG_MODE = "slide";
        monCv.style.cursor = "grabbing";
        return;
      }
    }
    inspectMon(px, py, r.width, r.height);
  });
  window.addEventListener("mouseup", () => {
    if (WIPE_DRAG_MODE !== null) {
      WIPE_DRAG_MODE = null;
      ROTATE_PIVOT = null;
      monCv.style.cursor = "crosshair";
    }
  });
  monCv.addEventListener("mousemove", e => {
    const r = monCv.getBoundingClientRect();
    const px = e.clientX - r.left, py = e.clientY - r.top;
    const { mx, my, mw, mh } = monitorRect(r.width, r.height);
    if (WIPE_DRAG_MODE === "rotate") {
      const piv = ROTATE_PIVOT || splitLineGeom(mx, my, mw, mh, cfg.wipe, cfg.splitAngle);
      const pvX = piv.x !== undefined ? piv.x : piv.hx;
      const pvY = piv.y !== undefined ? piv.y : piv.hy;
      const ux = (px - pvX) / Math.max(1, mw), uy = (py - pvY) / Math.max(1, mh);
      if (Math.hypot(ux, uy) < 0.015) return;
      let deg = normAngleDeg((Math.atan2(uy, ux) * 180 / Math.PI) + 90 + ROTATE_ANGLE_OFFSET);
      if (e.shiftKey) {
        deg = Math.round(deg / 15) * 15;
      } else {
        // Magnetic snap within +/-3 deg of cardinal & diagonal angles
        const snap = Math.round(deg / 45) * 45;
        if (Math.abs(deg - snap) <= 3.0) deg = snap;
      }
      cfg.splitAngle = normAngleDeg(deg);
      syncSplitAngleUI();
      drawMonitor();
      if (cfg.ofxOverlaySync) pushBridgeFast();
      return;
    }
    if (WIPE_DRAG_MODE === "slide") {
      const u = clamp01((px - mx) / Math.max(1, mw));
      const v = clamp01((py - my) / Math.max(1, mh));
      const rad = normAngleDeg(cfg.splitAngle) * Math.PI / 180;
      const nx = Math.cos(rad), ny = Math.sin(rad);
      const halfExt = Math.max(1e-5, 0.5 * (Math.abs(nx) + Math.abs(ny)));
      const proj = (u - 0.5) * nx + (v - 0.5) * ny;
      cfg.wipe = clamp01(0.5 * (proj / halfExt + 1));
      document.getElementById("slWipe").value = Math.round(cfg.wipe * 100);
      document.getElementById("valWipe").textContent = `${Math.round(cfg.wipe * 100)}%`;
      offWheel = null; drawMonitor(); drawWheel();
      if (cfg.ofxOverlaySync) pushBridgeFast();
      return;
    }
    if (cfg.monSplit && cfg.monMode !== "orig") {
      const sg = splitLineGeom(mx, my, mw, mh, cfg.wipe, cfg.splitAngle);
      const nearRot = Math.hypot(px - sg.r1x, py - sg.r1y) < 14 || Math.hypot(px - sg.r2x, py - sg.r2y) < 14;
      const distLine = pointSegDist(px, py, sg.x0, sg.y0, sg.x1, sg.y1);
      if (nearRot) monCv.style.cursor = "grab";
      else if (distLine < 14 || Math.hypot(px - sg.hx, py - sg.hy) < 16) monCv.style.cursor = "move";
      else monCv.style.cursor = "crosshair";
    } else {
      monCv.style.cursor = "crosshair";
    }
    if (!cfg.locked) inspectMon(px, py, r.width, r.height);
  });
  monCv.addEventListener("wheel", e => {
    if (!e.shiftKey || !cfg.monSplit || cfg.monMode === "orig") return;
    e.preventDefault();
    const step = e.deltaY > 0 ? 15 : -15;
    cfg.splitAngle = normAngleDeg(cfg.splitAngle + step);
    syncSplitAngleUI(); drawMonitor();
    if (cfg.ofxOverlaySync) pushBridgeFast();
  }, { passive: false });

  bindInspect("cvCIE", (px, py, w, h) => {
    const [cx, cy] = pxToCie(px, py, w, h);
    let x, y; if (cfg.cieMode === "uv") [x, y] = uvToXy(cx, cy); else { x = cx; y = cy; }
    if (y <= 0.005 || x < 0 || x + y > 1.05) return;
    updateTelemetry(evaluateXyzSample(xyYToXyz(x, y, cfg.yTarget), cfg.cieMode === "uv" ? "CIE u'v'" : "CIE xy"));
  });

  bindInspect("cvWheel", (px, py, w, h) => {
    const { cx, cy, R } = wheelGeom(w, h);
    const dx = px - cx, dy = -(py - cy), dist = Math.hypot(dx, dy);
    if (dist > R * 1.04) return;
    updateTelemetry(sampleFromOklch((Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360, Math.min(1, dist / R) * cfg.cMax, "Oklab"));
  });

  const clearPresetHighlight = () => {
    document.querySelectorAll("#presetGrid button").forEach(b => b.classList.remove("active"));
  };
  const onParam = (opts = {}) => {
    document.getElementById("valLa").textContent = `${cfg.la.toFixed(1)} cd/m²`;
    document.getElementById("lblKbr").textContent = `K_Br=${kBr(cfg.la).toFixed(3)}`;
    document.getElementById("valY").textContent = cfg.yTarget.toFixed(3);
    document.getElementById("valYMeta").textContent = `L* ${yToLstar(cfg.yTarget).toFixed(1)}`;
    document.getElementById("valCmax").textContent = cfg.cMax.toFixed(3);
    document.getElementById("valStrength").textContent = `${Math.round(cfg.strength*100)}%`;
    document.getElementById("valSkin").textContent = `${Math.round(cfg.skinProtect*100)}%`;
    document.getElementById("valWipe").textContent = `${Math.round(cfg.wipe*100)}%`;
    invalidateOffscreens(); drawMonitor();
    if (LIVE_ACTIVE) scheduleAnalytics(opts.immediateAnalytics ? 20 : 140);
    refreshCursorTelemetry();
    schedulePythonValidation(Boolean(opts.skipBridge));
  };

  document.getElementById("slLa").addEventListener("input", e => {
    cfg.la = parseFloat(e.target.value);
    clearPresetHighlight();
    document.querySelectorAll("#laPresets button").forEach(b => b.classList.toggle("active", Math.abs(parseFloat(b.dataset.la) - cfg.la) < 1));
    onParam();
  });
  document.getElementById("slLa").addEventListener("change", () => pushBridgeNow());
  document.getElementById("slY").addEventListener("input", e => { cfg.yTarget = parseFloat(e.target.value); onParam(); });
  document.getElementById("slCmax").addEventListener("input", e => { cfg.cMax = parseFloat(e.target.value); onParam(); });
  document.getElementById("slStrength").addEventListener("input", e => {
    BYPASSED = false; document.getElementById("btnBypass").classList.remove("bypass-on");
    clearPresetHighlight();
    cfg.strength = parseFloat(e.target.value) / 100;
    document.getElementById("valStrength").textContent = `${e.target.value}%`;
    invalidateOffscreens(); drawMonitor();
    scheduleAnalytics(140);
    refreshCursorTelemetry();
    pushBridgeFast();
  });
  document.getElementById("slStrength").addEventListener("change", () => pushBridgeNow());
  document.getElementById("slSkin").addEventListener("input", e => {
    clearPresetHighlight();
    cfg.skinProtect = parseFloat(e.target.value) / 100;
    document.getElementById("valSkin").textContent = `${e.target.value}%`;
    invalidateOffscreens(); drawMonitor();
    refreshCursorTelemetry();
    scheduleAnalytics(140);
    pushBridgeFast();
  });
  document.getElementById("slSkin").addEventListener("change", () => pushBridgeNow());
  document.getElementById("slWipe").addEventListener("input", e => {
    cfg.wipe = parseFloat(e.target.value) / 100; offWheel = null;
    document.getElementById("valWipe").textContent = `${e.target.value}%`;
    drawMonitor(); drawWheel();
    if (cfg.ofxOverlaySync) pushBridgeFast();
  });
  document.getElementById("slWipe").addEventListener("change", () => { if (cfg.ofxOverlaySync) pushBridgeNow(); });
  document.getElementById("slSplitAngle").addEventListener("input", e => {
    cfg.splitAngle = normAngleDeg(parseFloat(e.target.value));
    syncSplitAngleUI(); drawMonitor();
    if (cfg.ofxOverlaySync) pushBridgeFast();
  });
  document.getElementById("slSplitAngle").addEventListener("change", () => { if (cfg.ofxOverlaySync) pushBridgeNow(); });
  document.getElementById("selGamut").addEventListener("change", e => {
    clearPresetHighlight();
    cfg.gamut = e.target.value;
    document.getElementById("chkGamutSoft").checked = (cfg.gamut === "chroma_compress");
    pushBridgeNow();
    onParam({ skipBridge: true, immediateAnalytics: true });
  });
  document.getElementById("chkGamutSoft").addEventListener("change", e => {
    clearPresetHighlight();
    cfg.gamut = e.target.checked ? "chroma_compress" : "flag_only";
    document.getElementById("selGamut").value = cfg.gamut;
    pushBridgeNow();
    onParam({ skipBridge: true, immediateAnalytics: true });
  });
  document.getElementById("selOfxSpace").addEventListener("change", e => {
    cfg.ofxInputSpace = e.target.value;
    syncMonModeButtonsUI();
    drawMonitor(); drawCurves();
    refreshCursorTelemetry();
    if (LIVE_ACTIVE) maybePullAnalytics(true);
    pushBridgeNow();
  });
  const selOutSp = document.getElementById("selOutputSpace");
  if (selOutSp) {
    selOutSp.addEventListener("change", e => {
      cfg.ofxOutputSpace = e.target.value;
      syncMonModeButtonsUI();
      drawMonitor(); drawCurves();
      refreshCursorTelemetry();
      if (LIVE_ACTIVE) maybePullAnalytics(true);
      pushBridgeNow();
    });
  }

  // Single delegated 0ms pointerdown listener on Smart Diagnostics panel (never lags!)
  document.getElementById("diagPanel").addEventListener("pointerdown", e => {
    const btn = e.target.closest(".fix-btn");
    if (!btn) return;
    e.preventDefault();
    const rec = DIAG_CARDS.get(btn.dataset.key);
    if (rec && rec.fix) {
      rec.appliedAt = performance.now();
      applyQuickFix(rec.fix, btn);
    }
  });

  // Grading vs Lab workspace mode toggle
  document.querySelectorAll("#uiModeSwitch button").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#uiModeSwitch button").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const isLab = btn.dataset.v === "lab";
      document.body.classList.toggle("mode-grading", !isLab);
      document.body.classList.toggle("mode-lab", isLab);
      setTimeout(() => { invalidateOffscreens(); drawMonitor(); drawCIE(); drawWheel(); drawCurves(); }, 30);
    });
  });

  // Bilingual EN / TR live switcher
  document.querySelectorAll("#langSwitch button").forEach(btn => {
    btn.addEventListener("click", () => {
      if (btn.dataset.lang) applyLanguage(btn.dataset.lang);
    });
  });

  // 1-Click Quick Profiles (Grading mode)
  const PRESETS = {
    cinema:   { la: 20.0,  strength: 1.0, skin: 0.25, gamut: "chroma_compress" },
    studio:   { la: 63.66, strength: 1.0, skin: 0.20, gamut: "flag_only" },
    web:      { la: 100.0, strength: 1.0, skin: 0.0,  gamut: "flag_only" },
    portrait: { la: 100.0, strength: 0.85, skin: 0.75, gamut: "chroma_compress" },
  };
  document.querySelectorAll("#presetGrid button").forEach(btn => {
    btn.addEventListener("click", () => {
      const p = PRESETS[btn.dataset.preset];
      if (!p) return;
      document.querySelectorAll("#presetGrid button").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      BYPASSED = false; document.getElementById("btnBypass").classList.remove("bypass-on");
      cfg.la = p.la; cfg.strength = p.strength; cfg.skinProtect = p.skin; cfg.gamut = p.gamut;
      document.getElementById("slLa").value = cfg.la;
      document.getElementById("slStrength").value = Math.round(cfg.strength * 100);
      document.getElementById("slSkin").value = Math.round(cfg.skinProtect * 100);
      document.getElementById("selGamut").value = cfg.gamut;
      document.getElementById("chkGamutSoft").checked = (cfg.gamut === "chroma_compress");
      document.querySelectorAll("#laPresets button").forEach(b => b.classList.toggle("active", Math.abs(parseFloat(b.dataset.la) - cfg.la) < 1));
      pushBridgeNow(); onParam({ skipBridge: true, immediateAnalytics: true });
    });
  });

  // Double-click any slider to reset to factory default!
  document.querySelectorAll("input[type='range'][data-default]").forEach(sl => {
    sl.addEventListener("dblclick", () => {
      sl.value = sl.dataset.default;
      sl.dispatchEvent(new Event("input", { bubbles: true }));
    });
  });

  // Copy OFX install command button
  const btnCopy = document.getElementById("btnCopyInstall");
  if (btnCopy) {
    btnCopy.addEventListener("click", () => {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(INSTALL_OFX_CMD).catch(() => {});
      btnCopy.textContent = t("copied_ok"); btnCopy.classList.add("applied");
      setTimeout(() => { btnCopy.textContent = t("btn_copy_cmd"); btnCopy.classList.remove("applied"); }, 1800);
    });
  }

  // Instant Bypass (B) toggle — preserves Strength slider value 1:1 with Resolve's Bypass HK!
  const toggleBypass = () => {
    BYPASSED = !BYPASSED;
    document.getElementById("btnBypass").classList.toggle("bypass-on", BYPASSED);
    clearPresetHighlight();
    invalidateOffscreens(); drawMonitor();
    if (LIVE_ACTIVE) maybePullAnalytics(true);
    refreshCursorTelemetry();
    pushBridgeNow();
  };
  document.getElementById("btnBypass").addEventListener("click", toggleBypass);

  document.querySelectorAll("#laPresets button").forEach(btn => {
    btn.addEventListener("click", () => {
      clearPresetHighlight();
      document.querySelectorAll("#laPresets button").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      cfg.la = parseFloat(btn.dataset.la);
      document.getElementById("slLa").value = cfg.la;
      onParam();
    });
  });

  const wireSeg = (id, key, afterFn = onParam) => {
    document.querySelectorAll(`#${id} button`).forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(`#${id} button`).forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        cfg[key] = btn.dataset.v;
        afterFn();
      });
    });
  };
  // 1-Click 33^3 .cube 3D LUT Export (native macOS Save dialog inside Chromance.app, Blob in browser)
  const exportCubeLut = async () => {
    const btn = document.getElementById("btnExportLut");
    if (btn) btn.textContent = t("lut_prep");
    try {
      const spNames = ["srgb", "rec709", "linear", "dwg", "p3", "rec2020", "acescct"];
      const sp = cfg.ofxInputSpace === "host"
        ? (LIVE_ACTIVE ? (spNames[LIVE_SPACE] || "srgb") : "host")
        : cfg.ofxInputSpace;
      const q = new URLSearchParams({
        size: "33", la: cfg.la, strength: cfg.strength, skin: cfg.skinProtect,
        method: cfg.method, mode: cfg.mode, gamut: cfg.gamut,
        input_space: sp, output_space: cfg.ofxOutputSpace, drt: cfg.drtEnable ? "1" : "0",
      });
      const res = await fetch(`/api/export-lut?${q.toString()}`);
      if (!res.ok) throw new Error("LUT HTTP " + res.status);
      const text = await res.text();
      const fname = res.headers.get("X-Chromance-Filename") || "Chromance_HK_33x.cube";
      if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.chromance) {
        window.webkit.messageHandlers.chromance.postMessage({ action: "exportLut", filename: fname, content: text });
      } else {
        const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url; a.download = fname;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
      if (btn) { btn.textContent = t("lut_ready"); setTimeout(() => { btn.textContent = "Export .cube"; }, 1800); }
    } catch (_) {
      if (btn) { btn.textContent = t("lut_err"); setTimeout(() => { btn.textContent = "Export .cube"; }, 1800); }
    }
  };
  const btnExportLut = document.getElementById("btnExportLut");
  if (btnExportLut) btnExportLut.addEventListener("click", exportCubeLut);

  // Instant A / B Memory Slots
  const captureRecipe = () => ({
    la: cfg.la, strength: cfg.strength, skinProtect: cfg.skinProtect,
    method: cfg.method, mode: cfg.mode, gamut: cfg.gamut,
    ofxInputSpace: cfg.ofxInputSpace, ofxOutputSpace: cfg.ofxOutputSpace, drtEnable: cfg.drtEnable,
  });
  const applyRecipe = r => {
    if (!r) return;
    clearPresetHighlight();
    BYPASSED = false; document.getElementById("btnBypass").classList.remove("bypass-on");
    cfg.la = r.la; cfg.strength = r.strength; cfg.skinProtect = r.skinProtect;
    cfg.method = r.method; cfg.mode = r.mode; cfg.gamut = r.gamut;
    cfg.ofxInputSpace = r.ofxInputSpace || "host";
    cfg.ofxOutputSpace = r.ofxOutputSpace || "same";
    if (typeof r.drtEnable === "boolean") cfg.drtEnable = r.drtEnable;
    document.getElementById("slLa").value = cfg.la;
    document.getElementById("slStrength").value = Math.round(cfg.strength * 100);
    document.getElementById("slSkin").value = Math.round(cfg.skinProtect * 100);
    document.getElementById("selGamut").value = cfg.gamut;
    document.getElementById("chkGamutSoft").checked = (cfg.gamut === "chroma_compress");
    document.getElementById("selOfxSpace").value = cfg.ofxInputSpace;
    const selOutR = document.getElementById("selOutputSpace");
    if (selOutR) selOutR.value = cfg.ofxOutputSpace;
    const btnDrtR = document.getElementById("btnMonDrt");
    if (btnDrtR) btnDrtR.classList.toggle("active", cfg.drtEnable);
    document.querySelectorAll("#segMethod button").forEach(b => b.classList.toggle("active", b.dataset.v === cfg.method));
    document.querySelectorAll("#segMode button").forEach(b => b.classList.toggle("active", b.dataset.v === cfg.mode));
    document.querySelectorAll("#laPresets button").forEach(b => b.classList.toggle("active", Math.abs(parseFloat(b.dataset.la) - cfg.la) < 1));
    syncMonModeButtonsUI();
    pushBridgeNow(); onParam({ skipBridge: true, immediateAnalytics: true });
  };
  const selectAbSlot = (slot, fromClick = false, clickDetail = 1) => {
    if (fromClick) {
      // macOS double-click interval can exceed 500ms: use DOM e.detail so click #2 never reloads or
      // overwrites PRE_CLICK_RECIPE, letting dblclick cleanly commit the user's pre-click settings.
      if (clickDetail >= 2) return;
      PRE_CLICK_RECIPE = captureRecipe();
    }
    ACTIVE_AB_SLOT = slot;
    document.getElementById("btnSlotA").classList.toggle("active", slot === "A");
    document.getElementById("btnSlotB").classList.toggle("active", slot === "B");
    applyRecipe(AB_SLOTS[slot]);
  };
  const saveActiveAbSlot = (explicitRecipe = null) => {
    const rec = explicitRecipe || captureRecipe();
    AB_SLOTS[ACTIVE_AB_SLOT] = rec;
    if (explicitRecipe) applyRecipe(rec);
    const bSave = document.getElementById("btnSaveSlot");
    const bSlot = document.getElementById(ACTIVE_AB_SLOT === "A" ? "btnSlotA" : "btnSlotB");
    if (bSlot) bSlot.classList.add("filled");
    if (bSave) {
      bSave.textContent = t("slot_saved").replace("{s}", ACTIVE_AB_SLOT);
      bSave.classList.add("saved");
      setTimeout(() => { bSave.textContent = t("btn_save_slot"); bSave.classList.remove("saved"); }, 1400);
    }
  };
  document.getElementById("btnSlotA").addEventListener("click", e => selectAbSlot("A", true, e.detail || 1));
  document.getElementById("btnSlotB").addEventListener("click", e => selectAbSlot("B", true, e.detail || 1));
  document.getElementById("btnSlotA").addEventListener("dblclick", () => {
    ACTIVE_AB_SLOT = "A";
    saveActiveAbSlot(PRE_CLICK_RECIPE || captureRecipe());
    PRE_CLICK_RECIPE = null;
  });
  document.getElementById("btnSlotB").addEventListener("dblclick", () => {
    ACTIVE_AB_SLOT = "B";
    saveActiveAbSlot(PRE_CLICK_RECIPE || captureRecipe());
    PRE_CLICK_RECIPE = null;
  });
  document.getElementById("btnSaveSlot").addEventListener("click", () => saveActiveAbSlot(null));

  wireSeg("segMethod", "method");
  wireSeg("segMode", "mode");

  // 5-Mode Monitor View Bar: Original [1] | Before|After [2] | After (HK) [3] | HK False-Color [4] | OOG Mask [5]
  const selectViewMode = v => {
    if (v === "orig") {
      cfg.monMode = "orig";
      cfg.monSplit = false;
    } else if (v === "split") {
      cfg.monMode = "comp";
      cfg.monSplit = true;
      if (cfg.wipe < 0.04 || cfg.wipe > 0.96) {
        cfg.wipe = 0.50;
        document.getElementById("slWipe").value = 50;
        document.getElementById("valWipe").textContent = "50%";
      }
    } else if (v === "comp") {
      cfg.monMode = "comp";
      cfg.monSplit = false;
    } else if (v === "falsecolor") {
      cfg.monMode = "falsecolor";
    } else if (v === "oog") {
      cfg.monMode = "oog";
    }
    syncMonModeButtonsUI();
    drawMonitor();
    pushBridgeNow();
  };
  document.querySelectorAll("#monModeBtns button").forEach(btn => {
    btn.addEventListener("click", () => selectViewMode(btn.dataset.v));
  });

  const btnMonDrt = document.getElementById("btnMonDrt");
  if (btnMonDrt) {
    btnMonDrt.addEventListener("click", () => {
      cfg.drtEnable = !cfg.drtEnable;
      btnMonDrt.classList.toggle("active", cfg.drtEnable);
      drawMonitor();
      refreshCursorTelemetry();
      pushBridgeNow();
    });
  }
  document.getElementById("btnMonSplit").addEventListener("click", () => {
    cfg.monSplit = !cfg.monSplit;
    if (cfg.monSplit && (cfg.wipe < 0.04 || cfg.wipe > 0.96)) {
      cfg.wipe = 0.50;
      document.getElementById("slWipe").value = 50;
      document.getElementById("valWipe").textContent = "50%";
    }
    syncMonModeButtonsUI();
    drawMonitor();
    pushBridgeNow();
  });
  document.querySelectorAll("#splitDirBtns button[data-ang]").forEach(btn => {
    btn.addEventListener("click", () => {
      cfg.splitAngle = normAngleDeg(parseFloat(btn.dataset.ang));
      syncSplitAngleUI(); drawMonitor();
      if (cfg.ofxOverlaySync) pushBridgeNow();
    });
  });
  const btnFlipSplit = document.getElementById("btnFlipSplit");
  if (btnFlipSplit) {
    btnFlipSplit.addEventListener("click", () => {
      cfg.splitAngle = normAngleDeg(cfg.splitAngle + 180);
      syncSplitAngleUI(); drawMonitor();
      if (cfg.ofxOverlaySync) pushBridgeNow();
    });
  }
  const cycleFcMode = () => {
    cfg.fcSplitMode = (cfg.fcSplitMode + 1) % 4;
    syncFcModeUI();
    drawMonitor();
    if (cfg.ofxOverlaySync) pushBridgeNow();
  };
  document.getElementById("btnFcSplitMode").addEventListener("click", cycleFcMode);
  document.getElementById("btnLabGrid").addEventListener("click", () => {
    SHOW_LAB_GRID = !SHOW_LAB_GRID;
    document.getElementById("btnLabGrid").classList.toggle("active", SHOW_LAB_GRID);
    updateValPill();
    renderDiagnostics();
    drawMonitor();
  });
  wireSeg("cieModeBtns", "cieMode", () => { document.getElementById("cieTitle").textContent = cfg.cieMode === "uv" ? "CIE 1976 (u', v')" : "CIE 1931 (x, y)"; offCIE = null; drawCIE(); });
  wireSeg("wheelBtns", "wheelMode", () => { offWheel = null; drawWheel(); });
  wireSeg("curveBtns", "curveMode", () => drawCurves());

  const chkOverlay = document.getElementById("chkOfxOverlaySync");
  if (chkOverlay) {
    chkOverlay.addEventListener("change", e => {
      cfg.ofxOverlaySync = e.target.checked;
      drawMonitor();
      pushBridgeNow();
    });
  }
  const chkLegend = document.getElementById("chkShowLegend");
  if (chkLegend) {
    chkLegend.addEventListener("change", e => {
      cfg.showLegend = e.target.checked;
      drawMonitor();
      pushBridgeNow();
    });
  }
  document.getElementById("chkVideoCloud").addEventListener("change", e => { cfg.showVideoCloud = e.target.checked; drawCIE(); drawWheel(); });
  document.getElementById("chkContours").addEventListener("change", e => { cfg.showContours = e.target.checked; offCIE = null; drawCIE(); });
  document.getElementById("chkWideGamut").addEventListener("change", e => { cfg.showWideGamut = e.target.checked; offCIE = null; drawCIE(); });
  document.getElementById("chkOog").addEventListener("change", e => { cfg.showOog = e.target.checked; invalidateOffscreens(); drawCIE(); drawWheel(); });

  document.getElementById("btnFloat").addEventListener("click", () => {
    cfg.floating = !cfg.floating;
    document.getElementById("btnFloat").classList.toggle("active", cfg.floating);
    if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.chromance) {
      window.webkit.messageHandlers.chromance.postMessage({ action: "setFloating", value: cfg.floating });
    }
  });
  document.getElementById("btnLock").addEventListener("click", toggleLock);
  const toggleHelpModal = (forceState = null) => {
    const m = document.getElementById("shortcutModal");
    if (!m) return;
    const next = (forceState === null) ? !m.classList.contains("show") : Boolean(forceState);
    m.classList.toggle("show", next);
    m.setAttribute("aria-hidden", next ? "false" : "true");
  };
  const btnHelp = document.getElementById("btnHelp");
  if (btnHelp) btnHelp.addEventListener("click", () => toggleHelpModal());
  const btnCloseHelp = document.getElementById("btnCloseHelp");
  if (btnCloseHelp) btnCloseHelp.addEventListener("click", () => toggleHelpModal(false));
  const scModal = document.getElementById("shortcutModal");
  if (scModal) scModal.addEventListener("click", e => { if (e.target === scModal) toggleHelpModal(false); });

  const doResetAll = () => {
    BYPASSED = false; document.getElementById("btnBypass").classList.remove("bypass-on");
    cfg.la = 100; cfg.yTarget = 0.18; cfg.cMax = 0.18; cfg.method = "VCC"; cfg.mode = "object_lstar";
    cfg.gamut = "flag_only"; cfg.wipe = 0.50; cfg.splitAngle = 0.0; cfg.fcSplitMode = 0;
    cfg.strength = 1.0; cfg.skinProtect = 0.0;
    cfg.monMode = "comp"; cfg.monSplit = true; cfg.ofxOverlaySync = true; cfg.showLegend = true;
    cfg.ofxInputSpace = "host"; cfg.ofxOutputSpace = "same"; cfg.drtEnable = true; cfg.locked = false;
    document.getElementById("slLa").value = 100; document.getElementById("slY").value = 0.18;
    document.getElementById("slCmax").value = 0.18; document.getElementById("slWipe").value = 50;
    document.getElementById("slStrength").value = 100; document.getElementById("slSkin").value = 0;
    document.getElementById("selGamut").value = "flag_only"; document.getElementById("chkGamutSoft").checked = false;
    document.getElementById("selOfxSpace").value = "host";
    const selOut0 = document.getElementById("selOutputSpace");
    if (selOut0) selOut0.value = "same";
    const btnDrt0 = document.getElementById("btnMonDrt");
    if (btnDrt0) btnDrt0.classList.add("active");
    const chkOv = document.getElementById("chkOfxOverlaySync");
    if (chkOv) chkOv.checked = true;
    const chkLg = document.getElementById("chkShowLegend");
    if (chkLg) chkLg.checked = true;
    syncMonModeButtonsUI();
    document.querySelectorAll("#segMethod button").forEach(b => b.classList.toggle("active", b.dataset.v === "VCC"));
    document.querySelectorAll("#segMode button").forEach(b => b.classList.toggle("active", b.dataset.v === "object_lstar"));
    document.querySelectorAll("#laPresets button").forEach(b => b.classList.toggle("active", b.dataset.la === "100"));
    document.querySelectorAll("#presetGrid button").forEach(b => b.classList.toggle("active", b.dataset.preset === "web"));
    syncSplitAngleUI(); syncFcModeUI(); updateLockUI(); pushBridgeNow(); onParam({ skipBridge: true, immediateAnalytics: true });
  };
  document.getElementById("btnReset").addEventListener("click", doResetAll);

  window.addEventListener("keydown", e => {
    if (e.metaKey || e.ctrlKey) return;
    const modalEl = document.getElementById("shortcutModal");
    const modalOpen = Boolean(modalEl && modalEl.classList.contains("show"));
    const k = e.key;
    if (modalOpen) {
      if (e.code === "Escape" || k === "?" || k === "h" || k === "H") {
        e.preventDefault();
        toggleHelpModal(false);
      }
      return;
    }
    if (e.altKey) {
      if (e.code === "Digit1") { e.preventDefault(); selectAbSlot("A"); }
      else if (e.code === "Digit2") { e.preventDefault(); selectAbSlot("B"); }
      return;
    }
    const tgt = e.target;
    const isTextInput = tgt && (
      tgt.tagName === "SELECT" || tgt.tagName === "TEXTAREA" ||
      (tgt.tagName === "INPUT" && !["range", "checkbox", "button"].includes(tgt.type))
    );
    if (isTextInput) return;

    if (k === "?" || k === "h" || k === "H") { e.preventDefault(); toggleHelpModal(); return; }
    if (e.code === "Escape") {
      if (cfg.locked) toggleLock();
      return;
    }
    if (e.code === "Space") { e.preventDefault(); toggleLock(); }
    else if (k === "1") { e.preventDefault(); selectViewMode("orig"); }
    else if (k === "2") { e.preventDefault(); selectViewMode("split"); }
    else if (k === "3") { e.preventDefault(); selectViewMode("comp"); }
    else if (k === "4") { e.preventDefault(); selectViewMode("falsecolor"); }
    else if (k === "5") { e.preventDefault(); selectViewMode("oog"); }
    else if (k === "b" || k === "B") { e.preventDefault(); toggleBypass(); }
    else if (k === "e" || k === "E") { e.preventDefault(); exportCubeLut(); }
    else if (k === "o" || k === "O") {
      e.preventDefault();
      cfg.ofxOverlaySync = !cfg.ofxOverlaySync;
      const chkOv = document.getElementById("chkOfxOverlaySync");
      if (chkOv) chkOv.checked = cfg.ofxOverlaySync;
      drawMonitor(); pushBridgeNow();
    }
    else if (e.shiftKey && (k === "f" || k === "F")) {
      e.preventDefault();
      if (cfg.monMode !== "falsecolor") {
        PRE_FC_SPLIT = cfg.monSplit;
        selectViewMode("falsecolor");
      }
      cycleFcMode();
    }
    else if (k === "f" || k === "F") {
      e.preventDefault();
      if (cfg.monMode === "falsecolor") {
        selectViewMode(PRE_FC_SPLIT ? "split" : "comp");
      } else {
        PRE_FC_SPLIT = cfg.monSplit;
        selectViewMode("falsecolor");
      }
    }
    else if (k === "s" || k === "S") {
      e.preventDefault();
      if (cfg.monMode === "orig" || cfg.monMode === "comp") {
        selectViewMode((cfg.monMode === "comp" && cfg.monSplit) ? "comp" : "split");
      } else {
        cfg.monSplit = !cfg.monSplit;
        if (cfg.monSplit && (cfg.wipe < 0.04 || cfg.wipe > 0.96)) {
          cfg.wipe = 0.50;
          document.getElementById("slWipe").value = 50;
          document.getElementById("valWipe").textContent = "50%";
        }
        syncMonModeButtonsUI();
        drawMonitor();
        pushBridgeNow();
      }
    }
    else if (k === "w" || k === "W") {
      e.preventDefault();
      const presets = [0, 90, 45, 135];
      const cur = Math.round(normAngleDeg(cfg.splitAngle));
      const idx = presets.indexOf(cur);
      cfg.splitAngle = presets[(idx + 1) % presets.length];
      if (!cfg.monSplit) { cfg.monSplit = true; if (cfg.monMode === "orig") cfg.monMode = "comp"; syncMonModeButtonsUI(); }
      syncSplitAngleUI(); drawMonitor();
      if (cfg.ofxOverlaySync) pushBridgeNow();
    }
    else if (k === "x" || k === "X") {
      e.preventDefault();
      cfg.splitAngle = normAngleDeg(cfg.splitAngle + 180);
      syncSplitAngleUI(); drawMonitor();
      if (cfg.ofxOverlaySync) pushBridgeNow();
    }
    else if (k === "[" || k === "]") {
      e.preventDefault();
      cfg.splitAngle = normAngleDeg(cfg.splitAngle + (k === "]" ? 15 : -15));
      if (!cfg.monSplit) { cfg.monSplit = true; if (cfg.monMode === "orig") cfg.monMode = "comp"; syncMonModeButtonsUI(); }
      syncSplitAngleUI(); drawMonitor();
      if (cfg.ofxOverlaySync) pushBridgeFast();
    }
    else if (k === "0") {
      e.preventDefault();
      cfg.wipe = 0.5;
      document.getElementById("slWipe").value = 50;
      document.getElementById("valWipe").textContent = "50%";
      offWheel = null; drawMonitor(); drawWheel();
      if (cfg.ofxOverlaySync) pushBridgeNow();
    }
    else if ((k === "ArrowLeft" || k === "ArrowRight") && !(tgt && tgt.tagName === "INPUT" && tgt.type === "range")) {
      e.preventDefault();
      const step = e.shiftKey ? 0.01 : 0.05;
      cfg.wipe = clamp01(cfg.wipe + (k === "ArrowRight" ? step : -step));
      document.getElementById("slWipe").value = Math.round(cfg.wipe * 100);
      document.getElementById("valWipe").textContent = `${Math.round(cfg.wipe * 100)}%`;
      offWheel = null; drawMonitor(); drawWheel();
      if (cfg.ofxOverlaySync) pushBridgeFast();
    }
    else if ((k === "ArrowUp" || k === "ArrowDown") && !(tgt && tgt.tagName === "INPUT" && tgt.type === "range")) {
      e.preventDefault();
      const step = e.shiftKey ? 0.01 : 0.05;
      BYPASSED = false; document.getElementById("btnBypass").classList.remove("bypass-on");
      clearPresetHighlight();
      cfg.strength = Math.max(0, Math.min(2.0, +(cfg.strength + (k === "ArrowUp" ? step : -step)).toFixed(2)));
      document.getElementById("slStrength").value = Math.round(cfg.strength * 100);
      document.getElementById("valStrength").textContent = `${Math.round(cfg.strength * 100)}%`;
      invalidateOffscreens(); drawMonitor(); drawWheel(); drawCurves();
      refreshCursorTelemetry();
      scheduleAnalytics(140);
      pushBridgeFast();
    }
    else if (k === "g" || k === "G") {
      e.preventDefault();
      clearPresetHighlight();
      const next = (cfg.gamut === "chroma_compress") ? "flag_only" : "chroma_compress";
      cfg.gamut = next;
      document.getElementById("selGamut").value = next;
      document.getElementById("chkGamutSoft").checked = (next === "chroma_compress");
      pushBridgeNow(); onParam({ skipBridge: true, immediateAnalytics: true });
    }
    else if (k === "k" || k === "K") {
      e.preventDefault();
      clearPresetHighlight();
      const steps = [0, 0.5, 0.75, 1.0];
      const next = steps.find(v => v > cfg.skinProtect + 0.02) ?? 0;
      cfg.skinProtect = next;
      document.getElementById("slSkin").value = Math.round(next * 100);
      document.getElementById("valSkin").textContent = `${Math.round(next * 100)}%`;
      invalidateOffscreens(); drawMonitor();
      refreshCursorTelemetry();
      if (LIVE_ACTIVE) maybePullAnalytics(true);
      pushBridgeNow();
    }
    else if (k === "l" || k === "L") {
      e.preventDefault();
      const isLab = !document.body.classList.contains("mode-lab");
      document.body.classList.toggle("mode-grading", !isLab);
      document.body.classList.toggle("mode-lab", isLab);
      document.querySelectorAll("#uiModeSwitch button").forEach(b => b.classList.toggle("active", b.dataset.v === (isLab ? "lab" : "grading")));
      setTimeout(() => { invalidateOffscreens(); drawMonitor(); drawCIE(); drawWheel(); drawCurves(); }, 30);
    }
    else if (k === "r" || k === "R") {
      e.preventDefault();
      doResetAll();
    }
  });
  window.addEventListener("resize", () => { invalidateOffscreens(); drawMonitor(); drawCIE(); drawWheel(); drawCurves(); });
}

function syncMonModeButtonsUI() {
  const activeKey = (cfg.monMode === "comp" && cfg.monSplit) ? "split" : cfg.monMode;
  document.querySelectorAll("#monModeBtns button").forEach(b => {
    b.classList.toggle("active", b.dataset.v === activeKey);
  });
  const btnSp = document.getElementById("btnMonSplit");
  if (btnSp) {
    const showContextualSplit = (cfg.monMode === "falsecolor" || cfg.monMode === "oog");
    btnSp.style.display = showContextualSplit ? "" : "none";
    btnSp.classList.toggle("active", cfg.monSplit);
  }
  const splitOn = cfg.monSplit && cfg.monMode !== "orig";
  const dirStrip = document.getElementById("splitDirBtns");
  if (dirStrip) dirStrip.style.display = splitOn ? "flex" : "none";
  const fcToggleBtn = document.getElementById("btnFcSplitMode");
  if (fcToggleBtn) fcToggleBtn.style.display = (cfg.monMode === "falsecolor") ? "" : "none";
  const effSp = effectiveInputSpaceCode();
  const effOutSp = effectiveOutputSpaceCode();
  const drtBtn = document.getElementById("btnMonDrt");
  if (drtBtn) drtBtn.style.display = (effSp >= 2 || (effOutSp >= 0 && effOutSp !== effSp)) ? "" : "none";
}

function syncSplitAngleUI() {
  const a = normAngleDeg(cfg.splitAngle);
  const sl = document.getElementById("slSplitAngle");
  if (sl) sl.value = Math.round(a);
  const lbl = document.getElementById("valSplitAngle");
  if (lbl) lbl.textContent = formatSplitAngleLabel(a);
  document.querySelectorAll("#splitDirBtns button[data-ang]").forEach(b => {
    const ba = parseFloat(b.dataset.ang);
    b.classList.toggle("active", Math.abs(Math.round(a) - ba) <= 1);
  });
}

function syncFcModeUI() {
  const labels = t("fc_labels");
  const b = document.getElementById("btnFcSplitMode");
  if (!b) return;
  b.textContent = labels[cfg.fcSplitMode] || labels[0];
  b.classList.toggle("active", cfg.fcSplitMode !== 0);
}

function toggleLock() { cfg.locked = !cfg.locked; updateLockUI(); }
function updateLockUI() {
  const b = document.getElementById("btnLock");
  b.textContent = cfg.locked ? t("btn_locked") : t("btn_lock");
  b.classList.toggle("active", cfg.locked);
}
window.__chromanceSetFloatUI = v => {
  cfg.floating = Boolean(v);
  document.getElementById("btnFloat").classList.toggle("active", cfg.floating);
};

function applySessionSettings(s) {
  if (!s) return;
  if (typeof s.la === "number") cfg.la = s.la;
  if (typeof s.y_target === "number") cfg.yTarget = s.y_target;
  if (typeof s.chroma_max === "number") cfg.cMax = s.chroma_max;
  if (s.method) cfg.method = s.method;
  if (s.mode) cfg.mode = s.mode;
  if (s.gamut) cfg.gamut = s.gamut;
  if (typeof s.strength === "number") cfg.strength = s.strength;
  if (typeof s.skin_protect === "number") cfg.skinProtect = s.skin_protect;
  if (typeof s.view_mode === "number") {
    const vmNames = ["comp", "orig", "falsecolor", "oog"];
    cfg.monMode = vmNames[Math.max(0, Math.min(3, Math.round(s.view_mode)))];
  } else if (typeof s.false_color === "boolean") {
    cfg.monMode = s.false_color ? "falsecolor" : "comp";
  }
  if (typeof s.fc_mode === "number") cfg.fcSplitMode = Math.max(0, Math.min(3, Math.round(s.fc_mode)));
  if (typeof s.split_enable === "boolean") cfg.monSplit = s.split_enable;
  if (typeof s.split_pos === "number") cfg.wipe = s.split_pos;
  if (typeof s.split_angle === "number") cfg.splitAngle = normAngleDeg(s.split_angle);
  if (typeof s.show_legend === "boolean") cfg.showLegend = s.show_legend;
  if (typeof s.overlay_sync === "boolean") cfg.ofxOverlaySync = s.overlay_sync;
  if (typeof s.bypass === "boolean") {
    BYPASSED = s.bypass;
    document.getElementById("btnBypass").classList.toggle("bypass-on", BYPASSED);
  }
  if (s.input_space) cfg.ofxInputSpace = s.input_space;
  if (s.output_space) cfg.ofxOutputSpace = s.output_space;
  if (typeof s.drt_enable === "boolean") cfg.drtEnable = s.drt_enable;

  document.getElementById("slLa").value = cfg.la;
  document.getElementById("valLa").textContent = `${cfg.la.toFixed(1)} cd/m²`;
  document.getElementById("lblKbr").textContent = `K_Br=${kBr(cfg.la).toFixed(3)}`;
  document.getElementById("slY").value = cfg.yTarget;
  document.getElementById("valY").textContent = cfg.yTarget.toFixed(3);
  const yMetaEl = document.getElementById("valYMeta");
  if (yMetaEl) yMetaEl.textContent = `L* ${yToLstar(cfg.yTarget).toFixed(1)}`;
  document.getElementById("slCmax").value = cfg.cMax;
  document.getElementById("valCmax").textContent = cfg.cMax.toFixed(3);
  document.getElementById("slStrength").value = Math.round(cfg.strength * 100);
  document.getElementById("valStrength").textContent = `${Math.round(cfg.strength * 100)}%`;
  document.getElementById("slSkin").value = Math.round(cfg.skinProtect * 100);
  document.getElementById("valSkin").textContent = `${Math.round(cfg.skinProtect * 100)}%`;
  document.getElementById("slWipe").value = Math.round(cfg.wipe * 100);
  document.getElementById("valWipe").textContent = `${Math.round(cfg.wipe * 100)}%`;
  document.getElementById("selGamut").value = cfg.gamut;
  document.getElementById("chkGamutSoft").checked = (cfg.gamut === "chroma_compress");
  document.getElementById("selOfxSpace").value = cfg.ofxInputSpace;
  const selOutS = document.getElementById("selOutputSpace");
  if (selOutS) selOutS.value = cfg.ofxOutputSpace;
  const btnDrtS = document.getElementById("btnMonDrt");
  if (btnDrtS) btnDrtS.classList.toggle("active", cfg.drtEnable);
  const chkOvS = document.getElementById("chkOfxOverlaySync");
  if (chkOvS) chkOvS.checked = cfg.ofxOverlaySync;
  document.querySelectorAll("#presetGrid button").forEach(b => b.classList.remove("active"));
  syncMonModeButtonsUI();
  document.querySelectorAll("#segMethod button").forEach(b => b.classList.toggle("active", b.dataset.v === cfg.method));
  document.querySelectorAll("#segMode button").forEach(b => b.classList.toggle("active", b.dataset.v === cfg.mode));
  document.querySelectorAll("#laPresets button").forEach(b => b.classList.toggle("active", Math.abs(parseFloat(b.dataset.la) - cfg.la) < 1));
  const chkLgS = document.getElementById("chkShowLegend");
  if (chkLgS) chkLgS.checked = cfg.showLegend;
  syncSplitAngleUI();
  syncFcModeUI();
}

window.__chromanceRestoreLatestBackup = async () => {
  try {
    const res = await fetch("/api/session/backups");
    const data = await res.json();
    if (data.backups && data.backups.length > 0) {
      applySessionSettings(data.backups[0].settings);
      pushBridgeNow(); invalidateOffscreens(); drawMonitor(); schedulePythonValidation(true);
      return data.backups[0].name;
    }
  } catch (_) {}
  return "";
};

async function boot() {
  const res = await fetch("/api/init");
  INIT = await res.json();
  initMonitorWebGL();
  wireEvents();
  applyLanguage(LANG, { persist: false, refresh: false });
  syncMonModeButtonsUI();
  // Restore saved session ONLY if user chose Save & Backup on previous exit; otherwise start clean!
  try {
    const sRes = await fetch("/api/session/load");
    const sData = await sRes.json();
    if (sData.saved && sData.settings) {
      applySessionSettings(sData.settings);
    }
  } catch (_) {}
  pushBridgeNow();
  await fetchValidation();
  updateTelemetry(sampleFromOklch(270, 0.14, t("ref_source")));
  drawMonitor();
  connectVideoStream();
  connectLiveSSE();
}
boot();
