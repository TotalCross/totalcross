// Copyright (C) 2000-2013 SuperWaba Ltda.
// Copyright (C) 2014-2021 TotalCross Global Mobile Platform Ltda.
// Copyright (C) 2022-2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

#include <pthread.h>

#define CONVERT_PRIORITY(p,v) sched_get_priority_min(p)+(sched_get_priority_max(p)-sched_get_priority_min(p))*(v-1)/9
#define TC_WORKER_DRAIN_MS 2000
#define TC_WORKER_DRAIN_POLL_MS 10

/* This lock is independent of the VM heap and global mutex lifecycle. Never
 * hold it while executing Java, allocating VM objects, or joining a worker.
 * An admitted start remains visible until its creator finishes publication.
 * A record remains owned by the reaper until pthread_join succeeds, even after
 * the wrapper has stopped accessing VM state. */
typedef struct PosixWorker
{
   struct PosixWorker* next;
   ThreadArgs args;
   pthread_t handle;
   bool finished;
} PosixWorker;

static pthread_mutex_t workerLifecycleMutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t workerLifecycleChanged = PTHREAD_COND_INITIALIZER;
static PosixWorker* posixWorkers;
static int32 posixStarting;
static bool posixAdmissionClosed = true;
static bool posixReaperStarted;
static bool posixReaperDone;
static bool posixReaperFailed;
static pthread_t posixReaper;

bool threadOpenAdmission(void)
{
   bool ok;
   pthread_mutex_lock(&workerLifecycleMutex);
   ok = !posixWorkers && !posixStarting && !threadCount &&
        !posixReaperStarted && !posixReaperFailed;
   if (ok)
      posixAdmissionClosed = false;
   pthread_mutex_unlock(&workerLifecycleMutex);
   return ok;
}

static bool reserveWorkerStart(void)
{
   bool admitted;
   pthread_mutex_lock(&workerLifecycleMutex);
   admitted = !posixAdmissionClosed && !posixReaperFailed;
   if (admitted)
      ++posixStarting;
   pthread_mutex_unlock(&workerLifecycleMutex);
   return admitted;
}

static void finishWorkerStart(void)
{
   pthread_mutex_lock(&workerLifecycleMutex);
   --posixStarting;
   pthread_cond_signal(&workerLifecycleChanged);
   pthread_mutex_unlock(&workerLifecycleMutex);
}

void threadBeginShutdown(void)
{
   pthread_mutex_lock(&workerLifecycleMutex);
   posixAdmissionClosed = true;
   pthread_cond_signal(&workerLifecycleChanged);
   pthread_mutex_unlock(&workerLifecycleMutex);
}

/* Only this native reaper joins managed workers. In particular, a worker never
 * joins itself and shutdown never cancels a thread that owns VM or I/O state.
 * The reaper may block in a join (including foreign TLS cleanup); the shutdown
 * owner waits for the reaper with a bounded grace period instead. */
static VoidP reapPosixWorkers(VoidP unused)
{
   UNUSED(unused);
   pthread_mutex_lock(&workerLifecycleMutex);
   for (;;)
   {
      PosixWorker** link = &posixWorkers;
      PosixWorker* worker;
      while (*link && !(*link)->finished)
         link = &(*link)->next;
      worker = *link;
      if (worker)
      {
         int result;
         *link = worker->next;
         pthread_mutex_unlock(&workerLifecycleMutex);
         result = pthread_join(worker->handle, NULL);
         if (result == 0)
            xfree(worker);
         pthread_mutex_lock(&workerLifecycleMutex);
         if (result != 0)
         {
            /* A failed join is not evidence of termination. Fail closed. */
            worker->next = posixWorkers;
            posixWorkers = worker;
            posixReaperFailed = true;
            break;
         }
         continue;
      }
      if (posixAdmissionClosed && !posixStarting && !posixWorkers)
         break;
      if (pthread_cond_wait(&workerLifecycleChanged, &workerLifecycleMutex) != 0)
      {
         posixReaperFailed = true;
         break;
      }
   }
   posixReaperDone = true;
   pthread_mutex_unlock(&workerLifecycleMutex);
   return NULL;
}

