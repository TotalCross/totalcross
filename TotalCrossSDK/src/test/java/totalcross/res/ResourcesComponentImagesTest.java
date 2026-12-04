// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package totalcross.res;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;

import totalcross.Launcher;
import totalcross.sys.Settings;
import totalcross.ui.NinePatch;
import totalcross.ui.image.Image;

class ResourcesComponentImagesTest {
  @Test
  void componentArtworkIsIndependentOfStyleWithoutProbingMissingVariants() throws Exception {
    tc.simulator.Launcher previousLauncher = Launcher.instance;
    byte previousStyle = Settings.uiStyle;
    boolean previousMessages = Settings.showDesktopMessages;
    Map<Field, Object> previousResources = new LinkedHashMap<>();
    for (Field field : Resources.class.getDeclaredFields()) {
      if (Modifier.isStatic(field.getModifiers()) && !Modifier.isFinal(field.getModifiers())) {
        field.setAccessible(true);
        previousResources.put(field, field.get(null));
      }
    }
    List<String> requested = new ArrayList<>();
    try {
      new tc.simulator.Launcher() {
        @Override
        public byte[] readBytes(String path) {
          requested.add(path);
          try (InputStream input = Resources.class.getResourceAsStream("/" + path)) {
            return input == null ? null : input.readAllBytes();
          } catch (java.io.IOException e) {
            throw new AssertionError(e);
          }
        }
      };
      Method loadImages = Resources.class.getDeclaredMethod("loadImages", String.class);
      loadImages.setAccessible(true);
      Method loadComponentImages = Resources.class.getDeclaredMethod("loadComponentImages");
      loadComponentImages.setAccessible(true);
      Constructor<NinePatch> ninePatchConstructor = NinePatch.class.getDeclaredConstructor();
      ninePatchConstructor.setAccessible(true);
      for (byte style : new byte[] { Settings.ANDROID_UI, Settings.HOLO_UI, Settings.MATERIAL_UI }) {
        for (Field field : previousResources.keySet()) {
          if (field.getType() == Image.class || field.getType() == TristateImage.class) {
            field.set(null, null);
          }
        }
        Settings.uiStyle = style;
        Field uiMat = Resources.class.getDeclaredField("uiMat");
        uiMat.setAccessible(true);
        uiMat.setBoolean(null, style == Settings.MATERIAL_UI);
        requested.clear();
        if (style == Settings.HOLO_UI) {
          loadImages.invoke(null, "totalcross/res/holo/");
        } else if (style == Settings.MATERIAL_UI) {
          loadImages.invoke(null, "totalcross/res/mat/");
        }
        loadImages.invoke(null, "totalcross/res/android/");
        assertNull(Resources.floatingFrg);
        assertNull(Resources.outlinededit);
        loadComponentImages.invoke(null);
        assertNotNull(Resources.floatingFrg);
        assertNotNull(Resources.outlinededit);
        assertNotNull(ninePatchConstructor.newInstance().load(Resources.edit.scaledBy(0.25, 0.25)));
        assertTrue(Resources.floatingFrg.getWidth() > 0);
        assertTrue(Resources.outlinededit.getWidth() > 0);
        assertEquals("totalcross/res/mat/floatingFrg.png", Resources.floatingFrg.getPath());
        assertEquals("totalcross/res/mat/outlined_edit.png", Resources.outlinededit.getPath());
        assertEquals(2, requested.stream().filter(p -> p.endsWith("/floatingFrg.png")
            || p.endsWith("/outlined_edit.png")).count());
        Image foreground = Resources.floatingFrg;
        Image outlined = Resources.outlinededit;
        loadComponentImages.invoke(null);
        assertSame(foreground, Resources.floatingFrg);
        assertSame(outlined, Resources.outlinededit);
      }
    } finally {
      for (Map.Entry<Field, Object> entry : previousResources.entrySet()) {
        entry.getKey().set(null, entry.getValue());
      }
      Settings.uiStyle = previousStyle;
      Settings.showDesktopMessages = previousMessages;
      Launcher.instance = previousLauncher;
    }
  }
}
