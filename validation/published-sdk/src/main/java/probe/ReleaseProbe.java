// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package probe;
import totalcross.io.File;
import totalcross.sys.Settings;
import totalcross.ui.Label;
import totalcross.ui.MainWindow;
public class ReleaseProbe extends MainWindow {
    public ReleaseProbe() { super("ReleaseProbe", NO_BORDER); }
    @Override public void initUI() {
        add(new Label("TotalCross 7.3.0"), CENTER, CENTER);
        if (Settings.isIOS() || Settings.ANDROID.equals(Settings.platform)) return;
        try {
            byte[] marker = "TC_UI_READY".getBytes();
            File f = new File(Settings.appPath + "/probe-ready.txt", File.CREATE_EMPTY);
            try {
                f.writeBytes(marker, 0, marker.length);
            } finally {
                f.close();
            }
            System.out.println("TC_UI_READY");
        } catch (Exception e) {
            e.printStackTrace();
            MainWindow.exit(1);
        }
    }
}
