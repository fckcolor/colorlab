import Cocoa
import Darwin
import WebKit

/// Native macOS Cocoa + WKWebView host for Chromance v3.14.
/// Features:
///   - App Nap disabled via ProcessInfo latency-critical activity token so
///     live video frames & OFX telemetry run uninterrupted in Alt-Tab!
///   - Always-on-Top (Floating) toggle via Cmd+Shift+T or in-app button.
///   - Clean child Python backend lifecycle with bounded shutdown on Cmd+Q.
private final class LockedBox<T>: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: T
    init(_ initial: T) { self.storage = initial }
    func set(_ value: T) {
        lock.lock()
        storage = value
        lock.unlock()
    }
    func get() -> T {
        lock.lock()
        defer { lock.unlock() }
        return storage
    }
}

@MainActor
final class ChromanceAppDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKScriptMessageHandler {
    private var window: NSWindow!
    private var webView: WKWebView!
    private var pythonProcess: Process?
    private var stderrPipe: Pipe?
    private var activityToken: NSObjectProtocol?
    private var serverPort: UInt16 = 8765
    private var serverURL: URL!
    private var pollTimer: Timer?
    private var pollAttempts: Int = 0
    private var isPollInFlight: Bool = false
    private let maxPollAttempts: Int = 180
    private var capturedStderr: String = ""
    private var isFloating: Bool = false
    private var floatMenuItem: NSMenuItem?
    private var exitConfirmed: Bool = false
    private var appLang: String = {
        let pref = Locale.preferredLanguages.first?.lowercased() ?? "en"
        return pref.hasPrefix("tr") ? "tr" : "en"
    }()