bool threadDrainWorkers(void)
{
   int32 attempt, i;
   int64 started = getNanoTime();
   threadBeginShutdown();
   for (attempt = 0; attempt <= TC_WORKER_DRAIN_MS / TC_WORKER_DRAIN_POLL_MS; ++attempt)
   {
      bool done, failed, joinReaper;
      pthread_t reaper;
      pthread_mutex_lock(&workerLifecycleMutex);
      failed = posixReaperFailed;
      joinReaper = posixReaperStarted;
      done = !posixStarting && !threadCount && !posixWorkers &&
             (!joinReaper || posixReaperDone);
      reaper = posixReaper;
      pthread_mutex_unlock(&workerLifecycleMutex);
      if (failed)
         return false;
      if (done)
      {
         /* The reaper has no more worker joins or VM accesses after publishing
          * done. Join its native return before allowing the library to unload. */
         if (joinReaper && pthread_join(reaper, NULL) != 0)
            return false;
         pthread_mutex_lock(&workerLifecycleMutex);
         posixReaperStarted = posixReaperDone = false;
         pthread_mutex_unlock(&workerLifecycleMutex);

         /* No remaining managed worker should own a registered context. */
         for (i = 0; i < MAX_CONTEXTS; ++i)
            if (contexts[i] && contexts[i]->thread)
               return false;
         return true;
      }
      if (attempt == TC_WORKER_DRAIN_MS / TC_WORKER_DRAIN_POLL_MS ||
          (started > 0 && getNanoTime() - started >= (int64)TC_WORKER_DRAIN_MS * 1000000))
         break;
      Sleep(TC_WORKER_DRAIN_POLL_MS);
   }
   return false;
}

static ThreadHandle privateThreadCreateNative(Context context, ThreadFunc t, VoidP this_)
{
   ThreadHandle h = (ThreadHandle)0;
   int result = 0;
   ThreadArgs targs = ThreadArgsFromObject(this_);
   PosixWorker* worker = (PosixWorker*)xmalloc(sizeof(PosixWorker));
   if (!worker)
   {
      throwException(context, OutOfMemoryError, "Can't allocate thread record");
      return h;
   }
   targs->threadObject = this_;
   targs->context = context;
   worker->args = targs;
   worker->finished = false;

   /* The creator already holds a start reservation. A worker cannot pass its
    * first lifecycle-lock acquisition before its handle and record exist. */
   pthread_mutex_lock(&workerLifecycleMutex);
   if (posixReaperFailed)
      result = -1;
   else if (!posixReaperStarted)
   {
      result = pthread_create(&posixReaper, NULL, reapPosixWorkers, NULL);
      if (result == 0)
         posixReaperStarted = true;
   }
   if (result == 0)
      result = pthread_create(&worker->handle, NULL, t, worker);
   if (result == 0)
   {
      int policy;
      struct sched_param param;
      h = worker->handle;
      ThreadHandleFromObject(this_) = h;
      worker->next = posixWorkers;
      posixWorkers = worker;
      ++threadCount;
      if (pthread_getschedparam(h, &policy, &param) == 0)
      {
         param.sched_priority = CONVERT_PRIORITY(policy, Thread_priority(this_));
         /* Priority is advisory; lack of OS permission does not fail start. */
         (void)pthread_setschedparam(h, policy, &param);
      }
   }
   pthread_mutex_unlock(&workerLifecycleMutex);
   if (result != 0)
   {
      xfree(worker);
      throwException(context, OutOfMemoryError, "Can't create thread");
   }
   return h;
}

static ThreadHandle privateThreadGetCurrent()
{
   return pthread_self();
}

static VoidP privateThreadFunc(VoidP argP)
{
   PosixWorker* worker = (PosixWorker*)argP;
   TCObject thread;
   pthread_mutex_lock(&workerLifecycleMutex);
   thread = worker->args->threadObject;
   pthread_mutex_unlock(&workerLifecycleMutex);

#ifdef ANDROID
   {JNIEnv* env; (*androidJVM)->AttachCurrentThreadAsDaemon(androidJVM, &env, NULL);}
#endif
   /* The creator's context can have ended by now. The worker owns its own
    * context and keeps the Java thread object rooted through its final access. */
   executeThreadRun(NULL, thread);
   Thread_alive(thread) = false;
   setObjectLock(thread, UNLOCKED);
#ifdef ANDROID
   (*androidJVM)->DetachCurrentThread(androidJVM);
#endif

   pthread_mutex_lock(&workerLifecycleMutex);
   worker->finished = true;
   --threadCount;
   pthread_cond_signal(&workerLifecycleChanged);
   pthread_mutex_unlock(&workerLifecycleMutex);
   /* No VM or record access after publication. The reaper performs the join. */
   return NULL;
}
