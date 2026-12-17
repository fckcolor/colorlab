# CHROMANCE — Helmholtz–Kohlrausch Algısal Parlaklık Analiz ve Telafi Stüdyosu
### Kapsamlı Teknik & Ürün Sunumu ("Baştan Sona Her Şey Ne İşe Yarar?")

> **Sürüm:** Chromance v3.5 · **Platform:** macOS (Apple Silicon Metal GPU + Native Swift 6 Cocoa Uygulaması) · **Eklenti Standardı:** OpenFX 1.4 (DaVinci Resolve Free/Studio & Nuke uyumlu)

---

## 1. Yönetici Özeti — Chromance Nedir ve Ne İşe Yarar?

Geleneksel renk düzenleme (color grading) araçları, piksellerin parlaklığını **fiziksel luminans ($Y$)** üzerinden ölçer. Ancak insan görsel sistemi, aynı fiziksel luminansa sahip iki renkten **doygun olanı** nötr griye göre belirgin biçimde **daha parlak algılar**. Renk biliminde **Helmholtz–Kohlrausch (HK) etkisi** olarak bilinen bu olgu nedeniyle:

- Fiziksel olarak eşit pozlanmış doygun mavi, kırmızı veya magenta nesneler ekranda "fazla parlıyormuş" gibi öne fırlar.
- Siyah-beyaz (luminans) skoplar ve klasik waveform monitörleri bu algısal parlaklık artışını göremez.

**Chromance**, bu algısal etkiyi **gerçek zamanlı video akışı üzerinde ölçmek, görselleştirmek ve renk tonunu/kromatisitesini bozmadan telafi etmek** için geliştirilmiş uçtan uca bir renk bilimi stüdyosudur.

### Chromance'ın 4 Temel Yeteneği
1. **Gerçek Zamanlı GPU Renk İşleme (OpenFX 1.4 — Metal GPU & Çok Çekirdekli CPU):** DaVinci Resolve (Free ve Studio) ile Nuke içinde doğrudan bir efekt düğümü (`Chromance HK`) olarak çalışır.
2. **Canlı Yayın Kalitesinde Masaüstü Monitörü (`Chromance.app`):** Native macOS (Swift 6 + WKWebView + WebGL2 ANGLE-Metal) uygulaması, Resolve'dan gelen videoyu paylaşımlı RAM belleği üzerinden zaman çizelgesi FPS'ine kilitli olarak gösterir.
3. **Bilimsel Renk Uzayı Skopları & Metroloji Haritaları:** CIE 1976 $(u', v')$ / CIE 1931 $(x, y)$ spektral diyagramı, 360° Oklab polar vektörskobu, canlı $\Gamma$ histogramı, tek ölçekli HK False-Color haritası ve Gamut Dışı (OOG) maskesi sunar.
4. **Çift Yönlü Otomatik Senkronizasyon & Akıllı Teşhis:** Chromance arayüzünde yapılan her ayar 60 ms içinde DaVinci Resolve düğümüne yansır; sahnedeki Log profil, yüksek HK bölgeleri, gamut taşması ve ten tonu yoğunluğu otomatik analiz edilip tek tıkla uygulanabilir öneriler olarak sunulur.

---

## 2. Bilimsel Altyapı ve Matematiksel Formüller ("Her Formül Ne İşe Yarar?")

Chromance'ın tüm hesaplamaları, tek bir doğrulanmış renk bilimi çekirdeğinden (`src/colorlab/`) türetilmiştir ve **Python (`float64`), C++17 (CPU OpenFX), Apple Metal (GPU) ve WebGL2 (GLSL)** motorlarında birebir aynı denklemlerle çalışır.

