#ifndef FQX_LAYOUT_AND_SHEET_POLICY_H
#define FQX_LAYOUT_AND_SHEET_POLICY_H

#include <math.h>
#include <stddef.h>
#include "FQXBlurControl.h"

enum { FQXMaxCompactStripItems = 24 };

// Both keyboard edges are in window coordinates. A missing edge is NAN.
static inline double FQXDetachedComposerLift(double cardTop, double cardBottom, double safeTop,
                                             double notificationTop, double guideTop) {
    const double gap = 11.0;
    double top = fmin(notificationTop, guideTop);
    double lift = isfinite(top) ? fmax(0.0, cardBottom + gap - top) : gap;
    return fmin(lift, fmax(0.0, cardTop - safeTop - 4.0));
}

// A cold-start listener can inherit the portrait frame or a square with the short side.
static inline int FQXAudioEntryHasStaleSize(double width, double height,
                                           double containerWidth, double containerHeight) {
    return containerWidth > containerHeight && containerHeight > 0.0 &&
           fabs(width - containerHeight) <= 1.0 &&
           (fabs(height - containerWidth) <= 1.0 || fabs(height - containerHeight) <= 1.0);
}

typedef struct {
    double x;
    double y;
    double width;
    double height;
    int hidden;
} FQXCompactStripItem;

typedef struct {
    int valid;
    size_t count;
    size_t visibleCount;
    size_t hiddenCount;
    double contentWidth;
    int allowStripScroll;
    int resetContentOffset;
    FQXCompactStripItem items[FQXMaxCompactStripItems];
} FQXCompactStripPlan;

typedef struct {
    int allowNativeScroll;
    int allowVisibleStepPan;
    int redirectIndex;
    size_t visibleCount;
    size_t hiddenCount;
} FQXVisiblePagerPolicy;

static inline double FQXDramaCapsuleOuterHorizontalPad(double scale) {
    return round(fmax(8.0, fmin(16.0, 12.0 * scale)) * 2.0) / 2.0;
}

static inline double FQXDramaCompactedLeadingPad(double scale) {
    return ceil(FQXDramaCapsuleOuterHorizontalPad(scale)) + 2.0;
}

static inline int FQXShouldSuppressDramaScrollMask(int fitsInHeader, int glassEnabled) {
    return (glassEnabled && fitsInHeader) ? 1 : 0;
}

static inline double FQXResolveDramaItemAnchorX(double cellMinX,
                                                double cellWidth,
                                                int hasLabelCenter,
                                                double labelCenterX) {
    double fallback = cellMinX + cellWidth * 0.5;
    if (hasLabelCenter && isfinite(labelCenterX) && fabs(labelCenterX - fallback) <= 6.0) {
        return labelCenterX;
    }
    return fallback;
}

static inline double FQXDramaCapsulePillInsetY(double scale) {
    return (scale < 0.85) ? 2.5 : 3.0;
}

static inline double FQXDramaCapsulePillExtraWidth(double scale) {
    double padX = FQXDramaCapsuleOuterHorizontalPad(scale);
    double insetY = FQXDramaCapsulePillInsetY(scale);
    return fmax(6.0, (padX - insetY) * 2.0);
}

static inline double FQXDramaCapsuleCategoriesShiftY(double outerMinYInHeader,
                                                     double outerMaxYInHeader,
                                                     double headerMinY,
                                                     double headerMaxY,
                                                     double safeTopInHeader,
                                                     int scalePct) {
    if (!isfinite(outerMinYInHeader) || !isfinite(outerMaxYInHeader)) return 0.0;
    double minAllowedY = fmax(headerMinY + 1.0, safeTopInHeader + 1.0);
    double shift = 0.0;
    if (scalePct <= 100) {
        double maxAllowedY = headerMaxY - 1.0;
        if (outerMaxYInHeader > maxAllowedY + 0.5) {
            shift = maxAllowedY - outerMaxYInHeader;
        }
    }
    if (outerMinYInHeader + shift < minAllowedY - 0.5) {
        shift = minAllowedY - outerMinYInHeader;
    }
    return fabs(shift) > 0.5 ? (round(shift * 2.0) / 2.0) : 0.0;
}

static inline int FQXResolvePlaybackOptionsUserBlur(int followDock,
                                                    int optionBlurPercent,
                                                    int dockBlurPercent) {
    int opt = FQXBlurPercent(optionBlurPercent);
    if (!followDock) return opt;
    int dock = FQXBlurPercent(dockBlurPercent);
    return opt > dock ? opt : dock;
}

static inline int FQXResolveAudioMoreSheetBlur(int isAudioMoreSheet,
                                               int hasAudioMorePref,
                                               int audioMoreBlurPercent,
                                               int shareBlurPercent) {
    int share = FQXBlurPercent(shareBlurPercent);
    if (!isAudioMoreSheet) return share;
    if (hasAudioMorePref) return FQXBlurPercent(audioMoreBlurPercent);
    return share;
}

static inline int FQXShouldPromoteAudioMoreSheetMaterial(int isAudioMoreSheet,
                                                         int currentShareStyle,
                                                         int audioMoreBlurPercent) {
    return (isAudioMoreSheet && currentShareStyle == 0 && FQXBlurPercent(audioMoreBlurPercent) > 0) ? 1 : 0;
}

static inline int FQXSheetUsesHardwareBackdropFilter(int backdropFilterAvailable,
                                                     int reduceTransparency) {
    return (backdropFilterAvailable && !reduceTransparency) ? 1 : 0;
}

static inline int FQXSheetBlurAttachesInsideGlassContent(int gaussian) {
    return gaussian ? 0 : 1;
}

static inline FQXCompactStripPlan FQXPlanCompactHorizontalStripEx(const FQXCompactStripItem *raw,
                                                                  const int *visibleFlags,
                                                                  size_t count,
                                                                  double fallbackGap,
                                                                  int forceExactGap,
                                                                  double stripBoundsWidth,
                                                                  double currentOffsetX) {
    FQXCompactStripPlan plan = {0};
    if (!raw || !visibleFlags || count == 0 || count > FQXMaxCompactStripItems) return plan;

    double gap = -1.0;
    if (forceExactGap && isfinite(fallbackGap) && fallbackGap >= 0.0 && fallbackGap <= 36.0) {
        gap = fallbackGap;
    } else {
        for (size_t i = 0; i + 1 < count; ++i) {
            if (raw[i].width > 4.0 && raw[i + 1].width > 4.0) {
                double cand = raw[i + 1].x - (raw[i].x + raw[i].width);
                if (cand >= 4.0 && cand <= 36.0) {
                    gap = cand;
                    break;
                }
            }
        }
        if (gap < 0.0) gap = (fallbackGap >= 2.0 && fallbackGap <= 36.0) ? fallbackGap : 8.0;
    }

    double lead = (isfinite(raw[0].x) && raw[0].x >= 0.0 && raw[0].x <= 24.0) ? raw[0].x : 0.0;
    double cursor = lead;
    int placedAny = 0;

    for (size_t i = 0; i < count; ++i) {
        int show = visibleFlags[i] != 0 && raw[i].width > 2.0;
        if (show) {
            if (placedAny) cursor += gap;
            double itemX = round(cursor * 2.0) / 2.0;
            double itemW = round(raw[i].width * 2.0) / 2.0;
            plan.items[i].x = itemX;
            plan.items[i].y = raw[i].y;
            plan.items[i].width = itemW;
            plan.items[i].height = raw[i].height;
            plan.items[i].hidden = 0;
            cursor = itemX + itemW;
            placedAny = 1;
            plan.visibleCount++;
        } else {
            plan.items[i].x = cursor;
            plan.items[i].y = raw[i].y;
            plan.items[i].width = 0.1;
            plan.items[i].height = raw[i].height > 1.0 ? raw[i].height : 1.0;
            plan.items[i].hidden = 1;
            plan.hiddenCount++;
        }
    }

    plan.valid = 1;
    plan.count = count;
    plan.contentWidth = plan.visibleCount > 0 ? fmax(1.0, cursor + lead) : 1.0;
    plan.allowStripScroll = (stripBoundsWidth > 20.0 && plan.contentWidth > stripBoundsWidth + 2.0) ? 1 : 0;
    double maxOffset = plan.allowStripScroll ? fmax(0.0, plan.contentWidth - stripBoundsWidth) : 0.0;
    plan.resetContentOffset = (!isfinite(currentOffsetX) ||
                               currentOffsetX < -0.5 ||
                               currentOffsetX > maxOffset + 0.5 ||
                               (!plan.allowStripScroll && fabs(currentOffsetX) > 0.5)) ? 1 : 0;
    return plan;
}

static inline FQXCompactStripPlan FQXPlanCompactHorizontalStrip(const FQXCompactStripItem *raw,
                                                                const int *visibleFlags,
                                                                size_t count,
                                                                double fallbackGap,
                                                                double stripBoundsWidth,
                                                                double currentOffsetX) {
    return FQXPlanCompactHorizontalStripEx(raw, visibleFlags, count, fallbackGap, 0, stripBoundsWidth, currentOffsetX);
}

