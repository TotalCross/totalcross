// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#import "AppDelegate.h"
#import "../tcvm/SceneEvents.h"

@interface SceneDelegate : UIResponder <UIWindowSceneDelegate>
@property(nonatomic, retain) UIWindow *window;
@end

@implementation SceneDelegate

// UIKit can replace the delegate without ending the process. Keep the one
// controller tree and its drawable alive, but detach the old scene.
static UIWindow *primaryWindow;
static BOOL minimized;

- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session
      options:(UISceneConnectionOptions *)options
{
    if (![scene isKindOfClass:[UIWindowScene class]] ||
        ![session.role isEqualToString:UIWindowSceneSessionRoleApplication])
        return;

    UIWindowScene *windowScene = (UIWindowScene *)scene;
    if (!primaryWindow)
        primaryWindow = [[UIWindow alloc] initWithWindowScene:windowScene];
    else if (!primaryWindow.windowScene)
        primaryWindow.windowScene = windowScene;
    if (primaryWindow.windowScene == windowScene)
        self.window = primaryWindow;
}

- (void)sceneWillEnterForeground:(UIScene *)scene
{
    if (self.window.windowScene != scene)
        return;

    self.window.frame = ((UIWindowScene *)scene).coordinateSpace.bounds;
    // startVM synchronously enters initGLES. Never create a GL surface
    // on a notification-only launch or wait for the VM on the main queue.
    window = self.window;
    AppDelegate *app = (AppDelegate *)UIApplication.sharedApplication.delegate;
    [app initApp];
    if (minimized)
    {
        minimized = NO;
        [self.window makeKeyAndVisible];
        TCSetSceneBackground(NO);
    }
}

- (void)sceneDidBecomeActive:(UIScene *)scene
{
    if (self.window.windowScene == scene)
        TCSetSceneActive(YES);
}

- (void)sceneWillResignActive:(UIScene *)scene
{
    // Stop GPU use immediately, including temporary interruptions. Only
    // actual background transitions notify Java.
    if (self.window.windowScene == scene)
        TCSetSceneActive(NO);
}

- (void)sceneDidEnterBackground:(UIScene *)scene
{
    if (self.window.windowScene == scene && window && !minimized)
    {
        TCSetSceneActive(NO);
        minimized = YES;
        TCSetSceneBackground(YES);
    }
}

- (void)sceneDidDisconnect:(UIScene *)scene
{
    if (self.window.windowScene != scene)
        return;

    [self sceneDidEnterBackground:scene];
    window = nil;
    self.window.hidden = YES;
    self.window.windowScene = nil;
    self.window = nil;
}

- (void)dealloc
{
    [_window release];
    [super dealloc];
}
@end
