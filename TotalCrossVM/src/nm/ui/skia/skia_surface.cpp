// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#include "skia_internal.h"
#include "skia_image_backing.h"

#include <cmath>

static void releaseProc(void* addr, void*) {
    delete[] static_cast<int32*>(addr);
}

SkiaCanvasAccess::SkiaCanvasAccess(int32 surfaceId) {
    if (surfaceId == SKIA_SCREEN_SURFACE_ID) {
#if TC_OS_IOS
        locked = TCGraphicsBegin();
        if (!locked) return;
#endif
        value = canvas;
        return;
    }
    if (surfaceId < 0) {
        value = skia_image_backing_canvas_for_surface_id(surfaceId);
        return;
    }
    if (static_cast<size_t>(surfaceId) >= imageSurfaces.size()) {
        return;
    }
    const auto& imageSurface = imageSurfaces[static_cast<size_t>(surfaceId)];
    if (imageSurface) value = imageSurface->canvas.get();
}

SkBitmap* skiaGetBitmap(int32 surfaceId) {
    if (surfaceId < 0 || static_cast<size_t>(surfaceId) >= imageSurfaces.size()) {
        return nullptr;
    }
    const auto& imageSurface = imageSurfaces[static_cast<size_t>(surfaceId)];
    return imageSurface ? &imageSurface->bitmap : nullptr;
}

int skia_makeBitmap(int32 id, void *data, int32 w, int32 h) {
    SKIA_TRACE()
    if (!data || w <= 0 || h <= 0) {
        return SKIA_INVALID_SURFACE_ID;
    }
    if (id >= 0 && (static_cast<size_t>(id) >= imageSurfaces.size() || !imageSurfaces[id])) {
        return SKIA_INVALID_SURFACE_ID;
    }

    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    int32* const converted = new int32[count];
    const Pixel* const src = reinterpret_cast<const Pixel*>(data);
    for (size_t i = 0; i < count; i++) {
        converted[i] = SWAP32_FORCED(src[i]);
    }

    auto imageSurface = std::make_unique<SkiaImageSurface>();
    imageSurface->bitmap.installPixels(
        SkImageInfo::Make(w, h, kRGBA_8888_SkColorType, kUnpremul_SkAlphaType),
        converted,
        sizeof(Pixel) * static_cast<size_t>(w),
        releaseProc,
        nullptr);

    // TODO: Reevaluate this optimization; it was added for embedded Linux ARM,
    // but forced scale draws broke on Android/iOS.
#if USE_COMPUTE_OPAQUE
    if (SkBitmap::ComputeIsOpaque(imageSurface->bitmap)) {
        imageSurface->bitmap.setAlphaType(kOpaque_SkAlphaType);
    }
#endif

    // TODO: Recheck the color type before re-enabling on Android/iOS; macOS did
    // not reproduce the forced scale issue.
#if USE_COLORTYPE_CONVERSION
    if (canvas && imageSurface->bitmap.isOpaque()) {
        const SkImageInfo screenInfo = canvas->imageInfo();
        void* dstPixels = operator new(static_cast<size_t>(w) * static_cast<size_t>(h) * screenInfo.bytesPerPixel());
        const SkImageInfo dstImageInfo = SkImageInfo::Make(
            w, h, screenInfo.colorType(), screenInfo.alphaType());
        imageSurface->bitmap.readPixels(dstImageInfo, dstPixels, dstImageInfo.minRowBytes(), 0, 0);
        imageSurface->bitmap.installPixels(
            dstImageInfo, dstPixels, dstImageInfo.minRowBytes(), releaseProc, nullptr);
    }
#endif

    imageSurface->canvas = std::make_unique<SkCanvas>(imageSurface->bitmap);
    if (id < 0) {
        const int newId = static_cast<int>(imageSurfaces.size());
        imageSurfaces.emplace_back(std::move(imageSurface));
        return newId;
    }

    imageSurfaces[static_cast<size_t>(id)] = std::move(imageSurface);
    return id;
}

void skia_deleteBitmap(int32 id) {
    SKIA_TRACE()
    if (id >= 0 && static_cast<size_t>(id) < imageSurfaces.size()) {
        imageSurfaces[static_cast<size_t>(id)].reset();
    }
}

void skia_setClip(int32 skiaSurface, int32 x1, int32 y1, int32 x2, int32 y2) {
    SkiaCanvasAccess access(skiaSurface);
    if (SkCanvas* targetCanvas = access.get()) {
        targetCanvas->save();
        targetCanvas->clipRect(SkRect::MakeLTRB(x1, y1, x2, y2));
    }
}

void skia_restoreClip(int32 skiaSurface) {
    SkiaCanvasAccess access(skiaSurface);
    if (SkCanvas* targetCanvas = access.get()) {
        targetCanvas->restore();
    }
}

void skia_setSurfaceScale(int32 skiaSurface, double contentScale) {
    SkiaCanvasAccess access(skiaSurface);
    SkCanvas* targetCanvas = access.get();
    if (!targetCanvas || !std::isfinite(contentScale) || contentScale <= 0) {
        return;
    }
    targetCanvas->resetMatrix();
    targetCanvas->scale(static_cast<SkScalar>(contentScale), static_cast<SkScalar>(contentScale));
}

