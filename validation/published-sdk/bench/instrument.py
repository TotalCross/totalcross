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
        if (paints == 1 || paints == 100) {
            try {
                totalcross.io.File stage = new totalcross.io.File(Settings.appPath + "/step" + paints + ".txt", totalcross.io.File.CREATE_EMPTY);
                stage.close();
            } catch (Exception failure) { failure.printStackTrace(); }
        }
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
s = s.replace('int frames = 0;', 'int frames = 0;\n    private UpdateListener animation;')
s = s.replace('addUpdateListener(new UpdateListener() {','animation = new UpdateListener() {')
end = s.index('        });',s.index('animation = new UpdateListener() {'))
s = s[:end]+'        };\n        addUpdateListener(animation);'+s[end+11:]
s = s.replace('repaintNow();' ,'++updates; repaintNow();').replace(' e.printStackTrace();',' ++errors; e.printStackTrace();')
s = s.replace('j++;\n            }','j++;\n            }\n            measuredPaint();')
assert s.count('measuredPaint();')==1
s=s.replace('    public BadAppleTC()', '    static { Settings.windowSize = Settings.WINDOWSIZE_600X800; }\n    public BadAppleTC()')
s=s.replace('temp.split(" ")','temp.trim().split(" ")')
s=s.replace('++errors; e.printStackTrace();','''if (++errors==1) {
                    try {
                        String detail = "frame " + i + " " + e.getClass().getName();
                        byte[] bytes = detail.getBytes();
                        totalcross.io.File err = new totalcross.io.File(Settings.appPath + "/problem.txt", totalcross.io.File.CREATE_EMPTY);
                        err.writeBytes(bytes,0,bytes.length);
                        err.close();
                    } catch (Exception ignore) { }
                    e.printStackTrace();
                }''')
source.write_text(s)
