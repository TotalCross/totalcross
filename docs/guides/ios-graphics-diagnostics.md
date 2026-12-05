<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# iOS graphics diagnostics

## Purpose

Use this guide when Java initialization or painting succeeds but the native
screen remains blank, stale, or unresponsive. Keep rendering, presentation,
and input delivery as separate hypotheses. The historical 7.3.0 investigation
is a reference, not proof that every future symptom has the same cause.

## Diagnostic workflow

1. Pin the product commit/tree, SDK package, native binary identity, device/OS,
   screen density and test source. Use a known-good comparison and an unchanged
   visual/interaction oracle. A successful build is not runtime validation.
2. Check Java startup, control construction and initial paint. A paint callback
   alone does not establish visible presentation.
3. Observe the native view/layer dimensions, content scale, EAGL context
   selection, drawable storage, framebuffer dimensions and completeness.
   A complete framebuffer (0x8CD5) is necessary for the tested path but does
   not prove that a frame was presented.
4. Follow screen configuration and the graphics-update path. Record change
   flags, surface readiness, pending surface change, dirty state, suppression
   reasons and actual presentation results. Distinguish intentional initial
   suppression from a persistent block.
5. Observe UIKit touch entry, event units, enqueue/dequeue and Java control
   dispatch. Compare physical and logical coordinates at the boundary, not
   just whether a touch reached the native layer. Verify press and repaint.
6. Change one hypothesis at a time. Recheck identical visual and interaction
   assertions with instrumentation removed before making release claims.

## Historical instrumentation map

These are locations in the investigated revisions; recheck their ownership
and names against current source before reuse.

| Area | Historical source | Evidence to collect |
| --- | --- | --- |
| Native surface | `TotalCrossVM/src/nm/ui/darwin/childview.m`, `mainview.m` | Context and drawable geometry, framebuffer status, present result |
| VM screen configuration | `TotalCrossVM/src/nm/ui/GraphicsPrimitives_c.h`, `GraphicsPrimitivesScreen_c.h` | Change flags, readiness, update eligibility |
| Graphics backend | `TotalCrossVM/src/nm/ui/backend/graphics/gles/gfx_Graphics_c.h` | Surface guard, update and presentation |
| Input | `TotalCrossVM/src/event/darwin/event.m` and UIKit view | Native and logical coordinates, dispatch, ordering |

The temporary `TC_IOS_GFX` trace was sampled to reduce disturbance and written
to app-private `Documents/tc-ios-native-graphics.log`. Appium collected it in
a finally block even when screenshot assertions failed. Historical trace
stages include `screen-change-event`, `screen-update-guard`,
`graphics-update`, `present`, and `pen-coordinate-conversion`.
Use only controlled diagnostic builds for temporary file logging; do not
ship the logger, temporary workflow triggers or diagnostic rendering changes.
Do not assume logging is timing-neutral. Keep raw traces separate from
permanent source documentation.

## Decisions from the 7.3.0 investigation

- [#540](https://github.com/TotalCross/totalcross/pull/540):
  reverting the safe-area root view to direct ChildView did not restore
  rendering. Do not repeat that rollback as the presumed fix.
- [#541](https://github.com/TotalCross/totalcross/pull/541):
  native diagnostics showed a complete framebuffer but no update/present
  calls. Java paint was not proof of successful presentation.
- [#542](https://github.com/TotalCross/totalcross/pull/542):
  an initial no-op screen change left the surface-change latch set.
  Committing the initial configuration restored visible rendering in the
  controlled experiment.
- [#543](https://github.com/TotalCross/totalcross/pull/543):
  native pen coordinates were physical pixels while Java hit-testing used
  logical units. The controlled example at scale 3 mapped (603,1677) to
  (201,559). The combined experiment passed initial palette, button
  interaction and updated palette on iPhone 16 Pro / iOS 26.0.
- [#544](https://github.com/TotalCross/totalcross/pull/544):
  merged production correction extracted the functional changes without
  temporary logging or workflow triggers. The physical PASS belongs to the
  instrumented experiment, not to the clean production revision.
  Orientation, density, multitouch, keyboard and resume coverage remain
  separate validation questions.

## Reusable test procedure and evidence

Use the single maintained [Device Farm graphics guide](https://github.com/TotalCross/totalcross-performance-lab/blob/main/docs/ios-graphics-devicefarm.md).
Pin the upstream SDK run/source and test ref; build with execute=false first.
Physical execution may incur cost and requires explicit approval.
The unchanged oracle checks initial colors, button delivery and updated
colors; capture logs even on failure. Do not start a paid run solely to
archive an investigation.

Historical source checkpoints (for reference, not merge inputs):

- Negative view experiment: [a6e03d032725](https://github.com/TotalCross/totalcross/tree/a6e03d0327250a7992202b33799983386093da1c).
- Native trace: [d1fa0fa4b918](https://github.com/TotalCross/totalcross/tree/d1fa0fa4b9186cce4bc1d1f4bdf91872713a3954).
- Surface latch: [791e8c465ccf](https://github.com/TotalCross/totalcross/tree/791e8c465ccfb8c9e0d34588a5467ea9d033c762).
- Combined diagnostic: [fa293b030c17](https://github.com/TotalCross/totalcross/tree/fa293b030c17be55d2672cf37475491a760bb8cd).
- [Physical PASS, run 43366672321](https://github.com/TotalCross/totalcross-performance-lab/actions/runs/43366672321).
- [Native diagnostics report](https://github.com/TotalCross/totalcross-performance-lab/blob/fe23e009fa2fcdbf8c36746cea58b9946a138858/reports/ios-graphics-730-native-diagnostics.md).
- [Surface-latch and input report](https://github.com/TotalCross/totalcross-performance-lab/blob/fe23e009fa2fcdbf8c36746cea58b9946a138858/reports/ios-graphics-730-surface-latch.md).

At investigation closeout, preserve the conclusion, rejected hypotheses,
revision identities, reproducible procedure, limitations, and follow-up owner.
Do not equate closing a diagnostic PR with resolving every related issue.
