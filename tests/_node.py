"""The one way a test of this suite runs a script in `node`.

How long `node` takes to start is the business of the machine: on a fresh Windows runner the first launch of a job has
taken up to 20.5 s (measured), and a limit counted from the launch holds that start too. So the script says that it has
started, that line is waited for apart, and the limit of the script is counted from it. A `node` that never starts is
ended after `START_S`, the time after which this suite calls a test hung (`faulthandler_timeout`).
"""
from __future__ import annotations

import shutil
import subprocess
import threading

_STARTED = "node-started"
_PROLOGUE = "process.stdout.write('%s\\n');\n" % _STARTED

#: The seconds a script has from its first line.
SCRIPT_S = 30
#: The seconds `node` has to run that first line.
START_S = 300


def _text(written: bytes) -> str:
    return written.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")


def run_node(script, *, check=False, script_s=SCRIPT_S, start_s=START_S, command=None):
    """Run `script` and return what `subprocess.run` returns: the exit code and the two outputs as text.

    `subprocess.TimeoutExpired` says that the script did not finish; a `node` that did not start is an `AssertionError`.
    """
    command = list(command or (shutil.which("node") or "node", "-"))
    # unbuffered: reading the first line must not take what the rest of the output is read from
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    never_started = threading.Event()

    def end():
        never_started.set()
        process.kill()

    watch = threading.Timer(start_s, end)
    try:
        watch.start()
        try:
            process.stdin.write((_PROLOGUE + script).encode("utf-8"))
            process.stdin.close()
        except OSError:
            pass  # it ended before it read the script: the missing first line says so below
        process.stdin = None
        first = process.stdout.readline()
        watch.cancel()
        if never_started.is_set():
            raise AssertionError("node did not start in %s s" % start_s)
        started = first.strip() == _STARTED.encode()
        try:
            out, err = process.communicate(timeout=script_s)
        except subprocess.TimeoutExpired:
            process.kill()
            out, err = process.communicate()
            raise subprocess.TimeoutExpired(command, script_s, _text(out), _text(err)) from None
        done = subprocess.CompletedProcess(command, process.returncode, _text(out if started else first + out), _text(err))
        if not started and done.returncode == 0:
            raise AssertionError("node ended without running the script: %s" % done.stderr)
        if check:
            done.check_returncode()
        return done
    finally:
        watch.cancel()
        if process.poll() is None:
            process.kill()
            process.wait()
