// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#import "speech_locale.h"
#include <assert.h>

int main(void)
{
   @autoreleasepool
   {
      NSLocale *br = [NSLocale localeWithLocaleIdentifier:@"pt_BR"];
      NSLocale *pt = [NSLocale localeWithLocaleIdentifier:@"pt_PT"];
      NSLocale *us = [NSLocale localeWithLocaleIdentifier:@"en_US"];
      NSSet *supported = [NSSet setWithObjects:br, pt, us, nil];
      assert(tcSpeechLocale(@[@"pt-BR"], us, supported) == br);
      assert(tcSpeechLocale(@[@"pt-PT"], br, supported) == pt);
      assert(tcSpeechLocale(@[@"en-US"], pt, supported) == us);
      assert(tcSpeechLocale(@[@"pt"], br, supported) == br);
      assert(tcSpeechLocale(@[], pt, supported) == pt);
      assert(!tcSpeechLocale(@[@"pt"], us, supported));
      assert(!tcSpeechLocale((@[@"fr-FR", @"pt-BR"]), br, supported));
      assert(!tcSpeechLocale(@[@"pt-BR"], br, [NSSet set]));
      assert(!tcSpeechMatches(br, us));
      assert(!tcSpeechMatches(pt, br));
      assert(!tcSpeechMatches(br, nil));
      assert(tcSpeechMatches([NSLocale localeWithLocaleIdentifier:@"pt-BR"], br));
   }
   return 0;
}
