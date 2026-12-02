// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.sys.Vm;
import totalcross.ui.MainWindow;

public final class FieldArrayMemorySamplerReproApp extends MainWindow {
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

  @Override
  public void initUI() {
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

    boolean arraysSame = names == sampler.names && elapsed == sampler.elapsed
        && current == sampler.current && peak == sampler.peak
        && privateBytes == sampler.privateBytes && physFootprint == sampler.physFootprint;
    Vm.debug("count=" + sampler.count + " names.length=" + names.length
        + " elapsed.length=" + elapsed.length + " current.length=" + current.length
        + " peak.length=" + peak.length + " private.length=" + privateBytes.length
        + " footprint.length=" + physFootprint.length);
    Vm.debug("arrays.same=" + arraysSame + " names[0]=" + names[0]
        + " elapsed[2]=" + elapsed[2] + " current[2]=" + current[2]
        + " peak[2]=" + peak[2] + " private[2]=" + privateBytes[2]
        + " footprint[2]=" + physFootprint[2]);
    Vm.debug("globalPeak=" + sampler.globalPeak + " originMillis=" + sampler.originMillis
        + " nextSampleMillis=" + sampler.nextSampleMillis);
    exit(0);
  }
}
