// Copyright (C) 2020-2021 TotalCross Global Mobile Platform Ltda
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#define Object NSObject*
#import "childview.h"
#import "mainview.h"
#include <math.h>
#include <pthread.h>
#include <time.h>
#include "ios_drawable.h"
#include "ios_graphics.h"
#import "../../../../xcode/tcvm/SceneEvents.h"

extern double screenContentScale;
static ScreenSurface gscreen;

// One process, one layer and one VM event thread. The mutex is a leaf lock:
// neither Java, UIKit, VM locks nor a dispatch to another thread can occur
// inside it. Resignation waits only for the current native GPU operation.
static pthread_mutex_t gpu = PTHREAD_MUTEX_INITIALIZER;
static TCDrawable drawable;
static CAEAGLLayer *drawableLayer;
static EAGLContext *context;
static GLuint framebuffer, renderbuffer;
static pthread_t owner;

static uint64_t nowMillis(void)
{
   return clock_gettime_nsec_np(CLOCK_MONOTONIC) / 1000000;
}

#if TARGET_OS_SIMULATOR && defined(TC_IOS_SCENE_TESTS)
#include "../../../tests/ios_scene_faults.h"
#else
#define testSceneBlocked() ((void)0)
#define testSceneTransition(active) ((void)0)
#define testSceneFailure(stage) NO
#endif

void TCSetSceneActive(BOOL active)
{
   pthread_mutex_lock(&gpu);
   if (drawable.active != active)
      testSceneTransition(active);
   if (!active && drawable.active)
   {
      tcInvalidateDrawable(&drawable);
      // Apple permits binding the same context on two threads only with
      // mutual exclusion. glFinish drains commands, it does not provide it.
      if (context)
      {
         EAGLContext *previous = [EAGLContext currentContext];
         if ([EAGLContext setCurrentContext:context])
         {
            glFinish();
            [EAGLContext setCurrentContext:previous];
         }
         else
            NSLog(@"TotalCross could not bind EAGL context for suspension");
      }
   }
   drawable.active = active;
   pthread_mutex_unlock(&gpu);
   if (active)
      [(MainViewController *)window.rootViewController refreshSceneDrawable];
}

int TCGraphicsBegin(void)
{
   pthread_mutex_lock(&gpu);
   if (drawable.ready && pthread_equal(owner, pthread_self()))
   {
      if ([EAGLContext currentContext] == context)
         return 1;
      gscreen->surfaceReady = false;
      tcDrawableFailed(&drawable, nowMillis());
   }
   testSceneBlocked();
   pthread_mutex_unlock(&gpu);
   return 0;
}

void TCGraphicsEnd(void)
{
   pthread_mutex_unlock(&gpu);
}

void TCRequestDrawable(int width, int height, double scale)
{
   pthread_mutex_lock(&gpu);
   tcRequestDrawable(&drawable, width, height, scale);
   pthread_mutex_unlock(&gpu);
}

int iphone_privateCanStartUI(void)
{
   pthread_mutex_lock(&gpu);
   int ready = drawable.ready;
   pthread_mutex_unlock(&gpu);
   return ready;
}

int TCDrawableDue(void)
{
   pthread_mutex_lock(&gpu);
   int due = tcDrawableDue(&drawable, nowMillis());
   pthread_mutex_unlock(&gpu);
   return due;
}

static void discardBuffers(void)
{
   destroySkiaScreen();
   if (framebuffer)
      glDeleteFramebuffers(1, &framebuffer);
   if (renderbuffer)
      glDeleteRenderbuffers(1, &renderbuffer);
   framebuffer = renderbuffer = 0;
}

static BOOL bindDrawable(void)
{
   if (!context)
      context = [[EAGLContext alloc] initWithAPI:kEAGLRenderingAPIOpenGLES2];
   if (!context || testSceneFailure("context") || ![EAGLContext setCurrentContext:context])
      return NO;

   // Retire the old Skia wrapper before replacing its underlying storage.
   discardBuffers();
   glGenFramebuffers(1, &framebuffer);
   glGenRenderbuffers(1, &renderbuffer);
   if (glGetError() != GL_NO_ERROR || !framebuffer || !renderbuffer || testSceneFailure("buffers"))
      return NO;
   glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
   glBindRenderbuffer(GL_RENDERBUFFER, renderbuffer);
   if (glGetError() != GL_NO_ERROR || testSceneFailure("storage") ||
       ![context renderbufferStorage:GL_RENDERBUFFER fromDrawable:drawableLayer])
      return NO;

   glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, renderbuffer);
   GLint width = 0, height = 0;
   glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_WIDTH, &width);
   glGetRenderbufferParameteriv(GL_RENDERBUFFER, GL_RENDERBUFFER_HEIGHT, &height);
   if (width != drawable.width || height != drawable.height || testSceneFailure("dimensions") ||
       glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE || testSceneFailure("framebuffer") ||
       glGetError() != GL_NO_ERROR)
      return NO;

   glViewport(0, 0, width, height);
   return glGetError() == GL_NO_ERROR &&
      initSkia(width, height, NULL, width * 4, gscreen->pixelformat) && !testSceneFailure("skia") &&
      glGetError() == GL_NO_ERROR;
}

