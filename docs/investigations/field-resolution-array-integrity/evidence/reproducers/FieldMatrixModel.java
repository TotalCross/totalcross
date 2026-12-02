// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

public final class FieldMatrixModel {
  static class BaseState {
    static int staticCount;
    static String[] staticNames = new String[4];
    static long[] staticValues = new long[4];
    static long staticWide = 100001L;
    static double staticDecimal = 1.25;

    final String finalObject = "base-final";
    final int finalInteger = 70001;
    final long finalWide = 90001L;
    String objectValue = "base-object";
    int intValue = 71001;
    long wideValue = 81001L;
    double decimalValue = 2.5;
    Object marker = new Object();
    Object[] objectValues = new Object[8];
    int[] intValues = new int[8];
    long[] longValues = new long[8];
    double[] doubleValues = new double[8];
    String hidden = "base-hidden";
    int count;

    void write(int value) {
      int slot = count;
      objectValues[slot] = "item-" + value;
      intValues[slot] = 1100 + value;
      longValues[slot] = 70000L + value;
      doubleValues[slot] = 1.5 + value;
      intValue = 71000 + value;
      wideValue = 81000L + value;
      decimalValue = 2.5 + value;
      count++;
    }
  }

  static final class DerivedState extends BaseState {
    int hidden = 91001;
    int derivedCount;
    String[] derivedNames = new String[8];
    long derivedWide = 120001L;

    void writeDerived() {
      derivedNames[derivedCount] = "derived";
      derivedWide = 120002L;
      derivedCount++;
    }
  }

  private static final class NestedState {
    final String label = "nested";
    int count;
    long wide = 130001L;
    double decimal = 3.25;
    String[] names = new String[4];
    long[] values = new long[4];

    void write() {
      names[count] = label;
      values[count] = 140001L + count;
      count++;
    }
  }

  public static String verify() {
    BaseState first = new BaseState();
    BaseState second = new BaseState();
    DerivedState derived = new DerivedState();
    Object[] firstObjects = first.objectValues;
    int[] firstInts = first.intValues;
    long[] firstLongs = first.longValues;
    double[] firstDoubles = first.doubleValues;
    require(first.count == 0 && first.objectValues[0] == null, "initial values");
    require(firstObjects.length == 8 && firstInts.length == 8
        && firstLongs.length == 8 && firstDoubles.length == 8, "initial lengths");
    require(first.marker != second.marker && first.objectValues != second.objectValues,
        "instance separation");

    first.write(1);
    derived.write(2);
    second.write(3);
    first.write(4);
    require(readBase(first) == 71004 + 81004, "base reads after repeated writes");
    require(readBase(derived) == 71002 + 81002, "base-owner read on subclass instance");
    require(readBase(second) == 71003 + 81003, "base-owner read on second instance");
    require(first.objectValues == firstObjects && first.intValues == firstInts
        && first.longValues == firstLongs && first.doubleValues == firstDoubles,
        "array identity");
    require(first.count == 2 && derived.count == 1 && second.count == 1, "instance counts");
    require("item-1".equals(first.objectValues[0]) && "item-4".equals(first.objectValues[1]),
        "object array contents");
    require(first.intValues[1] == 1104 && first.longValues[1] == 70004L
        && first.doubleValues[1] == 5.5, "primitive array contents");
    require("base-hidden".equals(((BaseState) derived).hidden) && derived.hidden == 91001,
        "hidden fields across owners and categories");
    require("base-final".equals(first.finalObject) && first.finalInteger == 70001
        && first.finalWide == 90001L, "final fields");

    BaseState.staticNames[0] = "static";
    BaseState.staticValues[0] = 150001L;
    BaseState.staticCount = 1;
    BaseState.staticWide = 160001L;
    BaseState.staticDecimal = 4.5;
    require(BaseState.staticCount == 1 && "static".equals(BaseState.staticNames[0])
        && BaseState.staticValues[0] == 150001L && BaseState.staticWide == 160001L
        && BaseState.staticDecimal == 4.5, "static fields");

    derived.writeDerived();
    NestedState nested = new NestedState();
    nested.write();
    TopLevelState top = new TopLevelState();
    top.write();
    require(derived.derivedCount == 1 && "derived".equals(derived.derivedNames[0])
        && derived.derivedWide == 120002L, "subclass fields");
    require(nested.count == 1 && nested.names.length == 4 && nested.values.length == 4
        && nested.values[0] == 140001L, "nested class fields and arrays");
    require(top.count == 1 && top.names.length == 4 && top.values.length == 4
        && top.values[0] == 170001L, "top-level class fields and arrays");
    return "PASS instance=3 static=5 inherited=3 hidden=2 arrays=object,int,long,double";
  }

  private static int readBase(BaseState state) {
    return state.intValue + (int) state.wideValue;
  }

  public static void main(String[] args) {
    System.out.println(verify());
  }

  private static void require(boolean condition, String description) {
    if (!condition) {
      throw new AssertionError("unexpected " + description);
    }
  }
}

class TopLevelState {
  String name = "top-level";
  int count;
  long wide = 170001L;
  double decimal = 6.5;
  String[] names = new String[4];
  long[] values = new long[4];

  void write() {
    names[count] = name;
    values[count] = wide;
    count++;
  }
}
