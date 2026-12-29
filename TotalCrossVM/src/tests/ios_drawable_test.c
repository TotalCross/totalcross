// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

// Run with cc -std=c11 -Wall -Wextra -Werror ios_drawable_test.c -o /tmp/ios_drawable_test
// The companion simulator test exercises EAGL, Java callbacks and actual pixels.
#include "../nm/ui/darwin/ios_drawable.h"
#include <assert.h>
#include <stdio.h>

static void resume(TCDrawable *state)
{
   state->active = 1;
   tcRequestDrawable(state, 400, 800, 2);
   assert(tcDrawableDue(state, 0));
}

int main(void)
{
   TCDrawable state = {0};
   assert(!tcDrawableDue(&state, 0));
   resume(&state);

   // Restore and layout arrive during a detached minimize batch. Neither
   // observing availability nor waiting for Java can consume the request.
   uint32_t initial = state.generation;
   for (int i = 0; i < 10000; i++)
      assert(tcDrawableDue(&state, i) && state.generation == initial);

   uint64_t now = 0;
   for (int i = 0; i < 10000; i++)
   {
      tcDrawableFailed(&state, now);
      unsigned delay = i < 6 ? 16u << i : 1000u;
      assert(!state.ready && !tcDrawableDue(&state, now + delay - 1));
      now += delay;
      assert(tcDrawableDue(&state, now));
   }
   // Rotate and change scale before the old retry. Ignore empty layouts.
   tcDrawableFailed(&state, now);
   tcRequestDrawable(&state, 1200, 600, 3);
   tcRequestDrawable(&state, 0, 0, 0);
   assert(state.width == 1200 && state.height == 600 && state.scale == 3);
   assert(state.generation != initial && tcDrawableDue(&state, now));
   state.ready = 1;
   assert(!tcDrawableDue(&state, now + 1000));

   for (int i = 0; i < 10000; i++)
   {
      // Background or disconnect while a retry is outstanding.
      tcDrawableFailed(&state, now);
      assert(state.delay == 16);
      uint64_t obsolete = state.retryAt;
      uint32_t generation = state.generation;
      tcInvalidateDrawable(&state);
      tcRequestDrawable(&state, 1200, 600, 3);
      assert(!state.ready && !tcDrawableDue(&state, obsolete));
      resume(&state);
      assert(state.generation != generation && !state.delay);
      state.ready = 1;
      assert(!tcDrawableDue(&state, obsolete));
   }
   puts("PASS pending layout, backoff, rotation, suspension and replacement");
}
