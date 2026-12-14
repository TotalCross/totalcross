// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#include "tcvm.h"
#if defined USE_SKIA && (defined ANDROID || defined darwin || defined TC_WINDOWING_SDL)
#define Graphics_forePixel(o) (Graphics_foreColor(o) | 0xFF000000)
#define Graphics_backPixel(o) (Graphics_backColor(o) | 0xFF000000)
#else
#define Graphics_forePixel(o)      makePixelRGB(Graphics_foreColor(o))
#define Graphics_backPixel(o)      makePixelRGB(Graphics_backColor(o))
#endif
#include "GraphicsPrimitives_c.h"

// Solid color helpers force opacity. Gradient stops must retain Graphics.alpha.
static Pixel gradientPixel(TCObject g, int32 rgb)
{
   int32 argb = (rgb & 0x00FFFFFF) | Graphics_alpha(g);
#ifdef SKIA_H
   return (Pixel)argb;
#else
   return makePixelARGB(argb);
#endif
}

#if defined(WINCE) || (defined(WIN32) && TC_WINDOWING_NATIVE)
 #include "win/gfx_Graphics_c.h"
#elif TC_GRAPHICS_GLES
 #include "backend/graphics/gles/gfx_Graphics_c.h"
#elif TC_GRAPHICS_SOFTWARE
 #include "backend/graphics/software/gfx_Graphics_c.h"
#endif

static int32 runtimeGraphicsBackendCode;

TC_API void tsrRE_nativeGraphicsBackendCode(NMParams p)
{
   p->retI = runtimeGraphicsBackendCode;
}

bool initGraphicsBeforeSettings(Context currentContext, int16 appTczAttr) // no thread are running at this point
{
   return startupGraphics(appTczAttr) && createScreenSurface(currentContext, false) && (screen.bpp != 8 || createColorPaletteLookupTables());
}

void destroyGraphics()
{
   runtimeGraphicsBackendCode = 0;
   graphicsDestroyPrimitives();
   if (screen.pixels) graphicsDestroy(&screen, false);
   screen.pixels = null; // disallow future updates of the screen
}

bool initGraphicsAfterSettings(Context currentContext)
{
   updateScreenSettings(&screen);
   if (!fontInit(currentContext))
   {
      destroyGraphics();
      return false;
   }
#if TC_GRAPHICS_GLES
   runtimeGraphicsBackendCode = 2;
#else
   runtimeGraphicsBackendCode = 1;
#endif
   return true;
}

//////////////////////////////////////////////////////////////////////////
TC_API void tugG_create_g(NMParams p) // totalcross/ui/gfx/Graphics native protected void create(totalcross.ui.gfx.GfxSurface surface);
{
   TCObject g = p->obj[0];
   TCObject surface = p->obj[1];
   SurfaceType stype = getSurfaceType(p->currentContext, surface);
   int32 w,h;

   if (stype == SURF_IMAGE)
   {
      w = *getInstanceFieldInt(surface, "width",  "totalcross.ui.image.Image");
      h = *getInstanceFieldInt(surface, "height", "totalcross.ui.image.Image");
      Graphics_contentScale(g) = Image_contentScale(surface);
      Graphics_fontScale(g) = 1;
   }
   else
   {
#ifdef ENABLE_TEST_SUITE // no thread are running during a test_suite
      w = screen.screenW;
      h = screen.screenH;
#else
      w = *getInstanceFieldInt(surface, "width",  "totalcross.ui.Control");
      h = *getInstanceFieldInt(surface, "height", "totalcross.ui.Control");
#endif
      Graphics_contentScale(g) = screen.contentScale > 0 ? screen.contentScale : 1;
      Graphics_fontScale(g) = screen.fontScale > 0 ? screen.fontScale : 1;
   }
   createGfxSurface(w, h, g, stype);
}
//////////////////////////////////////////////////////////////////////////
// Image primitives take opacity from Graphics, even when a previous helper
// left high bits in the color. Keep the existing screen and text paths.
static Pixel shapePixel(TCObject g, int32 rgb)
{
   int32 alpha = Graphics_isImageSurface(g) ? Graphics_alpha(g) : (int32)0xFF000000;
   int32 argb = (rgb & 0x00FFFFFF) | alpha;
#ifdef SKIA_H
   return (Pixel)argb;
#else
   return makePixelARGB(argb);
#endif
}

