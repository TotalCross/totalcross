// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.io.File;
import totalcross.sys.Convert;
import totalcross.sys.Settings;
import totalcross.ui.Button;
import totalcross.ui.MainWindow;
import totalcross.ui.Window;
import totalcross.ui.event.ControlEvent;
import totalcross.ui.event.Event;
import totalcross.ui.event.TimerEvent;
import totalcross.ui.gfx.Graphics;
import totalcross.ui.image.Image;

public class SceneProbe extends MainWindow {
  private String events = "";
  private final Image cached;
  private Thread owner;
  private Button next;
  private boolean restoring;
  private int restores;

  public SceneProbe() {
    cached = outline();
    record("constructor" + pixel(cached));
  }

  private Image outline() {
    try {
      Image image = new Image(96, 96);
      Graphics g = image.getGraphics();
      g.backColor = 0x0000ff;
      g.fillRect(0, 0, 96, 96);
      g.foreColor = 0xff0000;
      g.drawRect(4, 4, 88, 88);
      return image;
    } catch (Exception failure) {
      throw new RuntimeException(failure.toString());
    }
  }

  private String pixel(Image image) {
    return (image.getGraphics().getPixel(48, 48) & 0xffffff) == 0xff ? "-blue" : "-wrong";
  }

  private void record(String event) {
    events += event + " ";
    try (File file = new File(Convert.appendPath(Settings.appPath, "scene.log"), File.CREATE_EMPTY)) {
      byte[] bytes = events.getBytes();
      file.writeBytes(bytes, 0, bytes.length);
    } catch (Exception failure) {
      throw new RuntimeException(failure.toString());
    }
  }

  private void checkThread() {
    if (owner == null || owner != Thread.currentThread() || !MainWindow.isMainThread()) {
      record("wrong-thread");
    }
  }

  public void initUI() {
    owner = Thread.currentThread();
    checkThread();
    record("init" + pixel(outline()));
    setBackColor(0x00ff00);
    next = new Button("Continue");
    add(next, CENTER, CENTER, 180, 60);
    new Confirmation("init").popup();
    record("initialized");
  }

  public void onPaint(Graphics g) {
    super.onPaint(g);
    if (cached != null) {
      g.drawImage(cached, (width - 96) / 2, height / 4 - 48);
    }
  }

  public void onMinimize() {
    record(restoring ? "reentered" : "pause");
  }

  public void onRestore() {
    if (restoring) record("reentered");
    restoring = true;
    checkThread();
    int cycle = ++restores;
    record("enter" + cycle);
    if (cycle == 1) {
      new Confirmation("restore").popup();
      // Verify the caller's local frame and exception handler after nested pumps.
      try {
        throw new IllegalStateException("after popup");
      } catch (IllegalStateException expected) {
        record("caught");
      }
    } else if (cycle == 3) {
      new Confirmation("async").popupNonBlocking();
    }
    checkThread();
    record("exit" + cycle + pixel(cached) + pixel(outline()));
    setBackColor(cycle == 4 ? 0x00ffff : 0xffff00);
    restoring = false;
    repaintNow();
  }

  public void onEvent(Event event) {
    if (event.type == ControlEvent.PRESSED && event.target == next) {
      checkThread();
      setBackColor(0xff00ff);
      repaintNow();
      record("continued");
    }
  }

  private class Confirmation extends Window {
    private final String name;
    private final Button ok;
    private TimerEvent tick;

    Confirmation(String name) {
      this.name = name;
      setRect(CENTER, CENTER, 256, 144);
      setBackColor(0xff0000);
      ok = new Button("Confirm " + name);
      add(ok, CENTER, CENTER, 180, 56);
    }

    protected void postPopup() {
      record("open-" + name);
      if (name.equals("restore")) tick = addTimer(100);
    }

    public void onEvent(Event event) {
      if (tick != null && event.type == TimerEvent.TRIGGERED && tick.triggered) {
        removeTimer(tick);
        tick = null;
        checkThread();
        record("tick");
      }
      if (event.type == ControlEvent.PRESSED && event.target == ok) {
        checkThread();
        record("tap-" + name);
        unpop();
      }
    }

    protected void postUnpop() {
      record("closed-" + name);
    }
  }
}
