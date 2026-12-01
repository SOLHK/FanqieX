"""Contract tests for Fanqie 7.4.7 (7.4.7.32) host adaptations and 2.02beta2 release identity."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Host747AdaptationContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.content_cleanup = (ROOT / "native" / "FQXContentCleanup.m").read_text(encoding="utf-8")
        self.cleanup = (ROOT / "native" / "FanqieXCleanup.m").read_text(encoding="utf-8")
        self.motion = (ROOT / "native" / "FanqieXMotion.m").read_text(encoding="utf-8")
        self.diag_hub = (ROOT / "native" / "FanqieXDiagnosticsHub.m").read_text(encoding="utf-8")
        self.release_notes = (ROOT / "native" / "FanqieXReleaseNotes.h").read_text(encoding="utf-8")

    def test_release_version_202beta2_registered(self) -> None:
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "2.02beta2")
        self.assertIn('#define FQX_BUILD_VERSION "2.02beta2"', self.diag_hub)
        self.assertIn('{@"2.02beta2",', self.release_notes)
        self.assertIn('.if FQ_VERSION == 0x20202', (ROOT / "repair162" / "diagnostic_ui.s").read_text(encoding="utf-8"))
        self.assertIn("name: Verify FanqieX 2.02beta2", (ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8"))
        self.assertIn("--version 2.02beta2", (ROOT / ".github" / "workflows" / "xcode27.yml").read_text(encoding="utf-8"))

    def test_747_kmp_cyberstudio_and_reader_pendant_hooks(self) -> None:
        for token in (
            '"SSBizAudioAdNewReaderPendantManager", "needShowDailyTip"',
            '"SSBizAudioAdNewReaderPendantManager", "needShowPreunlockTip"',
            '"SSWelfareListenPendantManager", "kmpHoverBridgeRequestRefresh"',
            '"SSWelfareListenPendantManager", "updateListenPendant:"',
            'Sel("prepareForPendantDisplayUsingKmp:usingCyberPendant:")',
            '"v24@0:8B16B20"',
            'Sel("updateListenPendant:fetchCustomVariables:")',
            '"v28@0:8@16B24"',
            '"kmpHoverBridgeMovePendantToLocalFrame:"',
            '"moveCurrentKmpPendantToLocalFrame:"',
            '"B48@0:8{CGRect={CGPoint=dd}{CGSize=dd}}16"',
            '"SSCyberStudioPendantAdapter", "shouldUseCyberPendant:"',
            '"SSWelfareReadingToolPendantManager", "canShowVipReadingToolBtn"',
            'InstallControlledViewVisibilityHooks("SSBizShopReaderBookActivityPendantView"',
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.content_cleanup)

    def test_747_audiobook_coin_and_retain_funnel_hooks(self) -> None:
        for token in (
            '"SSBizAudioAdFeedCoinInspireService", "shouldShowFeedCoinInspireAd"',
            '"SSBizAudioAdFeedCoinInspireService", "canRefreshFeedCoinInspireAd"',
            '"SSBizAudioAdFeedCoinInspireService", "requestFeedCoinInspireInfo"',
            '"SSBizAudioAdFeedCoinInspireService", "showFeedCoinInspireAd:taskEventParam:"',
            'InstallControlledViewVisibilityHooks("SSAdAudioFeedCoinInspireNavView"',
            '"SSBizAudioAdABTestService", "audioPreUnlockExpiredTipPlayerConfig"',
            '"SSBizAudioAdInspireManager", "needAutoShowPreUnlock"',
            '"SSBizAudioAdInspireManager", "needAutoShowSignInModal"',
            '"SSBizAudioAdPreUnlockViewManager", "enableShowAheadUnlockViewAppearAnimate"',
            'InstallControlledViewVisibilityHooks("SSAudioAdListenReadRetainPopupView"',
            'InstallControlledViewVisibilityHooks("SSAudioAdFunnelPopupContainerView"',
            'InstallControlledViewVisibilityHooks("SSAudioAdInspireFunnelPopupView"',
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.content_cleanup)

    def test_747_short_video_pause_and_comment_ad_hooks(self) -> None:
        for token in (
            '"SSBizVideoAdABTestHelper", "enableShortVideoPauseAd"',
            '"SSBizVideoAdABTestHelper", "videoEnablePatchAdsV647"',
            '"SSBizVideoAdABTestHelper", "enableNaturalAdLandscapeInsert"',
            '"SSBizVideoAdABTestHelper", "enableNaturalAdUUIDInsertV737"',
            '"BDADShortVideoCommentAdManager", "isFitBaseRules"',
            '"BDADShortVideoCommentAdManager", "isFitBizControlRules"',
            '"BDADShortVideoCommentAdManager", "insertContentModel:"',
            '"BDADShortVideoCommentAdManager", "tryInsertContentModelAfterReq:"',
            'Sel("tryFirstScreenAdLoadWithPreloadAdModel:firstLoadInsertionIndex:")',
            '"v32@0:8@16q24"',
            'Sel("trySendReqWithEndSectionIndex:isInsertToFirstScreen:")',
            '"v28@0:8q16B24"',
            'Sel("shouldReqWithEndSectionIndex:commentListDataSourceIndex:isInsertToFirstScreen:")',
            '"B36@0:8q16q24B32"',
            'Sel("tryInsertWillInsertContentModel:endSectionIndex:")',
            '"B32@0:8q16q24"',
            'Sel("getCommentAdViewWithContentModel:isDarkMode:")',
            '"@28@0:8@16B24"',
            'InstallControlledViewVisibilityHooks("BDADShortVideoCommentAdContainerView"',
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.content_cleanup)

    def test_747_shelf_manager_and_motion_hooks(self) -> None:
        for token in (
            '"selectSameIpBanner"',
            'InstallOptionalShelfBannerBoolArgHook("SSBookShelfChaseBookManager", "canShowIpBanner:")',
            '"unconsumedVideoBanner"',
            '"unconsumedIpStableEntranceBanner"',
            '"bookEndRelateVideoBanner"',
            '"sameIpBannerCandidates"',
        ):
            with self.subTest(cleanup_token=token):
                self.assertIn(token, self.cleanup)

        for token in (
            '@"SSMyUser621SideBarMessageSkeletonCell"',
            'FQXNotifyAudioPopupVCLayout',
            'HOOK_INST("SSNewAudioPlayViewController", "handleDownloadAudioBook"',
            'HOOK_INST("SSNewAudioPlayViewController", "gotoCatalog"',
            'HOOK_INST("SSNewAudioPlayViewController", "openTimingSettingControlPanel"',
            'HOOK_INST("SSAudioPlayTimingViewController", "layoutCurrentContentView"',
            'HOOK_INST("SSAudioPlayTimingViewController", "viewWillLayoutSubviews"',
            'HOOK_INST("SSAudioDownloadViewController", "viewWillLayoutSubviews"',
            'HOOK_INST("SSAudioPlay543CatalogViewController", "viewWillLayoutSubviews"',
            'HOOK_INST("SSAudioPlay543CatalogViewController", "refreshLayout"',
            'HOOK_INST("SSAudioDefaultChapterCommentListViewController", "viewWillLayoutSubviews"',
            'HOOK_INST("SSAudioChapterCommentListViewController", "chapterCommentListViewControllerDidShow"',
            'HOOK_INST("SSAudioBookCommentListViewController", "viewWillLayoutSubviews"',
        ):
            with self.subTest(motion_token=token):
                self.assertIn(token, self.motion)


if __name__ == "__main__":
    unittest.main()
