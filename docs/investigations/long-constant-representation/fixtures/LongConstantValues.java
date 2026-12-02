// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only
package repro.longconstants;

public final class LongConstantValues {
  public static final long STATIC_CONSTANT = 32768L;
  public static long STATIC_SCALAR = 32768L;
  public static final long[] STATIC_VALUES = {
      Long.MIN_VALUE, -32769L, -32768L, -32767L, -1L, 0L, 1L, 32767L,
      32768L, 32769L, 65535L, 65536L, 2147483647L, 2147483648L,
      9007199254740991L, 9007199254740992L, 9007199254740993L, Long.MAX_VALUE
  };
  public static final double[] DOUBLE_VALUES = {0.5, 32768.0, -12345.25};

  public long instanceScalar = 32768L;
  public long[] instanceValues = {-1L, 32768L, 9007199254740993L};

  public static long identity(long value) {
    return value;
  }

  public static long returnLiteral() {
    return 32768L;
  }

  public static long addOne(long value) {
    return value + 1L;
  }
}
