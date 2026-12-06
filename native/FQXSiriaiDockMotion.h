#ifndef FQXSiriaiDockMotion_h
#define FQXSiriaiDockMotion_h

#include <math.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    FQXDockCollapseModeOff = 0,
    FQXDockCollapseModeLegacy = 1,
    FQXDockCollapseModeTikTok = 2,
    FQXDockCollapseModeSiriai = 3,
} FQXDockCollapseMode;

static inline FQXDockCollapseMode FQXResolveDockCollapseMode(int storedMode, int legacyCompact, int legacyScrollZoom) {
    if (storedMode >= FQXDockCollapseModeOff && storedMode <= FQXDockCollapseModeSiriai) {
        return (FQXDockCollapseMode)storedMode;
    }
    if (legacyCompact) return FQXDockCollapseModeLegacy;
    if (legacyScrollZoom) return FQXDockCollapseModeTikTok;
    return FQXDockCollapseModeOff;
}

static inline int FQXDockCollapseModeUsesFeedMotion(FQXDockCollapseMode mode) {
    return mode == FQXDockCollapseModeTikTok || mode == FQXDockCollapseModeSiriai;
}

static const double DKFeedCompactWidthRatio = 0.81;
static const double DKFeedCompactHeightRatio = 0.80;
static const double DKSiriaiFadeDelay = 1.4;

static inline double DKFeedCompactCapsuleWidth(double capsuleWidth, double cameraDiameter,
                                               double gap, unsigned itemCount) {
    int hasCamera = isfinite(cameraDiameter) && cameraDiameter > 0.0;
    double cam = hasCamera ? cameraDiameter : 0.0;
    double usedGap = (hasCamera && isfinite(gap) && gap > 0.0) ? gap : 0.0;
    double group = capsuleWidth + usedGap + cam;
    double accessory = hasCamera ? (usedGap + cam * DKFeedCompactHeightRatio) : 0.0;
    double minWidth = fmin(capsuleWidth, (double)(itemCount > 0 ? itemCount : 1u) * 44.0);
    return fmax(minWidth, group * DKFeedCompactWidthRatio - accessory);
}

static inline int DKFeedScrollGeometryEligible(double winW, double winH,
                                               double scrollMinX, double scrollW, double scrollH,
                                               double boundsW, double boundsH,
                                               double contentW, double contentH,
                                               double insetTop, double insetBottom,
                                               int alwaysBounceVertical,
                                               double barMinX, double barW) {
    if (winW <= 0.0 || winH <= 0.0 || winW >= winH) return 0;
    if (scrollW < winW * 0.78 || scrollH < winH * 0.38) return 0;
    double scrollMidX = scrollMinX + scrollW * 0.5;
    if (fabs(scrollMidX - winW * 0.5) > winW * 0.25) return 0;
    if (barMinX < -8.0 || barMinX + barW > winW + 8.0) return 0;
    int isHorizontalPager = (contentW > boundsW + 20.0) && (contentH <= boundsH + 2.0);
    if (isHorizontalPager) return 0;
    int canScrollV = (contentH + insetTop + insetBottom > boundsH + 8.0) || alwaysBounceVertical;
    return canScrollV ? 1 : 0;
}

/* ============================================================================
 * Ported from SOLHK/DYe (Dye 2.0.3):
 *   - DKSiriaiDockMotion.h
 *   - DKTikTokDockLiquid.h
 *   - DKDockMotion.h (240Hz unified multi-axis physics engine)
 *   - DKDockMaterialGeometry.h (3D platter glass warp & presentation recovery)
 *   - DKFeedDockPresentation.h (touch hysteresis & page-adaptive line palette)
 * Pure C11, framerate-independent (30/60/80/120Hz), zero host-app coupling.
 * ============================================================================ */

// 先完成胶囊几何并在收拢缓冲段同步叠入白色，最后按设置淡出短线。
static const double DKSiriaiWhiteProgress = 1.16;
static const double DKSiriaiHiddenProgress = 1.34;
static const double DKSiriaiLineWidthRatio = 0.141;
static const double DKSiriaiOpenElasticScale = 0.56;
static const double DKSiriaiCompactElasticScale = 1.25;

// 手势耦合参数：1.2pt 滤除触控静止微噪，42pt 双端 C1 柔顺跟手映射，2.6pt 稳健保速换向，7.5pt 优雅提交。
static const double DKFeedDeadZone = 1.2;
static const double DKFeedCommitDistance = 7.5;
static const double DKFeedReversalDistance = 2.6;
static const double DKFeedDragStroke = 42.0;
static const double DKFeedVerticalRatio = 1.2;
static const double DKFeedFlickProjection = 0.08;
static const double DKFeedReverseFlickProjection = 0.045;
static const double DKFeedScrollLockThreshold = 2.0;

static inline int DKFeedVerticalContact(double dx, double dy) {
    return isfinite(dx) && isfinite(dy) && fabs(dy) >= 0.12 && fabs(dy) > 1.35 * fabs(dx);
}

typedef struct {
    int direction;          // -1 = 上滑收起, +1 = 下拉展开, 0 = 未定方向
    int reversed;           // 拖动中途是否发生换向
    int caughtMotion;       // 是否在起手时接手了正在运行的弹簧
    int startedCompact;     // 起手时底栏是否处于收起态
    int targetCompact;      // 当前意图终点（1 = 收起, 0 = 展开）
    double anchorY;
    double trackingAnchorY;
    double anchorProgress;
    double lastY;
    double extremeY;
} DKFeedPanState;

typedef enum {
    DKFeedPanActionNone = 0,
    DKFeedPanActionUpdate = 1,
    DKFeedPanActionCommit = 2,
    DKFeedPanActionCancel = 3,
} DKFeedPanAction;

typedef struct {
    DKFeedPanAction action;
    int targetCompact;
    double dragTarget;
    double releaseVelocityY;
    double tiktokDragTarget;
} DKFeedPanDecision;

typedef enum {
    DKFeedTabSyncKeep = 0,
    DKFeedTabSyncResetSnap = 1,
    DKFeedTabSyncResetAnimate = 2,
} DKFeedTabSyncAction;

static inline DKFeedTabSyncAction DKFeedResolveTabSyncAction(int barReplaced, int tabChanged, int following) {
    if (barReplaced) return DKFeedTabSyncResetSnap;
    if (tabChanged) return DKFeedTabSyncResetAnimate;
    (void)following;
    return DKFeedTabSyncKeep;
}

typedef struct {
    double omega0;
    double zeta;
} DKFeedSpringConfig;

typedef struct {
    double width, height, centerX, centerY;
    double cameraScale, cameraX, cameraY;
    double glyphScale, captionAmount, contentAlpha, surfaceAlpha, whiteAmount;
} DKSiriaiDockGeometry;

typedef struct {
    double width;            // 实时胶囊宽度
    double height;           // 实时胶囊高度
    double cornerRadius;     // 实时胶囊等效圆角半径 = 0.5 * min(width, height)
    double centerX;          // 胶囊中心 X（相对展开整组左缘，整组严格水平居中）
    double centerY;          // 胶囊中心 Y（相对展开整组顶缘）
    double gap;              // 胶囊右缘与独立圆键左缘实时间距
    double cameraScale;      // 独立圆键等比缩放（0..1+）
    double cameraX;          // 独立圆键中心 X（相对展开整组左缘）
    double cameraY;          // 独立圆键中心 Y（相对展开整组顶缘）
    double cameraAlpha;      // 独立圆键独立透明度（展开时晚于玻璃材质、早于图标出现）
    double iconScale;        // 图标独立等比缩放
    double iconOffsetY;      // 图标纵向偏移
    double iconAlpha;        // 图标独立透明度（收缩阶段渐隐，展开阶段早于文字恢复）
    double captionScale;     // 文字相对图标缩放因子
    double captionOffsetY;   // 文字基线稳定偏移
    double captionAlpha;     // 文字独立透明度（收缩最早渐隐，展开最后恢复）
    double whiteAmount;      // 短线融合度（0 = 原生液态玻璃，1 = 通透短线）
    double glassAlpha;       // 原生玻璃底板连续透明度（与短线平滑重叠过渡，零断层）
    double surfaceAlpha;     // 短线整体显隐透明度（1 -> 0 对应“收缩后隐藏短线”淡出）
    double luminousSheen;    // 形变/拖动期轻微光感与折射高光强度（0..1，克制连续）
    double endpointWidthSlope;   // 端点处 d(width)/d(progress)，用于回弹 C1 切线衔接
    double endpointHeightSlope;  // 端点处 d(height)/d(progress)，用于回弹 C1 切线衔接
    double endpointBottomSlope;  // 端点处 d(bottom)/d(progress)，用于回弹 C1 切线衔接
    int hasEndpointTangents;
} DKSiriaiLiquidGeometry;

typedef struct {
    double capsuleWidth;      // 实时胶囊宽度（视觉坐标系）
    double capsuleHeight;     // 实时胶囊高度（视觉坐标系）
    double cornerRadius;      // 实时胶囊等效圆角半径（与宽、高协调变化）
    double capsuleCenterX;    // 胶囊中心 X（相对展开组左缘，整组视觉居中）
    double capsuleCenterY;    // 胶囊中心 Y（相对展开胶囊顶缘）
    double scaleX;            // 相对展开胶囊宽度的比例
    double scaleY;            // 相对展开胶囊高度的比例
    double gap;               // 胶囊右缘与独立圆键左缘的实时协调间距
    double cameraScale;       // 独立圆键等比缩放（确保圆键与自定义圆形图标无二次缩放或压扁）
    double cameraDiameter;    // 独立圆键实时直径
    double cameraX;           // 独立圆键中心 X（相对展开组左缘）
    double cameraY;           // 独立圆键中心 Y（相对展开胶囊顶缘）
    double iconScale;         // 图标独立缩放（视觉等比，含轻微独立弹性节奏）
    double iconOffsetY;       // 图标相对按钮中心的基准纵向偏移
    double captionScale;      // 标题相对图标的独立缩放因子
    double captionOffsetY;    // 标题相对按钮中心的基准纵向偏移（保持基线稳定）
    double captionAlpha;      // 标题独立透明度（比图标更早淡出，展开时晚于图标恢复）
    double edgeCohesion;      // 左右边缘内聚前导量（>=0，展开/紧凑端点精确归零）
} DKTikTokDockGeometry;

static inline double DKSiriaiSmoothstep(double from, double to, double value) {
    if (!isfinite(value) || from == to) return 0.0;
    double t = fmax(0.0, fmin(1.0, (value - from) / (to - from)));
    return t * t * (3.0 - 2.0 * t);
}

// 锚定当前实时姿态的双端 C1 连续跟手目标：起手/换向 (stroke=0) 与落点 (stroke=DKFeedDragStroke) 斜率均为 0。
static inline double DKFeedContinuousDragTarget(double anchorProgress, int direction, double stroke) {
    double base = isfinite(anchorProgress) ? fmax(0.0, fmin(1.0, anchorProgress)) : 0.0;
    if (direction == 0 || !isfinite(stroke) || stroke <= 0.0) return base;
    double endpoint = direction < 0 ? 1.0 : 0.0;
    double blend = DKSiriaiSmoothstep(0.0, DKFeedDragStroke, stroke);
    return base + (endpoint - base) * blend;
}

static inline double DKSiriaiPanTarget(const DKFeedPanState *pan, double translationY,
                                       double dragTarget) {
    double endpoint = pan->direction < 0 ? 1.0 : 0.0;
    if (!pan->direction || pan->anchorProgress != endpoint) return dragTarget;
    double stroke = fmax(0.0, (translationY - pan->anchorY) * pan->direction);
    double limit = endpoint == 0.0 ? -0.040 : 0.025;
    return endpoint + limit * tanh(stroke / 24.0);
}

static inline double DKTikTokDragTargetWithBoundary(double anchorProgress, int direction, double stroke) {
    double base = isfinite(anchorProgress) ? fmax(0.0, fmin(1.0, anchorProgress)) : 0.0;
    if (direction == 0 || !isfinite(stroke) || stroke <= 0.0) return base;
    double endpoint = direction < 0 ? 1.0 : 0.0;
    double limit = direction < 0 ? 0.045 : 0.055;
    if (fabs(endpoint - base) > 1e-6) {
        if (stroke <= DKFeedDragStroke) {
            return DKFeedContinuousDragTarget(base, direction, stroke);
        }
        double excess = stroke - DKFeedDragStroke;
        double scale = 45.0;
        double arg = (excess * excess) / (scale * (excess + scale));
        double over = limit * tanh(arg);
        return endpoint + (direction < 0 ? over : -over);
    }
    double scale = 38.0;
    double arg = (stroke * stroke) / (scale * (stroke + scale));
    double over = limit * tanh(arg);
    return endpoint + (direction < 0 ? over : -over);
}

static inline double DKFeedDockTrackingTarget(const DKFeedPanState *pan, int siriai) {
    double endpoint = pan->direction < 0 ? 1.0 : 0.0;
    double remaining = fabs(endpoint - pan->anchorProgress);
    double fullTravel = siriai ? 118.0 : 76.0;
    double travel = DKFeedDragStroke + (fullTravel - DKFeedDragStroke) * remaining;
    double stroke = (pan->lastY - pan->trackingAnchorY) * pan->direction;
    double base = pan->anchorProgress;
    if (base > 0.0 && base < 1.0) {
        double coordinate = 0.5 + sin(asin(2.0 * base - 1.0) / 3.0);
        stroke += (pan->direction < 0 ? coordinate : 1.0 - coordinate) * fullTravel;
        base = 1.0 - endpoint;
        travel = fullTravel;
    }
    double normalized = stroke * DKFeedDragStroke / travel;
    if (siriai) {
        double goal = DKFeedContinuousDragTarget(base, pan->direction, normalized);
        return DKSiriaiPanTarget(pan, pan->lastY, goal);
    }
    return DKTikTokDragTargetWithBoundary(base, pan->direction, normalized);
}

static inline void DKFeedPanReset(DKFeedPanState *state, int startedCompact, int caughtMotion, double currentShown) {
    state->direction = 0;
    state->reversed = 0;
    state->caughtMotion = caughtMotion ? 1 : 0;
    state->startedCompact = startedCompact ? 1 : 0;
    state->targetCompact = state->startedCompact;
    state->anchorY = 0.0;
    state->trackingAnchorY = 0.0;
    state->anchorProgress = state->caughtMotion
        ? (isfinite(currentShown) ? fmax(0.0, fmin(1.0, currentShown)) : 0.0)
        : (state->startedCompact ? 1.0 : 0.0);
    state->lastY = 0.0;
    state->extremeY = 0.0;
}

