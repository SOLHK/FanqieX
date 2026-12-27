"""Regression contract tests for FanqieX 2.0.4 smoothness, cold launch, Liquid Glass UI, FQXSettingsMenu, and separate arm64/arm64e builds."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "repair162"))

from build_book_export import validate_binary
from extend_macho import _code_directory, align, commands
from macho_tools import verify_signature
from merge_book_export import (
    ARM64E_STUB_PATCHES,
    ARM64E_TRAMPOLINE_AT,
    ARM64E_TRAMPOLINE_WORDS,
    CFSTRING_ISA_AUTH_BITS,
    DATA_IN_CODE,
    EXPORTS,
    FIXUPS,
    FUNCTIONS,
    LC_BUILD_VERSION,
    LC_ID_DYLIB,
    LC_SOURCE_VERSION,
    LC_UUID,
    PAGE,
    SIGNATURE,
    imports_blob,
    merge,
    starts_encode,
    unwind_blob,
)


def _make_core_220_from_baseline() -> bytes:
    raw = bytearray((ROOT / "baseline" / "FanqieAdBlock-1.5.8.dylib").read_bytes())
    struct.pack_into("<I", raw, 0x818, 0x22000)
    cmds = commands(raw)
    id_cmd = next(c for c in cmds if c["cmd"] == LC_ID_DYLIB)
    enc = b"@rpath/FanqieX-2.2.0.dylib\0"
    rc = bytearray(id_cmd["raw"])
    rc[24:] = enc.ljust(len(rc) - 24, b"\0")
    raw[id_cmd["offset"]:id_cmd["offset"] + len(rc)] = rc
    sign_at, _ = struct.unpack_from("<II", next(c for c in cmds if c["cmd"] == SIGNATURE)["raw"], 8)
    cd = sign_at + 24
    hash_offset, = struct.unpack_from(">I", raw, cd + 16)
    slots, = struct.unpack_from(">I", raw, cd + 28)
    for slot in range(slots):
        s = slot * 4096
        at = cd + hash_offset + 32 * slot
        raw[at:at + 32] = hashlib.sha256(raw[s:min(s + 4096, sign_at)]).digest()
    return bytes(raw)


def _make_synthetic_export(arch: str = "arm64", ptr_format: int | None = None,
                           include_settings_menu: bool = True) -> bytes:
    is_arm64e = (arch == "arm64e")
    if ptr_format is None:
        ptr_format = 12 if is_arm64e else 6
    subtype = 0x80000002 if is_arm64e else 0
    install = f"@rpath/FanqieX-2.2.0-{arch}.dylib"
    img = bytearray(0x18000)

    struct.pack_into("<II", img, 0x2000, 0xD65F03C0, 0xD65F03C0)
    cnames = b"FQXBookExportPlugin\0" + (b"FQXSettingsMenu\0" if include_settings_menu else b"FQXAuxHelper\0")
    name0_off = 0x2100
    name1_off = 0x2100 + len(b"FQXBookExportPlugin\0")
    img[0x2100:0x2100 + len(cnames)] = cnames
    uw = unwind_blob([(0x2000, 0x02000000)], 0x2008, (), [])
    img[0x2200:0x2200 + len(uw)] = uw
    struct.pack_into("<II", img, 0x10000, 0, 64)

    dc_slots = [
        (0x10008, "rebase", 0x14000),
        (0x10010, "rebase", 0x14030),
        (0x10018, "rebase", 0x14000),
        (0x10020, "rebase", 0x14030),
        (0x10028, "bind", 0),
        (0x10118, "rebase", name0_off),
        (0x10160, "rebase", name1_off),
    ]
    data_slots = [
        (0x14020, "auth_rebase" if is_arm64e else "rebase", 0x10100),
        (0x14050, "auth_rebase" if is_arm64e else "rebase", 0x10148),
    ]

    def encode_seg_chain(seg_off: int, slot_list):
        stride = 8 if is_arm64e else 4
        for i, (off, kind, target) in enumerate(slot_list):
            nxt = 0 if i + 1 == len(slot_list) else (slot_list[i + 1][0] - off) // stride
            if is_arm64e:
                if kind == "rebase":
                    val = (nxt << 51) | target
                elif kind == "auth_rebase":
                    val = (1 << 63) | (nxt << 51) | (2 << 49) | (1 << 48) | (0x61F8 << 32) | target
                else:
                    val = (1 << 62) | (nxt << 51) | target
            else:
                val = ((1 << 63) | (nxt << 51) | target) if kind == "bind" else ((nxt << 51) | target)
            struct.pack_into("<Q", img, off, val)
        return struct.pack("<IHHQIHH", 24, PAGE, ptr_format, seg_off, 0, 1, slot_list[0][0] - seg_off)

    starts = [b"", encode_seg_chain(0x10000, dc_slots), encode_seg_chain(0x14000, data_slots), b""]
    fixups_table = imports_blob(starts, [(1, False, "_objc_msgSend")])
    exports_table = b"\0" * 8
    func_starts_table = starts_encode([0x2000, 0x2004])
    symtab_bytes = bytes(16)
    strtab_bytes = b"\0fanqiex\0"

    linkedit = bytearray()

    def add_le(blob: bytes) -> tuple[int, int]:
        linkedit.extend(bytes(align(len(linkedit), 8) - len(linkedit)))
        off = 0x18000 + len(linkedit)
        linkedit.extend(blob)
        return off, len(blob)

    fix_off, fix_sz = add_le(fixups_table)
    exp_off, exp_sz = add_le(exports_table)
    fn_off, fn_sz = add_le(func_starts_table)
    sym_off, _ = add_le(symtab_bytes)
    str_off, str_sz = add_le(strtab_bytes)

    img.extend(linkedit)
    img.extend(bytes(align(len(img), 16) - len(img)))
    sign_at = len(img)
    sig = _code_directory(install.rsplit("/", 1)[-1], sign_at, {
        "exec_segment_base": 0, "exec_segment_limit": 0x10000, "exec_segment_flags": 0,
    })
    img.extend(sig)

    def sec_rec(secname: str, segname: str, addr: int, size: int, align_pow: int = 3, flags: int = 0) -> bytes:
        return struct.pack("<16s16sQQ8I", secname.encode().ljust(16, b"\0"),
                           segname.encode().ljust(16, b"\0"), addr, size, addr, align_pow, 0, 0, flags, 0, 0, 0)

    def seg_cmd(name: str, vm: int, vmsz: int, foff: int, fsz: int, maxp: int, initp: int,
                secs: list[bytes], flags: int = 0) -> bytes:
        head = struct.pack("<II16s4Q4I", 0x19, 72 + 80 * len(secs), name.encode().ljust(16, b"\0"),
                           vm, vmsz, foff, fsz, maxp, initp, len(secs), flags)
        return head + b"".join(secs)

    def dylib_cmd(kind: int, path: str) -> bytes:
        enc = path.encode() + b"\0"
        csz = align(24 + len(enc), 8)
        return struct.pack("<6I", kind, csz, 24, 2, 0x10000, 0x10000) + enc.ljust(csz - 24, b"\0")

    le_sz = len(img) - 0x18000
    lcmds = [
        seg_cmd("__TEXT", 0, 0x10000, 0, 0x10000, 5, 5, [
            sec_rec("__text", "__TEXT", 0x2000, 8, 2, 0x80000400),
            sec_rec("__objc_classname", "__TEXT", 0x2100, len(cnames), 0, 0x2),
            sec_rec("__unwind_info", "__TEXT", 0x2200, len(uw), 2, 0),
            sec_rec("__fq_unwind", "__TEXT", 0x4000, 0x8000, 2, 0),
        ]),
        seg_cmd("__DATA_CONST", 0x10000, PAGE, 0x10000, PAGE, 3, 3, [
            sec_rec("__objc_imageinfo", "__DATA_CONST", 0x10000, 8, 2, 0),
            sec_rec("__objc_nlclslist", "__DATA_CONST", 0x10008, 16, 3, 0x10000000),
            sec_rec("__objc_classlist", "__DATA_CONST", 0x10018, 16, 3, 0x10000000),
            sec_rec("__got", "__DATA_CONST", 0x10028, 8, 3, 0x6),
            sec_rec("__objc_const", "__DATA_CONST", 0x10100, 0x90, 3, 0),
        ], flags=0x10),
        seg_cmd("__DATA", 0x14000, PAGE, 0x14000, PAGE, 3, 3, [
            sec_rec("__objc_data", "__DATA", 0x14000, 0x60, 3, 0),
        ]),
        seg_cmd("__LINKEDIT", 0x18000, align(le_sz, PAGE), 0x18000, le_sz, 1, 1, []),
        dylib_cmd(LC_ID_DYLIB, install),
        struct.pack("<II16s", LC_UUID, 24, uuid4().bytes),
        struct.pack("<6I", LC_BUILD_VERSION, 24, 2, 0x000F0001, 0x001B0300, 0),
        struct.pack("<IIQ", LC_SOURCE_VERSION, 16, 0),
        struct.pack("<4I", FIXUPS, 16, fix_off, fix_sz),
        struct.pack("<4I", EXPORTS, 16, exp_off, exp_sz),
        struct.pack("<6I", 0x2, 24, sym_off, 1, str_off, str_sz),
        struct.pack("<20I", 0xB, 80, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        struct.pack("<4I", FUNCTIONS, 16, fn_off, fn_sz),
        struct.pack("<4I", DATA_IN_CODE, 16, fn_off + fn_sz, 0),
        dylib_cmd(0xC, "/usr/lib/libobjc.A.dylib"),
        dylib_cmd(0xC, "/usr/lib/libSystem.B.dylib"),
        dylib_cmd(0xC, "/System/Library/Frameworks/Foundation.framework/Foundation"),
        dylib_cmd(0xC, "/System/Library/Frameworks/UIKit.framework/UIKit"),
        struct.pack("<4I", SIGNATURE, 16, sign_at, len(sig)),
    ]
    hdr = b"".join(lcmds)
    struct.pack_into("<8I", img, 0, 0xFEEDFACF, 0x100000C, subtype, 6, len(lcmds), len(hdr), 0x00100085, 0)
    img[32:32 + len(hdr)] = hdr
    cd = sign_at + 24
    hash_offset, = struct.unpack_from(">I", img, cd + 16)
    slots, = struct.unpack_from(">I", img, cd + 28)
    for slot in range(slots):
        s = slot * 4096
        at = cd + hash_offset + 32 * slot
        img[at:at + 32] = hashlib.sha256(img[s:min(s + 4096, sign_at)]).digest()
    return bytes(img)


class Smoothness204ContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.motion = (ROOT / "native" / "FanqieXMotion.m").read_text(encoding="utf-8")
        self.dock = (ROOT / "native" / "FanqieXDetachedDock.m").read_text(encoding="utf-8")
        self.naloia = (ROOT / "native" / "FanqieXNaloia.m").read_text(encoding="utf-8")
        self.cleanup = (ROOT / "native" / "FanqieXCleanup.m").read_text(encoding="utf-8")
        self.nav_prefs = (ROOT / "native" / "FanqieXNavigationPreferences.m").read_text(encoding="utf-8")
        self.settings_menu = (ROOT / "native" / "FanqieXSettingsMenu.m").read_text(encoding="utf-8")
        self.verify_py = (ROOT / "scripts" / "verify162.py").read_text(encoding="utf-8")
        self.verify_yml = (ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8")
        self.xcode_yml = (ROOT / ".github" / "workflows" / "xcode27.yml").read_text(encoding="utf-8")

    def test_release_220_identity_and_docs(self) -> None:
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "2.2.0")
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.4.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.5.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.6.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.7.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.8.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.0.9.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.1.0.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.1.1.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.1.4.md").is_file())
        self.assertTrue((ROOT / "docs" / "REPAIR_2.2.0.md").is_file())
        self.assertIn("--fast", self.verify_py)
        self.assertIn("fast_flag=(--fast)", self.verify_yml)
        self.assertIn("runs-on: macos-26", self.xcode_yml)
        self.assertNotIn("runs-on: xcode-27", self.xcode_yml)

    def test_reader_audio_only_decorates_native_content(self) -> None:
        for name in ('SSReaderAudioAdapter', 'SSAudioPlayIndicatorView', 'showSyncTTSBtn',
                     'audioFloatingViewFrame', 'saveAudioFloatingViewFrame:'):
            self.assertNotIn(name, self.motion)
        glass = (ROOT / 'native' / 'AlignedGlass.m').read_text(encoding='utf-8')
        hooks = [line.split('"')[3] for line in glass.splitlines()
                 if line.strip().startswith('Hook("SSAudioPlayIndicatorView",')]
        self.assertEqual(hooks, ['layoutSubviews', 'willMoveToSuperview:'])
        self.assertIn('"SSShortVideoPlayIndicatorView", "didMoveToWindow"', self.motion)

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

    def test_bottom_dock_120hz_tap_frame0_sync_and_bookshelf_cold_launch(self) -> None:
        for token in (
            "_dockCachedPlatter",
            "_dockAppliedMaterialStamp",
            "_dockLastShownDetached",
            "FQXScheduleCYLGlassResample",
            "FQXShelfAdaptProbeStamp",
            "FQXShelf525LayoutStamp",
            "FQXInstallShelfPostGlassHooks",
            "FQXInstallDramaAndMinePostGlassHooks",
        ):
            with self.subTest(motion_token=token):
                self.assertIn(token, self.motion)

        did_select = self.motion[self.motion.index("- (void)tabBar:(UITabBar *)tabBar didSelectItem:(UITabBarItem *)item"):]
        did_select = did_select[:1500]
        self.assertIn("[keepSelf triggerHostNavigationForHostIndex:hostIdx", did_select)
        self.assertNotIn("dispatch_async(", did_select)
        trigger_nav = self.motion[self.motion.rindex("- (void)triggerHostNavigationForHostIndex:(NSUInteger)hostIdx"):]
        trigger_nav = trigger_nav[:trigger_nav.index("\n- (", 1)]
        self.assertIn("FQXScheduleCYLGlassResample(", trigger_nav)

        for token in (
            "StartupSetSelectedViewController",
            "StartupSetViewControllersAnimated",
            "StartupTabViewDidAppear",
            "notifyFirstPageDidAppear",
        ):
            with self.subTest(nav_token=token):
                self.assertIn(token, self.nav_prefs)
        self.assertIn("FQXSchedulePostLaunchAfterFirstFrame", self.cleanup)

    def test_screenshots_2_through_7_liquid_glass_and_book_cover_color_contracts(self) -> None:
        for token in (
            # Fig 2: Mine profile '>' 36x36 circular glass aligned with top-right menu button
            "FQXSyncMineProfileArrowGlass",
            # Fig 3: Search top bar < / search input unclipped capsule / 搜索 / 搜索历史 trash glass
            "FQXSyncSearchNavigationBarGlass",
            "FQXFixSearchInputCapsuleEdges",
            "FQXSyncSearchHistoryTrashInRoot",
            "SSSearchNavigationBar",
            "SSCustomSearchNavigationBar",
            # Fig 4 & 5: History & Favorites uniform 58x30 Liquid Glass sub-pills aligned with top bar
            "FQXResolveShelf525HorizontalAnchors",
            "FQXApplyUnifiedGlassToSubPill",
            "FQXSyncHistoryFilterRowGlassAndAlignment",
            "FQXSyncFavoritesHeaderRowGlassAndAlignment",
            "SSVideoCollectHeaderCell",
            # Fig 6: Preserve book cover original full-color artwork in SSReadingSharePanel
            "FQXIsShareSheetCoverOrArtworkImageView",
            "FQXViewWrapsShareBookCover",
            # Fig 7: Book Circle / Forum anomalous top glass block suppression + top & bottom 去发表 glass
            "FQXSyncForumHybridNavigationBarGlass",
            "FQXStyleCommunityPublishGlassView",
            "FQXScanAndStyleForumFloatingPublishInRoot",
            "BDUGLynxNavigationBar",
            "AnnieXDefaultNavigationBar",
            "SSCommunityPublishButton",
            "SSDoubleRowUgcProduceEntranceView",
        ):
            with self.subTest(ui_token=token):
                self.assertIn(token, self.motion)

    def test_modern_settings_menu_enforced_and_dual_arch_ci_separate_artifacts(self) -> None:
        self.assertIn("+ (void)load", self.settings_menu)
        self.assertIn("FQXSettingsNavInitWithRootHook", self.settings_menu)
        self.assertIn('[owner loadViewIfNeeded];', self.settings_menu)

        # CI must build and upload arm64 and arm64e as separate packages (never lipo/fat merged)
        self.assertIn("--arch arm64 --arch-suffix", self.xcode_yml)
        self.assertIn("--arch arm64e --arch-suffix", self.xcode_yml)
        self.assertNotIn("lipo", self.xcode_yml)
        self.assertNotIn("lipo", self.verify_yml)
        self.assertIn("name: FanqieX-2.2.0-arm64", self.verify_yml)
        self.assertIn("name: FanqieX-2.2.0-arm64e", self.verify_yml)
        self.assertIn("--arch arm64", self.verify_yml)
        self.assertIn("--arch arm64e", self.verify_yml)

    def test_v209_dock_platter_alignment_style_reset_and_reader_listen_optics(self) -> None:
        for token in (
            "FQXFindBestPlatterOfClass",
            "FQXAlignCompatTabBarButtonsToPlatter",
            "FQXOwnedDockTabBar",
            "FQXResolveActiveTabPageDarkPolarity",
            "FQXInvalidatePlatterStyleCacheOnBar",
            "syncLiveDockStyleAndMaterialImmediate",
            "HookSSTabBarControllerSetSelectedIndex",
            "FQXSyncAllTrackedDockStylesOnTabSwitch",
            "FQXIsViewInsideReaderBottomToolbar",
            "FQXNormalizeReaderBottomToolItemOptics",
            "FQXSyncReaderBottomToolViewOptics",
            "HookReaderBottomToolViewPostLayout",
        ):
            with self.subTest(v209_token=token):
                self.assertIn(token, self.motion)
        self.assertNotIn('"SSTabBarController", "setSelectedViewController:"', self.motion)
        self.assertEqual(self.nav_prefs.count('ReplaceHostMethod(tabs, @selector(setSelectedViewController:)'), 1)
        setter = self.nav_prefs.split("static void StartupSetSelectedViewController(", 1)[1].split("\n}", 1)[0]
        self.assertLess(setter.index("vc = ColdStartRedirectToVC;"),
                        setter.index("NativeSetSelectedViewController(tabs, selector, vc);"))
        self.assertLess(setter.index("NativeSetSelectedViewController(tabs, selector, vc);"),
                        setter.index("FQXSyncAllTrackedDockStylesOnTabSwitch();"))

    def test_v208_capsule_width_popover_captcha_spacing_favorites_and_circle_fixes(self) -> None:
        content_cleanup = (ROOT / "native" / "FQXContentCleanup.m").read_text(encoding="utf-8")
        diag_hub = (ROOT / "native" / "FanqieXDiagnosticsHub.m").read_text(encoding="utf-8")
        for token in (
            # Fig 1a & 1b: Widened 92x30 / 88x30 dual capsule + circular standalone + untouched Auto-Layout button frames
            "CGFloat halfW = (rootW >= 400.0) ? 46.0 : 44.0;",
            "const CGFloat singleW = pillH;",
            "searchBtn.translatesAutoresizingMaskIntoConstraints",
            "moreBtn.translatesAutoresizingMaskIntoConstraints",
            # Fig 2: Mine sidebar dimmer guarded by drawer visibility + non-messaging direct Ivar read
            "FQXIsMineSidebarDrawerActiveInWindow",
            "FQXDirectReadViewIvar",
            # Fig 3-6: Unified 6.0pt capsule spacing across root tabs, book filters, history, and favorites
            "kFQXUnifiedShelfPillGap = 6.0",
            "kFQXUnifiedSubPillGap = 6.0",
            "FQXPlanCompactHorizontalStripEx",
            "FQXSyncShelfRootTabCategorySpacing",
            # Fig 5: Favorites filter UILabel flat background clearing + dynamic sub-pill hook + VC hooks
            "FQXClearPillFlatDescendantsDepth",
            "FQXInstallSubPillDynamicLayoutHookIfNeeded",
            "HookShelfFavoritesDidAppear",
            "HookShelfFavoritesDidLayout",
            "HookShelf525DidScrollSelectTab",
            # Fig 6: FQXGlassBackground167 foreign UIButton glass suppression & press-target detachment
            "FQXGlassBackground167",
            "FQXIsForeignGlassBackgroundSubview",
            "FQXCtrlForeignPressDetachedKey",
        ):
            with self.subTest(v208_token=token):
                self.assertIn(token, self.motion)

        # Bookshelf secondary '...' menu items protected from promo popup removal
        self.assertIn('@"导入图书"', content_cleanup)
        self.assertIn('@"书架管理"', content_cleanup)
        # DiagnosticsHub skips background off-thread polling on TTHttpTaskChromium when BDRpcAsyncOperation exists
        self.assertIn("FQXIsSecurityOrAuthEndpoint", diag_hub)
        self.assertIn("for (int i = 0; !rpcOp && kTTClasses[i]; ++i)", diag_hub)

    def test_v207_shelf_centering_dock_touch_sidebar_and_comment_corners(self) -> None:
        for token in (
            # Fix 1: 30pt-tall top-right capsule mounted on coordRoot + dynamic 4-way slot centering
            "const CGFloat pillH = kFQXUnifiedSubPillHeight;",
            "CGFloat halfW = (rootW >= 400.0) ? 46.0 : 44.0;",
            "const CGFloat singleW = pillH;",
            "FQXOpticallyPlaceButtonGlyphInSurfaceSlot",
            "referenceSurface",
            "slotRectInSurface",
            # Fix 2: Dock interactivity preserved across shelf top button push/pop & tab switches
            "restoreActiveDockTouchInteractivityIfExpanded",
            "FQXEnsureActiveDockInteractiveAndExpanded",
            # Fix 3: Mine left-swipe sidebar gray dimming mask removal (main page + bottom 74pt tab strip)
            "FQXSetSidebarDimmerZeroMask",
            "FQXNeutralizeMineSidebarDimmingInWindow",
            "HookSSTabBarSetFrame",
            "HookSidebarViewWillAppear",
            "HookSidebarViewDidLayout",
            # Fix 4: 30.0pt continuous-curvature top corners on comment sheets
            "kFQXCommentSheetTopCornerRadius = 30.0",
            "FQXApplySheetContinuousTopCorners",
            "FQXSaveAndApplyContinuousTopCornerOnView",
        ):
            with self.subTest(v207_token=token):
                self.assertIn(token, self.motion)

        # Ensure setNativeDockVisible resets feed compact BEFORE clearing _nativeDockActive = NO
        # and restores active dock touch interactivity on visible == YES.
        set_vis = self.motion[self.motion.index("- (void)setNativeDockVisible:(BOOL)visible restoreProxy:(BOOL)restoreProxy {"):]
        set_vis = set_vis[:set_vis.index("\n}\n") + 3]
        self.assertLess(
            set_vis.index("[self setFeedCompact:NO animated:NO];"),
            set_vis.index("self->_nativeDockActive = visible;"),
        )
        self.assertIn("[self restoreActiveDockTouchInteractivityIfExpanded];", set_vis)

    def test_v206_ui_polish_and_dock_shield_contracts(self) -> None:
        for token in (
            # Fig 1 & 3: Elongated 96x36 connected Liquid Glass bar, 21pt/20pt uncrushed glyphs, persistent across History sub-tab switches
            "FQXManagedGlyphSpec",
            "FQXApplyManagedGlyphSpecImmediate",
            "FQXLowestCommonHeaderContainer",
            "CGFloat halfW = (rootW >= 400.0) ? 46.0 : 44.0;",
            "HookShelfHistoryDidSelectTab",
            # Fig 2: Frame-0 History left alignment immune to horizontal pager scroll offset & JXCategoryView centering
            "BOOL unifyHistoryGlass = (kind == FQXShelfStripKindHistoryFilter) && FQXGlassEnabled();",
            "HookCategoryBaseCellLayout",
            # Fig 4: Enlarged 52x52 Reader '听' floating Liquid Glass button
            "kFQXReaderListenDiscDiameter = 52.0",
            "FQXComputeReaderListenDiscFrameInControl",
            # Fig 5: Offset-agnostic SSTabBar hook installation + UIWindow hitTest safety shield
            "FQXHookInstValidated",
            "HookWindowHitTestForActiveDock",
        ):
            with self.subTest(v206_token=token):
                self.assertIn(token, self.motion)

    def test_v205_fanqie_749_ui_and_dock_touch_contracts(self) -> None:
        for token in (
            # Fig 1: Shelf top-right connected 76x36 dual-button Liquid Glass bar + 7.4.9 '筛选 v' capsule fit
            "FQXStyleShelfTopRightButtonGroup",
            "FQXEnsureConnectedPillDivider",
            "FQXSuppressForeignGlassInControl",
            "FQXStyleSingleShelfFilterActionButton",
            "FQXStyleShelfFilterActionButtonsInHeader",
            "FQReaderSaaSBaseButton",
            "updateFilterShow:",
            "configFullGenreSelectedModel:categoryOrder:",
            "configOptionModel:filterOption:",
            # Fig 2: History [短篇][漫画][话题] left-alignment with [书架]
            "FQXDisableCategoryCenteringIfSupported",
            "setAverageCellSpacingEnabled:",
            "FQXInstallHistoryLeftCVHookIfNeeded",
            # Fig 3: Favorites [全部][短剧][漫剧] Liquid Glass + AutoLayout-proof [编辑] alignment
            "FQXInstallFavoritesStripCVHookIfNeeded",
            "FQXCollectDirectFilterPillsInStrip",
            # Fig 4: Reader '听' floating speech button optical ink-rect scaling & centering
            "FQXMeasureImageNormalizedInkRect",
            "FQXOpticallyPlaceButtonGlyph",
            "FQXSyncReaderSpeechButtonGlassAndGlyph",
            "FQXSyncReaderFloatingCommonButtonGlass",
            "FQReaderSaaSReaderSpeechButton",
            "SSReaderFloatingCommonButton",
            "readerInsertedViewBackgroundConfigChange:",
            # Fig 5: Bottom Dock '我的' tap passthrough prevention on iOS 27.4 / Fanqie 7.4.9
            "FQXInteractiveDockRectInBar",
        ):
            with self.subTest(v205_token=token):
                self.assertIn(token, self.motion)

        # Ensure deprecated UIGraphicsPushContext is not used (Xcode 27 -Werror safety)
        self.assertNotIn("UIGraphicsPushContext", self.motion)

        # Ensure HookSSTabBarHitTest claims touches inside Dock capsule when UITabBar hitTest returns nil
        hit_hook = self.motion[self.motion.index("HookSSTabBarHitTest("):]
        hit_hook = hit_hook[:hit_hook.index("\n}\n")]
        self.assertIn("hit = dock;", hit_hook)

    def test_separate_arm64_and_arm64e_macho_merge_pac_bridge_and_fat_rejection(self) -> None:
        core = _make_core_220_from_baseline()
        exp_arm64 = _make_synthetic_export("arm64", ptr_format=6, include_settings_menu=True)
        exp_arm64e = _make_synthetic_export("arm64e", ptr_format=12, include_settings_menu=True)

        merged_64, rep_64 = merge(core, exp_arm64)
        merged_64e, rep_64e = merge(core, exp_arm64e)

        self.assertEqual(rep_64["arch"], "arm64")
        self.assertFalse(rep_64["fat_binary"])
        self.assertEqual(struct.unpack_from("<4I", merged_64), (0xFEEDFACF, 0x100000C, 0, 6))
        self.assertIn("FQXSettingsMenu", rep_64["export_nonlazy_objc_classes"])
        self.assertTrue(verify_signature(merged_64)["page_hashes_valid"])

        self.assertEqual(rep_64e["arch"], "arm64e")
        self.assertFalse(rep_64e["fat_binary"])
        self.assertTrue(rep_64e["core_arm64e_objc_pac_bridge"])
        self.assertEqual(struct.unpack_from("<4I", merged_64e), (0xFEEDFACF, 0x100000C, 0x80000002, 6))
        self.assertIn("FQXSettingsMenu", rep_64e["export_nonlazy_objc_classes"])
        self.assertTrue(verify_signature(merged_64e)["page_hashes_valid"])

        delta = int(rep_64e["core_vm_delta"], 16)
        # Verify core ObjC runtime stubs 0xa580, 0xa58c, 0xa598 branch to xpaci/paciza bridge at 0xfe80
        for stub_off, expected_patch in ARM64E_STUB_PATCHES:
            self.assertEqual(struct.unpack_from("<3I", merged_64e, delta + stub_off), expected_patch)
        tramp_words = struct.unpack_from(f"<{len(ARM64E_TRAMPOLINE_WORDS)}I",
                                         merged_64e, delta + ARM64E_TRAMPOLINE_AT)
        self.assertEqual(tramp_words, ARM64E_TRAMPOLINE_WORDS)

        # Verify CFConstantString isa slot at core 0x112f8 carries DA(27361, addr) PAC auth bind
        cf_isa_word, = struct.unpack_from("<Q", merged_64e, delta + 0x112F8)
        self.assertEqual(cf_isa_word & ~((0x7FF << 51) | 0xFFFFFF), CFSTRING_ISA_AUTH_BITS)

        with tempfile.TemporaryDirectory() as td:
            p64 = Path(td) / "FanqieX-2.2.0-arm64.dylib"
            p64e = Path(td) / "FanqieX-2.2.0-arm64e.dylib"
            p64.write_bytes(merged_64)
            p64e.write_bytes(merged_64e)
            v64 = validate_binary(p64, "@rpath/FanqieX-2.2.0-arm64.dylib", arch="arm64")
            v64e = validate_binary(p64e, "@rpath/FanqieX-2.2.0-arm64e.dylib", arch="arm64e")
            self.assertEqual(v64["arch"], "arm64")
            self.assertEqual(v64e["arch"], "arm64e")
            # Cross-architecture mismatch must be rejected
            with self.assertRaises(ValueError):
                validate_binary(p64, "@rpath/FanqieX-2.2.0-arm64.dylib", arch="arm64e")
            with self.assertRaises(ValueError):
                validate_binary(p64e, "@rpath/FanqieX-2.2.0-arm64e.dylib", arch="arm64")

        # Fat / universal binary header must be rejected
        fat_fake = b"\xca\xfe\xba\xbe" + bytes(64)
        with self.assertRaises(ValueError):
            merge(core, fat_fake)

        # Export missing FQXSettingsMenu must be rejected for 2.0.7
        exp_no_menu = _make_synthetic_export("arm64", ptr_format=6, include_settings_menu=False)
        with self.assertRaises(ValueError):
            merge(core, exp_no_menu)

    def test_212_shelf_capsules_comment_switches_and_more_menu_guard(self) -> None:
        aligned = (ROOT / "native" / "AlignedGlass.m").read_text(encoding="utf-8")
        backup = (ROOT / "native" / "FanqieXSettingsBackup.m").read_text(encoding="utf-8")

        # 1. Bookshelf / History / Favorites buttons restored to full capsule corners (no 10pt squircle override)
        self.assertNotIn("ShelfContinuousCorners", aligned)
        self.assertNotIn("FQXStyleShelfCorners", self.motion)
        self.assertNotIn("FQXEnsureControlGlassSurfaceWithShape", self.motion)

        # 2. Comment chevron + same-series switches wired across Cleanup, Backup, SettingsMenu, and Motion
        self.assertIn('X(CommentSameSeries, "CommentSameSeries", "显示评论区同系列作品", "comment", YES)', self.cleanup)
        self.assertIn('[key isEqualToString:CommentSameSeriesKey]', self.cleanup)
        self.assertIn('@"FanqieX.CommentSameSeries.1": @YES', backup)
        self.assertIn('@"FanqieX.CommentSameSeries.1":', self.settings_menu)
        self.assertIn('arrowMirror.title = @"隐藏评论区收起箭头";', self.settings_menu)
        for token in (
            "CommentSameSeriesPrefKey",
            "DramaShowCommentArrowPrefKey",
            "FQXCommentSameSeriesEnabled",
            "FQXDramaShowCommentArrowEnabled",
            "FQXApplyDramaCommentArrowState",
            "FQXTrackedCommentArrowButtons",
            "FQXTrackedDynamicSameSeriesBanners",
            "FQXCommentSearchEntranceShouldHide",
            "FQXCommentBannerKindSameSeries",
            'containsString:@"同系列作品"',
        ):
            with self.subTest(comment_token=token):
                self.assertIn(token, self.motion)

        # 3. Bookshelf more-menu flash-dismiss guard across AlignedGlass and FanqieXMotion
        self.assertIn("ShelfMenuOpen(", aligned)
        self.assertIn("isShelfMoreMenuAttached", aligned)
        for token in (
            "+ (BOOL)isShelfMoreMenuAttached",
            "gFQXLastWindowTouchBeganSeq",
            "FQXShelfMenuGuardStamp",
            "FQXShelfStampMenuHandler",
            "shelf_more_dismiss_blocked",
            "FQXShelfAnyMoreMenuAttached()",
            "HookShelf525WillDisappear",
            "HookShelfSubWillDisappearGuard",
        ):
            with self.subTest(shelf_token=token):
                self.assertIn(token, self.motion)

    def test_reader_listen_unhide_and_shelf_more_after_search_regressions(self) -> None:
        content = (ROOT / "native" / "FQXContentCleanup.m").read_text(encoding="utf-8")

        # 1. Reader floating '听' button must pre-normalize while hidden, sync on setHidden:/didMoveToWindow,
        #    run inside performWithoutAnimation:, and track instances for O(1) TTS-stop refresh.
        speech_fn = self.motion[self.motion.index("static void FQXSyncReaderSpeechButtonGlassAndGlyph("):]
        speech_fn = speech_fn[:speech_fn.index("\nvoid FQXSyncReaderSpeechButtonOnMain(")]
        speech_code = "\n".join(ln for ln in speech_fn.splitlines() if not ln.lstrip().startswith("//"))
        self.assertNotIn("speechView.hidden", speech_code)
        self.assertNotIn("btn.hidden", speech_code)
        self.assertIn("[FQXTrackedReaderSpeechButtons() addObject:speechView];", speech_code)
        self.assertIn("[UIView performWithoutAnimation:^{", speech_code)

        float_fn = self.motion[self.motion.index("static void FQXSyncReaderFloatingCommonButtonGlass("):]
        float_fn = float_fn[:float_fn.index("\nstatic void FQXCollectReaderToolDescendants(")]
        float_code = "\n".join(ln for ln in float_fn.splitlines() if not ln.lstrip().startswith("//"))
        self.assertNotIn("floatingBtn.hidden", float_code)
        self.assertIn("[FQXTrackedReaderFloatingCommonButtons() addObject:floatingBtn];", float_code)
        self.assertIn("[UIView performWithoutAnimation:^{", float_code)

        self.assertIn("void FQXSyncReaderSpeechButtonOnMain(UIView *speechView)", self.motion)
        self.assertIn("FQXSyncReaderSpeechButtonOnMain((UIView *)owner);", self.cleanup)
        self.assertIn('FQXHookInstValidated("FQReaderSaaSReaderSpeechButton", "didMoveToWindow"', self.motion)
        self.assertIn('FQXHookInstValidated("SSReaderFloatingCommonButton", "setHidden:"', self.motion)
        self.assertIn('FQXHookInstValidated("SSReaderFloatingCommonButton", "didMoveToWindow"', self.motion)
        self.assertIn("0.32*NSEC_PER_SEC", content)

        # 2. Shelf '⋮' more-menu must stay functional after visiting Search and returning:
        #    - No duplicate hook collision on SSBookShelfSubViewController::viewWillAppear:
        #    - Disappear guard uses timestamps (>= stamp.openedAt), never a sticky boolean
        #    - Both SSBookShelf525ViewController appear hooks use offset-agnostic FQXHookInstValidated
        #    - HookShelfBaseButtonLayout keeps managed glyph centering active while menu is attached
        self.assertNotIn('FQXHookInstValidated("SSBookShelfSubViewController", "viewWillAppear:"', self.motion)
        self.assertIn("FQXShelfClearDisappearingFlag((UIViewController *)owner);", self.cleanup)
        self.assertIn("void FQXShelfClearDisappearingFlag(UIViewController *vc)", self.motion)
        self.assertIn("FQXShelfViewControllerDisappearedSince(openedShelf, stamp.openedAt)", self.motion)
        self.assertIn("FQXShelfViewControllerDisappearedSince(openedTab, stamp.openedAt)", self.motion)
        self.assertIn('FQXHookInstValidated("SSBookShelf525ViewController", "viewWillAppear:"', self.motion)
        self.assertIn('FQXHookInstValidated("SSBookShelf525ViewController", "viewDidAppear:"', self.motion)

        btn_hook = self.motion[self.motion.index("static void HookShelfBaseButtonLayout("):]
        btn_hook = btn_hook[:btn_hook.index("\nstatic void (*OrigShelfSubHeaderUpdateFilterShow)")]
        self.assertLess(
            btn_hook.index("FQXApplyManagedGlyphSpecImmediate(self, spec);"),
            btn_hook.index("if (FQXShelfAnyMoreMenuAttached()) return;"),
        )

    def test_no_unused_static_functions_in_modified_native_sources(self) -> None:
        for name, text in (
            ("FanqieXMotion.m", self.motion),
            ("FanqieXDetachedDock.m", self.dock),
            ("FanqieXNaloia.m", self.naloia),
            ("FanqieXSettingsMenu.m", self.settings_menu),
            ("FanqieXCleanup.m", self.cleanup),
            ("FQXContentCleanup.m", (ROOT / "native" / "FQXContentCleanup.m").read_text(encoding="utf-8")),
            ("FanqieXDiagnosticsHub.m", (ROOT / "native" / "FanqieXDiagnosticsHub.m").read_text(encoding="utf-8")),
            ("FanqieXNavigationPreferences.m", self.nav_prefs),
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

            # Verify no static C function is invoked before its first static declaration/definition
            first_decl: dict[str, int] = {}
            lines = text.splitlines()
            for idx, line in enumerate(lines, 1):
                m = re.match(r"^static\s+(?:inline\s+)?[A-Za-z0-9_<>*\s]+?\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", line)
                if m and m.group(1) not in first_decl:
                    first_decl[m.group(1)] = idx
            undeclared_calls = []
            for idx, line in enumerate(lines, 1):
                if line.lstrip().startswith("//"):
                    continue
                for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", line):
                    fn = m.group(1)
                    if fn in first_decl and idx < first_decl[fn]:
                        undeclared_calls.append((fn, idx, first_decl[fn]))
            with self.subTest(file=f"{name}:decl_order"):
                self.assertEqual(undeclared_calls, [], f"Static functions called before declaration in {name}: {undeclared_calls}")


if __name__ == "__main__":
    unittest.main()
