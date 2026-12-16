# FanqieX 2.0.6 正式版更新说明

> 采用三段式正式版语义化版本编号（`X.Y.Z`，每位 0–9，到 9 自动进位）。本版提供 **独立单架构** `FanqieX-2.0.6-arm64.dylib` 与 `FanqieX-2.0.6-arm64e.dylib` 两个分开打包的产物（不合并为 fat 二进制），均内置并强制锁定新版 `FQXSettingsMenu` 设置界面。

## 本版重点更新

1. **书架右上角连体长条液态玻璃按钮拉长、图标高清放大与切页常驻修复**
   - **胶囊拉长与图标放大**：将书架与历史顶栏右上角「搜索 🔍 + 更多 ⋮」连体液态玻璃胶囊拉长至 `96×36pt`（窄屏自适应 `90×36pt`），左右 `48×36pt` 热区独立响应点击；移除 `UIButton imageEdgeInsets` 与旧版 `ShelfButtonLayout` 叠加缩放导致的图标微缩偏左，将内部「搜索」与「更多」图标放大至 `21pt / 20pt` 光学居中高清渲染。
   - **二级分类切换液态玻璃常驻**：改为校验 `headerView` 内真实挂载的可见按钮并以最近公共容器挂载连体液态玻璃，联接 `SSBookHistorySubViewController` 子标签切换与 `FQReaderSaaSBaseButton` 重挂载回调，彻底修复左下角二级按钮归位或切换后右上角退回原版无液态玻璃样式的问题。

2. **书架「历史」二级筛选胶囊首帧即刻左对齐**
   - 锚定 `SSBookShelf525ViewController` 稳态顶栏横向坐标系（消除横向分页 `UIScrollView` 过渡偏移污染），在 `loadCategoryView:` 首帧即强制刷新关闭 `FQRJXCategoryTitleView` 居中均分间距与 `contentEdgeInsetLeft` 并在紧凑布局计划中直接归零起点，使 `[短篇] [漫画] [话题]` 首屏展示即与上方 `[书架]` 严格左对齐，无需点按才归位。

3. **阅读页「听」悬浮液态玻璃按钮协调放大**
   - 将阅读器右下角圆形液态玻璃朗读按钮（兼容 `FQReaderSaaSReaderSpeechButton` 与 `SSReaderFloatingCommonButton`）放大至 `52×52pt`，内部「听」字同步放大至 `22.5pt` 光学居中并同步扩展点击热区，与下方 `50×32pt`「下一章」胶囊及 `76×44pt` 底部工具栏胶囊比例协调统一。

4. **底部 Dock 点击「我的」全链路防穿透加固**
   - 针对宿主 `UIView+BTDAdditions` 运行时无偏移签名导致的 `SSTabBar` 钩子签名失配，升级为无偏移实时签名校验并新增 `UIWindow` 层级安全底栏护盾（严格仅拦截位于 `SSTabBar` 下方的 `_UITabContainerView` 内容视图，绝不影响上方弹窗/抽屉/全屏页），移除底边 `8pt` 触控缺口并拓宽滚动微缩态下「我的」右侧拇指容错热区，彻底消除点击「我的」穿透打开后方书架书籍的问题。
