"""What keeps a program apart from the network, from root and from the test before it. Runs on Linux and macOS alike, so
the steps that take a real root are only checked for being asked for, and for stopping the run when they fail."""
import json
import os
import pathlib
import shutil
import tempfile
import types
import unittest
import uuid
from unittest import mock

import runner

ROOT = pathlib.Path(__file__).resolve().parent.parent
STEPS_FROM_ROOT = ("setgroups", "setgid", "setuid")


def as_root(uid=65534, gid=65534):
    """Has the runner believe that it is root, and that nobody is `uid`."""
    return (
        mock.patch.object(runner.os, "geteuid", lambda: 0),
        mock.patch.object(runner.pwd, "getpwnam", lambda name: types.SimpleNamespace(pw_uid=uid, pw_gid=gid)),
    )


class RunnerCase(unittest.TestCase):
    def setUp(self):
        # kill(-1) would end everything that whoever runs the tests has open. It is guarded, but never rely on that here.
        self.kill = self.patch(mock.patch.object(runner.os, "kill"))
        self.job_dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.job_dir)
        self.job = "test_" + uuid.uuid4().hex
        self.addCleanup(shutil.rmtree, "/tmp/rippope_work_" + self.job, True)
        self.mark = self.job_dir / "started"

    def patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def run_job(self, kind="judge", source=None, inputs=("",), **patches):
        """Runs a program, one that leaves a mark if none is given, and gives the events of the runner."""
        manifest = {
            "jobId": self.job, "kind": kind, "lang": "python", "source": source or f"open({str(self.mark)!r}, 'w')\n",
            "inputs": inputs, "timeLimitMs": 5000, "testBudgetMs": 60_000, "memoryLimitMb": 0, "maxStdoutBytes": 65536, "maxTraceBytes": 65536,
        }
        (self.job_dir / "job.json").write_text(json.dumps(manifest))
        (self.job_dir / "events.ndjson").unlink(missing_ok=True)
        steps = {"seal_off": mock.Mock(), "libc_call": mock.Mock(), **patches}
        with (
            mock.patch.object(runner.sys, "argv", ["runner.py", str(self.job_dir)]),
            mock.patch.object(runner.sys, "platform", "linux"),
            mock.patch.dict(os.environ, {"RIPPOPE_DEBUG_DIR": str(ROOT / "resources" / "debug")}),
            mock.patch.multiple(runner, **steps),
        ):
            runner.main()
        return [json.loads(line) for line in (self.job_dir / "events.ndjson").read_text().splitlines()]

    def printed(self, events):
        return [pathlib.Path(e["stdoutPath"]).read_text() for e in events if e["kind"] == "ran"]


