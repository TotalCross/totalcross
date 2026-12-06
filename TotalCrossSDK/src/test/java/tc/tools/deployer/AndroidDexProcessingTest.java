// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package tc.tools.deployer;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import de.schlichtherle.truezip.file.TFile;

class AndroidDexProcessingTest {
  @TempDir
  Path tempDirectory;

  @Test
  void processesEachDexEntryFromItsOwnBytes() throws Exception {
    byte[] firstDex = dexBytes((byte) 0x31);
    byte[] secondDex = dexBytes((byte) 0x72);
    TFile[] dexFiles = {
        new TFile(writeDex("classes.dex", firstDex).toFile()),
        new TFile(writeDex("classes2.dex", secondDex).toFile())
    };
    List<byte[]> processed = new ArrayList<>();

    Deployer4Android.processDexEntries(dexFiles, (dexFile, bytes) -> processed.add(bytes));

    assertEquals(2, processed.size());
    assertArrayEquals(firstDex, processed.get(0));
    assertArrayEquals(secondDex, processed.get(1));
  }

  private Path writeDex(String name, byte[] contents) throws IOException {
    Path dexFile = tempDirectory.resolve(name);
    Files.write(dexFile, contents);
    return dexFile;
  }

  private static byte[] dexBytes(byte marker) {
    byte[] bytes = new byte[64];
    bytes[0] = 'd';
    bytes[1] = 'e';
    bytes[2] = 'x';
    bytes[3] = '\n';
    bytes[4] = '0';
    bytes[5] = '3';
    bytes[6] = '5';
    bytes[7] = 0;
    bytes[63] = marker;
    return bytes;
  }
}
