// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package totalcross.ui.gfx;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;

import java.util.function.Consumer;

import org.junit.jupiter.api.Test;

import totalcross.ui.image.Image;

class GraphicsGradientTest {
  @Test
  void gradientsKeepAlphaOnImageScanlines() throws Exception {
    check("left pie", 32, g -> g.fillPieGradient(48, 48, 40, 90, 270));
    check("wrapped pie", 64, g -> g.fillPieGradient(48, 48, 40, 270, 90));
    check("elliptical pie", 32, g -> g.fillEllipticalPieGradient(48, 48, 40, 32, 90, 270));
    check("circle", 32, g -> g.fillCircleGradient(48, 48, 40));
    check("ellipse", 32, g -> g.fillEllipseGradient(48, 48, 40, 30));
    check("polygon", 32, g -> g.fillPolygonGradient(new int[] {8, 88, 88, 8}, new int[] {8, 8, 88, 88}, 4));
    check("rounded rectangle", 32, g -> g.drawRoundGradient(8, 8, 88, 88, 6, 6, 6, 6, 0x142D3B, 0x72829A, true));
  }

  @Test
  void gradientPiesRespectSweepAndVerticalRadius() throws Exception {
    Image image = new Image(96, 96);
    Graphics g = image.getGraphics();
    g.alpha = 64 << 24;
    g.fillEllipticalPieGradient(48, 48, 40, 32, 270, 90);
    int[] pixels = image.getPixels();
    assertEquals(64, pixels[48 * 96 + 64] >>> 24);
    assertEquals(0, pixels[48 * 96 + 32] >>> 24);
    assertEquals(0, pixels[12 * 96 + 56] >>> 24);
  }

  private static void check(String name, int x, Consumer<Graphics> draw) throws Exception {
    for (int alpha : new int[] {255, 128, 64, 0}) {
      Image image = new Image(96, 96);
      Graphics g = image.getGraphics();
      g.alpha = alpha << 24;
      g.foreColor = 0x142D3B;
      g.backColor = 0x72829A;
      draw.accept(g);
      int[] pixels = image.getPixels();
      assertEquals(0, pixels[0], name);
      int middle = pixels[48 * 96 + x];
      int upper = pixels[25 * 96 + x];
      assertEquals(alpha, middle >>> 24, name);
      assertEquals(alpha, upper >>> 24, name);
      assertNotEquals(middle & 0xFFFFFF, upper & 0xFFFFFF, name);
    }
  }
}