static inline FQXVisiblePagerPolicy FQXEvaluateVisiblePagerPolicy(size_t totalCount,
                                                                  unsigned int visibleMask,
                                                                  int masterVisible,
                                                                  int currentIndex) {
    FQXVisiblePagerPolicy policy = {0, 0, -1, 0, 0};
    if (totalCount == 0 || totalCount > FQXMaxCompactStripItems) return policy;

    int firstVisible = -1;
    for (size_t i = 0; i < totalCount; ++i) {
        if ((visibleMask >> i) & 1u) {
            if (firstVisible < 0) firstVisible = (int)i;
            policy.visibleCount++;
        } else {
            policy.hiddenCount++;
        }
    }

    policy.allowNativeScroll = (masterVisible && policy.visibleCount >= 2 && policy.hiddenCount == 0) ? 1 : 0;
    policy.allowVisibleStepPan = (masterVisible && policy.visibleCount >= 2 && policy.hiddenCount > 0) ? 1 : 0;

    if (masterVisible && firstVisible >= 0 && currentIndex >= 0 && (size_t)currentIndex < totalCount) {
        if (!((visibleMask >> (unsigned int)currentIndex) & 1u)) {
            policy.redirectIndex = firstVisible;
        }
    }
    return policy;
}

static inline int FQXStepVisiblePagerIndex(size_t totalCount,
                                           unsigned int visibleMask,
                                           int currentIndex,
                                           int step) {
    if (totalCount < 2 || totalCount > FQXMaxCompactStripItems || step == 0 || currentIndex < 0) return -1;

    int visible[FQXMaxCompactStripItems];
    size_t visCount = 0;
    int curPos = -1;
    for (size_t i = 0; i < totalCount; ++i) {
        if ((visibleMask >> i) & 1u) {
            if ((int)i == currentIndex) curPos = (int)visCount;
            visible[visCount++] = (int)i;
        }
    }
    if (visCount < 2) return -1;

    if (curPos >= 0) {
        int nextPos = curPos + (step > 0 ? 1 : -1);
        if (nextPos >= 0 && (size_t)nextPos < visCount) return visible[nextPos];
        return -1;
    }

    if (step > 0) {
        for (size_t i = 0; i < visCount; ++i) {
            if (visible[i] > currentIndex) return visible[i];
        }
    } else {
        for (size_t i = visCount; i > 0; --i) {
            if (visible[i - 1] < currentIndex) return visible[i - 1];
        }
    }
    return -1;
}

static inline int FQXShouldHideHistoryEdgeMask(int isRightMask,
                                               int showFilter,
                                               int showEdit,
                                               int allowStripScroll,
                                               int anyLeftVisible) {
    if (!anyLeftVisible || !allowStripScroll) return 1;
    if (isRightMask && !showFilter && !showEdit) return 1;
    return 0;
}

static inline int FQXShouldUnlockShortVideoDanmaku(int unlockOptionEnabled,
                                                   int isInListenMode,
                                                   int isTeenagerMode) {
    return (unlockOptionEnabled && !isInListenMode && !isTeenagerMode) ? 1 : 0;
}

static inline int FQXShouldRunShelfTabTapRecovery(int reflowApplied,
                                                  double cellX,
                                                  double layoutX,
                                                  double cellWidth,
                                                  double layoutWidth) {
    if (reflowApplied) return 1;
    if (!isfinite(cellX) || !isfinite(layoutX) || !isfinite(cellWidth) || !isfinite(layoutWidth)) return 0;
    if (fabs(cellX - layoutX) > 1.0 || fabs(cellWidth - layoutWidth) > 1.0) return 1;
    return 0;
}

static inline int FQXShouldCaptureHistorySavedFrame(double width, double height) {
    return (isfinite(width) && isfinite(height) && width >= 40.0 && height >= 16.0) ? 1 : 0;
}

static inline double FQXResolveHistoryExpandedWidth(double baseWidth,
                                                    double currentWidth,
                                                    double desiredWidth) {
    if (!isfinite(baseWidth) || !isfinite(currentWidth) || !isfinite(desiredWidth)) return 0.0;
    if (baseWidth < 40.0 || desiredWidth <= baseWidth + 2.0) return 0.0;
    double target = round(desiredWidth);
    if (fabs(currentWidth - target) <= 0.5) return 0.0;
    return target;
}

static inline int FQXShouldRunHistoryFullSync(int inFlight,
                                              int isViewLoaded,
                                              double vcWidth,
                                              double vcHeight,
                                              int isReentrantSublayoutHook) {
    if (inFlight || !isViewLoaded || isReentrantSublayoutHook) return 0;
    if (!isfinite(vcWidth) || !isfinite(vcHeight) || vcWidth < 180.0 || vcHeight < 180.0) return 0;
    return 1;
}

static inline int FQXShouldRunDramaCapsuleFullSync(int isMainThread,
                                                   int inFlight,
                                                   int hasWindow,
                                                   int glassEnabled,
                                                   int isScrollMaskKVO) {
    if (!isMainThread || inFlight || isScrollMaskKVO) return 0;
    if (glassEnabled && !hasWindow) return 0;
    return 1;
}

static inline int FQXShouldCommitDramaCompactVisMask(int resolvedHeaderOwner,
                                                     unsigned int prevMask,
                                                     unsigned int nextMask,
                                                     int hasPrevMask) {
    if (!resolvedHeaderOwner && hasPrevMask) return 0;
    if (!hasPrevMask) return 1;
    return (prevMask != nextMask) ? 1 : 0;
}

static inline int FQXShouldSuppressDockFeedbackGenerator(int bottomHapticsEnabled,
                                                         int belongsToDockView,
                                                         int hasSpecificNonDockView,
                                                         int dockTouchActive) {
    if (bottomHapticsEnabled) return 0;
    if (belongsToDockView) return 1;
    if (!hasSpecificNonDockView && dockTouchActive) return 1;
    return 0;
}

static inline void FQXComputeMineFoldFirstPageBandY(double cardMinY,
                                                    double cardMaxY,
                                                    int hasDots,
                                                    double dotsMinY,
                                                    int hasAttachment,
                                                    int hasAttachRect,
                                                    double attachMinY,
                                                    double attachmentHeight,
                                                    double itemHeight,
                                                    double radius,
                                                    double *outBandMinY,
                                                    double *outBandHeight) {
    if (!outBandMinY || !outBandHeight) return;
    *outBandMinY = cardMinY;
    *outBandHeight = 0.0;
    if (!isfinite(cardMinY) || !isfinite(cardMaxY) || cardMaxY <= cardMinY || !isfinite(radius) || radius <= 0.0) {
        return;
    }
    if (!hasAttachment) {
        double centerY = (cardMinY + cardMaxY) * 0.5;
        if (hasDots && isfinite(dotsMinY)) {
            centerY = fmin(centerY, dotsMinY - radius - 2.0);
        }
        if (centerY >= cardMinY + radius) {
            *outBandMinY = centerY - radius;
            *outBandHeight = radius * 2.0;
        }
        return;
    }
    double ceilingY = cardMaxY;
    if (hasDots && isfinite(dotsMinY) && dotsMinY > cardMinY) {
        ceilingY = fmin(ceilingY, dotsMinY);
    }
    if (hasAttachRect && isfinite(attachMinY) && attachMinY > cardMinY + 24.0) {
        ceilingY = fmin(ceilingY, attachMinY);
    }
    if (isfinite(attachmentHeight) && attachmentHeight > 0.5) {
        if (isfinite(itemHeight) && itemHeight > 20.0) {
            ceilingY = fmin(ceilingY, itemHeight + 6.0);
        } else if (!hasAttachRect) {
            double estBase = (hasDots && isfinite(dotsMinY) && dotsMinY > cardMinY) ? fmin(cardMaxY, dotsMinY) : cardMaxY;
            double estCeiling = estBase - attachmentHeight - 6.0;
            if (estCeiling > cardMinY + 24.0) {
                ceilingY = fmin(ceilingY, estCeiling);
            }
        }
    }
    double zoneTop = fmax(cardMinY, 0.0);
    double minNeeded = (isfinite(itemHeight) && itemHeight > 20.0) ? itemHeight : 32.0;
    double zoneBottom = ceilingY - 2.0;
    if (zoneBottom - zoneTop < minNeeded) {
        zoneBottom = ceilingY;
    }
    if (zoneBottom - zoneTop >= minNeeded) {
        *outBandMinY = zoneTop;
        *outBandHeight = zoneBottom - zoneTop;
    } else {
        *outBandMinY = zoneTop;
        *outBandHeight = 0.0;
    }
}

static inline int FQXShouldHideShelfFavoritesExtraCell(int showHistoryCard,
                                                       long long addCellStyle) {
    /* Verified in SSVideoCollectEmptyCell (-updateWithCellStyle:uiConfigParams:) and
       SSVideoCollectViewModel (-addCellStyleString):
       style 0 = bookshelf_more_history ("查看短剧浏览历史");
       style 1 = video_goto_bookstore ("前往首页"). */
    return (!showHistoryCard && addCellStyle == 0) ? 1 : 0;
}

