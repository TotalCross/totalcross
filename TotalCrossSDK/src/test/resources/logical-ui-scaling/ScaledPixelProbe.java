// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.ui.MainWindow;
import totalcross.ui.gfx.Graphics;
import totalcross.ui.image.Image;

/** Run check() on JavaSE and deploy this class to exercise the native getPixel bridge. */
public class ScaledPixelProbe extends MainWindow {
  public static void check() throws Exception {
    double[] scales = {1, 1.5, 2, 3, 4};
    for (double scale : scales) {
      Image image = Image.createLogical(24, 24, scale);
      Graphics g = image.getGraphics();
      g.backColor = 0x0000FF;
      g.fillRect(0, 0, 24, 24);
      g.backColor = 0xFF0000;
      g.fillRect(8, 8, 8, 8);
      g.translate(2, 4);
      g.setClip(0, 0, 18, 16);
      if ((g.getPixel(8, 6) & 0xFFFFFF) != 0xFF0000
          || (g.getPixel(2, 6) & 0xFFFFFF) != 0x0000FF
          || (g.getPixel(8, 2) & 0xFFFFFF) != 0x0000FF
          || g.getPixel(18, 6) != -1 || g.getPixel(8, 16) != -1) {
        throw new IllegalStateException("Scaled readback failed at " + scale);
      }
    }
    System.out.println("TC_SCALED_READBACK_PASS");
  }

  public void initUI() {
    try {
      check();
      MainWindow.exit(0);
    } catch (Exception e) {
      e.printStackTrace();
      MainWindow.exit(1);
    }
  }
}