### 2.1 Referans Beyaz Nokta ve CIE 1976 $(u', v')$ Kromatisite
- **Ne işe yarar?** Herhangi bir pikselin fiziksel parlaklıktan bağımsız renk tonu ve doygunluğunu algısal olarak düzgün bir düzleme taşır.
- **Referans Beyaz (CIE 1931 $2^\circ$ D65):**
  $$x_n = 0.3127,\quad y_n = 0.3290 \implies u'_n = 0.19783001,\quad v'_n = 0.46831999$$
- **CIE XYZ'den Doğrudan $(u', v')$ Dönüşümü:**
  $$u' = \frac{4X}{X + 15Y + 3Z},\qquad v' = \frac{9Y}{X + 15Y + 3Z}$$
- **Kromatisite Doygunluğu ($s_{uv}$) ve Ton Açısı ($\theta$):**
  $$s_{uv} = 13\sqrt{(u' - u'_n)^2 + (v' - v'_n)^2},\qquad \theta = \operatorname{atan2}(v' - v'_n,\; u' - u'_n)$$
  - **$s_{uv}$ ne işe yarar?** Rengin nötr griden ne kadar uzaklaştığını (algısal doygunluk) ölçer. Nötr gride $s_{uv} = 0$ olur.
  - **$\theta$ ne işe yarar?** Rengin spektral yönünü (kırmızı, sarı, yeşil, mavi, magenta) radyan cinsinden belirler.

### 2.2 Çalışma Renk Uzayları ve Transfer Fonksiyonları
- **Ne işe yarar?** Videonun hangi renk uzayında geldiğine bağlı olarak doğrusal ışık (scene/display-linear) ve CIE XYZ değerlerini kayıpsız elde eder.

| Çalışma Uzayı | EOTF / OETF (Transfer Eğrisi) | Ne İşe Yarar? |
| :--- | :--- | :--- |
| **sRGB (IEC 61966-2-1)** | Parçalı (piecewise) doğrusal taban (`0.04045` / `0.0031308`) + `2.4` güç eğrisi | Web, bilgisayar ekranları ve standart Rec.709/sRGB akışları için tam standart dönüşüm. |
| **Rec.709 / BT.1886** | Saf `2.4` güç eğrisi (işaret korumalı) | Yayın ve stüdyo monitörlerinde referans Rec.709 gradingleme. |
| **Scene-Linear (sRGB/709)** | Doğrusal (`1:1`, sınırsız HDR dinamik aralık) | VFX, Nuke ve HDR `> 1.0` doğrusal ışık kompozitleme iş akışları. |
| **DaVinci Wide Gamut / Intermediate** | Blackmagic Design logaritmik eğrisi (`A=0.0075, B=7, C=0.07329248, M=10.44426855`) + DWG $\leftrightarrow$ XYZ matrisi | DaVinci Resolve geniş renk uzaylı sinema renk yönetimi hattında gamut kırpılmadan çalışma. |

### 2.3 Nayatani (1997) Nesne-Rengi Helmholtz–Kohlrausch Modeli
- **Ne işe yarar?** Her pikselin kendi doygunluğu ($s_{uv}$), renk tonu ($\theta$) ve izleme ortamının adaptasyon luminansı ($L_a$) altında ne kadar daha parlak algılandığını tek bir boyutsuz katsayıya ($\Gamma_{\text{obj}}$) dönüştürür.
- **Ton Bağımlı Fonksiyon $q(\theta)$ (4. Derece Fourier Serisi):**
  $$q(\theta) = -0.01585 - 0.03017\cos\theta - 0.04556\cos 2\theta - 0.02667\cos 3\theta - 0.00295\cos 4\theta + 0.14592\sin\theta + 0.05084\sin 2\theta - 0.01900\sin 3\theta - 0.00764\sin 4\theta$$
  - *Açıklama:* HK etkisi tüm renk tonlarında eşit değildir — mavi ve kırmızıda en güçlü, sarı tonlarda en zayıftır. $q(\theta)$ bu spektral asimetriyi modeller.