static bool skia_canWritePixels(const SkCanvas* targetCanvas, const SkBitmap* texture,
                                float srcLeft, float srcTop, float srcRight, float srcBottom,
                                float dstLeft, float dstTop, float dstRight, float dstBottom,
                                int32 alphaMask, bool allowOpaqueWritePixels) {
#if USE_WRITE_PIXELS
    if (!allowOpaqueWritePixels || !targetCanvas || !texture || !texture->isOpaque() || alphaMask != 255 ||
        !targetCanvas->getTotalMatrix().isIdentity() || targetCanvas->getSaveCount() != 1 ||
        srcLeft != 0.0f || srcTop != 0.0f || srcRight != texture->width() ||
        srcBottom != texture->height() || (srcRight - srcLeft) != (dstRight - dstLeft) ||
        (srcBottom - srcTop) != (dstBottom - dstTop) ||
        std::floor(dstLeft) != dstLeft || std::floor(dstTop) != dstTop) {
        return false;
    }

    const int dstX = static_cast<int>(dstLeft);
    const int dstY = static_cast<int>(dstTop);
    const SkImageInfo targetInfo = targetCanvas->imageInfo();
    return dstX >= 0 && dstY >= 0 && dstX + texture->width() <= targetInfo.width() &&
        dstY + texture->height() <= targetInfo.height();
#else
    return false;
#endif
}

void skia_drawSurface(int32 skiaSurface, int32 id, float srcLeft, float srcTop,
                     float srcRight, float srcBottom, float dstLeft, float dstTop,
                     float dstRight, float dstBottom, int32 alphaMask,
                     bool allowOpaqueWritePixels, int32* opaqueWriteStatus) {
    SKIA_TRACE()
    if (opaqueWriteStatus) {
        *opaqueWriteStatus = allowOpaqueWritePixels ? SKIA_IMAGE_DRAW_OPAQUE_WRITE_ATTEMPT : 0;
    }
    SkiaCanvasAccess access(skiaSurface);
    SkCanvas* targetCanvas = access.get();
    SkBitmap* texture = skiaGetBitmap(id);
    if (!targetCanvas || !texture) {
        return;
    }
    const SkRect srcRect = SkRect::MakeLTRB(srcLeft, srcTop, srcRight, srcBottom);
    const SkRect dstRect = SkRect::MakeLTRB(dstLeft, dstTop, dstRight, dstBottom);
    const bool fullSource = srcLeft == 0.0f && srcTop == 0.0f &&
        srcRight == texture->width() && srcBottom == texture->height();
    const bool sameSize = (srcRight - srcLeft) == (dstRight - dstLeft) &&
        (srcBottom - srcTop) == (dstBottom - dstTop);

    if (skia_canWritePixels(targetCanvas, texture, srcLeft, srcTop, srcRight, srcBottom,
                            dstLeft, dstTop, dstRight, dstBottom, alphaMask,
                            allowOpaqueWritePixels)) {
        if (targetCanvas->writePixels(
            texture->info(), texture->getPixels(), texture->rowBytes(),
            static_cast<int>(dstLeft), static_cast<int>(dstTop))) {
            if (opaqueWriteStatus) {
                *opaqueWriteStatus |= SKIA_IMAGE_DRAW_OPAQUE_WRITE_HIT;
            }
            return;
        }
    }
    alphaPaint.setAlpha(alphaMask);
    alphaPaint.setFilterQuality(sameSize ? kNone_SkFilterQuality : kLow_SkFilterQuality);
    targetCanvas->drawBitmapRect(
        *texture, srcRect, dstRect, &alphaPaint,
        fullSource ? SkCanvas::kFast_SrcRectConstraint : SkCanvas::kStrict_SrcRectConstraint);
}

Pixel skia_getPixel(int32 skiaSurface, int32 x, int32 y) {
    SKIA_TRACE()
    SkiaCanvasAccess access(skiaSurface);
    SkCanvas* targetCanvas = access.get();
    if (!targetCanvas) {
        return -1;
    }
    SkBitmap pixelBitmap;
    pixelBitmap.allocPixels(SkImageInfo::MakeN32Premul(1, 1));
    if (!targetCanvas->readPixels(pixelBitmap, x, y)) {
        return -1;
    }
    return skiaPixelFromColor(pixelBitmap.getColor(0, 0));
}

int skia_getPixelRow(int32 skiaSurface, void *output, int32 y, int32 width) {
    SKIA_TRACE()
    SkiaCanvasAccess access(skiaSurface);
    SkCanvas* sourceCanvas = access.get();
    const SkImageInfo sourceInfo = sourceCanvas ? sourceCanvas->imageInfo() : SkImageInfo();
    if (!sourceCanvas || !output || y < 0 || width < 0 || y >= sourceInfo.height() ||
        width > sourceInfo.width()) {
        return 0;
    }
    SkBitmap rowBitmap;
    rowBitmap.allocPixels(SkImageInfo::Make(
        width, 1, kRGBA_8888_SkColorType, kUnpremul_SkAlphaType));
    if (!sourceCanvas->readPixels(rowBitmap, 0, y)) {
        return 0;
    }
    uint8_t* row = static_cast<uint8_t*>(output);
    for (int32 x = 0; x < width; ++x) {
        const SkColor color = rowBitmap.getColor(x, 0);
        *row++ = SkColorGetR(color);
        *row++ = SkColorGetG(color);
        *row++ = SkColorGetB(color);
        *row++ = SkColorGetA(color);
    }
    return 1;
}

