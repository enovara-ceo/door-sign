// Door Sign: a small window plus a menu bar item for switching the LED strip. It only calls ./sign, so that script stays the one source of truth.
// Build and install with ./build_app.sh
import Cocoa
import ServiceManagement

@MainActor
final class DoorSign: NSObject, NSApplicationDelegate {
    let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    let script = Bundle.main.object(forInfoDictionaryKey: "SignScript") as? String ?? ""
    var signs: [String] = []
    var busy = false
    var window: NSWindow?
    var current: String? {                       // the strip can't be asked what it is showing, so remember what we sent
        get { UserDefaults.standard.string(forKey: "current") }
        set { UserDefaults.standard.set(newValue, forKey: "current") }
    }

    func applicationDidFinishLaunching(_ note: Notification) {
        signs = sign(["list"]).out.split(separator: "\n").map(String.init)
        showWindow()
        // `open -a "Door Sign" --args meeting` switches straight away (for scripts and testing).
        if let arg = CommandLine.arguments.dropFirst().first(where: { !$0.hasPrefix("-") }) { show(arg) }
    }

    // Opening the app again (Finder, Spotlight, Launchpad) brings the window back.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        showWindow()
        return true
    }

    @objc func showWindow() {
        if window == nil {
            let w = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 260, height: 100), styleMask: [.titled, .closable], backing: .buffered, defer: false)
            w.title = "Door Sign"
            w.isReleasedWhenClosed = false          // closing just hides it; the app stays in the menu bar
            window = w
            refresh()
            w.center()
        }
        NSApp.activate(ignoringOtherApps: true)
        window?.makeKeyAndOrderFront(nil)
    }

    func title(_ name: String) -> String { name.replacingOccurrences(of: "_", with: " ").capitalized }
    func label(_ name: String) -> String { name == "off" ? "Turn Strip Off" : title(name) }

    func refresh(status: String? = nil) {
        item.button?.image = NSImage(systemSymbolName: "signpost.right.fill", accessibilityDescription: "Door sign")
        item.button?.imagePosition = .imageLeading
        item.button?.title = status ?? current.map(title) ?? ""
        let menu = NSMenu()
        menu.autoenablesItems = false
        for name in signs + ["off"] {
            if name == "off" { menu.addItem(.separator()) }
            let mi = NSMenuItem(title: label(name), action: #selector(picked(_:)), keyEquivalent: "")
            mi.target = self
            mi.representedObject = name
            mi.state = name == current ? .on : .off
            mi.isEnabled = !busy
            menu.addItem(mi)
        }
        menu.addItem(.separator())
        let show = NSMenuItem(title: "Show Window", action: #selector(showWindow), keyEquivalent: "")
        show.target = self
        menu.addItem(show)
        let login = NSMenuItem(title: "Start at Login", action: #selector(toggleLogin), keyEquivalent: "")
        login.target = self
        login.state = SMAppService.mainApp.status == .enabled ? .on : .off
        menu.addItem(login)
        menu.addItem(NSMenuItem(title: "Quit Door Sign", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"))
        item.menu = menu

        guard let w = window else { return }        // same choices as big buttons in the window
        let stack = NSStackView()
        stack.orientation = .vertical
        stack.spacing = 10
        stack.edgeInsets = NSEdgeInsets(top: 18, left: 20, bottom: 20, right: 20)
        let heading = NSTextField(labelWithString: status ?? current.map { "Door says: " + label($0) } ?? "Pick what the door says")
        heading.font = .boldSystemFont(ofSize: 13)
        stack.addArrangedSubview(heading)
        for name in signs + ["off"] {
            let b = NSButton(title: (name == current ? "✓  " : "") + label(name), target: self, action: #selector(pressed(_:)))
            b.identifier = NSUserInterfaceItemIdentifier(name)
            b.bezelStyle = .rounded
            b.controlSize = .large
            b.isEnabled = !busy
            b.widthAnchor.constraint(equalToConstant: 230).isActive = true
            stack.addArrangedSubview(b)
        }
        w.contentView = stack
        w.setContentSize(stack.fittingSize)
    }

    @objc func pressed(_ sender: NSButton) { show(sender.identifier!.rawValue) }

    @objc func picked(_ sender: NSMenuItem) { show(sender.representedObject as! String) }

    func show(_ wanted: String) {
        let name = signs.first { $0.contains(wanted) } ?? wanted
        busy = true
        refresh(status: "Sending…")
        DispatchQueue.global().async {
            let result = self.sign([name])
            DispatchQueue.main.async {
                self.busy = false
                if result.ok { self.current = name }
                self.refresh()
                if !result.ok {
                    UserDefaults.standard.set(result.out, forKey: "lastError")
                    self.alert("Couldn't reach the LED strip",
                               "Check that the strip is powered on and nearby, and that the iPixel Color app on your phone is closed (only one device can connect at a time).\n\n" + String(result.out.suffix(300)))
                }
            }
        }
    }

    @objc func toggleLogin() {
        do {
            if SMAppService.mainApp.status == .enabled { try SMAppService.mainApp.unregister() } else { try SMAppService.mainApp.register() }
        } catch { alert("Couldn't change Start at Login", error.localizedDescription) }
        refresh()
    }

    func alert(_ title: String, _ text: String) {
        let a = NSAlert()
        a.alertStyle = .warning
        a.messageText = title
        a.informativeText = text
        NSApp.activate(ignoringOtherApps: true)
        a.runModal()
    }

    nonisolated func sign(_ args: [String]) -> (ok: Bool, out: String) {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/zsh")
        p.arguments = [script] + args
        let pipe = Pipe()
        p.standardOutput = pipe
        p.standardError = pipe
        do { try p.run() } catch { return (false, error.localizedDescription) }
        let out = String(decoding: pipe.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
        p.waitUntilExit()
        return (p.terminationStatus == 0, out)
    }
}

MainActor.assumeIsolated {
    let app = NSApplication.shared
    let delegate = DoorSign()
    app.delegate = delegate
    app.setActivationPolicy(.accessory)
    app.run()
}