    private func L(_ en: String, _ tr: String) -> String {
        appLang == "tr" ? tr : en
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.appearance = NSAppearance(named: .darkAqua)

        // Disable macOS App Nap so live video scopes & OFX auto-sync never throttle in Alt-Tab
        activityToken = ProcessInfo.processInfo.beginActivity(
            options: [.userInitiatedAllowingIdleSystemSleep, .latencyCritical],
            reason: "Chromance Live Broadcast Monitor & DaVinci Resolve OFX Sync"
        )

        buildMenuBar()
        buildMainWindow()

        guard let projectRoot = resolveProjectRoot() else {
            showErrorPage(
                title: L("Project Directory Not Found", "Proje Dizini Bulunamadı"),
                detail: L(
                    "Could not find chromance_studio.py and .venv/bin/python.\nRun Chromance.app from the project root directory or set the CHROMANCE_ROOT environment variable.",
                    "chromance_studio.py ve .venv/bin/python bulunamadı.\nChromance.app dosyasını proje kök dizininde çalıştırın veya CHROMANCE_ROOT ortam değişkenini ayarlayın."
                )
            )
            return
        }

        serverPort = findFreeLocalPort() ?? 8765
        serverURL = URL(string: "http://127.0.0.1:\(serverPort)/")!

        showSplashPage()
        if startPythonBackend(projectRoot: projectRoot, port: serverPort) {
            beginHealthPolling()
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

    func windowShouldClose(_ sender: NSWindow) -> Bool {
        if exitConfirmed { return true }
        NSApp.terminate(nil)
        return false
    }

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        if exitConfirmed || pythonProcess == nil || pythonProcess?.isRunning == false {
            return .terminateNow
        }
        let alert = NSAlert()
        alert.messageText = L("Save settings before quitting?", "Çıkmadan önce ayarlar kaydedilsin mi?")
        alert.informativeText = L(
            "You can save your current Chromance settings with a timestamped backup, or quit without saving to start fresh with factory defaults next time.",
            "Mevcut Chromance ayarlarını kaydedip zaman damgalı yedek (backup) alabilir veya bir sonraki açılışta temiz fabrika ayarlarıyla başlamak için kaydetmeden çıkabilirsin."
        )
        alert.alertStyle = .informational
        alert.addButton(withTitle: L("Save & Backup", "Kaydet & Yedekle"))
        alert.addButton(withTitle: L("Quit Without Saving (Clean)", "Kaydetmeden Çık (Temiz)"))
        alert.addButton(withTitle: L("Cancel", "İptal"))

        let response = alert.runModal()
        switch response {
        case .alertFirstButtonReturn:
            let saved = callLocalBackendSync(path: "/api/session/save-backup", method: "POST")
            if saved == nil {
                let errAlert = NSAlert()
                errAlert.messageText = L("Backup Failed", "Yedek Kaydedilemedi")
                errAlert.informativeText = L(
                    "The local Chromance server did not respond to the backup request. Quit anyway?",
                    "Yerel Chromance sunucusu yedekleme isteğine yanıt vermedi. Yine de çıkmak istiyor musun?"
                )
                errAlert.alertStyle = .warning
                errAlert.addButton(withTitle: L("Cancel (Stay Open)", "İptal (Açık Kal)"))
                errAlert.addButton(withTitle: L("Quit Anyway", "Yine de Çık"))
                if errAlert.runModal() == .alertFirstButtonReturn {
                    return .terminateCancel
                }
            }
            exitConfirmed = true
            return .terminateNow
        case .alertSecondButtonReturn:
            _ = callLocalBackendSync(path: "/api/session/reset-clean", method: "POST")
            exitConfirmed = true
            return .terminateNow
        default:
            return .terminateCancel
        }
    }

    private func callLocalBackendSync(path: String, method: String = "POST") -> Data? {
        guard let url = URL(string: "http://127.0.0.1:\(serverPort)\(path)") else { return nil }
        var req = URLRequest(url: url)
        req.httpMethod = method
        req.setValue("http://127.0.0.1:\(serverPort)", forHTTPHeaderField: "Origin")
        let sem = DispatchSemaphore(value: 0)
        let box = LockedBox<Data?>(nil)
        let cfg = URLSessionConfiguration.ephemeral
        cfg.timeoutIntervalForRequest = 1.5
        let session = URLSession(configuration: cfg)
        let task = session.dataTask(with: req) { data, response, _ in
            if let http = response as? HTTPURLResponse, http.statusCode == 200 {
                box.set(data)
            }
            sem.signal()
        }
        task.resume()
        let waited = sem.wait(timeout: .now() + 1.8)
        if waited == .success {
            session.finishTasksAndInvalidate()
        } else {
            session.invalidateAndCancel()
        }
        return box.get()
    }

    func applicationWillTerminate(_ notification: Notification) {
        stopPythonBackend()
        if let token = activityToken {
            ProcessInfo.processInfo.endActivity(token)
            activityToken = nil
        }
    }

    // MARK: - WKScriptMessageHandler (JS <-> Native Always-on-Top)

    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.name == "chromance",
              let dict = message.body as? [String: Any],
              let action = dict["action"] as? String else { return }
        if action == "setFloating", let val = dict["value"] as? Bool {
            applyFloating(val)
        } else if action == "setLanguage", let langVal = dict["value"] as? String {
            let norm = langVal.lowercased().hasPrefix("tr") ? "tr" : "en"
            if norm != appLang {
                appLang = norm
                buildMenuBar()
                floatMenuItem?.state = isFloating ? .on : .off
            }
        } else if action == "exportLut",
                  let filename = dict["filename"] as? String,
                  let content = dict["content"] as? String {
            saveCubeLutWithPanel(defaultName: filename, content: content)
        }
    }

