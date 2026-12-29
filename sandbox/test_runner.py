"""A program must not start when it cannot be cut off from the network or from root. Runs on Linux and macOS alike."""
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


class Isolation(unittest.TestCase):
    def setUp(self):
        self.job_dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.job_dir)
        self.job = "test_" + uuid.uuid4().hex
        self.addCleanup(shutil.rmtree, "/tmp/rippope_work_" + self.job, True)
        self.mark = self.job_dir / "started"

    def run_job(self, kind="judge", **patches):
        """Runs a program that leaves a mark, and gives the events of the runner."""
        manifest = {
            "jobId": self.job, "kind": kind, "lang": "python", "source": f"open({str(self.mark)!r}, 'w')\nprint('hi')\n",
            "inputs": [""], "timeLimitMs": 5000, "memoryLimitMb": 0, "maxStdoutBytes": 65536, "maxTraceBytes": 65536,
        }
        (self.job_dir / "job.json").write_text(json.dumps(manifest))
        # Nothing here may really change who runs the test or which network it has.
        steps = {"block_network": mock.Mock(), **patches}
        with (
            mock.patch.object(runner.sys, "argv", ["runner.py", str(self.job_dir)]),
            mock.patch.object(runner.sys, "platform", "linux"),
            mock.patch.dict(os.environ, {"RIPPOPE_DEBUG_DIR": str(ROOT / "resources" / "debug")}),
            mock.patch.multiple(runner, **steps),
        ):
            runner.main()
        return [json.loads(line) for line in (self.job_dir / "events.ndjson").read_text().splitlines()]

    def assert_refused(self, events):
        self.assertEqual(events[-1]["kind"], "trouble")
        self.assertNotIn("ran", [e["kind"] for e in events])
        self.assertFalse(self.mark.exists(), "the program was started")

    def test_runs_when_sealed_off(self):
        events = self.run_job()
        self.assertEqual([e["kind"] for e in events], ["built", "ran", "done"])
        self.assertEqual(events[1]["exitCode"], 0, events[1]["stderr"])
        self.assertTrue(self.mark.exists())

    def test_refuses_with_the_network_on(self):
        # As the C library does it: no exception, only -1.
        libc = types.SimpleNamespace(unshare=lambda flags: -1)
        for kind in ("judge", "trace"):
            with self.subTest(kind), mock.patch.object(runner.ctypes, "CDLL", lambda name: libc):
                self.assert_refused(self.run_job(kind, block_network=runner.block_network))
                (self.job_dir / "events.ndjson").unlink()

    def test_refuses_as_root(self):
        nobody = types.SimpleNamespace(pw_uid=65534, pw_gid=65534)
        with (
            mock.patch.object(runner.os, "geteuid", lambda: 0),
            mock.patch.object(runner.pwd, "getpwnam", lambda name: nobody),
        ):
            for broken in ("setgroups", "setgid", "setuid"):
                steps = {name: mock.Mock() for name in ("setgroups", "setgid", "setuid")}
                steps[broken].side_effect = PermissionError(broken)
                with self.subTest(broken), mock.patch.multiple(runner.os, **steps):
                    self.assert_refused(self.run_job())
                    (self.job_dir / "events.ndjson").unlink()

    def test_gives_up_every_group_of_root(self):
        calls = []
        record = {name: lambda *a, name=name: calls.append((name, *a)) for name in ("setsid", "setgroups", "setgid", "setuid")}
        with (
            mock.patch.object(runner.os, "geteuid", lambda: 0),
            mock.patch.object(runner.pwd, "getpwnam", lambda name: types.SimpleNamespace(pw_uid=7, pw_gid=8)),
            mock.patch.object(runner.resource, "setrlimit"),
            mock.patch.object(runner, "block_network", lambda: calls.append(("block_network",))),
            mock.patch.object(runner.sys, "platform", "linux"),
            mock.patch.multiple(runner.os, **record),
        ):
            runner.drop_privs(0, 0)()
        self.assertEqual(calls, [("setsid",), ("block_network",), ("setgroups", []), ("setgid", 8), ("setuid", 7)])


if __name__ == "__main__":
    unittest.main(warnings="ignore")  # the runner waits for its programs itself, which subprocess warns about
