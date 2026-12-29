// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only



#include "tcvm.h"

void updateScreen(Context currentContext);
void markWholeScreenDirty(Context currentContext);
void vmSetAutoOff(bool enable); // vm_c.h

// Platform-specific code
#if TC_WINDOWING_SDL
 #include "sdl/event_c.h"
#elif TC_WINDOWING_NATIVE
 #if TC_OS_WINDOWS || TC_OS_WINCE
  #include "win/event_c.h"
 #elif TC_OS_ANDROID
  #include "android/event_c.h"
 #elif TC_OS_IOS
  #include "darwin/event_c.h"
 #elif TC_OS_LINUX
  #include "linux/event_c.h"
 #else
  #error Unsupported native event backend
 #endif
#else
 #error No event backend selected
#endif
//

static Method onMinimize;
static Method onRestore;
static bool isMinimized;

static void checkTimer(Context currentContext)
{
   if (nextTimerTick != 0 && !isMinimized)
   {
      int32 now = getTimeStamp();

      if (now >= nextTimerTick && _onTimerTick && _onTimerTick->code)
      {
#if TC_OS_IOS
         // MainWindow.appStarting schedules initUI on the first tick. Nested
         // pumps (e.g. a modal in initUI) must not release callbacks early.
         static bool firstTick = true;
         if (firstTick && !iphone_privateCanStartUI())
            return;
         bool initializing = firstTick;
         firstTick = false;
#endif
         nextTimerTick = 0;
         executeMethod(currentContext, _onTimerTick, mainClass, true);
#if TC_OS_IOS
         if (initializing && currentContext->thrownException == null)
            iphone_privateUIStarted();
#endif
      }
   }
}

extern bool wokeUp();

static bool pumpEvent(Context currentContext)
{          
   bool ok = true;   
   if (currentContext != mainContext) // only pump events on the mainContext
   {
      ok = false;
      goto sleep;
   }
   if (callGConMainThread)
   {
      callGConMainThread = false;
      gc(currentContext);
   }
   if (privateIsEventAvailable())
      privatePumpEvent(currentContext);
   checkTimer(currentContext);
sleep:
#if !TC_OS_IOS
   Sleep(1); // avoid 100% cpu - important on Android!
#endif   
   return ok;
}

int32 isEventAvailable()
{  
   Sleep(1); // avoid 100% cpu - important on Android!
   return privateIsEventAvailable();
}

void pumpEvents(Context currentContext)
{
   if (keepRunning)
      do
      {
         if (!pumpEvent(currentContext))
            break;
      } while (isEventAvailable() && keepRunning);

   if (!keepRunning && !appExitThrown)
   {
      appExitThrown = true;
      throwException(currentContext, AppExitException,null);
   }
}

void mainEventLoop(Context currentContext)
{
   // now that the Main class was load, it's safe to get these methods
   _postEvent = getMethod(OBJ_CLASS(mainClass), true, "_postEvent", 6, J_INT, J_INT, J_INT, J_INT, J_INT, J_INT);
   _onTimerTick = getMethod(OBJ_CLASS(mainClass), true, "_onTimerTick", 1, J_BOOLEAN);
   onMinimize = getMethod(OBJ_CLASS(mainClass), true, "_onMinimize", 0);
   onRestore = getMethod(OBJ_CLASS(mainClass), true, "_onRestore", 0);

   if (_onTimerTick == null || _postEvent == null || onMinimize == null || onRestore == null) // unlikely to occur...
      throwException(currentContext, RuntimeException, "Can't find event methods.");
   else
      while (keepRunning)
      {    
#ifdef __gl2_h_
         if (markedImages > 0) // if another thread asked for a gc, then trigger another one now to dispose the images
         {
            lastGC = markedImages = 0;
            gc(currentContext);
         }
#endif         
         pumpEvent(currentContext);
      }
}

void postEvent(Context currentContext, TotalCrossUiEvent type, int32 key, int32 x, int32 y, int32 mods)
{
   if (mainClass != null && _postEvent != null)
   {
      executeMethod(currentContext, _postEvent, mainClass, (int32)type, key, x, y, keyGetPortableModifiers(mods), getTimeStamp()); // events are always posted to the main execution line
   }
}

void postOnMinimizeOrRestore(int32 minimized)
{
   isMinimized = minimized != 0;
   if (mainClass != null)
   {
      Context callbackContext = lifeContext;
#if TC_OS_IOS
      // Scene callbacks already run on the program thread. A blocking
      // Window.popup in onRestore must pump input and the pending drawable
      // on that thread's Java stack. Keep the separate minimize context.
      if (!isMinimized)
         callbackContext = mainContext;
#endif
      executeMethod(callbackContext, isMinimized ? onMinimize : onRestore, mainClass);
   }
}

int32 initEvent()
{
   return privateInitEvent() != 0;
}

void destroyEvent()
{
   if (oldAutoOffValue != 0) // if user changed the state, restore the old value of the auto-off timer
      vmSetAutoOff(true);
   privateDestroyEvent();
   freeArray(interceptedSpecialKeys);
}
