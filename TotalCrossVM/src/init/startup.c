// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only
 
#if defined(linux) && !defined(_GNU_SOURCE)
#define _GNU_SOURCE
#endif


#include "tcvm.h"
#include "tcz.h"
#include "nativeProcAddressesTC.h"
#include "../util/standard_stream.h"
#if TC_POSIX_WORKER_LIFECYCLE
 #include <unistd.h>
#endif
#if TC_WINDOWING_SDL
 #include "tcsdl.h"
#endif

#if defined (WINCE) || defined (WIN32)
 #include "malloc.h"
 #include "win/startup_c.h"
#elif defined(ANDROID)
 #include "android/startup_c.h"
#else
 #include "posix/startup_c.h"
#endif

static const char *const modules[] = {
    "tc.base.lang.tcz",
    "tc.base.util.tcz",
    "tc.base.misc.tcz",
    "TCUI.tcz"
};

static const size_t moduleCount =
    sizeof(modules) / sizeof(modules[0]);

void rebootDevice(); // implemented in nm/sys/<plat>/Vm_c.h
bool initGraphicsBeforeSettings(Context currentContext, int16 appTczAttr);
bool initGraphicsAfterSettings(Context currentContext);
void destroyGraphics();

static Context initAll(CharP* args)
{
   Context c = null;
   bool ok = true; // structured this way to make debugging easier
#if TC_POSIX_WORKER_LIFECYCLE
   if (!threadOpenAdmission())
      return null;
#endif
#if defined WIN32 && !defined WINCE
   char appPathTemp[MAX_PATHNAME];
   CharP auxP;
#else
   UNUSED(args);
#endif
#ifndef ANDROID
   getWorkingDir();
#endif
#if defined WIN32 && !defined WINCE
   if ((auxP = xstrstr(*args, " /cmd ")) != null) // check if there's a cmd line
      xstrncpy(appPathTemp, *args, (auxP - *args) * sizeof(char));
   if ((auxP = xstrrchr(appPathTemp, '/')) != null)
   {
      *auxP = 0;
      xstrcpy(appPath, appPathTemp);
      *args += xstrlen(appPathTemp) + 1;
   }
#endif
   ok = ok && initDebug();
   ok = ok && initGlobals();
   ok = ok && standardStreamInit();
   ok = ok && initMem();
   if (ok) firstTS = getTimeStamp();
   ok = ok && (c=initContexts()) != null;
   ok = ok && initObjectMemoryManager();
   ok = ok && initClassInfo();
   initNativeProcAddresses();
   if (ok) registerWake(true);
   return ok ? c : null;
}

static void destroyAll() // must be in inverse order of initAll calls
{
#if !TC_POSIX_WORKER_LIFECYCLE
   threadDestroyAll(); // retain the existing Windows teardown
#endif
   destroyingApplication = true; // now is safe to destroy all objects
   runFinalizers();
   destroyContexts();
   if (isMainWindow) destroyGraphics(); // graphics can't be destroyed before threads are destroyed
   registerWake(false);
   destroyNativeLib();
   if (tcSettings.showMemoryMessagesAtExit != NULL)
      showMemoryMessagesAtExit = *tcSettings.showMemoryMessagesAtExit; // guich@tc114: save in a global var, since tcSettings will no longer be available
   destroyObjectMemoryManager(); // must be before ClassInfo destroy
   destroyNativeProcAddresses();
   destroyClassInfo();
   xmemzero(&tcSettings, sizeof(tcSettings));
   destroyTCZ();
   destroyMem();    
   standardStreamDestroy();
   destroyDebug(); // must be after destroy mem, because mem leaks may be written to the debug
   destroyGlobals();
}