static inline DKFeedPanDecision DKFeedPanStep(DKFeedPanState *state, double dx, double y,
                                              double velocityY, double scrollDeltaY,
                                              double currentShown, int ended) {
    DKFeedPanDecision out = { DKFeedPanActionNone, state->startedCompact, state->anchorProgress, 0.0, state->anchorProgress };
    if (!isfinite(dx) || !isfinite(y)) {
        if (ended) {
            out.action = DKFeedPanActionCancel;
            out.targetCompact = state->startedCompact;
        }
        return out;
    }
    double velY = isfinite(velocityY) ? velocityY : 0.0;
    double scrollY = isfinite(scrollDeltaY) ? scrollDeltaY : 0.0;
    int tableScrolled = fabs(scrollY) >= DKFeedScrollLockThreshold;

    if (state->direction == 0) {
        if (!tableScrolled && fabs(dx) > 1.0 && fabs(y) <= DKFeedVerticalRatio * fabs(dx)) {
            if (ended) {
                out.action = DKFeedPanActionCancel;
                out.targetCompact = state->startedCompact;
            }
            return out;
        }
        double effectiveY = y;
        if (fabs(effectiveY) <= DKFeedDeadZone && tableScrolled && fabs(scrollY) > DKFeedDeadZone) {
            effectiveY = -scrollY;
        }
        if (fabs(effectiveY) <= DKFeedDeadZone) {
            if (ended) {
                out.action = DKFeedPanActionCancel;
                out.targetCompact = state->startedCompact;
            }
            return out;
        }
        state->direction = effectiveY < 0.0 ? -1 : 1;
        state->anchorY = state->direction * DKFeedDeadZone;
        state->trackingAnchorY = state->anchorY;
        state->anchorProgress = state->caughtMotion
            ? (isfinite(currentShown) ? fmax(0.0, fmin(1.0, currentShown)) : 0.0)
            : (state->startedCompact ? 1.0 : 0.0);
        state->lastY = effectiveY;
        state->extremeY = effectiveY;
        state->targetCompact = (state->direction < 0) ? 1 : 0;
        if (!ended) {
            double stroke = (effectiveY - state->anchorY) * state->direction;
            out.action = DKFeedPanActionUpdate;
            out.targetCompact = state->targetCompact;
            out.dragTarget = DKFeedContinuousDragTarget(state->anchorProgress, state->direction, stroke);
            out.tiktokDragTarget = DKTikTokDragTargetWithBoundary(state->anchorProgress, state->direction, stroke);
            return out;
        }
        y = effectiveY;
    } else {
        double previousY = state->lastY;
        state->lastY = y;
        double movement = (y - state->extremeY) * state->direction;
        if (movement <= -DKFeedReversalDistance) {
            state->direction = -state->direction;
            state->reversed = 1;
            state->anchorY = state->extremeY;
            state->trackingAnchorY = previousY;
            state->anchorProgress = isfinite(currentShown) ? fmax(0.0, fmin(1.0, currentShown)) : 0.0;
            state->extremeY = y;
            state->targetCompact = (state->direction < 0) ? 1 : 0;
        } else if (movement > 0.0) {
            state->extremeY = y;
        }
        if (!ended) {
            double stroke = (y - state->anchorY) * state->direction;
            out.action = DKFeedPanActionUpdate;
            out.targetCompact = state->targetCompact;
            out.dragTarget = DKFeedContinuousDragTarget(state->anchorProgress, state->direction, stroke);
            out.tiktokDragTarget = DKTikTokDragTargetWithBoundary(state->anchorProgress, state->direction, stroke);
            return out;
        }
    }

    double reversePull = (state->extremeY - y) * state->direction;
    double reverseVel = -velY * state->direction;
    if (reverseVel > 480.0
        || (reverseVel > 240.0 && reversePull >= 0.8
            && (reversePull + reverseVel * DKFeedReverseFlickProjection) >= DKFeedReversalDistance)) {
        state->targetCompact = (velY < 0.0) ? 1 : 0;
        out.action = DKFeedPanActionCommit;
        out.targetCompact = state->targetCompact;
        out.releaseVelocityY = velY;
        return out;
    }

    if (!state->reversed && !state->caughtMotion) {
        if (state->targetCompact == state->startedCompact) {
            out.action = DKFeedPanActionCancel;
            out.targetCompact = state->startedCompact;
            return out;
        }
        double stroke = (y - state->anchorY) * state->direction;
        double peakStroke = (state->extremeY - state->anchorY) * state->direction;
        double scrollStroke = (-scrollY) * state->direction - DKFeedDeadZone;
        double bestStroke = fmax(stroke, fmax(peakStroke, scrollStroke));
        double projected = bestStroke + fmax(0.0, velY * state->direction * DKFeedFlickProjection);
        if (projected < (DKFeedCommitDistance - DKFeedDeadZone)) {
            out.action = DKFeedPanActionCancel;
            out.targetCompact = state->startedCompact;
            return out;
        }
    }

    out.action = DKFeedPanActionCommit;
    out.targetCompact = state->targetCompact;
    out.releaseVelocityY = velY;
    return out;
}

static inline DKFeedPanDecision DKFeedDockEndDecision(const DKFeedPanState *pan, DKFeedPanDecision d,
                                                       double shown, int siriai) {
    if (d.action != DKFeedPanActionCommit || fabs(d.releaseVelocityY) >= 150.0) return d;
    double stroke = fabs(pan->extremeY - pan->anchorY);
    int nearEnd = shown <= 0.14 ? 0 : (shown >= 0.86 ? 1 : -1);
    if (nearEnd >= 0 && nearEnd != d.targetCompact && stroke < (siriai ? 13.0 : 9.0)) {
        d.action = DKFeedPanActionCancel;
        d.targetCompact = nearEnd;
    }
    return d;
}

static inline DKFeedSpringConfig DKFeedResolveSpringConfig(int following, int cancelReturn,
                                                           double releaseSpeed, int siriai) {
    DKFeedSpringConfig cfg;
    double speed = isfinite(releaseSpeed) ? fabs(releaseSpeed) : 0.0;
    if (following) {
        double dragEnergy = DKSiriaiSmoothstep(150.0, 950.0, speed);
        double slowFollow = siriai ? 18.0 : 22.5;
        double fastFollow = siriai ? 14.8 : 17.5;
        cfg.omega0 = slowFollow + (fastFollow - slowFollow) * dragEnergy;
        cfg.zeta = 0.98;
        return cfg;
    }
    if (cancelReturn) {
        cfg.omega0 = siriai ? 8.8 : 10.0;
        cfg.zeta = siriai ? 0.96 : 0.94;
        return cfg;
    }
    double energy = DKSiriaiSmoothstep(160.0, 950.0, speed);
    double slowOmega = siriai ? 8.6 : 10.2;
    double fastOmega = siriai ? 12.2 : 14.4;
    double slowZeta  = siriai ? 0.94 : 0.90;
    double fastZeta  = siriai ? 0.825 : 0.81;
    cfg.omega0 = slowOmega + (fastOmega - slowOmega) * energy;
    cfg.zeta = slowZeta + (fastZeta - slowZeta) * energy;
    return cfg;
}

static inline DKFeedSpringConfig DKSiriaiResolveSpringConfig(int following, int cancelReturn,
                                                             double releaseSpeed, int expanding) {
    DKFeedSpringConfig cfg = DKFeedResolveSpringConfig(following, cancelReturn, releaseSpeed, 1);
    if (!following && !cancelReturn) {
        if (!expanding) {
            cfg.zeta = fmin(0.96, cfg.zeta + 0.015);
        } else {
            cfg.omega0 = fmin(12.0, cfg.omega0);
            cfg.zeta = fmax(0.835, cfg.zeta);
        }
    }
    return cfg;
}

static inline void DKSiriaiApplySwipeImpulse(double shown, double goal, double *velocity, double panVelocityY) {
    if (!isfinite(shown) || !isfinite(goal) || !isfinite(panVelocityY) || !velocity) return;
    if (!isfinite(*velocity)) *velocity = 0.0;
    double gap = goal - shown;
    double absGap = fabs(gap);
    if (absGap <= 0.10) return;
    double toward = gap > 0.0 ? 1.0 : -1.0;
    double alignedPtsPerSec = (-panVelocityY) * toward;
    if (alignedPtsPerSec <= 360.0) return;
    double currentAligned = (*velocity) * toward;
    if (currentAligned < -0.12) return;
    double gapScale = DKSiriaiSmoothstep(0.10, 0.48, absGap);
    double cap = (goal < shown) ? 1.05 : 1.18;
    double boost = fmin(cap, ((alignedPtsPerSec - 360.0) / 420.0) * 0.36) * gapScale;
    if (boost > currentAligned) *velocity = toward * boost;
}

static inline void DKFeedApplySwipeImpulse(double shown, double goal, double *velocity, double panVelocityY) {
    if (!isfinite(shown) || !isfinite(goal) || !isfinite(panVelocityY) || !velocity) return;
    if (!isfinite(*velocity)) *velocity = 0.0;
    double gap = goal - shown;
    double absGap = fabs(gap);
    if (absGap <= 0.10) return;
    double toward = gap > 0.0 ? 1.0 : -1.0;
    double alignedPtsPerSec = (-panVelocityY) * toward;
    if (alignedPtsPerSec <= 320.0) return;
    double currentAligned = (*velocity) * toward;
    if (currentAligned < -0.15) return;
    double gapScale = DKSiriaiSmoothstep(0.10, 0.45, absGap);
    double boost = fmin(1.50, ((alignedPtsPerSec - 320.0) / 360.0) * 0.42) * gapScale;
    if (boost > currentAligned) *velocity = toward * boost;
}

static inline double DKFeedSpringStepConfigured(double shown, double target, double *velocity,
                                                double dt, DKFeedSpringConfig cfg) {
    if (!isfinite(target)) target = 0.0;
    if (!isfinite(shown) || !velocity || !isfinite(*velocity)) {
        if (velocity) *velocity = 0.0;
        return target;
    }
    if (!isfinite(dt) || dt <= 0.0) return shown;
    double err = shown - target;
    double v = *velocity;
    double omega0 = (isfinite(cfg.omega0) && cfg.omega0 > 1.0) ? cfg.omega0 : 16.0;
    double zeta = isfinite(cfg.zeta) ? fmax(0.55, fmin(0.98, cfg.zeta)) : 0.74;

    int endpointReturn = (target == 0.0 && err < 0.0 && v >= 0.0)
                      || (target == 1.0 && err > 0.0 && v <= 0.0);
    int outwardBeyond = (target == 0.0 && err < 0.0 && v < 0.0)
                     || (target == 1.0 && err > 0.0 && v > 0.0);
    if (outwardBeyond) {
        double extraZeta = (0.98 - zeta) * DKSiriaiSmoothstep(0.006, 0.060, fabs(err));
        zeta = fmin(0.98, zeta + extraZeta);
    }
    double newErr, newVel;
    if (endpointReturn) {
        double decay = exp(-omega0 * dt);
        double c2 = v + omega0 * err;
        newErr = (err + c2 * dt) * decay;
        newVel = (v - omega0 * c2 * dt) * decay;
        if (newErr * err <= 0.0) {
            *velocity = 0.0;
            return target;
        }
    } else {
        double wd = omega0 * sqrt(1.0 - zeta * zeta);
        double alpha = zeta * omega0;
        double decay = exp(-alpha * dt);
        double cosT = cos(wd * dt);
        double sinT = sin(wd * dt);
        newErr = decay * (err * cosT + ((v + alpha * err) / wd) * sinT);
        newVel = decay * (v * cosT - ((alpha * v + omega0 * omega0 * err) / wd) * sinT);
    }

    if (!isfinite(newErr) || !isfinite(newVel) || (fabs(newErr) <= 0.0003 && fabs(newVel) <= 0.005)) {
        *velocity = 0.0;
        return target;
    }
    *velocity = newVel;
    return target + newErr;
}

static inline double DKFeedSpringStep(double shown, double target, double *velocity, double dt, int siriai) {
    return DKFeedSpringStepConfigured(shown, target, velocity, dt,
                                      DKFeedResolveSpringConfig(0, 0, 1000.0, siriai));
}

static inline DKFeedSpringConfig DKTikTokResolveSpringConfig(int following, int cancelReturn,
                                                             double releaseSpeed) {
    DKFeedSpringConfig cfg = DKFeedResolveSpringConfig(following, cancelReturn, releaseSpeed, 0);
    double speed = isfinite(releaseSpeed) ? fabs(releaseSpeed) : 0.0;
    double energy = DKSiriaiSmoothstep(150.0, 950.0, speed);
    if (following) {
        cfg.omega0 += 1.0 - 0.35 * energy;
    } else if (cancelReturn) {
        cfg.omega0 += 0.4;
        cfg.zeta = 0.96;
    } else {
        cfg.zeta += 0.012 + 0.025 * energy;
    }
    return cfg;
}

static inline double DKTikTokScaleProgress(double shown) {
    if (!isfinite(shown)) return 0.0;
    const double s0 = 0.84;
    const double s1 = 0.82;
    if (shown <= 0.0) return s0 * shown;
    if (shown >= 1.0) return 1.0 + s1 * (shown - 1.0);
    const double b = 3.0 - 2.0 * s0 - s1;
    const double c = s0 + s1 - 2.0;
    return shown * (s0 + shown * (b + shown * c));
}

static inline double DKTikTokSoftOvertravel(double rawProgress) {
    if (!isfinite(rawProgress)) return 0.0;
    if (rawProgress >= 0.0 && rawProgress <= 1.0) return rawProgress;
    const double openLimit = 0.14;
    const double compactLimit = 0.106;
    if (rawProgress < 0.0) {
        return -openLimit * tanh((-rawProgress) / openLimit);
    }
    return 1.0 + compactLimit * tanh((rawProgress - 1.0) / compactLimit);
}

static inline double DKTikTokStretchStep(double currentStretch, double velocity, double dt) {
    if (!isfinite(currentStretch)) currentStretch = 0.0;
    if (!isfinite(velocity)) velocity = 0.0;
    if (!isfinite(dt) || dt <= 0.0) return currentStretch;
    double target = tanh(velocity / 3.8);
    double loading = DKSiriaiSmoothstep(0.0, 0.18, fabs(target) - fabs(currentStretch));
    double reversing = DKSiriaiSmoothstep(0.0, 0.22, -target * currentStretch);
    double response = loading + (1.0 - loading) * reversing;
    double tau = 0.095 - 0.040 * response;
    double alpha = 1.0 - exp(-dt / tau);
    double next = currentStretch + (target - currentStretch) * alpha;
    if (!isfinite(next) || (fabs(target) < 1e-5 && fabs(next) <= 0.0005)) {
        return 0.0;
    }
    return fmax(-1.0, fmin(1.0, next));
}

