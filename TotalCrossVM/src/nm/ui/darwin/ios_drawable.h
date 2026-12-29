// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#ifndef TC_IOS_DRAWABLE_H
#define TC_IOS_DRAWABLE_H

#include <stdint.h>

// Serialized with the EAGL context. There is one replaceable request and
// one deadline, polled by the normal VM event pump (monotonic milliseconds).
typedef struct {
   uint32_t generation;
   int active, width, height, ready;
   double scale;
   uint64_t retryAt;
   unsigned delay;
} TCDrawable;

static inline void tcInvalidateDrawable(TCDrawable *state)
{
   *state = (TCDrawable){ .generation = state->generation + 1 };
}

static inline void tcRequestDrawable(TCDrawable *state, int width, int height, double scale)
{
   if (!state->active || width <= 0 || height <= 0 || scale <= 0)
      return;
   *state = (TCDrawable){ .generation = state->generation + 1, .active = 1,
                          .width = width, .height = height, .scale = scale };
}

static inline int tcDrawableDue(const TCDrawable *state, uint64_t now)
{
   return state->active && state->width && !state->ready && now >= state->retryAt;
}

static inline void tcDrawableFailed(TCDrawable *state, uint64_t now)
{
   state->ready = 0;
   state->delay = !state->delay ? 16 : state->delay >= 500 ? 1000 : state->delay * 2;
   state->retryAt = now + state->delay;
}

#endif
