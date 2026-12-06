"""Contract tests for Mine red-dot hiding, Drama detail top buttons + ghost tap, and Drama episode picker glass."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MineRedDotsDramaButtonsEpisodeSheetContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.motion = (ROOT / "native" / "FanqieXMotion.m").read_text(encoding="utf-8")
        self.cleanup = (ROOT / "native" / "FanqieXCleanup.m").read_text(encoding="utf-8")
        self.menu = (ROOT / "native" / "FanqieXSettingsMenu.m").read_text(encoding="utf-8")
        self.backup = (ROOT / "native" / "FanqieXSettingsBackup.m").read_text(encoding="utf-8")
        self.policy = (ROOT / "native" / "FQXLayoutAndSheetPolicy.h").read_text(encoding="utf-8")

    def test_mine_reddots_toggle_and_hooks_wired(self) -> None:
        self.assertIn('X(MineRedDots, "MineRedDots", "显示我的界面红点提醒", "mine", YES)', self.cleanup)
        self.assertIn("refreshMineRedDots", self.cleanup)
        self.assertIn('"FanqieX.MineRedDots.1"', self.menu)
        self.assertIn('"FanqieX.MineRedDots.1": @YES', self.backup)
        for token in (
            "MineRedDotsPrefKey",
            "FQXSyncMineRedDotsInShortcutCell",
            "FQXSyncMineRedDotsInSubtree",
            "FQXRefreshAllMineRedDots",
            "FQXMineBadgeIsProtectedPaginationDot",
            "FQXMineContainerIsHorizontalDotStrip",
            "FQXMineBadgeIvarsForClass",
            "FQXEnsureMineShortcutCellUpdateHooks",
            "fqreadersaasbookstoreselectview",
            'POST_HOOK("SSMyUserBar", "layoutSubviews"',
            'POST_HOOK("SSMyUser621ViewController", "viewDidLayoutSubviews"',
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

    def test_drama_detail_top_buttons_and_ghost_tap_wired(self) -> None:
        for opt in (
            'X(DramaHideDetailBackButton, "DramaHideDetailBackButton", "隐藏短剧顶部返回按钮", "drama", NO)',
            'X(DramaHideDetailMoreButton, "DramaHideDetailMoreButton", "隐藏短剧顶部更多按钮", "drama", NO)',
            'X(DramaDetailTopButtonsKeepTap, "DramaDetailTopButtonsKeepTap", "隐藏顶部按钮保留原位点击", "drama", NO)',
        ):
            self.assertIn(opt, self.cleanup)
        self.assertIn("refreshDramaDetailTopButtons", self.cleanup)
        for key in (
            '"FanqieX.DramaHideDetailBackButton.1"',
            '"FanqieX.DramaHideDetailMoreButton.1"',
            '"FanqieX.DramaDetailTopButtonsKeepTap.1"',
        ):
            self.assertIn(key, self.menu)
            self.assertIn(key, self.backup)
        for token in (
            "FQXSetLayerInvisiblePaintMask",
            "FQXIsDramaDetailGlassBackingCandidate",
            "FQXIsAlignedDramaGlassButton",
            "FQXCollectDramaDetailButtonGlassViews",
            "FQXApplyDramaDetailTopButtonMode",
            "FQXSyncDramaDetailTopButtonsForNavComponent",
            "FQXSyncDramaDetailTopButtonsForMoreItem",
            "FQXRefreshAllDramaDetailTopButtons",
            "FQXDramaDetailTopButtonInvisibleKeepTap",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

    def test_drama_episode_sheet_glass_wired(self) -> None:
        for key in (
            '"FanqieX.DramaEpisodeSheetMaterial.1"',
            '"FanqieX.DramaEpisodeSheetBlur.1"',
        ):
            self.assertIn(key, self.cleanup)
            self.assertIn(key, self.menu)
            self.assertIn(key, self.backup)
        self.assertIn("refreshDramaEpisodeSheets", self.cleanup)
        self.assertIn("AddDramaEpisodeSheetStyleRows", self.menu)
        self.assertIn('epMat.title = @"短剧选集弹窗材质"', self.menu)
        self.assertIn('@"短剧选集弹窗模糊程度"', self.menu)
        for token in (
            "FQXStyleDramaEpisodeSheetCard",
            "FQXStyleDramaEpisodeSheetForVC",
            "FQXResolveDramaEpisodeSheetCardForVC",
            "FQXRemoveDramaEpisodeSheetStyling",
            "FQXRefreshAllDramaEpisodeSheets",
            "FQXApplyDramaEpisodeWarmActiveTilePass",
            "FQXCleanDramaEpisodeEdgeMasksAndSublayers",
            "FQXHookDramaEpisodeContainerSubtree",
            "FQXDramaEpisodeViewIsSideEdgeMask",
            'HOOK_INST("SSShortVideoEpisodeCompositeSubViewController", "viewDidLayoutSubviews"',
            'HOOK_INST("SSShortVideoEpisodesViewController", "viewWillAppear:"',
            'HOOK_INST("SSShortVideoEpisodesViewController", "viewDidAppear:"',
            'HOOK_INST("SSShortVideoEpisodeSubViewController", "viewDidLayoutSubviews"',
            'HOOK_INST("SSShortVideoSeriesSubViewController", "viewDidLayoutSubviews"',
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

    def test_drama_right_rail_smaller_scale_proportional_and_menu_relocation(self) -> None:
        naloia = (ROOT / "native" / "FanqieXNaloia.m").read_text(encoding="utf-8")
        for sym in (
            "FQXScalePercentMin = 0",
            "FQXScalePercentDefault = 100",
            "FQXScalePercentMax = 200",
            "FQXDramaActionDiameterMin = 16",
            "FQXDramaOutlinePointMin = 12",
            "FQXComputeDramaActionScalePlan",
            "FQXProgressSafeBottomInWindow",
            "FQXIsDramaProgressDotCandidateSpec",
        ):
            with self.subTest(policy_sym=sym):
                self.assertIn(sym, self.policy)

        self.assertIn("CurrentNaloiaScaleFactor", naloia)
        self.assertIn("+ (void)refreshArtworkScale", naloia)
        self.assertIn("FanqieX.DramaActionScalePercent.1", naloia)
        self.assertNotIn("@available", naloia)

        for token in (
            "FQXComputeDramaActionScalePlan",
            "FQXResetDramaActionTransformsBeforeLayout",
            "DramaActionOutlineSymStateKey",
            "+ (void)refreshDramaActionScale",
            "+ (void)refreshDramaProgressDot",
            "FQXProgressSafeBottomInWindow",
            "FQXHitTestShiftedDramaProgressControl",
            "HookVPlayerSeriesLayoutForSeriesPill",
            "FQXSyncDramaProgressDotForRail",
            "FQXRefreshAllDramaProgressDots",
            "DramaShowProgressDotPrefKey",
            "dramaOutlinePointSize",
            "dramaActionProportionalScale",
        ):
            with self.subTest(motion_token=token):
                self.assertIn(token, self.motion)

        self.assertIn(
            'X(DramaActionProportionalScale, "DramaActionProportionalScale", "图标与数字跟随按钮等比例缩小", "dramaActions", YES)',
            self.cleanup,
        )
        self.assertIn(
            'X(DramaShowProgressDot, "DramaShowProgressDot", "显示短剧进度条小白点", "drama", YES)',
            self.cleanup,
        )
        self.assertIn("CurrentDramaActionScalePlan", self.cleanup)
        self.assertIn("ReflowAllDramaRightInteractionRails", self.cleanup)
        self.assertIn("refreshDramaActionScale", self.cleanup)
        self.assertIn("refreshDramaProgressDot", self.cleanup)

        for token in (
            "DramaActionScalePercentKey",
            "DramaOutlineScalePercentKey",
            "FQXAppearancePercentSliderProxy",
            '@"短剧/右侧互动按钮"',
            '@"短剧右侧互动按钮大小"',
            '@"短剧空心图标大小"',
            "FormatSliderValue",
            "FQXTrimMovedDramaRightRailFromAppearanceVC",
            "FQXEnsureAppearanceVCTrimmedHook",
            '"FanqieX.DramaActionProportionalScale.1"',
            '"FanqieX.DramaShowProgressDot.1"',
        ):
            with self.subTest(menu_token=token):
                self.assertIn(token, self.menu)

        for backup_line in (
            '"FanqieX.DramaActionProportionalScale.1": @YES',
            '"FanqieX.DramaShowProgressDot.1": @YES',
            '"FanqieX.DramaActionScalePercent.1": @100',
            '"FanqieX.DramaOutlineScalePercent.1": @100',
            '"FanqieX.BottomIconScalePercent.1": @100',
            '"FanqieX.DramaHeaderButtonScale.1": @[@0, @200]',
            '"FanqieX.DramaActionScalePercent.1": @[@0, @200]',
            '"FanqieX.DramaOutlineScalePercent.1": @[@0, @200]',
            '"FanqieX.BottomIconScalePercent.1": @[@0, @200]',
        ):
            with self.subTest(backup_line=backup_line):
                self.assertIn(backup_line, self.backup)

    def test_no_at_available_introduced_and_aligned_glass_untouched(self) -> None:
        for rel in (
            "native/FanqieXMotion.m",
            "native/FanqieXCleanup.m",
            "native/FanqieXNaloia.m",
            "native/FanqieXSettingsMenu.m",
            "native/FanqieXSettingsBackup.m",
            "native/FQXContentCleanup.m",
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("@available", text, msg=f"@available found in {rel}")


if __name__ == "__main__":
    unittest.main()