static inline double DKFeedItemLift(double collapseProgress) {
    if (!isfinite(collapseProgress)) return 1.0;
    if (collapseProgress <= 0.0) return 1.0 - 0.30 * collapseProgress;
    if (collapseProgress >= 1.0) return 0.0;
    return 1.0 - collapseProgress * (0.30 + collapseProgress * (0.20 + collapseProgress * (2.70 - 2.20 * collapseProgress)));
}

static inline DKTikTokDockGeometry DKTikTokDockShape(double restCapsuleWidth, double restCapsuleHeight,
                                                     double compactCapsuleWidth, double cameraDiameter,
                                                     double restGap, double baseScale,
                                                     double progress, double stretchTension) {
    DKTikTokDockGeometry shape = {0};
    if (!isfinite(restCapsuleWidth) || restCapsuleWidth <= 0.0
        || !isfinite(restCapsuleHeight) || restCapsuleHeight <= 0.0) {
        return shape;
    }
    int hasCamera = isfinite(cameraDiameter) && cameraDiameter > 0.0;
    double cam = hasCamera ? cameraDiameter : 0.0;
    double gap0 = (hasCamera && isfinite(restGap) && restGap > 0.0) ? restGap : 0.0;
    double scaleBase = (isfinite(baseScale) && baseScale > 0.0) ? baseScale : 1.0;
    double compactW = (isfinite(compactCapsuleWidth) && compactCapsuleWidth > 0.0)
        ? fmin(restCapsuleWidth, compactCapsuleWidth)
        : (restCapsuleWidth * 0.81);
    double compactSx = fmax(0.35, fmin(1.0, compactW / restCapsuleWidth));
    const double compactSy = 0.80;
    double tension = isfinite(stretchTension) ? fmax(-1.0, fmin(1.0, stretchTension)) : 0.0;

    double softP = DKTikTokSoftOvertravel(progress);
    double u = DKTikTokScaleProgress(softP);
    double u01 = fmax(0.0, fmin(1.0, u));

    double w;
    if (u <= 0.0) {
        w = 1.12 * u;
    } else if (u >= 1.0) {
        w = 1.0 + (u - 1.0);
    } else {
        double om = 1.0 - u;
        double om2 = om * om;
        w = u + 0.12 * u * om2 + 0.40 * u * u * om2;
    }
    w = 0.78 * w + 0.22 * softP;
    shape.edgeCohesion = (u > 0.0 && u < 1.0) ? fmax(0.0, w - u) : 0.0;

    double h;
    if (u <= 0.0) {
        h = 0.44 * u;
    } else if (u >= 1.0) {
        h = 1.0 + 0.94 * (u - 1.0);
    } else {
        h = u * (0.44 + u * (1.18 - 0.62 * u));
    }

    double psi = 0.0;
    if (u > 0.0 && u < 1.0) {
        double om = 1.0 - u;
        double om2 = om * om;
        double om7 = om2 * om2 * om2 * om;
        psi = (u * u * om7) / 0.0085100191120089;
    }

    double baseSx = 1.0 + (compactSx - 1.0) * w;
    double baseSy = 1.0 - (1.0 - compactSy) * h + 0.0365 * psi;
    double sx = fmax(0.35, fmin(1.18, baseSx * (1.0 - 0.010 * tension)));
    double sy = fmax(0.55, fmin(1.18, baseSy * (1.0 + 0.014 * tension)));

    shape.scaleX = sx;
    shape.scaleY = sy;
    shape.capsuleWidth = restCapsuleWidth * sx;
    shape.capsuleHeight = restCapsuleHeight * sy;
    shape.cornerRadius = 0.5 * fmin(shape.capsuleWidth, shape.capsuleHeight);

    double dropU;
    if (u <= 0.0) {
        dropU = 0.62 * u;
    } else if (u >= 1.0) {
        dropU = 1.0 + 0.94 * (u - 1.0);
    } else {
        dropU = u * (0.62 + u * (0.82 - 0.44 * u));
    }
    dropU = fmax(-0.18, fmin(1.18, dropU));
    double verticalDrop = (2.4 * dropU - 0.35 * tension) * scaleBase;

    double cameraScale = sy;
    double gapTravel = 0.80 * w + 0.20 * h;
    double gapScale = (1.0 - 0.22 * gapTravel) * (1.0 - 0.012 * tension);
    double curGap = hasCamera ? fmax(gap0 * 0.55, gap0 * gapScale) : 0.0;
    double curCamD = hasCamera ? (cam * cameraScale) : 0.0;

    double restGroupW = restCapsuleWidth + gap0 + cam;
    double groupMidX = restGroupW * 0.5;
    double curGroupW = shape.capsuleWidth + curGap + curCamD;
    double groupLeft = groupMidX - curGroupW * 0.5;

    shape.gap = curGap;
    shape.cameraScale = hasCamera ? cameraScale : 1.0;
    shape.cameraDiameter = curCamD;
    shape.capsuleCenterX = groupLeft + shape.capsuleWidth * 0.5;
    shape.capsuleCenterY = restCapsuleHeight * 0.5 + verticalDrop;
    shape.cameraX = hasCamera ? (groupLeft + shape.capsuleWidth + curGap + curCamD * 0.5) : 0.0;
    double restCameraOffsetY = (restCapsuleHeight - cam) * 0.5;
    shape.cameraY = hasCamera ? (shape.capsuleCenterY + restCameraOffsetY * cameraScale) : shape.capsuleCenterY;

    double ip;
    if (u <= 0.0) {
        ip = 0.80 * u;
    } else if (u >= 1.0) {
        ip = 1.0 + 0.85 * (u - 1.0);
    } else {
        ip = u * (0.80 + u * (0.55 - 0.35 * u));
    }
    double iconScale = (1.0 - (1.0 - 0.85) * ip) * (1.0 - 0.008 * tension);
    iconScale = fmax(0.70, fmin(1.12, iconScale));
    shape.iconScale = iconScale;
    double liftWindow = u01 * (1.0 - u01);
    shape.iconOffsetY = -6.8 * (DKFeedItemLift(u) + 0.36 * liftWindow * liftWindow);

    shape.captionAlpha = 1.0 - DKSiriaiSmoothstep(0.01, 0.49, u01);
    double relScale = 1.0 - 0.22 * DKSiriaiSmoothstep(0.0, 1.0, u);
    shape.captionScale = relScale;
    const double captionBaselineFromCenter = 3.5;
    const double restCaptionBaselineY = 13.2 + captionBaselineFromCenter;
    double captionWorldScale = iconScale * relScale;
    double dropNormalized = verticalDrop / scaleBase;
    shape.captionOffsetY = (restCaptionBaselineY - dropNormalized - captionBaselineFromCenter * captionWorldScale) / iconScale;

    return shape;
}

static inline double DKFeedCaptionScaleFactor(double collapseProgress) {
    if (!isfinite(collapseProgress)) return 1.0;
    if (collapseProgress >= 1.0) return 0.72;
    return 1.0 - 0.28 * collapseProgress;
}

static inline double DKFeedCaptionAlpha(double collapseProgress) {
    if (!isfinite(collapseProgress)) return 1.0;
    double clamped = fmax(0.0, fmin(1.0, collapseProgress));
    return 1.0 - DKSiriaiSmoothstep(0.03, 0.80, clamped);
}

static inline double DKFeedIconBaseOffsetY(double collapseProgress) {
    return -6.8 * DKFeedItemLift(collapseProgress);
}

static inline double DKFeedCaptionBaseOffsetY(double collapseProgress) {
    double clampedLift = fmax(0.0, fmin(1.0, DKFeedItemLift(collapseProgress)));
    return 13.2 + 0.8 * (1.0 - clampedLift);
}

static inline double DKSiriaiGeometryProgress(double progress) {
    if (!isfinite(progress)) return 0.0;
    double p = fmax(0.0, fmin(1.0, progress));
    const double spanRatio = 1.0 - DKSiriaiLineWidthRatio;
    const double s0 = DKSiriaiOpenElasticScale / (spanRatio * 1.18);
    const double s1 = (DKSiriaiLineWidthRatio * DKSiriaiCompactElasticScale) / (spanRatio * 0.82);
    const double b = 3.0 - 2.0 * s0 - s1;
    const double c = s0 + s1 - 2.0;
    return p * (s0 + p * (b + p * c));
}

static inline double DKSiriaiItemCollapseProgress(double progress, double overtravel) {
    double p = DKSiriaiGeometryProgress(progress);
    double q = p * (1.18 - 0.18 * p);
    double u = q / 0.76;
    if (isfinite(overtravel) && overtravel < 0.0) u += DKSiriaiOpenElasticScale * overtravel;
    return u;
}

static inline void DKSiriaiSetDockMaterial(DKSiriaiDockGeometry *shape, double progress) {
    shape->whiteAmount = DKSiriaiSmoothstep(1.0, DKSiriaiWhiteProgress, progress);
    shape->surfaceAlpha = 1.0 - DKSiriaiSmoothstep(DKSiriaiWhiteProgress, DKSiriaiHiddenProgress, progress);
}

static inline DKSiriaiDockGeometry DKSiriaiDockShape(double capsuleWidth, double capsuleHeight, double camera,
                                                    double gap, double bottomLimit, double progress) {
    double p = DKSiriaiGeometryProgress(progress);
    double q = p * (1.18 - 0.18 * p);
    double width = capsuleWidth + gap + camera;
    double height = fmax(capsuleHeight, camera);
    double thin = fmin(capsuleHeight, fmax(2.0, fmin(4.0, capsuleHeight * 0.037)));
    double endBottom = fmin(height * 1.14 + thin * 0.5, bottomLimit);
    double heightTravel = q * (0.90 + 0.10 * q);
    double groupHeight = height + (thin - height) * heightTravel;
    double center = height * 0.5 + (endBottom - thin * 0.5 - height * 0.5) * heightTravel * q;
    double bottom = center + groupHeight * 0.5;
    DKSiriaiDockGeometry shape;
    shape.width = capsuleWidth + (width * DKSiriaiLineWidthRatio - capsuleWidth) * q;
    shape.height = capsuleHeight + (thin - capsuleHeight) * heightTravel;
    shape.cameraScale = 1.0 - q;
    shape.centerX = (width - (camera + gap) * shape.cameraScale) * 0.5;
    shape.centerY = bottom - shape.height * 0.5;
    shape.cameraX = shape.centerX + shape.width * 0.5 + (gap + camera * 0.5) * shape.cameraScale;
    shape.cameraY = bottom - camera * shape.cameraScale * 0.5;
    shape.glyphScale = 1.0 - q;
    shape.captionAmount = DKFeedCaptionAlpha(q / 0.76);
    shape.contentAlpha = 1.0 - DKSiriaiSmoothstep(0.34, 0.78, p);
    DKSiriaiSetDockMaterial(&shape, progress);
    return shape;
}

static inline void DKSiriaiApplyRebound(DKSiriaiDockGeometry *shape, double overtravel, double groupWidth,
                                        double camera, double bottomLimit) {
    if (overtravel == 0.0) return;
    double sx = 1.0 - (overtravel < 0.0 ? DKSiriaiOpenElasticScale : DKSiriaiCompactElasticScale) * overtravel;
    double cameraRadius = camera * shape->cameraScale * 0.5;
    double top = shape->centerY - shape->height * 0.5;
    double bottom = shape->centerY + shape->height * 0.5;
    if (cameraRadius > 0.0) {
        top = fmin(top, shape->cameraY - cameraRadius);
        bottom = fmax(bottom, shape->cameraY + cameraRadius);
    }
    double height = bottom - top;
    double sy = fmin(sx, bottomLimit / height);
    double newTop = fmax(0.0, fmin(bottomLimit - height * sy, top + height * (1.0 - sy) * 0.5));
    double midX = groupWidth * 0.5;
    shape->centerX = midX + (shape->centerX - midX) * sx;
    shape->cameraX = midX + (shape->cameraX - midX) * sx + cameraRadius * (sx - sy);
    shape->centerY = newTop + (shape->centerY - top) * sy;
    shape->cameraY = newTop + (shape->cameraY - top) * sy;
    shape->width *= sx;
    shape->height *= sy;
    shape->cameraScale *= sy;
    shape->glyphScale *= sy;
}

static inline double DKSiriaiDirectionBlendStep(double currentBlend, int expanding, double dt) {
    double cur = isfinite(currentBlend) ? fmax(0.0, fmin(1.0, currentBlend)) : 0.0;
    double target = expanding ? 1.0 : 0.0;
    if (!isfinite(dt) || dt <= 0.0) return cur;
    const double tau = 0.085;
    double alpha = 1.0 - exp(-dt / tau);
    double next = cur + (target - cur) * alpha;
    if (!isfinite(next) || fabs(target - next) <= 0.0005) return target;
    return fmax(0.0, fmin(1.0, next));
}

static inline double DKSiriaiTensionStep(double currentTension, double velocity, double dt) {
    if (!isfinite(currentTension)) currentTension = 0.0;
    if (!isfinite(velocity)) velocity = 0.0;
    if (!isfinite(dt) || dt <= 0.0) return currentTension;
    double target = tanh(velocity / 4.2);
    double tau = (fabs(target) > fabs(currentTension)) ? 0.075 : 0.130;
    double alpha = 1.0 - exp(-dt / tau);
    double next = currentTension + (target - currentTension) * alpha;
    if (!isfinite(next) || (fabs(target) < 1e-5 && fabs(next) <= 0.0005)) {
        return 0.0;
    }
    return fmax(-1.0, fmin(1.0, next));
}

static inline double DKSiriaiSoftOvertravel(double overtravel) {
    if (!isfinite(overtravel) || overtravel == 0.0) return 0.0;
    const double openLimit = 0.12;
    const double lineLimit = 0.09;
    if (overtravel < 0.0) {
        return -openLimit * tanh((-overtravel) / openLimit);
    }
    return lineLimit * tanh(overtravel / lineLimit);
}

static inline double DKSiriaiMaterialStep(double currentMaterial, double prevGeometry,
                                          double geometry, double goal,
                                          int fadingLine, int reduceMotion, double dt) {
    double mat = isfinite(currentMaterial) ? fmax(1.0, fmin(DKSiriaiHiddenProgress, currentMaterial)) : 1.0;
    double expected = (goal >= 0.999 && geometry >= 0.985)
        ? (fadingLine ? DKSiriaiHiddenProgress : DKSiriaiWhiteProgress)
        : 1.0;
    if (reduceMotion) return expected;
    if (!isfinite(dt) || dt <= 0.0) return mat;

    if (expected > 1.0) {
        if (mat == expected) return mat;
        int inFadeBand = (expected > DKSiriaiWhiteProgress) || (mat > DKSiriaiWhiteProgress);
        double rate = inFadeBand
            ? ((DKSiriaiHiddenProgress - DKSiriaiWhiteProgress) / 0.22)
            : ((DKSiriaiWhiteProgress - 1.0) / 0.15);
        double diff = expected - mat;
        double step = rate * dt;
        return fabs(diff) <= step ? expected : (mat + copysign(step, diff));
    }

    double travel = fmax(0.0, DKSiriaiGeometryProgress(prevGeometry) - DKSiriaiGeometryProgress(geometry));
    return fmax(1.0, mat - (1.38 * dt + 0.62 * travel));
}

