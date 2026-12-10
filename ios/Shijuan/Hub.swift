import SwiftUI
import UIKit
import WebKit
import Vision

// MARK: - 阅读器网页

/// 用 WKWebView 装载 App 内置的拾卷网页（shijuan://app/），书与笔记存在 App 自己的存储里，完全离线。
struct ReaderView: UIViewRepresentable {
    let hub: Hub

    func makeUIView(context: Context) -> WKWebView {
        let cfg = WKWebViewConfiguration()
        cfg.websiteDataStore = .default()                     // 长期保存：书、进度、笔记都在这里
        cfg.setURLSchemeHandler(hub.files, forURLScheme: Hub.scheme)
        cfg.allowsInlineMediaPlayback = true
        cfg.mediaTypesRequiringUserActionForPlayback = []
        let uc = cfg.userContentController
        uc.addScriptMessageHandler(hub, contentWorld: .page, name: "shijuan")
        uc.addUserScript(WKUserScript(
            source: "window.SHIJUAN_NATIVE=1;window.SHIJUAN_STANDALONE=1;",
            injectionTime: .atDocumentStart, forMainFrameOnly: true))

        let web = WKWebView(frame: .zero, configuration: cfg)
        web.navigationDelegate = hub
        web.uiDelegate = hub
        web.isOpaque = false
        web.backgroundColor = UIColor(red: 0.965, green: 0.957, blue: 0.937, alpha: 1)
        web.scrollView.bounces = false                         // 不要整页回弹，读书更沉浸
        web.scrollView.contentInsetAdjustmentBehavior = .never // 页面自己处理刘海与底部安全区
        web.allowsBackForwardNavigationGestures = false
        if #available(iOS 16.4, *) { web.isInspectable = true } // 连 Mac 的 Safari 可调试
        hub.web = web
        web.load(URLRequest(url: URL(string: "\(Hub.scheme)://app/index.html")!))
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}
}

// MARK: - 原生能力：收书、存文件、文字识别

final class Hub: NSObject, ObservableObject {
    static let scheme = "shijuan"
    weak var web: WKWebView?
    let files = AppFiles()
    private var ready = false
    private var pending: [String] = []
    private var lastDownload: URL?

    /// “用拾卷打开”的书：先复制进 App 的收件箱，再让网页取走收下。
    func receive(_ url: URL) {
        let fm = FileManager.default
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        try? fm.createDirectory(at: files.inbox, withIntermediateDirectories: true)
        let name = "\(Int(Date().timeIntervalSince1970 * 1000))-\(url.lastPathComponent)"
        let dest = files.inbox.appendingPathComponent(name)
        do {
            try? fm.removeItem(at: dest)
            try fm.copyItem(at: url, to: dest)
        } catch { return }
        let enc = name.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? name
        let link = "\(Hub.scheme)://app/__inbox/\(enc)"
        if ready { deliver([link]) } else { pending.append(link) }
    }

    private func deliver(_ links: [String]) {
        guard let data = try? JSONSerialization.data(withJSONObject: links),
              let json = String(data: data, encoding: .utf8) else { return }
        web?.evaluateJavaScript("window.shijuanInbox&&window.shijuanInbox(\(json))")
    }

    private func presentShare(_ url: URL) {
        guard let root = UIApplication.shared.connectedScenes
            .compactMap({ ($0 as? UIWindowScene)?.keyWindow?.rootViewController }).first else { return }
        var top = root
        while let p = top.presentedViewController { top = p }
        let vc = UIActivityViewController(activityItems: [url], applicationActivities: nil)
        if let pop = vc.popoverPresentationController {           // iPad 需要一个锚点
            pop.sourceView = top.view
            pop.sourceRect = CGRect(x: top.view.bounds.midX, y: top.view.bounds.maxY - 40, width: 1, height: 1)
        }
        top.present(vc, animated: true)
    }
}

extension Hub: WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        ready = true
        if !pending.isEmpty {
            let links = pending; pending = []
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { self.deliver(links) }
        }
    }

    /// 网页的内容进程被系统收回（内存紧张）时，重新载入，而不是留下白屏。
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        ready = false
        webView.reload()
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if action.shouldPerformDownload { decisionHandler(.download); return }
        if let u = action.request.url, let s = u.scheme, s == "http" || s == "https" {
            UIApplication.shared.open(u)               // 外部链接用 Safari 打开
            decisionHandler(.cancel); return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor response: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(response.canShowMIMEType ? .allow : .download)
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    /// target=_blank 或 window.open 的链接：在 Safari 里打开。
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let u = action.request.url { UIApplication.shared.open(u) }
        return nil
    }

    // 「备份全部」等保存的文件：先落到临时目录，再弹出系统分享面板，可存进“文件”或 iCloud 云盘。
    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("out", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let dest = dir.appendingPathComponent(suggestedFilename)
        try? FileManager.default.removeItem(at: dest)
        lastDownload = dest
        completionHandler(dest)
    }

    func downloadDidFinish(_ download: WKDownload) {
        guard let u = lastDownload else { return }
        DispatchQueue.main.async { self.presentShare(u) }
    }
}