TC_API void tugG_drawEllipse_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawEllipse(int xc, int yc, int rx, int ry);
{
   TCObject g = p->obj[0];
   ellipseDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_foreColor(g)), false, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillEllipse_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void fillEllipse(int xc, int yc, int rx, int ry);
{
   TCObject g = p->obj[0];
   ellipseDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], shapePixel(g, Graphics_backColor(g)), shapePixel(g, Graphics_backColor(g)), true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillEllipseGradient_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void fillEllipseGradient(int xc, int yc, int rx, int ry);
{
   TCObject g = p->obj[0];
   ellipseDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3],
      gradientPixel(g, Graphics_foreColor(g)), gradientPixel(g, Graphics_backColor(g)), true, true);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawArc_iiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void drawArc(int xc, int yc, int r, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2], p->dbl[0], p->dbl[1], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_foreColor(g)), false, false, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawPie_iiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void drawPie(int xc, int yc, int r, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2], p->dbl[0], p->dbl[1], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_foreColor(g)), false, true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillPie_iiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void fillPie(int xc, int yc, int r, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2], p->dbl[0], p->dbl[1], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_backColor(g)), true, true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillPieGradient_iiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void fillPieGradient(int xc, int yc, int r, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2], p->dbl[0], p->dbl[1],
      gradientPixel(g, Graphics_foreColor(g)), gradientPixel(g, Graphics_backColor(g)), true, true, true);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawEllipticalArc_iiiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void drawEllipticalArc(int xc, int yc, int rx, int ry, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->dbl[0], p->dbl[1], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_foreColor(g)), false, false, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawEllipticalPie_iiiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void drawEllipticalPie(int xc, int yc, int rx, int ry, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->dbl[0], p->dbl[1], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_foreColor(g)), false, true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillEllipticalPie_iiiidd(NMParams p) // totalcross/ui/gfx/Graphics native public void fillEllipticalPie(int xc, int yc, int rx, int ry, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->dbl[0], p->dbl[1], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_backColor(g)), true, true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillEllipticalPieGradient_i(NMParams p) // totalcross/ui/gfx/Graphics native public void fillEllipticalPieGradient(int xc, int yc, int rx, int ry, double startAngle, double endAngle);
{
   TCObject g = p->obj[0];
   arcPiePointDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->dbl[0], p->dbl[1],
      gradientPixel(g, Graphics_foreColor(g)), gradientPixel(g, Graphics_backColor(g)), true, true, true);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawCircle_iii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawCircle(int xc, int yc, int r);
{
   TCObject g = p->obj[0];
   ellipseDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2], shapePixel(g, Graphics_foreColor(g)), shapePixel(g, Graphics_foreColor(g)), false, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillCircle_iii(NMParams p) // totalcross/ui/gfx/Graphics native public void fillCircle(int xc, int yc, int r);
{
   TCObject g = p->obj[0];
   ellipseDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2], shapePixel(g, Graphics_backColor(g)), shapePixel(g, Graphics_backColor(g)), true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillCircleGradient_iii(NMParams p) // totalcross/ui/gfx/Graphics native public void fillCircleGradient(int xc, int yc, int r);
{
   TCObject g = p->obj[0];
   ellipseDrawAndFill(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[2],
      gradientPixel(g, Graphics_foreColor(g)), gradientPixel(g, Graphics_backColor(g)), true, true);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_getPixel_ii(NMParams p) // totalcross/ui/gfx/Graphics native public int getPixel(int x, int y);
{
   TCObject g = p->obj[0];
   p->retI = getPixel(g, p->i32[0], p->i32[1]);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_setPixel_ii(NMParams p) // totalcross/ui/gfx/Graphics native public void setPixel(int x, int y);
{
   TCObject g = p->obj[0];
   setPixel(p->currentContext, g, p->i32[0], p->i32[1], shapePixel(g, Graphics_foreColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawLine_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawLine(int ax, int ay, int bx, int by);
{
   TCObject g = p->obj[0];
   drawLine(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], shapePixel(g, Graphics_foreColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawLine_iiiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawLine(int ax, int ay, int bx, int by, int c);
{
    TCObject g = p->obj[0];
    drawLine(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->i32[4]);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawDots_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawDots(int ax, int ay, int bx, int by);
{
   TCObject g = p->obj[0];
   drawDottedLine(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], Graphics_forePixel(g), Graphics_backPixel(g));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawRect_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawRect(int x, int y, int w, int h);
{
   TCObject g = p->obj[0];
   drawRect(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], shapePixel(g, Graphics_foreColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillRect_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void fillRect(int x, int y, int w, int h);
{
   TCObject g = p->obj[0];
   fillRect(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], shapePixel(g, Graphics_backColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillPolygon_IIi(NMParams p) // totalcross/ui/gfx/Graphics native public void fillPolygon(int []xPoints, int []yPoints, int nPoints);
{
   TCObject g = p->obj[0];
   TCObject xPoints = p->obj[1];
   TCObject yPoints = p->obj[2];
   int32 nPoints = p->i32[0];
   // fdie@ the vm has a 4bytes pointer!
   int32* xp = (int32 *)ARRAYOBJ_START(xPoints);
   int32* yp = (int32 *)ARRAYOBJ_START(yPoints);

   if (checkArrayRange(p->currentContext, xPoints, 0, nPoints) && checkArrayRange(p->currentContext, yPoints, 0, nPoints))
      fillPolygon(p->currentContext, g, xp, yp, nPoints, 0, 0, 0, 0, 0, shapePixel(g, Graphics_backColor(g)), shapePixel(g, Graphics_backColor(g)), false, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillPolygonGradient_IIi(NMParams p) // totalcross/ui/gfx/Graphics native public void fillPolygonGradient(int []xPoints, int []yPoints, int nPoints);
{
   TCObject g = p->obj[0];
   TCObject xPoints = p->obj[1];
   TCObject yPoints = p->obj[2];
   int32 nPoints = p->i32[0];
   // fdie@ the vm has a 4bytes pointer!
   int32* xp = (int32 *)ARRAYOBJ_START(xPoints);
   int32* yp = (int32 *)ARRAYOBJ_START(yPoints);

   if (checkArrayRange(p->currentContext, xPoints, 0, nPoints) && checkArrayRange(p->currentContext, yPoints, 0, nPoints))
      fillPolygon(p->currentContext, g, xp, yp, nPoints, 0, 0, 0, 0, 0,
         gradientPixel(g, Graphics_foreColor(g)), gradientPixel(g, Graphics_backColor(g)), true, false);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawPolygon_IIi(NMParams p) // totalcross/ui/gfx/Graphics native public void drawPolygon(int []xPoints, int []yPoints, int nPoints);
{
   TCObject g = p->obj[0];
   TCObject xPoints = p->obj[1];
   TCObject yPoints = p->obj[2];
   int32 nPoints = p->i32[0];
   // fdie@ the vm has a 4bytes pointer!
   int32* xp = (int32 *)ARRAYOBJ_START(xPoints);
   int32* yp = (int32 *)ARRAYOBJ_START(yPoints);

   if (checkArrayRange(p->currentContext, xPoints, 0, nPoints) && checkArrayRange(p->currentContext, yPoints, 0, nPoints))
   {
      drawPolygon(p->currentContext, g, xp, yp, nPoints, 0, 0, 0, 0, 0, shapePixel(g, Graphics_foreColor(g)));
      drawLine(p->currentContext, g, xp[0],yp[0],xp[nPoints-1],yp[nPoints-1], shapePixel(g, Graphics_foreColor(g)));
   }
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawPolyline_IIi(NMParams p) // totalcross/ui/gfx/Graphics native public void drawPolyline(int []xPoints, int []yPoints, int nPoints);
{
   TCObject g = p->obj[0];
   TCObject xPoints = p->obj[1];
   TCObject yPoints = p->obj[2];
   int32 nPoints = p->i32[0];
   // fdie@ the vm has a 4bytes pointer!
   int32* xp = (int32 *)ARRAYOBJ_START(xPoints);
   int32* yp = (int32 *)ARRAYOBJ_START(yPoints);

   if (checkArrayRange(p->currentContext, xPoints, 0, nPoints) && checkArrayRange(p->currentContext, yPoints, 0, nPoints))
      drawPolygon(p->currentContext, g, xp, yp, nPoints, 0, 0, 0, 0, 0, shapePixel(g, Graphics_foreColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawText_siii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawText(String text, int x, int y, int justifyWidth);
{
	TCObject text;
	TCObject g = p->obj[0];
	if ((text = p->obj[1]) != null)
		drawText(p->currentContext, g, String_charsStart(text), String_charsLen(text), p->i32[0], p->i32[1], Graphics_forePixel(g), p->i32[2]);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawRoundRect_iiiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawRoundRect(int x, int y, int width, int height, int r);
{
   TCObject g = p->obj[0];
   drawRoundRect(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->i32[4], shapePixel(g, Graphics_foreColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fillRoundRect_iiiii(NMParams p) // totalcross/ui/gfx/Graphics native public void fillRoundRect(int x, int y, int width, int height, int r);
{
   TCObject g = p->obj[0];
   fillRoundRect(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3], p->i32[4], shapePixel(g, Graphics_backColor(g)));
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_copyRectNative_giiiiiib(NMParams p) // totalcross/ui/gfx/Graphics native private int copyRectNative(totalcross.ui.gfx.GfxSurface surface, int x, int y, int width, int height, int dstX, int dstY, boolean allowOpaqueWritePixels);
{
   TCObject hDest = p->obj[0];
   TCObject hOrig = p->obj[1];
   p->retI = 0;
   if (hOrig)
      drawSurface(p->currentContext, hDest, hOrig, p->i32[0], p->i32[1], p->i32[2], p->i32[3],
         p->i32[4], p->i32[5], true, p->i32[6], &p->retI);
}

//////////////////////////////////////////////////////////////////////////
TC_API void tuSRR_moveRaster_iiiiiiiiiiiii(NMParams p) // totalcross/ui/ScrollRasterReuse native private static int moveRaster(int srcX, int srcY, int width, int height, int dstX, int dstY, int viewportX, int viewportY, int viewportWidth, int viewportHeight, int surfaceWidth, int surfaceHeight, int stridePixels);
{
#if TC_GRAPHICS_SOFTWARE && !TC_RENDERER_SKIA && !TC_GRAPHICS_GLES
   int32 srcX = p->i32[0];
   int32 srcY = p->i32[1];
   int32 width = p->i32[2];
   int32 height = p->i32[3];
   int32 dstX = p->i32[4];
   int32 dstY = p->i32[5];
   int32 viewportX = p->i32[6];
   int32 viewportY = p->i32[7];
   int32 viewportWidth = p->i32[8];
   int32 viewportHeight = p->i32[9];
   int32 surfaceWidth = p->i32[10];
   int32 surfaceHeight = p->i32[11];
   int32 stridePixels = p->i32[12];
   TCObject pixelsObject;
   uint64 requiredPixels;
   Pixel32 *pixels;
   int32 row;
   bool screenUnlocked;

   if (p->currentContext == null || width <= 0 || height <= 0 || viewportWidth <= 0 || viewportHeight <= 0
       || srcX != viewportX || dstX != viewportX || width != viewportWidth
       || (int64)srcX < 0 || (int64)viewportX < 0 || (int64)srcY < viewportY
       || (int64)dstY < viewportY || (int64)viewportX + viewportWidth > surfaceWidth
       || (int64)viewportY + viewportHeight > surfaceHeight
       || (int64)srcY + height > (int64)viewportY + viewportHeight
       || (int64)dstY + height > (int64)viewportY + viewportHeight)
   {
      p->retI = 2;
      return;
   }

   // Follow updateScreen's screen-lock order so it cannot read the array mid-copy.
   LOCKVAR(screen);
   pixelsObject = screen.mainWindowPixels;
   if (!screen.surfaceReady || screen.pendingChangeFlags != SCREEN_CHANGE_NONE
       || screen.screenW <= 0 || screen.screenH <= 0 || pixelsObject == null
       || pixelsObject != screen.mainWindowPixels || surfaceWidth != screen.screenW
       || surfaceHeight != screen.screenH || stridePixels != screen.screenW
       || stridePixels < surfaceWidth)
   {
      UNLOCKVAR(screen);
      p->retI = 2;
      return;
   }

   requiredPixels = (uint64)surfaceWidth * (uint64)surfaceHeight;
   if (requiredPixels > (uint64)ARRAYOBJ_LEN(pixelsObject))
   {
      UNLOCKVAR(screen);
      p->retI = 2;
      return;
   }

   if (p->currentContext == null || p->currentContext->fullDirty
       || p->currentContext->dirtyX1 != screen.screenW || p->currentContext->dirtyY1 != screen.screenH
       || p->currentContext->dirtyX2 != 0 || p->currentContext->dirtyY2 != 0)
   {
      UNLOCKVAR(screen);
      p->retI = 3;
      return;
   }

   if (!graphicsLock(&screen, true))
   {
      UNLOCKVAR(screen);
      p->retI = 4;
      return;
   }

   pixels = (Pixel32 *)ARRAYOBJ_START(pixelsObject);
   if (dstY > srcY)
   {
      for (row = height - 1; row >= 0; row--)
      {
         Pixel32 *source = pixels + (size_t)(srcY + row) * (size_t)stridePixels + (size_t)srcX;
         Pixel32 *destination = pixels + (size_t)(dstY + row) * (size_t)stridePixels + (size_t)dstX;
         xmemmove(destination, source, (size_t)width * sizeof(Pixel32));
      }
   }
   else
   {
      for (row = 0; row < height; row++)
      {
         Pixel32 *source = pixels + (size_t)(srcY + row) * (size_t)stridePixels + (size_t)srcX;
         Pixel32 *destination = pixels + (size_t)(dstY + row) * (size_t)stridePixels + (size_t)dstX;
         xmemmove(destination, source, (size_t)width * sizeof(Pixel32));
      }
   }

   screenUnlocked = graphicsLock(&screen, false);
   // There was no previous damage under LOCKVAR, so the copied viewport is the
   // complete dirty union for the next updateScreen conversion.
   p->currentContext->dirtyX1 = viewportX;
   p->currentContext->dirtyY1 = viewportY;
   p->currentContext->dirtyX2 = viewportX + viewportWidth;
   p->currentContext->dirtyY2 = viewportY + viewportHeight;
   if (viewportX == 0 && viewportY == 0 && viewportWidth == screen.screenW
       && viewportHeight == screen.screenH)
   {
      p->currentContext->fullDirty = true;
   }
   UNLOCKVAR(screen);
   p->retI = screenUnlocked ? 0 : 4;
#else
   p->retI = 1;
#endif
}

//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawRoundGradient_iiiiiiiii(NMParams p) // totalcross/ui/gfx/Graphics native public void drawRoundGradient(int startX, int startY, int endX, int endY, int topLeftRadius, int topRightRadius, int bottomLeftRadius, int bottomRightRadius,int startColor, int endColor);
{
   TCObject g = p->obj[0];
   drawRoundGradient(p->currentContext, g, p->i32[0],p->i32[1],p->i32[2],p->i32[3],p->i32[4],p->i32[5],p->i32[6],p->i32[7],p->i32[8],p->i32[9], p->i32[10]);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawImageNative_iiibb(NMParams p) // totalcross/ui/gfx/Graphics native private int drawImageNative(totalcross.ui.image.Image image, int x, int y, boolean doClip, boolean allowOpaqueWritePixels);
{
   TCObject surfDest = p->obj[0];
   TCObject surfOrig = p->obj[1];
   p->retI = 0;
   if (surfOrig) drawSurface(p->currentContext, surfDest, surfOrig, 0, 0,
      (int32)(Image_logicalWidth(surfOrig) * Image_hwScaleW(surfOrig)),
      (int32)(Image_logicalHeight(surfOrig) * Image_hwScaleH(surfOrig)),
      p->i32[0], p->i32[1], (bool)p->i32[2], p->i32[3], &p->retI);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawGeometryNative_oiibb(NMParams p) // totalcross/ui/gfx/Graphics native private int drawGeometryNative(Object plan, int x, int y, boolean doClip, boolean allowOpaqueWritePixels);
{
#if defined SKIA_H
   TCObject g = p->obj[0];
   TCObject plan = p->obj[1];
   p->retI = skiaDrawGeometryPlan(p->currentContext, g, plan, 0, 0,
      ImageDrawPlan_outputWidth(plan), ImageDrawPlan_outputHeight(plan),
      p->i32[0], p->i32[1], p->i32[2], false, false, p->i32[3]);
   if (p->retI & SKIA_IMAGE_DRAW_HANDLED) {
      imageRecordTestCounter(p->currentContext, "directDrawPlanExecutionCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_PHYSICAL_IDENTITY_HIT) {
      imageRecordTestCounter(p->currentContext, "physicalIdentityHitCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_PHYSICAL_IDENTITY_FALLBACK) {
      imageRecordTestCounter(p->currentContext, "physicalIdentityFallbackCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_TARGET_COLOR_MATERIALIZED) {
      imageRecordTestCounter(p->currentContext, "targetColorVariantMaterializationCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_TARGET_COLOR_HIT) {
      imageRecordTestCounter(p->currentContext, "targetColorVariantHitCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_TARGET_COLOR_FALLBACK) {
      imageRecordTestCounter(p->currentContext, "targetColorVariantFallbackCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_PHYSICAL_VARIANT_MATERIALIZED) {
      imageRecordTestCounter(p->currentContext, "physicalVariantMaterializationCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_PHYSICAL_VARIANT_HIT) {
      imageRecordTestCounter(p->currentContext, "physicalVariantHitCountForTest");
   }
   if (p->retI & SKIA_IMAGE_DRAW_PHYSICAL_VARIANT_FALLBACK) {
      imageRecordTestCounter(p->currentContext, "physicalVariantFallbackCountForTest");
   }
#else
   p->retI = 0;
#endif
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_copyGeometryNative_oiiiibb(NMParams p) // totalcross/ui/gfx/Graphics native private int copyGeometryNative(Object plan, int x, int y, int width, int height, boolean doClip, boolean allowOpaqueWritePixels);
{
#if defined SKIA_H
   TCObject g = p->obj[0];
   TCObject plan = p->obj[1];
   p->retI = skiaDrawGeometryPlan(p->currentContext, g, plan, p->i32[0], p->i32[1],
      p->i32[2], p->i32[3], 0, 0, p->i32[4], false, false, p->i32[5]);
   if (p->retI & SKIA_IMAGE_DRAW_HANDLED) {
      imageRecordTestCounter(p->currentContext, "directDrawPlanExecutionCountForTest");
   }
#else
   p->retI = 0;
#endif
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_copyRectPlanNative_oiiiiiib(NMParams p) // totalcross/ui/gfx/Graphics native private int copyRectPlanNative(Object plan, int x, int y, int width, int height, int dstX, int dstY, boolean doClip);
{
#if defined SKIA_H
   TCObject g = p->obj[0];
   TCObject plan = p->obj[1];
   p->retI = skiaDrawGeometryPlan(p->currentContext, g, plan, p->i32[0], p->i32[1],
      p->i32[2], p->i32[3], p->i32[4], p->i32[5], p->i32[6], true, true, false);
   if (p->retI & SKIA_IMAGE_DRAW_HANDLED) {
      imageRecordTestCounter(p->currentContext, "directDrawPlanExecutionCountForTest");
   }
   if ((p->retI & SKIA_IMAGE_DRAW_HANDLED) && !(p->retI & SKIA_IMAGE_DRAW_NOOP)
      && Graphics_isImageSurface(g)) {
      TCObject destination = Graphics_surface(g);
      Image_changed(destination) = true;
      imageBackingRecordMutation(destination, IMAGE_BACKING_OPACITY_UNKNOWN);
   }
#else
   p->retI = 0;
#endif
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_copyImageRectNative_iiiiibb(NMParams p) // totalcross/ui/gfx/Graphics native private int copyImageRectNative(totalcross.ui.image.Image image, int x, int y, int width, int height, boolean doClip, boolean allowOpaqueWritePixels);
{
   TCObject surfDest = p->obj[0];
   TCObject surfOrig = p->obj[1];
   p->retI = 0;
   if (surfOrig) drawSurface(p->currentContext, surfDest, surfOrig, p->i32[0], p->i32[1],
      p->i32[2], p->i32[3], 0, 0, (bool)p->i32[4], p->i32[5], &p->retI);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_setPixels_IIi(NMParams p) // totalcross/ui/gfx/Graphics native public void setPixels(int []xPoints, int []yPoints, int nPoints);
{
   TCObject g = p->obj[0];
   TCObject xPoints = p->obj[1];
   TCObject yPoints = p->obj[2];
   int32 nPoints = p->i32[0];
   Pixel c = shapePixel(g, Graphics_foreColor(g));

   // fdie@ the vm has a 4bytes pointer!
   int32 * xp = (int32 *)ARRAYOBJ_START(xPoints);
   int32 * yp = (int32 *)ARRAYOBJ_START(yPoints);

   if (checkArrayRange(p->currentContext, xPoints, 0, nPoints) && checkArrayRange(p->currentContext, yPoints, 0, nPoints))
      while (nPoints-- > 0)
         setPixel(p->currentContext, g, *xp++, *yp++, c);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_refresh_iiiiiif(NMParams p) // totalcross/ui/gfx/Graphics native public void refresh(int sx, int sy, int sw, int sh, int tx, int ty, totalcross.ui.font.Font f);
{
   TCObject g = p->obj[0];
   TCObject surf = Graphics_surface(g);
   int32 scrW,scrH;
   if (Surface_isImage(surf)) // update everything, because a screen rotation may have occured
   {
      scrW = Graphics_clipX2(g) = Graphics_width (g) = Graphics_pitch(g) = (int32)(Image_width(surf) * Image_hwScaleW(surf));
      scrH = Graphics_clipY2(g) = Graphics_height(g) = (int32)(Image_height(surf) * Image_hwScaleH(surf));
   }
   else
   {
      scrW = Graphics_clipX2(g) = Graphics_width (g) = Graphics_pitch(g) = screen.screenW;
      scrH = Graphics_clipY2(g) = Graphics_height(g) = screen.screenH;
   }
   Graphics_clipX1(g) = Graphics_minX(g) = max32(0,p->i32[0]);
   Graphics_clipY1(g) = Graphics_minY(g) = max32(0,p->i32[1]);
   Graphics_clipX2(g) = Graphics_maxX(g) = min32(p->i32[0]+p->i32[2],scrW);
   Graphics_clipY2(g) = Graphics_maxY(g) = min32(p->i32[1]+p->i32[3],scrH);
   Graphics_transX(g) = p->i32[4];
   Graphics_transY(g) = p->i32[5];
   if (p->obj[1]) Graphics_font(g) = p->obj[1];
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_drawImageNative_iiib(NMParams p) // totalcross/ui/gfx/Graphics native private int drawImageNative(totalcross.ui.image.Image image, int x, int y, boolean allowOpaqueWritePixels);
{
   //copyRect(image, 0, 0, image.getWidth(),image.getHeight(), x, y);
   TCObject surfDest = p->obj[0];
   TCObject surfOrig = p->obj[1];
   p->retI = 0;
   if (surfOrig) drawSurface(p->currentContext, surfDest, surfOrig, 0, 0,
      (int32)(Image_logicalWidth(surfOrig) * Image_hwScaleW(surfOrig)),
      (int32)(Image_logicalHeight(surfOrig) * Image_hwScaleH(surfOrig)),
      p->i32[0], p->i32[1], true, p->i32[2], &p->retI);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_getRGB_Iiiiii(NMParams p) // totalcross/ui/gfx/Graphics native public int getRGB(int []data, int offset, int x, int y, int w, int h);
{
   TCObject g = p->obj[0];
   TCObject data = p->obj[1];
   bool usedOpaqueWrite, containsAlpha, fullImageWrite;
   p->retI = getsetRGB(p->currentContext, g, data, p->i32[0], p->i32[1], p->i32[2], p->i32[3],
      p->i32[4], true, false, &usedOpaqueWrite, &containsAlpha, &fullImageWrite);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_setRGBNative_Iiiiiib(NMParams p) // totalcross/ui/gfx/Graphics native private long setRGBNative(int []data, int offset, int x, int y, int w, int h, boolean opaqueWriteEnabled);
{
   TCObject g = p->obj[0];
   TCObject data = p->obj[1];
   bool usedOpaqueWrite = false, containsAlpha = false, fullImageWrite = false;
   int32 copied = getsetRGB(p->currentContext, g, data, p->i32[0], p->i32[1], p->i32[2], p->i32[3],
      p->i32[4], false, p->i32[5] != 0, &usedOpaqueWrite, &containsAlpha, &fullImageWrite);
   if (copied > 0 && Graphics_isImageSurface(g)) {
      TCObject image = Graphics_surface(g);
      int32 opacity = IMAGE_BACKING_OPACITY_UNKNOWN;
#ifdef SKIA_H
      TCObject backing = Image_backing(image);
      opacity = containsAlpha ? IMAGE_BACKING_OPACITY_HAS_ALPHA
         : fullImageWrite ? IMAGE_BACKING_OPACITY_OPAQUE
         : backing ? ImageBacking_opacityState(backing) : IMAGE_BACKING_OPACITY_UNKNOWN;
#endif
      Image_changed(image) = true;
      imageBackingRecordMutation(image, opacity);
   }
   p->retL = ((int64)usedOpaqueWrite << 32) | ((uint32)copied);
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_fadeScreen_i(NMParams p) // totalcross/ui/gfx/Graphics native public static void fadeScreen(int fadeValue);
{
#ifndef SKIA_H
#ifdef __gl2_h_
   glFillRect(0,0,appW,appH,0,p->i32[0]);
#else   
   if (graphicsLock(&screen, true))
   {
      int32 fadeValue = p->i32[0], len,r,g,b;
      PixelConv *pixels = (PixelConv*)ARRAYOBJ_START(screen.mainWindowPixels);
      for (len = screen.screenH * screen.screenW; len-- > 0; pixels++)
      {
         r = pixels->r * fadeValue; pixels->r = (r+1 + (r >> 8)) >> 8;
         g = pixels->g * fadeValue; pixels->g = (g+1 + (g >> 8)) >> 8;
         b = pixels->b * fadeValue; pixels->b = (b+1 + (b >> 8)) >> 8;
      }
      graphicsLock(&screen, false);
   }                          
#endif
#else
   int32 fadeValue = p->i32[0];
   fadeScreen(p->currentContext, fadeValue);
#endif
}
//////////////////////////////////////////////////////////////////////////
TC_API void tugG_dither_iiii(NMParams p) // totalcross/ui/gfx/Graphics native public void dither(int x, int y, int w, int h);
{
   TCObject g = p->obj[0];
   dither(p->currentContext, g, p->i32[0], p->i32[1], p->i32[2], p->i32[3]);
}

#ifdef ENABLE_TEST_SUITE
#include "gfx_Graphics_test.h"
#endif
