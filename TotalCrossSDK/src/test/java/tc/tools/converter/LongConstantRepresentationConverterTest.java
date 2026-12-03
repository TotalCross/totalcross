// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package tc.tools.converter;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import tc.tools.converter.bytecode.ByteCode;
import tc.tools.converter.java.JavaClass;
import tc.tools.converter.oper.OperandConstant64;
import tc.tools.converter.tclass.TCClass;
import tc.tools.converter.tclass.TCCode;
import tc.tools.converter.tclass.TCMethod;
import totalcross.io.ByteArrayStream;
import totalcross.io.DataStream;
import totalcross.io.DataStreamLE;
import totalcross.io.File;
import totalcross.util.Vector;
import totalcross.util.zip.TCZ;

class LongConstantRepresentationConverterTest implements TCConstants {
  @TempDir
  Path tempDir;

  @BeforeAll
  static void initializeBytecodes() throws Exception {
    ByteCode.initClasses();
  }

  @Test
  void unsignedSixteenBitLongValuesKeepTheirLongOperandKind() {
    int[][] valuesAndKinds = {
        {-32769, opr_s18L}, {-32768, opr_s16L}, {-32767, opr_s16L}, {-1, opr_s6L},
        {0, opr_s6L}, {1, opr_s6L}, {32767, opr_s16L}, {32768, opr_s18L},
        {32769, opr_s18L}, {65535, opr_s18L}, {65536, opr_s18L}, {65537, opr_s18L}
    };
    for (int[] valueAndKind : valuesAndKinds) {
      assertEquals(valueAndKind[1], new OperandConstant64(valueAndKind[0], type_Long).kind,
          "long " + valueAndKind[0]);
    }

    int[][] intValuesAndKinds = {
        {-32769, opr_s18I}, {-32768, opr_s16I}, {-32767, opr_s16I}, {-1, opr_s6I},
        {0, opr_s6I}, {1, opr_s6I}, {32767, opr_s16I}, {32768, opr_u16},
        {32769, opr_u16}, {65535, opr_u16}, {65536, opr_u16}, {65537, opr_s18I}
    };
    for (int[] valueAndKind : intValuesAndKinds) {
      assertEquals(valueAndKind[1], new OperandConstant64(valueAndKind[0], type_Int).kind,
          "int " + valueAndKind[0]);
    }

    int[] doubleValues = {32768, 32769, 65535, 65536};
    for (int value : doubleValues) {
      assertEquals(opr_u16, new OperandConstant64(value, type_Double).kind, "double " + value);
    }
    assertEquals(opr_s64L, new OperandConstant64(Long.MIN_VALUE, type_Long).kind);
    assertEquals(opr_s64L, new OperandConstant64(Long.MAX_VALUE, type_Long).kind);
  }

  @Test
  void convertedInitializersAndRuntimeWritesUseLongInstructions() throws Exception {
    TCClass converted = convertFixture();

    TCMethod staticInitializer = findMethod(converted, "<S>");
    assertImmediateValues(staticInitializer, MOV_regL_s18,
        -32769, -32768, -32767, -1, 0, 1, 32767, 32768, 32769, 65535, 65536, 65537);
    assertEquals(1, countImmediate(staticInitializer, MOV_regD_s18, 32768),
        "the double array keeps its double immediate");
    assertEquals(1, countImmediate(staticInitializer, MOV_regD_s18, 65536),
        "the double array keeps its upper-bound double immediate");

    TCMethod constructor = findMethod(converted, "<C>");
    assertImmediateValues(constructor, MOV_regL_s18, 32768, 32767, 32769, 65535, 65536, 65537);
    assertEquals(0, countOpcode(constructor, MOV_regD_s18), "instance long initialization must not load a double");

    TCMethod runtimeWrite = findMethod(converted, "runtimeArrayWrite");
    assertImmediateValues(runtimeWrite, MOV_regL_s18, 32768, 32769, 65535, 65536, 65537);
    assertEquals(0, countOpcode(runtimeWrite, MOV_regD_s18), "long array writes must not load doubles");

    assertImmediateValues(findMethod(converted, "localValue"), MOV_regL_s18, 32768);
    assertImmediateValues(findMethod(converted, "directParameter"), MOV_regL_s18, 32768);
    assertImmediateValues(findMethod(converted, "literalReturn"), MOV_regL_s18, 32768);
    assertTrue(containsOpcode(findMethod(converted, "addOne"), ADD_regL_regL_regL));
  }

