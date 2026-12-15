"""Regression tests protecting cold-launch performance invariants across FanqieX native sources."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ColdLaunchPerfContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = (ROOT / "native" / "FQXLayoutAndSheetPolicy.h").read_text(encoding="utf-8")
        self.content = (ROOT / "native" / "FQXContentCleanup.m").read_text(encoding="utf-8")
        self.cleanup = (ROOT / "native" / "FanqieXCleanup.m").read_text(encoding="utf-8")
        self.motion = (ROOT / "native" / "FanqieXMotion.m").read_text(encoding="utf-8")
        self.hub = (ROOT / "native" / "FanqieXDiagnosticsHub.m").read_text(encoding="utf-8")

    def test_no_full_runtime_class_scan_in_native_sources(self) -> None:
        # Scanning 45,000+ ObjC classes via objc_copyClassList/objc_getClassList in dyld init
        # adds >1.3s warm (and 4-6s+ cold-cache NAND page-in) stall before main().
        for path in sorted((ROOT / "native").glob("*")):
            if path.suffix not in (".m", ".c", ".h"):
                continue
            code = re.sub(r"//.*", "", path.read_text(encoding="utf-8", errors="ignore"))
            code = re.sub(r"/\*[\s\S]*?\*/", "", code)
            with self.subTest(file=path.name):
                self.assertNotIn("objc_copyClassList", code)
                self.assertNotIn("objc_getClassList", code)

    def test_policy_checks_cheap_prefix_before_protected_token_scan(self) -> None:
        fn_start = self.policy.index("FQXClassNameIsBookstorePromoPopupClass(")
        fn_body = self.policy[fn_start:fn_start + 800]
        prefix_idx = fn_body.index('FQXAsciiHasPrefixCI(clsName, "SS")')
        prot_idx = fn_body.index("FQXClassNameIsProtectedSystemOrSecurityDialog(clsName)")
        self.assertLess(prefix_idx, prot_idx)

    def test_content_cleanup_caches_prefs_prechecks_trampolines_and_defers_non_launch_hooks(self) -> None:
        self.assertIn("sFQXContentPrefsGen", self.content)
        self.assertIn("FQXInvalidateContentPrefsCache", self.content)
        self.assertIn("FQXClassMatchesMethod", self.content)
        self.assertIn("FQX_INSTALL_BLOCK_HOOK", self.content)
        self.assertIn("FQXShouldSuppressPresentedPromoVC", self.content)
        installer = self.content[self.content.index("void FQXInstallContentCleanupHooks(void){"):]
        self.assertIn("InstallColdStartWelfarePendantGates();", installer)
        self.assertIn("InstallColdStartBookstorePopupGates();", installer)
        self.assertIn("FQXSchedulePostLaunch(0.20", installer)
        self.assertIn("FQXSchedulePostLaunch(0.45", installer)
        # Ensure heavy audio/reader hooks are only installed inside deferred post-launch blocks
        before_defer = installer[:installer.index("FQXSchedulePostLaunch")]
        self.assertNotIn("InstallAudioAdAndDurationGateHooks();", before_defer)
        self.assertNotIn("InstallAudioBookSyncAndRemoteHooks();", before_defer)
        self.assertNotIn("InstallDeferredShortVideoAdGates();", before_defer)

    def test_post_launch_scheduler_anchored_on_first_frame_not_premature_did_finish_launching(self) -> None:
        self.assertIn("void FQXSchedulePostLaunch(", self.cleanup)
        self.assertIn("notifyFirstPageDidAppear", self.cleanup)
        self.assertIn("UIApplicationDidBecomeActiveNotification", self.cleanup)
        self.assertNotIn("UIApplicationDidFinishLaunchingNotification", self.cleanup)
        self.assertIn("FQXSchedulePostLaunch(0.45", self.cleanup)
        self.assertIn("FQXSchedulePostLaunch(15.0", self.cleanup)
        # Non-aggressive background cleanup must avoid copying full host NSUserDefaults dictionaryRepresentation
        purge_body = self.cleanup[self.cleanup.index("FQXPurgeHistoricalResidueImpl("):]
        self.assertIn("if (!aggressiveLogs)", purge_body)

    def test_motion_defers_post_first_frame_and_avoids_sync_defaults_write_in_snapshot(self) -> None:
        self.assertIn("FQXSchedulePostLaunch(dramaStageDelay", self.motion)
        self.assertIn("FQXSchedulePostLaunch(0.50", self.motion)
        self.assertIn("sFQXMotionPostLaunchActive", self.motion)
        self.assertIn("FQXShouldSuppressPresentedPromoVC", self.motion)
        self.assertIn("kFQXShareInspectPendingKey", self.motion)
        # Legacy DockCollapseMode migration must be deferred asynchronously, never sync inside FQXHotPrefsSnapshot
        snap_start = self.motion.index("FQXHotPrefsSnapshot(void)")
        snap_body = self.motion[snap_start:snap_start + 9000]
        self.assertNotIn("[ud setInteger:", snap_body)
        self.assertNotIn("[ud setBool:", snap_body)

    def test_diagnostics_hub_zero_alloc_sampling_static_skip_and_no_eager_sdk_init(self) -> None:
        self.assertIn("FQXIncrementHookCounter", self.hub)
        self.assertIn("FQXURLCandidateIsStaticAsset", self.hub)
        self.assertIn("FQXClassIsSubclassOfSafe", self.hub)
        self.assertIn("FQXSchedulePostLaunch(1.0", self.hub)
        # Must not call [tc isSubclassOfClass:] (triggers +initialize on BDTuring classes)
        self.assertNotIn("isSubclassOfClass:UIView.class", self.hub)
        # Must not eagerly probe host account singletons during diagnostics_hub_ready
        ready_idx = self.hub.index('@"diagnostics_hub_ready"')
        ready_block = self.hub[ready_idx:ready_idx + 450]
        self.assertNotIn("FQXProbeAccountLoggedIn", ready_block)
        self.assertIn('@"accountProbeDeferred"', ready_block)


if __name__ == "__main__":
    unittest.main()