int32 exitProgram(int32 exitcode)
{
#if TC_POSIX_WORKER_LIFECYCLE
   // Drain before even event/settings teardown. A timeout or failed join is
   // not permission to finalize shared resources or return to a launcher
   // that may unload this library while native workers still execute.
   if (!threadDrainWorkers())
   {
#ifdef ANDROID
      privateExit(exitcode); // existing Android process-exit policy
      _exit(3); // fail closed if the Java exit path unexpectedly returns
#else
      _exit(exitcode == 0 ? 124 : exitcode);
#endif
   }
#endif
   if (exitcode != 0)
      debug("Exiting: %d", exitcode);
   exitCode = exitcode;
   if (isMainWindow) destroyEvent();
   if (exitCode != 106)
      storeSettings(true);
   destroyAll();
   mainClass = null;
   if (rebootOnExit) // set by Vm.exitAndReboot
      rebootDevice();      
   #ifdef ANDROID
   privateExit(exitcode); // exit from the android vm
   #endif
   return exitCode;
}

/*
 * flsobral@tc115
 * Changed loadLibraries to receive the path to be used, instead of always searching in the vm path.
 * Right now this change is sort of pointless (the function is used only once to check the vm path),
 * but I decided to keep it that way because the function looks more useful/reusable that way.
 */
static bool loadLibraries(Context currentContext, CharP path, bool first)
{
   Err err;
   volatile Heap h;
   TCHARPs *files=null,*head;
   char fname[MAX_PATHNAME];
   TCHAR searchPath[MAX_PATHNAME];
   int32 count=0,len;

   h = heapCreate();
   IF_HEAP_ERROR(h)
   {
      heapDestroy(h);
      return false;
   }
#ifdef ANDROID // guich@tc1681 - for Android, search TCZs only inside the apk 
   JNIEnv* env = getJNIEnv();
   jstring jret = (*env)->CallStaticObjectMethod(env, applicationClass, jlistTCZs);
   int jlen = (*env)->GetStringUTFLength(env, jret);
   CharP ret = heapAlloc(h,jlen+1), p = ret;
   jstring2CharP(jret, ret); // tcz files are comma-separated
   (*env)->DeleteLocalRef(env, jret);
   while (1)
   {
      CharP sep = strchr(p,',');
      if (sep)
         *sep = 0;
      if (xstrstr(p,"lib.tcz") || xstrstr(p,"Lib.tcz"))
         if (tczLoad(currentContext, p) == null)
            break;
      if (!sep) // reached end
         break;
      p = sep+1;
   }
   err = jlen > 0 ? NO_ERROR : 1;
#else
   CharP2TCHARPBuf(path, searchPath);
   err = listFiles(searchPath,0,&files,&count,h, LF_RECURSIVE);
   if (err == NO_ERROR && count > 0)
   {
      head = files;
      do
      {
         TCHARP2CharPBuf(files->value, fname);
         len = xstrlen(fname);
         CharPToLower(fname);
         if (strEq(&fname[len-7],"lib.tcz"))
         {
            TCHARP2CharPBuf(files->value, fname); // restore original case
            if (tczLoad(currentContext, fname) == null)
            {
               err = !NO_ERROR; // remove mem leak
               break;
            }
         }
         files = files->next;
      } while (files != head);
   }
#endif   
   heapDestroy(h);
   if (err != NO_ERROR && first)
      alert("Problem when loading TotalCross libraries (%X)",err);

   return err == NO_ERROR;
}

static bool checkFullScreenPlatform() // guich@tc120_59
{
   if (*tcSettings.fullScreenPlatformsPtr)
   {
      char plat[100];
      String2CharPBuf(*tcSettings.fullScreenPlatformsPtr, plat);
      if (xstrstr(plat, platform) == null)    // if the platform is not inside, set to false
      {
         *tcSettings.isFullScreenPtr = false;
         return false;
      }
   }
   return true;
}

#define ISNOTSIGNED 0
#define ISFREE 1
#define ISFAILED 2
#define ISWILLACTIVATE 3
#define ISACTIVATED 4
#define ISNORAS 5

