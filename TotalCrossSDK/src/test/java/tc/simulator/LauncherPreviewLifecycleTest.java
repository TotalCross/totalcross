// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package tc.simulator;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.awt.GraphicsEnvironment;
import java.util.Arrays;
import java.util.concurrent.ConcurrentLinkedQueue;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import tc.preview.PreviewFrame;
import tc.preview.PreviewFrameSink;
import totalcross.ui.Container;
import totalcross.ui.Control;
import totalcross.ui.MainWindow;
import totalcross.ui.event.Event;
import totalcross.ui.event.PenEvent;
import totalcross.ui.gfx.Graphics;
import totalcross.ui.Window;

class LauncherPreviewLifecycleTest {
  private Launcher activeRuntime;

  @AfterEach
  void resetPreviewGlobals() {
    if (activeRuntime != null) {
      activeRuntime.stop();
      activeRuntime = null;
    }
    MainWindow.resetPreviewState();
    Launcher.instance = null;
    FirstPreviewApp.instance = null;
    SecondPreviewApp.instance = null;
    FailingPreviewApp.failure = null;
  }

  @Test
  void sequentialPreviewSessionsCreateFreshApplicationAndWindowState() {
    RecordingSink firstSink = new RecordingSink();
    activeRuntime = start(FirstPreviewApp.class, firstSink, "123x234x32");

    assertNotNull(FirstPreviewApp.instance);
    assertFrame(firstSink.frame, 123, 234);
    assertSame(FirstPreviewApp.instance, MainWindow.getMainWindow());
    assertSame(FirstPreviewApp.instance, Window.getTopMost());
    MainWindow firstMainWindow = MainWindow.getMainWindow();
    assertDoesNotThrow(activeRuntime::stop);
    activeRuntime = null;

    RecordingSink secondSink = new RecordingSink();
    activeRuntime = start(SecondPreviewApp.class, secondSink, "321x432x32");

    assertNotNull(SecondPreviewApp.instance);
    assertFrame(secondSink.frame, 321, 432);
    assertNotSame(firstMainWindow, MainWindow.getMainWindow());
    assertSame(SecondPreviewApp.instance, MainWindow.getMainWindow());
    assertSame(SecondPreviewApp.instance, Window.getTopMost());
    assertDoesNotThrow(activeRuntime::stop);
    activeRuntime = null;
  }

  @Test
  void previewStartupDoesNotRequireAwtAlertWindow() {
    assertFalse(RuntimeState.shouldCreateAlertBox(true, false));
    assertFalse(RuntimeState.shouldCreateAlertBox(true, true));
    assertFalse(RuntimeState.shouldCreateAlertBox(false, true));
    assertTrue(RuntimeState.shouldCreateAlertBox(false, false));
    if (Boolean.parseBoolean(System.getProperty("java.awt.headless"))) {
      assertTrue(GraphicsEnvironment.isHeadless());
    }

    RecordingSink sink = new RecordingSink();
    activeRuntime = start(FirstPreviewApp.class, sink, "234x345x32");

    assertNotNull(FirstPreviewApp.instance);
    assertFrame(sink.frame, 234, 345);
    assertSame(FirstPreviewApp.instance, MainWindow.getMainWindow());
    assertSame(FirstPreviewApp.instance, Window.getTopMost());
    assertNull(activeRuntime.getSimulatorCore().alert);
    assertDoesNotThrow(() -> activeRuntime.getSimulatorCore().alert("preview alert fallback"));
    assertDoesNotThrow(activeRuntime::stop);
    activeRuntime = null;
  }