  @Test
  void tczRoundTripPreservesClassCodeAndLongConstantPoolBytes() throws Exception {
    TCClass converted = convertFixture();
    byte[] classBytes = serializeClass(converted);
    byte[] constantPoolBytes = serializeConstantPool();

    Vector entries = new Vector(2);
    entries.addElement(compressedEntry(classBytes, converted.className.replace('/', '.')));
    entries.addElement(compressedEntry(constantPoolBytes, "ConstantPool"));
    Path tczPath = tempDir.resolve("LongConstantRepresentation.tcz");
    new TCZ(entries, tczPath.toString(), (short) 0);

    File file = new File(tczPath.toString(), File.READ_ONLY);
    TCZ tcz = new TCZ(file);
    byte[] decodedClass = null;
    byte[] decodedConstantPool = null;
    for (int i = 0; i < tcz.numberOfChunks; i++) {
      ByteArrayStream chunk = new ByteArrayStream(tcz.getNextChunkSize());
      tcz.readNextChunk(chunk);
      byte[] bytes = Arrays.copyOf(chunk.getBuffer(), chunk.getPos());
      if (converted.className.replace('/', '.').equals(tcz.names[i])) {
        decodedClass = bytes;
      } else if ("ConstantPool".equals(tcz.names[i])) {
        decodedConstantPool = bytes;
      }
    }
    file.close();

    assertArrayEquals(classBytes, decodedClass, "class instructions survive TCZ serialization");
    assertArrayEquals(constantPoolBytes, decodedConstantPool, "constant pool survives TCZ serialization");
    assertTrue(containsLittleEndianLong(decodedConstantPool, Long.MIN_VALUE));
    assertTrue(containsLittleEndianLong(decodedConstantPool, -2147483649L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, -2147483648L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, 2147483649L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, 2147483647L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, 2147483648L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, 9007199254740991L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, 9007199254740992L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, 9007199254740993L));
    assertTrue(containsLittleEndianLong(decodedConstantPool, Long.MAX_VALUE));
  }

  private static TCClass convertFixture() throws Exception {
    GlobalConstantPool.init();
    J2TC.dump = false;
    J2TC.dumpBytecodes = false;
    J2TC.htAddedClasses.clear();
    J2TC.htExcludedClasses.clear();
    MethodDeclarationResolver.beginConversionRun();
    try (InputStream input = LongConstantRepresentationFixture.class
        .getResourceAsStream("/tc/tools/converter/LongConstantRepresentationFixture.class")) {
      if (input == null) {
        throw new AssertionError("Long constant fixture class file is missing");
      }
      return new J2TC(new JavaClass(input.readAllBytes(), false), true).converted;
    }
  }

  private static TCMethod findMethod(TCClass converted, String name) {
    for (TCMethod method : converted.methods) {
      if (name.equals(GlobalConstantPool.getMethodFieldName(method.cpName))) {
        return method;
      }
    }
    throw new AssertionError("Converted method not found: " + name);
  }

  private static void assertImmediateValues(TCMethod method, int opcode, int... expectedValues) {
    Set<Integer> values = new HashSet<>();
    for (TCCode instruction : method.code) {
      if (instruction.op() == opcode) {
        values.add(instruction.s18_reg__s18());
      }
    }
    for (int expected : expectedValues) {
      assertTrue(values.contains(expected), methodName(method) + " must have " + opcodeName(opcode) + " " + expected);
    }
  }

  private static int countImmediate(TCMethod method, int opcode, int immediate) {
    int count = 0;
    for (TCCode instruction : method.code) {
      if (instruction.op() == opcode && instruction.s18_reg__s18() == immediate) {
        count++;
      }
    }
    return count;
  }

  private static int countOpcode(TCMethod method, int opcode) {
    int count = 0;
    for (TCCode instruction : method.code) {
      if (instruction.op() == opcode) {
        count++;
      }
    }
    return count;
  }

  private static boolean containsOpcode(TCMethod method, int opcode) {
    return countOpcode(method, opcode) > 0;
  }

  private static String methodName(TCMethod method) {
    return GlobalConstantPool.getMethodFieldName(method.cpName);
  }

  private static String opcodeName(int opcode) {
    return bcTClassNames[opcode];
  }

  private static byte[] serializeClass(TCClass converted) throws Exception {
    ByteArrayStream stream = new ByteArrayStream(4096);
    converted.write(new DataStreamLE(stream));
    return Arrays.copyOf(stream.getBuffer(), stream.getPos());
  }

  private static byte[] serializeConstantPool() throws Exception {
    ByteArrayStream stream = new ByteArrayStream(4096);
    GlobalConstantPool.write(new DataStreamLE(stream));
    return Arrays.copyOf(stream.getBuffer(), stream.getPos());
  }

  private static TCZ.Entry compressedEntry(byte[] source, String name) throws Exception {
    ByteArrayStream input = new ByteArrayStream(source.length);
    input.writeBytes(source, 0, source.length);
    input.mark();
    ByteArrayStream compressed = new ByteArrayStream(source.length);
    Storage.compressAndWrite(input, new DataStream(compressed));
    return new TCZ.Entry(Arrays.copyOf(compressed.getBuffer(), compressed.getPos()), name, source.length);
  }

  private static boolean containsLittleEndianLong(byte[] haystack, long value) {
    byte[] needle = ByteBuffer.allocate(Long.BYTES).order(ByteOrder.LITTLE_ENDIAN).putLong(value).array();
    outer: for (int offset = 0; offset <= haystack.length - needle.length; offset++) {
      for (int index = 0; index < needle.length; index++) {
        if (haystack[offset + index] != needle[index]) {
          continue outer;
        }
      }
      return true;
    }
    return false;
  }
}
