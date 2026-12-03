// Copyright (C) 2026 Amalgam Solucoes em TI Ltda
//
// SPDX-License-Identifier: LGPL-2.1-only

import totalcross.db.sqlite.SQLiteConnection;
import totalcross.io.File;
import totalcross.sql.ResultSet;
import totalcross.sql.Statement;
import totalcross.sys.Settings;
import totalcross.sys.Vm;
import totalcross.ui.MainWindow;
import totalcross.ui.image.Image;

/** Deployed native startup probe and downstream Linux functional smoke. */
public final class PosixShutdownProbe extends MainWindow {
  private static final String PERSISTED_VALUE = "worker-shutdown-committed";
  private static final String PREFIX = "TC_WORKER_PREFIX\n";
  private static volatile boolean releaseWorker;
  private static volatile boolean timeoutMode;
  private static volatile boolean requesterGo;
  private static volatile int raceAttempts;
  private static volatile int workerReady;
  private static volatile int churnComplete;
  private static volatile int nestedComplete;
  private static volatile int requestersReady;
  private static volatile boolean naturalScenarioMode;
  private static volatile boolean naturalRelease;
  private static volatile int naturalOuterReady;
  private static volatile int naturalNestedReady;
  private static volatile int naturalOuterComplete;
  private static volatile int naturalNestedComplete;
  private static volatile boolean naturalIoComplete;
  private static volatile int naturalAllocationSink;
  private static ShutdownWorker shutdownWorker;
  private static FinalizerSentinel finalizerSentinel;

  @Override
  public void initUI() {
    System.out.println("TC_PATH_MARKER appPath=" + Settings.appPath + " vmPath=" + Settings.vmPath);
    System.out.println("TC_STARTUP_MARKER");
    try {
      if (new File(path("native-shutdown-verify-settings")).exists()) {
        if (!PERSISTED_VALUE.equals(Settings.appSettings)) {
          throw new IllegalStateException("saved appSettings did not survive restart: "
              + Settings.appSettings);
        }
        System.out.println("TC_SETTINGS_PERSISTED");
        System.out.println("TC_STARTUP_COMPLETE");
        MainWindow.exit(0);
        return;
      }
      if (Settings.appPath == null || Settings.appPath.length() == 0
          || Settings.vmPath == null || Settings.vmPath.length() == 0) {
        throw new IllegalStateException("native path discovery returned an empty directory");
      }
      if (Settings.appPath.length() < 220
          && new File(Settings.appPath + "/comparison-control.jpg").exists()) {
        checkFile();
        checkSqlite();
        checkJpeg();
      }
      for (int scenario = 1; scenario <= 5; scenario++) {
        if (new File(path("native-shutdown-s" + scenario)).exists()) {
          runNaturalScenario(scenario);
          return;
        }
      }
      runWorkerShutdownProbe();
    } catch (Throwable failure) {
      System.out.println("TC_STARTUP_FAILURE=" + failure.getClass().getName()
          + ":" + failure.getMessage());
      MainWindow.exit(1);
    }
  }

  @Override
  public void onExit() {
    if (!naturalScenarioMode) {
      try {
        new Thread().start();
        System.out.println("TC_ON_EXIT_ADMISSION_FAILURE worker-start-was-accepted");
      } catch (IllegalThreadStateException expected) {
        System.out.println("TC_ON_EXIT_ADMISSION_REJECTED");
      }
    }
    if (!naturalScenarioMode && !timeoutMode && shutdownWorker != null) {
      synchronized (PosixShutdownProbe.class) {
        releaseWorker = true;
      }
      System.out.println("TC_ON_EXIT_RELEASE_SENT");
    }
  }

