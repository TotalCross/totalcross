// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#define Object NSObject*
#import <UIKit/UIKit.h>
#import "../../../xcode/tcvm/SceneEvents.h"
#import <Foundation/Foundation.h>
#include "../../nm/ui/darwin/mainview.h"
#define Class __Class
#include "GraphicsPrimitives.h"
#include "WindowSafeArea.h"
#define Context id
#include "event.h"
#undef Class

extern int32 keepRunning;
extern double screenContentScale;
static bool mainThreadSuspended;
static NSMutableArray *pendingCallbacks;
static BOOL uiStarted;
static BOOL deliveringCallbacks;

void iphone_privateUIStarted(void)
{
   @synchronized ([MainViewController class])
   {
      uiStarted = YES;
   }
}

static BOOL sceneInBackground; // VM event thread only
static BOOL retryingDrawable;

void iphone_privateSetSurfaceWillChange(int32 willChange);

// UIKit may deliver notifications before a scene exists. Only the VM event
// thread can safely call Java, after the first timer returns.
void TCQueueVMCallback(dispatch_block_t callback)
{
   @synchronized ([MainViewController class])
   {
      if (!pendingCallbacks)
         pendingCallbacks = [[NSMutableArray alloc] init];
      dispatch_block_t copy = [callback copy];
      [pendingCallbacks addObject:copy];
      [copy release];
   }
}

void TCSetSceneBackground(BOOL background)
{
   TCQueueVMCallback(^{
      sceneInBackground = background;
      if (background)
         iphone_privateSetSurfaceWillChange(true);
      postOnMinimizeOrRestore(background);
   });

   // The layer may have lost its backing even when the bounds are unchanged.
   if (!background)
      [(MainViewController *)window.rootViewController refreshSceneDrawable];
}

bool allowMainThread()
{
   return !mainThreadSuspended;
}

int32 iphone_privateIsEventAvailable()
{
   if ([DEVICE_CTX->_mainview isEventAvailable])
      return 1;
   @synchronized ([MainViewController class])
   {
      return uiStarted && !deliveringCallbacks && pendingCallbacks.count > 0;
   }
}

void setEditText(Context currentContext, TCObject control, NSString *str);

// ChildView queues single-touch pen events in physical pixels; Java window
// hit testing expects logical points. Convert only pen events here, leaving
// multitouch gestures and the physical safe-area insets unchanged.
static int32 iosPenPhysicalToLogical(int32 value)
{
   double scale = screenContentScale > 0 ? screenContentScale : 1.0;
   double logical = (double)value / scale;
   return logical >= 0 ? (int32)(logical + 0.5) : (int32)(logical - 0.5);
}

static void postIosPenEvent(Context currentContext, TotalCrossUiEvent type, NSDictionary *event)
{
   int32 physicalX = [[event objectForKey:@"x"] intValue];
   int32 physicalY = [[event objectForKey:@"y"] intValue];
   postEvent(currentContext, type, 0,
       iosPenPhysicalToLogical(physicalX),
       iosPenPhysicalToLogical(physicalY), -1);
}

