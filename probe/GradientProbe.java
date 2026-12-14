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
    String[] names={"rect","circle","ellipse","polygon","pie","round","shadeV","shadeH","vista","cyl","stroke","adjacent","line","pixel","shader","twice","staleBack","staleFore","shadeOnce","cylFill","shadeFirst","shadeSecond","sameStroke","overBlue","resetBack","resetFore","orBack","bandOverlap","bandSingle","bandStart","orFore","partialClear"};
    int[] levels={255,128,64,0};
    StringBuilder out=new StringBuilder();
    for(int i=0;i<names.length;i++) for(int a:levels){
      Image img=new Image(96,96);
      Graphics g=img.getGraphics();
      int c=0xEE2211,d=0x33CCAA;
      g.foreColor=c;g.backColor=c;g.alpha=a<<24;
      int x=32,y=48;
      switch(i){
        case 24:case 26:
          g.alpha=(i==24?255:64)<<24;g.fillShadedRect(0,0,4,4,false,false,c,d,100);
          if(i==24)g.backColor &= 0xffffff;
          g.alpha=a<<24;g.fillRect(8,8,80,80);break;
        case 25:case 30:
          g.alpha=(i==25?255:64)<<24;g.drawCylindricShade(0x142D3B,0x72829A,0,0,8,8);
          if(i==25)g.foreColor &= 0xffffff;
          g.alpha=a<<24;g.drawRect(32,32,32,32);break;
        case 27:case 28:case 29:
          for(int k=8;k<88;k++)g.drawRoundGradient(8,k,88,k+(i==28?1:2),0,0,0,0,c,c,true);
          if(i==29)y=8;break;
        case 31:
          g.alpha=255<<24;g.backColor=255;g.fillRect(8,8,80,80);g.alpha=a<<24;g.backColor=c;g.fillRect(8,8,80,80);break;
        case 0:g.fillRect(8,8,80,80);break;
        case 1:g.fillCircle(48,48,40);break;
        case 2:g.fillEllipse(48,48,40,32);break;
        case 3:g.fillPolygon(new int[]{8,88,88,8},new int[]{8,8,88,88},4);break;
        case 4:g.fillPie(48,48,40,90,270);break;
        case 5:g.fillRoundRect(8,8,80,80,6);break;
        case 6:case 7:case 20:case 21:g.fillShadedRect(8,8,80,80,false,i==7,c,d,100);if(i>=20)y=i-12;break;
        case 8:g.fillVistaRect(8,8,80,80,c,false,false);break;
        case 9:g.drawCylindricShade(0x142D3B,0x72829A,8,8,80,80);break;
        case 10:case 11:case 22:g.drawRect(32,32,32,32);if(i==11)g.drawRect(33,33,30,30);if(i==22)g.drawRect(32,32,32,32);break;
        case 12:g.drawLine(32,32,32,64);break;
        case 13:g.setPixel(32,48);break;
        case 14:case 15:case 23:
          if(i==23){g.alpha=255<<24;g.backColor=255;g.fillRect(8,8,80,80);g.alpha=a<<24;}
          for(int k=0;k<(i==15?2:1);k++)g.drawRoundGradient(8,8,88,88,0,0,0,0,c,c,true);
          break;
        case 16:g.alpha=255<<24;g.fillShadedRect(0,0,4,4,false,false,c,d,100);g.alpha=a<<24;g.fillRect(8,8,80,80);break;
        case 17:g.alpha=255<<24;g.drawCylindricShade(0x142D3B,0x72829A,0,0,8,8);g.alpha=a<<24;g.drawRect(32,32,32,32);break;
        case 18:for(int k=0;k<80;k++)g.fillRect(8,8+k,80,1);break;
        case 19:for(int k=0;k<40;k++){g.fillRect(8+k,8+k,80-2*k,1);g.fillRect(8+k,87-k,80-2*k,1);g.fillRect(8+k,9+k,1,78-2*k);g.fillRect(87-k,9+k,1,78-2*k);}break;
      }
      byte[] row=new byte[384];
      if (i>=6 && i<=9) {
        for(int yy=0;yy<96;yy++) {
          img.getPixelRow(row,yy);
          for(int xx=0;xx<96;xx++) {
            int expected=xx>=8 && xx<88 && yy>=8 && yy<88 ? a : 0;
            if ((row[4*xx+3]&255)!=expected) {
              throw new Exception(names[i]+" coverage at "+xx+","+yy+" expected "+expected+" got "+(row[4*xx+3]&255));
            }
          }
        }
      }
      img.getPixelRow(row,y);
      out.append(names[i]).append(" ").append(a);
      for(int k=-1;k<=1;k++)out.append(" ").append(row[4*(x+k)+3]&255);
      out.append(" ").append(row[4*x]&255).append(" ").append(row[4*x+1]&255).append(" ").append(row[4*x+2]&255).append("\n");
    }
    return out.toString();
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
