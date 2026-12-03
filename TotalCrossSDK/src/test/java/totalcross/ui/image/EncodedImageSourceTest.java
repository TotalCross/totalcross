// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package totalcross.ui.image;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.awt.image.BufferedImage;
import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.zip.CRC32;

import javax.imageio.IIOImage;
import javax.imageio.ImageIO;
import javax.imageio.ImageWriteParam;
import javax.imageio.ImageWriter;
import javax.imageio.stream.ImageOutputStream;

import org.junit.jupiter.api.Test;

import totalcross.Launcher;
import totalcross.io.Stream;

class EncodedImageSourceTest {
  @Test
  void copiesCallerBytesAndReportsMetadataWithoutDecoding() throws Exception {
    byte[] encoded = png("FC=3", new byte[] { 0x78, (byte) 0x9c });
    EncodedImageSource source = EncodedImageSource.fromBytes(encoded);
    encoded[0] = 0;

    assertEquals(ImageEncodedStructure.Format.PNG, source.getFormat());
    assertEquals(7, source.getIntrinsicWidth());
    assertEquals(5, source.getIntrinsicHeight());
    assertEquals(3, source.getFrameCount());
    assertEquals(2, source.getLogicalWidth());
    assertEquals(5, source.getLogicalHeight());
    assertEquals("FC=3", source.getComment());
    assertArrayEquals(png("FC=3", new byte[] { 0x78, (byte) 0x9c }), source.copyBytes());
  }

  @Test
  void reusesDecodedBackingAcrossSiblingsAndDetachesBarrierMutations() throws Exception {
    byte[] encoded = realPng(6, 4);
    Image.resetImageOperationAccountingForTest();
    Image base = new Image(encoded);
    EncodedImageSource source = (EncodedImageSource) base.pipelineForSmoke().root();

    Image decoded = base.resolveForDrawing(1);
    assertEquals(1, Image.fullDecodeInvocationCountForTest());
    assertSame(source.decodedBackingForReuse(1), decoded.backing);
    assertEquals(1, source.decodedDenominator());
    assertEquals(1, source.decodedGeneration());
    ImageBacking cachedBacking = decoded.backing;
    int[] decodedPixels = decoded.getPixels().clone();
    assertNotSame(cachedBacking, decoded.backing);
    assertSame(cachedBacking, source.decodedBackingForReuse(1));

    Image sibling = base.getScaledInstance(3, 2);
    sibling.resolveForDrawing(1);
    assertEquals(1, Image.fullDecodeInvocationCountForTest());
    assertSame(cachedBacking, source.decodedBackingForReuse(1));
    assertNotSame(cachedBacking, decoded.backing);

    Image barrier = base.getScaledInstance(6, 4);
    barrier.applyColor2(0xAA4080C0);
    barrier.getPixels();
    assertEquals(1, Image.fullDecodeInvocationCountForTest());
    assertArrayEquals(decodedPixels, decoded.getPixels());
    assertEquals(1, source.decodedGeneration());
  }

  @Test
  void evictionClearsDecodedMetadataAndAdvancesGeneration() throws Exception {
    EncodedImageSource source = EncodedImageSource.fromBytes(realPng(6, 4));
    ImageBacking backing = new RasterImageBacking(3, 2, 1, 3, new int[6], null);

    source.installDecodedBacking(backing, 3, 2, 4);
    assertSame(backing, source.decodedBackingForReuse(4));
    assertEquals(1, source.decodedGeneration());

    source.evictDecodedBacking();
    assertNull(source.decodedBackingForReuse(1));
    assertEquals(0, source.decodedWidth());
    assertEquals(0, source.decodedHeight());
    assertEquals(0, source.decodedDenominator());
    assertEquals(2, source.decodedGeneration());
  }

  @Test
  void distinguishesDefensiveCopiesFromInternallyOwnedBytes() throws Exception {
    byte[] callerBytes = png(null, new byte[] { 1, 2, 3 });
    byte[] capturedBytes = callerBytes.clone();
    EncodedImageSource copied = EncodedImageSource.fromBytes(callerBytes);
    callerBytes[0] ^= 1;

    assertNotSame(callerBytes, copied.bytesForInternalDecode());
    assertArrayEquals(capturedBytes, copied.copyBytes());

    byte[] ownedBytes = png(null, new byte[] { 4, 5, 6 });
    EncodedImageSource adopted = EncodedImageSource.fromOwnedBytes(ownedBytes);
    assertSame(ownedBytes, adopted.bytesForInternalDecode());
  }

