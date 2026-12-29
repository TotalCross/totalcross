// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.io.File;
import totalcross.sys.Settings;
import totalcross.ui.MainWindow;
import totalcross.ui.gfx.Graphics;
import totalcross.ui.image.Image;

/** Run check() on JavaSE and deploy this class to exercise the native pixel bridges. */
public class ScaledPixelProbe extends MainWindow {
  public static void check() throws Exception {
    double[] scales = {1, 1.5, 2, 3, 4};
    for (double scale : scales) {
      for (int alpha : new int[] {255, 128, 0}) {
        checkPixelCells(scale, false, alpha);
        checkPixelCells(scale, true, alpha);
      }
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

  // Compare every physical pixel independently of Graphics.getPixel. A matching
  // read and write at the same unscaled address can hide a misplaced cell.
  private static void checkPixelCells(double scale, boolean translated, int alpha) throws Exception {
    Image image = Image.createLogical(8, 8, scale);
    Graphics g = image.getGraphics();
    g.backColor = 0x0000FF;
    g.alpha = 255 << 24;
    g.fillRect(0, 0, 8, 8);
    int tx = translated ? 2 : 0;
    int ty = translated ? 1 : 0;
    g.translate(tx, ty);
    g.foreColor = alpha == 0 ? 0 : 0xFF0000;
    g.alpha = alpha << 24;
    g.setPixel(-tx, -ty);
    g.setPixels(new int[] {7 - tx, -tx, 7 - tx}, new int[] {-ty, 7 - ty, 7 - ty}, 3);
    g.setClip(2 - tx, 2 - ty, 4, 4);
    g.setPixel(2 - tx, 3 - ty);
    g.setPixel(1 - tx, 3 - ty); // outside left
    g.setPixels(new int[] {3 - tx, 5 - tx, 6 - tx, 4 - tx, 4 - tx},
        new int[] {2 - ty, 5 - ty, 3 - ty, 1 - ty, 6 - ty}, 5);
    if (g.getPixel(1 - tx, 3 - ty) != -1 || g.getPixel(6 - tx, 3 - ty) != -1) {
      throw new IllegalStateException("Pixel clip at scale " + scale);
    }
    g.clearClip();

    byte[] row = new byte[image.getPixelWidth() * 4];
    int color = g.foreColor | (alpha << 24);
    for (int y = 0; y < 8; y++) {
      for (int py = (int) Math.round(y * scale); py < Math.round((y + 1) * scale); py++) {
        image.getPixelRow(row, py);
        for (int x = 0; x < 8; x++) {
          boolean corner = (x == 0 || x == 7) && (y == 0 || y == 7);
          boolean written = corner || (x == 2 && y == 3) || (x == 3 && y == 2) || (x == 5 && y == 5);
          int expected = written ? color : 0xFF0000FF;
          if (py == Math.round(y * scale) && (g.getPixel(x - tx, y - ty) & 0xFFFFFF) != (expected & 0xFFFFFF)) {
            throw new IllegalStateException("Logical pixel " + x + "," + y + " at scale " + scale + " alpha " + alpha);
          }
          for (int px = (int) Math.round(x * scale); px < Math.round((x + 1) * scale); px++) {
            int i = px * 4;
            int actual = ((row[i + 3] & 255) << 24) | ((row[i] & 255) << 16)
                | ((row[i + 1] & 255) << 8) | (row[i + 2] & 255);
            if (actual != expected) {
              throw new IllegalStateException("Physical pixel " + px + "," + py + " at scale " + scale
                  + " expected " + expected + " got " + actual);
            }
          }
        }
      }
    }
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
