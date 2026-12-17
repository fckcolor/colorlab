# Chromance (`colorlab`) — Mühendislik Kronolojisi, Mimari Hafıza & Yol Haritası

> **Bu dosya ne içindir?**
> Bu `README.md`, `colorlab` / **Chromance** projesinin sıfırdan bugüne (**v0.1 → v3.14.0**) nasıl evrildiğini, geliştirme boyunca karşılaşılan tüm kritik teknik/matematiksel hataları, bunların nasıl kalıcı olarak çözüldüğünü, **tekrarlanmaması gereken tasarım tuzaklarını** ve ileriye dönük yol planını (`v4.0 → v4.5 → v5.0`) kaydeden **canlı mühendislik hafızasıdır**.
>
> *(Temiz, hata geçmişi içermeyen ürün & bilimsel sunum için bkz. [`docs/CHROMANCE_SUNUM.md`](docs/CHROMANCE_SUNUM.md).)*

---

## 1. Güncel Sistem Özeti (v3.14.0)

- **Ne yapar?** DaVinci Resolve (Free & Studio) ve Nuke içinde çalışan **Apple Silicon Metal GPU + 4-Thread SMP CPU OpenFX 1.4** eklentisi (`Chromance.ofx.bundle`) ile buna sıfır-disk çift yönlü RAM bellek (`mmap` Video SHM v4 + 128-bayt Kontrol Bloğu `chromance_ctrl_v1.shm` + 128-bayt Heartbeat Bloğu `chromance_hb_v1.shm`) üzerinden bağlı **native macOS Swift 6 + WKWebView + WebGL2** renk bilimi analiz stüdyosu (`Chromance.app`).
- **Tek Doğruluk Kaynağı (`src/colorlab/`):** Tek kaynaklı `colorlab.__version__` (`3.14.0`), tam **çift dilli (`EN | TR`) canlı dil anahtarı** (UI, 360° Split/HUD etiketleri, Akıllı Sahne Teşhisi, kısayol rehberi ve native macOS menü/diyalogları anlık senkron), tam **7×7 Giriş → Çıkış Renk Uzayı Dönüşümü (CST) + $C^1$ Filmic DRT** (`sRGB`, `Rec.709 γ2.4`, `Linear Rec.709`, `DaVinci Wide Gamut / Int.`, `Display P3`, `Rec.2020 γ2.4`, `ACEScct AP1 D60→D65 Bradford` — C++17 / Metal GPU / WebGL2 / `.cube` LUT 1:1 paritesi), **App-Nap bağışıklıklı (`NSActivityLatencyCritical`) 4 ms yüksek öncelikli `DISPATCH_TIMER_STRICT` izleyici + 0-disk RAM Heartbeat + `TCP_NODELAY`** ile `< 50 ms` canlı senkron (`SYNC ✓ XXms`), 5-modlu monitör çubuğu (**`Original` · `Before | After` · `After (HK)` · `HK False-Color` · `OOG Mask`**), canlı algısal $L^*_{\text{eq}}$ Waveform Scope, CIE 1931 $2^\circ$ D65 / Nayatani (1997) / Hellwig (2022) motoru ve **MIT lisanslı, tam güvenlik/eşzamanlılık sertleştirmeli açık kaynak mimari**.
- **Test Güvencesi:** **86/86 `pytest` PASSED (0 uyarı)** + ARM64 native `ofx_host_harness` + macOS `jsc` (hem `app.js` hem render edilmiş inline `<script>` blokları) + 0 derleyici uyarısı (`C++17`, `Metal MRC`, `Swift 6`).

```mermaid
flowchart LR
    Resolve["DaVinci Resolve / Nuke<br/>Chromance.ofx (Metal GPU + CPU)"] -->|"960×540 RGB10A2 / RGBA16F<br/>mmap Video SHM v4 Seqlock"| Py["Python colorlab Backend<br/>/api/video-stream · SSE 40ms · /api/export-lut"]
    Py -->|"Kalıcı Binary Akış<br/>Ping-Pong STREAM_BUFS[2]"| App["Chromance.app (Swift 6 + WKWebView)<br/>WebGL2 16:9 Monitör + A/B + L* Wave"]
    App -->|"Single-Flight Push<br/>0.02 ms Monoton seq++"| Ctrl["128-Byte RAM mmap Control SHM<br/>/tmp/chromance_ctrl_v1.shm"]
    Ctrl -->|"16 ms (60 Hz) GCD Main-Thread<br/>+ Frame-0 Clone Merge + Value-Diff"| Resolve
```

---

## 2. Nereden Nereye Geldik? (Tam Sürüm Kronolojisi)

