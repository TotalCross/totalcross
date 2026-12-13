// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package probe;
import totalcross.ui.Label;
import totalcross.ui.MainWindow;
public class ReleaseProbe extends MainWindow {
    public ReleaseProbe() { super("ReleaseProbe", NO_BORDER); }
    @Override public void initUI() {
        add(new Label("TotalCross 7.3.0"), CENTER, CENTER);
    }
}
