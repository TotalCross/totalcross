// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

// Simulator-only companion to scripts/test-ios-scene-lifecycle.py --faults.
// Called under the GPU lock. Count activations, not layouts, so an incidental
// layout cannot reset the fault budget.
static int activation = -1;
static int failuresLeft;
static BOOL reportedBlocked;
static const char *fault;

static void testSceneTransition(BOOL active)
{
   static const struct { const char *stage; int count; } cases[] = {
      {"storage", 2}, {"storage", 1}, {"storage", 2}, {"storage", 5},
      {"storage", 11}, {"context", 1}, {"buffers", 1}, {"dimensions", 1},
      {"framebuffer", 1}, {"skia", 1}, {"present", 2}
   };
   if (active && ++activation < (int)(sizeof(cases) / sizeof(cases[0])))
   {
      fault = cases[activation].stage;
      failuresLeft = cases[activation].count;
   }
   reportedBlocked = NO;
   fprintf(stderr, "TC610 %d %s\n", activation, active ? "active" : "paused");
}

static BOOL testSceneFailure(const char *stage)
{
   if (!failuresLeft || strcmp(stage, fault))
      return NO;
   failuresLeft--;
   fprintf(stderr, "TC610 %d fail %s %llu\n", activation, stage, (unsigned long long)nowMillis());
   return YES;
}

static void testSceneBlocked(void)
{
   if (!reportedBlocked && !drawable.active && activation >= 0)
   {
      fprintf(stderr, "TC610 %d blocked\n", activation);
      reportedBlocked = YES;
   }
}
