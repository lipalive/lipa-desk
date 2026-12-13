"""Keeps this computer from falling asleep by itself until a time (a reminder is due): never asleep when it should speak. Closing
the lid, or choosing Sleep, still puts it to sleep. Nothing to allow and no password, on every system:

  Mac      caffeinate -i (built in); -w: it lets go if lipa desk goes, however it goes
  Windows  SetThreadExecutionState, held by a thread of its own
  Linux    systemd-inhibit; without systemd, nothing (it may sleep, as before)
"""
import os
import shutil
import subprocess
import sys
import threading
import time


class Awake:
    def __init__(self, start=subprocess.Popen, platform: str = sys.platform):
        self.start, self.platform = start, platform  # The tests give their own
        self.proc = None
        self.release: "threading.Event | None" = None

    def until(self, at: float) -> None:
        """Awake until at (seconds since the epoch); 0, or a time gone: it may sleep again."""
        self.stop()
        seconds = int(at - time.time())
        if seconds <= 0:
            return
        if self.platform == "darwin":
            self.proc = self.start(["caffeinate", "-i", "-t", str(seconds), "-w", str(os.getpid())])
        elif self.platform == "win32":
            self.release = threading.Event()
            threading.Thread(target=self.hold, args=(seconds, self.release), daemon=True).start()
        elif shutil.which("systemd-inhibit"):
            self.proc = self.start(["systemd-inhibit", "--what=idle:sleep", "--who=lipa desk", "--why=A reminder is due",
                                    "sleep", str(seconds)])
        print(f"lipa-speech: kept awake for {seconds // 60} min (a reminder is due)", flush=True)

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        self.proc = None
        if self.release:
            self.release.set()
            self.release = None

    @staticmethod
    def hold(seconds: int, release: threading.Event) -> None:
        """Windows: awake while this thread says so (ES_CONTINUOUS | ES_SYSTEM_REQUIRED), until the time or let go."""
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.SetThreadExecutionState(0x80000000 | 0x00000001)
        release.wait(seconds)
        kernel.SetThreadExecutionState(0x80000000)
