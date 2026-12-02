// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

public final class FieldArrayRepro {
  static final class State {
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

  public static void main(String[] args) {
    State state = new State();
    String[] names = state.names;
    long[] values = state.values;
    if (state.count != 0 || state.lastValue != -1L
        || names.length != 64 || values.length != 64) {
      throw new AssertionError("initial state mismatch");
    }
    for (int i = 0; i < 4; i++) {
      state.write();
    }
    if (state.names != names || state.values != values || state.count != 4
        || state.lastValue != 12345L) {
      throw new AssertionError("field identity or scalar state mismatch");
    }
    for (int i = 0; i < state.count; i++) {
      if (!"checkpoint".equals(names[i]) || values[i] != 12345L) {
        throw new AssertionError("array contents mismatch at " + i);
      }
    }
    System.out.printf("count=%d names.length=%d values.length=%d names[0]=%s values[0]=%d lastValue=%d%n",
        state.count, names.length, values.length, names[0], values[0], state.lastValue);
  }
}