extension Hub: WKScriptMessageHandlerWithReply {
    func userContentController(_ uc: WKUserContentController, didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void) {
        guard let body = message.body as? [String: Any], let cmd = body["cmd"] as? String else {
            replyHandler(nil, "bad message"); return
        }
        switch cmd {
        case "ocr":
            guard let img = body["img"] as? String else { replyHandler(nil, "no image"); return }
            let langs = body["langs"] as? [String] ?? ["zh-Hans", "zh-Hant", "en-US"]
            OCR.recognize(dataURL: img, languages: langs) { lines in replyHandler(lines, nil) }
        default:
            replyHandler(nil, "unknown command")
        }
    }
}

// MARK: - App 内置网页与收件箱的文件服务

/// 把 App 包里的 Web 文件夹当作网站：shijuan://app/xxx → Web/xxx；
/// shijuan://app/__inbox/xxx → 收件箱里刚“用拾卷打开”的书。
final class AppFiles: NSObject, WKURLSchemeHandler {
    let root = Bundle.main.url(forResource: "Web", withExtension: nil)!
    let inbox = FileManager.default.temporaryDirectory.appendingPathComponent("inbox", isDirectory: true)

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { return }
        var path = url.path
        if path.isEmpty || path == "/" { path = "/index.html" }
        let file: URL
        if path.hasPrefix("/__inbox/") {
            file = inbox.appendingPathComponent(String(path.dropFirst("/__inbox/".count)))
        } else {
            file = root.appendingPathComponent(String(path.dropFirst()))
        }
        guard file.standardizedFileURL.path.hasPrefix(root.standardizedFileURL.path)
                || file.standardizedFileURL.path.hasPrefix(inbox.standardizedFileURL.path),
              let data = try? Data(contentsOf: file, options: .mappedIfSafe) else {
            let r = HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1", headerFields: nil)!
            task.didReceive(r); task.didFinish(); return
        }
        let headers = ["Content-Type": AppFiles.mime(file.pathExtension),
                       "Content-Length": "\(data.count)",
                       "Cache-Control": "no-cache",
                       "Access-Control-Allow-Origin": "*"]
        task.didReceive(HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!)
        task.didReceive(data)
        task.didFinish()
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}

    static func mime(_ ext: String) -> String {
        switch ext.lowercased() {
        case "html", "htm": return "text/html; charset=utf-8"
        case "js", "mjs": return "text/javascript; charset=utf-8"
        case "css": return "text/css; charset=utf-8"
        case "json", "webmanifest": return "application/json"
        case "png": return "image/png"
        case "jpg", "jpeg": return "image/jpeg"
        case "svg": return "image/svg+xml"
        case "wasm": return "application/wasm"
        case "pdf": return "application/pdf"
        case "txt", "md": return "text/plain; charset=utf-8"
        default: return "application/octet-stream"
        }
    }
}

// MARK: - 苹果自带的文字识别（Vision），扫描版 PDF 用

enum OCR {
    /// 识别一张页面图片，按行返回文字与位置（像素坐标，原点在左上角）。
    static func recognize(dataURL: String, languages: [String], done: @escaping ([[String: Any]]) -> Void) {
        DispatchQueue.global(qos: .userInitiated).async {
            guard let comma = dataURL.firstIndex(of: ","),
                  let data = Data(base64Encoded: String(dataURL[dataURL.index(after: comma)...])),
                  let image = UIImage(data: data), let cg = image.cgImage else {
                DispatchQueue.main.async { done([]) }; return
            }
            let W = CGFloat(cg.width), H = CGFloat(cg.height)
            let request = VNRecognizeTextRequest()
            request.recognitionLevel = .accurate
            request.usesLanguageCorrection = true
            let supported = (try? request.supportedRecognitionLanguages()) ?? []
            let langs = languages.filter { supported.contains($0) }
            if !langs.isEmpty { request.recognitionLanguages = langs }
            var lines: [[String: Any]] = []
            do {
                try VNImageRequestHandler(cgImage: cg, options: [:]).perform([request])
                for obs in request.results ?? [] {
                    guard let text = obs.topCandidates(1).first?.string, !text.isEmpty else { continue }
                    let b = obs.boundingBox   // 0~1，原点在左下角
                    lines.append(["t": text,
                                  "x0": b.minX * W, "x1": b.maxX * W,
                                  "y0": (1 - b.maxY) * H, "y1": (1 - b.minY) * H])
                }
            } catch {}
            DispatchQueue.main.async { done(lines) }
        }
    }
}
