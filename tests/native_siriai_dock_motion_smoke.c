#include "../native/FQXSiriaiDockMotion.h"
#include "../native/FQXLayoutAndSheetPolicy.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// 1. DYe 2.0.3 SiriAI centered geometry, liquid choreography, material & breathing tests
static void check_siriai_centered_and_liquid(double screen, double capsule, double capsuleHeight,
                                             double camera, double bottomLimit) {
    double gap = camera > 0.0 ? 10.0 : 0.0;
    double width = capsule + gap + camera;
    double left = (screen - width) / 2.0;
    double previous = width;
    double previousGlyph = 1.0;
    double previousMapped = 0.0;
    for (int sample = 0; sample <= 1000; sample++) {
        double p = sample / 1000.0;
        double mapped = DKSiriaiGeometryProgress(p);
        if (sample > 0) {
            double slope = (mapped - previousMapped) * 1000.0;
            assert(slope > 0.24 && slope < 1.35);
        }
        previousMapped = mapped;
        DKSiriaiDockGeometry shape = DKSiriaiDockShape(capsule, capsuleHeight, camera, gap, bottomLimit, p);
        double groupLeft = left + shape.centerX - shape.width * 0.5;
        double groupRight = camera > 0.0 ? left + shape.cameraX + camera * shape.cameraScale * 0.5
                                         : groupLeft + shape.width;
        assert(fabs((groupLeft + groupRight) * 0.5 - screen * 0.5) < 1e-9);
        assert(shape.width > 0.0 && shape.height > 0.0 && shape.surfaceAlpha == 1.0);
        assert(shape.whiteAmount == 0.0);
        assert(groupRight - groupLeft <= previous + 1e-9);
        assert(shape.centerY + shape.height * 0.5 <= bottomLimit + 1e-9);
        assert(shape.cameraY + camera * shape.cameraScale * 0.5 <= bottomLimit + 1e-9);
        assert(fabs(shape.glyphScale - shape.cameraScale) < 1e-12);
        assert(shape.glyphScale >= 0.0 && shape.glyphScale <= previousGlyph + 1e-9);
        previousGlyph = shape.glyphScale;
        previous = groupRight - groupLeft;

        // Liquid shape invariants across both collapse (blend=0) and expand (blend=1)
        for (int b = 0; b <= 1; b++) {
            DKSiriaiLiquidGeometry liq = DKSiriaiLiquidShape(capsule, capsuleHeight, camera, gap,
                                                             bottomLimit, p, 1.0, (double)b, 0.0);
            double lLeft = left + liq.centerX - liq.width * 0.5;
            double lRight = camera > 0.0 ? left + liq.cameraX + camera * liq.cameraScale * 0.5
                                         : lLeft + liq.width;
            assert(fabs((lLeft + lRight) * 0.5 - screen * 0.5) < 1e-8);
            assert(liq.width > 0.0 && liq.height > 0.0);
            assert(liq.centerY + liq.height * 0.5 <= bottomLimit + 1e-8);
            assert(liq.surfaceAlpha == 1.0);
        }
    }

    DKSiriaiDockGeometry line = DKSiriaiDockShape(capsule, capsuleHeight, camera, gap, bottomLimit, 1.0);
    DKSiriaiDockGeometry white = DKSiriaiDockShape(capsule, capsuleHeight, camera, gap, bottomLimit, DKSiriaiWhiteProgress);
    DKSiriaiDockGeometry hidden = DKSiriaiDockShape(capsule, capsuleHeight, camera, gap, bottomLimit, DKSiriaiHiddenProgress);
    assert(line.contentAlpha == 0.0 && line.whiteAmount == 0.0 && line.surfaceAlpha == 1.0);
    assert(white.whiteAmount == 1.0 && white.surfaceAlpha == 1.0);
    assert(hidden.whiteAmount == 1.0 && hidden.surfaceAlpha == 0.0);
    assert(fabs(left + line.centerX - screen * 0.5) < 1e-9);
    assert(fabs(line.width - width * DKSiriaiLineWidthRatio) < 1e-9);

    // Liquid rebound endpoint C1 continuity & bounds
    for (int end = 0; end <= 1; end++) {
        DKSiriaiLiquidGeometry rest = DKSiriaiLiquidShape(capsule, capsuleHeight, camera, gap,
                                                          bottomLimit, (double)end, 1.0, end ? 0.0 : 1.0, 0.0);
        DKSiriaiLiquidGeometry bounced = rest;
        DKSiriaiLiquidApplyRebound(&bounced, end == 1 ? 0.04 : -0.04, width, camera, bottomLimit);
        double bLeft = left + bounced.centerX - bounced.width * 0.5;
        double bRight = camera > 0.0 ? left + bounced.cameraX + camera * bounced.cameraScale * 0.5
                                     : bLeft + bounced.width;
        assert(fabs((bLeft + bRight) * 0.5 - screen * 0.5) < 1e-8);
        assert(bounced.height > 0.0 && bounced.centerY + bounced.height * 0.5 <= bottomLimit + 1e-8);
    }

    // Material stepping, breathing, fade ticket, touch hysteresis & line palette
    double mat = 1.0;
    for (int i = 0; i < 40; i++) mat = DKSiriaiMaterialStep(mat, 1.0, 1.0, 1.0, 0, 0, 1.0 / 120.0);
    assert(fabs(mat - DKSiriaiWhiteProgress) < 1e-9);
    for (int i = 0; i < 40; i++) mat = DKSiriaiMaterialStep(mat, 1.0, 1.0, 1.0, 1, 0, 1.0 / 120.0);
    assert(fabs(mat - DKSiriaiHiddenProgress) < 1e-9);
    assert(DKSiriaiBreathEligible(1, 0, 0, 0, 0, 1.0, 0.0, 1.0, 1.0) == 1);
    assert(DKSiriaiBreathEligible(1, 1, 0, 0, 0, 1.0, 0.0, 1.0, 1.0) == 0);
    assert(DKSiriaiBreathEligible(1, 0, 1, 0, 0, 1.0, 0.0, 1.0, 1.0) == 0);
    assert(fabs(DKSiriaiBreathTakeoverScale(1.0, 0.94) - 0.94) < 1e-9);
    assert(DKSiriaiBreathTakeoverScale(1.0, 0.50) >= 0.80 - 1e-9);
    double bt = 0.94;
    for (int i = 0; i < 120; i++) bt = DKSiriaiBreathTakeoverStep(bt, 1.0 / 120.0);
    assert(bt == 1.0);
    assert(DKSiriaiCanAcceptFadeTicket(5, 5, 2, 2, 0, 1, 1) == 1);
    assert(DKSiriaiCanAcceptFadeTicket(4, 5, 2, 2, 0, 1, 1) == 0);
    assert(DKFeedDockControlAcceptsTouchWithHysteresis(0.20, 20.0, 0) == 0);
    assert(DKFeedDockControlAcceptsTouchWithHysteresis(0.20, 20.0, 1) == 1);
    assert(DKFeedDockControlAcceptsTouchWithHysteresis(0.25, 24.0, 0) == 1);
    DKFeedDockLinePalette darkPal = DKFeedDockLinePaletteForPage(0, 0.5);
    DKFeedDockLinePalette lightPal = DKFeedDockLinePaletteForPage(1, 0.5);
    assert(darkPal.fillWhite == 1.0 && lightPal.fillWhite < 0.2);
}

