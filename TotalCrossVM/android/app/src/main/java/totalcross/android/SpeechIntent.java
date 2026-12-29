// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

package totalcross.android;

import android.content.Intent;
import android.speech.RecognizerIntent;
import java.util.Locale;

final class SpeechIntent {
  private SpeechIntent() {}

  static Intent create(Locale locale, String title, int timeout) {
    Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
    if (locale != null && !locale.getLanguage().isEmpty() && !"und".equalsIgnoreCase(locale.getLanguage())) {
      String languageTag = locale.toLanguageTag();
      if (!"und".equals(languageTag) && !languageTag.startsWith("und-")) {
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, languageTag);
      }
    }
    intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, timeout);
    intent.putExtra(RecognizerIntent.EXTRA_PROMPT, title);
    return intent;
  }
}