void iphone_privatePumpEvent(Context currentContext)
{
   NSArray *callbacks = nil;
   @synchronized ([MainViewController class])
   {
      if (uiStarted && !deliveringCallbacks && pendingCallbacks.count)
      {
         deliveringCallbacks = YES;
         callbacks = pendingCallbacks;
         pendingCallbacks = nil;
      }
   }
   if (callbacks)
   {
      for (dispatch_block_t callback in callbacks)
         if (keepRunning)
            callback();
      [callbacks release];
      @synchronized ([MainViewController class])
      {
         deliveringCallbacks = NO;
      }
   }

   NSArray* events = [DEVICE_CTX->_mainview getEvents];
   for (NSDictionary *event in events)
   {
      if (!keepRunning)
         break;
      id type = [event objectForKey:@"type"];
      if(type == nil) continue;

      if([type isEqualToString:@"multitouchScale"])
      {
         postEvent(currentContext, MULTITOUCHEVENT_SCALE, [[event objectForKey:@"key"] intValue],  [[event objectForKey:@"x"] intValue], [[event objectForKey:@"y"] intValue], -1);
      }
      else
      if([type isEqualToString:@"mouseDown"])
      {
         postIosPenEvent(currentContext, PENEVENT_PEN_DOWN, event);
      }
      else
      if([type isEqualToString:@"mouseUp"])
      {
         postIosPenEvent(currentContext, PENEVENT_PEN_UP, event);
      }
      else
      if(([type isEqualToString:@"mouseDragged"]) || ([type isEqualToString:@"mouseMoved"]))
      {
         postIosPenEvent(currentContext, PENEVENT_PEN_DRAG, event);
      }
      else
      if([type isEqualToString:@"sipClosed"])
      {                                   
         #define CONTROLEVENT_SIP_CLOSED 306
         postEvent(currentContext, CONTROLEVENT_SIP_CLOSED, 0,0,0,0);
      }
      else
      if([type isEqualToString:@"safeAreaChanged"])
      {
         windowUpdateSafeAreaInsetsPhysical(
            currentContext,
            [[event objectForKey:@"top"] intValue],
            [[event objectForKey:@"left"] intValue],
            [[event objectForKey:@"bottom"] intValue],
            [[event objectForKey:@"right"] intValue]);
      }
      else
      if([type isEqualToString:@"screenChange"])
      {
         // After startup only this thread owns the EAGL context. UIKit
         // passes the layer and scale while laying out the attached view.
         if (sceneInBackground)
            continue;
         iphone_privateSetSurfaceWillChange(true);
         CGSize size = [DEVICE_CTX->_childview resizeGLDrawable:event[@"drawable"]];
         if (size.width <= 0 || size.height <= 0)
         {
            // Reattachment can precede the first usable Core Animation
            // transaction. Allow one deferred retry, never spin on failure.
            if (!retryingDrawable)
            {
               retryingDrawable = YES;
               MainViewController *controller = DEVICE_CTX->_mainview;
               dispatch_async(dispatch_get_main_queue(), ^{
                  if (controller.view.window.windowScene)
                     [controller refreshSceneDrawable];
               });
            }
            continue;
         }
         retryingDrawable = NO;
         screenContentScale = [event[@"scale"] doubleValue];
         TScreenConfiguration config = {
            .width = size.width, .height = size.height,
            .contentScale = screenContentScale, .fontScale = screen.fontScale,
            .deviceFontHeight = screen.deviceFontHeight,
            .generation = screen.surfaceGeneration, .surfaceReady = true,
            .nativeSurfaceChanged = true
         };
         screenApplyConfiguration(&screen, &config);
         screenChangeCommitted(currentContext, screenConsumePendingChanges(&screen));
      }
      else
      if([type isEqualToString:@"keyPress"]) //flsobral@tc126_59: now we support text edition directly in TotalCross controls!
      {
         int pressedKey = [[event objectForKey:@"key"] intValue];
         #define SK_BACKSPACE -1011
         #define SK_ENTER -1009
         if (pressedKey == '\n')
            postEvent(currentContext, KEYEVENT_SPECIALKEY_PRESS, SK_ENTER, 0,0,-1);
         else
         if (pressedKey == '\b')
            postEvent(currentContext, KEYEVENT_SPECIALKEY_PRESS, SK_BACKSPACE, 0,0,-1);
         else
            postEvent(currentContext, KEYEVENT_KEY_PRESS, pressedKey, 0, 0, -1);         
      }
      if([type isEqualToString:@"updateEdit"])
      {
         setEditText(currentContext, (TCObject)[[ event objectForKey:@"control"] longValue ], [ event objectForKey:@"value"]);
      }
   }
   [events release];
}

int32 iphone_privateInitEvent()
{
   return 1;
}

void iphone_privateDestroyEvent()
{
}

void notifyStopVM() // fdie@ the launcher mainthread notifies the vm thread to stop execution.
{
   mainThreadSuspended = true;
   printf("notifyStopVM\n");
   keepRunning = 0;
}