// 2. DYe 2.0.3 TikTok liquid geometry, optics, baseline lock, and FanqieX slot projection
static void check_tiktok_liquid_and_fanqiex_slots(void) {
    assert(FQXResolveDockCollapseMode(-1, 0, 0) == FQXDockCollapseModeOff);
    assert(FQXResolveDockCollapseMode(-1, 1, 0) == FQXDockCollapseModeLegacy);
    assert(FQXResolveDockCollapseMode(-1, 0, 1) == FQXDockCollapseModeTikTok);
    assert(FQXResolveDockCollapseMode(FQXDockCollapseModeSiriai, 1, 1) == FQXDockCollapseModeSiriai);
    assert(FQXDockCollapseModeUsesFeedMotion(FQXDockCollapseModeTikTok) == 1);
    assert(FQXDockCollapseModeUsesFeedMotion(FQXDockCollapseModeSiriai) == 1);
    assert(FQXDockCollapseModeUsesFeedMotion(FQXDockCollapseModeLegacy) == 0);

    double capsuleW = 286.0, capsuleH = 62.0, circleD = 62.0, gap = 10.0, bottomLimit = 83.0;
    double compactW = DKFeedCompactCapsuleWidth(capsuleW, circleD, gap, 3);
    double groupW = capsuleW + gap + circleD;

    DKTikTokLiquidOptics restOpt = {0};
    DKTikTokDockGeometry openRest = DKTikTokDockShapeLiquid(capsuleW, capsuleH, compactW, circleD, gap, 1, bottomLimit,
                                                            0.0, 0.0, 0.0, 1.0, 0, 0, &restOpt);
    assert(fabs(openRest.capsuleWidth - capsuleW) < 1e-9);
    assert(fabs(openRest.capsuleHeight - capsuleH) < 1e-9);
    assert(fabs(openRest.iconScale - 1.0) < 1e-9 && fabs(openRest.captionAlpha - 1.0) < 1e-9);
    assert(restOpt.rimOpacity == 0.0 && restOpt.shadowOpacity == 0.0 && restOpt.topEdgeSheen == 0.0);

    DKTikTokLiquidOptics compOpt = {0};
    DKTikTokDockGeometry compact = DKTikTokDockShapeLiquid(capsuleW, capsuleH, compactW, circleD, gap, 1, bottomLimit,
                                                           1.0, 0.0, 0.0, 0.0, 0, 0, &compOpt);
    double left = compact.capsuleCenterX - compact.capsuleWidth * 0.5;
    double right = compact.cameraX + compact.cameraDiameter * 0.5;
    assert(fabs((left + right) * 0.5 - groupW * 0.5) < 1e-8);
    assert(fabs(compact.capsuleWidth - compactW) < 1e-8);
    assert(fabs(compact.capsuleHeight - capsuleH * 0.80) < 1e-8);
    assert(fabs(compact.cameraScale - 0.80) < 1e-8);
    assert(compact.captionAlpha == 0.0);
    assert(compOpt.rimOpacity == 0.0 && compOpt.shadowOpacity == 0.0);

    // Mid-drag produces active liquid optics & centered group & non-overlapping projected slots
    DKTikTokLiquidOptics midOpt = {0};
    DKTikTokDockGeometry mid = DKTikTokDockShapeLiquid(capsuleW, capsuleH, compactW, circleD, gap, 1, bottomLimit,
                                                       0.45, 2.2, 0.5, 0.0, 1, 0, &midOpt);
    assert(midOpt.rimOpacity > 0.0 && midOpt.shadowOpacity > 0.0);
    assert(mid.capsuleWidth < openRest.capsuleWidth && mid.capsuleWidth > compact.capsuleWidth);

    const double scales[] = {0.80, 1.00, 1.25};
    for (int si = 0; si < 3; si++) {
        double bScale = scales[si];
        for (int step = -60; step <= 1060; step += 10) {
            double p = step / 1000.0;
            DKTikTokDockGeometry tt = DKTikTokDockShapeLiquid(capsuleW, capsuleH, compactW, circleD, gap, 1, bottomLimit,
                                                              p, 1.0, 0.0, 0.5, 1, 0, NULL);
            FQXFeedSlotVisualLayout vis = FQXProjectFeedSlotVisuals(tt.iconScale, tt.iconOffsetY, tt.captionOffsetY,
                                                                    tt.captionScale, tt.captionAlpha, bScale,
                                                                    0.25, 0.5, 0.6, tt.capsuleHeight, 1);
            assert(isfinite(vis.iconScale) && isfinite(vis.captionScale));
            if (tt.captionAlpha > 0.01) {
                double iconBottom = vis.iconOffsetY + 10.0 * vis.iconScale;
                double capTop = vis.captionOffsetY - 5.0 * bScale * vis.captionScale;
                assert(capTop - iconBottom >= -1e-6);
            }
        }
    }

    // Narrow capsule hit-width protection
    assert(fabs(DKFeedCompactCapsuleWidth(180.0, 62.0, 10.0, 4) - 176.0) < 1e-9);

    // Direct pan touch claim & engagement
    assert(DKFeedDirectPanClaimsTouch(1.0, -9.0) == 1);
    assert(DKFeedDirectPanClaimsTouch(1.0, -3.0) == 0);
    assert(DKFeedDirectPanClaimsTouch(9.0, -8.0) == 0);
    assert(DKTikTokDirectPanShouldEngage(2.0, -5.0) == 1);
    assert(DKTikTokDirectPanShouldEngage(8.0, -5.0) == 0);

    // Multi-tab scroll geometry eligibility
    assert(DKFeedScrollGeometryEligible(440, 956, 0, 440, 956, 440, 956, 440, 3824, 0, 0, 1, 0, 440) == 1);
    assert(DKFeedScrollGeometryEligible(440, 956, 0, 440, 750, 440, 750, 1320, 750, 0, 0, 0, 0, 440) == 0);
    assert(DKFeedScrollGeometryEligible(440, 956, 0, 440, 956, 440, 956, 440, 2400, 0, 0, 1, -352, 440) == 0);
    assert(DKFeedScrollGeometryEligible(956, 440, 0, 956, 440, 956, 440, 956, 2000, 0, 0, 1, 0, 956) == 0);

    // Audio More Sheet blur & material policy
    assert(FQXResolveAudioMoreSheetBlur(0, 1, 75, 20) == 20);
    assert(FQXResolveAudioMoreSheetBlur(1, 0, 0, 20) == 20);
    assert(FQXResolveAudioMoreSheetBlur(1, 1, 65, 0) == 65);
    assert(FQXResolveAudioMoreSheetBlur(1, 1, 0, 50) == 0);
    assert(FQXShouldPromoteAudioMoreSheetMaterial(1, 0, 45) == 1);
    assert(FQXShouldPromoteAudioMoreSheetMaterial(1, 1, 45) == 0);
}

