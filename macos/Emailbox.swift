import SwiftUI

struct Servers: Codable {
    var imap_host = "imap.exmail.qq.com", imap_port = 993, imap_tls = "SSL/TLS"
    var smtp_host = "smtp.exmail.qq.com", smtp_port = 465, smtp_tls = "SSL/TLS"
    var images = false
}
struct Request: Encodable {
    var op = "status", user = "", password = ""
    var send = false, delete = false, cfg = Servers()
}
struct Reply: Decodable {
    var user: String?
    var send, delete: Bool?
    var cfg: Servers?
    var error: String?
}

func invoke(_ request: Request) throws -> Reply {
    let process = Process(), input = Pipe(), output = Pipe()
    process.executableURL = Bundle.main.url(forResource: "EmailboxMCP/EmailboxMCP", withExtension: nil)
    process.arguments = ["--settings"]
    process.standardInput = input
    process.standardOutput = output
    process.standardError = FileHandle.nullDevice
    let data = try JSONEncoder().encode(request)
    try process.run()
    try input.fileHandleForWriting.write(contentsOf: data)
    try input.fileHandleForWriting.close()
    let result = output.fileHandleForReading.readDataToEndOfFile()
    process.waitUntilExit()
    return try JSONDecoder().decode(Reply.self, from: result)
}

struct SettingsView: View {
    @State private var form = Request()
    @State private var account = ""
    @State private var busy = false
    @State private var failed = false
    @State private var confirm = false
    @State private var advanced = false
    @State private var message = "正在读取本机配置…"
    private var temporary: Bool {
        let path = Bundle.main.bundlePath
        return path.hasPrefix("/Volumes/") || path.contains("/AppTranslocation/")
    }

    func run(_ op: String) {
        guard !busy else { return }
        if temporary {
            failed = true
            message = "请将 Emailbox 拖入「应用程序」，再从那里打开。"
            return
        }
        busy = true
        failed = false
        message = op == "save" ? "正在验证邮箱连接…" : "正在读取或更新本机设置…"
        var request = op == "save" ? form : Request()
        request.op = op
        let payload = request
        form.password = ""
        Task {
            defer { busy = false }
            do {
                let reply = try await Task.detached { try invoke(payload) }.value
                if let error = reply.error {
                    failed = true
                    message = error
                    return
                }
                account = reply.user ?? ""
                form = Request(user: account, send: reply.send ?? false,
                               delete: reply.delete ?? false, cfg: reply.cfg ?? Servers())
                advanced = form.cfg.imap_host != Servers().imap_host || form.cfg.smtp_host != Servers().smtp_host
                switch op {
                case "save": message = "已保存并注册 MCP。请完全退出 Codex，再打开新对话。"
                case "disconnect": message = "已解除本机绑定。请重启 Codex。"
                default: message = account.isEmpty ? "默认使用腾讯企业邮箱，仅允许读取。" : "更换邮箱或服务器时，请重新输入专用密码。"
                }
            } catch {
                failed = true
                message = "无法启动邮箱组件，请检查应用是否完整。"
            }
        }
    }

    func server(_ title: String, _ host: Binding<String>, _ port: Binding<Int>, _ tls: Binding<String>) -> some View {
        HStack {
            Text(title).frame(width: 48, alignment: .leading)
            TextField("服务器域名", text: host)
            TextField("端口", value: port, format: .number.grouping(.never))
                .frame(width: 62)
            Picker("加密", selection: tls) {
                Text("SSL/TLS").tag("SSL/TLS")
                Text("STARTTLS").tag("STARTTLS")
            }.labelsHidden().frame(width: 115)
        }.textFieldStyle(.roundedBorder)
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 14) {
                Image(nsImage: NSApp.applicationIconImage).resizable().frame(width: 64, height: 64)
                VStack(alignment: .leading, spacing: 4) {
                    HStack(alignment: .firstTextBaseline) {
                        Text("Emailbox").font(.title.bold())
                        if let version = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String {
                            Text(version).font(.callout).foregroundStyle(.secondary)
                        }
                    }
                    Text("连接邮箱与 Codex").foregroundStyle(.secondary)
                }
                Spacer()
                Label(account.isEmpty ? "未绑定" : "已绑定", systemImage: account.isEmpty ? "circle" : "checkmark.circle.fill")
                    .foregroundStyle(account.isEmpty ? Color.secondary : Color.green)
            }.padding(.horizontal, 22).padding(.top, 14)
            Form {
                Section("邮箱账户") {
                    TextField("邮箱地址", text: $form.user, prompt: Text("name@company.com"))
                    SecureField("客户端专用密码", text: $form.password, prompt: Text(account.isEmpty ? "保存至 macOS 钥匙串" : "留空沿用原密码"))
                    DisclosureGroup("服务器设置", isExpanded: $advanced) {
                        server("IMAP", $form.cfg.imap_host, $form.cfg.imap_port, $form.cfg.imap_tls)
                        server("SMTP", $form.cfg.smtp_host, $form.cfg.smtp_port, $form.cfg.smtp_tls)
                        Button("恢复腾讯企业邮箱设置") { form.cfg = Servers() }
                    }
                }
                Section {
                    Toggle("允许单发和批量发送", isOn: $form.send)
                    Toggle("允许将邮件移入垃圾箱", isOn: $form.delete)
                    Toggle("允许按需加载远程图片", isOn: $form.cfg.images)
                } header: { Text("额外权限") } footer: {
                    Text("发送和删除前需预览并确认。加载远程图片可能向发件人暴露 IP 地址。")
                }
            }.formStyle(.grouped).toggleStyle(.switch).disabled(busy || temporary)
            HStack {
                if busy { ProgressView().controlSize(.small) }
                Text(message).font(.callout).foregroundStyle(failed ? Color.red : Color.secondary)
                Spacer()
            }.frame(minHeight: 38).padding(.horizontal, 22)
            Divider()
            HStack {
                Link("查看更新", destination: URL(string: "https://github.com/zsc2010520/emailbox#downloads")!)
                Spacer()
                if !account.isEmpty {
                    Button("更换邮箱") { form = Request(); advanced = false; message = "验证成功后将替换原绑定。" }
                    Button("解绑", role: .destructive) { confirm = true }
                }
                Button("验证并保存") { run("save") }
                    .buttonStyle(.borderedProminent).keyboardShortcut(.defaultAction)
                    .disabled(form.user.isEmpty || (form.password.isEmpty && form.user != account))
            }.disabled(busy || temporary).padding(18)
        }.frame(width: 580, height: advanced ? 706 : 574)
        .onAppear { run("status") }
        .alert("解除本机邮箱绑定？", isPresented: $confirm) {
            Button("取消", role: .cancel) {}
            Button("解绑", role: .destructive) { run("disconnect") }
        } message: { Text("将移除本机钥匙串凭据及 Emailbox 托管的 MCP 配置。邮箱服务商的专用密码仍然有效。") }
    }
}

@main struct EmailboxApp: App {
    var body: some Scene {
        Window("Emailbox", id: "main") { SettingsView() }
            .windowResizability(.contentSize)
    }
}
