// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#ifndef MAINVIEW_H
#define MAINVIEW_H

#import <UIKit/UIKit.h>
#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>
#import <UIKit/UITextView.h>
#import <CoreLocation/CLLocation.h>
#import <CoreLocation/CLLocationManager.h>
#import <CoreLocation/CLLocationManagerDelegate.h>
#import <WebKit/WebKit.h>
#include "GraphicsPrimitives.h"
#import "childview.h"
#import "sipargs.h"
#import "YTPlayerView.h"

@interface MainViewController : UIViewController<UITextViewDelegate,UIImagePickerControllerDelegate,CLLocationManagerDelegate, UIDocumentInteractionControllerDelegate, AVCaptureMetadataOutputObjectsDelegate>
{
   NSMutableArray* _events;
   UIView *root_view;
   ChildView *child_view;
   int lastOrientationSentToVM;
   int lastScreenWidthSentToVM;
   int lastScreenHeightSentToVM;
   CGFloat lastScaleSentToVM;
   BOOL refreshDrawable;
   UIEdgeInsets lastSafeAreaInsetsSentToVM;
   BOOL hasLastSafeAreaInsetsSentToVM;
   CGRect lastKeyboardFrameInScreen;
   BOOL hasLastKeyboardFrame;
   // keyboard
   UITextView* kbd;
   UIView* kbdDisabled;
   NSRange lastRange;
   // camera
   NSString* imageFileName;
   int imageW,imageH;
   UIImagePickerController *imagePicker;
   // barcode
   AVCaptureSession *_session;
   AVCaptureDevice *_device;
   AVCaptureDeviceInput *_input;
   AVCaptureMetadataOutput *_output;
   AVCaptureVideoPreviewLayer *_prevLayer;
   UIButton *barCodeButton;
   UIView *_highlightView;
   NSTimeInterval timeSpentReadingTheSameBarCode;
   // Youtube Player
   
   // gps

    // picker
    UIDocumentPickerViewController *documentPickerController;
@public
   CLLocationManager* locationManager;
   int locationFlags, locationDate, locationTime, locationSat, locationCount;
   double locationVeloc, locationPDOP, locationDir;
   double locationLat, locationLon;
   WKWebView * webView;
}
- (UIEdgeInsets)currentSafeAreaInsets;
- (void)refreshSceneDrawable;
- (bool)hasEvents;
// Consumes the caller's +1 reference. getEvents transfers the batch to the VM.
- (void)addEvent:(NSDictionary*)event;
- (bool)isEventAvailable;
- (NSArray*)getEvents;
- (void)showSIP:(SipArguments*)args;
- (void)destroySIP;
- (void)presentYoutubeVideo;
- (BOOL)textField:(UITextField *)textField shouldChangeCharactersInRange:(NSRange)range replacementString:(NSString *)string;
- (BOOL)textView:(UITextView *)textView shouldChangeTextInRange:(NSRange)range replacementText:(NSString *)text;
- (void) keyboardDidShow: (NSNotification *)notif;
- (void) keyboardWillChangeFrame: (NSNotification *)notif;
- (void) keyboardDidHide: (NSNotification *)notif;
- (void) updateKeyboardOverlapWithScreenFrame: (CGRect)keyboardFrameInScreen;
- (BOOL) updateKeyboardFrameFromNotification: (NSNotification *)notif;
- (BOOL) cameraClick:(NSString*) fileName width:(int)w height:(int)h type:(int)t;
- (BOOL) documentPickerStart:(NSString*) fileName width:(int)w height:(int)h type:(int)t;
- (void) updateLayout;
- (void) dialNumber:(NSString*) number;
- (BOOL) mapsShowAddress:(NSString*) address flags:(int)flags;
- (int) gpsStart;
- (void) gpsStop;
- (int) gpsUpdateLocation;
- (IBAction)closeWebView:(id)sender;
- (IBAction)closeBarcode:(id)sender;
- (UIViewController *) documentInteractionControllerViewControllerForPreview : (UIDocumentInteractionController *) controller;
@end

typedef struct
{
//   __unsafe_unretained UIWindow  *_window;
   __unsafe_unretained MainViewController  *_mainview;
   __unsafe_unretained ChildView *_childview;
} TScreenSurfaceEx, *ScreenSurfaceEx;

@interface WMFigPluginView : NSObject
-(void)scriptEnterFullScreen;
@end
#endif
