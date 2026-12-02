// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only
import repro.longconstants.LongConstantValues;
import totalcross.sys.Vm;
import totalcross.ui.MainWindow;

public final class LongConstantDeviceRepro extends MainWindow {
  @Override
  public void initUI() {
    emit("STATIC_CONSTANT", LongConstantValues.STATIC_CONSTANT);
    emit("STATIC_SCALAR", LongConstantValues.STATIC_SCALAR);
    for (int i = 0; i < LongConstantValues.STATIC_VALUES.length; i++) {
      emit("STATIC_VALUES[" + i + "]", LongConstantValues.STATIC_VALUES[i]);
    }

    LongConstantValues values = new LongConstantValues();
    emit("INSTANCE_SCALAR", values.instanceScalar);
    for (int i = 0; i < values.instanceValues.length; i++) {
      emit("INSTANCE_VALUES[" + i + "]", values.instanceValues[i]);
    }

    long local = 32768L;
    emit("LOCAL_SCALAR", local);
    long[] runtimeValues = new long[3];
    runtimeValues[0] = 32767L;
    runtimeValues[1] = 32768L;
    runtimeValues[2] = 32769L;
    for (int i = 0; i < runtimeValues.length; i++) {
      emit("RUNTIME_VALUES[" + i + "]", runtimeValues[i]);
      emit("PARAM_RETURN[" + i + "]", LongConstantValues.identity(runtimeValues[i]));
    }
    emit("PARAM_DIRECT", LongConstantValues.identity(32768L));
    emit("RETURN_LITERAL", LongConstantValues.returnLiteral());
    emit("ARITHMETIC", LongConstantValues.addOne(9007199254740992L));

    for (int i = 0; i < LongConstantValues.DOUBLE_VALUES.length; i++) {
      Vm.debug("DOUBLE_VALUES[" + i + "]=" + LongConstantValues.DOUBLE_VALUES[i]);
    }
    exit(0);
  }

  private static void emit(String label, long value) {
    Vm.debug(label + "=" + value);
  }
}
