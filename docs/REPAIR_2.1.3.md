# FanqieX 2.1.3 测试版

1. 彻底修复听读时关闭 App 重进 → 点「继续听书」→ 点「边听边读」进入阅读页 → 关闭听书后，右侧悬浮「听」字短暂变大再恢复正常的问题：
   - 根除 `FQXSyncReaderSpeechButtonGlassAndGlyph` 与 `FQXSyncReaderFloatingCommonButtonGlass` 在按钮隐藏态（`hidden == YES`）提前返回、遗留底层 `AlignedGlass` `48pt` 旧圆与 `46–56pt` 大号 `bdn_novelReaderListenButton` 贴图的问题，隐藏态首次布局即预归一化至 `52pt` 液态玻璃圆底与 `16.5pt` 光学居中字形。
   - 在 `FQReaderSaaSReaderSpeechButton setHidden:`、`didMoveToWindow`、`SSReaderFloatingCommonButton setHidden:`/`didMoveToWindow` 以及停播回调中均通过弱引用跟踪表 O(1) 同步执行 `[UIView performWithoutAnimation:]` 刷新（递归深度同步提升至 32 层），确保首帧即正常显示无缩放闪烁。
2. 彻底修复书架点击「搜索 🔍」返回后再点击「更多 ⋮」闪一下立刻关闭（且图标短暂互换）的问题：
   - 消除 `FanqieXMotion.m` 与 `FanqieXCleanup.m` 对 `SSBookShelfSubViewController viewWillAppear:` 的重复 Hook 冲突（此前导致子控制器离开标记 `FQXShelfDisappearingKey` 在进入搜索后永久卡死，后续每次点「更多 ⋮」都被误判为页面正在离开而放行自动关闭）。
   - 将书架离开判定升级为时间戳比较（仅放行 `viewWillDisappear:` 晚于当前菜单弹出时间的关闭），并改用偏移无关 `FQXHookInstValidated` 安装 `SSBookShelf525ViewController` 的 `viewWillAppear:` / `viewDidAppear:`，同时在 `FanqieXCleanup.m` 的 `ShelfWillAppear` / `ShelfAppeared` 联动清零离开状态。
   - 保持 `HookShelfBaseButtonLayout` 在更多菜单展开期间持续执行 `FQXApplyManagedGlyphSpecImmediate`，避免搜索与更多图标在菜单弹出瞬间互换位置。