static inline double DKSiriaiBreathOpacity(double baseOpacity, double elapsedSeconds,
                                           int breathingActive, int reduceMotion) {
    if (!isfinite(baseOpacity) || baseOpacity <= 0.0) return 0.0;
    double base = fmax(0.0, fmin(1.0, baseOpacity));
    if (!breathingActive || reduceMotion || !isfinite(elapsedSeconds) || elapsedSeconds <= 0.0) {
        return base;
    }
    const double period = 4.4;
    const double twoPi = 6.28318530717958647692;
    double wave = 0.5 - 0.5 * cos((twoPi * elapsedSeconds) / period);
    return base * (1.0 - 0.10 * wave);
}

static inline int DKSiriaiBreathEligible(int compact, int following, int fadingLine,
                                         int nativeCover, int reduceMotion,
                                         double geometry, double velocity,
                                         double surfaceAlpha, double whiteAmount) {
    if (!compact || following || fadingLine || nativeCover || reduceMotion) return 0;
    if (!isfinite(geometry) || !isfinite(velocity) || !isfinite(surfaceAlpha) || !isfinite(whiteAmount)) return 0;
    return fabs(geometry - 1.0) <= 1e-6 && fabs(velocity) <= 1e-4
        && fabs(surfaceAlpha - 1.0) <= 1e-6 && fabs(whiteAmount - 1.0) <= 1e-6;
}

static inline double DKSiriaiBreathTakeoverScale(double modelOpacity, double presentedOpacity) {
    if (!isfinite(modelOpacity) || modelOpacity <= 1e-4 || !isfinite(presentedOpacity)) return 1.0;
    double clampedPresented = fmax(0.0, fmin(1.0, presentedOpacity));
    double scale = clampedPresented / modelOpacity;
    return fmax(0.80, fmin(1.05, scale));
}

static inline double DKSiriaiBreathTakeoverStep(double currentScale, double dt) {
    if (!isfinite(currentScale)) return 1.0;
    if (fabs(currentScale - 1.0) <= 0.0005) return 1.0;
    if (!isfinite(dt) || dt <= 0.0) return currentScale;
    double alpha = 1.0 - exp(-dt / 0.09);
    double next = currentScale + (1.0 - currentScale) * alpha;
    return fabs(next - 1.0) <= 0.0005 ? 1.0 : next;
}

static inline int DKFeedCanSoftPauseWhileFollowing(int following, int springSettled, int matSettled,
                                                   int blendSettled, int breathTakeoverSettled,
                                                   int visualChanged) {
    return (following && springSettled && matSettled && blendSettled
            && breathTakeoverSettled && !visualChanged) ? 1 : 0;
}

static inline int DKFeedResolveExpandingIntent(int following, int compact,
                                               double goal, double shown,
                                               int currentExpanding) {
    if (!following) return compact ? 0 : 1;
    if (!isfinite(goal) || !isfinite(shown)) return currentExpanding ? 1 : 0;
    const double hysteresis = 0.018;
    if (currentExpanding) {
        return (goal > shown + hysteresis) ? 0 : 1;
    }
    return (goal < shown - hysteresis) ? 1 : 0;
}

static inline double DKFeedSanitizeFrameDelta(double targetTimestamp, double linkTimestamp,
                                              double *lastFrameTimestamp) {
    double fallback = (isfinite(targetTimestamp) && isfinite(linkTimestamp)
                       && targetTimestamp > linkTimestamp)
        ? (targetTimestamp - linkTimestamp)
        : (1.0 / 120.0);
    if (!isfinite(fallback) || fallback < (1.0 / 240.0) || fallback > (1.0 / 30.0)) {
        fallback = 1.0 / 120.0;
    }
    double dt = fallback;
    if (lastFrameTimestamp && isfinite(*lastFrameTimestamp) && *lastFrameTimestamp > 0.0
        && isfinite(targetTimestamp)) {
        double raw = targetTimestamp - *lastFrameTimestamp;
        if (raw >= (1.0 / 240.0) && raw <= (1.0 / 24.0)) {
            dt = raw;
        } else if (raw > (1.0 / 24.0)) {
            dt = 1.0 / 30.0;
        } else {
            dt = fallback;
        }
    }
    if (lastFrameTimestamp && isfinite(targetTimestamp) && targetTimestamp > 0.0) {
        if (*lastFrameTimestamp <= 0.0 || targetTimestamp > *lastFrameTimestamp) {
            *lastFrameTimestamp = targetTimestamp;
        }
    }
    return fmax(1.0 / 240.0, fmin(1.0 / 30.0, dt));
}

static inline int DKSiriaiCanAcceptFadeTicket(unsigned long ticket, unsigned long currentGeneration,
                                              unsigned long ticketSession, unsigned long currentSession,
                                              int following, int hidesLine, int compact) {
    return (ticket == currentGeneration
         && ticketSession == currentSession
         && !following && hidesLine && compact) ? 1 : 0;
}

static inline double DKSiriaiFadeCurve(double from, double to, double progress) {
    double t = fmax(0.0, fmin(1.0, (progress - from) / (to - from)));
    return t * t * t * (10.0 + t * (-15.0 + 6.0 * t));
}

static inline DKSiriaiLiquidGeometry DKSiriaiLiquidShape(double capsuleWidth, double capsuleHeight,
                                                         double camera, double gap, double bottomLimit,
                                                         double progress, double materialProgress,
                                                         double expandBlend, double motionTension) {
    DKSiriaiLiquidGeometry shape = {0};
    if (!isfinite(capsuleWidth) || capsuleWidth <= 0.0
        || !isfinite(capsuleHeight) || capsuleHeight <= 0.0
        || !isfinite(bottomLimit) || bottomLimit <= 0.0) {
        return shape;
    }
    int hasCamera = isfinite(camera) && camera > 0.0;
    double cam = hasCamera ? camera : 0.0;
    double gap0 = (hasCamera && isfinite(gap) && gap > 0.0) ? gap : 0.0;
    double b = isfinite(expandBlend) ? fmax(0.0, fmin(1.0, expandBlend)) : 0.0;
    double tension = isfinite(motionTension) ? fmax(-1.0, fmin(1.0, motionTension)) : 0.0;
    double matP = isfinite(materialProgress) ? fmax(1.0, fmin(DKSiriaiHiddenProgress, materialProgress)) : 1.0;

    double p = DKSiriaiGeometryProgress(progress);
    double e = 1.0 - p;

    double totalWidth = capsuleWidth + gap0 + cam;
    double groupHeight0 = fmax(capsuleHeight, cam);
    double thin = fmin(capsuleHeight, fmax(2.0, fmin(4.0, capsuleHeight * 0.037)));
    double lineWidth = totalWidth * DKSiriaiLineWidthRatio;
    double endBottom = fmin(groupHeight0 * 1.14 + thin * 0.5, bottomLimit);

    double collapseH = p * (1.10 + p * (0.04 - 0.14 * p));
    double collapseW = p * (0.78 + p * (0.68 - 0.46 * p));
    double expandW = p * (0.60 + p * (0.26 + 0.14 * p));
    double expandH = p * (1.40 + p * (-0.10 - 0.30 * p));

    double wTravel = collapseW + (expandW - collapseW) * b;
    double hTravel = collapseH + (expandH - collapseH) * b;

    double restBottom = fmin(groupHeight0, bottomLimit);
    double dropTravel = hTravel * (0.32 + 0.68 * wTravel);
    double gathering = 0.16 * restBottom * hTravel * (1.0 - hTravel) * (1.0 - wTravel);
    double bottom = restBottom + (endBottom - restBottom) * dropTravel - gathering;

    shape.width = capsuleWidth + (lineWidth - capsuleWidth) * wTravel;
    shape.height = capsuleHeight + (thin - capsuleHeight) * hTravel;
    shape.cornerRadius = 0.5 * fmin(shape.width, shape.height);
    shape.centerY = bottom - shape.height * 0.5;

    double collapseCamScale = 1.0 - DKSiriaiSmoothstep(0.0, 0.62, p);
    double collapseCamAlpha = 1.0 - DKSiriaiFadeCurve(0.17, 0.67, p);
    double collapseGapRatio = 1.0 - DKSiriaiSmoothstep(0.0, 0.60, p);

    double expandCamScale = DKSiriaiSmoothstep(0.30, 0.88, e);
    double expandCamAlpha = DKSiriaiFadeCurve(0.25, 0.77, e);
    double expandGapRatio = DKSiriaiSmoothstep(0.32, 0.86, e);

    shape.cameraScale = hasCamera ? (collapseCamScale + (expandCamScale - collapseCamScale) * b) : 0.0;
    shape.cameraAlpha = hasCamera ? (collapseCamAlpha + (expandCamAlpha - collapseCamAlpha) * b) : 0.0;
    shape.gap = hasCamera ? (gap0 * (collapseGapRatio + (expandGapRatio - collapseGapRatio) * b)) : 0.0;

    double curCamW = hasCamera ? (cam * shape.cameraScale) : 0.0;
    double curGroupW = shape.width + shape.gap + curCamW;
    double left = (totalWidth - curGroupW) * 0.5;
    shape.centerX = left + shape.width * 0.5;
    shape.cameraX = hasCamera ? (left + shape.width + shape.gap + curCamW * 0.5) : 0.0;
    shape.cameraY = hasCamera ? (bottom - curCamW * 0.5) : shape.centerY;

    double collapseIconAlpha = 1.0 - DKSiriaiFadeCurve(0.12, 0.62, p);
    double collapseIconScale = 1.0 - 0.36 * DKSiriaiSmoothstep(0.0, 0.65, p);
    double expandIconAlpha = DKSiriaiFadeCurve(0.41, 0.86, e);
    double expandIconScale = 0.64 + 0.36 * DKSiriaiSmoothstep(0.40, 0.88, e);

    shape.iconAlpha = collapseIconAlpha + (expandIconAlpha - collapseIconAlpha) * b;
    shape.iconScale = collapseIconScale + (expandIconScale - collapseIconScale) * b;

    double collapseCaptionAlpha = 1.0 - DKSiriaiFadeCurve(0.025, 0.39, p);
    double expandCaptionAlpha = DKSiriaiFadeCurve(0.62, 1.0, e);
    shape.captionAlpha = collapseCaptionAlpha + (expandCaptionAlpha - collapseCaptionAlpha) * b;

    double iconLift = 1.0 - DKSiriaiSmoothstep(0.15, 0.64, p);
    shape.iconOffsetY = -6.8 * iconLift / shape.iconScale;
    shape.captionOffsetY = 13.2 / shape.iconScale;
    double captionVisualScale = 1.0 - 0.18 * DKSiriaiSmoothstep(0.0, 0.55, p);
    shape.captionScale = fmin(captionVisualScale, shape.width / capsuleWidth) / shape.iconScale;

    double geoWhiteCollapse = 0.42 * DKSiriaiFadeCurve(0.73, 1.0, p);
    double geoWhiteExpand = 0.42 * (1.0 - DKSiriaiFadeCurve(0.02, 0.37, e));
    double geoWhite = geoWhiteCollapse + (geoWhiteExpand - geoWhiteCollapse) * b;
    double matWhite = DKSiriaiSmoothstep(1.0, DKSiriaiWhiteProgress, matP);
    double lineBand = 1.0 - DKSiriaiSmoothstep(thin + 0.35, thin + 6.5, shape.height);
    shape.whiteAmount = geoWhite + (1.0 - geoWhite) * matWhite * lineBand;
    shape.surfaceAlpha = 1.0 - lineBand * DKSiriaiSmoothstep(DKSiriaiWhiteProgress, DKSiriaiHiddenProgress, matP);
    shape.glassAlpha = shape.surfaceAlpha * (1.0 - DKSiriaiSmoothstep(0.46, 0.99, shape.whiteAmount));

    const double pi = 3.14159265358979323846;
    double morphGlow = sin(pi * p) * 0.65 + 0.35 * DKSiriaiSmoothstep(0.65, 1.0, p);
    double motionGlow = 0.30 * fabs(tension) * (1.0 - 0.5 * shape.whiteAmount);
    shape.luminousSheen = fmax(0.0, fmin(1.0, (morphGlow + motionGlow) * shape.surfaceAlpha));

    const double spanRatio = 1.0 - DKSiriaiLineWidthRatio;
    const double s0 = DKSiriaiOpenElasticScale / (spanRatio * 1.18);
    const double s1 = (DKSiriaiLineWidthRatio * DKSiriaiCompactElasticScale) / (spanRatio * 0.82);
    if (progress <= 0.0) {
        double dw = 0.78 + (0.60 - 0.78) * b;
        double dh = 1.10 + (1.40 - 1.10) * b;
        shape.endpointWidthSlope = (lineWidth - capsuleWidth) * dw * s0;
        shape.endpointHeightSlope = (thin - capsuleHeight) * dh * s0;
        shape.endpointBottomSlope = ((endBottom - restBottom) * (0.32 * dh) - 0.16 * restBottom * dh) * s0;
        shape.hasEndpointTangents = 1;
    } else if (progress >= 1.0) {
        double dw = 0.76 + (1.54 - 0.76) * b;
        double dh = 0.76 + (0.30 - 0.76) * b;
        shape.endpointWidthSlope = (lineWidth - capsuleWidth) * dw * s1;
        shape.endpointHeightSlope = (thin - capsuleHeight) * dh * s1;
        shape.endpointBottomSlope = (endBottom - restBottom) * (dh + 0.68 * dw) * s1;
        shape.hasEndpointTangents = 1;
    }

    return shape;
}

static inline double DKSiriaiBoundedTangentDelta(double overtravel, double slope, double maxMagnitude) {
    if (!isfinite(overtravel) || !isfinite(slope) || !isfinite(maxMagnitude)
        || overtravel == 0.0 || fabs(slope) <= 1e-12 || maxMagnitude <= 1e-12) {
        return 0.0;
    }
    return maxMagnitude * tanh((slope * overtravel) / maxMagnitude);
}