  private void runNaturalScenario(int scenario) throws Exception {
    final int workers = 8;
    final boolean nested = scenario == 2 || scenario == 5;
    final boolean pressure = scenario == 3 || scenario == 5;
    final boolean io = scenario == 4 || scenario == 5;
    final String name = "S" + scenario;
    naturalScenarioMode = true;
    naturalRelease = false;
    naturalOuterReady = 0;
    naturalNestedReady = 0;
    naturalOuterComplete = 0;
    naturalNestedComplete = 0;
    naturalIoComplete = !io;
    naturalAllocationSink = 0;
    workerReady = 0;
    synchronized (PosixShutdownProbe.class) {
      releaseWorker = false;
    }
    shutdownWorker = null;
    System.out.println("TC_SCENARIO_BEGIN=" + name);

    NaturalScenarioWorker[] scenarioWorkers = new NaturalScenarioWorker[workers];
    if (io) {
      shutdownWorker = new ShutdownWorker();
      shutdownWorker.start();
    }
    for (int i = 0; i < workers; i++) {
      scenarioWorkers[i] = new NaturalScenarioWorker(nested, pressure);
      scenarioWorkers[i].start();
    }

    for (int i = 0; i < 10000 && (naturalOuterReady != workers
        || naturalNestedReady != (nested ? workers : 0)
        || (io && workerReady == 0)); i++) {
      Vm.safeSleep(1);
    }
    if (naturalOuterReady != workers
        || naturalNestedReady != (nested ? workers : 0)
        || (io && workerReady == 0)) {
      throw new IllegalStateException(name + " workers did not reach the natural-completion barrier");
    }
    System.out.println("TC_SCENARIO_WORKERS_READY=" + name + " outer=" + naturalOuterReady
        + " nested=" + naturalNestedReady + " io=" + workerReady);

    if (pressure) {
      Vm.gc();
      System.out.println("TC_SCENARIO_GC_COMPLETE=" + name);
    }
    naturalRelease = true;
    synchronized (PosixShutdownProbe.class) {
      releaseWorker = true;
    }
    for (int i = 0; i < 10000 && (naturalOuterComplete != workers
        || naturalNestedComplete != (nested ? workers : 0) || !naturalIoComplete); i++) {
      Vm.safeSleep(1);
    }
    if (naturalOuterComplete != workers
        || naturalNestedComplete != (nested ? workers : 0) || !naturalIoComplete) {
      throw new IllegalStateException(name + " workers did not complete naturally");
    }
    for (int i = 0; i < workers; i++) {
      awaitNaturalTermination(scenarioWorkers[i], name + " outer worker " + i);
    }
    if (io) {
      awaitNaturalTermination(shutdownWorker, name + " I/O worker");
    }
    System.out.println("TC_SCENARIO_WORKERS_COMPLETE=" + name + " outer=" + naturalOuterComplete
        + " nested=" + naturalNestedComplete + " io=" + (io ? 1 : 0));
    System.out.println("TC_STARTUP_COMPLETE");
    MainWindow.exit(0);
  }

  private static void awaitNaturalTermination(Thread worker, String label) {
    for (int i = 0; i < 10000 && worker.isAlive(); i++) {
      Vm.safeSleep(1);
    }
    if (worker.isAlive()) {
      throw new IllegalStateException(label + " did not terminate naturally");
    }
  }

  private void runWorkerShutdownProbe() throws Exception {
    timeoutMode = new File(path("native-shutdown-timeout")).exists();
    boolean admissionRaceMode = new File(path("native-shutdown-admission-race")).exists();
    boolean workerExit = new File(path("native-shutdown-worker-exit")).exists();
    boolean concurrentExit = new File(path("native-shutdown-concurrent-exit")).exists();
    synchronized (PosixShutdownProbe.class) {
      releaseWorker = false;
    }
    workerReady = 0;
    churnComplete = 0;
    nestedComplete = 0;
    requestersReady = 0;
    raceAttempts = 0;
    requesterGo = false;
    finalizerSentinel = new FinalizerSentinel();
    shutdownWorker = new ShutdownWorker();
    shutdownWorker.start();
    if (admissionRaceMode) {
      new AdmissionRaceWorker().start();
    }

    for (int i = 0; i < 10000 && (workerReady == 0 || churnComplete != 8
        || nestedComplete != 8); i++) {
      Vm.safeSleep(1);
    }
    if (workerReady == 0 || churnComplete != 8 || nestedComplete != 8) {
      throw new IllegalStateException("managed worker did not reach its open-file/transaction barrier");
    }
    Vm.gc();
    System.out.println("TC_WORKER_READY file-open=1 transaction-open=1 churn=" + churnComplete
        + " nested=" + nestedComplete);

    if (workerExit || concurrentExit) {
      int count = concurrentExit ? 2 : 1;
      for (int i = 0; i < count; i++) {
        new ExitRequester().start();
      }
      for (int i = 0; i < 10000 && requestersReady != count; i++) {
        Vm.safeSleep(1);
      }
      if (requestersReady != count) {
        throw new IllegalStateException("exit requester did not reach its barrier");
      }
      System.out.println("TC_STARTUP_COMPLETE");
      requesterGo = true;
    } else {
      System.out.println("TC_STARTUP_COMPLETE");
      MainWindow.exit(0);
    }
  }

