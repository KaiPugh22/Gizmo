// BC-EYE.app - a native window over the two bench tools.
//
// It runs tools/flash.py and tools/calibrate.py as subprocesses and streams their output
// into a log pane. It deliberately owns no logic of its own: every decision that matters
// (which forehead channel leads, whether a fit is good enough, whether an environment is
// a one-way door) stays in the Python, so the window and the terminal can never disagree
// about what the hardware is doing. The one thing the window adds is the review step -
// a fit is recorded, shown, and only written to flash on a click.
//
// Built by tools/make_app.sh with swiftc. There is no Xcode project; the bundle's
// Info.plist carries the paths to this checkout and its virtualenv under the keys
// BCEyeProject and BCEyePython.
//
// See REFERENCE.md, "Flashing" and REFERENCE.md, "Calibration and the seat check".

import AppKit
import SwiftUI

// MARK: - Where everything lives

struct Paths {
    let project: String
    let python: String

    static func resolve() -> Paths {
        let info = Bundle.main.infoDictionary ?? [:]
        let project = (info["BCEyeProject"] as? String) ?? ""
        let python = (info["BCEyePython"] as? String) ?? "/usr/bin/python3"
        return Paths(project: project, python: python)
    }

    var isUsable: Bool {
        !project.isEmpty
            && FileManager.default.fileExists(atPath: project + "/tools/flash.py")
    }
}

// A GUI launched from Finder inherits a bare PATH, so anything a tool shells out to by
// name - ffmpeg for the webcam capture, git for the build - is simply not found. That
// failure looks like a broken tool rather than a missing PATH, so set one explicitly.
let toolPath = [
    "/opt/homebrew/bin", "/usr/local/bin",
    NSHomeDirectory() + "/.local/bin",
    "/usr/bin", "/bin", "/usr/sbin", "/sbin",
].joined(separator: ":")

// MARK: - Board status, as the Python reports it

struct Environment: Decodable, Hashable {
    let name: String
    let title: String
    let usb: Bool
    let note: String
    let danger: String?
}

struct BoardStatus: Decodable {
    let connected: Bool
    let bootloader: Bool
    let built: String?
    let calFromFlash: Bool
    let cal: [String: Double]
    let ports: [String]
    let environments: [Environment]

    enum CodingKeys: String, CodingKey {
        case connected, bootloader, built, ports, environments
        case calFromFlash = "cal_from_flash"
        case cal
    }

    static let unknown = BoardStatus(connected: false, bootloader: false, built: nil,
                                     calFromFlash: false, cal: [:], ports: [],
                                     environments: [])
}

struct FitFile: Decodable {
    let values: [String: Double]
    let current: [String: Double]
    let report: Report

    struct Report: Decodable {
        let closure: Closure?
        let blinks: Blinks?
        let gaze: Gaze?

        struct Closure: Decodable {
            let hits: Int
            let of: Int
            let falseFires: Int
            let latency: Double?
            let channel: Int
            enum CodingKeys: String, CodingKey {
                case hits, of, channel
                case falseFires = "false"
                case latency = "latency_s"
            }
        }
        struct Blinks: Decodable {
            let recall: Double
            let precision: Double
            let f1: Double
            let truth: Int
            let rate: Double
            enum CodingKeys: String, CodingKey {
                case recall, precision, f1, truth
                case rate = "rate_per_min"
            }
        }
        struct Gaze: Decodable {
            let skipped: String?
            let sweeps: Int?
        }
    }
}

// MARK: - Running a tool

@MainActor
final class Runner: ObservableObject {
    // One per APP, not one per window. A window's @StateObject dies with the window,
    // and Foundation does not kill a Process when it is released - the child is
    // reparented to launchd and carries on. So closing the window used to orphan a
    // running flash, and reopening it from the Dock gave a clean-looking window whose
    // Flash button was live. Two concurrent uploads is exactly the state whose recovery
    // needs the J18 jumper.
    static let shared = Runner()

