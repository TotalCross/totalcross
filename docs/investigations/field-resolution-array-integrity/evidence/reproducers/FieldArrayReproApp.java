// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.sys.Vm;
import totalcross.ui.MainWindow;

public final class FieldArrayReproApp extends MainWindow {
  private static final class State {
    String[] names = new String[64];
    long[] values = new long[64];
    int count;
    long lastValue = -1L;

    void write() {
      names[count] = "checkpoint";
      values[count] = 12345L;
      lastValue = values[count];
      count++;
    }
  }

  private State state;

  @Override
  public void initUI() {
    state = new State();
    State current = state;
    Vm.debug("count.before=" + current.count);
    Vm.debug("names.length=" + current.names.length);
    Vm.debug("values.length=" + current.values.length);
    for (int i = 0; i < 4; i++) {
      current.write();
    }
    Vm.debug("count.after=" + current.count);
    Vm.debug("names[0]=" + current.names[0]);
    Vm.debug("values[0]=" + current.values[0]);
    Vm.debug("lastValue=" + current.lastValue);
    exit(0);
  }
}
