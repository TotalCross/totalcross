// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#import <UIKit/UIKit.h>

// Non-owning alias for the connected window, also used by native presenters.
extern UIWindow *window;
void TCQueueVMCallback(dispatch_block_t callback);
void TCSetSceneBackground(BOOL background);
void TCSetSceneActive(BOOL active);
