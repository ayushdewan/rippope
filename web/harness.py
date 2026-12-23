"""What `python-worker.js` calls: `check`, `run` and `trace`. Each answers in JSON."""
import io
import json
import linecache
import os
import sys
import threading
import traceback
import types

NAME = "solution.py"


class Done(BaseException):
    """The tracer has seen enough."""


def run_here(thread):
    # There are no threads here. Solutions only start one to get a larger stack, and wait for it.
    thread.run()


threading.Thread.start = run_here
threading.Thread.join = lambda thread, timeout=None: None
threading.stack_size = lambda size=0: 0


class Streams:
    """Standard streams in memory for as long as a program runs."""

    def __init__(self, text):
        self.new = [io.TextIOWrapper(io.BytesIO(b), encoding="utf-8", errors="replace") for b in (text.encode(), b"", b"")]

    def __enter__(self):
        self.old = sys.stdin, sys.stdout, sys.stderr
        sys.stdin, sys.stdout, sys.stderr = self.new
        self.limit = sys.getrecursionlimit()
        self.modules = set(sys.modules)
        self.main = sys.modules["__main__"]
        return self

    def __exit__(self, *_):
        sys.settrace(None)
        threading.settrace(None)
        sys.stdin, sys.stdout, sys.stderr = self.old
        sys.setrecursionlimit(self.limit)
        sys.modules["__main__"] = self.main

    def text(self, i):
        try:
            self.new[i].flush()
            return self.new[i].buffer.getvalue().decode("utf-8", "replace")
        except ValueError:
            return ""


def answer(**fields):
    return json.dumps(fields)


def load(source):
    # Python quotes lines of the program from its file when something is wrong with them.
    with open(NAME, "w", encoding="utf-8") as f:
        f.write(source)
    linecache.clearcache()
    return compile(source, NAME, "exec")


def check(source, _=""):
    try:
        load(source)
    except (SyntaxError, ValueError) as e:
        return answer(log="".join(traceback.format_exception_only(e)))
    return answer(log="")


def run(source, text):
    code = 0
    with Streams(text) as streams:
        module = types.ModuleType("__main__")
        sys.modules["__main__"] = module
        sys.argv = [NAME]
        try:
            exec(load(source), module.__dict__)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
            if code == 1 and not isinstance(e.code, int):
                print(e.code, file=streams.new[2])
        except BaseException as e:
            code = 1
            # Without this function's own line.
            e.__traceback__ = e.__traceback__.tb_next
            traceback.print_exception(e, file=streams.new[2])
        return answer(stdout=streams.text(1), stderr=streams.text(2), exit_code=code)


def trace(source, text):
    load(source)
    with open("trace_py.py", encoding="utf-8") as f:
        tracer = compile(f.read(), "trace_py.py", "exec")

    def leave(_):
        sys.settrace(None)
        raise Done

    seek, leave_really = os.lseek, os._exit
    with Streams(text) as streams:
        # The tracer asks how much has been printed, and ends the process when it is done.
        os.lseek = lambda fd, at, how: streams.new[1].buffer.tell()
        os._exit = leave
        try:
            exec(tracer, {"__name__": "tracer"})
        except Done:
            pass
        finally:
            os.lseek, os._exit = seek, leave_really
        output = streams.text(1)
    with open("trace.txt", encoding="utf-8") as f:
        lines = f.read().split("\n")
    # Leaving passes through the program, which can look like one more crash.
    end = next((i for i, line in enumerate(lines) if line.startswith("E\t")), len(lines))
    return answer(raw="\n".join(lines[: end + 1]), output=output)