  @Test
  void streamIsConsumedAndNoStreamReferenceIsRetained() throws Exception {
    byte[] encoded = png(null, new byte[] { 1, 2, 3 });
    Stream stream = Stream.asStream(new ByteArrayInputStream(encoded));
    EncodedImageSource source = EncodedImageSource.fromStream(stream);

    assertEquals(encoded.length, source.getEncodedLength());
    assertArrayEquals(encoded, source.copyBytes());
    for (Field field : EncodedImageSource.class.getDeclaredFields()) {
      assertFalse(Stream.class.isAssignableFrom(field.getType()), field.getName());
    }
  }

  @Test
  void pathIsSnapshottedDuringCapture() throws Exception {
    Path file = Files.createTempFile("totalcross-image-source", ".png");
    tc.simulator.Launcher previous = Launcher.instance;
    try {
      byte[] original = png("original", new byte[] { 4, 5 });
      Files.write(file, original);
      new Launcher();
      EncodedImageSource source = EncodedImageSource.fromPath(file.toString());
      Files.write(file, png("changed", new byte[] { 8, 9 }));
      Files.delete(file);
      assertArrayEquals(original, source.copyBytes());
      assertEquals("original", source.getComment());
    } finally {
      Files.deleteIfExists(file);
      Launcher.instance = previous;
    }
  }

  @Test
  void missingPathPreservesHistoricalImageException() throws Exception {
    Path directory = Files.createTempDirectory("totalcross-image-missing-path");
    Path missing = directory.resolve("missing.png");
    tc.simulator.Launcher previous = Launcher.instance;
    try {
      new Launcher();
      String expected = "Could not load image, file not found: " + missing;
      assertEquals(expected, assertThrows(ImageException.class,
          () -> EncodedImageSource.fromPath(missing.toString())).getMessage());
      assertEquals(expected, assertThrows(ImageException.class,
          () -> new Image(missing.toString())).getMessage());
    } finally {
      Launcher.instance = previous;
      Files.deleteIfExists(directory);
    }
  }

  @Test
  void pathCaptureStillRequiresAnInitializedSimulatorLauncher() {
    tc.simulator.Launcher previous = Launcher.instance;
    try {
      Launcher.instance = null;
      assertThrows(ImageException.class, () -> EncodedImageSource.fromPath("missing-image.png"));
    } finally {
      Launcher.instance = previous;
    }
  }

