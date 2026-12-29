// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#import <UIKit/UIKit.h>

#define Class __Class
#include "xtypes.h"
#include "tcvm.h"
#include "WindowServices_c.h"
#include "sipargs.h"
#undef Class
#include "mainview.h"
#include "gfx_ex.h"

bool allowMainThread();
extern int isShown; // mainview.m

int32 windowGetSIP()
{
   return isShown != 0;
}

void windowSetSIP(Context currentContext, int32 sipOption, TCObject control, int32 numeric)
{
   NSString *str = nil;
   if (control)
   {               
     Method m = getMethod(OBJ_CLASS(control), true, "getText", 0);
     if (!m) return; // guich@tc115_15: the ideal would be to "paste" the text in the current event queue instead of assuming this is an Edit or MultiEdit.
	  assert(sizeof(unichar) == sizeof(JChar));
     TValue ret = executeMethod(currentContext, m, control);
	  str = [ [ NSString alloc ] initWithCharacters: String_charsStart(ret.asObj) length: String_charsLen(ret.asObj) ];
   }
   SipArguments *args = [ [ SipArguments alloc ] init: SipArgsMake(sipOption, (__bridge id)control, numeric != 0, str) ];
   if (DEVICE_CTX && DEVICE_CTX->_mainview && allowMainThread)
      [ DEVICE_CTX->_mainview  performSelectorOnMainThread:@selector(showSIP:) withObject:args waitUntilDone: YES ];
   if (str) [str release];
   [args release];
}

void setEditText(Context currentContext, TCObject control, NSString *str)
{
   if (control)
   {
      int len = (int)[ str length ];
      unichar *data = (unichar*)xmalloc(len * sizeof(unichar));
      [ str getCharacters: data ];
      if (control && OBJ_CLASS(control))
      {
         TCObject msgObj = createStringObjectFromJCharP(currentContext, data, len);
         Method m = getMethod(OBJ_CLASS(control), true, "setText", 1, "java.lang.String");
         if (!m) return; // guich@tc115_15
         executeMethod(currentContext, m, control, msgObj);
         setObjectLock(msgObj, UNLOCKED);
      }
      xfree(data);
   }
}

void windowGetSafeAreaInsets(int32* top, int32* left, int32* bottom, int32* right) {
    // Java can request the initial insets from the VM thread.
    UIEdgeInsets insets = [DEVICE_CTX->_mainview currentSafeAreaInsets];
    *left = (int32) lround(insets.left * screenContentScale);
    *top = (int32) lround(insets.top * screenContentScale);
    *right = (int32) lround(insets.right * screenContentScale);
    *bottom = (int32) lround(insets.bottom * screenContentScale);
}
