<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# Milestone 5 — API 29/30/35/36 validation summary

Milestone 5 is complete. This summary consolidates the accepted M4 API 30
closeout and the M5 API 29, 35, and 36 validation slices. No M1–M4 investigation
or prior API 30/35/36 functional test was repeated during the API 29 slice.
All M5 functional runs reused the corrected default-off ARM64 Release runtime
(lib SHA-256 c86831b58e4beb0415468d354473cd0f7fc98c09ceb3549abd6d9b89b4316610)
and compatible APKs.

## Cross-API outcomes

| API | Corrected default-off customer/permission result | Default-off rendering result | EGL replacement evidence | Native crash result |
| --- | --- | --- | --- | --- |
| 29 | PASS; legacy storage grant, denial, return, and pregrant states asserted; marker operations matched permission state | PASS; exact retained/shared/new-image pixels through rotation and Home/foreground | NOT_RUN in default-off run | PASS; no fatal patterns |
| 30 | PASS; exact and marker grant, denied, and pregranted cases | PASS; exact pixels across orientation and new-image creation | Default-off event assertion NOT_RUN; accepted diagnostic five-replacement sequence PASS | PASS; no fatal patterns after correction |
| 35 | PASS; exact and marker grant, denied-return, and pregranted cases | PASS; exact pixels across rotation, Home/foreground, Settings return, and new image | NOT_RUN in default-off run; diagnostic control not repeated | PASS; no fatal patterns |
| 36 | PASS; exact and marker grant, denied-return, and pregranted cases | PASS; exact pixels across rotation, Home/foreground, Settings return, and new image | NOT_RUN in default-off run; equivalent diagnostic Settings-return sequence PASS | PASS; no fatal patterns |

API 29 permission and image evidence is in M5-api29-validation.md,
M5-api29-scenario-results.json, M5-api29-pixel-assertions.json, and its
screenshots. API 30 evidence is in M4-api30-default-off-closeout.md and
M4-api30-five-replacements.json. API 35 and API 36 reports and machine-readable
assertions are M5-api35-validation.md and M5-api36-validation.md.

## Rendering and EGL replacement are separate assertions

The default-off rendering probe passed on all four APIs. It retained the
shared and retained images after the recorded transitions and rendered a new
image with the asserted RGB pixels. For API 29 and API 35, default-off EGL
destroy/create was not established. API 30's final default-off run logged
surface generations but no EGL destroy/create. API 36's default-off run also
suppressed lifecycle logging and does not independently establish replacement.

The existing diagnostic evidence supplies the direct replacement checks:
API 30's accepted M4 forced replacement set completed five ordered cycles with
Skia cleanup before old EGL teardown and replacement Skia initialization only
after EGL became current. API 36's natural diagnostic Settings return recorded
seq 58 valid-current Skia cleanup end, seq 59 EGL destroy begin, seq 70
replacement EGL current, and seq 82 Skia initialization end. The separate
diagnostic controls were not repeated on API 29 or 35. Functional pixels are
not used as a substitute for EGL event evidence.

## Historical and corrected runtime results

The historical official 7.3.0 runtime produced the reported native crashes on
API 30, 35, and 36; its tested API 29 control did not show that graphics crash
but had legacy storage-operation limitations. After the permanent lifecycle
correction, the reused default-off release runtime passed the focused
customer scenarios and graphics checks on API 29, 30, 35, and 36 without the
original native crash. API 29 used the Android Storage permission model and
did not use MANAGE_EXTERNAL_STORAGE. The marker app created and deleted
/sdcard/asd only when WRITE_EXTERNAL_STORAGE was granted; denial returned the
expected permission error and left no path.

## Remaining boundaries

- EGL replacement under default-off logging remains NOT_RUN as a direct event
  assertion on API 29, 30, 35, and 36. Existing diagnostic evidence confirms
  the lifecycle order on API 30 and API 36.
- The API 29 and API 35 diagnostic replacement controls were not repeated.
- M6 and final report consolidation are NOT_RUN and require explicit approval.
- The shared non-Android Skia initialization return-contract change still
  needs the applicable non-Android compile validation during final PR review.
- The two missing Android UI assets and the unrelated full-harness ADB Back
  timeout remain independent findings. This validation did not investigate or
  correct either item.