TC_API int32 startProgram(Context currentContext)
{
   TCClass c;
   TCClass runtimeConfigurationClass;
   TCClass imageRuntimeConfigurationClass;
   Method runtimeConfigurationInit;
   Method imageRuntimeConfigurationInit;
   int32 retc;
   
   // load libraries must be before checking the activation, because the tcz may have been splitted
   if (!loadLibraries(currentContext, vmPath, true))
      return exitProgram(115);

   // 2.5 Resolve optional runtime configuration after Settings and graphics are stable.
   runtimeConfigurationClass = loadClass(currentContext, "totalcross.sys.runtime.RuntimeConfigurationStartup", true);
   if (runtimeConfigurationClass == null)
   {
      if (currentContext->thrownException != null)
         showUnhandledException(currentContext, true);
      return exitProgram(118);
   }
   runtimeConfigurationInit = getMethod(runtimeConfigurationClass, true, "initializeAtStartup", 0);
   if (!runtimeConfigurationInit)
      return exitProgram(119);
   executeMethod(currentContext, runtimeConfigurationInit);
   if (currentContext->thrownException != null)
   {
      showUnhandledException(currentContext, true);
      return exitProgram(120);
   }

   imageRuntimeConfigurationClass = loadClass(currentContext,
      "totalcross.sys.runtime.ImageRuntimeConfigurationStartup", true);
   if (imageRuntimeConfigurationClass == null)
   {
      if (currentContext->thrownException != null)
         showUnhandledException(currentContext, true);
      return exitProgram(121);
   }
   imageRuntimeConfigurationInit = getMethod(imageRuntimeConfigurationClass, true, "initializeAtStartup", 0);
   if (!imageRuntimeConfigurationInit)
      return exitProgram(122);
   executeMethod(currentContext, imageRuntimeConfigurationInit);
   if (currentContext->thrownException != null)
   {
      showUnhandledException(currentContext, true);
      return exitProgram(123);
   }
   
   // 3. Load the main class (also calls its static initializer)
   c = loadClass(currentContext, mainClassName, true); // some fields of totalcross.sys.Settings may be set by the programmer at the static initializer, called now
   if (c == null)
   {
      if (currentContext->thrownException != null)
         showUnhandledException(currentContext,true);
      else
         alert("Class not found or corrupted: %s",mainClassName);
      return exitProgram(116);
   }
   else
   if (currentContext->thrownException == null && keepRunning)
   {
#if TC_OS_DESKTOP
      TCWindowStartupOptions startupOptions;
      TCFullscreenSetting settingsFullscreen;
      int32 fullscreen;
      bool platformAllowed = checkFullScreenPlatform();

      startupOptions = desktopWindowStartupOptions;
      windowLoadStartupEnvironment(&startupOptions);
      settingsFullscreen = platformAllowed && *tcSettings.isFullScreenPtr
         ? TC_FULLSCREEN_TRUE
         : !platformAllowed ? TC_FULLSCREEN_FALSE : TC_FULLSCREEN_UNSET;
      windowResolveFullscreen(&startupOptions, settingsFullscreen, &fullscreen);
#if !TC_WINDOWING_SDL
      if (fullscreen)
         setFullScreen();
#else
      if (fullscreen && settingsFullscreen == TC_FULLSCREEN_TRUE)
         TCSDL_SetFullscreen(true);
#endif
#else
      checkFullScreenPlatform();
      if (*tcSettings.isFullScreenPtr)
         setFullScreen();
#endif
      // 4. Retrieve user settings
      retrieveSettingsChangedAtStaticInitializer(currentContext);
      // 5. create an instance and call the constructor
      mainClass = createObject(currentContext, mainClassName); // keep it locked
   }
   if (currentContext->thrownException == null && mainClass != null) // no unhandled exception was thrown?
   {
      // 6. call appStarting
      Method mainMtd = getMethod(OBJ_CLASS(mainClass), true, "appStarting", 1, J_INT, J_BOOLEAN);
      if (!mainMtd) return exitProgram(117);
      if (isMainWindow) waitUntilStarted();
      executeMethod(currentContext, mainMtd, mainClass, -1);
      // 7. call the main event loop
      if (isMainWindow) mainEventLoop(currentContext); // in the near future, MainClass apps will also receive events.
      // 8. call appEnding. Existing workers may stop cooperatively in onExit;
      // no new POSIX workers are admitted once the event loop is finished.
#if TC_POSIX_WORKER_LIFECYCLE
      threadBeginShutdown();
#endif
      executeMethod(currentContext, getMethod(OBJ_CLASS(mainClass), true, "appEnding", 0), mainClass);
   }

   return exitProgram(exitCode);
}

