// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.sys.Vm;
import totalcross.ui.MainWindow;

public final class FieldMatrixApp extends MainWindow {
  @Override
  public void initUI() {
    Vm.debug("TC_FIELD_MATRIX_" + FieldMatrixModel.verify());
    exit(0);
  }
}