  private static final class ShutdownWorker extends Thread {
    @Override
    public void run() {
      File output = null;
      SQLiteConnection database = null;
      Statement statement = null;
      try {
        if (!naturalScenarioMode) {
          for (int i = 0; i < 8; i++) {
            new ChurnWorker().start();
          }
        }

        output = new File(path("native-worker-write.bin"), File.CREATE_EMPTY);
        byte[] prefix = PREFIX.getBytes();
        output.writeBytes(prefix, 0, prefix.length);
        output.flush();

        String databasePath = path("native-worker.sqlite");
        database = new SQLiteConnection("jdbc:sqlite:" + databasePath, databasePath);
        statement = database.createStatement();
        statement.executeUpdate("create table if not exists shutdown_probe (id integer primary key, state text)");
        if (!timeoutMode) {
          statement.executeUpdate("delete from shutdown_probe");
          statement.executeUpdate("insert into shutdown_probe values (1, 'baseline')");
        }
        database.setAutoCommit(false);
        statement.executeUpdate("update shutdown_probe set state='"
            + (timeoutMode ? "uncommitted-timeout" : PERSISTED_VALUE) + "' where id=1");
        Settings.appSettings = timeoutMode ? "worker-shutdown-uncommitted" : PERSISTED_VALUE;
        workerReady = 1;

        if (timeoutMode) {
          while (true) {
            Vm.sleep(10);
          }
        }
        System.out.println("TC_WORKER_WAIT_ENTER release=" + releaseWorker);
        boolean released;
        do {
          synchronized (PosixShutdownProbe.class) {
            released = releaseWorker;
          }
          if (!released) {
            Vm.sleep(1);
          }
        } while (!released);
        System.out.println("TC_WORKER_RELEASE_OBSERVED");

        byte[] tail = new byte[65536];
        for (int i = 0; i < tail.length; i++) {
          tail[i] = (byte) ((i * 17 + 3) & 0xff);
        }
        output.writeBytes(tail, 0, tail.length);
        output.flush();
        output.close();
        output = null;
        database.commit();
        statement.close();
        statement = null;
        database.close();
        database = null;
        System.out.println("TC_WORKER_WRITE_COMPLETE bytes=" + (prefix.length + tail.length)
            + " flush=1 close=1 sqlite-commit=1");
      } catch (Throwable failure) {
        System.out.println("TC_WORKER_FAILURE=" + failure.getClass().getName()
            + ":" + failure.getMessage());
      } finally {
        try {
          if (output != null) {
            output.close();
          }
          if (statement != null) {
            statement.close();
          }
          if (database != null) {
            database.close();
          }
        } catch (Throwable closeFailure) {
          System.out.println("TC_WORKER_CLOSE_FAILURE=" + closeFailure.getClass().getName());
        }
        if (naturalScenarioMode) {
          naturalIoComplete = true;
        }
      }
    }
  }

  private static final class NaturalScenarioWorker extends Thread {
    private final boolean nested;
    private final boolean pressure;

    NaturalScenarioWorker(boolean nested, boolean pressure) {
      this.nested = nested;
      this.pressure = pressure;
    }

    @Override
    public void run() {
      byte[] allocation = new byte[pressure ? 262144 : 1024];
      allocation[0] = 1;
      naturalAllocationSink = allocation[0];
      Thread nestedWorker = null;
      if (nested) {
        nestedWorker = new NaturalNestedScenarioWorker(pressure);
        nestedWorker.start();
      }
      synchronized (PosixShutdownProbe.class) {
        naturalOuterReady++;
      }
      while (!naturalRelease) {
        Vm.sleep(1);
      }
      if (nestedWorker != null) {
        awaitNaturalTermination(nestedWorker, "nested scenario worker");
      }
      naturalAllocationSink = allocation[0];
      synchronized (PosixShutdownProbe.class) {
        naturalOuterComplete++;
      }
    }
  }

  private static final class NaturalNestedScenarioWorker extends Thread {
    private final boolean pressure;

    NaturalNestedScenarioWorker(boolean pressure) {
      this.pressure = pressure;
    }