// copy next arg that is a path
static CharP nextArgPath(CharP buffer, CharP path)
{
   while (*buffer == ' ')
      buffer++;
   while (*buffer != '\0' && *buffer != ' ')
      *path++ = *buffer++;
   *path = '\0';
   return buffer;
}

void closeDebug();

static void loadExceptionClasses(Context currentContext)
{
   CharP* exceptions = throwableAsCharP;
   int32 n = (int32)ThrowableCount - 1;
   for (exceptions++; --n >= 0; )
      loadClass(currentContext, *exceptions++, false);
   lockClass = loadClass(currentContext, "totalcross.util.concurrent.Lock", false);
}

#if defined(ANDROID) || !defined(ENABLE_TEST_SUITE) // running in android without the test_suite macro defined must skip the test suite
#define ALLOW_TEST_SUITE false
#else
#define ALLOW_TEST_SUITE true
#endif

static CharP findCommandSeparator(CharP command)
{
#if TC_OS_DESKTOP
   CharP search = command;
   CharP separator;
   while ((separator = xstrstr(search, " /cmd")) != null)
   {
      if (separator[5] == ' ' || separator[5] == '\0')
         return separator;
      search = separator + 5;
   }
   return null;
#else
   return xstrstr(command, " /cmd ");
#endif
}

#if TC_OS_DESKTOP
typedef enum
{
   STARTUP_OPTION_SCREEN_BOUNDS,
   STARTUP_OPTION_FULLSCREEN,
   STARTUP_OPTION_MAXIMIZED,
   STARTUP_OPTION_SDL_PIXEL_FORMAT
} TCStartupOptionKind;

typedef struct
{
   const char *name;
   TCStartupOptionKind kind;
} TCStartupOption;

static const TCStartupOption startupOptions[] =
{
   { "/scr", STARTUP_OPTION_SCREEN_BOUNDS },
   { "/fullscreen", STARTUP_OPTION_FULLSCREEN },
   { "/maximized", STARTUP_OPTION_MAXIMIZED },
   { "/sdlPixelFormat", STARTUP_OPTION_SDL_PIXEL_FORMAT }
};

typedef struct
{
   bool traceRequested;
   bool testSuiteRequested;
   bool pathRequested;
   char path[MAX_PATHNAME];
} DesktopCommandLineOptions;

static bool isStartupOption(CharP command, CharP position, const char *option)
{
   size_t optionLength = xstrlen(option);
   return (position == command || *(position - 1) == ' ')
      && strncmp(position, option, optionLength) == 0
      && (position[optionLength] == ' ' || position[optionLength] == '\0');
}

static CharP parseScreenBounds(CharP value)
{
   int count = 0;
   int32 x, y, width, height;
   if (sscanf(value, "%d,%d,%d,%d%n", &x, &y, &width, &height, &count) != 4
      || (value[count] != '\0' && value[count] != ' ')
      || x < -2 || y < -2 || width == 0 || height == 0 || width < -1 || height < -1)
   {
      alert("Format: <other arguments> /scr x,y,width,height\nPass -1 to use the default and -2 to center on screen.");
      return null;
   }
   desktopWindowStartupOptions.x = x;
   desktopWindowStartupOptions.y = y;
   desktopWindowStartupOptions.width = width;
   desktopWindowStartupOptions.height = height;
   desktopWindowStartupOptions.screenSpecified = true;
   return value + count;
}