static inline int FQXShouldShowDramaDanmakuButton(int showDanmakuButton,
                                                  int hostWantsDanmaku) {
    return (showDanmakuButton && hostWantsDanmaku) ? 1 : 0;
}

static inline int FQXShouldShowDramaAuthorDeclaration(int showAuthorDeclaration,
                                                      int hostWantsAiUsage) {
    return (showAuthorDeclaration && hostWantsAiUsage) ? 1 : 0;
}

static inline unsigned long long FQXResolveDramaAboveProgressDistributionType(int showOriginalNovel,
                                                                              unsigned long long hostDistributionType) {
    /* Verified in SSShortVideoAboveProgressViewManager -decideDistributionType & -distributionViewDidClick:
       distributionType == 3 is exclusively the Original Book ("原著《...》") bar above the progress bar.
       Non-book bars (1 = series/观看完整漫剧, 2 = recommend/game, 4 = playlist, 6/14 = follow update, 9 = same kind)
       remain unaffected. */
    if (!showOriginalNovel && hostDistributionType == 3ULL) {
        return 0ULL;
    }
    return hostDistributionType;
}

static inline int FQXShouldShowDramaOriginalNovelEntry(int showOriginalNovel,
                                                       int hostWantsEntry) {
    return (showOriginalNovel && hostWantsEntry) ? 1 : 0;
}

enum {
    FQXLegacyAdDefaultOptionsMask = 0x57FFFu,
    FQXLegacyAdBookstorePopupBit  = (1u << 6),  /* 0x00040: 书城广告和浮层 */
    FQXLegacyAdAudioPatchBit      = (1u << 7),  /* 0x00080: 听书贴片广告 */
    FQXLegacyAdAudioInfoFlowBit   = (1u << 8),  /* 0x00100: 听书信息流广告 */
    FQXLegacyAdDramaFeedBit       = (1u << 9),  /* 0x00200: 短剧和视频信息流广告 */
    FQXLegacyAdDramaPatchBit      = (1u << 10), /* 0x00400: 短剧和视频贴片广告 */
    FQXLegacyAdWelfarePendantBit  = (1u << 17), /* 0x20000: 隐藏金币和福利挂件 */
};

static inline unsigned int FQXEffectiveLegacyAdOptionsMask(int hasStoredMask,
                                                           unsigned int storedMask) {
    return hasStoredMask ? storedMask : (unsigned int)FQXLegacyAdDefaultOptionsMask;
}

static inline int FQXShouldBlockShortVideoFeedAd(int hasLegacyMask,
                                                 unsigned int legacyMask) {
    unsigned int effective = FQXEffectiveLegacyAdOptionsMask(hasLegacyMask, legacyMask);
    return (effective & FQXLegacyAdDramaFeedBit) != 0u ? 1 : 0;
}

static inline int FQXShouldBlockShortVideoPatchAd(int hasLegacyMask,
                                                  unsigned int legacyMask) {
    unsigned int effective = FQXEffectiveLegacyAdOptionsMask(hasLegacyMask, legacyMask);
    return (effective & FQXLegacyAdDramaPatchBit) != 0u ? 1 : 0;
}

static inline int FQXShouldBlockBookstoreAndPopupAd(int hasLegacyMask,
                                                    unsigned int legacyMask) {
    unsigned int effective = FQXEffectiveLegacyAdOptionsMask(hasLegacyMask, legacyMask);
    return (effective & FQXLegacyAdBookstorePopupBit) != 0u ? 1 : 0;
}

static inline int FQXShouldBlockAudioAdsAndDurationGate(int hasLegacyMask,
                                                        unsigned int legacyMask,
                                                        int audioAdsSpecialEnabled) {
    if (audioAdsSpecialEnabled) return 1;
    unsigned int effective = FQXEffectiveLegacyAdOptionsMask(hasLegacyMask, legacyMask);
    return (effective & (FQXLegacyAdAudioPatchBit | FQXLegacyAdAudioInfoFlowBit)) != 0u ? 1 : 0;
}

static inline int FQXShouldSuppressWelfareListenPendant(int hasLegacyMask,
                                                        unsigned int legacyMask,
                                                        int listenPendantEnabled) {
    if (listenPendantEnabled) return 1;
    unsigned int effective = FQXEffectiveLegacyAdOptionsMask(hasLegacyMask, legacyMask);
    return (effective & FQXLegacyAdWelfarePendantBit) != 0u ? 1 : 0;
}

static inline int FQXShouldSuppressReaderAudioDurationPendant(int hasLegacyMask,
                                                              unsigned int legacyMask,
                                                              int listenPendantEnabled,
                                                              int audioAdsSpecialEnabled) {
    if (FQXShouldSuppressWelfareListenPendant(hasLegacyMask, legacyMask, listenPendantEnabled)) {
        return 1;
    }
    return FQXShouldBlockAudioAdsAndDurationGate(hasLegacyMask, legacyMask, audioAdsSpecialEnabled);
}

static inline int FQXShouldForceDisableAudioPlayIntercept(int hasLegacyMask,
                                                          unsigned int legacyMask,
                                                          int audioAdsSpecialEnabled,
                                                          int isRemoteOrResumeSource) {
    if (isRemoteOrResumeSource) return 1;
    return FQXShouldBlockAudioAdsAndDurationGate(hasLegacyMask, legacyMask, audioAdsSpecialEnabled);
}

static inline int FQXVideoBackdropSameRect(double x1, double y1, double w1, double h1,
                                           double x2, double y2, double w2, double h2,
                                           double tol) {
    if (!isfinite(x1) || !isfinite(y1) || !isfinite(w1) || !isfinite(h1) ||
        !isfinite(x2) || !isfinite(y2) || !isfinite(w2) || !isfinite(h2) || tol < 0.0) {
        return 0;
    }
    return (fabs(x1 - x2) <= tol &&
            fabs(y1 - y2) <= tol &&
            fabs((x1 + w1) - (x2 + w2)) <= tol &&
            fabs((y1 + h1) - (y2 + h2)) <= tol) ? 1 : 0;
}

static inline int FQXVideoBackdropMatchesViewport(double candX, double candY, double candW, double candH,
                                                  double vpX, double vpY, double vpW, double vpH) {
    if (vpW <= 0.0 || vpH <= 0.0 || candW <= 0.0 || candH <= 0.0) return 0;
    if (FQXVideoBackdropSameRect(candX, candY, candW, candH, vpX, vpY, vpW, vpH, 0.75)) return 1;
    /* Host refreshCoverImageView sizes portrait posters with aspect-fill overscan centered
       on the unexpanded viewport (e.g. (-24, 0, 488, 867) over (0, 0, 440, 867)). Matching
       centered overscan ensures coverImageView shares TTMetalView's exact full-screen anchor. */
    double candMidX = candX + candW * 0.5;
    double candMidY = candY + candH * 0.5;
    double vpMidX = vpX + vpW * 0.5;
    double vpMidY = vpY + vpH * 0.5;
    return (candW >= vpW - 1.5 &&
            candH >= vpH - 1.5 &&
            fabs(candMidX - vpMidX) <= 1.5 &&
            fabs(candMidY - vpMidY) <= 1.5) ? 1 : 0;
}

static inline int FQXShouldUseCachedSingleSeriesTrayHeight(double trayH,
                                                           double trayW,
                                                           double trayMaxY,
                                                           double canvasW,
                                                           double canvasMaxY) {
    if (!isfinite(trayH) || !isfinite(trayW) || !isfinite(trayMaxY) ||
        !isfinite(canvasW) || !isfinite(canvasMaxY)) {
        return 0;
    }
    return (trayH >= 44.0 && trayH <= 110.0 &&
            fabs(trayW - canvasW) <= 0.75 &&
            fabs(trayMaxY - canvasMaxY) <= 0.75) ? 1 : 0;
}

static inline int FQXEvaluatePinchCleanTransition(int currentlyClean,
                                                  double scale,
                                                  double velocity) {
    if (!isfinite(scale) || !isfinite(velocity)) return 0;
    int spread = (scale >= 1.10) || (scale > 1.03 && velocity > 0.35);
    int shrink = (scale <= 0.90) || (scale < 0.97 && velocity < -0.35);
    if (!currentlyClean && spread) return 1;
    if (currentlyClean && shrink) return -1;
    return 0;
}

static inline int FQXShouldApplyPinchCleanToIncomingCell(int featureEnabled,
                                                         int sessionClean,
                                                         int isPortraitWindow,
                                                         int isFullscreenPlayer) {
    return (featureEnabled && sessionClean && isPortraitWindow && !isFullscreenPlayer) ? 1 : 0;
}

static inline int FQXShouldKeepSharedChromeMaskedOnCellDepart(int featureEnabled,
                                                              int sessionClean,
                                                              int feedDisappearing) {
    return (featureEnabled && sessionClean && !feedDisappearing) ? 1 : 0;
}

static inline int FQXShouldHideEpisodePanelAdaptations(int hideAdaptations) {
    return hideAdaptations ? 1 : 0;
}

