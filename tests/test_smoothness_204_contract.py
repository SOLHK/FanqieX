"""Regression contract tests for FanqieX 2.0.4 smoothness, anti-hitch, and 120Hz ProMotion upgrades."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Smoothness204ContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.motion = (ROOT / "native" / "FanqieXMotion.m").read_text(encoding="utf-8")
        self.dock = (ROOT / "native" / "FanqieXDetachedDock.m").read_text(encoding="utf-8")
        self.naloia = (ROOT / "native" / "FanqieXNaloia.m").read_text(encoding="utf-8")
        self.verify_py = (ROOT / "scripts" / "verify162.py").read_text(encoding="utf-8")
        self.verify_yml = (ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8")

    def test_release_204_identity_and_docs(self) -> None:
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "2.0.4")
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.4.md").is_file())
        self.assertIn("--fast", self.verify_py)
        self.assertIn("fast_flag=(--fast)", self.verify_yml)

    def test_lock_free_main_thread_prefs_and_global_hook_fast_rejects(self) -> None:
        for token in (
            "gFQXMainThreadHotPrefs",
            "gFQXMainThreadHotPrefsGen",
            "FQXCurrentHotPrefsGeneration",
            "FQXMayBeOwnedDockProxy",
            "gFQXFastDockProxySlots",
            "gFQXAudioPlayVCEverMounted",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

    def test_drama_spacing_pingpong_elimination_and_o1_viewport_caches(self) -> None:
        for token in (
            "FQXControlIsNearVisibleViewport",
            "FQXSuspendDramaProgressDockShiftUsingCache",
            "FQXDramaProgressDotRailCache",
            "FQXDramaControlOverlayStamp",
            "FQXDramaGlassSubtreeStamp",
            "FQXMineVC621RedDotStamp",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.motion)

        # Ensure controlViewDidDisplay and HookOuterProgLayoutSubviews suspend dockTy before calling original
        did_display = self.motion[self.motion.index("HookVPlayerControlDidDisplayForBalance("):]
        did_display = did_display[:800]
        self.assertIn("FQXSuspendDramaProgressDockShiftForControl", did_display)

        outer_prog = self.motion[self.motion.index("HookOuterProgLayoutSubviews("):]
        outer_prog = outer_prog[:800]
        self.assertIn("FQXSuspendDramaProgressDockShiftForControl", outer_prog)

    def test_120hz_promotion_and_interruptible_springs(self) -> None:
        self.assertIn("FQXConfigureHighRefreshCAAnimation", self.motion)
        self.assertIn("CAFrameRateRangeMake(80.0f, 120.0f, 120.0f)", self.motion)
        self.assertIn("removeAnimationForKey:@\"position\"", self.motion)
        self.assertIn("usingSpringWithDamping:0.72", self.dock)
        self.assertIn("usingSpringWithDamping:0.88", self.dock)
        self.assertIn("ConfigureHighRefreshAnimation", self.naloia)
        self.assertIn("gNaloiaScaleDirty", self.naloia)
        self.assertNotIn("@available", self.naloia)

    def test_no_unused_static_functions_in_modified_native_sources(self) -> None:
        from collections import Counter
        import re
        for name, text in (
            ("FanqieXMotion.m", self.motion),
            ("FanqieXDetachedDock.m", self.dock),
            ("FanqieXNaloia.m", self.naloia),
        ):
            counts = Counter(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", text))
            defs = re.findall(
                r"^static\s+(?:inline\s+)?[A-Za-z0-9_<>*\s]+?\b([A-Za-z_][A-Za-z0-9_]*)\s*\(",
                text,
                flags=re.M,
            )
            unused = [fn for fn in sorted(set(defs)) if counts[fn] < 2]
            with self.subTest(file=name):
                self.assertEqual(unused, [], f"Unused static functions in {name}: {unused}")


if __name__ == "__main__":
    unittest.main()