    @Published var log: String = ""
    @Published var running: String? = nil          // the label of what is running
    @Published var lastExit: Int32? = nil

    // The pending calibration review lives here too, for the same reason: a fit that
    // landed while the window was shut is still reachable when it reopens.
    @Published var fit: FitFile? = nil
    @Published var fitPath: String = ""

    private var process: Process?
    private var quitWhenDone = false

    var isRunning: Bool { running != nil }

    func append(_ text: String) {
        log += text
        // Bounded, or a long build makes the text view crawl.
        if log.count > 400_000 {
            log = String(log.suffix(300_000))
        }
    }

    func clear() {
        log = ""
        lastExit = nil
    }

    func cancel() {
        // SIGINT, not SIGKILL: flash.py and calibrate.py both treat it as "stop" and the
        // Python gets a chance to close the serial port. Killing outright leaves the port
        // held until the OS reaps it, and the next run then cannot open the board.
        guard let process, process.isRunning else { return }
        append("\n  [cancelling...]\n")
        process.interrupt()
    }

    /// Cmd-Q while a tool is running: stop it first, then let the quit through.
    func cancelThenQuit() -> NSApplication.TerminateReply {
        guard let process, process.isRunning else { return .terminateNow }
        append("\n  [quitting - stopping the tool first...]\n")
        quitWhenDone = true
        process.interrupt()
        return .terminateCancel
    }

    /// Run a tool, streaming its output. `onFinish` gets the exit code on the main actor.
    ///
    /// `stdinText` is written to the child and the pipe then closed. It exists for one
    /// case: flash.py's one-way-door gate asks for the environment name on stdin and
    /// deliberately ignores --yes, and a Finder-launched app gives its children
    /// /dev/null - so input() hit EOF, flash.py cancelled, and the log pane cheerfully
    /// said "finished". Feeding the name the user typed into the sheet means the GUI's
    /// confirmation IS the Python's confirmation, rather than a second implementation of
    /// the same gate that could drift from it.
    func run(_ paths: Paths, label: String, args: [String],
             stdinText: String? = nil,
             onFinish: ((Int32) -> Void)? = nil) {
        guard !isRunning else { return }
        running = label
        lastExit = nil

        let task = Process()
        task.executableURL = URL(fileURLWithPath: paths.python)
        task.arguments = args
        task.currentDirectoryURL = URL(fileURLWithPath: paths.project)
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = toolPath
        // Unbuffered, or the log pane sits empty through a 30 s build and then dumps
        // everything at once - which reads as a hang.
        env["PYTHONUNBUFFERED"] = "1"
        task.environment = env

        let pipe = Pipe()
        task.standardOutput = pipe
        task.standardError = pipe

        let input = Pipe()
        task.standardInput = input
        self.process = task

        pipe.fileHandleForReading.readabilityHandler = { handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            let text = String(decoding: data, as: UTF8.self)
            Task { @MainActor in self.append(text) }
        }

        task.terminationHandler = { finished in
            pipe.fileHandleForReading.readabilityHandler = nil
            let status = finished.terminationStatus
            // Release the UI FIRST. readToEnd below waits for every process holding the
            // write end, not just for buffered bytes - and pio's compilers inherit it -
            // so running it on the main actor parked the one actor that could re-enable
            // the buttons. Measured at 6 s with a trivial orphan; a build is worse.
            Task { @MainActor in
                self.running = nil
                self.lastExit = status
                self.process = nil
                onFinish?(status)
                if self.quitWhenDone {
                    self.quitWhenDone = false
                    NSApp.reply(toApplicationShouldTerminate: true)
                }
            }
            // Still on the background queue: an orphan delays only this drain.
            if let rest = try? pipe.fileHandleForReading.readToEnd(), !rest.isEmpty {
                let text = String(decoding: rest, as: UTF8.self)
                Task { @MainActor in self.append(text) }
            }
        }

        do {
            append("$ \(args.joined(separator: " "))\n")
            try task.run()
            // After run(), or the child has no reader yet and a big write could block.
            if let stdinText {
                try? input.fileHandleForWriting.write(contentsOf: Data(stdinText.utf8))
            }
            try? input.fileHandleForWriting.close()
        } catch {
            append("  could not start \(paths.python): \(error.localizedDescription)\n")
            running = nil
            lastExit = -1
            process = nil
        }
    }
}