  @Test
  void rejectsBadPngCrcAndTruncatedChunks() throws Exception {
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(new byte[0]));
    byte[] valid = png(null, new byte[] { 1 });
    byte[] badCrc = valid.clone();
    badCrc[badCrc.length - 5] ^= 1;
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(badCrc));
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(Arrays.copyOf(valid, valid.length - 3)));
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(Arrays.copyOf(valid, 8)));
  }

  @Test
  void acceptsValidPngWithoutInflatingItsPayload() throws Exception {
    EncodedImageSource source = EncodedImageSource.fromBytes(png(null, new byte[] { 0, 0, 0, 0 }));
    assertEquals(7, source.getIntrinsicWidth());
    assertEquals(5, source.getIntrinsicHeight());
  }

  @Test
  void preservesImageLoaderFrameMetadataRules() throws Exception {
    EncodedImageSource one = EncodedImageSource.fromBytes(png("FC=1", new byte[] {1}));
    assertEquals(1, one.getFrameCount());
    assertEquals(7, one.getLogicalWidth());
    assertEquals(100, EncodedImageSource.fromBytes(pngWithDimensions("FC=3", 300, 40)).getLogicalWidth());
    assertEquals(100, EncodedImageSource.fromBytes(pngWithDimensions("FC=3", 301, 40)).getLogicalWidth());
    EncodedImageSource max = EncodedImageSource.fromBytes(png("FC=2147483647", new byte[] {1}));
    assertEquals(Integer.MAX_VALUE, max.getFrameCount());
    assertEquals(0, max.getLogicalWidth());
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(png("FC=0", new byte[] {1})));
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(png("FC=-2", new byte[] {1})));
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(png("FC=2147483648", new byte[] {1})));
    assertEquals(7, EncodedImageSource.fromBytes(png("FC=not-a-number", new byte[] {1})).getLogicalWidth());
  }

  @Test
  void keepsGifLogicalDimensionsForMultipleFrames() throws Exception {
    EncodedImageSource source = EncodedImageSource.fromBytes(gif(300, 40, 3));
    assertEquals(ImageEncodedStructure.Format.GIF, source.getFormat());
    assertEquals(300, source.getIntrinsicWidth());
    assertEquals(40, source.getIntrinsicHeight());
    assertEquals(300, source.getLogicalWidth());
    assertEquals(40, source.getLogicalHeight());
    assertEquals(3, source.getFrameCount());
  }

  @Test
  void rejectsUnsupportedPngChunkCombinations() throws Exception {
    final byte[] unknownCritical = insertChunkBeforeIend(png(null, new byte[] {1}), "ABCD", new byte[] {1});
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(unknownCritical));

    byte[] indexed = pngIndexedWithoutPalette();
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(indexed));
  }

  @Test
  void rejectsMalformedJpegMarkersButDoesNotDecodeEntropy() throws Exception {
    byte[] jpeg = jpeg(new byte[] { 0x12, (byte) 0xff, 0, 0x34 });
    EncodedImageSource source = EncodedImageSource.fromBytes(jpeg);
    assertEquals(ImageEncodedStructure.Format.JPEG, source.getFormat());
    assertEquals(11, source.getIntrinsicWidth());
    assertEquals(9, source.getIntrinsicHeight());
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(Arrays.copyOf(jpeg, jpeg.length - 1)));
    byte[] malformedLength = jpeg.clone();
    malformedLength[4] = 0x7f;
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(malformedLength));
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(jpeg(0xc1, new byte[] {1})));
  }

  @Test
  void acceptsBaselineAndProgressiveJpegStructure() throws Exception {
    EncodedImageSource baseline = EncodedImageSource.fromBytes(jpeg(new byte[] {1, 2, 3}));
    assertEquals(ImageEncodedStructure.Format.JPEG, baseline.getFormat());
    EncodedImageSource progressive = EncodedImageSource.fromBytes(progressiveJpeg());
    assertEquals(ImageEncodedStructure.Format.JPEG, progressive.getFormat());
    assertEquals(2, progressive.getIntrinsicWidth());
    assertEquals(1, progressive.getIntrinsicHeight());
  }

  @Test
  void validatesGifAndBmpStructure() throws Exception {
    EncodedImageSource gif = EncodedImageSource.fromBytes(gif());
    assertEquals(ImageEncodedStructure.Format.GIF, gif.getFormat());
    assertEquals(1, gif.getFrameCount());
    assertEquals(2, gif.getIntrinsicWidth());
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(Arrays.copyOf(gif(), gif().length - 1)));

    EncodedImageSource bmp = EncodedImageSource.fromBytes(bmp());
    assertEquals(ImageEncodedStructure.Format.BMP, bmp.getFormat());
    assertEquals(1, bmp.getIntrinsicWidth());
    assertThrows(ImageException.class, () -> EncodedImageSource.fromBytes(Arrays.copyOf(bmp(), 54)));
  }

  private static byte[] realPng(int width, int height) throws Exception {
    BufferedImage image = new BufferedImage(width, height, BufferedImage.TYPE_INT_ARGB);
    for (int y = 0; y < height; y++) {
      for (int x = 0; x < width; x++) {
        image.setRGB(x, y, 0xFF000000 | (x * 29 + y * 7) << 16 | (x * 11 + y * 31) << 8 | x + y);
      }
    }
    ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    ImageIO.write(image, "png", bytes);
    return bytes.toByteArray();
  }

  private static byte[] png(String comment, byte[] idat) throws Exception {
    return pngWithDimensions(comment, 7, 5, idat);
  }

  private static byte[] pngWithDimensions(String comment, int width, int height) throws Exception {
    return pngWithDimensions(comment, width, height, new byte[] {1});
  }

  private static byte[] pngWithDimensions(String comment, int width, int height, byte[] idat) throws Exception {
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    out.write(new byte[] {(byte) 0x89, 'P', 'N', 'G', 13, 10, 26, 10});
    byte[] ihdr = {(byte) (width >> 24), (byte) (width >> 16), (byte) (width >> 8), (byte) width,
        (byte) (height >> 24), (byte) (height >> 16), (byte) (height >> 8), (byte) height, 8, 6, 0, 0, 0};
    chunk(out, "IHDR", ihdr);
    if (comment != null) chunk(out, "tEXt", ("Comment\0" + comment).getBytes());
    chunk(out, "IDAT", idat);
    chunk(out, "IEND", new byte[0]);
    return out.toByteArray();
  }

  private static byte[] insertChunkBeforeIend(byte[] png, String name, byte[] data) throws Exception {
    int iend = png.length - 12;
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    out.write(png, 0, iend);
    chunk(out, name, data);
    out.write(png, iend, 12);
    return out.toByteArray();
  }

  private static byte[] pngIndexedWithoutPalette() throws Exception {
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    out.write(new byte[] {(byte) 0x89, 'P', 'N', 'G', 13, 10, 26, 10});
    chunk(out, "IHDR", new byte[] {0, 0, 0, 1, 0, 0, 0, 1, 8, 3, 0, 0, 0});
    chunk(out, "IDAT", new byte[] {1});
    chunk(out, "IEND", new byte[0]);
    return out.toByteArray();
  }

  private static void chunk(ByteArrayOutputStream out, String name, byte[] data) throws Exception {
    writeInt(out, data.length);
    byte[] type = name.getBytes("ISO-8859-1");
    out.write(type);
    out.write(data);
    CRC32 crc = new CRC32();
    crc.update(type);
    crc.update(data);
    writeInt(out, (int) crc.getValue());
  }

  private static byte[] jpeg(byte[] entropy) throws Exception {
    return jpeg(0xc0, entropy);
  }

  private static byte[] jpeg(int sofMarker, byte[] entropy) throws Exception {
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    out.write(new byte[] {(byte) 0xff, (byte) 0xd8});
    segment(out, 0xe0, new byte[] {1, 2, 3});
    segment(out, sofMarker, new byte[] {8, 0, 9, 0, 11, 1, 1, 0x11, 0});
    segment(out, 0xda, new byte[] {1, 1, 0, 0, 63, 0});
    out.write(entropy);
    out.write(new byte[] {(byte) 0xff, (byte) 0xd9});
    return out.toByteArray();
  }

  private static void segment(ByteArrayOutputStream out, int marker, byte[] data) throws Exception {
    out.write(new byte[] {(byte) 0xff, (byte) marker, (byte) ((data.length + 2) >> 8), (byte) (data.length + 2)});
    out.write(data);
  }

  private static byte[] gif() {
    return gif(2, 2, 1);
  }

  private static byte[] gif(int width, int height, int frames) {
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    out.writeBytes("GIF89a".getBytes());
    out.writeBytes(new byte[] {(byte) width, (byte) (width >> 8), (byte) height, (byte) (height >> 8),
        (byte) 0x80, 0, 0, 0, 0, 0, (byte) 0xff, (byte) 0xff, (byte) 0xff});
    for (int i = 0; i < frames; i++) {
      out.writeBytes(new byte[] {0x2c, 0, 0, 0, 0, (byte) width, (byte) (width >> 8),
          (byte) height, (byte) (height >> 8), 0, 2, 1, 0, 0});
    }
    out.write(0x3b);
    return out.toByteArray();
  }

  private static byte[] progressiveJpeg() throws Exception {
    BufferedImage image = new BufferedImage(2, 1, BufferedImage.TYPE_INT_RGB);
    ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    ImageWriter writer = ImageIO.getImageWritersByFormatName("jpeg").next();
    try (ImageOutputStream output = ImageIO.createImageOutputStream(bytes)) {
      ImageWriteParam params = writer.getDefaultWriteParam();
      params.setProgressiveMode(ImageWriteParam.MODE_DEFAULT);
      writer.setOutput(output);
      writer.write(null, new IIOImage(image, null, null), params);
    } finally {
      writer.dispose();
    }
    byte[] result = bytes.toByteArray();
    boolean hasProgressiveSof = false;
    for (int i = 0; i + 1 < result.length; i++) {
      if ((result[i] & 0xff) == 0xff && (result[i + 1] & 0xff) == 0xc2) {
        hasProgressiveSof = true;
        break;
      }
    }
    if (!hasProgressiveSof) throw new AssertionError("ImageIO did not produce progressive JPEG");
    return result;
  }

  private static byte[] bmp() {
    byte[] result = new byte[58];
    result[0] = 'B'; result[1] = 'M';
    putLe(result, 2, result.length); putLe(result, 10, 54); putLe(result, 14, 40);
    putLe(result, 18, 1); putLe(result, 22, 1); result[26] = 1; result[28] = 24;
    putLe(result, 34, 4);
    result[54] = 0; result[55] = 0; result[56] = (byte) 0xff; result[57] = 0;
    return result;
  }

  private static void putLe(byte[] bytes, int p, int value) {
    bytes[p] = (byte) value; bytes[p + 1] = (byte) (value >> 8);
    bytes[p + 2] = (byte) (value >> 16); bytes[p + 3] = (byte) (value >> 24);
  }

  private static void writeInt(ByteArrayOutputStream out, int value) {
    out.write(value >>> 24); out.write(value >>> 16); out.write(value >>> 8); out.write(value);
  }
}