static inline int FQXShouldHideEpisodePanelSameSeries(int hideSameSeries) {
    return hideSameSeries ? 1 : 0;
}

static inline int FQXShouldHideEpisodePanelRecommend(int hideRecommend) {
    return hideRecommend ? 1 : 0;
}

/* Audiobook half-sheet glass/blur policy (covers all 7 audiobook sheets + More panel). */
static inline int FQXResolveAudioSheetMaterial(int hasAudioSheetPref,
                                               int rawAudioSheetMaterial,
                                               int rawShareMaterial,
                                               int audioSheetBlurPercent) {
    int style = hasAudioSheetPref ? rawAudioSheetMaterial : 1; /* Default: Liquid Glass (1) */
    if (style == 3) style = 0;
    if (style != 0 && style != 1 && style != 2 && style != 4) style = 1;
    if (!hasAudioSheetPref && rawShareMaterial == 4) {
        style = 4;
    }
    if (style == 0 && FQXBlurPercent(audioSheetBlurPercent) > 0 && !hasAudioSheetPref) {
        style = 1;
    }
    return style;
}

static inline int FQXResolveAudioSheetBlur(int hasAudioSheetBlur,
                                           int rawAudioSheetBlur,
                                           int hasLegacyMoreBlur,
                                           int rawLegacyMoreBlur) {
    if (hasAudioSheetBlur) return FQXBlurPercent(rawAudioSheetBlur);
    if (hasLegacyMoreBlur) return FQXBlurPercent(rawLegacyMoreBlur);
    return 0;
}

static inline int FQXAudioSheetCardGeometryValid(double cardMinY,
                                                 double cardMaxY,
                                                 double cardWidth,
                                                 double cardHeight,
                                                 double winWidth,
                                                 double winHeight) {
    if (!isfinite(cardMinY) || !isfinite(cardMaxY) || !isfinite(cardWidth) ||
        !isfinite(cardHeight) || !isfinite(winWidth) || !isfinite(winHeight)) {
        return 0;
    }
    if (winWidth < 200.0 || winHeight < 300.0) return 0;
    return (cardWidth >= winWidth - 64.0 &&
            cardHeight >= 120.0 &&
            cardHeight <= winHeight - 16.0 &&
            cardMinY >= 16.0 &&
            cardMaxY >= winHeight - 88.0) ? 1 : 0;
}

static inline int FQXAudioSheetCardUsesFloatingCorners(double cardMaxY,
                                                       double cardWidth,
                                                       double winWidth,
                                                       double winHeight) {
    if (!isfinite(cardMaxY) || !isfinite(cardWidth) || !isfinite(winWidth) || !isfinite(winHeight)) {
        return 0;
    }
    return (cardMaxY < winHeight - 10.0 && cardWidth < winWidth - 8.0) ? 1 : 0;
}

/* Guard against false-positive styling of the main audiobook player body
   (FQRJXCategoryListContainerView / SSNestedContainerScrollView) as a half-sheet. */
static inline int FQXAudioSheetCandidateIsMainPlayer(int isScrollView,
                                                     int isCategoryContainer,
                                                     int containsMainPlayerControls) {
    return (isScrollView || isCategoryContainer || containsMainPlayerControls) ? 1 : 0;
}

/* Context-aware comment sheet material & blur resolution:
   When the audiobook player is active, chapter comments ("章评") follow
   AudioSheetMaterial / AudioSheetBlur even if CommentMaterialStyle is Native (0).
   Outside the audiobook player, Reader & Short Drama comments follow CommentMaterialStyle / CommentBlur. */
static inline int FQXResolveEffectiveCommentMaterialForContext(int glassDisabled,
                                                               int commentMaterialStyle,
                                                               int inAudioPlayer,
                                                               int audioSheetMaterialStyle) {
    if (glassDisabled) return 0;
    int style = inAudioPlayer ? audioSheetMaterialStyle : commentMaterialStyle;
    if (style == 3) style = 0;
    if (inAudioPlayer) {
        if (style != 0 && style != 1 && style != 2 && style != 4) style = 1;
    } else {
        if (style != 0 && style != 1 && style != 2 && style != 4) style = 0;
    }
    return style;
}

static inline int FQXResolveEffectiveCommentBlurForContext(int inAudioPlayer,
                                                           int audioSheetBlurPercent,
                                                           int commentBlurPercent) {
    return FQXBlurPercent(inAudioPlayer ? audioSheetBlurPercent : commentBlurPercent);
}

/* Neutral surface cleanup classification inside audiobook secondary half-sheets:
   0 = Keep (colored accents, hairlines, tiny icons/checkboxes)
   1 = ClearTransparent (containers, bars, full/medium white panels, plain wrappers)
   2 = TranslucentChip (rounded secondary tiles/pills/segmented buttons without solid white box) */
enum {
    FQXAudioSheetViewActionKeep = 0,
    FQXAudioSheetViewActionClearTransparent = 1,
    FQXAudioSheetViewActionTranslucentChip = 2,
};

static inline int FQXClassifyAudioSheetNeutralView(int isContainerClass,
                                                   int isNeutralBg,
                                                   int isPureSheetSurface,
                                                   int isRoundedOrButton,
                                                   int isButtonOrControl,
                                                   int hasVisibleBorder,
                                                   double width,
                                                   double height,
                                                   double sheetWidth,
                                                   double sheetHeight) {
    (void)sheetHeight;
    if (isContainerClass) return FQXAudioSheetViewActionClearTransparent;
    if (!isNeutralBg) return FQXAudioSheetViewActionKeep;
    if (!isfinite(width) || !isfinite(height) || !isfinite(sheetWidth) || sheetWidth <= 0.0) {
        return FQXAudioSheetViewActionKeep;
    }
    if (width < 12.0 || height < 12.0) return FQXAudioSheetViewActionKeep;
    if (width <= 26.0 && height <= 26.0) return FQXAudioSheetViewActionKeep;
    if (isRoundedOrButton &&
        width >= 36.0 && width <= sheetWidth - 12.0 &&
        height >= 24.0 && height <= 116.0) {
        if (!isPureSheetSurface) {
            return FQXAudioSheetViewActionTranslucentChip;
        }
        if (width < sheetWidth * 0.72 && height <= 96.0 &&
            (isButtonOrControl || hasVisibleBorder)) {
            return FQXAudioSheetViewActionTranslucentChip;
        }
        return FQXAudioSheetViewActionClearTransparent;
    }
    return FQXAudioSheetViewActionClearTransparent;
}

/* Calibrated reference video palette (YouTube pill bar white-balanced against #FFFFFF play glyph):
   - VideoBase (non-glass): silky matte cool porcelain off-white (#EEEDF0), non-Liquid-Glass & non-Blur.
   - RoseMistGlass (粉雾玻璃): true translucent iOS 26 UIGlassEffect (Clear) carrying the exact same
     cool-pearl-blush base tint (#EEE8EC @ 42% alpha) + translucent 5-stop sakura-rose (#E0A6B6 ->
     #DFB6C1 -> #E2D3D8 -> #E2E1E4 -> #DFDEE2) selected pill so refraction stays live.
   - SoftRoseMist (柔性粉雾): silky matte diagonal rose-blush -> misty rose-pearl -> cool pearl pill. */
enum {
    FQXDockMaterialModeNewGlass = 0,
    FQXDockMaterialModeLegacyGlass = 1,
    FQXDockMaterialModeFrostedGlass = 2,
    FQXDockMaterialModeIOS18Gaussian = 3,
    FQXDockMaterialModeVideoBase = 4,
    FQXDockMaterialModeRoseMistGlass = 5,
};

enum {
    FQXSelectionTintStyleDefault = 0,
    FQXSelectionTintStyleSoftRoseMist = 1,
    FQXSelectionTintStyleVideoBlush = 1,
    FQXSelectionTintStyleRoseMistGlass = 2,
};

enum {
    FQXDramaButtonSurfaceDefaultGlass = 0,
    FQXDramaButtonSurfaceVideoBase = 1,
    FQXDramaButtonSurfaceRoseMistGlass = 2,
};

typedef struct {
    double r;
    double g;
    double b;
    double a;
} FQXRGBAColor;

static inline FQXRGBAColor FQXVideoBaseSurfaceFillColor(void) {
    FQXRGBAColor c = {238.0 / 255.0, 237.0 / 255.0, 240.0 / 255.0, 0.965};
    return c;
}

static inline FQXRGBAColor FQXVideoBaseSurfaceBorderColor(void) {
    FQXRGBAColor c = {210.0 / 255.0, 209.0 / 255.0, 214.0 / 255.0, 0.72};
    return c;
}

static inline FQXRGBAColor FQXRoseMistGlassBaseTintColor(void) {
    FQXRGBAColor c = {238.0 / 255.0, 232.0 / 255.0, 236.0 / 255.0, 0.42};
    return c;
}

static inline FQXRGBAColor FQXRoseMistGlassBaseBorderColor(void) {
    FQXRGBAColor c = {220.0 / 255.0, 198.0 / 255.0, 208.0 / 255.0, 0.50};
    return c;
}