    private func saveCubeLutWithPanel(defaultName: String, content: String) {
        let safeBase = URL(fileURLWithPath: defaultName).lastPathComponent
        let cleanName = safeBase.isEmpty ? "chromance_hk.cube" : safeBase
        let panel = NSSavePanel()
        panel.title = L("Save Chromance 3D LUT (.cube)", "Chromance 3D LUT (.cube) Kaydet")
        panel.nameFieldStringValue = cleanName.hasSuffix(".cube") ? cleanName : "\(cleanName).cube"
        panel.canCreateDirectories = true
        panel.directoryURL = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
        panel.beginSheetModal(for: window) { response in
            guard response == .OK, let dest = panel.url else { return }
            do {
                try content.write(to: dest, atomically: true, encoding: .utf8)
            } catch {
                let errAlert = NSAlert()
                errAlert.messageText = self.L("Failed to Save LUT", "LUT Kaydedilemedi")
                errAlert.informativeText = error.localizedDescription
                errAlert.alertStyle = .warning
                errAlert.runModal()
            }
        }
    }

    // MARK: - WKNavigationDelegate

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        let nsErr = error as NSError
        if nsErr.domain == NSURLErrorDomain && nsErr.code == NSURLErrorCancelled { return }
        showErrorPage(title: L("Failed to Load Studio UI", "Arayüz Yüklenemedi"), detail: error.localizedDescription)
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        let nsErr = error as NSError
        if nsErr.domain == NSURLErrorDomain && nsErr.code == NSURLErrorCancelled { return }
        showErrorPage(title: L("Navigation Error", "Gezinme Hatası"), detail: error.localizedDescription)
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        if let url = serverURL {
            webView.load(URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData))
        }
    }

    private func applyFloating(_ enabled: Bool) {
        isFloating = enabled
        window.level = enabled ? .floating : .normal
        floatMenuItem?.state = enabled ? .on : .off
        webView.evaluateJavaScript("window.__chromanceSetFloatUI && window.__chromanceSetFloatUI(\(enabled ? "true" : "false"));", completionHandler: nil)
    }

    // MARK: - Window & Menu Bar

    private func buildMainWindow() {
        let rect = NSRect(x: 0, y: 0, width: 1500, height: 940)
        window = NSWindow(
            contentRect: rect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered,
            defer: false
        )
        window.title = "Chromance — Live HK Broadcast Monitor"
        window.titlebarAppearsTransparent = false
        window.backgroundColor = NSColor(calibratedRed: 0.039, green: 0.051, blue: 0.071, alpha: 1.0)
        window.minSize = NSSize(width: 1180, height: 740)
        window.collectionBehavior = [.managed, .fullScreenPrimary]
        window.delegate = self
        window.center()

        let ucc = WKUserContentController()
        ucc.add(self, name: "chromance")

        let config = WKWebViewConfiguration()
        config.userContentController = ucc
        config.preferences.setValue(true, forKey: "developerExtrasEnabled")

        webView = WKWebView(frame: window.contentView!.bounds, configuration: config)
        webView.autoresizingMask = [.width, .height]
        webView.navigationDelegate = self
        webView.setValue(false, forKey: "drawsBackground")
        webView.allowsBackForwardNavigationGestures = false

        window.contentView?.addSubview(webView)
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    private func buildMenuBar() {
        let mainMenu = NSMenu()

        // App Menu
        let appItem = NSMenuItem()
        let appMenu = NSMenu(title: "Chromance")
        appMenu.addItem(withTitle: L("About Chromance", "Chromance Hakkında"), action: #selector(showAbout), keyEquivalent: "")
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: L("Hide Chromance", "Chromance'ı Gizle"), action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: L("Quit Chromance", "Chromance'tan Çık"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appItem.submenu = appMenu
        mainMenu.addItem(appItem)

        // File / Backup Menu
        let fileItem = NSMenuItem()
        let fileMenu = NSMenu(title: L("File", "Dosya"))
        fileMenu.addItem(NSMenuItem(title: L("Save Settings & Backup", "Ayarları Kaydet & Yedek (Backup) Al"), action: #selector(saveBackupNow), keyEquivalent: "s"))
        let restoreItem = NSMenuItem(title: L("Restore Latest Backup", "Son Yedeği Geri Yükle"), action: #selector(restoreLatestBackup), keyEquivalent: "r")
        restoreItem.keyEquivalentModifierMask = [.command, .shift]
        fileMenu.addItem(restoreItem)
        fileMenu.addItem(.separator())
        fileMenu.addItem(NSMenuItem(title: L("Open Backup Folder in Finder", "Yedek Klasörünü Finder'da Aç"), action: #selector(openBackupFolder), keyEquivalent: ""))
        fileItem.submenu = fileMenu
        mainMenu.addItem(fileItem)

        // Edit Menu (enables standard Cmd+C/V/X/A inside WKWebView inputs)
        let editItem = NSMenuItem()
        let editMenu = NSMenu(title: L("Edit", "Düzen"))
        editMenu.addItem(withTitle: L("Cut", "Kes"), action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        editMenu.addItem(withTitle: L("Copy", "Kopyala"), action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        editMenu.addItem(withTitle: L("Paste", "Yapıştır"), action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        editMenu.addItem(withTitle: L("Select All", "Tümünü Seç"), action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        editItem.submenu = editMenu
        mainMenu.addItem(editItem)

        // View Menu
        let viewItem = NSMenuItem()
        let viewMenu = NSMenu(title: L("View", "Görünüm"))
        viewMenu.addItem(NSMenuItem(title: L("Reload Studio", "Stüdyoyu Yenile"), action: #selector(reloadStudio), keyEquivalent: "r"))
        viewMenu.addItem(.separator())
        let floatItem = NSMenuItem(title: L("Always on Top", "Her Zaman Üstte (Always on Top)"), action: #selector(toggleFloatingMenu), keyEquivalent: "t")
        floatItem.keyEquivalentModifierMask = [.command, .shift]
        viewMenu.addItem(floatItem)
        floatMenuItem = floatItem
        viewMenu.addItem(.separator())
        viewMenu.addItem(NSMenuItem(title: L("Zoom In", "Yakınlaştır"), action: #selector(zoomIn), keyEquivalent: "+"))
        viewMenu.addItem(NSMenuItem(title: L("Zoom Out", "Uzaklaştır"), action: #selector(zoomOut), keyEquivalent: "-"))
        viewMenu.addItem(NSMenuItem(title: L("Actual Size", "Gerçek Boyut"), action: #selector(zoomReset), keyEquivalent: "0"))
        viewMenu.addItem(.separator())
        let browserItem = NSMenuItem(title: L("Open in Browser", "Tarayıcıda Aç"), action: #selector(openInBrowser), keyEquivalent: "b")
        browserItem.keyEquivalentModifierMask = [.command, .shift]
        viewMenu.addItem(browserItem)
        viewMenu.addItem(.separator())
        let fullScreen = NSMenuItem(title: L("Toggle Full Screen", "Tam Ekran"), action: #selector(NSWindow.toggleFullScreen(_:)), keyEquivalent: "f")
        fullScreen.keyEquivalentModifierMask = [.command, .control]
        viewMenu.addItem(fullScreen)
        viewItem.submenu = viewMenu
        mainMenu.addItem(viewItem)

        // Window Menu
        let winItem = NSMenuItem()
        let winMenu = NSMenu(title: L("Window", "Pencere"))
        winMenu.addItem(withTitle: L("Minimize", "Küçült"), action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
        winMenu.addItem(withTitle: L("Zoom", "Büyüt"), action: #selector(NSWindow.performZoom(_:)), keyEquivalent: "")
        winMenu.addItem(withTitle: L("Close", "Kapat"), action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        winItem.submenu = winMenu
        mainMenu.addItem(winItem)

        NSApp.mainMenu = mainMenu
        NSApp.windowsMenu = winMenu
    }

    @objc private func showAbout() {
        let ver = (Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String) ?? "3.14.0"
        let alert = NSAlert()
        alert.messageText = "Chromance v\(ver)"
        alert.informativeText = "Real-Time Helmholtz-Kohlrausch (Nayatani 1997 & Hellwig 2022) Live Broadcast Monitor & OpenFX Studio.\nApple Silicon Metal GPU + 10-bit RGB10A2 / Scene-Linear RGBA16F + Native Cocoa + Python colorlab."
        alert.alertStyle = .informational
        alert.runModal()
    }

    @objc private func saveBackupNow() {
        guard let data = callLocalBackendSync(path: "/api/session/save-backup", method: "POST") else {
            let errAlert = NSAlert()
            errAlert.messageText = L("Backup Failed", "Yedek Kaydedilemedi")
            errAlert.informativeText = L(
                "The local Chromance server did not respond. Please try again once the studio is ready.",
                "Yerel Chromance sunucusu yanıt vermedi. Stüdyo hazır olduğunda tekrar deneyin."
            )
            errAlert.alertStyle = .warning
            errAlert.runModal()
            return
        }
        var detail = L("Settings backed up to ~/.chromance/backups/.", "Ayarlar ~/.chromance/backups/ klasörüne yedeklendi.")
        if let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let name = obj["backup_name"] as? String {
            detail = L(
                "Backup created:\n\(name)\n\nLocation: ~/.chromance/backups/",
                "Yedek dosyası oluşturuldu:\n\(name)\n\nKonum: ~/.chromance/backups/"
            )
        }
        let alert = NSAlert()
        alert.messageText = L("Backup Saved", "Yedek (Backup) Kaydedildi")
        alert.informativeText = detail
        alert.alertStyle = .informational
        alert.runModal()
    }

    @objc private func restoreLatestBackup() {
        webView.evaluateJavaScript("window.__chromanceRestoreLatestBackup && window.__chromanceRestoreLatestBackup();", completionHandler: nil)
    }

    @objc private func openBackupFolder() {
        let dir = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".chromance/backups", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        NSWorkspace.shared.open(dir)
    }

    @objc private func toggleFloatingMenu() {
        applyFloating(!isFloating)
    }

    @objc private func reloadStudio() {
        if let url = serverURL {
            webView.load(URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData))
        }
    }

    @objc private func zoomIn() { webView.pageZoom = min(2.0, webView.pageZoom + 0.1) }
    @objc private func zoomOut() { webView.pageZoom = max(0.6, webView.pageZoom - 0.1) }
    @objc private func zoomReset() { webView.pageZoom = 1.0 }
    @objc private func openInBrowser() { if let url = serverURL { NSWorkspace.shared.open(url) } }

    // MARK: - Project & Port Resolution

    private func resolveProjectRoot() -> URL? {
        let fm = FileManager.default
        var candidates: [URL] = []
        if let envRoot = ProcessInfo.processInfo.environment["CHROMANCE_ROOT"], !envRoot.isEmpty {
            candidates.append(URL(fileURLWithPath: envRoot, isDirectory: true))
        }
        let bundleDir = Bundle.main.bundleURL.deletingLastPathComponent()
        candidates.append(bundleDir)
        candidates.append(bundleDir.deletingLastPathComponent())
        candidates.append(URL(fileURLWithPath: fm.currentDirectoryPath, isDirectory: true))

        for dir in candidates {
            let py = dir.appendingPathComponent(".venv/bin/python")
            let script = dir.appendingPathComponent("chromance_studio.py")
            if fm.isExecutableFile(atPath: py.path) && fm.fileExists(atPath: script.path) {
                return dir
            }
        }
        return nil
    }

    private func findFreeLocalPort() -> UInt16? {
        let fd = Darwin.socket(AF_INET, SOCK_STREAM, 0)
        guard fd >= 0 else { return nil }
        defer { Darwin.close(fd) }

        var addr = sockaddr_in()
        addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        addr.sin_family = sa_family_t(AF_INET)
        addr.sin_port = 0
        addr.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))

        let bindResult = withUnsafePointer(to: &addr) { ptr in
            ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { sockPtr in
                Darwin.bind(fd, sockPtr, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        guard bindResult == 0 else { return nil }

        var boundAddr = sockaddr_in()
        var len = socklen_t(MemoryLayout<sockaddr_in>.size)
        let nameResult = withUnsafeMutablePointer(to: &boundAddr) { ptr in
            ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { sockPtr in
                Darwin.getsockname(fd, sockPtr, &len)
            }
        }
        guard nameResult == 0 else { return nil }
        return UInt16(bigEndian: boundAddr.sin_port)
    }

    // MARK: - Managed Python Backend Lifecycle

    @discardableResult
    private func startPythonBackend(projectRoot: URL, port: UInt16) -> Bool {
        let proc = Process()
        proc.executableURL = projectRoot.appendingPathComponent(".venv/bin/python")
        proc.currentDirectoryURL = projectRoot
        proc.arguments = [
            projectRoot.appendingPathComponent("chromance_studio.py").path,
            "--port", String(port),
            "--no-browser",
        ]

        var env = ProcessInfo.processInfo.environment
        let mplCache = FileManager.default.temporaryDirectory
            .appendingPathComponent("chromance_mpl_cache", isDirectory: true)
        try? FileManager.default.createDirectory(at: mplCache, withIntermediateDirectories: true)
        env["MPLCONFIGDIR"] = mplCache.path
        env["PYTHONUNBUFFERED"] = "1"
        proc.environment = env

        let pipe = Pipe()
        proc.standardError = pipe
        proc.standardOutput = FileHandle.nullDevice
        stderrPipe = pipe

        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            if data.isEmpty {
                // EOF reached: clear handler immediately to prevent 100% CPU kqueue spin!
                handle.readabilityHandler = nil
                return
            }
            let chunk = String(decoding: data, as: UTF8.self)
            Task { @MainActor [weak self] in
                guard let self else { return }
                self.capturedStderr.append(chunk)
                if self.capturedStderr.count > 32_768 {
                    self.capturedStderr = String(self.capturedStderr.suffix(32_768))
                }
            }
        }

        do {
            try proc.run()
            pythonProcess = proc
            return true
        } catch {
            pipe.fileHandleForReading.readabilityHandler = nil
            showErrorPage(title: L("Failed to Launch Chromance Engine", "Chromance Motoru Başlatılamadı"), detail: error.localizedDescription)
            return false
        }
    }

    private func stopPythonBackend() {
        pollTimer?.invalidate()
        pollTimer = nil
        isPollInFlight = false
        stderrPipe?.fileHandleForReading.readabilityHandler = nil
        try? stderrPipe?.fileHandleForReading.close()
        stderrPipe = nil
        if let proc = pythonProcess, proc.isRunning {
            proc.terminate()
            let deadline = Date().addingTimeInterval(1.8)
            while proc.isRunning && Date() < deadline {
                Thread.sleep(forTimeInterval: 0.025)
            }
            if proc.isRunning {
                Darwin.kill(proc.processIdentifier, SIGKILL)
                let killDeadline = Date().addingTimeInterval(0.3)
                while proc.isRunning && Date() < killDeadline {
                    Thread.sleep(forTimeInterval: 0.02)
                }
            }
        }
        pythonProcess = nil
    }

    private func beginHealthPolling() {
        let healthURL = URL(string: "http://127.0.0.1:\(serverPort)/api/init")!
        pollAttempts = 0
        isPollInFlight = false

        pollTimer = Timer.scheduledTimer(withTimeInterval: 0.12, repeats: true) { [weak self] _ in
            Task { @MainActor [weak self] in
                guard let self else { return }
                self.pollAttempts += 1

                if let proc = self.pythonProcess, !proc.isRunning {
                    self.pollTimer?.invalidate()
                    self.pollTimer = nil
                    self.showErrorPage(
                        title: self.L("Python Engine Stopped", "Python Motoru Durdu"),
                        detail: self.capturedStderr.isEmpty
                            ? self.L("Exit code: \(proc.terminationStatus)", "Çıkış kodu: \(proc.terminationStatus)")
                            : self.capturedStderr
                    )
                    return
                }

                if self.pollAttempts > self.maxPollAttempts {
                    self.pollTimer?.invalidate()
                    self.pollTimer = nil
                    self.showErrorPage(
                        title: self.L("Server Timeout", "Sunucu Zaman Aşımı"),
                        detail: self.L(
                            "The local color engine did not respond within 22 seconds.\n\n\(self.capturedStderr)",
                            "Yerel renk motoru 22 saniye içinde yanıt vermedi.\n\n\(self.capturedStderr)"
                        )
                    )
                    return
                }

                if self.isPollInFlight { return }
                self.isPollInFlight = true

                var req = URLRequest(url: healthURL)
                req.timeoutInterval = 0.5
                URLSession.shared.dataTask(with: req) { [weak self] _, response, _ in
                    let ready = (response as? HTTPURLResponse)?.statusCode == 200
                    Task { @MainActor [weak self] in
                        guard let self else { return }
                        self.isPollInFlight = false
                        if ready && self.pollTimer != nil {
                            self.pollTimer?.invalidate()
                            self.pollTimer = nil
                            self.webView.load(URLRequest(url: self.serverURL))
                        }
                    }
                }.resume()
            }
        }
    }

    // MARK: - Splash & Error Pages

    private func showSplashPage() {
        let html = """
        <!DOCTYPE html>
        <html><head><meta charset="utf-8"><style>
          body { margin:0; height:100vh; display:flex; align-items:center; justify-content:center;
                 background:#0a0d12; color:#edf2f8; font-family:-apple-system,system-ui,sans-serif; }
          .box { text-align:center; }
          .ring { width:58px; height:58px; border-radius:50%; margin:0 auto 18px;
                  border:4px solid #202736; border-top-color:#4ea1ff;
                  animation:spin 0.85s linear infinite; }
          @keyframes spin { to { transform:rotate(360deg); } }
          h1 { font-size:22px; margin:0 0 6px; letter-spacing:0.6px; font-weight:700; }
          p { font-size:12px; color:#7f8da3; margin:0; font-family:Menlo,monospace; }
        </style></head><body>
          <div class="box">
            <div class="ring"></div>
            <h1>Chromance</h1>
            <p>\(L("Starting Live HK Broadcast Monitor · colorlab · SymPy · SciPy...", "Live HK Broadcast Monitor · colorlab · SymPy · SciPy başlatılıyor..."))</p>
          </div>
        </body></html>
        """
        webView.loadHTMLString(html, baseURL: nil)
    }

    private func showErrorPage(title: String, detail: String) {
        let escapeHtml: (String) -> String = { raw in
            raw
                .replacingOccurrences(of: "&", with: "&amp;")
                .replacingOccurrences(of: "<", with: "&lt;")
                .replacingOccurrences(of: ">", with: "&gt;")
        }
        let escapedTitle = escapeHtml(title)
        let escaped = escapeHtml(detail)
        let html = """
        <!DOCTYPE html>
        <html><head><meta charset="utf-8"><style>
          body { margin:0; padding:48px; background:#0a0d12; color:#edf2f8;
                 font-family:-apple-system,system-ui,sans-serif; }
          h1 { color:#ff5c66; font-size:20px; }
          pre { background:#161b25; border:1px solid #262f40; border-radius:8px;
                padding:16px; color:#cbd5e1; font-family:Menlo,monospace; font-size:12px;
                white-space:pre-wrap; overflow:auto; }
        </style></head><body>
          <h1>\(escapedTitle)</h1>
          <pre>\(escaped)</pre>
        </body></html>
        """
        webView.loadHTMLString(html, baseURL: nil)
    }
}

// Entrypoint
MainActor.assumeIsolated {
    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    let delegate = ChromanceAppDelegate()
    app.delegate = delegate
    app.run()
}