- **Adaptasyon Luminansı Katsayısı $K_{\text{Br}}(L_a)$:**
  $$K_{\text{Br}}(L_a) = 0.2717 \cdot \frac{6.469 + 6.362\, L_a^{0.4495}}{6.469 + L_a^{0.4495}}$$
  - *Açıklama:* Ortam parlaklığı arttıkça ($L_a$: Sinema `20 cd/m²`, Stüdyo `63.66 cd/m²`, Parlak Ekran `100 cd/m²`) HK etkisi güçlenir. $K_{\text{Br}}$ izleme ortamına göre etkiyi kalibre eder.
- **Nesne-Rengi HK Faktörü ($\Gamma_{\text{obj}}$):**
  $$\Gamma_{\text{obj}} = \max\!\Big(0.25,\; 1 + \big(a_{\text{method}}\, q(\theta) + 0.0872\, K_{\text{Br}}(L_a)\big)\, s_{uv}\Big)$$
  - **VCC (`-0.866`):** *Variable Chromatic Color* — doygun rengin parlaklığı referans griye eşitlenir (renk düzeltme için varsayılan).
  - **VAC (`-0.134`):** *Variable Achromatic Color* — referans grinin parlaklığı doygun renge eşitlenir.
  - *Anlamı:* $\Gamma_{\text{obj}} = 1.00$ nötr/etkisiz; $\Gamma_{\text{obj}} = 1.25$ o rengin algısal açıklığının fiziksel açıklığından %25 daha yüksek olduğunu gösterir.

### 2.4 Algısal Telafi Modları ("Luminansı Nasıl Dengeliyoruz?")
Renk tonunu ve $(u', v')$ kromatisitesini **birebir sabit tutmak için** tüm telafi modları XYZ vektörünü radyal olarak ölçekler: $\mathbf{XYZ}_{\text{comp}} = \frac{Y_{\text{comp}}}{Y}\mathbf{XYZ}$.

1. **CIE $L^*$ Exact (`object_lstar` — Varsayılan ve Önerilen):**
   $$L^*_{\text{comp}} = \frac{L^*(Y)}{\Gamma_{\text{obj}}},\qquad Y_{\text{comp}} = (L^*)^{-1}(L^*_{\text{comp}})$$
   - *Ne işe yarar?* Nayatani (1997) nesne-rengi modelinin doğrudan tanımlandığı CIE $L^*$ açıklık uzayında tam tersini çözer; algısal açıklığı nötr referansla tam olarak hizalar.
2. **Nayatani Denklem 15 (`luminous_ratio`):**
   $$\Gamma_{\text{lum}} = 0.4462\,(\Gamma_{\text{obj}} + 0.3086)^3,\qquad Y_{\text{comp}} = \frac{Y}{\Gamma_{\text{lum}}}$$
   - *Ne işe yarar?* Kendinden ışıklı (emissive / HDR ekran) parlaklık oranını doğrudan doğrusal luminans üzerinden hesaplar.
3. **Sabit Kroma Çözücüsü (`constant_chroma` — Lab Modu):**
   - *Ne işe yarar?* Telafi sırasında algısal Oklab kroması $C_{\text{ok}}$ ve renk tonu $h_{\text{ok}}$ değerlerini tam sabit tutan iteratif çözücüdür (`scipy.optimize.brentq` ile doğrulanmıştır).
4. **Karşılaştırma Referansı (`legacy_linear`):** $Y_{\text{comp}} = Y / \Gamma_{\text{obj}}$ basit doğrusal bölme referansıdır.

### 2.5 Hellwig & Fairchild (2022) CAM16-HK Karşılaştırma Motoru
- **Ne işe yarar?** Modern CIECAM16 renk görünüm modeli tabanlı Hellwig & Fairchild (2022) HK formülasyonunu (`J_HK`, renk görünüm korelatları) hesaplar ve `Lab` modunda Nayatani (1997) eğrileriyle canlı istatistiksel karşılaştırma (Pearson $r$, Spearman $\rho$, RMSE, pik fark tonu) sunar.

