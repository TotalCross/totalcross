<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->

# Findings

## Baseline and issue context

- Issue #465 reports `NoSuchFieldError` for the mutable instance field `MemorySampler.count`, arrays with zero or impossible negative lengths, and later null-related failures after a caught exception.
- The issue explicitly warns that the field, array, and exception symptoms may be independent or causally downstream. No causal conclusion is made here.
- The supplied minimal reproducer uses nested static `State`, `String[]`, `long[]`, `int count`, and a small `long` sentinel.
- Current-master reproduction, JavaSE output, historical positive control, class metadata, and runtime lookup remain untested.

## Hypotheses

| Hypothesis | Status | Evidence needed |
|---|---|---|
| Converter omitted/misclassified a field or serialized an inconsistent layout | Open | Compare class fields, converter output, and TCZ metadata. |
| VM resolves a valid field against the wrong class/category/offset | Open | Trace actual lookup and bound entry after validating metadata. |
| Wrong reference was fetched, exposing invalid apparent array length | Open | Record object identity, field offset, array type/header, and neighboring fields. |
| Array header itself was corrupted | Open | Demonstrate that the expected array object is fetched before reading an invalid header. |
| Exception/call-frame state is independently corrupted | Open | Reproduce after a successful baseline field access with no preceding layout fault. |
| #464 long-constant corruption explains any #465 symptom | Open | Compare independent reproductions and earliest divergence. |

## Confirmed / discarded

None yet.
