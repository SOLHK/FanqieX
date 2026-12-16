# FanqieX 2.0.9 修复与更新说明

适用宿主：番茄小说 **7.4.9（7.4.9.32）**（向下兼容 **7.4.3–7.4.7**） / iOS 26–27.4

## 本次核心修复

1. **修复 `RegularGlassDragSelection` 模式下底栏「书城」「我的」溢出胶囊**：补齐 iOS 27 浮动兼容底栏 `UIKit._UITabBarItemPlatterView` 的递归探测与 `UITabBarItemPositioningFill` 均分排版，新增 `FQXOwnedDockTabBar` 在布局周期内将溢出胶囊边缘的原生 `UITabBarButton / _UITabButton` 及 4 列标题/动画槽位严格收拢对齐至 `_UITabBarItemPlatterView` 实测胶囊内框，彻底消除首尾「书城」「我的」滑出液态玻璃胶囊的问题。
2. **修复切换到「短剧」深色页再切回「我的」「书架」浅色页时底栏玻璃残留深色外观**：基于当前激活 Tab 与页面视图栈极性实时解算底栏外观，联动 `SSTabBarController` 切页钩子与 `syncLiveDockStyleAndMaterialImmediate`，在离开「短剧 / 视频」返回浅色页面时立即清除 `SSTabBar`、`glassProxy`、`glassInteractionOverlay`、原生 `UITabBar` 及 `_UITabBarItemPlatterView` 子树残留的 `UIUserInterfaceStyleDark` 并刷新浅色液态玻璃材质。
3. **修复听读时「重进 App -> 继续听书 -> 边听边读 -> 在阅读页关闭听书」后右侧「听」字变大**：将阅读页右下角悬浮圆形朗读按钮（`FQReaderSaaSReaderSpeechButton` / `SSReaderFloatingCommonButton`）的「听」字字号与透明边距贴图画布收敛至协调的 `16.5pt`（画布上限 `46×46pt`），同时在 `FQReaderSaaSBottomToolView` 从 `40×40` 播放指示态切回 4 列 `24×40` 常规态时对工具栏子项做独立光学归一化（标题 `11pt`、图标/字符槽 `≤14.5pt–18pt`）并隔离悬浮圆钮放大逻辑，彻底消除关闭听书后右侧「听」字异常放大的问题。
