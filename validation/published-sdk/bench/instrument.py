# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
# SPDX-License-Identifier: LGPL-2.1-only
"""Instrument completed BadAppleTC paints. Keep the input order and label logic."""
from pathlib import Path
import sys
source = Path(sys.argv[1])
s = source.read_text().replace(r'temp.split("\s")', 'temp.split(" ")')
assert s.count('int j = 0;')==1 and s.count('j++;')==1
s = s.replace('int frames = 0;', '''int frames = 0;
    int paints, startMs, updates, firstUpdates, errors;
    boolean reported;

    void measuredPaint() {
        if (reported) return;
        ++paints;
        if (paints == 120) {
            firstUpdates = updates;
            startMs = Vm.getTimeStamp();
        }
        if (paints == 480) {
            int ms = Vm.getTimeStamp() - startMs;
            reported = true;
            try {
                String row = "360," + ms + "," + (updates-firstUpdates) + "," + errors + "," + Settings.screenWidth + "," + Settings.screenHeight + "," + i;
                byte[] b = row.getBytes();
                totalcross.io.File f = new totalcross.io.File(Settings.appPath + "/frames.csv", totalcross.io.File.CREATE_EMPTY);
                f.writeBytes(b,0,b.length);
                f.close();
                System.out.println("FRAME_RESULT " + row);
            } catch (Exception failure) { failure.printStackTrace(); }
        }
    }''')
s = s.replace('repaintNow();','++updates; repaintNow();').replace('e.printStackTrace();','++errors; e.printStackTrace();').replace('failur++errors; e.printStackTrace();','failure.printStackTrace();')
s = s.replace('j++;\n            }','j++;\n            }\n            measuredPaint();')
assert s.count('measuredPaint();')==1
source.write_text(s)
