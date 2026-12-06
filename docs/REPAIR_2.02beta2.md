# FanqieX 2.02beta2 更新说明

## 番茄小说 7.4.7（7.4.7.32）深度适配与听书二级弹窗修复

1. **听书四个二级弹窗液态玻璃 / 模糊玻璃白框修复与 7.4.7 直连适配**
   - 针对听书页面 **下载（选择章节）**、**章评**、**目录**、**定时关闭** 四个二级弹窗的内部白框 / 局部遮挡问题，统一清理顶栏、底部工具栏、下载进度缓存条与列表头尾不透明底色，确保整体呈现完整均匀的液态玻璃 / 模糊玻璃质感。
   - 新增番茄 7.4.7 四个弹窗触发入口（`SSNewAudioPlayViewController` 的 `handleDownloadAudioBook`、`gotoCatalog`、`openTimingSettingControlPanel`）与对应二级控制器（`SSAudioPlayTimingViewController`、`SSAudioDownloadViewController`、`SSAudioPlay543CatalogViewController`、`SSAudioDefaultChapterCommentListViewController`、`SSAudioChapterCommentListViewController`、`SSAudioBookCommentListViewController`）布局 Hook，打开弹窗即刻贴合玻璃材质。

2. **番茄 7.4.7 新增听读 KMP / CyberStudio 挂件与听书广告净化**
   - 补齐 `SSWelfareListenPendantManager`（KMP / CyberStudio 听书挂件显示、刷新与位移）、`SSCyberStudioPendantAdapter`、`SSWelfareReadingToolPendantManager`、`SSBizShopReaderBookActivityPendantView` 以及 `SSBizAudioAdNewReaderPendantManager` 的每日/提前解锁提示门控。
   - 补齐 7.4.7 听书右上角金币激励服务（`SSBizAudioAdFeedCoinInspireService`、`SSAdAudioFeedCoinInspireNavView`）与听书挽留/漏斗/提前解锁弹窗（`SSBizAudioAdABTestService`、`SSBizAudioAdInspireManager`、`SSBizAudioAdPreUnlockViewManager`、`SSAudioAdListenReadRetainPopupView`、`SSAudioAdFunnelPopupContainerView`、`SSAudioAdInspireFunnelPopupView`）门控。

3. **番茄 7.4.7 短视频评论/暂停广告、书架同 IP 改编剧与侧栏骨架屏适配**
   - 补齐 7.4.7 短视频暂停广告、贴片与原生信息流插入开关（`SSBizVideoAdABTestHelper`）以及短视频评论区插入广告管理器与容器（`BDADShortVideoCommentAdManager`、`BDADShortVideoCommentAdContainerView`）。
   - 补齐 7.4.7 书架追更同 IP 改编剧管理器（`SSBookShelfChaseBookManager` 与 `SSBookShelfChaseBookModel.selectSameIpBanner`）及「我的」侧边栏消息骨架屏（`SSMyUser621SideBarMessageSkeletonCell`）清理。
   - 全量核验 7.4.7.32 Mach-O 中全部既有 Hook、Ivar、书籍导出与视频导出接口（零 ABI 断链）。