int TCApplyDrawable(void)
{
   int changes = 0;
   pthread_mutex_lock(&gpu);
   // Recheck under the same lock as publication and suspension. A newer
   // generation can never be overwritten by an old retry or acknowledgement.
   if (tcDrawableDue(&drawable, nowMillis()))
   {
      if (bindDrawable())
      {
         TScreenConfiguration config = {
            .width = drawable.width, .height = drawable.height,
            .contentScale = drawable.scale, .fontScale = gscreen->fontScale,
            .deviceFontHeight = gscreen->deviceFontHeight,
            .generation = drawable.generation, .surfaceReady = true,
            .nativeSurfaceChanged = true
         };
         screenContentScale = drawable.scale;
         screenApplyConfiguration(gscreen, &config);
         changes = screenConsumePendingChanges(gscreen);
         owner = pthread_self();
         drawable.ready = 1;
      }
      else
      {
         gscreen->surfaceReady = false;
         if (context && [EAGLContext currentContext] == context)
            discardBuffers();
         tcDrawableFailed(&drawable, nowMillis());
      }
   }
   pthread_mutex_unlock(&gpu);
   return changes;
}

void graphicsUpdateScreenIOS(void)
{
   if (!TCGraphicsBegin())
      return;
   flushSkia();
   glBindRenderbuffer(GL_RENDERBUFFER, renderbuffer);
   if (glGetError() == GL_NO_ERROR && !testSceneFailure("present") &&
       [context presentRenderbuffer:GL_RENDERBUFFER])
      drawable.delay = 0;
   else
   {
      gscreen->surfaceReady = false;
      tcDrawableFailed(&drawable, nowMillis());
   }
   TCGraphicsEnd();
}

@implementation ChildView

int getTimeStamp();
int realAppH;
extern int appW,appH;
void Sleep(int ms);
void checkGlError(const char* op, int line);


+ (Class)layerClass 
{
   return [CAEAGLLayer class];
}

bool setupGL(int width, int height);

- (id)init:(UIViewController*) ctrl
{                                    
   self = [ super init ];
   firstCall = true;
   controller = ctrl;
   self.opaque = YES;
   self.contentMode = UIViewContentModeScaleToFill;
   UIPinchGestureRecognizer *pinchGesture = [[UIPinchGestureRecognizer alloc] initWithTarget:self action:@selector(handlePinch:)];
   [self addGestureRecognizer:pinchGesture];
   [pinchGesture release];
   return self;
}


- (void)setScreenValues: (void*)scr
{
   ScreenSurface screen = gscreen = scr;
   screenContentScale = self.contentScaleFactor;
   screen->screenW = (int32)lround(self.bounds.size.width * screenContentScale);
   screen->screenH = (int32)lround(self.bounds.size.height * screenContentScale);
   screen->contentScale = screenContentScale;
   screen->fontScale = 1;
   screen->pitch = screen->screenW*4;
   screen->bpp = 32;
   screen->pixels = (uint8*)1;
   screen->deviceFontHeight = (int32)[UIFont labelFontSize];
   screen->surfaceReady = false;
   drawableLayer = (CAEAGLLayer *)self.layer; // retained by the process-owned view
   drawableLayer.opaque = YES;
   drawableLayer.drawableProperties = @{ kEAGLDrawablePropertyRetainedBacking: @YES,
                                 kEAGLDrawablePropertyColorFormat: kEAGLColorFormatRGBA8 };
   // if ((deviceFontHeight&1) == 1) deviceFontHeight++; // even size fonts are better
}

- (UIDeviceOrientation)getOrientation
{
   int o = [[UIDevice currentDevice] orientation];
   if (o == UIDeviceOrientationFaceDown || o == UIDeviceOrientationFaceUp || o == UIDeviceOrientationUnknown)
      o = lastKnownOrientation;
   else
      lastKnownOrientation = o;
   //debug("orientation: %s",o == UIDeviceOrientationPortrait ? "Portrait" : o == UIDeviceOrientationLandscapeLeft ? "Landscape Left" : o == UIDeviceOrientationLandscapeRight ? "Landscape Right" : o == UIDeviceOrientationPortraitUpsideDown ? "Portrait UpsideDown" : "Unknown");
   return o;
}