void skia_setPixel(int32 skiaSurface, int32 x, int32 y, Pixel pixel) {
    skia_setPixelCell(skiaSurface, x, y, 1, 1, pixel);
}

// The caller has clipped the logical point and supplied its physical bounds.
bool skia_setPixelCell(int32 skiaSurface, int32 x, int32 y, int32 w, int32 h, Pixel pixel) {
    SKIA_TRACE()
    SkiaCanvasAccess access(skiaSurface);
    if (SkCanvas* targetCanvas = access.get()) {
        // Raw assignment replaces the destination without changing subsequent fills.
        SkPaint paint;
        paint.setStyle(SkPaint::kFill_Style);
        paint.setBlendMode(SkBlendMode::kSrc);
        paint.setColor(skiaColorFromPixel(pixel));
        targetCanvas->save();
        targetCanvas->resetMatrix();
        targetCanvas->drawRect(SkRect::MakeXYWH(x, y, w, h), paint);
        targetCanvas->restore();
        return true;
    }
    return false;
}

int32 skia_getsetRGB(int32 skiaSurface, void* pixels, int32 offset,
                   int32 x, int32 y, int32 w, int32 h, int32 isGet,
                   bool allowOpaqueWrite) {
    SKIA_TRACE()

    SkiaCanvasAccess access(skiaSurface);
    SkCanvas* targetCanvas = access.get();
    if (!targetCanvas || !pixels || offset < 0 || w <= 0 || h <= 0) {
        return 0;
    }

    Pixel* pixelBuffer = static_cast<Pixel*>(pixels) + offset;

    if (isGet != 0) {
        SkBitmap pixelBitmap;
        const SkImageInfo imageInfo = SkImageInfo::Make(
            w,
            h,
            kRGBA_8888_SkColorType,
            kUnpremul_SkAlphaType);
        if (!pixelBitmap.tryAllocPixels(imageInfo)) {
            return 0;
        }
        if (!targetCanvas->readPixels(pixelBitmap, x, y)) {
            return 0;
        }

        for (int32 row = 0; row < h; ++row) {
            const uint8_t* rgba =
                static_cast<const uint8_t*>(pixelBitmap.getAddr(0, row));

            Pixel* destinationRow = pixelBuffer + row * w;

            for (int32 column = 0; column < w; ++column) {
                const uint8_t red   = rgba[0];
                const uint8_t green = rgba[1];
                const uint8_t blue  = rgba[2];
                const uint8_t alpha = rgba[3];

                destinationRow[column] = skiaPixelFromColor(
                    SkColorSetARGB(alpha, red, green, blue));

                rgba += 4;
            }
        }

        return 1;
    }

    bool containsAlpha = false;
    const size_t pixelCount = static_cast<size_t>(w) * static_cast<size_t>(h);
    for (size_t index = 0; index < pixelCount; ++index) {
        if ((pixelBuffer[index] >> 24) != 0xff) {
            containsAlpha = true;
            break;
        }
    }
    if (allowOpaqueWrite && !containsAlpha) {
        const SkImageInfo sourceInfo = SkImageInfo::Make(
            w, h, kBGRA_8888_SkColorType, kOpaque_SkAlphaType);
        const size_t sourceRowBytes = static_cast<size_t>(w) * sizeof(Pixel);
        if (targetCanvas->writePixels(sourceInfo, pixelBuffer, sourceRowBytes, x, y)) {
            return 3; // success plus the opaque direct-write bit
        }
    }

    SkBitmap pixelBitmap;
    const SkImageInfo imageInfo = SkImageInfo::Make(
        w,
        h,
        kRGBA_8888_SkColorType,
        kUnpremul_SkAlphaType);
    if (!pixelBitmap.tryAllocPixels(imageInfo)) {
        return 0;
    }

    for (int32 row = 0; row < h; ++row) {
        uint8_t* rgba =
            static_cast<uint8_t*>(pixelBitmap.getAddr(0, row));

        const Pixel* sourceRow = pixelBuffer + row * w;

        for (int32 column = 0; column < w; ++column) {
            const SkColor color = skiaColorFromPixel(sourceRow[column]);

            rgba[0] = SkColorGetR(color);
            rgba[1] = SkColorGetG(color);
            rgba[2] = SkColorGetB(color);
            rgba[3] = SkColorGetA(color);

            rgba += 4;
        }
    }

    if (!targetCanvas->writePixels(pixelBitmap, x, y)) {
        return 0;
    }
    return containsAlpha ? 5 : 1; // success plus the input-alpha bit, when present
}