### 2.6 Seçici Ten Tonu Koruması (Skin-Tone Protection)
- **Ne işe yarar?** Doygun neon, gökyüzü ve kostüm renklerinde tam HK telafisi uygularken, insan cildinin doğal parlaklığını ve canlılığını korur.
- **Matematiksel Yapı:** CIE 1976 $(u', v')$ düzleminde cilt tonu hattı ($\theta_0 = +33.5^\circ$) ve orta doygunluk bölgesi üzerinde pürüzsüz Gauss ağırlığı $w_{\text{skin}}(\theta, s_{uv}) \in [0, 1]$ hesaplar:
  $$\text{strength}_{\text{eff}} = \text{strength} \cdot \big(1 - p_{\text{skin}} \cdot w_{\text{skin}}(\theta, s_{uv})\big)$$

### 2.7 Sabit-$Y$ Radyal Gamut Sıkıştırma (`chroma_compress`)
- **Ne işe yarar?** Geniş renk uzaylarından (P3 / Rec.2020 / DaVinci Wide Gamut) gelen veya telafi sırasında sRGB `[0, 1]` küpünün dışına çıkan pikselleri, **luminans ($Y$) ve renk tonu ışınını bozmadan** yumuşak biçimde ekran gamutu içine çeker:
  $$\mathbf{RGB}_{\text{in}} = g\,\mathbf{1} + \alpha\,(\mathbf{RGB} - g\,\mathbf{1}),\qquad g = \operatorname{clamp}(Y, 0, 1),\qquad \alpha \in [0, 1]$$

### 2.8 HDR Güvenlik Fonksiyonları ve Metroloji False-Color
- **$C^1$-Sürekli HDR Görüntüleme Omzu ($Y_{\text{vis}}$):**
  $$Y_{\text{vis}}(Y) = \begin{cases} 0 & Y \le 0 \\ Y & 0 < Y \le 0.80 \\ 0.80 + \dfrac{0.20\,(Y - 0.80)}{(Y - 0.80) + 0.20} & Y > 0.80 \end{cases}$$
  - *Ne işe yarar?* $[0, \infty)$ aralığındaki HDR parlak alanları keskin kırpılma olmadan $[0, 1)$ monitör aralığına sıkıştırır; $Y = 0.80$ noktasında hem değer hem türev süreklidir.
- **Telafi Sonrası Kalan HK Oranı ($\Gamma_{\text{after}}$):**
  $$\Gamma_{\text{after}} = \operatorname{clamp}\!\left(\frac{L^*(Y_{\text{after}})\cdot \Gamma_{\text{obj,after}}}{L^*(Y_{\text{orig}})},\; 0.25,\; 2.50\right)$$
  - *Ne işe yarar?* Uygulanan telafi sonrasında hangi piksellerin $\Gamma \in [0.98, 1.02]$ dengeli bandına ulaştığını, hangilerinde hâlâ HK fazlası veya aşırı telafi kaldığını tek bir sayısal ölçekle ölçer.
- **Uygulanan Açıklık Farkı ($\Delta L^*$):** $\Delta L^* = L^*(Y_{\text{after}}) - L^*(Y_{\text{orig}})$ — piksel başına uygulanan gerçek açıklık değişimini ayrı tek yönlü bir haritada gösterir.

---

## 3. Uçtan Uca Sistem Mimarisi

