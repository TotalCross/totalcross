// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.db.sqlite.SQLiteConnection;
import totalcross.io.File;
import totalcross.sql.ResultSet;
import totalcross.sql.Statement;
import totalcross.sys.Settings;
import totalcross.ui.MainWindow;
import totalcross.ui.image.Image;

/** Deployed native startup probe and downstream Linux functional smoke. */
public final class LinuxStartupProbe extends MainWindow {
  @Override
  public void initUI() {
    System.out.println("TC_PATH_MARKER appPath=" + Settings.appPath + " vmPath=" + Settings.vmPath);
    System.out.println("TC_STARTUP_MARKER");
    try {
      if (Settings.appPath == null || Settings.appPath.length() == 0
          || Settings.vmPath == null || Settings.vmPath.length() == 0) {
        throw new IllegalStateException("native path discovery returned an empty directory");
      }
      checkFieldArrays();
      if (new File(Settings.appPath + "/tc-field-array-force-failure.txt").exists()) {
        requireField(false, "forced failure propagation control");
      }
      if (Settings.appPath.length() < 220
          && new File(Settings.appPath + "/comparison-control.jpg").exists()) {
        checkFile();
        checkSqlite();
        checkJpeg();
      }
      writeCompletionMarker();
      System.out.println("TC_STARTUP_COMPLETE");
      MainWindow.exit(0);
    } catch (Throwable failure) {
      System.out.println("TC_STARTUP_FAILURE=" + failure.getClass().getName()
          + ":" + failure.getMessage());
      MainWindow.exit(1);
    }
  }

  private static void checkFieldArrays() {
    MemorySampler sampler = new MemorySampler();
    MemorySampler other = new MemorySampler();
    String[] names = sampler.names;
    long[] elapsed = sampler.elapsed;
    long[] current = sampler.current;
    long[] peak = sampler.peak;
    long[] privateBytes = sampler.privateBytes;
    long[] physFootprint = sampler.physFootprint;

    sampler.record("before_scroll", 100000L, 101000L, 201000L, 301000L, 401000L);
    sampler.sampleIfDue(100249L, 102000L, 202000L, 302000L, 402000L);
    sampler.sampleIfDue(100250L, 102000L, 202000L, 302000L, 402000L);
    sampler.sampleIfDue(100500L, 103000L, 203000L, 303000L, 403000L);
    other.record("separate", 200000L, 501000L, 601000L, 701000L, 801000L);

    requireField(sampler.count == 3 && other.count == 1, "instance counts");
    requireField(names == sampler.names && elapsed == sampler.elapsed
        && current == sampler.current && peak == sampler.peak
        && privateBytes == sampler.privateBytes && physFootprint == sampler.physFootprint,
        "instance array identity");
    requireField(names != other.names && elapsed != other.elapsed
        && current != other.current && peak != other.peak
        && privateBytes != other.privateBytes && physFootprint != other.physFootprint,
        "distinct instance arrays");
    requireField(names.length == 64 && elapsed.length == 64 && current.length == 64
        && peak.length == 64 && privateBytes.length == 64 && physFootprint.length == 64,
        "array lengths");
    requireField("before_scroll".equals(names[0]) && "during_scroll".equals(names[1])
        && "during_scroll".equals(names[2]), "object array contents");
    requireField(elapsed[0] == 0 && elapsed[1] == 250 && elapsed[2] == 500,
        "elapsed array values");
    requireField(current[2] == 103000L && peak[2] == 203000L
        && privateBytes[2] == 303000L && physFootprint[2] == 403000L,
        "neighboring long array values");
    requireField(sampler.globalPeak == 103000L && sampler.originMillis == 100000L
        && sampler.nextSampleMillis == 100750L, "long scalar values");

    StaticState.names[0] = "static";
    StaticState.values[0] = 901000L;
    StaticState.count = 1;
    StaticState.lastValue = 902000L;
    requireField(StaticState.names.length == 64 && StaticState.values.length == 64
        && StaticState.count == 1 && "static".equals(StaticState.names[0])
        && StaticState.values[0] == 901000L && StaticState.lastValue == 902000L,
        "static field categories");
    System.out.println("TC_FIELD_ARRAY_PASS count=3 arrays=6 instances=2 static=1");
  }

  private static void requireField(boolean condition, String description) {
    if (!condition) {
      throw new IllegalStateException("field array mismatch: " + description);
    }
  }

