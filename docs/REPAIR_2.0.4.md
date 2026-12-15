# FanqieX 2.0.4 正式版更新说明

> 采用三段式正式版语义化版本编号（`X.Y.Z`，每位 0–9，到 9 自动进位）。

## 本版重点更新

1. **全链路主线程防掉帧与布局去抖架构优化**
   - **消除短剧进度条同帧上下振荡（`shiftY 19 ↔ 12`）**：修复宿主在 `controlViewDidDisplay`、`setInsertAboveProgressView:`、`updateAboveProgressLayout` 及 `SSShortVideoOutterMultiGenreProgressView -layoutSubviews` 触发布局时未先挂起 `dockTy` 位移，导致同一帧内进度条 Y 坐标来回跳变与重复重排的问题；现统一通过 $O(1)$ 缓存挂起并在外层退出时单次同步。
   - **离屏预加载 Cell 过滤与 $O(1)$ 视图缓存**：新增 `FQXControlIsNearVisibleViewport` 视口近邻判定，自动跳过远端预加载 Cell 的进度条平衡与子树扫描；为进度条平衡、进度小白点轨道、控制层信息区叠加与液态玻璃子树加装几何+偏好代数双戳记缓存，播放进度逐帧推进时零子树遍历、低于 `0.05pt` 亚像素变换零重复写入。
   - **全局钩子无锁快筛与高频偏好主线程镜像**：为 `UIVisualEffectView` 关联对象查询建立主线程四槽指针快筛（99.9% 非 Dock 模糊视图零 `AssociationsManager` 自旋锁开销），为 `UIWindow -sendEvent:` 建立听书页面挂载原子门控，并将高频布局/手势偏好统一收敛至无锁主线程代数镜像 `FQXHotPrefsSnapshot`，彻底移除热路径 `NSUserDefaults` 读取与 `[subviews copy]` 临时数组分配。
   - **视频流滚动合并与「我的」红点 $O(1)$ 快路径**：合并 `FQXVideoBackdrop -refreshFeed` 同帧重复滚动刷新；当未开启红点隐藏且无已追踪视图时实现 $O(1)$ 零遍历直返，并在 `SSMyUser621ViewController -viewDidLayoutSubviews` 加入 `0.12s` 节流戳记。

2. **120Hz ProMotion 交互动画与弹簧阻尼全面升级**
   - **短剧顶部分类胶囊**：升级为 `0.25s, damping 0.84, velocity 0.25` 高响应可打断弹簧；横滑追踪期间使用 `[CATransaction setDisableActions:YES]` 与定向移除 `position`/`bounds` 动画替代对 `UIVisualEffectView` 的 `removeAllAnimations`，消除玻璃材质闪烁，并预热复用触觉反馈实例。
   - **独立圆形底栏、Dock 栏与听书按钮**：优化独立圆形底栏按下（`0.11s, damping 0.88`）与松手回弹（`0.30s, damping 0.72`）、Dock 选中胶囊与补救点按时延（`16ms`）、以及听书按钮/菜单项的按压回弹曲线，收敛过欠阻尼造成的果冻尾摆，为 Dock 交互层动画声明 `80–120Hz` ProMotion 帧率范围（待机呼吸灯保持 `30–60Hz` 低功耗区间）。
   - **Naloia 矢量图标动效**：为矢量形变、着色过渡与点赞心电扫描动画接入 `CAFrameRateRangeMake(80, 120, 120)` 高刷请求与 ProMotion 精细关键帧采样（`68 / 40` 步），并在主线程缓存矢量缩放系数。