func note(_ text: String) {
    FileHandle.standardError.write(Data(("bceye: " + text + "\n").utf8))
}

enum ReadOutcome {
    case ok(BoardStatus)
    case toolFailed(String)
}

/// A short read that does not go through the log pane.
@MainActor
func readStatus(_ paths: Paths) async -> ReadOutcome {
    await withCheckedContinuation { continuation in
        DispatchQueue.global().async {
            let task = Process()
            task.executableURL = URL(fileURLWithPath: paths.python)
            task.arguments = ["tools/flash.py", "--verify", "--json"]
            task.currentDirectoryURL = URL(fileURLWithPath: paths.project)
            var env = ProcessInfo.processInfo.environment
            env["PATH"] = toolPath
            task.environment = env
            let out = Pipe()
            let err = Pipe()
            task.standardOutput = out
            task.standardError = err
            do { try task.run() } catch {
                note("could not run \(paths.python): \(error.localizedDescription)")
                continuation.resume(
                    returning: .toolFailed("could not run \(paths.python)"))
                return
            }
            let data = (try? out.fileHandleForReading.readToEnd()) ?? Data()
            let errData = (try? err.fileHandleForReading.readToEnd()) ?? Data()
            task.waitUntilExit()
            do {
                let decoded = try JSONDecoder().decode(BoardStatus.self, from: data)
                note("status: connected=\(decoded.connected) "
                     + "built=\(decoded.built ?? "nil") "
                     + "cal_from_flash=\(decoded.calFromFlash) "
                     + "fields=\(decoded.cal.count) envs=\(decoded.environments.count)")
                continuation.resume(returning: .ok(decoded))
            } catch {
                // Distinguish "the board is not there" from "the reader did not work" -
                // rendering both as "Not connected" sent you looking at the cable when
                // the problem was the interpreter path.
                let stderrText = String(decoding: errData, as: UTF8.self)
                    .trimmingCharacters(in: .whitespacesAndNewlines)
                note("could not parse status (exit \(task.terminationStatus)): \(error)")
                if !stderrText.isEmpty { note("tool stderr: \(stderrText)") }
                let detail = stderrText.isEmpty
                    ? "flash.py --verify --json gave nothing readable"
                    : String(stderrText.suffix(200))
                continuation.resume(returning: .toolFailed(detail))
            }
        }
    }
}

// MARK: - Small pieces

struct Card<Content: View>: View {
    let title: String
    @ViewBuilder var content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(title.uppercased())
                .font(.system(size: 10, weight: .semibold))
                .tracking(0.8)
                .foregroundStyle(.secondary)
            content
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 10).fill(.quaternary.opacity(0.4)))
    }
}

struct Field: View {
    let label: String
    let value: String
    var tint: Color? = nil

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            Text(label)
                .font(.system(size: 11))
                .foregroundStyle(.secondary)
                .frame(width: 92, alignment: .trailing)
            Text(value)
                .font(.system(size: 11, design: .monospaced))
                .foregroundStyle(tint ?? .primary)
                .textSelection(.enabled)
            Spacer(minLength: 0)
        }
    }
}

struct Dot: View {
    let ok: Bool
    let warn: Bool
    var body: some View {
        Circle()
            .fill(warn ? Color.orange : (ok ? Color.green : Color.secondary))
            .frame(width: 8, height: 8)
    }
}

// MARK: - The window