  @Test
  void resizeLaysOutTheSelectionBeforePublishingTheFirstFrame() {
    ConcurrentLinkedQueue<PreviewFrame> frames = new ConcurrentLinkedQueue<>();
    activeRuntime = start(ResizeApp.class, frames::add, "320x240x32");
    ResizeApp app = (ResizeApp) MainWindow.getMainWindow();
    Container pane = new Container() {
      @Override
      public void onPaint(Graphics g) {
        g.backColor = 0x336655;
        g.fillRect(0, 0, width, height);
      }
    };
    Control center = new Control() {
      @Override
      public void onEvent(Event event) {
        if (event.type == PenEvent.PEN_DOWN) {
          app.presses++;
        }
      }

      @Override
      public void onPaint(Graphics g) {
        g.backColor = 0xEE2211;
        g.fillRect(0, 0, width, height);
      }
    };
    activeRuntime.showContainer(pane);
    activeRuntime.getSimulatorCore().eventLoop.invoke(() -> pane.add(center, Control.CENTER, Control.CENTER, 20, 20));
    int initialChanges = app.changes;
    int[][] sizes = {{320, 240, 1}, {400, 300, 1}, {480, 360, 1}, {320, 240, 1},
        {240, 320, 1}, {240, 320, 2}, {320, 240, 1}};
    for (int i = 0; i < sizes.length; ++i) {
      int w = sizes[i][0], h = sizes[i][1], scale = sizes[i][2];
      frames.clear();
      activeRuntime.resize(w, h, scale);
      PreviewFrame frame = frames.stream()
          .filter(f -> f.getWidth() == w * scale && f.getHeight() == h * scale && f.getDensity() == scale)
          .findFirst().orElseThrow();
      assertSame(app, MainWindow.getMainWindow());
      assertEquals(w, pane.getWidth());
      assertEquals(h, pane.getHeight());
      assertEquals(initialChanges + i, app.changes);
      assertSame(center, pane.findChild(w / 2, h / 2));
      assertSame(pane, pane.findChild(w / 2 + 11, h / 2));
      activeRuntime.pointer(w / 2, h / 2, 1, true);
      activeRuntime.pointer(w / 2, h / 2, 1, false);
      activeRuntime.pointer(5, 5, 1, true);
      activeRuntime.pointer(5, 5, 1, false);
      activeRuntime.getSimulatorCore().eventLoop.invoke(() -> {});
      assertEquals(i + 1, app.presses);
      int[] pixels = frame.copyPixels();
      assertEquals(0xEE2211, pixels[h * scale / 2 * frame.getStride() + w * scale / 2] & 0xFFFFFF);
      assertEquals(400 * scale * scale, Arrays.stream(pixels).filter(v -> (v & 0xFFFFFF) == 0xEE2211).count());
      assertEquals((w * h - 400) * scale * scale, Arrays.stream(pixels).filter(v -> (v & 0xFFFFFF) == 0x336655).count());
    }
  }

  public static final class ResizeApp extends MainWindow {
    int changes;
    int presses;

    @Override
    public void screenResized() {
      changes++;
      super.screenResized();
    }
  }

  @Test
  void failingPreviewConstructorPreservesInitializationCause() {
    RuntimeException failure = assertThrows(RuntimeException.class,
        () -> start(FailingPreviewApp.class, new RecordingSink(), "123x234x32"));

    assertTrue(failure instanceof IllegalStateException);
    assertTrue(failure.getMessage().contains("Failed to initialize preview MainWindow"));
    assertTrue(failure.getMessage().contains(FailingPreviewApp.class.getName()));
    assertFalse(failure instanceof NullPointerException);
    assertSame(FailingPreviewApp.failure, failure.getCause());
    assertNotNull(Launcher.instance);
    assertNull(Launcher.instance.eventLoop);
  }

  private Launcher start(Class<? extends MainWindow> appClass, PreviewFrameSink sink, String screen) {
    return Launcher.startPreviewFrames(appClass.getName(), sink, getClass().getClassLoader(),
        "/scr", screen, "/density", "1");
  }

  private static void assertFrame(PreviewFrame frame, int width, int height) {
    assertNotNull(frame);
    assertEquals(width, frame.getWidth());
    assertEquals(height, frame.getHeight());
  }

  public static final class FirstPreviewApp extends MainWindow {
    static FirstPreviewApp instance;

    public FirstPreviewApp() {
      instance = this;
    }
  }

  public static final class SecondPreviewApp extends MainWindow {
    static SecondPreviewApp instance;

    public SecondPreviewApp() {
      instance = this;
    }
  }

  public static final class FailingPreviewApp extends MainWindow {
    static IllegalStateException failure;

    public FailingPreviewApp() {
      failure = new IllegalStateException("deliberate preview constructor failure");
      throw failure;
    }
  }

  private static final class RecordingSink implements PreviewFrameSink {
    private PreviewFrame frame;

    @Override
    public void present(PreviewFrame frame) {
      this.frame = frame;
    }
  }
}