// 3. DYe 2.0.3 240Hz Unified Multi-Axis Physics Engine Trajectory Suite (A-L at 30/60/120Hz)
typedef struct {
    const char *id;
    double origin, amplitude, duration;
    int compact, reverse, regrab;
} FQXGestureCase;

static const FQXGestureCase kGestures[] = {
    {"A", .50, -52, 1.20, 0, 0, 0},       {"B", .50, 52, 1.20, 1, 0, 0},
    {"C", .50, -84, .15, 0, 0, 0},        {"D", .50, 84, .15, 1, 0, 0},
    {"E", .50, -66, .40, 0, 1, 0},        {"F", .50, 66, .40, 1, 1, 0},
    {"G", .50, -7, .50, 0, 0, 0},         {"H", .08, -7, .50, 0, 0, 0},
    {"I", .92, -7, .50, 0, 0, 0},         {"J", .50, -2, .50, 0, 0, 0},
    {"K", .50, 2, .50, 0, 0, 0},          {"L-left", .08, -61, .40, 0, 1, 1},
    {"L-center", .50, -61, .40, 0, 1, 1}, {"L-right", .92, -61, .40, 0, 1, 1}
};

typedef struct {
    double maxSpeed, maxShell, maxLag, leftPeak, rightPeak, landingError, settle;
    double releaseSpeed, reverseMs, maxOvershoot, maxTrackingError, maxWidthError, releaseTrackingError;
    int seenTracking, seenReversing, regrab;
} FQXTraceResult;