static inline void DKSiriaiLiquidApplyRebound(DKSiriaiLiquidGeometry *shape, double overtravel,
                                              double groupWidth, double camera, double bottomLimit) {
    if (!shape || !isfinite(overtravel) || overtravel == 0.0 || shape->height <= 0.0
        || !isfinite(groupWidth) || groupWidth <= 0.0 || !isfinite(bottomLimit) || bottomLimit <= 0.0) return;
    double soft = DKSiriaiSoftOvertravel(overtravel);
    if (shape->hasEndpointTangents) {
        double oldBottom = shape->centerY + shape->height * 0.5;
        double maxW = (overtravel < 0.0) ? (shape->width * 0.08) : (shape->width * 0.16);
        double maxH = (overtravel < 0.0) ? (shape->height * 0.08) : (shape->height * 0.28);
        double maxB = fmax(2.0, 0.08 * fmax(shape->height, bottomLimit * 0.25));

        double newW = shape->width + DKSiriaiBoundedTangentDelta(overtravel, shape->endpointWidthSlope, maxW);
        double newH = shape->height + DKSiriaiBoundedTangentDelta(overtravel, shape->endpointHeightSlope, maxH);
        double newBottom = oldBottom + DKSiriaiBoundedTangentDelta(overtravel, shape->endpointBottomSlope, maxB);

        if (newH < 1.0) newH = 1.0;
        if (newH > bottomLimit) newH = bottomLimit;
        if (newW < newH + 1.0) newW = newH + 1.0;
        if (newBottom > bottomLimit) newBottom = bottomLimit;

        double camScale = shape->cameraScale;
        if (camera > 0.0 && camScale > 0.0 && overtravel < 0.0) {
            double bloom = 1.0 + 1.8 * soft * soft;
            camScale = fmin(camScale * bloom, bottomLimit / camera);
        }
        double scaledCameraDiameter = (camera > 0.0) ? (camera * camScale) : 0.0;
        double left = (groupWidth - newW - shape->gap - scaledCameraDiameter) * 0.5;
        shape->width = newW;
        shape->height = newH;
        shape->cornerRadius = 0.5 * fmin(newW, newH);
        shape->centerX = left + newW * 0.5;
        shape->centerY = newBottom - newH * 0.5;
        if (camera > 0.0) {
            shape->cameraScale = camScale;
            shape->cameraX = left + newW + shape->gap + scaledCameraDiameter * 0.5;
            shape->cameraY = newBottom - scaledCameraDiameter * 0.5;
        } else {
            shape->cameraY = shape->centerY;
        }
        if (overtravel < 0.0) {
            shape->iconScale *= (1.0 + 1.8 * soft * soft);
        }
        return;
    }

    double sx = 1.0 - (soft < 0.0 ? DKSiriaiOpenElasticScale : 1.05) * soft;
    double cameraRadius = (camera > 0.0) ? camera * shape->cameraScale * 0.5 : 0.0;
    double top = shape->centerY - shape->height * 0.5;
    double bottom = shape->centerY + shape->height * 0.5;
    if (cameraRadius > 0.0) {
        top = fmin(top, shape->cameraY - cameraRadius);
        bottom = fmax(bottom, shape->cameraY + cameraRadius);
    }
    double height = fmax(1e-6, bottom - top);
    double sy = fmin(sx, bottomLimit / height);
    double newTop = fmax(0.0, fmin(bottomLimit - height * sy, top + height * (1.0 - sy) * 0.5));
    shape->width *= sx;
    shape->gap *= sx;
    double scaledCameraDiameter = 2.0 * cameraRadius * sy;
    double left = (groupWidth - shape->width - shape->gap - scaledCameraDiameter) * 0.5;
    shape->centerX = left + shape->width * 0.5;
    if (camera > 0.0) {
        shape->cameraX = left + shape->width + shape->gap + scaledCameraDiameter * 0.5;
        shape->cameraY = newTop + (shape->cameraY - top) * sy;
        shape->cameraScale *= sy;
    }
    shape->centerY = newTop + (shape->centerY - top) * sy;
    shape->height *= sy;
    shape->cornerRadius = 0.5 * fmin(shape->width, shape->height);
    shape->iconScale *= sy;
}

/* --- DKTikTokDockLiquid.h --- */

typedef struct {
    double microInputY;
    double lastRawY;
    int initialized;
} DKTikTokMicroTracker;

typedef struct {
    double micro;
    double liftY;
    double scaleX;
    double scaleY;
    double cornerSoftness;
    double topEdgeSheen;
    double bottomEdgeSheen;
    double rimOpacity;
    double shadowOpacity;
    double shadowRadius;
    double shadowOffsetY;
    double iconFollowY;
    double iconScaleDelta;
} DKTikTokLiquidOptics;

static inline void DKTikTokMicroTrackerReset(DKTikTokMicroTracker *tracker) {
    if (!tracker) return;
    tracker->microInputY = 0.0;
    tracker->lastRawY = 0.0;
    tracker->initialized = 0;
}

static inline double DKTikTokMicroTrackerStep(DKTikTokMicroTracker *tracker, double rawY) {
    if (!tracker || !isfinite(rawY)) return 0.0;
    const double bound = 42.0;
    if (!tracker->initialized) {
        tracker->initialized = 1;
        tracker->lastRawY = rawY;
        tracker->microInputY = fmax(-bound, fmin(bound, rawY));
        return -tracker->microInputY;
    }
    double dy = rawY - tracker->lastRawY;
    tracker->lastRawY = rawY;
    if (!isfinite(dy)) dy = 0.0;
    double next = tracker->microInputY + dy;
    if (next > bound) next = bound;
    if (next < -bound) next = -bound;
    tracker->microInputY = next;
    return -tracker->microInputY;
}

static inline double DKTikTokMicroResponseFromPull(double pullPts) {
    if (!isfinite(pullPts) || pullPts == 0.0) return 0.0;
    if (pullPts > 0.0) {
        double s = pullPts / 24.0;
        return tanh(0.88 * s + 0.16 * s * tanh(s));
    }
    double d = (-pullPts) / 21.0;
    const double kDown = (0.88 / 24.0) * 21.0 / 0.86;
    return -0.86 * tanh(kDown * d + 0.10 * d * tanh(d));
}

static inline double DKTikTokMicroTargetForDrag(double pullPts, double macroProgress, int startedCompact) {
    double raw = DKTikTokMicroResponseFromPull(pullPts);
    if (raw == 0.0) return 0.0;
    double p = isfinite(macroProgress) ? fmax(0.0, fmin(1.0, macroProgress)) : 0.0;
    double travel = startedCompact ? (1.0 - p) : p;
    double handoff = 1.0 - DKSiriaiSmoothstep(0.04, 0.36, travel);
    double scale = startedCompact ? 0.78 : 1.0;
    return raw * handoff * scale;
}

static inline double DKTikTokMicroTargetForProgress(double pullPts, double macroProgress) {
    return DKTikTokMicroTargetForDrag(pullPts, macroProgress, 0);
}

static inline int DKTikTokDirectPanShouldEngage(double dx, double dy) {
    return DKFeedVerticalContact(dx, dy);
}

static inline int DKFeedDirectPanClaimsTouch(double dx, double dy) {
    return fabs(dy) >= DKFeedCommitDistance && DKTikTokDirectPanShouldEngage(dx, dy);
}

static inline double DKFeedDirectMacroTarget(const DKFeedPanState *pan, DKFeedPanDecision d, int siriai) {
    if (d.action != DKFeedPanActionUpdate) return pan->anchorProgress;
    return DKFeedDockTrackingTarget(pan, siriai);
}

static inline double DKTikTokDirectionBlendStep(double currentBlend, int expanding, double dt) {
    double cur = isfinite(currentBlend) ? fmax(0.0, fmin(1.0, currentBlend)) : 0.0;
    double target = expanding ? 1.0 : 0.0;
    if (!isfinite(dt) || dt <= 0.0) return cur;
    const double tau = 0.085;
    double alpha = 1.0 - exp(-dt / tau);
    double next = cur + (target - cur) * alpha;
    if (!isfinite(next) || fabs(target - next) <= 0.0005) return target;
    return fmax(0.0, fmin(1.0, next));
}

static inline DKFeedSpringConfig DKTikTokMicroSpringConfig(double releaseSpeed) {
    DKFeedSpringConfig cfg;
    double speed = isfinite(releaseSpeed) ? fabs(releaseSpeed) : 0.0;
    double midBlend = DKSiriaiSmoothstep(140.0, 520.0, speed);
    double highBlend = DKSiriaiSmoothstep(520.0, 1200.0, speed);
    cfg.omega0 = 11.2 + 2.4 * midBlend + 2.0 * highBlend;
    cfg.zeta = 0.94 - 0.085 * midBlend - 0.040 * highBlend;
    return cfg;
}

static inline double DKTikTokMicroSpringStep(double current, double target, double *velocity,
                                             int *crossedZero, double dt,
                                             int following, double releaseSpeed) {
    if (!isfinite(target)) target = 0.0;
    if (!isfinite(current) || !velocity || !isfinite(*velocity)) {
        if (velocity) *velocity = 0.0;
        if (crossedZero) *crossedZero = 0;
        return target;
    }
    if (!isfinite(dt) || dt <= 0.0) return current;

    if (following) {
        double remaining = exp(-dt / 0.035);
        double error = (current - target) * remaining;
        *velocity = -error / 0.035;
        if (fabs(error) < 0.0002) {
            *velocity = 0.0;
            return target;
        }
        return target + error;
    }
    DKFeedSpringConfig cfg = DKTikTokMicroSpringConfig(releaseSpeed);
    double err = current - target;
    double v = *velocity;
    double omega0 = cfg.omega0;
    double zeta = cfg.zeta;

    int returningAfterCross = (!following && target == 0.0 && crossedZero && *crossedZero
                               && err * v <= 0.0);
    int outwardFromZero = (!following && target == 0.0 && err * v > 0.0);
    if (outwardFromZero) {
        double extraZeta = (0.98 - zeta) * DKSiriaiSmoothstep(0.012, 0.095, fabs(err));
        zeta = fmin(0.98, zeta + extraZeta);
    }

    double newErr, newVel;
    if (returningAfterCross) {
        double decay = exp(-omega0 * dt);
        double c2 = v + omega0 * err;
        newErr = (err + c2 * dt) * decay;
        newVel = (v - omega0 * c2 * dt) * decay;
        if (newErr * err <= 0.0) {
            *velocity = 0.0;
            *crossedZero = 0;
            return target;
        }
    } else {
        double wd = omega0 * sqrt(fmax(1e-6, 1.0 - zeta * zeta));
        double alpha = zeta * omega0;
        double decay = exp(-alpha * dt);
        double cosT = cos(wd * dt);
        double sinT = sin(wd * dt);
        newErr = decay * (err * cosT + ((v + alpha * err) / wd) * sinT);
        newVel = decay * (v * cosT - ((alpha * v + omega0 * omega0 * err) / wd) * sinT);
        if (!following && target == 0.0 && crossedZero && !(*crossedZero) && err * newErr < 0.0) {
            *crossedZero = 1;
        }
    }

    if (!isfinite(newErr) || !isfinite(newVel)
        || (fabs(newErr) <= 0.0004 && fabs(newVel) <= 0.006)) {
        *velocity = 0.0;
        if (crossedZero) *crossedZero = 0;
        return target;
    }
    *velocity = newVel;
    return fmax(-1.15, fmin(1.15, target + newErr));
}

static inline void DKTikTokApplyMicroReleaseImpulse(double currentMicro, double *microVel,
                                                    double panVelocityY, int cancelReturn) {
    if (!isfinite(currentMicro) || !microVel || !isfinite(panVelocityY)) return;
    if (!isfinite(*microVel)) *microVel = 0.0;
    double pullVel = -panVelocityY;
    double speed = fabs(pullVel);
    double cap = cancelReturn ? 0.90 : 1.75;
    *microVel = fmax(-cap, fmin(cap, *microVel));
    if (speed <= 60.0) return;
    double sign = pullVel >= 0.0 ? 1.0 : -1.0;
    double normalized = fmin(cap, ((speed - 60.0) / 520.0) * (cancelReturn ? 0.42 : 0.72));
    double blended = *microVel + sign * normalized * 0.65;
    *microVel = fmax(-cap, fmin(cap, blended));
}

static inline void DKTikTokApplyReleaseImpulse(double shown, double goal, double *velocity,
                                               double panVelocityY, int cancelReturn) {
    if (!isfinite(shown) || !isfinite(goal) || !isfinite(panVelocityY) || !velocity) return;
    if (!isfinite(*velocity)) *velocity = 0.0;
    if (cancelReturn) {
        double speed = fabs(panVelocityY);
        if (speed <= 120.0) return;
        double pullDir = (panVelocityY < 0.0) ? 1.0 : -1.0;
        double carry = fmin(0.24, ((speed - 120.0) / 700.0) * 0.24);
        if (fabs(*velocity) < carry) *velocity = pullDir * carry;
        return;
    }
    double gap = goal - shown;
    double absGap = fabs(gap);
    if (absGap <= 0.06) return;
    double toward = gap > 0.0 ? 1.0 : -1.0;
    double alignedPtsPerSec = (-panVelocityY) * toward;
    if (alignedPtsPerSec <= 140.0) return;
    double currentAligned = (*velocity) * toward;
    if (currentAligned < -0.15) return;
    double gapScale = DKSiriaiSmoothstep(0.06, 0.42, absGap);
    double midRamp = DKSiriaiSmoothstep(140.0, 340.0, alignedPtsPerSec) * 0.28;
    double highRamp = fmax(0.0, ((alignedPtsPerSec - 340.0) / 360.0) * 0.42);
    double boost = fmin(1.60, midRamp + highRamp) * gapScale;
    if (boost > currentAligned) *velocity = toward * boost;
}