static const TCStartupOption *findStartupOption(CharP command, CharP position)
{
   size_t i;
   for (i = 0; i < sizeof(startupOptions) / sizeof(startupOptions[0]); ++i)
      if (isStartupOption(command, position, startupOptions[i].name))
         return &startupOptions[i];
   return null;
}

static bool parseInitialWindowState(TCInitialWindowState state)
{
   if (desktopWindowStartupOptions.initialState != TC_INITIAL_WINDOW_NORMAL
      && desktopWindowStartupOptions.initialState != state)
   {
      alert("/fullscreen and /maximized cannot be combined.");
      return false;
   }
   desktopWindowStartupOptions.initialState = state;
   return true;
}

static bool appendCommandToken(CharP *write, CharP output, int32 outputSize,
   bool *hasToken, CharP token, CharP tokenEnd)
{
   if (token == tokenEnd)
      return true;
   if (*hasToken)
   {
      if (*write - output >= outputSize - 1)
         return false;
      *(*write)++ = ' ';
   }
   while (token < tokenEnd)
   {
      if (*write - output >= outputSize - 1)
         return false;
      *(*write)++ = *token++;
   }
   *hasToken = true;
   return true;
}

static bool filterDesktopCommandLine(CharP command,
   DesktopCommandLineOptions *options)
{
   CharP read = command;
   CharP write = command;
   bool hasToken = false;
   int32 commandSize = xstrlen(command) + 1;

   xmemzero(options, sizeof(*options));
   windowResetCommandLineOptions(&desktopWindowStartupOptions);

   while (*read != '\0')
   {
      CharP token;
      CharP tokenEnd;
      const TCStartupOption *option;

      while (*read == ' ')
         read++;
      if (*read == '\0')
         break;
      token = read;
      while (*read != '\0' && *read != ' ')
         read++;
      tokenEnd = read;
      option = findStartupOption(command, token);
      if (option != null && option->kind == STARTUP_OPTION_SCREEN_BOUNDS)
      {
         CharP value = read;
         while (*value == ' ')
            value++;
         read = parseScreenBounds(value);
         if (read == null)
            return false;
         continue;
      }
      if (option != null && option->kind == STARTUP_OPTION_FULLSCREEN)
      {
         if (!parseInitialWindowState(TC_INITIAL_WINDOW_FULLSCREEN))
            return false;
         continue;
      }
      if (option != null && option->kind == STARTUP_OPTION_MAXIMIZED)
      {
         if (!parseInitialWindowState(TC_INITIAL_WINDOW_MAXIMIZED))
            return false;
         continue;
      }
      if (option != null && option->kind == STARTUP_OPTION_SDL_PIXEL_FORMAT)
      {
         CharP value = read;
         CharP valueEnd;
         while (*value == ' ')
            value++;
         valueEnd = value;
         while (*valueEnd != '\0' && *valueEnd != ' ')
            valueEnd++;
         if (valueEnd == value)
         {
            alert("Format: /sdlPixelFormat <auto|argb8888|rgb565>");
            return false;
         }
#if TC_WINDOWING_SDL
         {
            char saved = *valueEnd;
            bool valid;
            *valueEnd = '\0';
            valid = TCSDL_SetPixelFormatRequest(value);
            *valueEnd = saved;
            if (!valid)
            {
               alert("Format: /sdlPixelFormat <auto|argb8888|rgb565>");
               return false;
            }
         }
#else
         alert("/sdlPixelFormat requires SDL windowing.");
         return false;
#endif
         read = valueEnd;
         continue;
      }
      if (isStartupOption(command, token, "-t"))
      {
         options->traceRequested = true;
         continue;
      }
      if (isStartupOption(command, token, "-p"))
      {
         CharP path = read;
         CharP pathEnd;
         options->pathRequested = true;
         while (*path == ' ')
            path++;
         pathEnd = path;
         while (*pathEnd != '\0' && *pathEnd != ' ')
            pathEnd++;
         if (pathEnd != path)
            xstrncpy(options->path, path, sizeof(options->path) - 1);
         read = pathEnd;
         continue;
      }
      if (isStartupOption(command, token, "-testsuite"))
      {
         options->testSuiteRequested = true;
         continue;
      }
      if (!appendCommandToken(&write, command, commandSize, &hasToken,
         token, tokenEnd))
         return false;
   }
   *write = '\0';
   return true;
}