```mermaid
flowchart LR
    subgraph Host["DaVinci Resolve / Nuke (Host)"]
        Clip["Video Karesi<br/>(sRGB / Rec.709 / Linear / DWG)"]
        OFX["Chromance.ofx.bundle<br/>OpenFX 1.4"]
        Metal["Apple Silicon Metal GPU<br/>+ 4-Thread SMP CPU"]
        GCD["60 ms Main-Thread<br/>Otomatik Senkron Zamanlayıcı"]
        Clip --> OFX --> Metal
        GCD -.-> OFX
    end

    subgraph IPC["Sıfır-Disk RAM İletişimi"]
        SHM["POSIX mmap SHM v4 (Seqlock)<br/>960×540 RGB10A2 (2.07 MB) /<br/>Scene-Linear RGBA16F (4.15 MB)"]
        Bridge["Atomik JSON Köprü<br/>live_params.json & ofx_heartbeat.json"]
    end

    subgraph Studio["Chromance.app (Native Swift 6 + WKWebView)"]
        Py["Python colorlab Sunucusu<br/>/api/video-stream · /api/stream (SSE) · /api/live-frame"]
        GL["WebGL2 (ANGLE-Metal) 16:9 Monitör<br/>Çift Tamponlu (Ping-Pong) Akış"]
        Scopes["3 Canlı Renk Skobu<br/>CIE u'v'/xy · Oklab Vektörskob · Γ Histogram"]
        Diag["Akıllı Teşhis & Canlı Telemetri<br/>(8 Hz Ayrıştırılmış Analiz)"]
        Py --> GL
        Py --> Scopes
        Py --> Diag
    end

    Metal -->|"Canlı Kare (60+ FPS)"| SHM --> Py
    Metal -->|"Durum / FPS"| Bridge --> Py
    GL -->|"0 ms Ayar Gönderimi"| Bridge --> GCD
```

### Neden Bu Mimari?
- **Sıfır Disk Yazımı:** Canlı video kareleri SSD'ye dokunmadan doğrudan çekirdek RAM bellek eşlemesi (`mmap` seqlock) üzerinden taşınır; 10-bit `RGB10A2` formatı 2.07 MB boyutla 60 FPS zaman çizelgesine kilitli akar.
- **Ayrıştırılmış Video & Analiz Hatları:** Monitör doğrudan ham GPU akışını WebGL2 shader ile `< 1 ms` içinde çizerken, CIE/Oklab nokta bulutları ve istatistikler 8 Hz'lik bağımsız analiz hattından beslenir; oynatma akıcılığı hiç etkilenmez.
- **Çalışma Uzayı Eşleşmesi:** Resolve'daki False-Color ve Legend çıktıları aktif çalışma uzayına (`sRGB`, `Rec.709`, `Linear`, `DWG/DI`) göre kodlandığı için Resolve monitörü ile Chromance WebGL2 monitörü renk yönetiminde 1:1 aynı sonucu verir.

---

## 4. Kod Mimarisi ve Modül Rehberi ("Hangi Dosya Ne İşe Yarar?")