static double fqx_capsule_width(double p, DKDockFrame f, int siri) {
    if (siri) {
        double geometry = DKDockLimit(p, 0.0, 1.0);
        DKSiriaiLiquidGeometry shape =
            DKSiriaiLiquidShape(254, 62, 62, 12, 83, geometry, 1, f.directionBlend, f.strain);
        DKSiriaiLiquidApplyRebound(&shape, p - geometry, 328, 62, 83);
        return shape.width;
    }
    return DKTikTokDockShapeLiquid(254, 62, 205.74, 62, 12, 1, 83, p, 0, 0, f.directionBlend, 0, 0, NULL)
        .capsuleWidth;
}

static void check_frame_invariants(DKDockFrame f, DKDockFrame prev, int siri, double dt, FQXTraceResult *r) {
    assert(isfinite(f.progress) && f.progress >= -0.13 && f.progress <= 1.13);
    assert(fabs(f.velocity) <= (siri ? 38.0 : 42.0) + 1e-8);
    assert(fabs(f.acceleration) <= (siri ? 1750.0 : 2000.0) + 1e-7);
    assert(fabs(f.velocity - prev.velocity) <= (siri ? 1750.0 : 2000.0) * dt + 0.004);
    assert(isfinite(f.shellY) && f.shellY >= -7.5 && f.shellY <= 5.5);
    assert(fabs(f.shellVelocity) <= (siri ? 56.0 : 76.0) + 1e-8);
    assert(fabs(f.shellAcceleration) <= (siri ? 1500.0 : 2100.0) + 1e-7);
    assert(fabs(f.shellY - prev.shellY) <= (siri ? 56.0 : 76.0) * dt + 0.003);
    assert(fabs(f.iconLagY) <= 1.4 && fabs(f.pillLagY) <= 1.7);
    assert(fabs(f.strain) <= 1.0 && f.highlight >= 0.0 && f.highlight <= 1.0);
    assert(fabs(DKDockEdgeOffset(f, 0, 0)) <= 2.35 && fabs(DKDockEdgeOffset(f, 1, 1)) <= 0.75);
    assert(f.originX >= 0.0 && f.originX <= 1.0 && f.highlightX >= 0.0 && f.highlightX <= 1.0);
    r->maxSpeed = fmax(r->maxSpeed, fabs(f.velocity));
    r->maxShell = fmax(r->maxShell, fabs(f.shellY));
    r->maxLag = fmax(r->maxLag, fmax(fabs(f.iconLagY), fabs(f.pillLagY)));
    r->leftPeak = fmax(r->leftPeak, fabs(DKDockEdgeOffset(f, 0, 0)));
    r->rightPeak = fmax(r->rightPeak, fabs(DKDockEdgeOffset(f, 1, 0)));
    r->maxOvershoot = fmax(r->maxOvershoot, fmax(-f.progress, f.progress - 1.0));
}