static inline FQXRGBAColor FQXVideoInkColor(double alpha) {
    FQXRGBAColor c = {20.0 / 255.0, 19.0 / 255.0, 22.0 / 255.0, alpha};
    return c;
}

static inline FQXRGBAColor FQXVideoSelectedPillFallbackColor(void) {
    FQXRGBAColor c = {225.0 / 255.0, 185.0 / 255.0, 197.0 / 255.0, 0.96};
    return c;
}

static inline FQXRGBAColor FQXRoseMistGlassSelectedFallbackColor(void) {
    FQXRGBAColor c = {224.0 / 255.0, 170.0 / 255.0, 185.0 / 255.0, 0.48};
    return c;
}

static inline int FQXNormalizeDockMaterialMode(int rawMode) {
    return (rawMode >= FQXDockMaterialModeNewGlass && rawMode <= FQXDockMaterialModeRoseMistGlass)
        ? rawMode : FQXDockMaterialModeNewGlass;
}

static inline int FQXDockMaterialUsesGlass(int mode) {
    int m = FQXNormalizeDockMaterialMode(mode);
    return (m == FQXDockMaterialModeNewGlass ||
            m == FQXDockMaterialModeLegacyGlass ||
            m == FQXDockMaterialModeFrostedGlass ||
            m == FQXDockMaterialModeRoseMistGlass) ? 1 : 0;
}

static inline int FQXDockMaterialUsesVideoLightBase(int mode) {
    int m = FQXNormalizeDockMaterialMode(mode);
    return (m == FQXDockMaterialModeVideoBase ||
            m == FQXDockMaterialModeRoseMistGlass) ? 1 : 0;
}

static inline int FQXDockMaterialUsesBlur(int mode, int blurPercent) {
    int m = FQXNormalizeDockMaterialMode(mode);
    if (m == FQXDockMaterialModeVideoBase) return 0; /* Video base is strictly non-glass & non-blur */
    if (m == FQXDockMaterialModeIOS18Gaussian) return 1;
    return FQXBlurPercent(blurPercent) > 0 ? 1 : 0;
}

static inline int FQXNormalizeSelectionTintStyle(int rawStyle) {
    if (rawStyle == FQXSelectionTintStyleSoftRoseMist ||
        rawStyle == FQXSelectionTintStyleRoseMistGlass) {
        return rawStyle;
    }
    return FQXSelectionTintStyleDefault;
}

static inline int FQXNormalizeDramaButtonSurfaceStyle(int rawStyle) {
    if (rawStyle == FQXDramaButtonSurfaceVideoBase ||
        rawStyle == FQXDramaButtonSurfaceRoseMistGlass) {
        return rawStyle;
    }
    return FQXDramaButtonSurfaceDefaultGlass;
}

static inline int FQXResolveSplitSelectionTintStyle(int hasSpecificPref,
                                                    int rawSpecificStyle,
                                                    int hasLegacyPref,
                                                    int rawLegacyStyle) {
    if (hasSpecificPref) return FQXNormalizeSelectionTintStyle(rawSpecificStyle);
    if (hasLegacyPref) return FQXNormalizeSelectionTintStyle(rawLegacyStyle);
    return FQXSelectionTintStyleDefault;
}

static inline int FQXEffectiveSelectionTintStyle(int storedSelectionStyle,
                                                 int surfaceIsRoseMistGlass) {
    int sel = FQXNormalizeSelectionTintStyle(storedSelectionStyle);
    if (sel != FQXSelectionTintStyleDefault) return sel;
    return surfaceIsRoseMistGlass ? FQXSelectionTintStyleRoseMistGlass : FQXSelectionTintStyleDefault;
}

/* Naloia custom icons (and hollow outline mode) stay pure borderless glyphs;
   original/stock right-rail Like/Collect/Comment/Share buttons receive Liquid Glass
   (or the configured Drama button surface) when glass is enabled. */
static inline int FQXShouldApplyDramaActionSurfaceOverlay(int glassEnabled,
                                                          int naloiaEnabled,
                                                          int outlineEnabled) {
    if (!glassEnabled) return 0;
    if (naloiaEnabled) return 0;
    if (outlineEnabled) return 0;
    return 1;
}

enum {
    FQXDockIconStyleDefault = 0,
    FQXDockIconStyleInstagram = 1,
    FQXDockIconStyleBilibili = 2,
    FQXDockIconStyleTikTok = 3,
};

static inline int FQXNormalizeDockIconStyle(int rawStyle) {
    return (rawStyle >= FQXDockIconStyleDefault && rawStyle <= FQXDockIconStyleTikTok)
        ? rawStyle : FQXDockIconStyleDefault;
}

static inline int FQXShouldSuppressAudioNavCoinOrReward(int hasLegacyMask,
                                                        unsigned int legacyMask,
                                                        int listenPendantEnabled,
                                                        int audioAdsSpecialEnabled) {
    return FQXShouldSuppressReaderAudioDurationPendant(
        hasLegacyMask, legacyMask, listenPendantEnabled, audioAdsSpecialEnabled);
}

static inline int FQXShelfAdaptationTextMatches(int hasAdaptationHeading,
                                                int hasAdaptedFromNovel,
                                                int hasVideoCue) {
    if (hasAdaptationHeading) return 1;
    return (hasAdaptedFromNovel && hasVideoCue) ? 1 : 0;
}

static inline int FQXShouldUseDarkInkForSurface(int isVideoBaseSurface,
                                                int isVideoSelectedItem,
                                                int darkBackdrop) {
    if (isVideoSelectedItem) return 1;
    if (isVideoBaseSurface) return 1;
    return darkBackdrop ? 0 : 1;
}

/* Short drama bottom-left info overlay alignment (when Genre/Season tags are hidden):
   1. Drop distance closes the hidden tag-row gap while preserving ~8pt clearance above descLabel.
   2. Same-row companions (e.g. "上新" prefix badge on the left, ">" arrowImageView on the right)
      and the directly-above left stack (e.g. "原著《...》 >" pill and "弹" danmaku button) drop
      together as one rigid unit with titleLabel so no badge or chevron is left orphaned above. */
static inline double FQXDramaTitleDropCompute(int hasDesc,
                                              double titleMaxY,
                                              double descMinY,
                                              double tagMinY,
                                              double tagMaxY) {
    if (!isfinite(titleMaxY) || !isfinite(tagMinY) || !isfinite(tagMaxY) || tagMaxY <= tagMinY) {
        return 0.0;
    }
    double desired = 0.0;
    if (hasDesc) {
        if (!isfinite(descMinY) || descMinY <= titleMaxY) return 0.0;
        desired = descMinY - titleMaxY - 8.0;
        double maxAllowed = descMinY - titleMaxY - 6.0;
        if (desired > maxAllowed) desired = maxAllowed;
    } else {
        desired = (tagMaxY - tagMinY) + 6.0;
    }
    if (!isfinite(desired) || desired < 6.0 || desired > 44.0) return 0.0;
    return desired;
}

static inline int FQXDramaViewIsTitleRowCompanion(double candMinX,
                                                  double candMinY,
                                                  double candW,
                                                  double candH,
                                                  double titleMinY,
                                                  double titleMaxY,
                                                  double ctrlW) {
    if (!isfinite(candMinX) || !isfinite(candMinY) || !isfinite(candW) || !isfinite(candH) ||
        !isfinite(titleMinY) || !isfinite(titleMaxY) || !isfinite(ctrlW)) {
        return 0;
    }
    if (candW < 4.0 || candH < 4.0 || candH > 40.0 || ctrlW <= 0.0) return 0;
    if (candW > ctrlW * 0.85 || candMinX > ctrlW * 0.82) return 0;
    double titleH = titleMaxY - titleMinY;
    if (titleH < 8.0) return 0;
    double candMaxY = candMinY + candH;
    double candMidY = candMinY + candH * 0.5;
    double titleMidY = (titleMinY + titleMaxY) * 0.5;
    if (candMinY < titleMinY - 12.0 || candMaxY > titleMaxY + 12.0) return 0;
    if (fabs(candMidY - titleMidY) <= 14.0) return 1;
    double overlap = fmin(candMaxY, titleMaxY) - fmax(candMinY, titleMinY);
    double minH = fmin(candH, titleH);
    return (minH > 0.0 && overlap >= minH * 0.5) ? 1 : 0;
}

static inline int FQXDramaViewIsAboveTitleLeftStack(double candMinX,
                                                    double candMinY,
                                                    double candW,
                                                    double candH,
                                                    double titleMinY,
                                                    double ctrlW) {
    if (!isfinite(candMinX) || !isfinite(candMinY) || !isfinite(candW) || !isfinite(candH) ||
        !isfinite(titleMinY) || !isfinite(ctrlW) || ctrlW <= 0.0) {
        return 0;
    }
    if (candW < 12.0 || candH < 12.0 || candH > 140.0 || candW > ctrlW * 0.88) return 0;
    if (candMinX > ctrlW * 0.55 || (candMinX + candW) > ctrlW * 0.88) return 0;
    double candMaxY = candMinY + candH;
    if (candMaxY > titleMinY + 8.0) return 0;
    if (candMinY < titleMinY - 165.0) return 0;
    return 1;
}

