// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.io.File;
import totalcross.sys.Settings;
import totalcross.ui.MainWindow;
import totalcross.ui.gfx.Graphics;
import totalcross.ui.image.Image;

public class GradientProbe extends MainWindow {
  static String probe() throws Exception {
    String[] names = {"pieLeft","pieRight","ellipticalPie","polygon","ellipse","circle","roundV","roundH","shadeV","shadeH","cylindric","solid"};
    int[] levels = {255,128,0};
    StringBuilder report = new StringBuilder();
    for (int j=0; j<levels.length; j++) {
      int a=levels[j];
      for (int i=0; i<names.length; i++) {
        Image img = new Image(96,96);
        Graphics g = img.getGraphics();
        g.alpha = a << 24;
        int from = 0x142D3B, to = 0x72829A;
        g.foreColor=from; g.backColor=to;
        int x=32, y=48;
        switch(i) {
          case 0: g.fillPieGradient(48,48,40,90,270); break;
          case 1: g.fillPieGradient(48,48,40,270,90); x=64; break;
          case 2: g.fillEllipticalPieGradient(48,48,40,32,90,270); break;
          case 3: g.fillPolygonGradient(new int[]{8,88,88,8},new int[]{8,8,88,88},4); break;
          case 4: g.fillEllipseGradient(48,48,40,30); break;
          case 5: g.fillCircleGradient(48,48,40); break;
          case 6: case 7: g.drawRoundGradient(8,8,88,88,6,6,6,6,from,to,i==6); break;
          case 8: case 9: g.fillShadedRect(8,8,80,80,false,i==9,from,to,100); break;
          case 10: g.drawCylindricShade(from,to,8,8,80,80); break;
          default: g.fillCircle(48,48,40);
        }
        byte[] row = new byte[384];
        if (a == 255 && i == 2) {
          img.getPixelRow(row,12);
          if ((row[40*4+3]&255) != 0) throw new Exception("Wrong vertical radius");
        }
        img.getPixelRow(row,y);
        if (a == 255 && i < 2 && (row[(96-x)*4+3]&255) != 0) {
          throw new Exception("Painted the opposite sector");
        }
        int p=4*x;
        report.append(names[i]).append(" ").append(a).append(" ").append(row[p+3]&255)
          .append(" ").append(row[p]&255).append(" ").append(row[p+1]&255).append(" ").append(row[p+2]&255).append("\n");
      }
    }
    return report.toString();
  }

  public void initUI() {
    try {
      byte[] bytes=probe().getBytes();
      File f=new File(Settings.appPath + "/result.txt",File.CREATE_EMPTY);
      f.writeBytes(bytes,0,bytes.length);
      f.close();
    } catch (Exception e) { e.printStackTrace(); }
  }
}
