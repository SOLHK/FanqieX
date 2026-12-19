# FanqieX 2.1.0 修复与更新说明

适用宿主：番茄小说 **7.4.9（7.4.9.32）**（向下兼容 **7.4.3–7.4.7**） / iOS 26–27.4

## 本次核心修复

1. **云端 CI 全面放开 iOS 26+ 任意 SDK 构建（不再锁死 iOS 27 / `xcode-27`）**：将 macOS 构建工作流切换至标准高可用 `macos-26` Apple Silicon 节点，自动探测并选用任意已安装的 `Xcode 26+` 与 `iPhoneOS 26+` SDK（兼容 `26.x` / `27.x` 全系正式版、RC 与 Beta SDK），同步更新 `build_xcode27.py` 与 `verify162.py` 工具链校验契约，根除因锁死 `xcode-27` 稀缺节点与 iOS 27 SDK 导致的排队超时与构建失败。
2. **加固 `RegularGlassDragSelection` 底栏胶囊首尾对齐与跨页浅色玻璃恢复**：支持递归收敛 `UIKit._UITabBarItemPlatterView` 内外两侧溢出的 `UITabBarButton / _UITabButton` 至实测胶囊内框；消除底栏极性探测对 `glassProxy.overrideUserInterfaceStyle` 的自锁回读，并在离开「短剧」返回「我的 / 书架 / 书城」浅色页时同步重置 `SSTabBar`、外层容器及 `_UITabBarItemPlatterView` 内层 `UIVisualEffectView` 的深色覆盖。
3. **加固边听边读关闭听书后阅读底栏右侧「听」字光学归一化**：在 `FQReaderSaaSBottomToolView` 恢复 4 列常规态时（即使第 4 项仍残留 `40×40` 播放指示框或满幅字符贴图）强制复位全部子树缩放矩阵并将满幅「听」字图标/文本统一收敛至 `14.0–14.5pt` 光学墨迹与 `11pt` 标题，同时在 `audioResetWithEntry:` / `audioStopWithEntry:` 关闭听书回调中主动触发双拍工具栏刷新。