static bool prepareDesktopCommandLines(CharP vmCommandLine,
   CharP applicationCommandLine, int32 applicationCommandLineSize,
   DesktopCommandLineOptions *options)
{
   CharP separator;

   if (!filterDesktopCommandLine(vmCommandLine, options))
      return false;
   separator = findCommandSeparator(vmCommandLine);
   if (separator == null)
   {
      *applicationCommandLine = '\0';
      return true;
   }
   if (separator[5] == '\0')
      *applicationCommandLine = '\0';
   else
      xstrncpy(applicationCommandLine, separator + 6,
         applicationCommandLineSize - 1);
   return true;
}

#ifdef ENABLE_TEST_SUITE
#include "startup_test.h"
#endif
#endif

TC_API int32 startVM(CharP argsOriginal, Context* cOut)
{
   CharP cmdline;
   TCZFile loadedTCZ;
   char args[256];
   char argsLower[256];
#if TC_OS_DESKTOP
   char vmCommandLine[512];
   char applicationCommandLine[256] = { 0 };
   DesktopCommandLineOptions desktopCommandLineOptions = { 0 };
#endif
   CharP tczName;
   int32 argsOriginalLen = argsOriginal ? xstrlen(argsOriginal) : 0;
   CharP c;
   CharP commandLineToParse;
   Context currentContext;
   TCObject name;

#if defined(WINCE)
 #if _WIN32_WCE >= 300 // splitted because HPC211 must be just ignored.
    if (isWakeUpCall(argsOriginal))
      return 109;
 #endif
#elif TC_OS_DESKTOP
   if (argsOriginalLen > 0)
   {
      xstrncpy(vmCommandLine, argsOriginal, sizeof(vmCommandLine) - 1);
      if (!prepareDesktopCommandLines(vmCommandLine, applicationCommandLine,
         sizeof(applicationCommandLine), &desktopCommandLineOptions))
         return 110;
      argsOriginal = vmCommandLine;
      argsOriginalLen = xstrlen(vmCommandLine);
   }
#endif

   xstrncpy(args, argsOriginal, min32(sizeof(args)-1, argsOriginalLen));
   tczName = args;

   *cOut = currentContext = initAll(&tczName);
   if (currentContext == null)
      return 100;

   for (size_t i = 0; i < moduleCount; ++i) {
      const char *module = modules[i];

      if (!tczLoad(currentContext, module)) {
         alert("%s not found or corrupted. Please reinstall TotalCross", module);
         return 101;
      }
   }

   initException(); // load exceptions

#if TC_OS_DESKTOP
   if (desktopCommandLineOptions.traceRequested)
      traceOn = true;
   if (desktopCommandLineOptions.pathRequested)
   {
      closeDebug();
      xstrcpy(appPath, desktopCommandLineOptions.path);
   }
#endif

   xstrcpy(argsLower, args);
   CharPToLower(argsLower);
   if (xstrstr(argsLower, "launcher") && 0) // if executing the default Launcher, instead of creating a launcher for an application, run the testsuite
      xstrcpy(args, " /cmd -testsuite");

   cmdline = findCommandSeparator(args); // check if there's a cmd line
   if (cmdline) // if yes, split the cmdline and the tczName
   {
      *cmdline = 0;
      cmdline += cmdline[5] == ' ' ? 6 : 5;
   }

#if TC_OS_DESKTOP
   commandLineToParse = cmdline == null ? null : applicationCommandLine;
#else
   commandLineToParse = cmdline;
#endif

   if (cmdline || !*args) // parse the command line
   {
      if (ALLOW_TEST_SUITE && (!*args ||
#if TC_OS_DESKTOP
         desktopCommandLineOptions.testSuiteRequested
#else
         xstrstr(commandLineToParse,"-testsuite")
#endif
         ))
      {
         #ifdef ENABLE_TEST_SUITE
          initSettings(currentContext, "", null);
          retrieveSettings(currentContext, "TestSuite");
          if (!initGraphicsBeforeSettings(currentContext,0) || !initGraphicsAfterSettings(currentContext))
          {
             alert("Could not start graphics. Out of memory or problem with the fonts?");
             return exitProgram(103);
          }
          waitUntilStarted();
          imageClass = loadClass(currentContext, "totalcross.ui.image.Image", false);
          weakReferenceClass = loadClass(currentContext, "java.lang.ref.WeakReference", false);
          mainContext->OutOfMemoryErrorObj = createObject(currentContext, "java.lang.OutOfMemoryError"); // now its safe to initialize the OutOfMemoryErrorObj for the main context
          gcContext->OutOfMemoryErrorObj = createObject(currentContext, "java.lang.OutOfMemoryError");
          lifeContext->OutOfMemoryErrorObj   = createObject(currentContext, "java.lang.OutOfMemoryError");
          loadExceptionClasses(currentContext); // guich@tc112_18

          startTestSuite(currentContext); // run the testsuite before Graphics test to be able to test for Font and FontMetrics
          destroyGraphics();
         #else
          alert("The test suite is not\nlinked with the VM!\nExiting...");
         #endif
          return exitProgram(-1);
      }
#if TC_OS_DESKTOP
      if (commandLineToParse != null)
         xstrncpy(commandLine, commandLineToParse, sizeof(commandLine) - 1);
#else
      bool loop = true;
      c = commandLineToParse;
      if (commandLineToParse)
      while (loop)
      {
         switch (*commandLineToParse++)
         {
            case 0:
               commandLineToParse--;
               loop = false;
               break;
            case '-': // possible options
            {
               switch (toLower(*commandLineToParse++))
               {
                  case 't':
                  {
                     traceOn = true;
                     goto jumpArgument;
                  }
                  break;
                  case 'p': // required on systems that can't determine the executable directory of the current process
                  {
                     closeDebug(); // close debug file before an appPath change, not terrible :-(
                     commandLineToParse = nextArgPath(commandLineToParse, appPath);
                     goto jumpArgument;
                  }
                  break;
jumpArgument:
                  c = commandLineToParse;
                  default:
                     break;
               }
            }
            case ' ':
            default:
               break;
         }
      }
      while (*c == ' ' && *c != 0)
         c++;
      if (commandLine != null && c != null)
         xstrncpy(commandLine, c, sizeof(commandLine) - 1);
#endif
   }

#if defined(ENABLE_TRACE) && (defined(WINCE) || defined(ANDROID)) && !defined(DEBUG)
   traceOn = true;
#endif

#if defined(darwin) || defined(ANDROID)
   strcat(tczName, ".tcz");
#endif
   mainContext->OutOfMemoryErrorObj = createObject(currentContext, "java.lang.OutOfMemoryError"); // now its safe to initialize the OutOfMemoryErrorObj for the main context
   gcContext->OutOfMemoryErrorObj   = createObject(currentContext, "java.lang.OutOfMemoryError");
   lifeContext->OutOfMemoryErrorObj   = createObject(currentContext, "java.lang.OutOfMemoryError");
   imageClass = loadClass(currentContext, "totalcross.ui.image.Image", false);
   weakReferenceClass = loadClass(currentContext, "java.lang.ref.WeakReference", false);
   loadExceptionClasses(currentContext); // guich@tc112_18
   voidTYPE    = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Void",      false), "TYPE");
   booleanTYPE = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Boolean",   false), "TYPE");
   byteTYPE    = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Byte",      false), "TYPE");
   shortTYPE   = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Short",     false), "TYPE");
   intTYPE     = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Integer",   false), "TYPE");
   longTYPE    = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Long",      false), "TYPE");
   floatTYPE   = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Float",     false), "TYPE");
   doubleTYPE  = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Double",    false), "TYPE");
   charTYPE    = getStaticFieldObject(currentContext,loadClass(currentContext, "java.lang.Character", false), "TYPE");
   // used in convert
   charConverterPtr = getStaticFieldObject(currentContext, loadClass(currentContext, "totalcross.sys.Convert", false), "charConverter");
   ISO88591CharacterConverter = loadClass(currentContext, "totalcross.sys.CharacterConverter", false);
   UTF8CharacterConverter = loadClass(currentContext, "totalcross.sys.UTF8CharacterConverter", false);

   cloneable = loadClass(currentContext, "java.lang.Cloneable", false); // Loads the Cloneable interface.

   // Create a Java thread for the main context and call it "TC Event Thread"
   mainContext->threadObj = createObjectWithoutCallingDefaultConstructor(currentContext, "java.lang.Thread");
   name = createStringObjectFromCharP(currentContext, "TC Event Thread", -1);
   executeMethod(currentContext, getMethod(OBJ_CLASS(mainContext->threadObj), false, CONSTRUCTOR_NAME, 1, "java.lang.String"), mainContext->threadObj, name);
   setObjectLock(name, UNLOCKED);

   // Create a Java thread for the GC context and call it "Finalizer"
   gcContext->threadObj = createObjectWithoutCallingDefaultConstructor(currentContext, "java.lang.Thread");
   name = createStringObjectFromCharP(currentContext, "Finalizer", -1);
   executeMethod(currentContext, getMethod(OBJ_CLASS(gcContext->threadObj), false, CONSTRUCTOR_NAME, 1, "java.lang.String"), gcContext->threadObj, name);
   setObjectLock(name, UNLOCKED);

   if ((loadedTCZ = tczLoad(currentContext, tczName)) == null)
      return exitProgram(104);
   else
   {
      CharP mainClassName = loadedTCZ->header->names[0];
#if !defined(ANDROID) && !defined (PALMOS) && !defined (darwin) || defined (THEOS) // we load libraries in the application's path too (guich@tc139: all platforms except palm)
      loadLibraries(currentContext, appPath, false);
#endif      
      // 0. Initialize tcSettings structure
      if (!initSettings(currentContext, mainClassName, loadedTCZ))
         return exitProgram(105); // used at exit!
      else
      {
#if defined (WIN32) || (WINCE)
         // 0.5. Only one instance of the application allowed?
         if (!*tcSettings.multipleInstances && checkIfRunning())
            return exitProgram(106);
#endif
         // 1. Initialize the graphics
         isMainWindow = (loadedTCZ->header->attr & ATTR_HAS_MAINWINDOW) != 0;
         if (isMainWindow && !initEvent())
            return exitProgram(102);

         if (isMainWindow && (!initGraphicsBeforeSettings(currentContext,loadedTCZ->header->attr) || !keepRunning))
            return exitProgram(107);
         else
         {
            // 2. Retrieve the settings
            if (!retrieveSettings(currentContext, mainClassName) || !keepRunning) // Settings must always be initialized before the application
               return exitProgram(108); // used at exit!
            else
            if (isMainWindow && (!initGraphicsAfterSettings(currentContext) || !keepRunning))
               return exitProgram(109);
         }
      }
   }
   return 0; // sucessfull startup
}


/*
    Since the tcvm is a library, you must use a loader to call it.
    The loader's name must be the same of the TCZ file that stores the classes.
    Optionally, you may pass as arguments:
      -t trace the program
      -testsuite: runs the test suite and quits.
*/
TC_API int32 executeProgram(CharP argsOriginal)
{
   Context c;
   int32 rc = startVM(argsOriginal, &c);

   if (rc == 0)
      rc = startProgram(c);
   return rc;
}
