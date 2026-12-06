"""Contract tests for the 4 audiobook secondary popups (下载 / 章评 / 目录 / 定时) Liquid Glass & Blur fixes."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AudioFourPopupsGlassContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.motion = (ROOT / "native" / "FanqieXMotion.m").read_text(encoding="utf-8")
        self.policy = (ROOT / "native" / "FQXLayoutAndSheetPolicy.h").read_text(encoding="utf-8")

    def test_audio_comment_sheet_uses_window_context_material_and_blur(self) -> None:
        for token in (
            "FQXResolveEffectiveCommentMaterialForContext",
            "FQXResolveEffectiveCommentBlurForContext",
            "FQXAudioSheetCardUsesFloatingCorners",
            "FQXClassifyAudioSheetNeutralView",
            "FQXAudioSheetViewActionClearTransparent",
            "FQXAudioSheetViewActionTranslucentChip",
        ):
            with self.subTest(policy_token=token):
                self.assertIn(token, self.policy)

        for token in (
            "FQXIsInAudioPlayerWindow",
            "FQXEffectiveCommentMaterialStyleForWindow",
            "FQXCommentStylingEnabledForWindow",
            "FQXCommentStylingEnabledForView",
            "FQXComposerEffectiveMaterialStyleForWindow",
            "FQXSyncSheetBlurWithCornerKind",
        ):
            with self.subTest(motion_token=token):
                self.assertIn(token, self.motion)

        # FQXSyncCommentSurface's applyBlock must check FQXCommentStylingEnabledForWindow(s.window),
        # not global FQXCommentStylingEnabled(), otherwise audiobook 章评 stalls with effect == nil
        # whenever CommentMaterialStyle is Native (0) and AudioSheetMaterial is Liquid Glass (1).
        self.assertIn("if (!s.superview || !FQXCommentStylingEnabledForWindow(s.window)) return;", self.motion)
        self.assertNotIn("if (!s.superview || !FQXCommentStylingEnabled()) return;", self.motion)

        # FQXReapplyAllTrackedCommentGlass must never globally un-clear audiobook 章评 views
        # when CommentMaterialStyle == Native while AudioSheetMaterial != Native.
        self.assertIn(
            "if (!FQXCommentStylingEnabled() || FQXCurrentAudioSheetMaterialStyle() == FQXShareMaterialNative)",
            self.motion,
        )
        self.assertIn("if (FQXCommentStylingEnabledForView(cleaned)) continue;", self.motion)

        # +refreshAudioSheets must also refresh audiobook 章评 surfaces.
        self.assertRegex(
            self.motion,
            r"FQXRefreshAllAudioPlaySheets\(\);\s*FQXRefreshAllShareSheets\(\);\s*FQXReapplyAllTrackedCommentGlass\(\);",
        )

        # No dead FQXComposerEffectiveMaterialStyle(void) wrapper left for -Werror=unused-function.
        self.assertNotIn("FQXComposerEffectiveMaterialStyle(void)", self.motion)

    def test_main_player_exclusion_does_not_blanket_ban_secondary_sheet_classes(self) -> None:
        for token in (
            "FQXClassIsExactMainAudioPlayerView",
            "FQXViewMatchesAudioVCMainPlayerIvar",
            "FQXViewHasVisibleNavigationBarChild",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

        # HookVCViewDidAppearForShare must only skip exact SSNewAudioPlayViewController,
        # never prefix-skip all SSNewAudioPlay* secondary sheet controllers (下载/目录/定时/章评).
        m = re.search(
            r"static void HookVCViewDidAppearForShare\b[\s\S]{0,1800}",
            self.motion,
        )
        self.assertIsNotNone(m)
        hook_body = m.group(0)
        self.assertIn('[vcName isEqualToString:@"SSNewAudioPlayViewController"]', hook_body)
        self.assertNotIn('[vcName hasPrefix:@"SSNewAudioPlay"]', hook_body)

        # FQXSubtreeContainsMainAudioPlayer must use exact main-player view checks,
        # not blanket-ban FQRJXCategoryListContainerView or SSNewAudioPlay* prefixes.
        m_sub = re.search(
            r"static BOOL FQXSubtreeContainsMainAudioPlayer\b[\s\S]{0,1200}",
            self.motion,
        )
        self.assertIsNotNone(m_sub)
        sub_body = m_sub.group(0)
        self.assertIn("FQXClassIsExactMainAudioPlayerView(cls)", sub_body)
        self.assertNotIn('[cls isEqualToString:@"FQRJXCategoryListContainerView"]', sub_body)
        self.assertNotIn('[cls hasPrefix:@"SSNewAudioPlay"]', sub_body)

    def test_anti_white_box_cleanup_and_bfs_markers_for_four_audio_popups(self) -> None:
        for token in (
            "FQXCleanAudioSheetAncestors",
            "FQXHideAudioSheetNeutralSublayers",
            "FQXImageIsNeutralBackdropBar",
            "FQXViewHasColoredBacking",
            "FQXHookAudioSheetContainerSubtree",
            "FQXPurgeNestedAudioSheetSurfacesDepth",
            "FQXClearCommentCellSubtreeDepth",
            "FQXEnsureCommentCellClassHooked",
            "FQXExtractMarkerTextFromView",
            "FQXAudioSheetCleanedAncestorsKey",
            "FQXTrackedAudioPlaySheets()",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

        # Neutralizing a host UIVisualEffectView must not hide it if it wraps real subviews.
        self.assertIn("if (!active || effectView.contentView.subviews.count == 0)", self.motion)

        # Audio sheet backdrop must not flash white on tap (interactive = NO, _isSheetBackdrop = YES).
        self.assertIn("gv->_isSheetBackdrop = YES;", self.motion)
        self.assertIn("FQXMakeGlassEffect(glassStyle, NO, tint)", self.motion)

        # Mutual exclusion between SheetGlassKey and FQXAudioSheetMarkedKey prevents double glass.
        self.assertIn("UIView *existingAudioGlassHost = nil;", self.motion)
        self.assertIn("UIView *innerCommentGlassOwner = FQXFindSheetGlassOwnerDepth(card, 0);", self.motion)

        # Expanded markers for all 4 circled buttons (下载 / 章评 / 目录 / 定时).
        for marker in (
            '@"全部章评"',
            '@"选择章节"',
            '@"批量下载"',
            '@"播放目录"',
            '@"定位当前"',
            '@"定时关闭"',
            '@"播完当前章节"',
            '@"不开启定时"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.motion)


if __name__ == "__main__":
    unittest.main()