    @Override
    public void run() {
      byte[] allocation = new byte[pressure ? 262144 : 1024];
      allocation[0] = 2;
      naturalAllocationSink = allocation[0];
      synchronized (PosixShutdownProbe.class) {
        naturalNestedReady++;
      }
      while (!naturalRelease) {
        Vm.sleep(1);
      }
      naturalAllocationSink = allocation[0];
      synchronized (PosixShutdownProbe.class) {
        naturalNestedComplete++;
      }
    }
  }

  private static final class ChurnWorker extends Thread {
    @Override
    public void run() {
      byte[] pressure = new byte[131072];
      pressure[0] = 1;
      new NestedWorker().start();
      synchronized (PosixShutdownProbe.class) {
        churnComplete++;
      }
    }
  }

  private static final class NestedWorker extends Thread {
    @Override
    public void run() {
      byte[] pressure = new byte[131072];
      pressure[0] = 2;
      synchronized (PosixShutdownProbe.class) {
        nestedComplete++;
      }
    }
  }

  private static final class ExitRequester extends Thread {
    @Override
    public void run() {
      synchronized (PosixShutdownProbe.class) {
        requestersReady++;
      }
      while (!requesterGo) {
        Vm.sleep(1);
      }
      MainWindow.exit(0);
    }
  }

  private static final class AdmissionRaceWorker extends Thread {
    @Override
    public void run() {
      for (int i = 0; i < 4096; i++) {
        try {
          new RaceChild().start();
          raceAttempts++;
        } catch (IllegalThreadStateException expected) {
          System.out.println("TC_ADMISSION_RACE_REJECTED attempts=" + raceAttempts);
          return;
        }
        if ((i & 3) == 0) {
          Vm.sleep(1);
        }
      }
      System.out.println("TC_ADMISSION_RACE_NOT_REJECTED attempts=" + raceAttempts);
    }
  }

  private static final class RaceChild extends Thread {
    @Override
    public void run() {
      byte[] pressure = new byte[4096];
      pressure[0] = 3;
    }
  }

  private static final class FinalizerSentinel {
    @Override
    protected void finalize() {
      Vm.debug("TC_FINALIZER_RAN");
    }
  }

  private static void checkFile() throws Exception {
    String path = Settings.appPath + "/native-startup-file.bin";
    byte[] expected = "native-startup-file".getBytes();
    File output = new File(path, File.CREATE_EMPTY);
    if (output.writeBytes(expected, 0, expected.length) != expected.length) {
      throw new IllegalStateException("file write length mismatch");
    }
    output.close();

    byte[] actual = new byte[expected.length];
    File input = new File(path, File.READ_WRITE);
    int length = input.readBytes(actual, 0, actual.length);
    input.close();
    if (length != expected.length) {
      throw new IllegalStateException("file read length mismatch: " + length);
    }
    for (int i = 0; i < expected.length; i++) {
      if (actual[i] != expected[i]) {
        throw new IllegalStateException("file read content mismatch at " + i);
      }
    }
    new File(path).delete();
    System.out.println("TC_FILE_CONTROL_PASS");
  }

  private static void checkSqlite() throws Exception {
    String path = Settings.appPath + "/native-startup.sqlite";
    SQLiteConnection database = new SQLiteConnection("jdbc:sqlite:" + path, path);
    Statement statement = database.createStatement();
    statement.executeUpdate("create table if not exists startup_probe (value integer)");
    statement.executeUpdate("delete from startup_probe");
    statement.executeUpdate("insert into startup_probe values (1)");
    statement.close();
    database.close();

    database = new SQLiteConnection("jdbc:sqlite:" + path, path);
    statement = database.createStatement();
    ResultSet result = statement.executeQuery("pragma integrity_check");
    if (!result.next() || !"ok".equals(result.getString(1))) {
      throw new IllegalStateException("SQLite integrity_check did not return ok");
    }
    result.close();
    statement.close();
    database.close();
    System.out.println("TC_SQLITE_CONTROL_PASS integrity_check=ok");
  }

  private static void checkJpeg() throws Exception {
    Image jpeg = new Image(Settings.appPath + "/comparison-control.jpg");
    if (jpeg.getWidth() != 8 || jpeg.getHeight() != 8) {
      throw new IllegalStateException("known-good JPEG dimensions changed");
    }
    Image canvas = new Image(16, 16);
    canvas.getGraphics().drawImage(jpeg, 0, 0);
    System.out.println("TC_JPEG_CONTROL_PASS width=8 height=8");
  }

  private static String path(String name) {
    return Settings.appPath + "/" + name;
  }
}