/* Short drama progress bar symmetric vertical spacing between the upper bar ("观看完整漫剧" /
   "原著" capsule) and the live Dock top edge. Keeps exact equal gap (12pt) above and below
   the visible progress track across expanded Dock (with captions), icon-only Dock, custom Dock
   heights, TikTok compact Dock, and Siri AI collapsed Dock without AutoLayout thrashing. */
static const double FQXProgressDockGap = 12.0;

static inline double FQXProgressDockPageTop(double dockWindowY,
                                            double viewportWindowY,
                                            double ctrlInCellY,
                                            double cellBoundsY,
                                            double ctrlBoundsY) {
    return dockWindowY - viewportWindowY - ctrlInCellY + cellBoundsY + ctrlBoundsY;
}

typedef struct {
    int valid;
    int hasUpper;
    double progressShiftY;
    double upperShiftY;
    double finalTrackTop;
    double finalTrackBottom;
    double finalTopGap;
    double finalBottomGap;
} FQXDramaProgressDockLayout;

static inline double FQXProgressSafeBottomInWindow(double winMaxY, double safeAreaBottom) {
    double margin = (isfinite(safeAreaBottom) && safeAreaBottom > 0.0) ? fmax(safeAreaBottom * 0.55, 16.0) : 16.0;
    return winMaxY - margin;
}

static inline FQXDramaProgressDockLayout FQXSolveDramaProgressDockLayout(double trackTop,
                                                                         double trackBottom,
                                                                         double dockTop,
                                                                         double safeBottomLimit,
                                                                         int hasUpper,
                                                                         double upperBottom) {
    FQXDramaProgressDockLayout out = {0};
    if (!isfinite(trackTop) || !isfinite(trackBottom) || !isfinite(dockTop)) return out;
    double trackH = trackBottom - trackTop;
    if (!isfinite(trackH) || trackH <= 0.0 || trackH > 10.0) return out;
    if (hasUpper && !isfinite(upperBottom)) return out;

    double effectiveDockTop = dockTop;
    if (isfinite(safeBottomLimit) && safeBottomLimit > 0.0 && effectiveDockTop > safeBottomLimit) {
        effectiveDockTop = safeBottomLimit;
    }

    double targetTrackBottom = effectiveDockTop - FQXProgressDockGap;
    double progressShiftY = targetTrackBottom - trackBottom;
    if (progressShiftY < -48.0) progressShiftY = -48.0;
    if (progressShiftY > 96.0) progressShiftY = 96.0;

    double finalTrackTop = trackTop + progressShiftY;
    double finalTrackBottom = trackBottom + progressShiftY;
    double upperShiftY = 0.0;
    double finalTopGap = 0.0;

    if (hasUpper) {
        double targetUpperBottom = finalTrackTop - FQXProgressDockGap;
        upperShiftY = targetUpperBottom - upperBottom;
        if (upperShiftY < -48.0) upperShiftY = -48.0;
        if (upperShiftY > 96.0) upperShiftY = 96.0;
        finalTopGap = finalTrackTop - (upperBottom + upperShiftY);
    } else {
        upperShiftY = progressShiftY;
        finalTopGap = FQXProgressDockGap;
    }

    out.valid = 1;
    out.hasUpper = hasUpper ? 1 : 0;
    out.progressShiftY = progressShiftY;
    out.upperShiftY = upperShiftY;
    out.finalTrackTop = finalTrackTop;
    out.finalTrackBottom = finalTrackBottom;
    out.finalTopGap = finalTopGap;
    out.finalBottomGap = effectiveDockTop - finalTrackBottom;
    return out;
}

static inline char FQXAsciiLower(char c) {
    return (c >= 'A' && c <= 'Z') ? (char)(c + ('a' - 'A')) : c;
}

static inline int FQXAsciiContainsCI(const char *haystack, const char *needle) {
    if (!haystack || !needle || !needle[0]) return 0;
    for (const char *h = haystack; *h; ++h) {
        const char *a = h;
        const char *b = needle;
        while (*a && *b && FQXAsciiLower(*a) == FQXAsciiLower(*b)) {
            ++a;
            ++b;
        }
        if (!*b) return 1;
    }
    return 0;
}

static inline int FQXAsciiHasPrefixCI(const char *str, const char *prefix) {
    if (!str || !prefix || !prefix[0]) return 0;
    while (*prefix) {
        if (!*str || FQXAsciiLower(*str) != FQXAsciiLower(*prefix)) return 0;
        ++str;
        ++prefix;
    }
    return 1;
}

static inline int FQXClassNameIsProtectedSystemOrSecurityDialog(const char *clsName) {
    if (!clsName || !clsName[0]) return 1;
    if (FQXAsciiHasPrefixCI(clsName, "UI") || FQXAsciiHasPrefixCI(clsName, "_UI") ||
        FQXAsciiHasPrefixCI(clsName, "NS") || FQXAsciiHasPrefixCI(clsName, "CA") ||
        FQXAsciiHasPrefixCI(clsName, "FQX") || FQXAsciiHasPrefixCI(clsName, "FanqieX")) {
        return 1;
    }
    static const char *const kProtectedTokens[] = {
        "security", "turing", "captcha", "verify", "passport", "login", "auth",
        "account", "teen", "youth", "minor", "privacy", "agreement", "compliance",
        "consent", "permission", "update", "upgrade", "version", "reader", "setting",
        "catalog", "chapter", "comment", "download", "audio", "search", "share",
        "export", "shelf", "collect", "history", "profile", "wallet", "order",
        "pay", "feedback", "debug", "diag", "font", "theme", "bookmark", "timing",
        "speed", "tone", "confirm", "delete", "logout", "unbind", "realname",
        "report", "complaint", "draft", "edit", "publish", "rank", "video",
        "player", "shortstory", "series", "detail", "episode", "danmaku",
        "popover", "popmenu", "popupmenu", "dropdown", "moremenu", "floatmenu",
        "actionmenu", "bubblemenu", "bookshelf", "import",
        "bookstorenewviewcontroller", "bookstoresubviewcontroller"
    };
    for (size_t i = 0; i < sizeof(kProtectedTokens) / sizeof(*kProtectedTokens); ++i) {
        if (FQXAsciiContainsCI(clsName, kProtectedTokens[i])) return 1;
    }
    return 0;
}

static inline int FQXClassNameIsBookstorePromoPopupClass(const char *clsName) {
    if (!clsName || !clsName[0]) return 0;
    if (!(FQXAsciiHasPrefixCI(clsName, "SS") || FQXAsciiHasPrefixCI(clsName, "BD") ||
          FQXAsciiHasPrefixCI(clsName, "TT") || FQXAsciiHasPrefixCI(clsName, "FQ") ||
          FQXAsciiHasPrefixCI(clsName, "IES"))) {
        return 0;
    }
    if (FQXClassNameIsProtectedSystemOrSecurityDialog(clsName)) return 0;
    /* Never dynamically re-hook core IMC message service or legacy ad-table owners */
    if (FQXAsciiContainsCI(clsName, "SSImcMessageService") ||
        FQXAsciiContainsCI(clsName, "SSImcAdOperationMessage") ||
        FQXAsciiContainsCI(clsName, "SSBookStoreAdServiceImpl") ||
        FQXAsciiContainsCI(clsName, "SSWelfareDailySignInPopupManager") ||
        FQXAsciiContainsCI(clsName, "SSWelfareNewUserManager")) {
        return 0;
    }
    /* 1. IMC marketing/operation popup messages & views (e.g. brand joint card-draw campaigns) */
    if (FQXAsciiHasPrefixCI(clsName, "SSImc")) {
        if (FQXAsciiContainsCI(clsName, "operation") ||
            FQXAsciiContainsCI(clsName, "popup") ||
            FQXAsciiContainsCI(clsName, "activity") ||
            FQXAsciiContainsCI(clsName, "marketing") ||
            FQXAsciiContainsCI(clsName, "promo") ||
            FQXAsciiContainsCI(clsName, "dialog") ||
            FQXAsciiContainsCI(clsName, "welfare") ||
            FQXAsciiContainsCI(clsName, "insertscreen") ||
            FQXAsciiContainsCI(clsName, "resource")) {
            return 1;
        }
    }
    /* 2. Insert-screen recommend / promo popups & novel web popups */
    if (FQXAsciiHasPrefixCI(clsName, "SSInsertScreen") ||
        FQXAsciiHasPrefixCI(clsName, "BDNovelPopup")) {
        return 1;
    }
    /* 3. Bookstore / MainPage / LuckyCat / Operation / Activity / ResourcePlan popups */
    int hasDomain = FQXAsciiContainsCI(clsName, "bookstore") ||
                    FQXAsciiContainsCI(clsName, "bookmall") ||
                    FQXAsciiContainsCI(clsName, "mainpage") ||
                    FQXAsciiContainsCI(clsName, "homepage") ||
                    FQXAsciiContainsCI(clsName, "operation") ||
                    FQXAsciiContainsCI(clsName, "marketing") ||
                    FQXAsciiContainsCI(clsName, "activity") ||
                    FQXAsciiContainsCI(clsName, "luckycat") ||
                    FQXAsciiContainsCI(clsName, "lucky_cat") ||
                    FQXAsciiContainsCI(clsName, "resourceplan") ||
                    FQXAsciiContainsCI(clsName, "welfare") ||
                    FQXAsciiContainsCI(clsName, "walfare") ||
                    FQXAsciiContainsCI(clsName, "referral") ||
                    FQXAsciiContainsCI(clsName, "invite") ||
                    FQXAsciiContainsCI(clsName, "coupon") ||
                    FQXAsciiContainsCI(clsName, "drawcard") ||
                    FQXAsciiContainsCI(clsName, "collectcard");
    if (!hasDomain) return 0;
    int hasModalKind = FQXAsciiContainsCI(clsName, "popup") ||
                       FQXAsciiContainsCI(clsName, "popview") ||
                       FQXAsciiContainsCI(clsName, "popmanager") ||
                       FQXAsciiContainsCI(clsName, "popcontroller") ||
                       FQXAsciiContainsCI(clsName, "dialog") ||
                       FQXAsciiContainsCI(clsName, "insertscreen") ||
                       FQXAsciiContainsCI(clsName, "resourcehandler") ||
                       FQXAsciiContainsCI(clsName, "floatad") ||
                       FQXAsciiContainsCI(clsName, "modal");
    return hasModalKind ? 1 : 0;
}