static inline DKTikTokLiquidOptics DKTikTokEvaluateLiquidOptics(double micro, double stretchTension,
                                                                double macroProgress, double baseScale,
                                                                int lightPage, int reduceMotion) {
    DKTikTokLiquidOptics out;
    out.micro = 0.0;
    out.liftY = 0.0;
    out.scaleX = 1.0;
    out.scaleY = 1.0;
    out.cornerSoftness = 1.0;
    out.topEdgeSheen = 0.0;
    out.bottomEdgeSheen = 0.0;
    out.rimOpacity = 0.0;
    out.shadowOpacity = 0.0;
    out.shadowRadius = 7.0;
    out.shadowOffsetY = 3.0;
    out.iconFollowY = 0.0;
    out.iconScaleDelta = 1.0;

    if (reduceMotion) return out;
    double m = isfinite(micro) ? fmax(-1.0, fmin(1.05, micro)) : 0.0;
    double tension = isfinite(stretchTension) ? fmax(-1.0, fmin(1.0, stretchTension)) : 0.0;
    double scaleBase = (isfinite(baseScale) && baseScale > 0.0) ? baseScale : 1.0;
    double p = isfinite(macroProgress) ? fmax(0.0, fmin(1.0, macroProgress)) : 0.0;

    if (fabs(m) <= 1e-5 && fabs(tension) <= 1e-5) return out;

    double m2 = m * m;
    out.micro = m;
    out.liftY = (-3.7 * m - 1.05 * m2) * scaleBase;
    out.scaleY = fmax(0.92, fmin(1.06, 1.0 + 0.044 * m - 0.008 * m2));
    out.scaleX = fmax(0.95, fmin(1.05, 1.0 - 0.024 * m + 0.006 * m2));
    out.cornerSoftness = fmax(0.96, fmin(1.04, 1.0 + 0.035 * m));

    double energy = fmin(1.0, hypot(m, 0.35 * tension));
    double smoothEnergy = fmax(0.0, sqrt(energy * energy + 0.0004) - 0.02);
    double rimIntensity = 1.0 - exp(-3.1 * smoothEnergy);
    double upBias = 0.5 + 0.5 * tanh(2.8 * m);
    out.topEdgeSheen = rimIntensity * (0.28 + 0.72 * upBias);
    out.bottomEdgeSheen = rimIntensity * (0.28 + 0.72 * (1.0 - upBias));
    out.rimOpacity = (lightPage ? 0.36 : 0.48) * rimIntensity;

    double maxShadow = (lightPage ? 0.055 : 0.085) + (lightPage ? 0.045 : 0.065) * upBias;
    out.shadowOpacity = maxShadow * (1.0 - exp(-2.6 * smoothEnergy));
    out.shadowRadius = fmax(3.5, 7.0 + 7.2 * m + 3.8 * m2);
    out.shadowOffsetY = fmax(1.0, 3.0 + 4.4 * m + 2.8 * m2);

    double follow = (-0.95 * m - 0.18 * tension) * (1.0 - 0.45 * p);
    out.iconFollowY = fmax(-1.15, fmin(1.00, follow));
    out.iconScaleDelta = fmax(0.975, fmin(1.020, 1.0 + 0.012 * m - 0.005 * m2));
    return out;
}

static inline DKTikTokDockGeometry DKTikTokDockShapeLiquid(double restCapsuleWidth, double restCapsuleHeight,
                                                           double compactCapsuleWidth, double cameraDiameter,
                                                           double restGap, double baseScale, double bottomLimit,
                                                           double progress, double stretchTension,
                                                           double micro, double expandBlend,
                                                           int lightPage, int reduceMotion,
                                                           DKTikTokLiquidOptics *opticsOut) {
    DKTikTokDockGeometry shape = DKTikTokDockShape(
        restCapsuleWidth, restCapsuleHeight, compactCapsuleWidth, cameraDiameter,
        restGap, baseScale, progress, reduceMotion ? 0.0 : stretchTension);
    DKTikTokLiquidOptics optics = DKTikTokEvaluateLiquidOptics(
        micro, stretchTension, progress, baseScale, lightPage, reduceMotion);
    if (opticsOut) *opticsOut = optics;
    if (shape.capsuleWidth <= 0.0 || shape.capsuleHeight <= 0.0 || reduceMotion) {
        return shape;
    }

    int hasCamera = isfinite(cameraDiameter) && cameraDiameter > 0.0;
    double cam = hasCamera ? cameraDiameter : 0.0;
    double gap0 = (hasCamera && isfinite(restGap) && restGap > 0.0) ? restGap : 0.0;
    double scaleBase = (isfinite(baseScale) && baseScale > 0.0) ? baseScale : 1.0;
    double p01 = isfinite(progress) ? fmax(0.0, fmin(1.0, progress)) : 0.0;
    double b = isfinite(expandBlend) ? fmax(0.0, fmin(1.0, expandBlend)) : 0.0;

    double midWindow = p01 * (1.0 - p01);
    double expandBloomX = 1.0 + 0.022 * b * (4.0 * midWindow);
    double expandBloomY = 1.0 + 0.010 * b * (4.0 * midWindow);

    double finalSx = fmax(0.35, fmin(1.20, shape.scaleX * optics.scaleX * expandBloomX));
    double finalSy = fmax(0.55, fmin(1.20, shape.scaleY * optics.scaleY * expandBloomY));

    double prevCenterY = shape.capsuleCenterY;
    double newCenterY = prevCenterY + optics.liftY;
    double newH = restCapsuleHeight * finalSy;
    double newW = restCapsuleWidth * finalSx;

    double camScale = finalSy;
    double curCamD = hasCamera ? (cam * camScale) : 0.0;
    double gapScale = 1.0 - 0.018 * optics.micro;
    double curGap = hasCamera ? fmax(gap0 * 0.55, shape.gap * gapScale) : 0.0;

    double restCameraOffsetY = (restCapsuleHeight - cam) * 0.5;
    double newBottom = newCenterY + newH * 0.5;
    double newCamBottom = newCenterY + restCameraOffsetY * camScale + curCamD * 0.5;
    double groupBottom = hasCamera ? fmax(newBottom, newCamBottom) : newBottom;
    if (isfinite(bottomLimit) && bottomLimit > 0.0 && groupBottom > bottomLimit) {
        double clampShift = groupBottom - bottomLimit;
        newCenterY -= clampShift;
    }

    double restGroupW = restCapsuleWidth + gap0 + cam;
    double groupMidX = restGroupW * 0.5;
    double curGroupW = newW + curGap + curCamD;
    double groupLeft = groupMidX - curGroupW * 0.5;

    shape.scaleX = finalSx;
    shape.scaleY = finalSy;
    shape.capsuleWidth = newW;
    shape.capsuleHeight = newH;
    shape.cornerRadius = 0.5 * fmin(newW, newH);
    shape.gap = curGap;
    shape.cameraScale = hasCamera ? camScale : 1.0;
    shape.cameraDiameter = curCamD;
    shape.capsuleCenterX = groupLeft + newW * 0.5;
    shape.capsuleCenterY = newCenterY;
    shape.cameraX = hasCamera ? (groupLeft + newW + curGap + curCamD * 0.5) : 0.0;
    shape.cameraY = hasCamera ? (newCenterY + restCameraOffsetY * camScale) : newCenterY;

    shape.iconScale = fmax(0.70, fmin(1.12, shape.iconScale * optics.iconScaleDelta));
    if (fabs(optics.iconFollowY) > 1e-6) {
        double invIcon = shape.iconScale > 1e-4 ? (1.0 / shape.iconScale) : 1.0;
        shape.iconOffsetY += optics.iconFollowY * invIcon;
        shape.captionOffsetY += (optics.iconFollowY * 0.60) * invIcon;
    }
    (void)scaleBase;
    return shape;
}

/* --- DKDockMotion.h (240Hz Unified Multi-Axis Physics Engine) --- */

typedef enum {
    DKDockRest, DKDockContact, DKDockTracking, DKDockReversing,
    DKDockCoasting, DKDockRebounding, DKDockSettling
} DKDockPhase;

typedef struct {
    double progress, velocity, acceleration;
    double shellY, shellVelocity, shellAcceleration;
    double strain, leftStrain, centerStrain, rightStrain;
    double iconLagY, pillLagY, highlightX, highlight, originX, directionBlend;
    double fingerY, fingerVelocity, fingerAcceleration;
    DKDockPhase phase;
    int settled;
} DKDockFrame;

typedef struct { double x, v, a; } DKDockAxis;
typedef struct { double time, target, pull; } DKDockTargetSample;

typedef struct {
    DKDockFrame frame;
    DKDockAxis progress, shell, icon, pill;
    double macroGoal, grabProgress, grabShell, grabStrain, grip;
    double rawY, pullY, directionAnchor, sampleTime, fingerVelocity, fingerAcceleration;
    double directionTarget, directionReverseTravel, targetVelocity, continuousConfidence;
    DKDockTargetSample samples[5];
    int sampleCount, targetDirection, directionDriveSign;
    double inputPeriod, sampleElapsed, lastSampledTarget, lastShellGoal;
    double releaseSpeed, coastVelocity, releaseStrain, visualTime, lastInputTime, lastTurnTime;
    int siriai, held, direction;
} DKDockMotion;

static inline double DKDockLimit(double value, double low, double high) {
    return fmax(low, fmin(value, high));
}

static inline double DKDockDirectionBlendVisibleWeight(double progress) {
    if (!isfinite(progress)) return 0.0;
    double p01 = DKDockLimit(progress, 0.0, 1.0);
    double interior = 4.0 * p01 * (1.0 - p01);
    double overtravel = fabs(progress - p01);
    return fmin(1.0, interior + 6.0 * overtravel);
}

static inline double DKDockFrameDelta(double *previous, double timestamp, double target) {
    double fallback = target - timestamp;
    if (!isfinite(fallback) || fallback < 1.0 / 240.0 || fallback > 1.0 / 24.0)
        fallback = 1.0 / 120.0;
    if (!isfinite(timestamp) || timestamp <= *previous) return fallback;
    double dt = *previous > 0.0 ? timestamp - *previous : fallback;
    *previous = timestamp;
    return fmin(dt, fmax(1.0 / 30.0, 2.0 * fallback));
}

static inline int DKDockVisibleFrameChanged(DKDockFrame old, DKDockFrame next) {
    double dirWeight = fmax(DKDockDirectionBlendVisibleWeight(old.progress),
                            DKDockDirectionBlendVisibleWeight(next.progress));
    double rimPeak = fmax(old.highlight, next.highlight);
    double strainPeak = fmax(fabs(old.strain), fabs(next.strain));
    return fabs(next.progress - old.progress) > 0.00008
        || fabs(next.shellY - old.shellY) > 0.015
        || fabs(next.strain - old.strain) > 0.003
        || fabs(next.leftStrain - old.leftStrain) > 0.0035
        || fabs(next.centerStrain - old.centerStrain) > 0.0035
        || fabs(next.rightStrain - old.rightStrain) > 0.0035
        || fabs(next.iconLagY - old.iconLagY) > 0.015
        || fabs(next.pillLagY - old.pillLagY) > 0.015
        || fabs(next.highlight - old.highlight) > 0.003
        || (dirWeight > 1e-4 && fabs(next.directionBlend - old.directionBlend) * dirWeight > 0.0005)
        || ((rimPeak > 0.004 || strainPeak > 0.005)
            && (fabs(next.highlightX - old.highlightX) > 0.0005
                || fabs(next.originX - old.originX) > 0.0005));
}

static inline int DKDockMotionDefersLayout(const DKDockMotion *m) {
    if (!m || m->frame.settled) return 0;
    if (m->held) return 1;
    if (fabs(m->progress.x - m->macroGoal) > 0.004 || fabs(m->progress.v) > 0.04) return 1;
    if (fabs(m->shell.x) > 0.25 || fabs(m->shell.v) > 1.20) return 1;
    double dirWeight = DKDockDirectionBlendVisibleWeight(m->progress.x);
    double dirGoal = m->macroGoal == 0.0 ? 1.0 : 0.0;
    if (dirWeight > 0.02 && fabs(m->frame.directionBlend - dirGoal) * dirWeight > 0.005) return 1;
    return 0;
}

static inline void DKDockAdvanceAxis(DKDockAxis *axis, double goal, double w, double damping,
                                     double maxV, double maxA, double drivingV, double dt) {
    double acceleration = w * w * (goal - axis->x) + 2.0 * damping * w * (drivingV - axis->v);
    double desiredV = DKDockLimit(axis->v + dt * acceleration, -maxV, maxV);
    double nextV = axis->v + DKDockLimit(desiredV - axis->v, -maxA * dt, maxA * dt);
    axis->a = (nextV - axis->v) / dt;
    axis->x += 0.5 * dt * (axis->v + nextV);
    axis->v = nextV;
}

static inline double DKDockBlend(double from, double to, double dt, double tau) {
    return from + (to - from) * (-expm1(-dt / tau));
}

static inline DKDockTargetSample DKDockSampleAt(const DKDockMotion *m, double time) {
    DKDockTargetSample sampled = m->samples[0];
    for (int i = 1; i < m->sampleCount; ++i) {
        DKDockTargetSample a = m->samples[i - 1], b = m->samples[i];
        double fraction = DKDockLimit((time - a.time) / (b.time - a.time), 0.0, 1.0);
        sampled.target = a.target + fraction * (b.target - a.target);
        sampled.pull = a.pull + fraction * (b.pull - a.pull);
        if (time <= b.time) break;
    }
    return sampled;
}

static inline void DKDockTrackProgress(DKDockMotion *m, double dt, double presentationTime) {
    DKDockAxis *p = &m->progress;
    double target = m->macroGoal;
    m->sampleElapsed += dt;
    if (m->sampleCount >= 3 && m->inputPeriod > 1.18 * dt) {
        double now = isfinite(presentationTime) ? presentationTime : m->sampleTime + m->sampleElapsed;
        double measured = DKDockSampleAt(m, now - m->inputPeriod).target;
        target -= DKDockLimit(target - measured, -0.028, 0.028);
        if (m->targetDirection > 0) target = fmax(target, m->lastSampledTarget);
        if (m->targetDirection < 0) target = fmin(target, m->lastSampledTarget);
    }
    m->lastSampledTarget = target;
    double gap = target - p->x;
    dt = fmin(dt, 1.0 / 30.0);
    double staleWindow = fmax(0.026, 1.8 * m->inputPeriod);
    if (m->sampleElapsed > staleWindow) {
        m->targetVelocity *= exp(-dt / 0.014);
        m->continuousConfidence *= exp(-dt / 0.018);
    }
    double vFeed = (gap * m->targetVelocity > 0.0) ? (m->continuousConfidence * m->targetVelocity) : 0.0;
    double aMax = m->siriai ? 205.0 : 240.0;
    double vMax = m->siriai ? 6.3 : 10.25;
    double braking = m->siriai ? 280.0 : 340.0;
    if (m->continuousConfidence > 0.001) {
        double contCap = m->siriai ? 8.2 : 12.2;
        vMax = fmax(vMax, fmin(contCap, fabs(m->targetVelocity) + 1.8 * m->continuousConfidence));
        aMax += m->continuousConfidence * (m->siriai ? 280.0 : 320.0);
        braking += m->continuousConfidence * (m->siriai ? 300.0 : 340.0);
    }
    double turnAge = m->visualTime - m->lastTurnTime;
    if (turnAge < 0.050) {
        double energy = fmin(1.0, fabs(m->fingerAcceleration) / 2500.0);
        double gain = energy * (1.0 - turnAge / 0.050);
        aMax += 480.0 * gain;
        braking += 480.0 * gain;
    }
    if (gap * p->v < 0) aMax = braking;
    double distance = fabs(gap);
    double brakeRel = 2.0 * distance / (dt + sqrt(dt * dt + 2.0 * distance / braking));
    double limit = fmin(vMax, fabs(vFeed) + brakeRel);
    double wanted = gap * (-expm1(-dt / (m->siriai ? 0.0024 : 0.0019))) / dt;
    wanted = DKDockLimit(wanted, -limit, limit);
    double previous = p->v;
    p->v += DKDockLimit(wanted - p->v, -aMax * dt, aMax * dt);
    p->a = (p->v - previous) / dt;
    p->x += p->v * dt;
}