struct ContentView: View {
    let paths = Paths.resolve()
    @StateObject private var runner = Runner.shared
    @State private var status: BoardStatus = .unknown
    @State private var readerError: String? = nil
    @State private var refreshing = false
    @State private var selectedEnv: String = "bc_eye"
    @State private var quick = false
    @State private var skipCamera = false

    @State private var wornSheet = false
    @State private var wornTyped = ""
    @State private var sweepAlert = false

    private var environments: [Environment] {
        status.environments.isEmpty
            ? [Environment(name: "bc_eye", title: "Bench console", usb: true,
                           note: "Reconnect the board to read the list from it.",
                           danger: nil)]
            : status.environments
    }

    private var chosen: Environment? {
        environments.first { $0.name == selectedEnv }
    }

    /// Anything that opens the board's serial port must wait for anything else that has
    /// it. The port is not exclusive - neither tool takes TIOCEXCL or a lock - so a
    /// second open just succeeds and the two interleave on the same stream.
    private var busy: Bool { runner.isRunning || refreshing }

    var body: some View {
        VStack(spacing: 12) {
            if !paths.isUsable {
                Text("This app does not know where the project is. Re-run tools/make_app.sh.")
                    .font(.system(size: 11))
                    .foregroundStyle(.red)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            statusCard
            HStack(alignment: .top, spacing: 12) {
                flashCard
                calibrateCard
            }
            logPane
        }
        .padding(14)
        .frame(minWidth: 740, minHeight: 620)
        .task { await refresh() }
        .sheet(isPresented: $wornSheet) { wornConfirm }
        .sheet(item: Binding(get: { runner.fit.map { FitBox(file: $0) } },
                             set: { if $0 == nil { runner.fit = nil } })) { box in
            fitReview(box.file)
        }
        .alert("This build moves a servo from boot", isPresented: $sweepAlert) {
            Button("Cancel", role: .cancel) {}
            Button("Flash it") { startFlash(force: true) }
        } message: {
            Text(chosen?.danger ?? "")
        }
    }

    // ---------------------------------------------------------------- status

    private var statusCard: some View {
        Card(title: "board") {
            HStack(alignment: .top) {
                VStack(alignment: .leading, spacing: 6) {
                    HStack(spacing: 8) {
                        Dot(ok: status.connected && !status.bootloader,
                            warn: status.bootloader)
                        Text(headline)
                            .font(.system(size: 13, weight: .medium))
                    }
                    if let why = readerError {
                        Field(label: "problem", value: why, tint: .red)
                    }
                    Field(label: "port",
                          value: status.ports.first ?? "none")
                    Field(label: "firmware",
                          value: status.built ?? (status.bootloader
                                                  ? "none - bootloader only"
                                                  : "did not answer"),
                          tint: status.built == nil ? .orange : nil)
                    Field(label: "calibration", value: calSummary,
                          tint: status.connected && !status.calFromFlash ? .orange : nil)
                    if !status.cal.isEmpty {
                        Field(label: "", value: calDetail)
                    }
                }
                Spacer()
                Button {
                    Task { await refresh() }
                } label: {
                    if refreshing {
                        ProgressView().controlSize(.small)
                    } else {
                        Text("Refresh")
                    }
                }
                .disabled(refreshing || runner.isRunning)
            }
        }
    }

    private var headline: String {
        if readerError != nil { return "Could not read the board" }
        if !status.connected { return "Not connected" }
        if status.bootloader { return "In the bootloader - no firmware running" }
        if status.built == nil { return "Connected, but nothing answered" }
        return "Connected"
    }

    private var calSummary: String {
        guard status.connected, !status.cal.isEmpty else { return "unknown" }
        return status.calFromFlash ? "saved set, from flash" : "compiled defaults"
    }

    private var calDetail: String {
        let keys = ["blink_k", "eyes_quiet_uv", "frontal_primary"]
        let parts = keys.compactMap { key -> String? in
            guard let v = status.cal[key] else { return nil }
            if key == "frontal_primary" {
                return "leads \(v < 0.5 ? "AF7" : "AF8")"
            }
            return "\(key)=\(fmt(v))"
        }
        return parts.joined(separator: "   ")
    }

    private func refresh() async {
        guard paths.isUsable else { return }
        // Not a harmless read: flash.py --verify writes `ver` and `tune` into the port,
        // which would inject console commands into a capture blink_capture is reading.
        guard !runner.isRunning else { return }
        refreshing = true
        switch await readStatus(paths) {
        case .ok(let fresh):
            readerError = nil
            status = fresh
            if !fresh.environments.contains(where: { $0.name == selectedEnv }),
               let first = fresh.environments.first {
                selectedEnv = first.name
            }
        case .toolFailed(let why):
            readerError = why
            status = .unknown
        }
        refreshing = false
    }

    // ---------------------------------------------------------------- flash

    private var flashCard: some View {
        Card(title: "flash") {
            Picker("", selection: $selectedEnv) {
                ForEach(environments, id: \.name) { env in
                    Text(env.title).tag(env.name)
                }
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            .disabled(busy)

            Text(chosen?.note ?? "")
                .font(.system(size: 10))
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)

            if let danger = chosen?.danger {
                HStack(alignment: .top, spacing: 6) {
                    Image(systemName: chosen?.usb == false
                          ? "exclamationmark.triangle.fill" : "exclamationmark.circle")
                    Text(danger.replacingOccurrences(of: "\n       ", with: " "))
                        .fixedSize(horizontal: false, vertical: true)
                }
                .font(.system(size: 10))
                .foregroundStyle(chosen?.usb == false ? .red : .orange)
            }

            HStack {
                Button("Build only") {
                    runner.clear()
                    runner.run(paths, label: "build",
                               args: ["tools/flash.py", "--build-only",
                                      "--env", selectedEnv])
                }
                .disabled(busy || !paths.isUsable)

                // Deliberately NOT .defaultAction. Flashing is not what Return should
                // do: it made a stray Return start an unconfirmed upload, and it was
                // also the servo-sweep alert's default, so one keypress could both open
                // and confirm it.
                Button(chosen?.usb == false ? "Flash (one-way)…" : "Flash") {
                    startFlash(force: false)
                }
                .disabled(busy || !paths.isUsable || !status.connected)
            }
        }
    }

    private func startFlash(force: Bool) {
        guard let env = chosen else { return }
        if !force {
            // A build with USB off locks the board out of USB uploads until a jumper is
            // fitted at J18. That gets the typed confirmation, not a yes/no button.
            if !env.usb { wornTyped = ""; wornSheet = true; return }
            if env.danger != nil { sweepAlert = true; return }
        }
        runner.clear()
        // For a one-way environment the Python asks for the name on stdin and ignores
        // --yes. Hand it what was typed in the sheet, so there is one gate and not two.
        let typed = env.usb ? nil : env.name + "\n"
        runner.run(paths, label: "flash",
                   args: ["tools/flash.py", "--env", env.name, "--yes"],
                   stdinText: typed) { _ in
            Task { await refresh() }
        }
    }

    private var wornConfirm: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("This locks the board out of USB")
                .font(.headline)
            Text(chosen?.danger?.replacingOccurrences(of: "\n       ", with: " ") ?? "")
                .font(.system(size: 11))
                .fixedSize(horizontal: false, vertical: true)
            Text("Type \(chosen?.name ?? "") to confirm.")
                .font(.system(size: 11))
                .foregroundStyle(.secondary)
            TextField("", text: $wornTyped)
                .font(.system(size: 12, design: .monospaced))
                .textFieldStyle(.roundedBorder)
            HStack {
                Spacer()
                Button("Cancel") { wornSheet = false }
                Button("Flash it") {
                    wornSheet = false
                    startFlash(force: true)
                }
                .disabled(wornTyped != (chosen?.name ?? ""))
            }
        }
        .padding(18)
        .frame(width: 440)
    }

    // ---------------------------------------------------------------- calibrate

    private var calibrateCard: some View {
        Card(title: "calibrate") {
            Text("Wear the headband. It speaks cues - follow them, and blink normally "
                 + "during the OPEN blocks.")
                .font(.system(size: 10))
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)

            Toggle("Quick (3 reps, 40 s of camera)", isOn: $quick)
                .font(.system(size: 11))
            Toggle("Skip the webcam (no blink fit)", isOn: $skipCamera)
                .font(.system(size: 11))
            Text(skipCamera
                 ? "Without the camera there is no blink ground truth, so only the "
                   + "closure thresholds are fitted."
                 : "The camera is the only blink ground truth. It is never recorded "
                   + "to anywhere but capture/.")
                .font(.system(size: 9))
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)

            HStack {
                Button("Read from board") {
                    runner.clear()
                    runner.run(paths, label: "read",
                               args: ["tools/calibrate.py", "--read"])
                }
                .disabled(busy || !paths.isUsable)

                Button("Record and fit…") { startCalibration() }
                    .disabled(busy || !paths.isUsable || !status.connected)
            }

            // The crown came off and went back on: twenty seconds, no cues, and it says
            // whether anything needs redoing. REFERENCE.md, "Calibration and the seat check".
            HStack {
                Button("Seat check (20 s)") {
                    runner.clear()
                    runner.append("  Eyes open, blink normally.\n\n")
                    runner.run(paths, label: "seat check", args: ["tools/seat.py"])
                }
                .disabled(busy || !paths.isUsable || !status.connected)
                Text("After putting it back on. Reads only.")
                    .font(.system(size: 9))
                    .foregroundStyle(.secondary)
            }
        }
    }

    private func startCalibration() {
        let temp = NSTemporaryDirectory() + "bceye-fit.json"
        runner.fitPath = temp
        var args = ["tools/calibrate.py", "--fit-to", temp]
        if quick { args.append("--quick") }
        if skipCamera { args.append("--no-camera") }
        runner.clear()
        runner.append("  Recording. Follow the spoken cues.\n\n")
        runner.run(paths, label: "calibrating", args: args) { code in
            guard code == 0,
                  let data = FileManager.default.contents(atPath: temp),
                  let parsed = try? JSONDecoder().decode(FitFile.self, from: data)
            else {
                if code == 0 {
                    runner.append("\n  Fitting finished but the result could not be read.\n")
                }
                return
            }
            // Nothing has touched the board at this point. The write is the next click.
            runner.fit = parsed
        }
    }

    private func fitReview(_ file: FitFile) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Fitted calibration").font(.headline)

            if let c = file.report.closure {
                Text("Closure: \(c.hits)/\(c.of) caught, \(c.falseFires) false, "
                     + "\(c.latency.map { String(format: "%.1f", $0) } ?? "?") s to fire, "
                     + "on CH\(c.channel)")
                    .font(.system(size: 11))
                    .foregroundStyle(c.falseFires > 0 ? .orange : .primary)
            }
            if let b = file.report.blinks {
                Text(String(format: "Blinks: %.0f%% of the camera's %d caught, "
                            + "precision %.0f%%, F1 %.2f (you blink %.0f/min)",
                            b.recall * 100, b.truth, b.precision * 100, b.f1, b.rate))
                    .font(.system(size: 11))
            }
            if let g = file.report.gaze, let why = g.skipped {
                Text("Gaze: not fitted - \(why)")
                    .font(.system(size: 10))
                    .foregroundStyle(.orange)
                    .fixedSize(horizontal: false, vertical: true)
            }

            Divider()

            ScrollView {
                VStack(alignment: .leading, spacing: 3) {
                    ForEach(file.values.keys.sorted(), id: \.self) { key in
                        let new = file.values[key] ?? 0
                        let old = file.current[key]
                        let same = old != nil && abs(old! - new) <= max(0.001, abs(new) * 0.0001)
                        HStack(spacing: 6) {
                            Text(key)
                                .font(.system(size: 10, design: .monospaced))
                                .frame(width: 150, alignment: .leading)
                            Text(old.map(fmt) ?? "?")
                                .font(.system(size: 10, design: .monospaced))
                                .foregroundStyle(.secondary)
                                .frame(width: 60, alignment: .trailing)
                            Text(same ? "" : "→")
                                .font(.system(size: 10))
                                .foregroundStyle(.secondary)
                            Text(same ? "unchanged" : fmt(new))
                                .font(.system(size: 10, design: .monospaced))
                                .foregroundStyle(same ? .secondary : .primary)
                            Spacer()
                        }
                    }
                }
            }
            .frame(maxHeight: 220)

            Text("Nothing has been written to the board yet.")
                .font(.system(size: 10))
                .foregroundStyle(.secondary)

            HStack {
                Spacer()
                Button("Discard") { runner.fit = nil }
                Button("Write to board") {
                    let path = runner.fitPath
                    runner.fit = nil
                    runner.run(paths, label: "writing",
                               args: ["tools/calibrate.py", "--apply-from", path]) { _ in
                        Task { await refresh() }
                    }
                }
                .keyboardShortcut(.defaultAction)
            }
        }
        .padding(18)
        .frame(width: 520)
    }

    // ---------------------------------------------------------------- log

    private var logPane: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                Text((runner.running ?? "log").uppercased())
                    .font(.system(size: 10, weight: .semibold))
                    .tracking(0.8)
                    .foregroundStyle(.secondary)
                if runner.isRunning {
                    ProgressView().controlSize(.small)
                }
                Spacer()
                if let code = runner.lastExit {
                    Text(code == 0 ? "finished" : "failed (\(code))")
                        .font(.system(size: 10))
                        .foregroundStyle(code == 0 ? .green : .red)
                }
                if runner.isRunning {
                    Button("Cancel") { runner.cancel() }
                        .controlSize(.small)
                } else if !runner.log.isEmpty {
                    Button("Clear") { runner.clear() }
                        .controlSize(.small)
                }
            }
            ScrollViewReader { proxy in
                ScrollView {
                    Text(runner.log.isEmpty ? "Nothing has run yet." : runner.log)
                        .font(.system(size: 10.5, design: .monospaced))
                        .textSelection(.enabled)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(8)
                        .foregroundStyle(runner.log.isEmpty ? .secondary : .primary)
                    Color.clear.frame(height: 1).id("bottom")
                }
                .background(RoundedRectangle(cornerRadius: 8).fill(.black.opacity(0.18)))
                .onChange(of: runner.log) { _, _ in
                    proxy.scrollTo("bottom", anchor: .bottom)
                }
            }
        }
        .frame(minHeight: 200)
    }
}

private func fmt(_ value: Double) -> String {
    if value == value.rounded() && abs(value) < 1e9 {
        return String(Int(value))
    }
    return String(format: "%g", value)
}

/// `sheet(item:)` needs Identifiable, and FitFile is decoded rather than owned.
private struct FitBox: Identifiable {
    let id = UUID()
    let file: FitFile
}

// MARK: - Entry point

/// Stops a running tool before the app goes away, rather than orphaning it holding the
/// board's serial port and the camera.
final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationShouldTerminate(
        _ sender: NSApplication) -> NSApplication.TerminateReply {
        Runner.shared.cancelThenQuit()
    }
}

@main
struct BCEyeApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate

    var body: some Scene {
        WindowGroup("BC-EYE") {
            ContentView()
        }
        .windowResizability(.contentMinSize)
        .commands { CommandGroup(replacing: .newItem) {} }
    }
}