/* Mine Page Red-Dot & Reminder Badge Classification:
   Protects bottom-center pagination indicator dots (e.g. the 2-dot page control
   under the 4-column shortcut card) while identifying red/orange notification dots
   and promo reminder pills ("1张券", "有奖", unread counters) across Mine. */
static inline int FQXColorIsMineWarmReminderBadge(double r, double g, double b, double a) {
    if (!isfinite(r) || !isfinite(g) || !isfinite(b) || !isfinite(a)) return 0;
    if (a < 0.45) return 0;
    return (r >= 0.68 && (r - b) >= 0.28 && (r - g) >= 0.08 && g <= 0.72) ? 1 : 0;
}

static inline int FQXMineBadgeIsProtectedPaginationDot(int isPageControlOrIndicatorClass,
                                                       int isHorizontalDotStrip,
                                                       double width,
                                                       double height,
                                                       double midXInCard,
                                                       double minYInCard,
                                                       double cardWidth,
                                                       double cardHeight) {
    if (isPageControlOrIndicatorClass || isHorizontalDotStrip) return 1;
    if (!isfinite(width) || !isfinite(height) ||
        !isfinite(midXInCard) || !isfinite(minYInCard) ||
        !isfinite(cardWidth) || !isfinite(cardHeight)) {
        return 0;
    }
    if (cardWidth >= 160.0 && cardHeight >= 60.0) {
        int inBottomCenterBand = (minYInCard >= cardHeight * 0.65 &&
                                  fabs(midXInCard - cardWidth * 0.5) <= 48.0);
        if (inBottomCenterBand && width <= 84.0 && height <= 18.0) {
            return 1;
        }
    }
    return 0;
}

static inline int FQXMineBadgeIsReminderView(int isShortcutCellExtraSubview,
                                             int hasBadgeClassOrIvarCue,
                                             int isWarmAccentColor,
                                             int isSmallDotSize,
                                             int isSmallPillBadgeSize,
                                             int isShortBadgeText,
                                             int isProtectedPagination) {
    if (isProtectedPagination) return 0;
    if (isShortcutCellExtraSubview && (isSmallDotSize || isSmallPillBadgeSize)) return 1;
    if (hasBadgeClassOrIvarCue && (isSmallDotSize || isSmallPillBadgeSize)) return 1;
    if (isWarmAccentColor && isSmallDotSize) return 1;
    if (isWarmAccentColor && isSmallPillBadgeSize && isShortBadgeText) return 1;
    return 0;
}

/* Short Drama Detail Top Navigation Buttons (< Back / ⋮ More) visibility & ghost-tap mode */
typedef enum {
    FQXDramaDetailTopButtonVisible = 0,
    FQXDramaDetailTopButtonHiddenNoTap = 1,
    FQXDramaDetailTopButtonInvisibleKeepTap = 2,
} FQXDramaDetailTopButtonMode;

static inline FQXDramaDetailTopButtonMode FQXResolveDramaDetailTopButtonMode(int hideButton,
                                                                             int keepTapWhenHidden) {
    if (!hideButton) return FQXDramaDetailTopButtonVisible;
    return keepTapWhenHidden ? FQXDramaDetailTopButtonInvisibleKeepTap
                             : FQXDramaDetailTopButtonHiddenNoTap;
}

/* Short Drama Episode Picker Sheet Material Policy:
   0 = Native, 1 = Liquid Glass (Clear), 2 = Gaussian Blur, 4 = Frosted/Regular Glass */
static inline int FQXNormalizeDramaEpisodeSheetMaterial(int rawMaterial) {
    if (rawMaterial == 1 || rawMaterial == 2 || rawMaterial == 4) return rawMaterial;
    return 0;
}

static inline int FQXResolveDramaEpisodeSheetSurfaceMode(int glassDisabled,
                                                         int rawMaterial,
                                                         int glassAvailable,
                                                         int reduceTransparency,
                                                         int userBlurPercent,
                                                         int *outEffectiveMaterial,
                                                         int *outEffectiveBlur) {
    int mat = FQXNormalizeDramaEpisodeSheetMaterial(rawMaterial);
    if (glassDisabled || mat == 0) {
        if (outEffectiveMaterial) *outEffectiveMaterial = 0;
        if (outEffectiveBlur) *outEffectiveBlur = 0;
        return 0;
    }
    int effMat = mat;
    if ((effMat == 1 || effMat == 4) && !glassAvailable) {
        effMat = 2;
    }
    int wantsGaussian = (effMat == 2) ? 1 : 0;
    int minBlur = wantsGaussian ? 35 : 0;
    int effBlur = reduceTransparency ? (wantsGaussian ? 100 : 0)
                                     : FQXSheetBlurPercent(FQXBlurPercent(userBlurPercent), minBlur);
    if (outEffectiveMaterial) *outEffectiveMaterial = effMat;
    if (outEffectiveBlur) *outEffectiveBlur = effBlur;
    return 1;
}

/* Short Drama Episode Picker Left/Right Vertical Edge-Mask Strip Detection:
   Matches narrow side fade/mask strips flush against the left/right edges of the
   episode sheet (which otherwise leave opaque black/white side bars on glass) while
   never matching content views (labels, buttons, episode tiles, cover thumbnails). */
static inline int FQXDramaEpisodeViewIsSideEdgeMask(double minXInSheet,
                                                    double maxXInSheet,
                                                    double width,
                                                    double height,
                                                    double sheetWidth,
                                                    int hasContentChild) {
    if (hasContentChild) return 0;
    if (!isfinite(minXInSheet) || !isfinite(maxXInSheet) ||
        !isfinite(width) || !isfinite(height) || !isfinite(sheetWidth)) {
        return 0;
    }
    if (sheetWidth < 200.0 || width < 2.0 || width > 44.0 || height < 28.0) return 0;
    int flushLeft = (minXInSheet <= 8.0);
    int flushRight = (maxXInSheet >= sheetWidth - 8.0);
    return (flushLeft || flushRight) ? 1 : 0;
}

static inline int FQXDramaEpisodeLayerIsSideEdgeMask(double layerMinX,
                                                     double layerMaxX,
                                                     double layerWidth,
                                                     double layerHeight,
                                                     double hostWidth) {
    if (!isfinite(layerMinX) || !isfinite(layerMaxX) ||
        !isfinite(layerWidth) || !isfinite(layerHeight) || !isfinite(hostWidth)) {
        return 0;
    }
    if (hostWidth < 200.0 || layerWidth < 2.0 || layerWidth > 44.0 || layerHeight < 24.0) return 0;
    return (layerMinX <= 8.0 || layerMaxX >= hostWidth - 8.0) ? 1 : 0;
}

/* Mine Shortcut Cell Objective-C Ivar Name Matcher for Red Dots & Reminder Badges */
static inline int FQXMineIvarNameIsRedDotOrBadge(const char *ivarName) {
    if (!ivarName || !ivarName[0]) return 0;
    if (FQXAsciiContainsCI(ivarName, "pagecontrol") ||
        FQXAsciiContainsCI(ivarName, "pageindicator") ||
        FQXAsciiContainsCI(ivarName, "avatar") ||
        FQXAsciiContainsCI(ivarName, "productimage") ||
        FQXAsciiContainsCI(ivarName, "functiontype") ||
        FQXAsciiContainsCI(ivarName, "background")) {
        return 0;
    }
    return (FQXAsciiContainsCI(ivarName, "reddot") ||
            FQXAsciiContainsCI(ivarName, "redpoint") ||
            FQXAsciiContainsCI(ivarName, "badge") ||
            FQXAsciiContainsCI(ivarName, "unread") ||
            FQXAsciiContainsCI(ivarName, "dotview") ||
            FQXAsciiContainsCI(ivarName, "pointview") ||
            FQXAsciiContainsCI(ivarName, "tipview") ||
            FQXAsciiContainsCI(ivarName, "tipbadge") ||
            FQXAsciiContainsCI(ivarName, "bubble") ||
            FQXAsciiContainsCI(ivarName, "remind") ||
            FQXAsciiContainsCI(ivarName, "notice") ||
            FQXAsciiContainsCI(ivarName, "tagview") ||
            FQXAsciiContainsCI(ivarName, "taglabel") ||
            FQXAsciiContainsCI(ivarName, "corner")) ? 1 : 0;
}