  private static void writeCompletionMarker() throws Exception {
    byte[] marker = "TC_FIELD_ARRAY_PASS\nTC_STARTUP_COMPLETE\n".getBytes();
    File output = new File(Settings.appPath + "/tc-field-array-pass.txt", File.CREATE_EMPTY);
    if (output.writeBytes(marker, 0, marker.length) != marker.length) {
      throw new IllegalStateException("field array marker write length mismatch");
    }
    output.close();
  }

  private static void checkFile() throws Exception {
    String path = Settings.appPath + "/native-startup-file.bin";
    byte[] expected = "native-startup-file".getBytes();
    File output = new File(path, File.CREATE_EMPTY);
    if (output.writeBytes(expected, 0, expected.length) != expected.length) {
      throw new IllegalStateException("file write length mismatch");
    }
    output.close();

    byte[] actual = new byte[expected.length];
    File input = new File(path, File.READ_WRITE);
    int length = input.readBytes(actual, 0, actual.length);
    input.close();
    if (length != expected.length) {
      throw new IllegalStateException("file read length mismatch: " + length);
    }
    for (int i = 0; i < expected.length; i++) {
      if (actual[i] != expected[i]) {
        throw new IllegalStateException("file read content mismatch at " + i);
      }
    }
    new File(path).delete();
    System.out.println("TC_FILE_CONTROL_PASS");
  }

  private static void checkSqlite() throws Exception {
    String path = Settings.appPath + "/native-startup.sqlite";
    SQLiteConnection database = new SQLiteConnection("jdbc:sqlite:" + path, path);
    Statement statement = database.createStatement();
    statement.executeUpdate("create table if not exists startup_probe (value integer)");
    statement.executeUpdate("delete from startup_probe");
    statement.executeUpdate("insert into startup_probe values (1)");
    statement.close();
    database.close();

    database = new SQLiteConnection("jdbc:sqlite:" + path, path);
    statement = database.createStatement();
    ResultSet result = statement.executeQuery("pragma integrity_check");
    if (!result.next() || !"ok".equals(result.getString(1))) {
      throw new IllegalStateException("SQLite integrity_check did not return ok");
    }
    result.close();
    statement.close();
    database.close();
    System.out.println("TC_SQLITE_CONTROL_PASS integrity_check=ok");
  }

  private static void checkJpeg() throws Exception {
    Image jpeg = new Image(Settings.appPath + "/comparison-control.jpg");
    if (jpeg.getWidth() != 8 || jpeg.getHeight() != 8) {
      throw new IllegalStateException("known-good JPEG dimensions changed");
    }
    Image canvas = new Image(16, 16);
    canvas.getGraphics().drawImage(jpeg, 0, 0);
    System.out.println("TC_JPEG_CONTROL_PASS width=8 height=8");
  }

  private static final class MemorySampler {
    private static final int MAX_CHECKPOINTS = 64;
    final String[] names = new String[MAX_CHECKPOINTS];
    final long[] elapsed = new long[MAX_CHECKPOINTS];
    final long[] current = new long[MAX_CHECKPOINTS];
    final long[] peak = new long[MAX_CHECKPOINTS];
    final long[] privateBytes = new long[MAX_CHECKPOINTS];
    final long[] physFootprint = new long[MAX_CHECKPOINTS];
    int count;
    long globalPeak = -1;
    long nextSampleMillis;
    long originMillis = -1;

    void record(String name, long timestamp, long currentBytes, long peakBytes,
        long privateValue, long footprint) {
      if (originMillis < 0) {
        originMillis = timestamp;
      }
      if (count < MAX_CHECKPOINTS) {
        names[count] = name;
        elapsed[count] = timestamp - originMillis;
        current[count] = currentBytes;
        peak[count] = peakBytes;
        privateBytes[count] = privateValue;
        physFootprint[count] = footprint;
        count++;
      }
      if (currentBytes > globalPeak) {
        globalPeak = currentBytes;
      }
      if (nextSampleMillis == 0) {
        nextSampleMillis = timestamp + 250;
      }
    }

    void sampleIfDue(long timestamp, long currentBytes, long peakBytes,
        long privateValue, long footprint) {
      if (timestamp >= nextSampleMillis) {
        record("during_scroll", timestamp, currentBytes, peakBytes, privateValue, footprint);
        nextSampleMillis = timestamp + 250;
      }
    }
  }

  private static final class StaticState {
    static String[] names = new String[64];
    static long[] values = new long[64];
    static int count;
    static long lastValue = -1;
  }
}
