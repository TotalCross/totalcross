// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package totalcross.android;

import android.content.Intent;
import android.speech.RecognizerIntent;
import org.junit.Test;
import static org.junit.Assert.*;

import java.util.Locale;

public class LoaderSpeechIntentTest {
  @Test
  public void testLanguageExtraIsBcp47StringForRepresentativeLocales() {
    assertLanguageExtra(Locale.forLanguageTag("pt-BR"), "pt-BR");
    assertLanguageExtra(Locale.forLanguageTag("pt-PT"), "pt-PT");
    assertLanguageExtra(Locale.forLanguageTag("en-US"), "en-US");
    assertLanguageExtra(new Locale("pt", "US"), "pt-US");
  }

  @Test
  public void testUndeterminedLocaleOmitsLanguageExtra() {
    assertFalse(SpeechIntent.create(Locale.ROOT, "prompt", 2000)
        .hasExtra(RecognizerIntent.EXTRA_LANGUAGE));
    assertFalse(SpeechIntent.create(new Locale("und", "BR"), "prompt", 2000)
        .hasExtra(RecognizerIntent.EXTRA_LANGUAGE));
    assertFalse(SpeechIntent.create(null, "prompt", 2000)
        .hasExtra(RecognizerIntent.EXTRA_LANGUAGE));
  }

  private void assertLanguageExtra(Locale locale, String expectedTag) {
    Intent intent = SpeechIntent.create(locale, "Ação", 2000);
    assertEquals("Ação", intent.getStringExtra(RecognizerIntent.EXTRA_PROMPT));
    assertEquals(2000, intent.getIntExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, -1));
    assertTrue(intent.hasExtra(RecognizerIntent.EXTRA_LANGUAGE));
    Object actualExtra = intent.getExtras().get(RecognizerIntent.EXTRA_LANGUAGE);
    assertEquals(String.class, actualExtra.getClass());
    assertEquals(expectedTag, actualExtra);
  }
}
