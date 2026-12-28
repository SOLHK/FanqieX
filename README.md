# FanqieX

番茄小说 7.4.3–7.5.1 液态玻璃与精准广告移除插件修补工程。

[Naloia 官网](https://naloia.com/) · [Telegram 频道：Naloiafeed](https://t.me/Naloiafeed)

## FanqieX 2.2.0

main 分支已同步 2.2.0 的完整源码。修复边听边读工具栏显隐及阅读页返回箭头位置和大小跳动；支持番茄小说 7.5.1 的适配更新。

[本版变更与真机复测](docs/REPAIR_2.2.0.md) · [GitHub Releases](https://github.com/SOLHK/FanqieX/releases) · [构建验证](https://github.com/SOLHK/FanqieX/actions)

2.2.0 的 test 构建产物已发布，正式版由 main 完整验证通过后发布。

- [测试版 arm64 dylib](https://github.com/SOLHK/FanqieX/releases/download/v2.2.0-test/FanqieX-2.2.0-arm64.dylib)
- [测试版 arm64e dylib](https://github.com/SOLHK/FanqieX/releases/download/v2.2.0-test/FanqieX-2.2.0-arm64e.dylib)
- [测试版 SHA-256 校验文件](https://github.com/SOLHK/FanqieX/releases/download/v2.2.0-test/SHA256SUMS.txt)

### 2.1.5–2.1.9 更新记录

- [2.1.9](docs/REPAIR_2.1.9.md) · [2.1.8](docs/REPAIR_2.1.8.md) · [2.1.7](docs/REPAIR_2.1.7.md) · [2.1.6](docs/REPAIR_2.1.6.md) · [2.1.5](docs/REPAIR_2.1.5.md)

## FanqieX 2.1.4 正式版

设置中的「作者信息」新增 Naloia 官网与赞赏入口。

[发布说明](https://github.com/SOLHK/FanqieX/releases/tag/v2.1.4) · [本版变更](docs/REPAIR_2.1.4.md) · [真机验收](TESTING.md#214-真机验收)

- [下载 arm64 dylib](https://github.com/SOLHK/FanqieX/releases/download/v2.1.4/FanqieX-2.1.4-arm64.dylib)
- [下载 arm64e dylib](https://github.com/SOLHK/FanqieX/releases/download/v2.1.4/FanqieX-2.1.4-arm64e.dylib)
- [SHA-256 校验文件](https://github.com/SOLHK/FanqieX/releases/download/v2.1.4/SHA256SUMS.txt)

## FanqieX 2.1.3 正式版

[发布说明](https://github.com/SOLHK/FanqieX/releases/tag/v2.1.3) · [本版变更](docs/REPAIR_2.1.3.md) · [真机验收](TESTING.md#213-真机验收)

- [下载 arm64 dylib](https://github.com/SOLHK/FanqieX/releases/download/v2.1.3/FanqieX-2.1.3-arm64.dylib)
- [下载 arm64e dylib](https://github.com/SOLHK/FanqieX/releases/download/v2.1.3/FanqieX-2.1.3-arm64e.dylib)
- [SHA-256 校验文件](https://github.com/SOLHK/FanqieX/releases/download/v2.1.3/SHA256SUMS.txt)

## FanqieX 2.1.2（test）

[本版变更](docs/REPAIR_2.1.2.md) · [真机验收](TESTING.md#212-真机验收)

## FanqieX 2.1.1（test）

[本版变更](docs/REPAIR_2.1.1.md) · [真机验收](TESTING.md#211-真机验收)

## FanqieX 2.1.0

2.1.0 正式版云端 CI 工具链升级与底栏/听书阅读交互加固更新：解除 CI 对 `xcode-27` / iOS 27 SDK 的硬编码锁死，全面支持在标准 `macos-26` 节点上使用任意 `Xcode 26+` 与 `iOS 26+` SDK 完成构建与契约验证；进一步加固 `RegularGlassDragSelection` 模式下 `_UITabBarItemPlatterView` 首尾按钮对齐、「短剧」切回「我的 / 书架 / 书城」浅色页液态玻璃极性重置，以及边听边读在阅读页关闭听书后 `FQReaderSaaSBottomToolView` 右侧「听」字光学尺寸归一化。

- [安装与更新说明](docs/REPAIR_2.1.0.md)
- [2.1.0 真机验收](TESTING.md#210-真机验收)

## FanqieX 2.0.9

2.0.9 正式版底栏几何对齐、跨页深浅外观同步与听书阅读工具栏修复更新：修复 `RegularGlassDragSelection` 模式下原生 `UITabBar` 的 `UIKit._UITabBarItemPlatterView`（`308.22pt`）与 4 个按钮容器宽度不一致导致首尾「书城」「我的」溢出玻璃胶囊的问题；修复切换到「短剧」深色页再切回「我的」「书架」浅色页时底栏液态玻璃胶囊依然残留深色外观（`overrideUserInterfaceStyle` 未同步重置）的问题；修复听读时「重进 App -> 继续听书 -> 边听边读 -> 在阅读页关闭听书」后，`FQReaderSaaSBottomToolView` 从 `40×40` 播放指示态切回 4 列 `24×40` 常规态及右侧悬浮朗读按钮恢复时右侧「听」字异常变大的问题。

- [安装与更新说明](docs/REPAIR_2.0.9.md)
- [2.0.9 真机验收](TESTING.md#209-真机验收)

## FanqieX 2.0.8

2.0.8 正式版交互防误触、二级菜单修复与全书架液态玻璃统一更新：将书架右上角「搜索 + 更多」连体液态玻璃胶囊加长至 `92×30pt`（左右各 `46×30pt` 独立精准点击区）防止误触，修复点击右侧「更多 ⋮」按钮二级弹窗闪烁无法打开的问题；治理切入「我的」页时的侧栏懒加载探测与后台任务跨线程轮询，消除触发滑块安全验证（`BDTuringVerifyView`）的插件侧诱因；收紧顶部「书架 / 历史 / 收藏 / 圈子」四按钮间距并将书架筛选、历史、收藏所有胶囊按钮间距统一为 `6.0pt`；将「收藏」页「全部 / 短剧 / 漫剧」及右上角搜索按钮全面升级为液态玻璃，并根除「圈子」页右上角搜索按钮双层玻璃重叠与错位。

- [安装与更新说明](docs/REPAIR_2.0.8.md)
- [2.0.8 真机验收](TESTING.md#208-真机验收)

## FanqieX 2.0.7

2.0.7 正式版视觉协调与触控交互修复更新：将书架右上角「搜索 + 更多」连体液态玻璃胶囊收敛至与左侧 `46×30pt` 分类胶囊等高协调的 `70×30pt`（图标 `16.5pt / 16.0pt`），并采用动态槽位坐标投影彻底消除宿主 Auto Layout 回写 `24×24pt` 导致的图标右下偏移，确保顶栏全部按钮严格上下左右居中；修复点击书架顶部按钮（切换分类或进入搜索/更多返回）后底部 Dock 被误置为非交互态导致点击穿透打开后方书籍的问题；移除「我的」页左滑打开侧边栏时主界面与底部左侧栏位的灰色半透明遮罩并保留点击收起手势；将小说段落评论区与短剧评论面板顶部统一升级为 `30pt` 大弧度连续曲率倒角。

- [安装与更新说明](docs/REPAIR_2.0.7.md)
- [2.0.7 真机验收](TESTING.md#207-真机验收)

## FanqieX 2.0.6

2.0.6 正式版交互与视觉细节打磨更新：将书架右上角「搜索 + 更多」连体液态玻璃胶囊拉长至 `96×36pt`（左右 `48×36pt` 独立点击），根除图标被二次挤压微缩问题并将内部图标放大至 `21pt / 20pt` 高清光学居中，同时修复切换「历史」二级分类后右上角连体液态玻璃失效退回原版的问题；修复「历史」页 `[短篇] [漫画] [话题]` 首次进入偏右、需点击才归位的问题，首帧即刻与上方 `[书架]` 左对齐；将阅读页右下角「听」悬浮液态玻璃按钮协调放大至 `52×52pt`（内部「听」字 `22.5pt`）；升级无偏移签名校验与 `SSTabBar` + `UIWindow` 双层底栏触控护盾，彻底根除点击「我的」穿透点开后方书架书籍的问题。

- [安装与更新说明](docs/REPAIR_2.0.6.md)
- [2.0.6 真机验收](TESTING.md#206-真机验收)

## FanqieX 2.0.5

2.0.5 正式版番茄小说 7.4.9（7.4.9.32）/ iOS 27.4 深度适配与交互修复：将书架右上角「搜索 + 更多」升级为连体长条 `76×36pt` 液态玻璃双键胶囊（两个 `38×36pt` 热区独立点击，单键页自动切换为 `36×36pt` 圆钮），并修复 7.4.9 书架「筛选 v」文字超出液态玻璃胶囊问题；修复「历史」页 `[短篇] [漫画] [话题]` 液态玻璃居中错位，改为与上方 `[书架]` 严格左对齐；将「收藏」页左侧 `[全部] [短剧] [漫剧]` 升级为 `58×30pt` 液态玻璃按钮并修复右侧 `[编辑]` 显示裁切异常；基于像素墨迹边界光学缩放阅读页右下角「听」字悬浮按钮并保留各阅读主题前景色；彻底封堵底部 Dock 点击「我的」穿透点中后方书架书籍的触控空洞。

- [安装与更新说明](docs/REPAIR_2.0.5.md)
- [2.0.5 真机验收](TESTING.md#205-真机验收)

## FanqieX 2.0.4

2.0.4 正式版流畅度、书架冷启动、全场景液态玻璃对齐与独立 `arm64` / `arm64e` 双架构构建更新：修复底栏（Dock）点击交互动画掉帧卡顿问题（实现 Frame-0 同事务切页、Dock 底板材质 $O(1)$ 缓存与弹簧后置重采样）并全面优化软件整体 120Hz ProMotion 流畅度；大幅提速「默认启动页：书架」的冷启动（在 `SSTabBarController` 首次挂载阶段直接预选书架并延后非首屏钩子至首帧之后）；将「我的」资料行右侧箭头、搜索页左右按钮与历史删除按钮（并修复中间搜索框上下液态玻璃边缘裁切）、书架「历史/收藏」二级筛选与编辑按钮、书圈顶部导航及底部「去发表」悬浮按钮统一升级为尺寸一致且上下左右严格对齐的液态玻璃按钮，修复书圈顶部异常大块玻璃显示，并保留阅读器分享面板书籍封面原本全彩颜色；构建产物严格拆分为 `FanqieX-2.0.4-arm64` 与 `FanqieX-2.0.4-arm64e` 两个独立单架构包（不合并为 fat 二进制），均内置并强制锁定新版 `FQXSettingsMenu` 设置界面。

- [安装与更新说明](docs/REPAIR_2.0.4.md)
- [2.0.4 真机验收](TESTING.md#204-真机验收)

## 📢 官方 Telegram 频道

版本更新将优先在 Telegram 频道发布，GitHub 将在后续同步推送更新。

[加入 Naloiafeed 频道](https://t.me/Naloiafeed)

## FanqieX 2.0.3

2.0.3 正式版（今后统一采用正式版语义化编号，每位 0–9 到 9 自动进位，不再使用 beta）：修复短剧进度条上下间距不一致及下方留白过大问题，确保在展开态、TikTok 紧凑态与 Siri AI 收起态下均严格保持上下 12pt 紧凑等距并跟手移动；新增「显示短剧进度条小白点」开关；将短剧右侧互动按钮、空心图标、顶部按钮及外观页底栏全部尺寸滑块统一为 `0%–200%` 百分比调节（默认 `100%`），并整合番茄小说 7.4.7（7.4.7.32）深度适配、听书四项二级弹窗玻璃化、240Hz Dock 物理引擎、我的页面红点净化、短剧顶部按钮隐身原位点击与选集弹窗玻璃化。

- [安装与更新说明](docs/REPAIR_2.0.3.md)
- [2.0.3 真机验收](TESTING.md#203-真机验收)

## FanqieX 2.02beta2

适配番茄小说 7.4.7（7.4.7.32）并整合听书四项二级弹窗液态玻璃修复：修复听书「下载」「章评」「目录」「定时关闭」弹窗内的实心白框并直连 7.4.7 弹窗触发入口与布局回调；补齐 7.4.7 新增的 KMP / CyberStudio 听读悬浮挂件、听书右上角金币激励服务与挽留/漏斗弹窗、短视频暂停/贴片/评论区广告、书架同 IP 改编剧管理器与「我的」侧边栏消息骨架屏净化；全量校验 7.4.7.32 Mach-O 全部 Hook、Ivar 与导出链路零 ABI 断链。

- [安装与更新说明](docs/REPAIR_2.02beta2.md)
- [2.02beta2 真机验收](TESTING.md#202beta2-真机验收)

## FanqieX 2.0.1

2.0.1 正式版汇总全部测试版功能并专项优化 120Hz 底栏交互流畅度：提供「动态收缩底栏」四档互斥模式（关闭 / 原有收缩 / TikTok 交互 / Siri AI 交互及隐藏短线），覆盖短剧、书城、书架、我的四大主页面并消除快滑与慢拖掉帧卡顿；新增「底栏图标样式」（默认 / Instagram 风格 / 哔哩哔哩风格 / TikTok 风格）、「粉雾玻璃」「柔性粉雾」「视频同款底色（非玻璃）」，彻底拆分「Dock 选中色」与「短剧顶部按钮选中色」，短剧右侧互动按钮在原版图标下恢复液态玻璃、启用 Naloia 图标时保持无玻璃遮罩；听书全系二级半屏弹窗支持自定义材质与 0%–100% 模糊度，净化听书右上角金币入口与「看视频赚金币」气泡并补齐看视频时长限制门控；修复 7.4.5 书架「隐藏小说改编剧推荐卡」仍显示的问题；短剧顶栏与外观设置集中置顶于「短剧」一级页面，并汇总完整更新说明至设置首页版本弹窗。

- [安装与更新说明](docs/REPAIR_2.0.1.md)
- [2.0.1 真机验收](TESTING.md#201-真机验收)

## FanqieX 2.0.1beta12

修复听书主界面被误叠加第二层玻璃的问题，仅对听书各按钮的二级半屏弹窗（语速、已加书架、选择章节/下载、章评、更多、简介/播放目录、定时关闭、音色设置）应用液态玻璃/模糊玻璃；将「视频同款粉雾」改名为「柔性粉雾」；并在顶部按钮与 Dock 栏新增可选「粉雾玻璃」（带透明粉雾底色与同色系粉雾渐变选中的真实液态玻璃）。

- [安装与更新说明](docs/REPAIR_2.0.1beta12.md)
- [2.0.1beta12 真机验收](TESTING.md#201beta12-真机验收)

## FanqieX 2.0.1beta11

听书页右上角与「更多」半屏弹窗新增独立可调节的「听书更多面板模糊程度」（0%–100%）；为 TikTok 与 Siri AI 交互引入三阶 $C^2$ 流体弹簧释放模型，优化轻提/轻拉放手动画的顺滑与优雅质感；并将 TikTok 与 Siri AI 动态收缩底栏扩展至书城、书架、我的与短剧四大主页面。

- [安装与更新说明](docs/REPAIR_2.0.1beta11.md)
- [2.0.1beta11 真机验收](TESTING.md#201beta11-真机验收)

## FanqieX 2.0.1beta9

对照慢动作视频优化 TikTok 交互与 Siri AI 交互：文字在原下方位置就地缩放淡出，消除收缩/展开过程中文字与图标重叠，并补齐近端点松手的自适应弹性回弹与贴底比例。

- [安装与更新说明](docs/REPAIR_2.0.1beta9.md)
- [2.0.1beta9 真机验收](TESTING.md#201beta9-真机验收)

## FanqieX 2.0.1beta8

优化「动态收缩底栏」的 TikTok 交互与 Siri AI 交互动画，使胶囊、图标、文字与右侧独立圆形模块在滑动、快滑惯性与回弹中全程同步缩放。

- [安装与更新说明](docs/REPAIR_2.0.1beta8.md)
- [2.0.1beta8 真机验收](TESTING.md#201beta8-真机验收)

## FanqieX 2.0.1beta7

「页面与导航 → 底栏入口」新增「动态收缩底栏」（关闭、原有收缩模式、TikTok 交互、Siri AI 交互）与仅在 Siri AI 模式下显示的「Siri AI 收缩后隐藏短线」，接入右侧独立圆形模块的同步缩放、聚拢与收缩态点击穿透。

- [安装与更新说明](docs/REPAIR_2.0.1beta7.md)
- [2.0.1beta7 真机验收](TESTING.md#201beta7-真机验收)

## FanqieX 2.0.1beta6

调整多图标 Dock 在小幅拖动、松手和快速翻页时的动画衔接。

- [安装与更新说明](docs/REPAIR_2.0.1beta6.md)
- [2.0.1beta6 真机验收](TESTING.md#201beta6-真机验收)

## FanqieX 2.0.1beta5

开启「刷视频时自动缩放 Dock」后，底栏大小跟随拖动距离。手指停住时可以停在中间尺寸，反向拖动时会跟着变回去，松手后补完剩余动画。短剧右侧的点赞、评论、收藏和分享按钮去掉了玻璃底。

- [安装与更新说明](docs/REPAIR_2.0.1beta5.md)
- [2.0.1beta5 真机验收](TESTING.md#201beta5-真机验收)

## FanqieX 2.0.1beta4

「短剧滚动自动收缩」恢复为单个圆形按钮。要使用多个图标一起缩放的交互，请在「页面与导航 → 底栏入口」开启「刷视频时自动缩放 Dock」。两种模式分别设置，开启一种会关闭另一种。

- [安装与更新说明](docs/REPAIR_2.0.1beta4.md)
- [2.0.1beta4 真机验收](TESTING.md#201beta4-真机验收)

## FanqieX 2.0.1beta3

开启「短剧滚动自动收缩」后，继续刷下一条视频时 Dock 会缩小。往回看上一条，或在当前视频轻轻上提后松手，Dock 会展开。

- [安装与更新说明](docs/REPAIR_2.0.1beta3.md)
- [2.0.1beta3 真机验收](TESTING.md#201beta3-真机验收)

## FanqieX 2.0.1beta2

修复短剧顶部点按和书架历史首次打开空白。短剧设置新增标题入口开关，版本弹窗可继续打开历代更新。

- [安装与更新说明](docs/REPAIR_2.0.1beta2.md)
- [2.0.1beta2 真机验收](TESTING.md#201beta2-真机验收)

## FanqieX 2.0.1beta1

短剧的合集入口和进度条随 Dock 宽度更新。底栏切页保留宿主原来的选择动作，并将切页与玻璃布局刷新错开。顶部分类的选中效果跟随实际落页。「短剧 → 页面内容」新增隐藏「全屏观看」按钮的开关，打开后原位置仍可点按进入全屏。备份导入现在会核验插件设置已写入。

- [2.0.1beta1 真机验收](TESTING.md#201beta1-真机验收)

## FanqieX 2.0

- [下载 2.0 安装包（ZIP）](https://github.com/SOLHK/FanqieX/releases/download/v2.0/FanqieX-2.0.zip)
- [直接下载 2.0 插件（dylib）](https://github.com/SOLHK/FanqieX/releases/download/v2.0/FanqieX-2.0.dylib)
- [下载 2.0 有根越狱包（rootful DEB）](https://github.com/SOLHK/FanqieX/releases/download/v2.0/FanqieX-2.0-rootful.deb)
- [下载 2.0 无根越狱包（rootless DEB）](https://github.com/SOLHK/FanqieX/releases/download/v2.0/FanqieX-2.0-rootless.deb)
- [下载 2.0 Framework ZIP](https://github.com/SOLHK/FanqieX/releases/download/v2.0/FanqieX-2.0.framework.zip)
- [2.0 发布页与校验文件](https://github.com/SOLHK/FanqieX/releases/tag/v2.0)

本版修复 1.9.8beta2 在启动时处理设置通知引起的卡死，并在「书架净化 → 推荐与导入」增加「隐藏小说改编剧推荐卡」开关。插件文件为 `FanqieX-2.0.dylib`，设置首页和诊断日志显示 `2.0`，Mach-O 构建标识为 `0x20000`。

- [2.0 安装和启动验收](docs/REPAIR_2.0.md)
- [1.9.8beta2 历史更新](docs/REPAIR_1.9.8beta2.md)
- [测试版本与分支规范](TESTING.md)

## FanqieX 1.76 历史版本

本版修复短剧悬浮底栏的遮罩、视频透出和全集入口重叠，并让底栏按当前页面的明暗自动适配玻璃与文字颜色。
横屏播放保留原始画面比例，使用原生动态背景填充剩余区域；阅读页深色背景与应用外部主题独立。
插件会检查宿主的类和方法签名，再逐项启用匹配的功能。

- [修复说明和设备观察点](docs/REPAIR_1.76.md)
- [逆向材料核对证据](docs/REVERSE_ARCHIVE_174_EVIDENCE.json)
- [1.76 历史发布页](https://github.com/SOLHK/FanqieX/releases/tag/v1.76)
- [GitHub Actions](https://github.com/SOLHK/FanqieX/actions)

宿主身份已按本次上传的 IPA 逆向 ZIP 重新核对：

| 项目 | 值 |
| --- | --- |
| Bundle ID | `com.dragon.read` |
| CFBundleVersion | `7.4.3.33` |
| CFBundleShortVersionString | `7.4.3` |
| 架构 / UUID | arm64 / `BEE37D93-3E70-332F-98F1-20890F02BB12` |
| 最低系统 | iOS 15.0.1 |
| 宿主构建 SDK | iOS 26.0 |

ZIP 中没有传统 class-dump、方法体或 ARM64 反汇编清单；它提供 97,348 个重建 Header、
Mach-O 元数据、Info.plist、Frameworks 和 Swift 元数据列表。缺失项已明确记录在修复说明中。

## 1.76 历史修改

- 短剧视频延伸到底栏后方，底栏保持单层悬浮玻璃；全集、合集入口与底栏分别布局。
- 底栏根据当前页面的背景色自动切换深浅材质、文字及选中态，切回浅色页面时同步恢复。
- 全屏播放保持视频原始宽高比，连续切换视频时重新应用设置，剩余屏幕使用原生动态背景。
- 书架筛选开关控制实际入口显示；阅读页的黑色背景与玻璃控件采用局部深色外观，应用主题遵从设置。
- 阅读页的章末讨论与作者说共用整张玻璃卡片，新书的「听书」与「左滑开始阅读」入口采用玻璃样式。
- 书城、书架和「我的」使用同一套顶部模糊材质，滚动时可透出后方封面。书城刷新后恢复列表位置，书架编辑按钮随今日看听读时长的显示状态切换位置。
- 书城与「我的」右下角写作按钮采用液态玻璃。「我的」将顶部模糊限制在工具栏内。
- 广告过滤覆盖书城传统弹窗、IMC 入口及缓存和个人页游戏推广卡。
- 「短句」和「商城」可以在插件设置中独立开启或关闭。

玻璃优先使用 `UIGlassEffect` Regular 与 `UICornerConfiguration` capsule；低版本直接
恢复宿主状态。所有 Hook 都是精确类级别，不替换 `UIView layoutSubviews`，材质位于宿主
内容之下且不接收触摸。

## 验证边界

本地验证执行候选的实际 ARM64 指令，UIKit / Foundation / Core Animation 是显式边界模型。
已覆盖材质复用、关闭恢复、重复布局、浅/深色语义、目标广告删除、正常内容保留、底栏开关、
Mach-O 页哈希和 Hook 所有权。

历史 1.76 交付来自 Xcode 27.2。真实 UIKit 渲染、GPU 折射、触感和 IPA 注入仍需在 iPhone 上验证。

## 安装

先移除旧 FanqieX / FanqieAdBlock 动态库，再注入本包并重新签名。同一 App 只加载一份。
`.dylib` 需要注入宿主后使用。

## 目录

- `repair162/`：当前 ARM64 修补源码、构建器与 Mach-O 工具。
- `audit162/`：候选指令执行、结构审计和明确的 UIKit/Foundation 边界模型。
- `native/`：原生玻璃、诊断源码及其固定汇编组件。
- `scripts/`：构建、验证与打包入口。
- `docs/` 保存修复说明、逆向证据和设备观察点。
- `dist/`、`verification/`：交付包与验证记录。
- 历史 `repair*`、`audit*`、`baseline/` 保留此前重建和负对照，不覆盖既有成果。

## 复现

Linux 验证：

```bash
python3 scripts/verify162.py --version 1.78R35 --output build/ci178r35
```

macOS / Xcode 27.2 构建：

```bash
DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer \
python3 scripts/build_xcode27.py --repair-dir repair162 --version 1.78R25
DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer \
python3 scripts/build_book_export.py --core build/xcode27/FanqieX-1.78R25.dylib --output build/xcode27/integrated
```

Windows 工作站可用本地 LLVM Clang 做非 Apple 工具链的等价构建检查：

```powershell
$env:FQ_ASSEMBLER = "clang"
$env:FQ_CLANG = "C:\Program Files\LLVM\bin\clang.exe"
python scripts/verify162.py --version 1.78R25 --output build/ci178r25
```

该 Windows 路径不替代 Xcode 27.2 发布构建；它只用于执行同一套 ARM64 指令、结构审计和回归测试。

## 许可证

Copyright (c) 2026 SOLHK。项目中由 SOLHK 有权授权的原创内容适用 [SOLHK Personal Use License 1.0](LICENSE)，允许个人非商业使用；未经书面授权不得复制受保护的原创内容并发布复刻版、二次分发或商用。第三方材料及既有有效许可不受影响。本许可证不是开源许可证。
