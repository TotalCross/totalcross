// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

public final class FieldArrayMemorySamplerReference {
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

  public static void main(String[] args) {
    MemorySampler sampler = new MemorySampler();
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

    require(sampler.count == 3, "count");
    require(names == sampler.names && elapsed == sampler.elapsed && current == sampler.current
        && peak == sampler.peak && privateBytes == sampler.privateBytes
        && physFootprint == sampler.physFootprint, "array identity");
    require(names.length == 64 && elapsed.length == 64 && current.length == 64
        && peak.length == 64 && privateBytes.length == 64 && physFootprint.length == 64,
        "array lengths");
    require("before_scroll".equals(names[0]) && "during_scroll".equals(names[1])
        && "during_scroll".equals(names[2]), "names");
    require(elapsed[0] == 0 && elapsed[1] == 250 && elapsed[2] == 500, "elapsed");
    require(current[0] == 101000L && current[1] == 102000L && current[2] == 103000L, "current");
    require(peak[0] == 201000L && peak[1] == 202000L && peak[2] == 203000L, "peak");
    require(privateBytes[0] == 301000L && privateBytes[1] == 302000L
        && privateBytes[2] == 303000L, "privateBytes");
    require(physFootprint[0] == 401000L && physFootprint[1] == 402000L
        && physFootprint[2] == 403000L, "physFootprint");
    require(sampler.globalPeak == 103000L && sampler.originMillis == 100000L
        && sampler.nextSampleMillis == 100750L, "scalar sentinels");
    System.out.println("count=3 arrays.length=64 identity=preserved "
        + "elapsed=[0,250,500] current=[101000,102000,103000] "
        + "peak=[201000,202000,203000] private=[301000,302000,303000] "
        + "footprint=[401000,402000,403000] globalPeak=103000 "
        + "originMillis=100000 nextSampleMillis=100750");
  }

  private static void require(boolean condition, String field) {
    if (!condition) {
      throw new AssertionError("unexpected " + field);
    }
  }
}