static inline void DKDockMotionReset(DKDockMotion *m, int siriai, double progress) {
    DKDockMotion zero = {0};
    *m = zero;
    double p = isfinite(progress) ? DKDockLimit(progress, 0.0, 1.0) : 0.0;
    m->siriai = !!siriai;
    m->progress.x = m->frame.progress = m->macroGoal = p;
    m->grip = m->frame.originX = m->frame.highlightX = 0.5;
    m->frame.directionBlend = p >= 0.5 ? 0.0 : 1.0;
    m->directionTarget = m->frame.directionBlend;
    m->frame.phase = DKDockRest;
    m->frame.settled = 1;
}

static inline void DKDockMotionBegin(DKDockMotion *m, double presentedProgress,
                                     double presentedShellY, double gripX01) {
    int wasAtRest = m->frame.phase == DKDockRest;
    if (isfinite(presentedProgress))
        m->progress.x = DKDockLimit(presentedProgress, -0.11, 1.11);
    if (isfinite(presentedShellY)) {
        double shift = DKDockLimit(presentedShellY, -7.5, 5.5) - m->shell.x;
        m->shell.x += shift;
        m->icon.x += shift;
        m->pill.x += shift;
    }
    m->frame.progress = m->macroGoal = m->grabProgress = m->progress.x;
    m->frame.shellY = m->grabShell = m->shell.x;
    m->lastShellGoal = m->shell.x;
    m->grabStrain = m->frame.strain;
    m->grip = isfinite(gripX01) ? DKDockLimit(gripX01, 0.0, 1.0) : 0.5;
    if (wasAtRest) {
        m->frame.originX = m->frame.highlightX = m->grip;
        if (m->progress.x == 0.0 || m->progress.x == 1.0)
            m->frame.directionBlend = m->progress.x;
    }
    m->directionTarget = m->frame.directionBlend;
    m->directionReverseTravel = 0.0;
    m->directionDriveSign = 0;
    m->targetVelocity = 0.0;
    m->continuousConfidence = 0.0;
    m->held = 1;
    m->rawY = m->pullY = m->fingerVelocity = m->fingerAcceleration = m->sampleTime = 0.0;
    m->directionAnchor = 0.0;
    m->sampleCount = m->targetDirection = 0;
    m->sampleElapsed = m->inputPeriod = 0.0;
    m->lastSampledTarget = m->macroGoal;
    m->lastInputTime = m->visualTime;
    m->coastVelocity = 0.0;
    m->direction = 0;
    m->lastTurnTime = -1.0;
    m->frame.phase = DKDockContact;
    m->frame.settled = 0;
}

static inline void DKDockMotionInput(DKDockMotion *m, double macroTarget, double translationY,
                                     double velocityY, double gripX01, double sampleTimestamp) {
    if (!m->held || !isfinite(macroTarget) || !isfinite(translationY)) return;
    if (m->sampleTime > 0.0 && isfinite(sampleTimestamp) && sampleTimestamp < m->sampleTime) return;
    double delta = translationY - m->rawY;
    int hasInterval = m->sampleTime > 0.0 && isfinite(sampleTimestamp) && sampleTimestamp > m->sampleTime;
    double interval = hasInterval ? (sampleTimestamp - m->sampleTime) : 0.0;
    double dt = hasInterval ? DKDockLimit(interval, 0.001, 0.12) : 1.0 / 120.0;
    double speed = (hasInterval && interval >= 0.001 && interval <= 0.12 && fabs(delta) > 1e-6)
        ? (delta / dt)
        : (isfinite(velocityY) ? velocityY : delta / dt);
    speed = DKDockLimit(speed, -2500.0, 2500.0);
    double last = m->fingerVelocity;
    m->fingerVelocity = DKDockBlend(last, speed, dt, 0.014);
    m->fingerAcceleration = DKDockLimit((m->fingerVelocity - last) / dt, -18000.0, 18000.0);
    double target = DKDockLimit(macroTarget, -0.06, 1.05);
    double change = target - m->macroGoal;
    int direction = change > 0.0 ? 1 : (change < 0.0 ? -1 : 0);
    int reversedDir = (direction && m->targetDirection && direction != m->targetDirection);
    if (interval > 1.0 / 20.0 || reversedDir) {
        m->sampleCount = 0;
        m->lastSampledTarget = m->progress.x;
        m->targetVelocity = 0.0;
        if (interval > 1.0 / 20.0) m->continuousConfidence = 0.0;
        else m->continuousConfidence *= 0.65;
    }
    if (hasInterval && interval >= 1.0 / 240.0 && interval <= 1.0 / 24.0) {
        double rawRate = change / interval;
        double maxStep = m->siriai ? 0.16 : 0.24;
        double maxRate = m->siriai ? 9.5 : 13.5;
        double slopeBound = (m->siriai ? 0.016 : 0.025) * fmax(fabs(delta), 0.5) + 0.015;
        int consistent = fabs(change) <= maxStep && fabs(rawRate) <= maxRate
            && fabs(change) <= slopeBound && (interval <= 1.0 / 42.0 || m->sampleCount >= 2);
        if (consistent) {
            if (m->continuousConfidence <= 0.001 || m->targetVelocity * rawRate < 0.0) {
                m->targetVelocity = rawRate;
            } else {
                m->targetVelocity = DKDockBlend(m->targetVelocity, rawRate, interval, 0.008);
            }
            m->continuousConfidence = DKDockBlend(m->continuousConfidence, 1.0, interval, 0.014);
        } else {
            m->targetVelocity = 0.0;
            m->continuousConfidence = 0.0;
        }
    } else if (!hasInterval || interval > 1.0 / 20.0) {
        m->targetVelocity = 0.0;
        m->continuousConfidence = 0.0;
    }
    if (direction) m->targetDirection = direction;
    m->pullY = DKDockLimit(m->pullY + delta, -48.0, 48.0);
    if (interval >= 1.0 / 240.0 && interval <= 1.0 / 24.0) {
        m->inputPeriod = fmax(interval, m->inputPeriod * exp(-interval / 0.45));
    } else if (interval > 1.0 / 20.0) m->inputPeriod = 0.0;
    if (isfinite(sampleTimestamp) && sampleTimestamp > 0.0) {
        if (m->sampleCount && sampleTimestamp == m->samples[m->sampleCount - 1].time)
            --m->sampleCount;
        if (m->sampleCount == 5) {
            for (int i = 1; i < 5; ++i) m->samples[i - 1] = m->samples[i];
            --m->sampleCount;
        }
        m->samples[m->sampleCount++] = (DKDockTargetSample){sampleTimestamp, target, m->pullY};
    }
    m->sampleElapsed = 0.0;
    if (isfinite(sampleTimestamp)) m->sampleTime = sampleTimestamp;
    m->lastInputTime = m->visualTime;
    m->macroGoal = target;
    m->rawY = translationY;
    if (isfinite(gripX01)) m->grip = DKDockLimit(gripX01, 0.0, 1.0);
    if (fabs(delta) > 1e-6) {
        int driveSign = delta > 0.0 ? 1 : -1;
        if (driveSign != m->directionDriveSign) {
            m->directionDriveSign = driveSign;
            m->directionReverseTravel = 0.0;
        }
        double prevTravel = m->directionReverseTravel;
        m->directionReverseTravel += fabs(delta);
        double midTravel = 0.5 * (prevTravel + m->directionReverseTravel);
        double rampT = DKDockLimit((midTravel - 0.6) / 9.4, 0.0, 1.0);
        double ramp = 0.12 + 0.88 * rampT * rampT * (3.0 - 2.0 * rampT);
        double span = m->siriai ? 34.0 : 28.0;
        double step = (fabs(delta) / span) * ramp;
        double dirGoal = driveSign > 0 ? 1.0 : 0.0;
        double remaining = dirGoal - m->directionTarget;
        if (fabs(remaining) <= step) m->directionTarget = dirGoal;
        else m->directionTarget += copysign(step, remaining);
    }
    double signedTravel = translationY - m->directionAnchor;
    if ((!m->direction && fabs(signedTravel) >= 0.12)
        || (m->direction && m->direction * signedTravel <= -0.55)) {
        if (m->direction) m->lastTurnTime = m->visualTime;
        m->frame.phase = m->direction ? DKDockReversing : DKDockTracking;
        m->direction = signedTravel < 0.0 ? -1 : 1;
        m->directionAnchor = translationY;
    } else if (m->direction * signedTravel > 0.0) {
        m->directionAnchor = translationY;
    }
    m->frame.settled = 0;
}

static inline void DKDockMotionRelease(DKDockMotion *m, double endpoint, double velocityY, int cancelled) {
    m->held = 0;
    m->macroGoal = endpoint >= 0.5 ? 1.0 : 0.0;
    double speed = isfinite(velocityY) ? DKDockLimit(velocityY, -2500.0, 2500.0) : m->fingerVelocity;
    if (cancelled) speed *= 0.32;
    m->releaseSpeed = fabs(speed);
    m->coastVelocity = speed;
    m->releaseStrain = fmin(1.0, 3.0 * fabs(m->frame.strain));
    m->frame.phase = fabs(m->coastVelocity) >= 110.0 ? DKDockCoasting : DKDockRebounding;
    m->frame.settled = 0;
}

static inline double DKDockEdgeOffset(DKDockFrame frame, double x01, int bottom) {
    double x = DKDockLimit(x01, 0.0, 1.0), a = 1.0 - x;
    double local = a * a * frame.leftStrain + 2.0 * a * x * frame.centerStrain + x * x * frame.rightStrain;
    return local * (bottom ? 0.75 : -2.35);
}

static inline int DKDockAxisQuiet(DKDockAxis a, double goal, double positionEpsilon, double velocityEpsilon) {
    return fabs(a.x - goal) < positionEpsilon && fabs(a.v) < velocityEpsilon;
}