class Isolation(RunnerCase):
    def assert_refused(self, events):
        # Not even a compiler has run, there would be a "built" otherwise.
        self.assertEqual([e["kind"] for e in events], ["trouble"])
        self.assertFalse(self.mark.exists(), "the program was started")

    def test_runs_when_sealed_off(self):
        events = self.run_job()
        self.assertEqual([e["kind"] for e in events], ["built", "ran", "done"])
        self.assertEqual(events[1]["exitCode"], 0, events[1]["stderr"])
        self.assertTrue(self.mark.exists())

    def test_refuses_when_not_sealed_off(self):
        # As the C library does it: no exception, only -1.
        for broken in ("unshare", runner.PR_SET_NO_NEW_PRIVS):
            libc = types.SimpleNamespace(
                unshare=lambda flags: -1 if broken == "unshare" else 0,
                prctl=lambda what, *rest: -1 if what.value == broken else 0,
            )
            for kind in ("judge", "trace"):
                with self.subTest(f"{broken}, {kind}"), mock.patch.object(runner.ctypes, "CDLL", lambda name: libc):
                    self.assert_refused(self.run_job(kind, seal_off=runner.seal_off, libc_call=runner.libc_call))

    def test_refuses_as_root(self):
        euid, nobody = as_root()
        with euid, nobody:
            for broken in STEPS_FROM_ROOT:
                steps = {name: mock.Mock() for name in STEPS_FROM_ROOT}
                steps[broken].side_effect = PermissionError(broken)
                with self.subTest(broken), mock.patch.multiple(runner.os, **steps):
                    self.assert_refused(self.run_job(end_leftovers=mock.Mock()))

    def test_refuses_when_leftovers_stay(self):
        self.assert_refused(self.run_job(end_leftovers=mock.Mock(side_effect=runner.NotIsolated)))

    def test_leaves_root_in_order(self):
        calls, limits = [], []
        record = {name: lambda *a, name=name: calls.append((name, *a)) for name in ("setsid", *STEPS_FROM_ROOT)}
        euid, nobody = as_root(7, 8)
        with (
            euid, nobody,
            mock.patch.object(runner.resource, "setrlimit", lambda what, most: limits.append((what, most[0]))),
            mock.patch.object(runner, "seal_off", lambda: calls.append(("seal_off",))),
            mock.patch.object(runner.sys, "platform", "linux"),
            mock.patch.multiple(runner.os, **record),
        ):
            runner.drop_privs(1, 2, 3)()
        self.assertEqual(calls, [("setsid",), ("seal_off",), ("setgroups", []), ("setgid", 8), ("setuid", 7)])
        self.assertIn((runner.resource.RLIMIT_NPROC, 3), limits)

    def test_kills_only_as_nobody(self):
        user = types.SimpleNamespace(pw_uid=7, pw_gid=8)
        with mock.patch.multiple(runner.os, **{name: mock.Mock() for name in STEPS_FROM_ROOT}):
            for uids in ((0, 0, 0), (501, 501, 501), (7, 7, 0)):
                with mock.patch.object(runner.os, "getresuid", lambda: uids, create=True):
                    self.assertRaises(runner.NotIsolated, runner.kill_all_of, user)
            self.kill.assert_not_called()
            with mock.patch.object(runner.os, "getresuid", lambda: (7, 7, 7), create=True):
                runner.kill_all_of(user)
            self.kill.assert_called_once_with(-1, runner.signal.SIGKILL)

    def test_every_test_starts_clean(self):
        source = "import os\nprint(os.listdir())\nopen('note.txt', 'w').write('from the test before')\n"
        end = mock.Mock()
        self.assertEqual(self.printed(self.run_job(source=source, inputs=["", ""], end_leftovers=end)), ["[]\n", "[]\n"])
        self.assertEqual(end.call_count, 3, "after the compiler and after each test")

    def test_clears_the_shared_folders(self):
        shared, kept = self.job_dir / "shared", self.job_dir / "kept"
        (shared / "deep" / "er").mkdir(parents=True)
        kept.mkdir()
        for path in (shared / "note", shared / "deep" / "er" / "note", kept / "note"):
            path.write_text("x")
        (shared / "link").symlink_to(kept)
        euid, nobody = as_root(os.getuid(), os.getgid())
        with euid, nobody, mock.patch.object(runner, "SHARED_DIRS", (str(shared), "/not/there")):
            runner.fresh_dir(str(self.job_dir))
        self.assertEqual(os.listdir(shared), [])
        self.assertEqual(os.listdir(kept), ["note"], "went through a link")

    def test_debugger_does_not_follow_a_link(self):
        secret = self.job_dir / "secret"
        secret.write_text("S\t1\t1\t0\tnot for the program\t\t1\n")
        for swap in (f"os.symlink({str(secret)!r}, 'trace.txt')", "os.mkfifo('trace.txt')", "os.mkdir('trace.txt')"):
            with self.subTest(swap):
                events = self.run_job("trace", f"import os\nos.remove('trace.txt')\n{swap}\n")
                self.assertEqual([e["kind"] for e in events], ["traced", "done"])
                self.assertIsNone(events[0]["tracePath"])

    def test_debugger_takes_only_what_the_program_owns(self):
        (self.job_dir / "file").write_text("x")  # as a hard link to a file of root would be
        euid, nobody = as_root(os.getuid() + 1)
        with euid, nobody:
            self.assertIsNone(runner.open_written(str(self.job_dir / "file")))

    def test_debugger_still_records(self):
        event = self.run_job("trace", "a = 1\nprint(a)\n")[0]
        self.assertEqual(event["trouble"], "")
        self.assertIn("\ta\tint\t1", pathlib.Path(event["tracePath"]).read_text())
        self.assertEqual(pathlib.Path(event["outputPath"]).read_text(), "1\n")


class Budget(RunnerCase):
    """What all tests of a run may take together. No program is run here: each test takes as long as its input says, in ms."""

    def run_tests(self, *takes):
        self.limits = []

        def run_limited(cmd, in_path, out_path, err_path, work_dir, limit_sec, mem_mb, fsize_bytes):
            self.limits.append(round(limit_sec, 3))
            for path in (out_path, err_path):
                pathlib.Path(path).touch()
            needs = int(pathlib.Path(in_path).read_text())
            allowed = round(limit_sec * 1000)
            return 0, needs > allowed, min(needs, allowed), 1, 1

        events = self.run_job(inputs=[str(ms) for ms in takes], run_limited=run_limited)
        self.assertEqual((events[0]["kind"], events[-1]["kind"]), ("built", "done"))
        return [(e["caseIndex"], e["timedOut"], e["overBudget"], e["elapsedMs"]) for e in events if e["kind"] == "ran"]

    def test_leaves_a_run_within_its_budget_alone(self):
        ran = self.run_tests(*[5000] * 12)
        self.assertEqual(ran, [(k, False, False, 5000) for k in range(12)])

    def test_a_test_over_its_own_limit_is_just_too_slow(self):
        self.assertEqual(self.run_tests(9000, 10), [(0, True, False, 5000), (1, False, False, 10)])

    def test_cuts_the_test_that_uses_up_the_budget_and_runs_no_more(self):
        ran = self.run_tests(*[4900] * 14)
        self.assertEqual(ran[:12], [(k, False, False, 4900) for k in range(12)])
        self.assertEqual(ran[12:], [(12, True, True, 1200), (13, True, True, 0)])
        self.assertEqual(self.limits, [5.0] * 12 + [1.2])


if __name__ == "__main__":
    unittest.main(warnings="ignore")  # the runner waits for its programs itself, which subprocess warns about
