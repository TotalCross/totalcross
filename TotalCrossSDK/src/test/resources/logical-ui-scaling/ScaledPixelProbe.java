// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.io.File;
import totalcross.sys.Settings;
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

  private static void checkAlpha(Image image, int x, int y, int expected) throws Exception {
    byte[] row = new byte[image.getWidth() * 4];
    image.getPixelRow(row, y);
    int actual = row[x * 4 + 3] & 255;
    if (actual != expected) {
      throw new IllegalStateException("Alpha at " + x + "," + y + " expected " + expected + " got " + actual);
    }
  }

  private static void checkRaster() throws Exception {
    Image image = new Image(96, 96);
    Graphics g = image.getGraphics();
    g.foreColor = 0xFF0000;
    g.backColor = 0x0000FF;
    g.alpha = 128 << 24;
    g.fillPieGradient(48, 48, 40, 270, 90);
    checkAlpha(image, 64, 48, 128);
    checkAlpha(image, 32, 48, 0);
    g.drawRect(8, 32, 16, 32);
    checkAlpha(image, 7, 48, 0);
    checkAlpha(image, 8, 48, 128);
    checkAlpha(image, 9, 48, 0);

    g.alpha = 255 << 24;
    g.fillRect(0, 0, 4, 4);
    g.alpha = 128 << 24;
    g.setPixel(1, 1);
    checkAlpha(image, 1, 1, 128);
    g.alpha = 0;
    g.setPixel(2, 1);
    checkAlpha(image, 2, 1, 0);
  }

  private static void writeCompletionMarker() throws Exception {
    byte[] bytes = "TC_SCALED_READBACK_AND_RASTER_PASS".getBytes();
    File marker = new File(Settings.appPath + "/tc-pixel-pass.txt", File.CREATE_EMPTY);
    try {
      if (marker.writeBytes(bytes, 0, bytes.length) != bytes.length) {
        throw new IllegalStateException("Incomplete pixel probe marker");
      }
    } finally {
      marker.close();
    }
  }

  public void initUI() {
    try {
      check();
      checkRaster();
      writeCompletionMarker();
      MainWindow.exit(0);
    } catch (Exception e) {
      e.printStackTrace();
      MainWindow.exit(1);
    }
  }
}