static FQXTraceResult simulate_gesture(FQXGestureCase g, int rate, int siri) {
    double dt = 1.0 / rate;
    DKDockMotion motion;
    DKDockMotionReset(&motion, siri, g.compact);
    DKDockMotionBegin(&motion, g.compact, 0.0, g.origin);
    DKFeedPanState pan;
    DKFeedPanReset(&pan, g.compact, 0, g.compact);
    int inputs = (int)lround(g.duration * rate);
    double lastY = 0, speed = 0, tRelease = 0, end = g.compact;
    int grabbed = 0, finalRelease = 0;
    FQXTraceResult r = {0};
    r.reverseMs = -1.0;
    double previousWidth = fqx_capsule_width(g.compact, motion.frame, siri);
    for (int n = 1; n < inputs + rate * 3; n++) {
        double t = n * dt;
        DKDockFrame prev = motion.frame;
        if (n <= inputs) {
            double u = (double)n / inputs;
            double y = g.amplitude * (g.reverse ? (u <= 0.5 ? 2.0 * u : 1.0 - 3.0 * (u - 0.5)) : u);
            speed = (y - lastY) / dt;
            lastY = y;
            DKFeedPanDecision d = DKFeedPanStep(&pan, 0, y, speed, -y, motion.frame.progress, 0);
            double macro = d.action == DKFeedPanActionUpdate
                ? DKFeedDockTrackingTarget(&pan, siri)
                : motion.macroGoal;
            DKDockMotionInput(&motion, macro, y, speed, g.origin, 1.0 + t);
            if (motion.frame.phase == DKDockReversing) r.seenReversing = 1;
            if (motion.frame.phase == DKDockTracking) r.seenTracking = 1;
        } else if (n == inputs + 1) {
            DKFeedPanDecision d = DKFeedPanStep(&pan, 0, lastY, speed, -lastY, motion.frame.progress, 1);
            d = DKFeedDockEndDecision(&pan, d, motion.frame.progress, siri);
            end = d.targetCompact;
            r.releaseTrackingError = fabs(prev.progress - motion.macroGoal);
            DKDockMotionRelease(&motion, end, speed, d.action != DKFeedPanActionCommit);
            assert(motion.frame.progress == prev.progress && motion.frame.shellY == prev.shellY);
            assert(motion.frame.velocity == prev.velocity && motion.frame.shellVelocity == prev.shellVelocity);
            r.releaseSpeed = speed;
            tRelease = t - dt;
            finalRelease = !g.regrab;
        } else if (g.regrab && !grabbed && t >= tRelease + 0.105) {
            double p = prev.progress - 0.001, shell = prev.shellY + 0.021;
            DKDockMotionBegin(&motion, p, shell, 1.0 - g.origin);
            assert(fabs(motion.frame.progress - p) < 1e-12 && fabs(motion.frame.shellY - shell) < 1e-12);
            assert(motion.frame.iconLagY == prev.iconLagY && motion.frame.pillLagY == prev.pillLagY);
            assert(motion.frame.velocity == prev.velocity);
            grabbed = r.regrab = 1;
        } else if (grabbed && !finalRelease) {
            double y = -fmin(8.0, (t - tRelease - 0.105) * 55.0);
            DKDockMotionInput(&motion, motion.grabProgress + (-y * 0.006), y, -55.0, 1.0 - g.origin, 1.0 + t);
            if (t - tRelease > 0.26) {
                end = 1.0;
                DKDockMotionRelease(&motion, end, -55.0, 0);
                tRelease = t;
                finalRelease = 1;
            }
        }
        DKDockFrame f = DKDockMotionStep(&motion, dt);
        check_frame_invariants(f, prev, siri, dt, &r);
        double width = fqx_capsule_width(f.progress, f, siri);
        double targetWidth = fqx_capsule_width(motion.macroGoal, f, siri);
        if (n <= inputs) {
            r.maxTrackingError = fmax(r.maxTrackingError, fabs(f.progress - motion.macroGoal));
            r.maxWidthError = fmax(r.maxWidthError, fabs(targetWidth - width));
        }
        if (g.reverse && t > g.duration * 0.5 && n <= inputs && r.reverseMs < 0 &&
            (g.amplitude < 0 ? (width > previousWidth + 0.005 && f.velocity < -0.015)
                             : (width < previousWidth - 0.005 && f.velocity > 0.015))) {
            r.reverseMs = (t - g.duration * 0.5) * 1000.0;
        }
        previousWidth = width;
        if (finalRelease && f.phase == DKDockRest) {
            r.settle = t - tRelease;
            r.landingError = fabs(f.progress - end) + fabs(f.shellY);
            assert(r.landingError < 1e-12);
            assert(f.iconLagY == 0.0 && f.pillLagY == 0.0 && f.highlight == 0.0 && f.velocity == 0.0);
            break;
        }
    }
    assert(r.settle > 0.0 && r.settle < 1.9 && r.seenTracking);
    if (fabs(r.releaseSpeed) < 150.0 && !g.reverse) {
        assert(r.maxTrackingError < 0.01 && r.releaseTrackingError < 0.001);
        assert(r.maxWidthError < 2.5);
    } else {
        assert(r.maxTrackingError < 0.16 && r.releaseTrackingError < 0.10);
        assert(r.maxWidthError < 28.0);
    }
    if (g.reverse) assert(r.seenReversing && r.reverseMs > 0.0 && r.reverseMs <= fmax(34.0, dt * 2000.0));
    if (g.regrab) assert(r.regrab);
    return r;
}

