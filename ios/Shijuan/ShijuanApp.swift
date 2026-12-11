import SwiftUI

/// 青灯 App 的入口：整屏放阅读器网页；页面准备好之前，纸上亮着一盏灯。
/// 读书时藏起状态栏、保持屏幕常亮；系统面板的明暗跟着纸色走。
@main
struct ShijuanApp: App {
    @StateObject private var hub = Hub()

    var body: some Scene {
        WindowGroup {
            ZStack {
                ReaderView(hub: hub)
                    .ignoresSafeArea()
                if !hub.loaded {
                    Splash()
                        .transition(.opacity)
                        .zIndex(1)
                }
            }
            .background(Color("LaunchBg"))
            .animation(.easeOut(duration: 0.45), value: hub.loaded)
            .statusBarHidden(hub.reading)
            .preferredColorScheme(hub.dark ? .dark : .light)
            .onOpenURL { url in hub.receive(url) }
        }
    }
}

/// 启动时的“青灯”：与系统启动画面同一盏灯，网页载好后淡出。
private struct Splash: View {
    @State private var glow = false

    var body: some View {
        ZStack {
            Color("LaunchBg").ignoresSafeArea()
            Image("Lamp")
                .resizable()
                .scaledToFit()
                .frame(width: 256, height: 256)
                .opacity(glow ? 1 : 0.82)
                .scaleEffect(glow ? 1.02 : 1)
                .animation(.easeInOut(duration: 1.6).repeatForever(autoreverses: true), value: glow)
        }
        .onAppear { glow = true }
    }
}