### 4.1 Renk Bilimi Çekirdeği (`src/colorlab/`)
| Klasör / Dosya | Ne İşe Yarar? |
| :--- | :--- |
| `core/color_spaces.py` | CIE D65 sabitleri, sRGB/Display P3/Rec.2020 ↔ XYZ matrisleri, Oklab $M_1, M_2$ matrisleri ve 380–700 nm spektral at nalı verisi. |
| `core/conversions.py` | Vektörleştirilmiş XYZ ↔ $(x, y)$ ↔ $(u', v')$ ↔ Oklab ↔ Oklch dönüşümleri. |
| `core/luminance.py` | Tam rasyonel CIE $L^* \leftrightarrow Y$ dönüşümleri (`216/24389`, `24389/27`) ve sabit-$Y$ ölçekleme. |
| `core/gamut.py` | sRGB/P3/Rec.2020 gamut dışı (OOG) tespiti, sabit-$Y$ radyal gamut sıkıştırma ve açısal maksimum gamut içi kroma sınırı. |
| `calibration/display.py` | IEC 61966-2-1 parçalı sRGB OETF/EOTF ve gamut politikaları (`flag_only`, `chroma_compress`, `max_in_gamut_chroma`). |
| `calibration/viewing_conditions.py` | İzleme ortamı profilleri (Sinema `20 cd/m²`, Stüdyo `63.66 cd/m²`, Parlak Ekran `100 cd/m²`) ve parametre doğrulaması. |
| `models/nayatani_1997.py` | Tam vektörleştirilmiş Nayatani (1997) $\Gamma_{\text{obj}}$, $\Gamma_{\text{lum}}$, $q(\theta)$, $K_{\text{Br}}$ değerlendiricisi. |
| `models/hellwig_2022.py` | Modern Hellwig & Fairchild (2022) CAM16 tabanlı HK modeli ve radyal telafi çözücüsü. |
| `compensation/optimizer.py` | `object_lstar`, `luminous_ratio`, `constant_chroma` ve `legacy_linear` telafi çözücüleri. |
| `compensation/constraints.py` | Telafi sonrası fiziksel sınır, ton/kroma korunumu ve gamut kısıt denetleyicisi. |
| `analysis/toolchain.py` | **SymPy** ile analitik türev ($dK_{\text{Br}}/dL_a$) & DCTL C-kodu üretimi; **SciPy** ile Nayatani vs Hellwig 2022 Pearson/Spearman/RMSE karşılaştırması. |
| `interface/live_frame.py` | Lock-free `mmap` SHM v4 okuyucusu, Before/After $\Gamma_{\text{after}}$ & $\Delta L^*$ canlı istatistikleri ve Akıllı Sahne Teşhis motoru. |
| `interface/bridge.py` | Chromance ↔ OpenFX çift yönlü atomik JSON köprüsü ve oturum kaydetme/yedekleme yöneticisi. |
| `interface/sampler.py` & `throttle.py` | Sürekli fare imleci renk örnekleme ve yüksek frekanslı etkileşim dengeleyici. |

### 4.2 OpenFX 1.4 Eklentisi (`src/ofx/`)
| Dosya | Ne İşe Yarar? |
| :--- | :--- |
| `early_one_kernel.hpp` | CPU tarafı `float64` HK çekirdeği, çalışma uzayı dönüşümleri, ten koruması, gamut sıkıştırma, metroloji False-Color ve Legend üreticisi. |
| `early_one_metal.mm` | Apple Silicon Metal GPU hesaplama shader'ları: ana HK işleyici (`EarlyOneHKKernel`), 10-bit `RGB10A2` downsampler (`EarlyOneSampleKernel`) ve Scene-Linear HDR `RGBA16F` downsampler (`EarlyOneSampleKernelRGBA16F`). |
| `early_one_ofx.cpp` | OpenFX 1.4 C ABI yaşam döngüsü, 12 Resolve/Nuke Inspector parametresi, 4-iş parçacıklı SMP CPU render ve macOS GCD 60 ms otomatik senkronizasyon zamanlayıcısı. |
| `early_one_bridge.hpp` | POSIX `mmap` SHM v4 seqlock yazıcıları (`RGB10A2` & `RGBA16F`), PID tabanlı canlılık nabzı, atomik JSON köprü ve heartbeat yazıcısı. |
| `ofx_host_harness.cpp` | DaVinci Resolve açılmadan gerçek OpenFX C ABI'sini, 4 çekirdekli render'ı, Split A/B'yi, Bypass'ı ve SHM akışını test eden native ARM64 doğrulama koşucusu. |

