// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only
package tc.tools.converter;

final class LongConstantRepresentationFixture {
  static final long STATIC_CONSTANT = 32768L;
  static long staticScalar = 32768L;
  static final long[] staticValues = {
      Long.MIN_VALUE, -2147483649L, -2147483648L, -2147483647L,
      -131073L, -131072L, -131071L, -32769L, -32768L, -32767L,
      -1L, 0L, 1L, 32767L, 32768L, 32769L, 65535L, 65536L, 65537L,
      131071L, 131072L, 131073L, 2147483647L, 2147483648L, 2147483649L,
      9007199254740991L, 9007199254740992L, 9007199254740993L, Long.MAX_VALUE
  };
  static final double[] doubleValues = {0.5, 32768.0, 65536.0, -12345.25};

  long instanceScalar = 32768L;
  long[] instanceValues = {-1L, 32767L, 32768L, 32769L, 65535L, 65536L, 65537L,
      9007199254740993L};

  static void runtimeArrayWrite(long[] values) {
    values[0] = 32768L;
    values[1] = 32769L;
    values[2] = 65535L;
    values[3] = 65536L;
    values[4] = 65537L;
  }

  static long localValue() {
    long value = 32768L;
    return value;
  }

  static long identity(long value) {
    return value;
  }

  static long directParameter() {
    return identity(32768L);
  }

  static long literalReturn() {
    return 32768L;
  }

  static long addOne(long value) {
    return value + 1L;
  }
}