static inline DKDockFrame DKDockMotionStepTimed(DKDockMotion *m, double realDt, double presentationTime) {
    DKDockFrame *f = &m->frame;
    if (!isfinite(realDt) || realDt <= 0.0 || f->settled) return *f;
    double elapsed = fmin(realDt, 0.25);
    int steps = (int)ceil(elapsed * 240.0 - 1e-10);
    if (steps < 1) steps = 1;
    double h = elapsed / steps;
    int siri = m->siriai;
    double speedMix = fmin(m->releaseSpeed / 1150.0, 1.0);
    double macroW = (siri ? 11.0 : 13.1) + 2.0 * speedMix;
    double macroZ = (siri ? 0.94 : 0.92) - 0.035 * speedMix;
    if (m->held) DKDockTrackProgress(m, elapsed, presentationTime);
    double displayTime = isfinite(presentationTime) ? presentationTime : m->sampleTime + m->sampleElapsed;

    double moved = fabs(m->macroGoal - m->grabProgress);
    double u = DKDockLimit((moved - (siri ? 0.045 : 0.030)) / (siri ? 0.34 : 0.48), 0.0, 1.0);
    double handoff = 1.0 - u * u * (3.0 - 2.0 * u);
    double shellGoal = 0.0, strainGoal = 0.0;
    double directionGoal = m->held
        ? m->directionTarget
        : (m->macroGoal == 0.0 ? 1.0 : 0.0);
    double directionTau = m->held
        ? (siri ? 0.020 : 0.016)
        : (siri ? 0.070 : 0.054);
    double iconGoal = 0.0, pillGoal = 0.0;
    for (int step = 0; step < steps; ++step) {
        m->visualTime += h;
        double load = 0.0, contactDrive = 0.0;
        if (m->held) {
            double pull = m->pullY;
            if (m->sampleCount >= 2 && m->inputPeriod > 0.0) {
                double time = displayTime - (steps - step - 1) * h - m->inputPeriod;
                pull -= DKDockLimit(pull - DKDockSampleAt(m, time).pull, -1.2, 1.2);
            }
            load = tanh(-pull / (siri ? 30.0 : 24.0));
            double compliance = 1.0 - load * load;
            double elastic = -(siri ? 2.4 : 2.95) * load - (siri ? 0.40 : 0.58) * load * load;
            elastic += (siri ? 0.86 : 0.80) * tanh(pull / 3.0) * compliance;
            shellGoal = DKDockLimit((m->grabShell + elastic) * handoff, -5.3, 3.5);
            contactDrive = DKDockLimit(0.72 * handoff * compliance * (shellGoal - m->lastShellGoal) / h, -38.0, 38.0);
            m->lastShellGoal = shellGoal;
        }
        double age = m->visualTime - m->lastInputTime;
        if (!m->held || age > 0.042) {
            m->fingerVelocity *= exp(-h / 0.038);
            m->fingerAcceleration *= exp(-h / 0.022);
        }
        double coast = m->coastVelocity;
        m->coastVelocity *= exp(-h / (siri ? 0.042 : 0.038));
        double gap = m->macroGoal - m->progress.x;
        double drive = (!m->held && gap * coast < 0.0)
            ? DKDockLimit(-coast / (siri ? 1150.0 : 920.0), -1.10, 1.10) * fmin(1.0, fabs(gap) * 4.0) : 0.0;
        if (!m->held) {
            double v = m->progress.v;
            double room = v > 0.0 ? 1.035 - m->progress.x : m->progress.x + 0.045;
            double braking = v * v / (2.0 * fmax(0.0003, room));
            double normalLimit = siri ? 77.0 : 105.0;
            if (braking > normalLimit) {
                double limit = fmin(siri ? 1750.0 : 2000.0, braking);
                double duration = fmin(h, fabs(v) / limit);
                double next = v - copysign(limit * duration, v);
                m->progress.x += 0.5 * (v + next) * duration;
                m->progress.a = (next - v) / h;
                m->progress.v = next;
            } else {
                double releaseMaxV = siri ? 4.4 : 6.0;
                if (gap * v > 0.0 && fabs(v) > releaseMaxV) {
                    releaseMaxV = fmin(siri ? 7.8 : 10.5, fabs(v));
                }
                DKDockAdvanceAxis(&m->progress, m->macroGoal, macroW, macroZ,
                                  releaseMaxV, normalLimit, drive, h);
            }
        }
        DKDockAdvanceAxis(&m->shell, shellGoal, m->held ? (siri ? 37.0 : 46.0) : (siri ? 14.0 : 17.0),
                          m->held ? 0.98 : 0.88, siri ? 56.0 : 76.0, siri ? 1500.0 : 2100.0,
                          m->held ? contactDrive : DKDockLimit(coast * m->releaseStrain * 0.017, -14.0, 14.0), h);

        f->originX = DKDockBlend(f->originX, m->grip, h, siri ? 0.065 : 0.043);
        double heldStrain = m->held ? (m->grabStrain + load) * handoff : 0.0;
        double rateWeight = handoff * fmin(1.0, fabs(load) * 4.0);
        double dynamicStrain = m->held ? -rateWeight * ((siri ? 0.075 : 0.105) * tanh(m->fingerVelocity / 650.0)
                                          + (siri ? 0.02 : 0.035) * tanh(m->fingerAcceleration / 8000.0)) : 0.0;
        strainGoal = DKDockLimit(heldStrain + dynamicStrain, -1.0, 1.0);
        f->strain = DKDockBlend(f->strain, strainGoal, h, m->held ? (siri ? 0.028 : 0.018) : (siri ? 0.096 : 0.078));
        double *samples[] = { &f->leftStrain, &f->centerStrain, &f->rightStrain };
        for (int i = 0; i < 3; ++i) {
            double distance = fabs(0.5 * i - f->originX);
            double weight = 0.16 + 0.84 * exp(-distance * distance / (siri ? 0.22 : 0.16));
            double tau = (siri ? 0.024 : 0.014) + distance * (siri ? 0.072 : 0.052);
            *samples[i] = DKDockBlend(*samples[i], f->strain * weight, h, tau);
        }
        iconGoal = m->shell.x - (siri ? 0.10 : 0.18) * f->strain;
        pillGoal = m->shell.x + (siri ? 0.10 : 0.15) * f->strain;
        DKDockAdvanceAxis(&m->icon, iconGoal, siri ? 33.0 : 40.0, 0.97, 85.0, 2400.0, 0.0, h);
        DKDockAdvanceAxis(&m->pill, pillGoal, siri ? 28.0 : 34.0, 0.93, 85.0, 2400.0, 0.0, h);
        f->highlightX = DKDockBlend(f->highlightX, f->originX, h, siri ? 0.050 : 0.031);
        f->directionBlend = DKDockBlend(f->directionBlend, directionGoal, h, directionTau);
    }
    f->progress = m->progress.x;
    f->velocity = m->progress.v;
    f->acceleration = m->progress.a;
    f->shellY = m->shell.x;
    f->shellVelocity = m->shell.v;
    f->shellAcceleration = m->shell.a;
    f->fingerY = m->rawY;
    f->fingerVelocity = m->fingerVelocity;
    f->fingerAcceleration = m->fingerAcceleration;
    f->iconLagY = 1.4 * tanh((m->icon.x - m->shell.x) / 1.4);
    f->pillLagY = 1.7 * tanh((m->pill.x - m->shell.x) / 1.7);
    f->highlight = DKDockLimit(0.78 * fabs(f->strain) + 0.15 * fabs(f->shellVelocity) / 45.0
                               + 0.07 * fabs(f->velocity) / 3.5, 0.0, 1.0);

    if (m->held && f->phase == DKDockReversing) {
        int macroLeads = handoff < 0.4 || fabs(m->macroGoal - f->progress) > 0.025;
        int turned = macroLeads ? m->direction * f->velocity < -0.015
                                : m->direction * f->shellVelocity > 0.02;
        if (turned) f->phase = DKDockTracking;
    }
    if (!m->held) {
        if (f->phase == DKDockCoasting && fabs(m->coastVelocity) < 75.0) f->phase = DKDockRebounding;
        if (f->phase == DKDockRebounding && fabs(f->progress - m->macroGoal) < 0.035
            && fabs(f->velocity) < 0.28 && fabs(f->shellY) < 0.42) f->phase = DKDockSettling;
    }
    int progressQuiet = DKDockAxisQuiet(m->progress, m->macroGoal,
                                        m->held ? 0.00016 : 0.00045,
                                        m->held ? 0.003 : 0.008);
    int shellQuiet = DKDockAxisQuiet(m->shell, shellGoal,
                                     m->held ? 0.003 : 0.008,
                                     m->held ? 0.045 : 0.085);
    int childrenQuiet = DKDockAxisQuiet(m->icon, iconGoal, m->held ? 0.003 : 0.008, m->held ? 0.045 : 0.085)
        && DKDockAxisQuiet(m->pill, pillGoal, m->held ? 0.003 : 0.008, m->held ? 0.045 : 0.085);
    double dirWeight = DKDockDirectionBlendVisibleWeight(f->progress);
    int directionQuiet = (!m->held && progressQuiet && dirWeight < 0.004)
        || fabs(f->directionBlend - directionGoal) < 0.0005;
    int opticsVisible = f->highlight > 0.004 || fabs(f->strain) > 0.004;
    int originQuiet = !opticsVisible
        || (fabs(f->originX - m->grip) < 0.0005 && fabs(f->highlightX - m->grip) < 0.0005);
    int strainQuiet = fabs(f->strain - strainGoal) < (m->held ? 0.0005 : 0.004);
    if (progressQuiet && shellQuiet && childrenQuiet && strainQuiet && directionQuiet && originQuiet
        && fabs(m->coastVelocity) < 0.15 && fabs(m->fingerVelocity) < 0.15) {
        double *samples[] = { &f->leftStrain, &f->centerStrain, &f->rightStrain };
        double edgeEps = m->held ? 0.0006 : 0.0045;
        int quiet = 1;
        for (int i = 0; i < 3; ++i) {
            double distance = 0.5 * i - m->grip;
            double final = strainGoal * (0.16 + 0.84 * exp(-distance * distance / (siri ? 0.22 : 0.16)));
            if (fabs(*samples[i] - final) > edgeEps) quiet = 0;
        }
        if (quiet) {
            f->settled = 1;
            if (m->held && f->phase == DKDockReversing) f->phase = DKDockTracking;
            if (!m->held) {
                double p = m->macroGoal;
                DKDockMotionReset(m, siri, p);
                m->frame.directionBlend = directionGoal;
                m->directionTarget = directionGoal;
            }
        }
    }
    return m->frame;
}

static inline DKDockFrame DKDockMotionStep(DKDockMotion *m, double realDt) {
    return DKDockMotionStepTimed(m, realDt, NAN);
}

/* --- DKDockMaterialGeometry.h --- */

typedef struct { double perspectiveX, offsetX, scaleY, shearY, offsetY; } DKDockGlassWarp;
typedef struct { double progress, shellY, width, centerY; } DKDisplayedDock;

static inline DKDockGlassWarp DKDockGlassProject(DKDockFrame frame, double width, double height, double yScale) {
    DKDockGlassWarp warp = {0, 0, 1, 0, 0};
    if (height <= 8.0 || width <= 1.0 || yScale <= 0.001) return warp;
    double visible = DKDockLimit((height - 8.0) / 18.0, 0.0, 1.0);
    double tl = DKDockEdgeOffset(frame, 0.0, 0), tr = DKDockEdgeOffset(frame, 1.0, 0);
    double bl = DKDockEdgeOffset(frame, 0.0, 1), br = DKDockEdgeOffset(frame, 1.0, 1);
    double tc = DKDockEdgeOffset(frame, 0.5, 0), bc = DKDockEdgeOffset(frame, 0.5, 1);
    double taper = DKDockLimit((bl - tl - br + tr) / (2.0 * height), -0.025, 0.025) * visible;
    warp.perspectiveX = 2.0 * taper / width;
    warp.offsetX = width * 0.5 * taper;
    warp.scaleY += visible * (bc - tc) / height;
    warp.shearY = visible * (tr + br - tl - bl) / (2.0 * width * yScale);
    warp.offsetY = visible * (tc + bc) / (2.0 * yScale);
    return warp;
}

static inline double DKDockClipContentLag(double buttonHeight, double top, double bottom, double lag) {
    double half = fmax(0.0, buttonHeight * 0.5 - 0.6);
    return DKDockLimit(lag, fmin(0.0, -half - top), fmax(0.0, half - bottom));
}

static inline DKDisplayedDock DKDockReadPresentation(DKDisplayedDock prev, DKDisplayedDock latest,
                                                    double shownWidth, double shownCenterY) {
    double dw = latest.width - prev.width, dy = latest.centerY - prev.centerY;
    double span = dw * dw + dy * dy;
    if (span < 1e-6 || !isfinite(shownWidth) || !isfinite(shownCenterY)) return latest;
    double t = DKDockLimit(((shownWidth - prev.width) * dw + (shownCenterY - prev.centerY) * dy) / span, 0.0, 1.0);
    DKDisplayedDock shown = {prev.progress + t * (latest.progress - prev.progress),
                             prev.shellY + t * (latest.shellY - prev.shellY), prev.width + t * dw, prev.centerY + t * dy};
    return shown;
}

/* --- DKFeedDockPresentation.h --- */

static inline int DKFeedDockControlAcceptsTouch(double alpha, double actualSpan) {
    return isfinite(alpha) && isfinite(actualSpan) && alpha >= 0.05 && actualSpan >= 6.0;
}

static inline int DKFeedDockControlAcceptsTouchWithHysteresis(double alpha, double actualSpan,
                                                              int previouslyInteractive) {
    if (!isfinite(alpha) || !isfinite(actualSpan)) return 0;
    if (previouslyInteractive) {
        return alpha >= 0.16 && actualSpan >= 18.0;
    }
    return alpha >= 0.24 && actualSpan >= 22.0;
}

typedef struct {
    double fillWhite;
    double fillAlpha;
    double rimAlpha;
} DKFeedDockLinePalette;

static inline DKFeedDockLinePalette DKFeedDockLinePaletteForPage(int light, double sheen) {
    double amount = isfinite(sheen) ? fmin(1.0, fmax(0.0, sheen)) : 0.0;
    DKFeedDockLinePalette palette = light
        ? (DKFeedDockLinePalette){0.06, 0.74, 0.14 + 0.14 * amount}
        : (DKFeedDockLinePalette){1.0, 0.82, 0.20 + 0.20 * amount};
    return palette;
}

/* --- FanqieX unscaled FQXFeedDockSlotView visual projection helper ---
   Projects DYe's button-local (iconScale, iconOffsetY, captionOffsetY, captionRelScale)
   plus grip-weighted iconLagY into FanqieX's unscaled overlay slot coordinates so
   visual geometry matches DYe to 0.01pt while preserving FanqieX's 3 display modes
   and custom Dock icon styles. */
typedef struct {
    double iconScale;
    double captionScale;
    double iconOffsetY;
    double captionOffsetY;
} FQXFeedSlotVisualLayout;

static inline FQXFeedSlotVisualLayout FQXProjectFeedSlotVisuals(double iconScale,
                                                                double iconBaseY,
                                                                double captionBaseY,
                                                                double captionRelScale,
                                                                double captionAlpha,
                                                                double baseScale,
                                                                double slotGripX,
                                                                double originX,
                                                                double iconLagY,
                                                                double capsuleHeight,
                                                                int hasCaption) {
    FQXFeedSlotVisualLayout out;
    double safeBase = (isfinite(baseScale) && baseScale > 0.05) ? baseScale : 1.0;
    double safeIcon = (isfinite(iconScale) && iconScale > 0.001) ? iconScale : 0.001;
    double safeRel = (isfinite(captionRelScale) && captionRelScale > 0.001) ? captionRelScale : 0.001;
    double screenIconScale = safeBase * safeIcon;
    double screenCapScale = safeIcon * safeRel;

    double iconY = hasCaption ? (iconBaseY * safeIcon * safeBase) : 0.0;
    double capY = hasCaption ? (captionBaseY * safeIcon * safeBase) : 0.0;
    if (hasCaption && captionAlpha > 0.01) {
        double minSafeCapY = iconY + 10.5 * screenIconScale + 5.2 * safeBase * screenCapScale;
        if (capY < minSafeCapY) capY = minSafeCapY;
    }

    double weight = 1.0 - 0.45 * fmin(1.0, fabs(slotGripX - originX));
    double rawLag = isfinite(iconLagY) ? (weight * iconLagY) : 0.0;
    double iconHalfH = 10.5 * screenIconScale;
    double top = iconY - iconHalfH;
    double bottom = iconY + iconHalfH;
    if (hasCaption && captionAlpha > 0.01) {
        double capHalfH = 5.5 * safeBase * screenCapScale;
        top = fmin(top, capY - capHalfH);
        bottom = fmax(bottom, capY + capHalfH);
    }
    double clampedLag = DKDockClipContentLag(fmax(24.0, capsuleHeight), top, bottom, rawLag);

    out.iconScale = screenIconScale;
    out.captionScale = screenCapScale;
    out.iconOffsetY = iconY + clampedLag;
    out.captionOffsetY = capY + clampedLag;
    return out;
}

/* --- Exact 4x4 projective transform composing (scaleX, scaleY) with DKDockGlassWarp ---
   Pivots the 3D liquid glass deformation around (pivotOffsetX, pivotOffsetY) relative to
   the target layer's center (default anchorPoint = (0.5, 0.5)) with zero perspective drift,
   so tabBar.layer.transform deforms the real UITabBar glass capsule directly on iOS 26/27.3
   and _feedContentOverlay.layer.transform stays in exact sub-pixel lockstep. */
typedef struct {
    double m11, m12, m13, m14;
    double m21, m22, m23, m24;
    double m31, m32, m33, m34;
    double m41, m42, m43, m44;
} FQXDockMatrix3D;

static inline FQXDockMatrix3D FQXComposeDockGlassMatrix3D(double totalSX,
                                                          double totalSY,
                                                          double pivotOffsetX,
                                                          double pivotOffsetY,
                                                          DKDockGlassWarp warp) {
    FQXDockMatrix3D m = {
        1, 0, 0, 0,
        0, 1, 0, 0,
        0, 0, 1, 0,
        0, 0, 0, 1
    };
    double sx = (isfinite(totalSX) && fabs(totalSX) > 1e-6) ? totalSX : 1.0;
    double sy = (isfinite(totalSY) && fabs(totalSY) > 1e-6) ? totalSY : 1.0;
    double ox = isfinite(pivotOffsetX) ? pivotOffsetX : 0.0;
    double oy = isfinite(pivotOffsetY) ? pivotOffsetY : 0.0;
    double pX = isfinite(warp.perspectiveX) ? warp.perspectiveX : 0.0;
    double tX = isfinite(warp.offsetX) ? warp.offsetX : 0.0;
    double wSY = (isfinite(warp.scaleY) && warp.scaleY > 0.25 && warp.scaleY < 2.5) ? warp.scaleY : 1.0;
    double shY = isfinite(warp.shearY) ? warp.shearY : 0.0;
    double tY = isfinite(warp.offsetY) ? warp.offsetY : 0.0;

    /* Guard perspective denominator m44 = 1 - pX * ox strictly positive */
    double pOx = pX * ox;
    if (pOx > 0.15) pOx = 0.15;
    if (pOx < -0.15) pOx = -0.15;

    double effShear = shY + oy * pX;
    m.m11 = sx * (1.0 + pOx);
    m.m12 = sy * effShear;
    m.m14 = pX;
    m.m22 = sy * wSY;
    m.m41 = sx * (tX - ox * pOx);
    m.m42 = sy * (tY + oy * (1.0 - wSY) - ox * effShear);
    m.m44 = 1.0 - pOx;
    return m;
}

#endif