### 4.3 Masaüstü Uygulaması & WebGL2 Stüdyo (`src/macos/` & `chromance_studio.py`)
| Dosya | Ne İşe Yarar? |
| :--- | :--- |
| `src/macos/ChromanceApp.swift` | Native Swift 6 macOS uygulaması (`Chromance.app`): App Nap devre dışı bırakma (arka planda kesintisiz çalışma), gömülü WKWebView, `Dosya` menüsü, çıkışta "Kaydet & Yedekle / Kaydetmeden Çık" diyaloğu ve her zaman üstte (Floating) pencere desteği. |
| `chromance_studio.py` | Yerel HTTP/SSE/binary-stream sunucusu + tek dosyalık yüksek performanslı WebGL2 GPU monitör, 3 canlı renk uzayı skobu, Akıllı Uyarılar, canlı öz-doğrulama ve sıfır PNG dışa aktarımlı görsel arayüz. |
| `scripts/build_ofx_plugin.sh` | C++17 + Metal GPU OpenFX paketini (`Chromance.ofx.bundle`) derler, imzalar ve `--install-only` ile `/Library/OFX/Plugins/` altına kurar. |
| `scripts/build_macos_app.sh` | Uygulama ikonunu üretir, Swift 6 `Chromance.app` ikilisini derler ve macOS için imzalar. |

---

## 5. Kullanıcı Arayüzü ve İş Akışı Rehberi

### 5.1 İki Odaklı Çalışma Alanı
- **`Grading` Modu (Varsayılan):** Renkçinin günlük iş akışı için sadeleştirilmiş ekran — 4 tek tıkla Hızlı Profil (`Sinema 20 nit`, `Stüdyo 64 nit`, `Web 100 nit`, `Portre`), temel sürgüler (`Strength`, `Skin-Tone Protection`, `Adapting Luminance L_a`, `Split A/B`), 16:9 canlı monitör ve Akıllı Teşhis paneli.
- **`Lab` Modu (Bilimsel Analiz):** Tüm ileri parametreleri (`VCC`/`VAC`, `L* Exact` / `Eq.15` / `XYZ/Γ`, Gamut politikaları, Referans Test Izgarası, Iso-$\Gamma$ konturları, Display P3 & Rec.2020 üçgenleri, SymPy/SciPy/Hellwig 2022 canlı metrikleri ve 8 maddelik öz-doğrulama listesi) açar.

### 5.2 16:9 Canlı Monitör Modları
| Mod | Ne İşe Yarar? |
| :--- | :--- |
| **`HK-Comp`** | Sol = Orijinal, Sağ = HK Telafili canlı video karşılaştırması (sürüklenebilir mavi Split A/B çizgisiyle). |
| **`Original`** | Ham giriş videosunu kesintisiz gösterir. |
| **`HK False-Color`** | 4 seçilebilir karşılaştırma moduyla metroloji ısı haritası:<br>1. **`Önce Γ \| Sonra Γ` (Varsayılan, Resolve ile 1:1):** Sol = $\Gamma_{\text{orig}}$, Sağ = $\Gamma_{\text{after}}$ (`<0.98` Mavi, `0.98–1.02` Nötr Gri, `1.05` Altın → `1.12` Turuncu → `1.22` Kırmızı → `1.34+` Magenta).<br>2. **`Uygulanan Etki ΔL*`:** Sol = Orijinal RGB, Sağ = piksel başına uygulanan açıklık düşüşü (Mor → Pembe → Sarı).<br>3. **`Orijinal \| HK Haritası`:** Sol = Orijinal RGB, Sağ = $\Gamma_{\text{orig}}$ haritası.<br>4. **`HK Haritası \| HK-Comp`:** Sol = $\Gamma_{\text{orig}}$, Sağ = Telafili RGB. |
| **`OOG Mask`** | Sol = Telafi öncesi, Sağ = Telafi & Gamut Koruma sonrası sRGB gamut dışı (`Magenta`) ve kırpılma sınırı (`≥%99 Amber`) haritası. |

