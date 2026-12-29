// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#ifndef TC_IOS_GRAPHICS_H
#define TC_IOS_GRAPHICS_H

#ifdef __cplusplus
extern "C" {
#endif

// Only a successful begin acquires the GPU lock. Never enter Java, take
// the VM screen lock or call UIKit while holding it.
int TCGraphicsBegin(void);
void TCGraphicsEnd(void);

#ifdef __cplusplus
}
#endif
#endif
