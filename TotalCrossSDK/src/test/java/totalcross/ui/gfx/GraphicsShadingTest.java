// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package totalcross.ui.gfx;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

import totalcross.sys.Settings;
import totalcross.ui.image.Image;

class GraphicsShadingTest {
  @Test
  void helpersKeepAlphaOutOfReusableColors() throws Exception {
    Image image = new Image(40, 40);
    Graphics g = image.getGraphics();
    g.alpha = 64 << 24;
    g.fillShadedRect(0, 0, 8, 8, false, false, 0, 0xFFFFFF, 100);
    int background = g.backColor;
    g.drawCylindricShade(0, 0xFFFFFF, 0, 0, 8, 8);
    assertEquals(background, g.backColor);
    assertEquals(0, (g.backColor | g.foreColor) >>> 24);
    g.alpha = 128 << 24;
    g.fillRect(12, 12, 4, 4);
    g.drawRect(20, 20, 5, 5);
    assertEquals(128, image.getPixels()[13 * 40 + 13] >>> 24);
    assertEquals(128, image.getPixels()[22 * 40 + 20] >>> 24);
    g.drawVistaRect(0, 0, 8, 8, 1, 2, 3, 4);
    assertEquals(4, g.foreColor);
    g.drawArrow(0, 0, 3, Graphics.ARROW_UP, false, 5);
    assertEquals(5, g.foreColor);
    g.draw3dRect(0, 0, 4, 4, Graphics.R3D_FILL, false, false, null);
    assertEquals(background, g.backColor);
  }

  @Test
  void shadingCoversExactlyTheTranslatedBounds() throws Exception {
    for (int mode = 0; mode < 3; mode++) {
      for (int width : new int[] {1, 2, 19, 20}) {
        Image image = new Image(32, 32);
        Graphics g = image.getGraphics();
        g.alpha = 128 << 24;
        g.translate(3, 4);
        if (mode == 2) {
          g.drawCylindricShade(0, 0xFFFFFF, 1, 2, width, 21);
        } else {
          g.fillShadedRect(1, 2, width, 21, false, mode == 1, 0, 0xFFFFFF, 100);
        }
        int[] pixels = image.getPixels();
        for (int y = 0; y < 32; y++) {
          for (int x = 0; x < 32; x++) {
            boolean inside = x >= 4 && x < 4 + width && y >= 6 && y < 27;
            assertEquals(inside ? 128 : 0, pixels[y * 32 + x] >>> 24);
          }
        }
      }
    }
  }

  @Test
  void clippingPreservesTheColorAndAlphaOfEachVisibleBand() throws Exception {
    int previous = Settings.screenBPP;
    try {
      Settings.screenBPP = 32;
      checkClippedBands(true);
      Settings.screenBPP = 16;
      // Error diffusion depends on neighboring pixels inside the clip.
      checkClippedBands(false);
    } finally {
      Settings.screenBPP = previous;
    }
  }

  private static void checkClippedBands(boolean exactRgb) throws Exception {
    for (int mode = 0; mode < 3; mode++) {
      Image full = new Image(40, 40);
      Image clipped = new Image(40, 40);
      for (Image image : new Image[] {full, clipped}) {
        Graphics g = image.getGraphics();
        g.alpha = 64 << 24;
        g.translate(3, 4);
        if (image == clipped) {
          g.setClip(4, 5, 13, 15);
        }
        if (mode == 2) {
          g.drawCylindricShade(0x112233, 0xAACCEE, 1, 2, 19, 21);
        } else {
          g.fillShadedRect(1, 2, 19, 21, true, mode == 1, 0x112233, 0xAACCEE, 100);
        }
      }
      int[] original = full.getPixels(), actual = clipped.getPixels();
      for (int i = 0; i < actual.length; i++) {
        int x = i % 40, y = i / 40;
        boolean visible = x >= 7 && x < 20 && y >= 9 && y < 24;
        if (visible && !exactRgb && mode == 2) {
          assertEquals(64, actual[i] >>> 24);
        } else {
          assertEquals(visible ? original[i] : 0, actual[i]);
        }
      }
    }
  }
}
