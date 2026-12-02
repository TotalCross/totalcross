// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#include "tcvm.h"

void executeThreadRun(Context context, TCObject thread);

#if defined WINCE || defined WIN32
 #include "win/tcthread_c.h"
#elif defined POSIX || defined ANDROID
 #include "posix/tcthread_c.h"
#endif

void executeThreadRun(Context context, TCObject thread)
{
   TCClass c = OBJ_CLASS(thread);
   Method run = getMethod(c, true, "run", 0);
#if TC_POSIX_WORKER_LIFECYCLE
   UNUSED(context);
#endif
   if (run != null)
   {
      Context cc;
      ThreadHandle h;
      h = ThreadHandleFromObject(thread);
      cc = newContext(h, thread, true);
      if (cc == null)
      {
#if TC_POSIX_WORKER_LIFECYCLE
         // The creating context may already have returned; never throw into it.
         debug("Can't create thread context");
#else
         throwException(context, OutOfMemoryError, "Can't create thread context");
#endif
      }
      else
      {
         Sleep(1);
#if !TC_POSIX_WORKER_LIFECYCLE
         setObjectLock(thread, UNLOCKED);
#endif
         executeMethod(cc, run, thread);
         deleteContext(cc, false);
      }
#if !TC_POSIX_WORKER_LIFECYCLE
      Thread_alive(thread) = false;
      threadDestroy(h, true);
#endif
   }
}

ThreadHandle threadCreateNative(Context context, ThreadFunc t, VoidP args)
{
   return privateThreadCreateNative(context, t, args);
}

ThreadHandle threadGetCurrent()
{
   return privateThreadGetCurrent();
}

void threadCreateJava(Context currentContext, TCObject this_)
{
   TCObject a;
#if TC_POSIX_WORKER_LIFECYCLE
   if (!reserveWorkerStart())
   {
      throwExceptionNamed(currentContext, "java.lang.IllegalThreadStateException", "VM is shutting down");
      return;
   }
#endif
   setObjectLock(this_,LOCKED);
   a = Thread_taskID(this_) = createByteArray(currentContext, sizeof(TThreadArgs));
   if (a != null)
   {
      ThreadHandle h = threadCreateNative(currentContext, privateThreadFunc, this_);
#if TC_POSIX_WORKER_LIFECYCLE
      if (h == null)
      {
         Thread_alive(this_) = false;
         Thread_taskID(this_) = null;
         setObjectLock(this_, UNLOCKED);
      }
      setObjectLock(a, UNLOCKED);
#else
      setObjectLock(a, UNLOCKED);
      if (h != null)
         threadCount++;
#endif
   }
#if TC_POSIX_WORKER_LIFECYCLE
   else
   {
      Thread_alive(this_) = false;
      setObjectLock(this_, UNLOCKED);
   }
   finishWorkerStart();
#endif
}

#if !TC_POSIX_WORKER_LIFECYCLE
void threadDestroy(ThreadHandle h, bool threadDestroyingItself)
{
   threadCount--;
   privateThreadDestroy(h,threadDestroyingItself);
}

void threadDestroyAll()
{
   Context c;
   int32 i;
   for (i = 0; i < MAX_CONTEXTS; i++)
      if ((c=contexts[i]) != null && c->thread != null)
      {
         threadDestroy(c->thread,false);
         c->thread = null;
      }
}
#endif

void freeMutex(int32 hash, VoidP pmutex)
{
   MUTEX_TYPE* mutex = (MUTEX_TYPE*)pmutex;
   UNUSED(hash);
   DESTROY_MUTEX_VAR(*mutex);
   xfree(mutex);
}

bool lockMutex(size_t address)
{
   MUTEX_TYPE* mutex;

   LOCKVAR(mutexes);
   if (!(mutex = htGetPtr(&htMutexes, address)))
   {
      if (!(mutex = (MUTEX_TYPE*)xmalloc(sizeof(MUTEX_TYPE))))
      {
         UNLOCKVAR(mutexes);
         return false;
      }
      SETUP_MUTEX;
      INIT_MUTEX_VAR(*mutex);
      if (!htPutPtr(&htMutexes, address, mutex))
      {                  
         DESTROY_MUTEX_VAR(*mutex);
         UNLOCKVAR(mutexes);
         return false;
      }
   }
   UNLOCKVAR(mutexes);
   RESERVE_MUTEX_VAR(*mutex); 
   return true;
}

void unlockMutex(size_t address)
{
   MUTEX_TYPE* mutex = htGetPtr(&htMutexes, address);
   RELEASE_MUTEX_VAR(*mutex);
}