- (CGSize)getResolution
{
   CGSize viewSize = self.bounds.size;
   CGFloat scale = self.contentScaleFactor;
   CGSize resolution = CGSizeMake(lround(viewSize.width * scale), lround(viewSize.height * scale));
   return resolution;
}

- (void)processEvent:(NSSet *)touches withEvent:(UIEvent *)event
{
   if ([ touches count ] == 1)
   {
      UITouch *touch = [ touches anyObject ];
      if (touch != nil && (touch.phase == UITouchPhaseBegan || touch.phase == UITouchPhaseMoved || touch.phase == UITouchPhaseEnded))
      {
         if (isMultitouching)
            [self gestureShouldEnd];
         if (touch.phase == UITouchPhaseMoved && [(MainViewController*)controller hasEvents]) // ignore move events if the last one was not yet consumed
            return;
         CGPoint point = [touch locationInView: self];
         [ (MainViewController*)controller addEvent:
          [[NSDictionary alloc] initWithObjectsAndKeys:
           touch.phase == UITouchPhaseBegan ? @"mouseDown" : touch.phase == UITouchPhaseMoved ? @"mouseMoved" : @"mouseUp", @"type",
           [NSNumber numberWithInt:(int)lround(point.x * self.contentScaleFactor)], @"x",
           [NSNumber numberWithInt:(int)lround(point.y * self.contentScaleFactor)], @"y", nil]
          ];
      }
   }
}

- (void)touchesBegan:(NSSet *)touches withEvent:(UIEvent *)event
{
   [self processEvent: touches withEvent:event];
}

- (void)touchesMoved:(NSSet *)touches withEvent:(UIEvent *)event
{
   [self processEvent: touches withEvent:event];
}

- (void)touchesEnded:(NSSet *)touches withEvent:(UIEvent *)event
{
   [self processEvent: touches withEvent:event];
}

- (BOOL)gestureRecognizerShouldBegin:(UIGestureRecognizer *)gestureRecognizer
{
	if ( [gestureRecognizer isKindOfClass:[UIPinchGestureRecognizer class]] )
   {
      isMultitouching = true;
      [ (MainViewController*)controller addEvent:
       [[NSDictionary alloc] initWithObjectsAndKeys:
        @"multitouchScale", @"type",
        [NSNumber numberWithInt:(int)1], @"key",
        [NSNumber numberWithInt:(int)0], @"x",
        [NSNumber numberWithInt:(int)0], @"y",
        nil]
       ];
   }
	return YES;
}

- (void)gestureShouldEnd
{
   isMultitouching = false;
   [ (MainViewController*)controller addEvent:
    [[NSDictionary alloc] initWithObjectsAndKeys:
     @"multitouchScale", @"type",
     [NSNumber numberWithInt:(int)2], @"key",
     [NSNumber numberWithInt:(int)0], @"x",
     [NSNumber numberWithInt:(int)0], @"y",
     nil]
    ];
}

- (BOOL)gestureRecognizerShouldEnd:(UIGestureRecognizer *)gestureRecognizer
{
	if ( [gestureRecognizer isKindOfClass:[UIPinchGestureRecognizer class]] )
      [self gestureShouldEnd];
	return YES;
}

-(void)handlePinch:(UIPinchGestureRecognizer*)sender
{
   if ([(MainViewController*)controller hasEvents]) // ignore move events if the last one was not yet consumed
      return;
   // note: unlike android, that sends the step since the last value, ios sends the actual scale value, as the docs says:
   // The scale value is an absolute value that varies over time. It is not the delta value from the last time that the
   // scale was reported. Apply the scale value to the state of the view when the gesture is first recognized—
   // do not concatenate the value each time the handler is called.
   // -- so we use the velocity to achieve the same results as in android. TODO use sender.scale to compute the steps
   if (sender.velocity == 0 || sender.velocity > 10 || sender.velocity < -10) return;
   double dscale = 1+sender.velocity/100;
   //NSLog(@"scale: %f, real scale: %f, vel: %f",dscale,sender.scale,sender.velocity);
   int *iscale = (int*)&dscale;
   [ (MainViewController*)controller addEvent:
    [[NSDictionary alloc] initWithObjectsAndKeys:
     @"multitouchScale", @"type",
     [NSNumber numberWithInt:(int)0], @"key",
     [NSNumber numberWithInt:(int)iscale[1]], @"x",
     [NSNumber numberWithInt:(int)iscale[0]], @"y",
     nil]
    ];
}

@end