### 5.3 Senkronize Alt Skoplar & Akıllı Teşhis
- **CIE 1976 $(u', v')$ / CIE 1931 $(x, y)$:** 380–700 nm spektral at nalı, sRGB/P3/Rec.2020 gamut üçgenleri, Iso-$\Gamma$ konturları ve canlı videonun piksel renk bulutu.
- **360° Oklab Polar Vektörskob:** Videonun renk dağılımını Oklab düzleminde orijinal/telafili karşılaştırmalı gösterir.
- **Canlı $\Gamma$ Histogramı & Kuramsal Eğriler:** Karenin $\Gamma$ dağılımını, 360° ton bazlı Nayatani vs Hellwig 2022 eğrilerini ve $Y_{\text{comp}}$ profillerini çizer.
- **Akıllı Sahne Teşhis Paneli:** Düz Log çekim şüphesi, yüksek HK sıcak noktaları, sRGB/P3 gamut taşması ve cilt tonu yoğunluğunu otomatik algılar; her kartın üstündeki tek tıkla uygulama düğmesi doğrudan ilgili parametreyi ayarlayıp Resolve'a iletir.

### 5.4 Klavye Kısayolları & Pratik Kontroller
- **`B`:** Anında Bypass (`Strength = %0` ↔ önceki değer, canlı video akışı kesilmeden).
- **`F`:** `HK False-Color` ↔ `HK-Comp` geçişi.
- **`S`:** `Split A/B` karşılaştırmayı aç/kapat.
- **`Space`:** İmleç örnekleme noktasını kilitle/aç (belirli bir pikselin tüm renk uzayı değerlerini sabitleyerek sürgü ayarlamak için).
- **Sürgüye Çift Tıklama:** İlgili parametreyi anında fabrika varsayılanına sıfırlar.

---

## 6. Bilimsel Doğrulama ve Test Güvencesi

Chromance, `src/colorlab/validation/` altında **86 otomatik doğrulama testi** ile güvence altındadır:
- **Referans Parite (`reference_tests.py`):** `colour-science` kütüphanesi ile Nayatani (1997) VCC/VAC, sRGB matrisleri, IEC piecewise transfer eğrileri ve CIE $L^*$ ters dönüşüm eşleşmesi.
- **Sembolik İspat (`symbolic_tests.py`):** SymPy ile doğrudan XYZ $\to (u', v')$ özdeşliği, radyal ölçeklemede kromatisite değişmezliği, CIE $L^*$ $C^1$ sürekliliği ve Denklem 15 türetimi.
- **Sayısal & GPU Hassasiyet (`precision_tests.py`, `gamut_tests.py`):** `scipy.optimize.brentq` ile çözücü doğrulaması, 3D küp genelinde `float32` hassasiyet bütçesi (`< 0.1 LSB` @ 10-bit) ve sıfır gamut taşması kanıtı.
- **Hellwig 2022 & Araç Zinciri (`toolchain_tests.py`):** Hellwig (2022) yakınsama, SciPy korelasyon/RMSE ve SymPy DCTL C-kodu üretimi.
- **OpenFX, Metal/CPU & Canlı Akış (`ofx_tests.py`, `interface_tests.py`):** Gerçek OpenFX 1.4 C ABI yaşam döngüsü, 4 çalışma uzayı (`sRGB / Rec.709 / Linear / DWG`) False-Color round-trip uyumu (`< 2e-3`), `0.98–1.02` ölü bant, kırpılmasız Scene-Linear `RGBA16F` HDR akışı ve eşzamanlı seqlock stres testi.

---

## 7. Hızlı Kurulum ve Kullanım

```bash
# Tek tıkla / tek komutla tam kurulum (veya Finder'dan "Install Chromance.command" çift tıkla):
./install.sh

# Alternatif manuel adımlar:
./scripts/build_ofx_plugin.sh
./scripts/build_ofx_pkg.sh              # Çift tıklanabilir macOS .pkg kurulum paketi üretir
./scripts/build_macos_app.sh
open Chromance.app

# Tüm 86 bilimsel ve entegrasyon testini çalıştır:
.venv/bin/pytest -v
```

DaVinci Resolve **Color** sayfasında bir düğüme **Effects → Chromance → Chromance HK** sürüklediğinizde canlı 16:9 analiz, skoplar ve çift yönlü senkronizasyon otomatik olarak devreye girer.
