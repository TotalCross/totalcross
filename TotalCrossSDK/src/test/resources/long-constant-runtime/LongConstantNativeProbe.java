// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.io.File;
import totalcross.sys.Settings;
import totalcross.ui.MainWindow;

/** Standalone deployed probe; Python supplies the independent value oracle. */
public final class LongConstantNativeProbe extends MainWindow {
  @Override
  public void initUI() {
    System.out.println("TC_STARTUP_MARKER");
    System.out.println("TC_PATH_MARKER appPath=" + Settings.appPath + " vmPath=" + Settings.vmPath);

    emitLong("static.constant", StaticValues.CONSTANT);
    emitLong("static.scalar", StaticValues.SCALAR);
    emitLongArray("static.array", StaticValues.VALUES);

    InstanceValues instance = new InstanceValues();
    emitLong("instance.scalar", instance.scalar);
    emitLongArray("instance.array", instance.values);

    emitLong("local.scalar", 32768L);
    emitLongArray("runtime.array", runtimeWrites());
    for (int i = 0; i < StaticValues.VALUES.length; i++) {
      emitLong("parameter.array[" + i + "]", identity(StaticValues.VALUES[i]));
    }
    emitLong("parameter.direct", identity(32768L));
    emitLong("return.literal", returnLiteral());
    emitLong("arithmetic", addOne(9007199254740992L));

    for (int i = 0; i < StaticValues.INT_VALUES.length; i++) {
      System.out.println("LC|int.array[" + i + "]|" + StaticValues.INT_VALUES[i]);
    }
    for (int i = 0; i < StaticValues.DOUBLE_VALUES.length; i++) {
      System.out.println("LC|double.array[" + i + "]|" + StaticValues.DOUBLE_VALUES[i]);
    }

    writeCompletionMarker();
    System.out.println("TC_LONG_CONSTANT_PROBE_COMPLETE");
    MainWindow.exit(0);
  }

  private static long[] runtimeWrites() {
    long[] values = new long[9];
    values[0] = -32769L;
    values[1] = -32768L;
    values[2] = -32767L;
    values[3] = 32767L;
    values[4] = 32768L;
    values[5] = 32769L;
    values[6] = 65535L;
    values[7] = 65536L;
    values[8] = 65537L;
    return values;
  }

  private static long identity(long value) {
    return value;
  }

  private static long returnLiteral() {
    return 32768L;
  }

  private static long addOne(long value) {
    return value + 1L;
  }

  private static void emitLong(String key, long value) {
    System.out.println("LC|" + key + "|" + value);
  }

  private static void emitLongArray(String key, long[] values) {
    for (int i = 0; i < values.length; i++) {
      emitLong(key + "[" + i + "]", values[i]);
    }
  }

  private static void writeCompletionMarker() {
    byte[] marker = "TC_LONG_CONSTANT_PROBE_COMPLETE\n".getBytes();
    try {
      File output = new File(Settings.appPath + "/tc-long-constant-runtime-pass.txt", File.CREATE_EMPTY);
      if (output.writeBytes(marker, 0, marker.length) != marker.length) {
        throw new IllegalStateException("long constant completion marker write failed");
      }
      output.close();
    } catch (Exception failure) {
      throw new IllegalStateException("long constant completion marker failed", failure);
    }
  }

  private static final class StaticValues {
    static final long CONSTANT = 32768L;
    static long SCALAR = 32768L;
    static final long[] VALUES = {
        Long.MIN_VALUE, -2147483649L, -2147483648L, -2147483647L,
        -131073L, -131072L, -131071L, -32769L, -32768L, -32767L,
        -1L, 0L, 1L, 32767L, 32768L, 32769L, 65535L, 65536L, 65537L,
        131071L, 131072L, 131073L, 2147483647L, 2147483648L, 2147483649L,
        9007199254740991L, 9007199254740992L, 9007199254740993L, Long.MAX_VALUE
    };
    static final int[] INT_VALUES = {
        Integer.MIN_VALUE, -32769, -32768, -32767, -1, 0, 1,
        32767, 32768, 32769, 65535, 65536, 65537, Integer.MAX_VALUE
    };
    static final double[] DOUBLE_VALUES = {0.5, 32768.0, 65536.0, -12345.25};
  }

  private static final class InstanceValues {
    long scalar = 32768L;
    long[] values = {32767L, 32768L, 32769L, 65535L, 65536L, 65537L,
        Long.MIN_VALUE, Long.MAX_VALUE};
  }
}