| Evre / Sürüm | Commit | Ne Yapıldı & Mimari Sıçrama |
| :--- | :--- | :--- |
| **v0.1 — İlk Prototip** | *(pre-git)* | Tek dosyalı `hk_test.py` (Oklab 24×8 ızgara, `gamma 2.2` yaklaşımı, sessiz `[0,1]` RGB kırpma, `XYZ / Γ_obj`, statik PNG export) ve boş `tkinter` GUI (`hk_app.py`). |
| **Phase 01–03 — Matematiksel Temel & Renk Uzayı Stüdyosu** | `b795737`, `8b49020` | `src/colorlab/` modüler mimarisi kuruldu (`core/`, `calibration/`, `models/`, `compensation/`, `interface/`, `validation/`). Exact CIE $L^*$ inverse (`object_lstar`), Eq. 15 (`luminous_ratio`), sabit-kroma çözücüsü, IEC 61966-2-1 piecewise sRGB, sabit-$Y$ radyal gamut sıkıştırma, `SymPy` sembolik ispatlar, `SciPy brentq` çapraz doğrulama, `float32` DCTL hassasiyet bütçesi ve tek tıkla çözümlü Akıllı Uyarı paneli eklendi. |
| **Phase 04 — Hellwig 2022 & Native macOS App** | `e5af6ce`, `e555450`, `d0bf42a` | Hellwig & Fairchild (2022) CAM16-HK modeli, canlı SciPy istatistikleri, SymPy DCTL C-kodu üretici ve macOS Tkinter 8.5 çökmesini bitiren native **Swift 6 Cocoa + WKWebView** uygulaması (`Chromance.app`) inşa edildi. |
| **OpenFX 1.0–1.2 — DaVinci Resolve Free/Studio Köprüsü** | `890a0b4`, `8023a44`, `566c77d`, `dd0d2c5`, `0853995`, `c01f36c` | Studio-only DCTL kısıtını aşmak için **OpenFX 1.4** (`C++17 + Apple Silicon Metal GPU`) eklentisi yazıldı (Free & Studio & Nuke uyumlu). Çift yönlü heartbeat, Skin-Tone Protection, Split-Screen, canlı video akışı ve **60 ms macOS GCD main-thread otomatik senkronizasyon** eklendi (manuel "Sync" düğmesi ihtiyacı bitti). |
| **Chromance v2.0 — Yeniden Markalama & Live Monitor** | `1d913b1` | Proje **Chromance** adını aldı. Luma-korumalı HK False-Color, 16:9 canlı monitör + SSE, Swift tarafında App Nap kapatma (arka planda kesintisiz çalışma) ve Akıllı Sahne Teşhis motoru eklendi. |
| **Chromance v2.1 — 60 FPS GPU & Zero-Disk SHM** | `e21c1f0` | Disk yazan dosya akışı yerine lock-free `mmap` seqlock RAM paylaşımlı bellek, WebGL2 (ANGLE-Metal) GPU monitör ve ayrıştırılmış 8 Hz skoplar devreye alındı. |
| **Chromance v3.0 — HD 960×540 & Sade Grading UI** | `89d8cc7` | `960×540` 4-tap bilinear Metal downsampler, 0 ms Keyed DOM-diffed Akıllı Uyarılar (`DIAG_CARDS` + `pointerdown` delegation + 1.2s histerezis), temiz `Grading` / `Lab` mod ayrımı, 4 Hızlı Profil, kısayollar (`B/F/S/Space`) ve OFX sürüm uyuşmazlık uyarısı eklendi. |
| **Chromance v3.1 — 10-bit Akış, $C^1$ HDR & Çıkış Yedekleme** | `72c3dbc` | 10-bit `RGB10A2` (2.07 MB, `0.078 ms` Python okuma) kalıcı `/api/video-stream` akışı, $C^1$-sürekli HDR omuz (`y_0=0.80, h=0.20`), negatif-$Y$ korumaları, hayalet kare engelleme ve Swift 6 çıkışta **Kaydet & Yedekle** `NSAlert` diyaloğu eklendi. |
| **Chromance v3.2 — SHM v4 Paused-Alive & Adaptif Akış** | `578a57e` | 64-bayt SHM v4 (`alive_epoch_ms`), duraklatılmış videoda sinyal kopmaması, bekleme ekranında sıfır-WARN rozeti ve zaman çizelgesine kilitli adaptif uyku (`3 ms` oynatma / `40 ms` duraklatma). |
| **Chromance v3.3 — `host_pid` Takibi & Pürüzsüz Palet** | `8912dd4` | `destroyInstance` içindeki erken offline işareti kaldırıldı, `host_pid` + 3.5s grace getirildi; yamalı yeşil yerine sürekli tek ölçekli False-Color paleti yazıldı. |
| **Chromance v3.4 — Odd-Seq Flicker Fix & Ping-Pong Buffer** | `6049c4b` | Oynatma sırasındaki `"Sinyal Yok"` gidip gelmesinin kesin kök nedeni (`odd-seq` seqlock) düzeltildi; JS tarafı ping-pong çift tampona (`STREAM_BUFS[2]`) geçirildi; `OOG Mask` HK sonrasına alındı; Bypass (`B`) sırasında canlı akışın donması düzeltildi; `ChromanceApp.swift` stdout borusu `nullDevice` yapıldı. |
| **Chromance v3.5 — Metroloji False-Color & 1:1 Resolve/WebGL2** | `35430e1` | Tek-büyüklüklü metroloji False-Color (`0.98–1.02` ölü bant, `Sol = Γ_orig \| Sağ = Γ_after`), ayrı renk körlüğü dostu `ΔL*` (Mor→Pembe→Sarı) modu, Resolve `Show False-Color Legend` parametresi, çalışma uzayına uygun False-Color kodlaması (`sRGB / Rec.709 / Linear / DWG`), canlı Before→After istatistikleri ve `Scene-Linear` için otomatik `RGBA16F` akışı eklendi (**63/63 test PASSED**). |
| **Chromance v3.6 — Luma-Orantılı False-Color, Hassas I-Line Ten Maskesi & ARM64 Bariyer** | `7263b79` | Koyu gölgedeki `26.3×` parlaklık sıçraması (siyah noktacıklar) luma-orantılı `shade` ile `<1.6×`'a indirildi; `shadow_rolloff_w(0.002, 0.018)` 4:2:0 gürültü filtresi, daraltılmış I-Line ten maskesi (`±14.3°`, `MOTEL` gibi doygun tabelaları hariç tutar), üst-orta her genişlikte görünür Before→After özeti + kompakt Legend + `Skin %` etiketi, ARM64 `atomic_thread_fence(acq_rel)`, SHM `0600`, `scale ≤ 2.5` ve DWG `gamut_compress` 1:1 uyumu eklendi (**65/65 test PASSED**). |
| **Chromance v3.7 — Çekirdek Matematik Sertleştirme, Inode-Güvenli SHM & Modüler Stüdyo** | `cdb483e` | `SONRA` false-color gölge geçiş bandındaki (`Y ∈ [0.002, 0.018]`) yanlış mavi sapması C++/Metal/WebGL2 genelinde `mix(1.0, clamp(raw_ratio), w_sh)` ile sıfırlandı; Python `y_to_lstar`/`lstar_to_y` negatif-$Y$ koruması, `xyz_to_uv_prime` siyah→D65 dönüşü, `nayatani_1997` `≥0.25` alt sınırı, `constraints` sıfır/negatif $Y$ düzeltmesi ve SymPy parçalı CIE gölge eğrisi eklendi; `live_frame.py` `(path, st_ino, st_size)` inode/thread-güvenli `mmap`'e geçirildi; 3.205 satırlık `chromance_studio.py` monoliti `src/colorlab/studio/` paketine ayrıldı; `evaluateXyzSample` 1:1 paritesi, `parse_semver`, lazy `colorlab` import'u ve tek kaynaklı `__version__ = "3.7.0"` getirildi (**69/69 test PASSED**). |
| **Chromance v3.8 — Viewer Monitör Fix, Gerçek Timeline FPS, 360° Split, Gelişmiş False-Color & Kısayollar** | `fa2c2a2` | `build_studio_html()` şablon alt-metin çakışması (`window.3.7.0`) `{{...}}` ayraçlarıyla giderildi ve `jsc` inline-script regresyon testi eklendi; `.app` flex düzenine alındı; tüm sabit `60 FPS` metinleri silinip OpenFX `kOfxImageEffectPropFrameRate` gerçek timeline FPS kilidi getirildi; 360° her yöne sürüklenebilir/döndürülebilir Split düzlemi (`│ ─ ╱ ╲ ⇄` + Resolve `Split Angle`), gölge-gürültüsüz çift-yönlü `ΔL*` ve tam ekran canlı `SONRA` False-Color + Resolve `False-Color Mode` + tam klavye kısayolları ve `?` rehberi eklendi (**72/72 test PASSED**). |
| **Chromance v3.9 — Tek-Kaynaklı 1:1 Resolve Sync, Yankısız False-Color, 3D `.cube` LUT, `A/B` Slotlar & $L^*$ Waveform** | `b1b6916` | Çift False-Color kilidi (`monMode` vs `ofxFalseColor`) ve bayat heartbeat yankısı (`snapshot.front()`) tamamen kaldırıldı; tek `Resolve'a Yansıt (FC/Split)` anahtarı, `kOfxActionInstanceChanged` kullanıcı-düzenleme zaman damgası (`last_host_edit_at`), 40 ms GCD timer sıralama düzeltmesi, 0-gecikmeli `action_render` köprü birleştirmesi ve canlı `SYNC ✓` rozeti getirildi; 1 tıkla 33³ `.cube` 3D LUT dışa aktarma (`src/colorlab/export/cube_lut.py` + Swift `NSSavePanel`), anlık `A/B` bellek slotları (`⌥1`/`⌥2`), canlı algısal $L^*_{\text{eq}}$ Waveform Scope (`L* Wave`) ve Hellwig eğri JSON anahtar eşleşmesi eklendi (**74/74 test PASSED**). |
| **Chromance v3.10 — 16 ms RAM `mmap` Kontrol Bloğu, Value-Diff Yankı Bağışıklığı & Tam 1:1 OpenFX Özellik Paritesi** | `532a9b7` | Canlı sistemde yakalanan 5 kök senkron hatası kalıcı olarak çözüldü: 128-bayt kilit-siz RAM `mmap` kontrol bloğu (`/tmp/chromance_ctrl_v1.shm`, `0.02 ms` yazım, `16 ms / 60 Hz` GCD main-thread + Frame-0 klon birleştirme), `action_create_instance` klon-körlüğü kaldırıldı, asenkron Qt `kOfxActionInstanceChanged` yankıları `params_match_snapshot` değer-farkı kontrolüyle tamamen elendi, yavaş `/api/state`'in köprüyü geri ezmesi ve `bridge.py`'nin heartbeat alanlarını kırpması + `NameError` yazım hataları giderildi; Resolve OpenFX + Metal GPU + CPU tarafına 4-modlu **`View Mode`** (`HK-Comp / Original / HK False-Color / sRGB OOG Mask`), 4. **`False-Color Mode`** (`Original \| HK Map`), **`Bypass HK`**, **`Quick Profile`**, **`NoSpatialAwareness = false`**, Studio'ya **`Show Legend`** ve anlık `effectiveInputSpaceCode()` WebGL2 uzay önizlemesi eklendi (**76/76 test PASSED**). |
| **Chromance v3.11 — 7 Geniş-Gamut Uzayı (`P3 / Rec.2020 / DWG / ACEScct`), $C^1$ Filmic DRT & Uzay Uyumsuzluğu Teşhisi** | `38a3b9e` | Geniş-gamut profillerindeki patlayan neon önizleme ve sahte %52.4 OOG hatası kökünden çözüldü: C++17, Metal GPU, WebGL2, Python `live_frame.py`, `app.js` ve 33³ `.cube` LUT hattı **7 tam uzay** (`sRGB`, `Rec.709`, `Linear Rec.709`, `DWG/DI`, `Display P3`, `Rec.2020`, `ACEScct AP1 D60→D65 Bradford`) ile bit-tutarlı genişletildi (`<= 3.3e-16` matris doğruluğu); monitöre yalnızca izleme için $C^1$ **Filmic Luminance DRT + Sabit-$Y$ Yumuşak Gamut Eşleme** (`DRT` butonu) eklendi; sahne-referanslı uzaylarda gerçek kromatisite OOG (Hot Magenta) ile HDR parlaklık ($Y>1$, Ice Cyan) ayrıldı; Rec.709/SDR karesini yanlışlıkla DWG/ACEScct seçince otomatik uyaran ve tek tıkla düzelten **`SPACE_MISMATCH_SUSPECTED`** dedektörü eklendi (**78/78 test PASSED**). |
| **Chromance v3.12 — 1:1 `Input → Output` CST + Filmic DRT, Zero-Nap `<50 ms` Senkron & 5-Modlu `Original / Before\|After / After (HK)` Çubuğu** | `d66041d` | Canlı testte yakalanan 3 UX/performans sorunu kökünden giderildi: Resolve OpenFX (Metal GPU + CPU), WebGL2 ve `.cube` LUT hattına **`Output Color Space` (`Çıkış Uzayı`)** ve 1:1 senkron **`Filmic DRT Tone Map`** eklendi (böylece renk uzayı değişimi DaVinci Resolve'da birebir görünür CST + DRT etkisi üretir); 4 saniyelik arka-plan gecikmesi Resolve içi dinamik `NSActivityLatencyCritical` App-Nap koruması + `QOS_CLASS_USER_INTERACTIVE` 4 ms `DISPATCH_TIMER_STRICT` izleyici + tekilleştirilmiş main-thread uygulama + 128-bayt 0-disk RAM Heartbeat (`/tmp/chromance_hb_v1.shm`) + `TCP_NODELAY` + asenkron JSON mirror ile `< 50 ms`'ye indirildi (`SYNC ✓ XXms`); monitör üst çubuğu tek tıkla tam ekran **`After (HK)`** içeren 5 net moda (`Original`, `Before \| After`, `After (HK)`, `HK False-Color`, `OOG Mask`) ayrıldı (**80/80 test PASSED**). |
| **Chromance v3.13 — Tam Kod Tabanı Denetimi, C++/Metal/Swift 6 Sertleştirme, Güvenlik & Açık Kaynak Beta Hazırlığı** | `8ac5075`, `7c3f61c` | Tüm kod tabanında bağımsız denetçilerle yakalanan 70+ bulgu (8 ek doğrulama hatası dahil) kapatıldı: C++17 `shared_ptr<InstanceData>` yaşam döngüsü + `RTLD_NODELETE` GCD pin + `write_hb_shm` mutex sıralaması + `fstat` kontrol SHM koruması + Metal `MTLCommandBufferStatusCompleted` & RAII `InflightGroupGuard`; `POST`-only CSRF (`405`/`403`/`400`/`413`) + CRLF/NaN/Inf koruması; WebGL2 `compute_output_linear_rgb` + `evaluateXyzSample` CST+DRT swatch 1:1 paritesi + `e.detail` macOS A/B çift tık; Swift 6 `LockedBox`, `resolveProjectRoot()`, `MIT LICENSE`, `.gitignore` + 27 paketlik `uv.lock` (**85/85 test PASSED**). |
| **Chromance v3.14 — Çift Dilli (`EN \| TR`) Uluslararası Arayüz, Bilingual Teşhis & GitHub Beta Yayın Paketi** | *(HEAD)* | Üst çubuğa sıfır-yenilemeli **`EN \| TR`** dil değiştiricisi eklendi (`localStorage` kalıcılığı + sistem dili otomatik algılama); `index.html`, `app.js` (tüm HUD/Split/Legend/Scope/Kısayol metinleri), Python `live_frame.py` (tüm 7 Akıllı Sahne Teşhisi kartı & tek-tık düzeltme butonları) ve native Swift 6 macOS menü çubuğu/çıkış yedekleme diyalogları anlık senkronize çift dilli hale getirildi (**86/86 test PASSED**, `0` uyarı). |

---

## 3. Karşılaşılan Kritik Hatalar, Kök Nedenler ve Kalıcı Çözümler (Post-Mortem Arşivi)

Gelecekte aynı sorunlara geri dönmemek için bugüne kadar yaşadığımız **18 temel mühendislik hatası** ve kesin dersleri:

| # | Belirti / Sorun | Kök Neden | Kalıcı Çözüm & Dosya | Regresyon Koruması |
| :-: | :--- | :--- | :--- | :--- |
| **1** | `XYZ / Γ_obj` telafisi doygun renklerde **~%40.4 fazla parlaklık** üretiyor & farklı D65 beyaz noktaları çakışıyordu | Nayatani (1997) $\Gamma_{\text{obj}}$ doğrusal $Y$ değil **CIE $L^*$** oranıdır; ayrıca `colour-science` vs Oklab arasında iki farklı D65 sabiti vardı | Tek float64 CIE 1931 $2^\circ$ D65 kaynağı + `object_lstar` ($L^*_{\text{comp}} = L^*/\Gamma_{\text{obj}}$) ve Eq. 15 `luminous_ratio` (`core/luminance.py`, `compensation/optimizer.py`) | `reference_tests.py`, `symbolic_tests.py` |
| **2** | Gölgelerde ton kayması ve sessiz gamut dışı kırpılma | `gamma 2.2` yaklaşımı ve uyarı vermeyen `np.clip(rgb, 0, 1)` | IEC 61966-2-1 parçalı sRGB OETF/EOTF + açık OOG tespiti ve sabit-$Y$ radyal sıkıştırma (`calibration/display.py`, `core/gamut.py`) | `gamut_tests.py` |
| **3** | macOS'ta `tkinter` arayüzü boş siyah açılıyor, imleç takip etmiyordu | macOS yerleşik Tk 8.5 çökmesi ve Matplotlib tuval bloklaması | Native Swift 6 Cocoa + WKWebView (`ChromanceApp.swift`) + WebGL2 GPU monitör (`chromance_studio.py`) | `interface_tests.py`, `jsc` |
| **4** | Resolve Inspector ayarları Chromance ile çakışıyor veya sürekli "Sync" gerektiriyordu | Yalnızca `action_render` içinde JSON okuma; Resolve UI değişikliklerinde düğüm yeniden render tetiklemiyordu | macOS `dispatch_source_t` 60 ms main-thread timer (`early_one_ofx.cpp`) + `gApplyingFromBridge` döngü kilidi + `0.2 ms` atomik köprü | `ofx_tests.py::test_ofx_live_bridge_json_roundtrip` |
| **5** | Canlı monitör 12–15 FPS ve pikselli akıyordu | Kare başına HTTP `GET`, 4 MB GC tahsisi, düşük çözünürlüklü nearest-neighbor örnekleme | Metal 4-tap bilinear `960×540` downsampler (`early_one_metal.mm`), 10-bit `RGB10A2` (2.07 MB) + `mmap` SHM v4 + kalıcı binary `/api/video-stream` + çift tamponlu `STREAM_BUFS[2]` | `ofx_tests.py::test_ofx_posix_shared_memory_seqlock_stream` |
| **6** | Akıllı Uyarılar butonları laglı ve tıklanamaz oluyordu | 8 Hz analiz döngüsü her gelişte `innerHTML` ile DOM butonlarını yok edip yeniden yaratıyordu | Keyed DOM-diffing (`DIAG_CARDS`) + tek `pointerdown` delegation + 1.2s histerezis (`chromance_studio.py`) | `interface_tests.py` |
| **7** | Oynatma sırasında sürekli `"Sinyal Yok"` gidip geliyordu | **3 katmanlı neden:** (a) Resolve geçici render klonunu silerken `destroyInstance` `alive=0` basıyordu; (b) `live_frame.py` Metal `memcpy` ortasındaki **tek sayı (`odd`) `seq`** anında beklemeden `seq=0` döndürüyordu; (c) `_handle_video_stream` `seq==0`'ı çevrimdışı sayıp `0` gönderiyordu | `destroyInstance` içinden `mark_ofx_offline()` kaldırıldı (`host_pid` + 3.5s grace); `live_frame.py` odd-seq'te `0.25 ms × 20` yield + `seq=-1` döndürüyor; `_handle_video_stream` yalnızca 2 ardışık `alive==False` ile offline gönderiyor | `ofx_tests.py::test_odd_seq_seqlock_concurrent_write_never_flickers_offline` |
| **8** | Geniş gamut (DWG) ve HDR (`Y > 1`) piksellerde `NaN` veya `Y=1` süreksizliği | DWG hayali mavilerde negatif $Y$, `pow()` negatif taban ve `clamp(Y, 0, 1)` türev kırığı | Negatif-güvenli `y_to_lstar`/`lstar_to_y`, $C^1$-sürekli HDR omuz `y_vis_c1` (`y_0=0.80, h=0.20`), `shadow_rolloff_w` | `ofx_tests.py::test_ofx_false_color_hdr_and_negative_y_guards` |
| **9** | False-Color Before/After yeşil yama, renk çakışması ve Resolve DWG/Linear renk sapması | $\Gamma_{\text{after}}=1.0$ için sert zümrüt yeşili eşiği; iki farklı büyüklüğü tek haritaya karıştırma; Resolve'da tüm uzaylara ham sRGB yazma | Tek-büyüklüklü metroloji paleti (`0.98–1.02` nötr gri, `<0.98` Mavi, `>1.02` Altın→Magenta), ayrı `ΔL*` (Mor→Pembe→Sarı) modu, Resolve `Show Legend` ve `encode_srgb_display_to_working_space` | `ofx_tests.py::test_ofx_false_color_working_space_roundtrip_parity`, `test_ofx_false_color_deadband_and_single_scale_rules` |
| **10** | Bypass (`B`) basınca canlı monitör donuyordu | `action_is_identity` `strength==0`'da `kOfxStatOK` dönüp `action_render` ve canlı yakalamayı atlıyordu | `syncBridge == 1` iken `kOfxStatReplyDefault` dönerek 0.05 ms passthrough + canlı yakalamayı sürdürme (`early_one_ofx.cpp`) | `ofx_host_harness.cpp` |
| **11** | `Chromance.app` uzun oturumda stdout borusu dolma riski | `proc.standardOutput = Pipe()` okunmuyordu (64 KB tampon kilidi) | `FileHandle.nullDevice` (`src/macos/ChromanceApp.swift`) | Kod denetimi |
| **12** | `SONRA` false-color gölge geçiş bandında (`Y ∈ [0.002, 0.018]`) yanlış mavi leke | `g_eff = mix(1, g_out, w_sh)` telafi edilmiş `l_after` ile çarpılınca tam telafide bile `(1 + w_sh(Γ-1))/Γ < 1.0` çıkıyordu | Önce gerçek artık oran `raw_ratio = (l_after * g_out) / l_orig` hesaplanıp sonra `mix(1.0, clamp(raw_ratio), w_sh)` uygulanır (`early_one_kernel.hpp`, `early_one_metal.mm`, `monitor.glsl`) | `ofx_tests.py::test_v37_ofx_shadow_after_false_color_no_false_blue` |
| **13** | v3.7.0'da Viewer monitör tamamen siyah açılıyordu | `build_studio_html()` içindeki `.replace("__CHROMANCE_VERSION__", ...)` ifadesi `window.__CHROMANCE_VERSION__` tanımlayıcısını `window.3.7.0` yaparak `SyntaxError` üretiyordu | Tüm şablon ayraçları `{{...}}` yapıldı ve render edilmiş tüm inline `<script>` blokları `jsc` ile çalıştırılıyor (`server.py`, `index.html`) | `ofx_tests.py::test_v38_rendered_html_inline_scripts_and_zero_60fps` |
| **14** | False-Color kapatılınca maske açık kalıyor ve panel değişiklikleri Resolve'a 1:1 geçmiyordu | İki ayrı False-Color anahtarının `OR` ile birleşmesi, GCD timer'da bayat `snapshot.front()` heartbeat yankısı, eksik `kOfxActionInstanceChanged` ve `action_render` klon gecikmesi | Tek kaynaklı `u_monMode == 2`, `gLastRenderedInst`, `last_host_edit_at`/`applied_bridge_ts` yankısız el sıkışması, `merge_live_bridge_if_newer` ve tek `Resolve'a Yansıt (FC/Split)` anahtarı (`early_one_ofx.cpp`, `app.js`, `monitor.glsl`) | `ofx_tests.py::test_v39_unified_false_color_and_sync_ui_contracts` |
| **15** | Değişiklikler Resolve'a çok geç gidiyor veya hiç gitmiyordu (`gamut_compress`/`split_angle` uyumsuz + yalancı `SYNC ✓`) | `action_create_instance` yeni klonları `br0.updated_at`'e sabitleyip kör ediyordu; Resolve'un asenkron Qt `kOfxActionInstanceChanged` bildirimi `gApplyingFromBridge=false` sonrası ateşlenip `last_host_edit_at` ile Studio'yu kilitliyordu; yavaş `/api/state` eski parametreyle köprüyü eziyordu; `bridge.py:read_ofx_heartbeat()` yeni alanları kırpıyordu | 128-bayt RAM `mmap` kontrol bloğu (`/tmp/chromance_ctrl_v1.shm`) @ 16 ms + Frame-0 klon birleştirme, `params_match_snapshot` Value-Diff yankı koruması, single-flight `_flushBridgePush()`, `/api/state` yazımının ayrılması, `bridge.py` tam alan aktarımı ve `NoSpatialAwareness = false` | `ofx_tests.py::test_v310_ram_shm_control_block_and_heartbeat_passthrough`, `test_v310_ofx_view_mode_oog_mask_bypass_and_sync_contracts` |
| **16** | `DaVinci Wide Gamut / Int.` seçilince `Chromance.app` patlayan neon görünüyor ve sahte `%52.4` OOG uyarısı veriyordu | 3 birleşik neden: (a) Resolve YRGB Rec.709 timeline'ından gelen SDR pikseller (`0.75`) `DI_EOTF` ile çözülünce `Y = 70.2`'ye fırlıyordu; (b) gerçek sahne-referanslı (`DWG/ACEScct`) `Y > 1` pikseller için `monitor.glsl` Filmic DRT olmadan sert `clamp(0,1)` yapıyordu; (c) nötr HDR beyazlar (`Y > 1`) sRGB OOG sayılıyor ve DWG'de atlanan ölü `"Radial Gamut Compress Aç"` butonu öneriliyordu | 7 tam uzay (`sRGB`, `Rec.709`, `Linear`, `DWG/DI`, `Display P3`, `Rec.2020`, `ACEScct`), monitör için $C^1$ Filmic DRT + Sabit-$Y$ yumuşak gamut eşleme (`DRT` butonu), sahne-referanslı kromatisite OOG (`min < -1e-4`, Magenta) vs HDR (`Y > 1`, Ice Cyan) ayrımı, `SPACE_MISMATCH_SUSPECTED` tek-tık düzeltici ve `WIDE_GAMUT_COVERAGE` bilgi kartı (`early_one_kernel.hpp`, `early_one_metal.mm`, `monitor.glsl`, `live_frame.py`, `cube_lut.py`) | `ofx_tests.py::test_v311_wide_gamut_7space_cpp_vs_cube_lut_parity`, `test_v311_scene_referred_hdr_not_oog_and_space_mismatch_detector` |
| **17** | Renk uzayı değişimi Resolve'da etki göstermiyor, Studio→Resolve senkron ~4 sn sürüyor ve düz tam-ekran `After` tuşu yoktu | (a) `Chromance.ofx` aynı uzaya ($S \to S$) geri kodladığı için gamut matrisi + transfer eğrisi birbirini iptal ederken `monitor.glsl` `S → sRGB DRT` yapıyordu; (b) Resolve arka plandayken (özellikle `%7–15` pilde) macOS App Nap main-queue GCD timer'ı 1–4 sn birleştiriyor, Resolve main-thread senkron 2× SSD heartbeat `rename()` yapıyor ve Python `/api/bridge-push` `TCP_NODELAY` olmadan 2× senkron SSD JSON yazıyordu; (c) `HK-Comp` butonu `Split A/B`'yi kapatmıyordu | 1:1 `Input → Output` CST + `Filmic DRT Tone Map` (Metal GPU + CPU + WebGL2 + `.cube` LUT), Resolve içi dinamik `NSActivityLatencyCritical` + 4 ms `DISPATCH_TIMER_STRICT` izleyici + tekilleştirilmiş main-thread uygulama + 128-bayt 0-disk RAM Heartbeat + `TCP_NODELAY` + asenkron JSON mirror + 5-modlu monitör çubuğu (`Original · Before\|After · After (HK) · HK False-Color · OOG Mask`) | `ofx_tests.py::test_v312_input_to_output_cst_and_drt_cpp_vs_cube_parity`, `test_v312_ram_shm_heartbeat_zero_nap_and_after_view_contracts` |
| **18** | Tam kod tabanı denetiminde yakalanan eşzamanlılık, shader/Python paritesi, güvenlik ve açık-kaynak hijyen açıkları | OFX `InstanceData*` UAF ve `Unload` sırasında devam eden Metal/GCD işleri; `monitor.glsl` `!cstActive` dalında `u_gamutCompress` atlanması ve `OOG Mask` After-tarafının CST+DRT görmemesi; `live_frame.py` gölge `Γ_after` uyumsuzluğu; `/api/export-lut` CRLF ve yerel mutasyonlarda eksik CSRF/NaN doğrulaması; sabit kişisel yollar, eksik `LICENSE` ve git'te izlenen ikili `Chromance.app` | `InstanceHandleBox` (`shared_ptr`) + `cleanup_metal_resources()`/`drain_async_bridge_tasks()`, ortak `compute_output_linear_rgb` (C++/Metal/GLSL), `live_frame.py` gölge `Γ_after` 1:1 formülü, `POST` + `_is_trusted_origin()` + strict whitelist + `NaN/Inf` → HTTP 400, Swift `LockedBox`/`resolveProjectRoot()`, `MIT LICENSE`, `.gitignore` + 27 paketlik `uv.lock` | `ofx_tests.py::test_v313_*` (5 yeni regresyon testi) |

### Asla Tekrarlanmaması Gereken Tasarım Kuralları (Anti-Patterns)
- **ASLA** `action_destroy_instance` içinde `alive_epoch_ms = 0` yazma (Resolve oynatma sırasında sürekli geçici render klonları açıp kapatır).
- **ASLA** canlı kareyi yalnızca render `timestamp` yaşına göre reddetme (Resolve duraklatıldığında `action_render` çağırmayı bırakır; canlılık `alive_epoch_ms` + `host_pid` üzerinden okunur).
- **ASLA** `seq` tek sayı (`odd`, seqlock yazım ortası) iken `seq = 0` veya `alive = False` döndürme.
- **ASLA** aynı False-Color haritasına iki farklı fiziksel büyüklüğü ($\Gamma$ ve $\Delta L^*$) yakın renk tonlarıyla (turkuaz + mavi gibi) üst üste bindirme.
- **ASLA** Resolve çalışma uzayına (`DWG/DI`, `Scene-Linear`, `Rec.709`) ham sRGB False-Color veya Legend pikseli doğrudan basma — her zaman `encode_srgb_display_to_working_space` kullan.
- **ASLA** `chromance_studio.py` içinden PNG dosyası üretme; tüm grafikler doğrudan WebGL2/Canvas2D üzerinde çizilir.

---

## 4. İleriye Dönük Yol Planı (`v4.0 → v4.5 → v5.0`)

### Aşama 1 — **Chromance v4.0** *(Gelişmiş Renk Bilimi & Pipeline Sıçraması)*
1. **Gerçek Zamanlı Hellwig & Fairchild (2022) GPU Motoru + Model Fark Haritası:** CAM16-HK Hellwig (2022) modelini Metal GPU, C++17 ve WebGL2 shader'larına ikinci seçilebilir canlı motor olarak eklemek (`Nayatani 1997` ↔ `Hellwig 2022` canlı A/B ve $\|\Gamma_{\text{Nay}} - \Gamma_{\text{Hellwig}}\|$ ayrışma haritası).
2. **Geniş Sinema Renk Uzayları & D60 Desteği:** `ACEScct`, `ACEScg` (D60 beyaz nokta), `ARRI LogC4 / AWG4` ve `Sony S-Log3 / S-Gamut3.Cine` EOTF/OETF + matris + çalışma-uzayı gamut hedefleri (sRGB / P3-D65 / Rec.2020).
3. **Algısal $L^*$ Strength Karışımı & HDR Highlight Roll-Off:** $Y > 1.0$ parlak HDR speküler ışıkları koruyan ayarlanabilir diz/omuz + algısal olarak doğrusal $L^*$ sürgüsü + isteğe bağlı GPU sabit-kroma (Oklab) modu.

### Aşama 2 — **Chromance v4.5** *(İhracat & Profesyonel Scope'lar)*
1. **Tek Tıkla 3D LUT (`.cube` 33³ / 65³) & DaVinci Resolve `.dctl` Dışa Aktarma:** Aktif ayarları kamera monitörleri, Resolve Free/Studio, Premiere ve Baselight için taşınabilir LUT/DCTL olarak üretmek.
2. **Algısal $L^*_{\text{eq}}$ Waveform & Sürüklenebilir ROI Ölçüm Kutusu:** Fiziksel $L^*(Y)$ ile HK-düzeltmeli $L^*_{\text{eq}}$ izlerini üst üste gösteren waveform ve bölgesel ortalama/p95 $\Gamma$ kutusu.

### Aşama 3 — **Chromance v5.0** *(Dağıtım, Çoklu Düğüm & HDR Referans)*
1. **İmzalı & Notarized macOS Kurulum Paketi (`.pkg` / `.dmg`):** Terminal veya `sudo` gerektirmeden `Chromance.app` + `/Library/OFX/Plugins/Chromance.ofx.bundle` tek kurulum sihirbazıyla yüklenir.
2. **Çoklu Düğüm (Multi-Node) Seçici:** Resolve düğüm ağacında birden fazla `Chromance HK` düğümü olduğunda SHM akışını düğüm kimliğine göre seçebilme.
3. **HDR PQ (ST 2084) & HLG İzleme Desteği:** Apple XDR / EDR ekranlarda gerçek `> 100 nit` HDR monitörleme.

---

## 5. Gündelik Geliştirici Komutları

```bash
# Proje kök dizininde:
# 0. Tek tıkla / tek komutla tam kurulum (veya Finder'da "Install Chromance.command" çift tıkla)
./install.sh

# 1. OpenFX 1.4 eklentisini (C++17 + Metal GPU + ARM64 harness) derle & imzala
./scripts/build_ofx_plugin.sh

# 2. Güncel Chromance.ofx.bundle'ı DaVinci Resolve / Nuke sistem klasörüne kur (veya .pkg üret)
sudo ./scripts/build_ofx_plugin.sh --install-only
./scripts/build_ofx_pkg.sh

# 3. Native Swift 6 macOS Chromance.app uygulamasını derle & imzala
./scripts/build_macos_app.sh
open Chromance.app

# 4. Tüm 86 bilimsel, sembolik, OpenFX, RAM SHM, 7x7 CST + DRT, 3D LUT, i18n & güvenlik testini çalıştır
.venv/bin/pytest -v

# 5. Stüdyo JS sözdizimini macOS JavaScriptCore ile doğrula
/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc -e 'checkSyntax("src/colorlab/studio/static/app.js"); print("JSC_SYNTAX_OK");'
```

---

## 6. Proje Klasör Haritası

```text
colorlab/
├── LICENSE                                # MIT Açık Kaynak Lisansı
├── README.md                              # Bu dosya — mühendislik kronolojisi, post-mortemler & yol planı
├── docs/
│   └── CHROMANCE_SUNUM.md                 # Temiz ürün, renk bilimi ve kullanım sunumu (hata geçmişsiz)
├── chromance_studio.py                    # Yerel HTTP/SSE/binary-stream sunucusu giriş noktası
├── Chromance.app/                         # Yerel derlenen native macOS uygulaması (.gitignore'da; ./scripts/build_macos_app.sh ile üretilir)
├── pyproject.toml                         # Python paket (v3.14.0, MIT) ve pytest yapılandırması
├── uv.lock                                # 27 paketlik sadeleştirilmiş kilit dosyası
├── install.sh                             # Tek komutluk macOS kurulum betiği (venv + OFX + .app + osascript)
├── Install Chromance.command              # Finder'dan çift tıklanabilir kurulum başlatıcısı
├── scripts/
│   ├── build_ofx_plugin.sh                # C++17 + Metal GPU OpenFX derleme & kurulum betiği
│   ├── build_ofx_pkg.sh                   # Çift tıklanabilir macOS .pkg OpenFX kurulum paketi üretici
│   ├── build_macos_app.sh                 # Swift 6 Chromance.app derleme & imzalama betiği
│   └── generate_app_icon.py               # macOS AppIcon.icns üretici
└── src/
    ├── colorlab/                          # Tek doğruluk kaynağı Python renk bilimi paketi
    │   ├── core/                          # color_spaces, conversions, luminance, gamut
    │   ├── calibration/                   # display (piecewise sRGB), viewing_conditions
    │   ├── models/                        # nayatani_1997, hellwig_2022
    │   ├── compensation/                  # optimizer, constraints
    │   ├── analysis/                      # toolchain (SymPy + SciPy + DCTL)
    │   ├── export/                        # 3D .cube LUT üreteci (7×7 CST + Filmic DRT)
    │   ├── interface/                     # live_frame (mmap SHM v4), bridge, sampler, throttle
    │   ├── studio/                        # Modüler HTTP/SSE sunucusu & WebGL2/JS/CSS varlıkları
    │   └── validation/                    # 86 pytest testi (7 modül)
    ├── ofx/                               # OpenFX 1.4 C++17 + Apple Silicon Metal GPU eklentisi
    │   ├── early_one_kernel.hpp           # CPU float64 çekirdek, 7×7 CST, Filmic DRT, False-Color & Legend
    │   ├── early_one_metal.mm             # Metal GPU HK + RGB10A2 + Scene-Linear RGBA16F + App-Nap kilidi
    │   ├── early_one_ofx.cpp              # OpenFX ABI, 17 parametre, 4-thread SMP, 4 ms GCD auto-sync
    │   ├── early_one_bridge.hpp           # POSIX mmap SHM v4 + Ctrl/HB SHM & asenkron JSON köprü
    │   ├── ofx_host_harness.cpp           # Native ARM64 OpenFX C ABI test koşucusu
    │   └── include/                       # OpenFX 1.4 resmi başlık dosyaları
    └── macos/
        └── ChromanceApp.swift             # Native Swift 6 Cocoa pencere, App Nap kilidi & çıkış yedekleme
```
