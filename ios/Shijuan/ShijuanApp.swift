import SwiftUI

/// 拾卷 App 的入口：整屏放一个阅读器网页；从“文件”、微信等“用拾卷打开”的书交给 Hub 收下。
@main
struct ShijuanApp: App {
    @StateObject private var hub = Hub()

    var body: some Scene {
        WindowGroup {
            ReaderView(hub: hub)
                .ignoresSafeArea()
                .background(Color(red: 0.965, green: 0.957, blue: 0.937))
                .onOpenURL { url in hub.receive(url) }
        }
    }
}
