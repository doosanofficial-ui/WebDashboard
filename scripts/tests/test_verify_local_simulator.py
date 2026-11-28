import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_local_simulator as guard


class LocalSimulatorGuardTests(unittest.TestCase):
    DEVICE = {"state": "Booted", "name": "Telemetry iPhone 17", "udid": "11111111-2222-3333-4444-555555555555"}
    RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-0"

    def invoke(self, devices, pids, *, expected=None, pgrep_code=0):
        calls = []

        def run(command, **options):
            calls.append(command)
            self.assertGreater(options["timeout"], 0)
            if command == ["xcrun", "simctl", "list", "devices", "booted", "-j"]:
                return subprocess.CompletedProcess(command, 0, json.dumps(devices), "")
            if command == ["pgrep", "-x", "launchd_sim"]:
                return subprocess.CompletedProcess(command, pgrep_code, pids, "")
            self.fail(f"Unexpected command: {command}")

        args = ["--expected-udid", expected] if expected is not None else []
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = guard.main(args, run=run)
        return code, json.loads(output.getvalue()), calls

    def test_admits_the_existing_device_without_mutating_it(self):
        state = {"devices": {self.RUNTIME: [self.DEVICE]}}
        code, result, calls = self.invoke(state, "123\n", expected=self.DEVICE["udid"])
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["simulator"]["udid"], self.DEVICE["udid"])
        self.assertEqual(result["runtimeProcessCount"], 1)
        self.assertEqual(len(calls), 2)

    def test_refuses_a_different_device_or_runtime_count(self):
        state = {"devices": {self.RUNTIME: [self.DEVICE]}}
        for pids, expected, pgrep_code in [("1\n2\n", None, 0), ("", None, 1),
                                          ("123\n", "other-device", 0)]:
            with self.subTest(pids=pids, expected=expected):
                code, result, _ = self.invoke(state, pids, expected=expected, pgrep_code=pgrep_code)
                self.assertNotEqual(code, 0)
                self.assertEqual(result["status"], "BLOCKED")
                self.assertNotIn("simulator", result)

    def test_refuses_missing_or_ambiguous_booted_devices(self):
        second = dict(self.DEVICE, udid="22222222-2222-3333-4444-555555555555")
        for devices in [{}, {"devices": []}, {"devices": {}},
                        {"devices": {self.RUNTIME: [self.DEVICE, second]}}]:
            with self.subTest(devices=devices):
                code, result, _ = self.invoke(devices, "123\n")
                self.assertNotEqual(code, 0)
                self.assertEqual(result["status"], "BLOCKED")

    def test_refuses_a_failed_or_malformed_process_observation(self):
        state = {"devices": {self.RUNTIME: [self.DEVICE]}}
        for pids, status in [("not a pid\n", 0), ("123\n", 2), ("123\n", 1)]:
            with self.subTest(status=status):
                code, result, _ = self.invoke(state, pids, pgrep_code=status)
                self.assertNotEqual(code, 0)
                self.assertEqual(result["status"], "BLOCKED")

    def test_blocks_on_observation_timeout_without_retrying(self):
        calls = []

        def run(command, **options):
            calls.append(command)
            raise subprocess.TimeoutExpired(command, options["timeout"])

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = guard.main([], run=run)
        self.assertNotEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["status"], "BLOCKED")
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