static void check_physics_engine_suite(void) {
    for (int siri = 0; siri <= 1; siri++) {
        for (int rate = 30; rate <= 120; rate *= 2) {
            FQXTraceResult r[sizeof(kGestures) / sizeof(*kGestures)];
            for (size_t j = 0; j < sizeof(r) / sizeof(*r); j++) {
                r[j] = simulate_gesture(kGestures[j], rate, siri);
            }
            // Grip asymmetry & mirror symmetry
            assert(fabs(r[6].leftPeak - r[6].rightPeak) < 1e-10);
            assert(r[7].leftPeak > 2.0 * r[7].rightPeak && r[8].rightPeak > 2.0 * r[8].leftPeak);
            assert(fabs(r[7].leftPeak - r[8].rightPeak) < 1e-8);
            assert(r[9].maxShell > 0.08 && r[10].maxShell > 0.08 && r[9].maxLag > 0.0);
            assert(r[2].maxSpeed > r[0].maxSpeed && r[3].maxSpeed > r[1].maxSpeed);
        }
    }

    // 3D glass warp projection, presentation recovery & frame delta clamping
    DKDockMotion m;
    DKDockMotionReset(&m, 0, 0.0);
    DKDockMotionBegin(&m, 0.0, 0.0, 0.12);
    for (int i = 1; i <= 12; i++) {
        DKDockMotionInput(&m, i * 0.04, -i * 2.5, -300.0, 0.12, 1.0 + i / 120.0);
        DKDockMotionStepTimed(&m, 1.0 / 120.0, 1.0 + i / 120.0);
    }
    DKDockGlassWarp warp = DKDockGlassProject(m.frame, 286.0, 62.0, 1.0);
    assert(isfinite(warp.perspectiveX) && isfinite(warp.shearY) && warp.scaleY > 0.8 && warp.scaleY < 1.2);
    assert(fabs(warp.shearY) > 1e-6);

    // Direct 3D Dock matrix composition: verify zero drift with off-center platter (iOS 27.3 oy=-10.5)
    // and exact sub-pixel lockstep between tabBar.layer.transform and _feedContentOverlay.layer.transform
    {
        double wLocal = 378.57, hLocal = 53.0, ox = 0.0, oy = -10.5;
        double totalSX = 1.0566, totalSY = 1.0566;
        double wScreen = wLocal * totalSX, hScreen = hLocal * totalSY;
        DKDockGlassWarp barWarp = DKDockGlassProject(m.frame, wLocal, hScreen, totalSY);
        DKDockGlassWarp ovWarp = DKDockGlassProject(m.frame, wScreen, hScreen, 1.0);
        FQXDockMatrix3D mBar = FQXComposeDockGlassMatrix3D(totalSX, totalSY, ox, oy, barWarp);
        FQXDockMatrix3D mOv  = FQXComposeDockGlassMatrix3D(1.0, 1.0, 0.0, 0.0, ovWarp);
        assert(mBar.m44 > 0.85 && mOv.m44 > 0.85);
        double testPts[3][2] = { { -wLocal * 0.5, -hLocal * 0.5 }, { 0.0, 0.0 }, { wLocal * 0.5, hLocal * 0.5 } };
        for (int k = 0; k < 3; ++k) {
            double bx = ox + testPts[k][0], by = oy + testPts[k][1];
            double bw = bx * mBar.m14 + mBar.m44;
            double bpX = (bx * mBar.m11 + mBar.m41) / bw - ox * totalSX;
            double bpY = (bx * mBar.m12 + by * mBar.m22 + mBar.m42) / bw - oy * totalSY;
            double sxPt = testPts[k][0] * totalSX, syPt = testPts[k][1] * totalSY;
            double ow = sxPt * mOv.m14 + mOv.m44;
            double opX = (sxPt * mOv.m11 + mOv.m41) / ow;
            double opY = (sxPt * mOv.m12 + syPt * mOv.m22 + mOv.m42) / ow;
            assert(fabs(bpX - opX) < 1e-6);
            assert(fabs(bpY - opY) < 1e-6);
        }
        // Rest warp reduces identically to pure (totalSX, totalSY) scale
        DKDockGlassWarp restWarp = {0, 0, 1, 0, 0};
        FQXDockMatrix3D mRest = FQXComposeDockGlassMatrix3D(totalSX, totalSY, ox, oy, restWarp);
        assert(fabs(mRest.m11 - totalSX) < 1e-9 && fabs(mRest.m22 - totalSY) < 1e-9);
        assert(fabs(mRest.m12) < 1e-9 && fabs(mRest.m14) < 1e-9 && fabs(mRest.m41) < 1e-9 && fabs(mRest.m42) < 1e-9);
        assert(fabs(mRest.m44 - 1.0) < 1e-9);
    }

    DKDisplayedDock prevPose = {0.2, -1.0, 270.0, 34.0};
    DKDisplayedDock nextPose = {0.6, -2.0, 240.0, 38.0};
    DKDisplayedDock midPose = DKDockReadPresentation(prevPose, nextPose, 255.0, 36.0);
    assert(fabs(midPose.progress - 0.4) < 1e-6 && fabs(midPose.shellY - (-1.5)) < 1e-6);

    // Line regrab pigment confinement
    for (int i = 0; i <= 100; ++i) {
        double p = i * 0.01;
        for (int fade = 0; fade <= 1; ++fade) {
            double mat = fade ? DKSiriaiHiddenProgress : DKSiriaiWhiteProgress;
            DKSiriaiLiquidGeometry s = DKSiriaiLiquidShape(324, 62, 0, 0, 83, p, mat, 1, 0);
            if (s.height >= 9.0) {
                assert(s.whiteAmount <= 0.42 && s.glassAlpha == 1.0 && s.surfaceAlpha == 1.0);
            }
            if (p == 1.0) {
                assert(s.whiteAmount == 1.0 && s.surfaceAlpha == (fade ? 0.0 : 1.0));
            }
        }
    }

    // Endpoint silence & layout deferral
    DKDockFrame a = {0}, b = {0};
    a.progress = 0.0; a.directionBlend = 0.1; a.originX = 0.2; a.highlightX = 0.2;
    b.progress = 0.0; b.directionBlend = 0.9; b.originX = 0.8; b.highlightX = 0.8;
    assert(!DKDockVisibleFrameChanged(a, b));
    a.progress = 0.5; b.progress = 0.5;
    assert(DKDockVisibleFrameChanged(a, b));

    double last = 0.0;
    assert(fabs(DKDockFrameDelta(&last, 10.0, 10.0 + 1.0 / 120.0) - 1.0 / 120.0) < 1e-8);
    assert(DKDockFrameDelta(&last, 10.12, 10.12 + 1.0 / 120.0) <= 1.0 / 30.0 + 1e-9);
}

int main(void) {
    check_siriai_centered_and_liquid(393.0, 326.0, 62.0, 0.0, 83.0);
    check_siriai_centered_and_liquid(393.0, 254.0, 62.0, 62.0, 83.0);
    check_siriai_centered_and_liquid(440.0, 372.0, 64.0, 0.0, 86.0);
    check_siriai_centered_and_liquid(440.0, 294.0, 64.0, 62.0, 86.0);
    check_tiktok_liquid_and_fanqiex_slots();
    check_physics_engine_suite();
    printf("native_siriai_dock_motion_smoke PASS (DYe 2.0.3 240Hz physics + 84 A-L traces + liquid optics)\n");
    return 0;
}
