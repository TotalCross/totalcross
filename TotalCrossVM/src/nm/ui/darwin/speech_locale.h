// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#ifndef TC_SPEECH_LOCALE_H
#define TC_SPEECH_LOCALE_H

#import <Foundation/Foundation.h>

// Ignore formatting extensions, but preserve the spoken language, regional
// variant and an explicitly selected script. Speech can otherwise silently
// substitute the keyboard's dictation language.
static inline BOOL tcSpeechMatches(NSLocale *requested, NSLocale *actual)
{
   return requested.languageCode.length && [requested.languageCode isEqual:actual.languageCode]
      && (!requested.countryCode.length || [requested.countryCode isEqual:actual.countryCode])
      && (!requested.scriptCode.length || [requested.scriptCode isEqual:actual.scriptCode]);
}

static inline NSLocale *tcSpeechLocale(NSArray<NSString *> *preferred, NSLocale *current,
                                        NSSet<NSLocale *> *supported)
{
   NSString *first = preferred.firstObject;
   NSLocale *requested = first.length ? [NSLocale localeWithLocaleIdentifier:first] : current;
   if (!requested.languageCode.length || [requested.languageCode isEqual:@"und"])
      return nil;
   // A language-only preference may use the current region, provided the
   // language agrees. Never select an arbitrary entry from an unordered set.
   if (!requested.countryCode.length && tcSpeechMatches(requested, current) && current.countryCode.length)
      requested = current;
   NSLocale *match = nil;
   BOOL ambiguous = NO;
   for (NSLocale *locale in supported)
   {
      if (!tcSpeechMatches(requested, locale))
         continue;
      if (tcSpeechMatches(locale, requested))
         return locale;
      if (match)
         ambiguous = YES;
      match = locale;
   }
   return ambiguous ? nil : match;
}

#endif