/* Short Drama Detail Top Button (< Back / ⋮ More) Glass Backing Candidate Matcher:
   PlaceDramaGlass in AlignedGlass.m uses a non-interactive UIButton configured with
   UIButtonConfiguration.glassButtonConfiguration (not UIVisualEffectView). */
static inline int FQXIsDramaDetailGlassBackingCandidateSpec(int isSameAsOwner,
                                                            int userInteractionEnabled,
                                                            int isVisualEffectView,
                                                            int isAlignedGlassButton,
                                                            int isHiddenNonInteractiveEmptyButton) {
    if (isSameAsOwner || userInteractionEnabled) return 0;
    return (isVisualEffectView || isAlignedGlassButton || isHiddenNonInteractiveEmptyButton) ? 1 : 0;
}

/* Unified 0%..200% (default 100%) size/scale slider mapping:
   - Maps 0% -> minVal, 100% -> defaultVal (exact native default), 200% -> maxVal.
   - Provides inverse conversion so legacy pt / narrow-range values migrate cleanly without visual jump. */
enum {
    FQXScalePercentMin = 0,
    FQXScalePercentDefault = 100,
    FQXScalePercentMax = 200,
    FQXDramaActionDiameterMin = 16,
    FQXDramaActionDiameterMax = 80,
    FQXDramaActionDiameterDefault = 50,
    FQXDramaOutlinePointMin = 12,
    FQXDramaOutlinePointMax = 60,
    FQXDramaOutlinePointDefault = 36,
};

static inline double FQXScalePercentToValue(double pct, double minVal, double defaultVal, double maxVal) {
    if (!isfinite(pct)) return defaultVal;
    if (pct < 0.0) pct = 0.0;
    if (pct > 200.0) pct = 200.0;
    if (pct <= 100.0) {
        return minVal + (pct / 100.0) * (defaultVal - minVal);
    }
    return defaultVal + ((pct - 100.0) / 100.0) * (maxVal - defaultVal);
}

static inline int FQXValueToScalePercent(double val, double minVal, double defaultVal, double maxVal) {
    if (!isfinite(val)) return FQXScalePercentDefault;
    if (val <= minVal) return FQXScalePercentMin;
    if (val >= maxVal) return FQXScalePercentMax;
    double p = (val <= defaultVal)
        ? ((defaultVal > minVal) ? ((val - minVal) / (defaultVal - minVal)) * 100.0 : 100.0)
        : ((maxVal > defaultVal) ? 100.0 + ((val - defaultVal) / (maxVal - defaultVal)) * 100.0 : 100.0);
    int r = (int)llround(p);
    if (r < FQXScalePercentMin) r = FQXScalePercentMin;
    if (r > FQXScalePercentMax) r = FQXScalePercentMax;
    return r;
}

static inline double FQXDramaActionDiameterFromPercent(double pct) {
    return FQXScalePercentToValue(pct,
                                  (double)FQXDramaActionDiameterMin,
                                  (double)FQXDramaActionDiameterDefault,
                                  (double)FQXDramaActionDiameterMax);
}

static inline double FQXDramaOutlinePointFromPercent(double pct) {
    return FQXScalePercentToValue(pct,
                                  (double)FQXDramaOutlinePointMin,
                                  (double)FQXDramaOutlinePointDefault,
                                  (double)FQXDramaOutlinePointMax);
}

static inline double FQXDramaHeaderScaleFromPercent(double pct) {
    return FQXScalePercentToValue(pct, 55.0, 100.0, 145.0);
}

static inline double FQXDockIconPointFromPercent(double pct) {
    return FQXScalePercentToValue(pct, 12.0, 28.0, 36.0);
}

static inline double FQXDockLengthScaleFromPercent(double pct) {
    return FQXScalePercentToValue(pct, 50.0, 100.0, 100.0);
}

static inline double FQXDockHeightScaleFromPercent(double pct) {
    return FQXScalePercentToValue(pct, 80.0, 100.0, 125.0);
}

static inline double FQXDockButtonWidthScaleFromPercent(double pct) {
    return FQXScalePercentToValue(pct, 70.0, 100.0, 100.0);
}

/* Short Drama Progress Bar White Thumb Dot Matcher:
   Distinguishes the circular thumb dot (taller than track, near-square) from the horizontal track & fill bar. */
static inline int FQXIsDramaProgressDotCandidateSpec(double width,
                                                     double height,
                                                     double trackHeight,
                                                     double cornerRadius,
                                                     int isImageView,
                                                     int matchedByIvar) {
    if (matchedByIvar) return 1;
    if (!isfinite(width) || !isfinite(height) || width < 2.0 || height < 2.0) return 0;
    if (width > 24.0 || height > 24.0) return 0;
    double diff = fabs(width - height);
    double minDim = fmin(width, height);
    double maxDim = fmax(width, height);
    if (diff > 3.5 && (minDim <= 0.0 || (maxDim / minDim) > 1.38)) return 0;
    double effTrackH = (isfinite(trackHeight) && trackHeight > 0.5) ? trackHeight : 2.0;
    if (height <= effTrackH + 0.5 && !isImageView) return 0;
    if (isImageView) return 1;
    if (isfinite(cornerRadius) && cornerRadius >= minDim * 0.30) return 1;
    return 0;
}

typedef struct {
    double diameter;
    double diameterRatio;
    double outlinePointSize;
    double naloiaCanvasScale;
    double nativeGlyphExtraScale;
    double outlineExtraScale;
    double countLabelScale;
    double countLabelOffsetY;
    double railPitchCompactFactor;
    int proportionalScale;
} FQXDramaActionScalePlan;

static inline FQXDramaActionScalePlan FQXComputeDramaActionScalePlan(double rawDiameter,
                                                                     double rawOutlinePt,
                                                                     int proportionalScale) {
    FQXDramaActionScalePlan plan = {0};
    double d = isfinite(rawDiameter) ? rawDiameter : (double)FQXDramaActionDiameterDefault;
    if (d < (double)FQXDramaActionDiameterMin) d = (double)FQXDramaActionDiameterMin;
    if (d > (double)FQXDramaActionDiameterMax) d = (double)FQXDramaActionDiameterMax;

    double opt = isfinite(rawOutlinePt) ? rawOutlinePt : (double)FQXDramaOutlinePointDefault;
    if (opt < (double)FQXDramaOutlinePointMin) opt = (double)FQXDramaOutlinePointMin;
    if (opt > (double)FQXDramaOutlinePointMax) opt = (double)FQXDramaOutlinePointMax;

    double ratio = d / (double)FQXDramaActionDiameterDefault;
    double alignedNativeDia = fmax(36.0, fmin(54.0, d));
    double alignedOutlinePt = fmax(26.0, fmin(42.0, opt));

    plan.diameter = d;
    plan.diameterRatio = ratio;
    plan.outlinePointSize = opt;
    plan.proportionalScale = proportionalScale ? 1 : 0;

    /* Native icons: AlignedGlass clamps diameter to [36, 54], so apply extra scale below 36pt
       and above 54pt so the native icon scales continuously across 0%..200% (16..80pt). */
    plan.nativeGlyphExtraScale = (d < 36.0 || d > 54.0) ? (d / alignedNativeDia) : 1.0;

    if (plan.proportionalScale) {
        plan.naloiaCanvasScale = ratio;
        double desiredOutline = (double)FQXDramaOutlinePointDefault * ratio;
        plan.outlineExtraScale = desiredOutline / alignedOutlinePt;
        if (fabs(ratio - 1.0) > 0.005) {
            plan.countLabelScale = fmax(0.55, fmin(1.45, ratio));
            plan.countLabelOffsetY = (ratio < 1.0)
                ? -((1.0 - ratio) * 7.5)
                : ((ratio - 1.0) * 4.5);
        } else {
            plan.countLabelScale = 1.0;
            plan.countLabelOffsetY = 0.0;
        }
        plan.railPitchCompactFactor = (ratio < 1.0) ? fmax(0.60, ratio) : 1.0;
    } else {
        plan.naloiaCanvasScale = opt / (double)FQXDramaOutlinePointDefault;
        plan.outlineExtraScale = (opt < 26.0 || opt > 42.0) ? (opt / alignedOutlinePt) : 1.0;
        plan.countLabelScale = 1.0;
        plan.countLabelOffsetY = 0.0;
        plan.railPitchCompactFactor = 1.0;
    }
    return plan;
}

#endif
