"""Execute the real runner selection/timeout handoff with every native call stubbed."""
import ast
from contextlib import ExitStack, nullcontext, redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_offline_replay as runner
import verify_ios_lifecycle as lifecycle
from test_native_ui_scheduling import job_block, job_setting


def workflow_timeout(block, group):
    value = job_setting(block, "timeout-minutes").split("#", 1)[0].strip()
    if value.isdecimal():
        return int(value)
    if not (value.startswith("${{") and value.endswith("}}")):
        raise ValueError("Unsupported workflow timeout")
    expression = value[3:-2].replace("matrix.group", "group").replace("&&", " and ").replace("||", " or ").strip()
    tree = ast.parse(expression, mode="eval")
    allowed = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.Compare, ast.Eq,
               ast.Name, ast.Load, ast.Constant)
    if any(not isinstance(node, allowed) for node in ast.walk(tree)):
        raise ValueError("Unsupported workflow timeout expression")
    return eval(compile(tree, "<workflow-timeout>", "eval"), {"__builtins__": {}}, {"group": group})


class LayoutRunnerBudgetTests(unittest.TestCase):
    layout_tests = [
        "TelemetryUITests/DashboardEditingUITests/testSelectedCardKeepsConfigurationAvailableOnDemand",
        "TelemetryUITests/DashboardEditingUITests/testMoveReleaseUndoRedoAndReentryPreserveNeighbor",
        "TelemetryUITests/DashboardEditingUITests/testResizeReleaseUndoPreserveNeighbor",
        "TelemetryUITests/DashboardEditingUITests/testOverlappingResizeKeepsSelectedHandleUsableForNextResize",
        "TelemetryUITests/DashboardEditingUITests/testLandscapeMoveUsesCurrentMeasuredGeometry",
        "TelemetryUITests/UIClarityUITests/testSyntheticDemoNeverClaimsLiveVehicleAcquisition",
        "TelemetryUITests/UIClarityUITests/testReplayUnknownFreshnessDoesNotBecomeProvenStale",
        "TelemetryUITests/UIClarityUITests/testSelectedSOCProfileIsVisibleBeforeGenericUnavailableSignals",
        "TelemetryUITests/UIClarityUITests/testRecordedTimeAccessibilityAtLargeTextAndLandscape",
        "TelemetryUITests/UIClarityUITests/testSingleInstantRecordingExplainsUnavailableTimeNavigation",
        "TelemetryUITests/TelemetryUITests/testMeasurementExportControlIsVisible",
        "TelemetryUITests/TelemetryUITests/testMeasurementCSVExportControlIsVisible",
        "TelemetryUITests/SmallViewportUIRegression/testSmallViewportLiveAndEditorReachability",
        "TelemetryUITests/SmallViewportStatusUIRegression/testStatusAndEditingHelpRemainAccessibleAtMaximumText",
        "TelemetryUITests/UIClarityUITests/testDisconnectedCockpitOffersSetupAndSyntheticDemo",
        "TelemetryUITests/UIClarityUITests/testSyntheticCockpitTrendsContinueAcrossViewSwitch",
    ]

    numeric_tests = [layout_tests[0], layout_tests[12]]
    layout_tests = [test for test in layout_tests if test not in (
        "TelemetryUITests/DashboardEditingUITests/testSelectedCardKeepsConfigurationAvailableOnDemand",
        "TelemetryUITests/SmallViewportUIRegression/testSmallViewportLiveAndEditorReachability")]

    def run_selection(self, selection, container_error=None, build_ready_after=None,
                      successful=False, measure_full_budget=False, summary_count=None):
        calls = []
        container_calls = []
        sequential_budgets, build_failures = [], []
        group = selection[selection.index("--group") + 1] if "--group" in selection else None
        summary_count = summary_count if summary_count is not None else (
            len(runner.TEST_GROUPS[group]) if group is not None else 2)
        primary = container_error or subprocess.CalledProcessError(65, ["xcodebuild", "synthetic-ui-test"])
        with tempfile.TemporaryDirectory() as directory, ExitStack() as stack:
            root = Path(directory)
            results = root / "results"
            device = "11111111-1111-4111-8111-111111111111"

            def output(command, timeout=60):
                sequential_budgets.append(timeout)
                if command == ["xcodebuild", "-version"]:
                    return "Xcode 27.0\nBuild version 27A266a\n"
                if "--show-sdk-version" in command:
                    return "27.0\n"
                if command == ["xcode-select", "-p"]:
                    return "/Applications/Xcode_27.0.app/Contents/Developer\n"
                if command[1:4] == ["simctl", "list", "runtimes"]:
                    return json.dumps({"runtimes": [{"identifier": "ios27", "version": "27.0"}]})
                if command[1:3] == ["simctl", "create"]:
                    return device
                if command[1:3] == ["simctl", "get_app_container"]:
                    return str(root / "Containers/Data/Application/synthetic")
                if command[1:5] == ["xcresulttool", "get", "test-results", "summary"]:
                    return json.dumps({"totalTestCount": summary_count, "passedTests": summary_count,
                                       "failedTests": 0, "skippedTests": 0})
                return ""

            def phase(command, log, receipt, timeout, **kwargs):
                calls.append((command, log.name, timeout))
                sequential_budgets.append(timeout)
                if command[1:5] == ['xcresulttool', 'get', 'test-results', 'summary']:
                    log.write_text(json.dumps({'totalTestCount': summary_count, 'passedTests': summary_count,
                                               'failedTests': 0, 'skippedTests': 0}))
                    return {'launched': True, 'exitCode': 0, 'timedOut': False,
                            'groupExistsAfterCleanup': False}
                if log.name == "build.log" and build_ready_after is not None and build_ready_after > timeout:
                    error = subprocess.TimeoutExpired(command, timeout, output=b"late build progress")
                    build_failures.append(error)
                    raise error
                if log.name == "test.log" and not successful:
                    raise primary
                return {}

            def container_output(command, results, phase, timeout):
                container_calls.append((command, phase, timeout))
                if container_error is not None:
                    raise container_error
                sequential_budgets.append(timeout)
                return str(root / "Containers/Data/Application/synthetic")

            stack.enter_context(patch.object(sys, "argv", ["verify_offline_replay.py", *selection,
                "--seed-artifact", directory, "--seed-manifest-sha256", "0" * 64,
                "--result-directory", str(results)]))
            boundaries = {}
            for name in ("run_artifact", "stage_sources", "prepare_simulator", "install_fixture",
                         "observe_first_failure", "collect_failed_test_results", "capture_simulator_bootstrap_failure"):
                if measure_full_budget and name == "prepare_simulator":
                    continue
                boundaries[name] = stack.enter_context(patch.object(runner, name))
            def stage_synthetic_sources(source, staged):
                app = staged / "App"
                app.mkdir(parents=True, exist_ok=True)
                (app / "AppHelpView.swift").write_bytes(
                    (source / "mobile-ios/App/AppHelpView.swift").read_bytes())
            if "stage_sources" in boundaries:
                boundaries["stage_sources"].side_effect = stage_synthetic_sources
            boundaries['run_artifact'].side_effect = lambda seed, *args: sequential_budgets.append(seed['remainingSeconds'])
            observer = stack.enter_context(patch.object(runner, "OwnedSimulatorBootLog"))
            observer.return_value.finalize.return_value = {"collectorCleaned": True}
            if not measure_full_budget:
                stack.enter_context(patch.object(runner, "cleanup_simulator", return_value=True))
                stack.enter_context(patch.object(runner, "record_toolchain", return_value={}))
            stack.enter_context(patch.object(runner, "private_artifact", return_value={"manifest": {}, "remainingSeconds": 240}))
            stack.enter_context(patch.object(runner, "current_commit", return_value="synthetic"))
            stack.enter_context(patch.object(runner, "select_ui_destination", return_value=("ios27", "iphone")))
            stack.enter_context(patch.object(runner, "output", side_effect=output))
            if measure_full_budget:
                stack.enter_context(patch.object(lifecycle, "output", side_effect=output))
            stack.enter_context(patch.object(runner.failure_observation, "simctl_output",
                side_effect=container_output))
            stack.enter_context(patch.object(runner, "run_owned_phase", side_effect=phase))
            stack.enter_context(patch.object(runner.export_fixture, "instrument_export_sources", return_value={}))
            stack.enter_context(patch.object(runner.export_audit, "install_marker"))
            stack.enter_context(patch.object(runner.export_audit, "RunnerHeartbeat", side_effect=lambda *args: nullcontext()))
            stack.enter_context(patch.object(runner.help_sources, "begin_capture", return_value={}))
            stack.enter_context(patch.object(runner.help_provenance, "prepare_run", return_value={
                "productsBefore": {"application": {"path": "Synthetic.app"}},
                "xctestrun": "Synthetic.xctestrun", "simulatorUUID": device}))
            stack.enter_context(patch.object(runner.help_sources, "finish_capture",
                return_value={"sourceStableDuringRun": True}))
            stack.enter_context(patch.object(runner.help_provenance, "finish_run", return_value={}))
            # Product bytes are an external fixture; keep the actual test command builder.
            stack.enter_context(patch.object(runner.help_provenance, "_unchanged_products"))
            expected_failure = self.assertRaises((type(primary), subprocess.TimeoutExpired)) if not successful else nullcontext()
            with redirect_stdout(io.StringIO()), expected_failure as caught:
                runner.main()
            if not successful:
                self.assertIs(caught.exception, build_failures[0] if build_failures else primary,
                              "Extra budget must preserve the original failure object")
            selection_file = results / "selection.json"
            selected = json.loads(selection_file.read_text()) if selection_file.exists() else None
            fixture = boundaries["install_fixture"]
            details = {"containerCalls": container_calls, "fixtureCalls": fixture.call_count,
                "fixtureDestination": str(fixture.call_args.args[1]) if fixture.call_args else None,
                "expectedFixtureDestination": str(root / "Containers/Data/Application/synthetic/Library/Application Support/Telemetry"),
                "sequentialBudgets": sequential_budgets, "buildFailures": build_failures,
                "summaryCount": summary_count}
        ui = next((call for call in calls if call[1] == "test.log"), None)
        self.assertEqual(next(call[2] for call in calls if call[1] == "build.log"),
                         900 if selection == ["--se-viewport"] else 600)
        return ui, selected, details

    def test_se_build_can_finish_at_virtual750_without_changing_ui_budget(self):
        ui, selected, details = self.run_selection(["--se-viewport"], build_ready_after=750)
        self.assertEqual(details['buildFailures'], [])
        self.assertEqual(ui[2], 1200)
        self.assertEqual(selected['tests'], runner.SE_VIEWPORT_TESTS)

    def test_se_build_past900_preserves_timeout_without_install_or_ui(self):
        ui, _, details = self.run_selection(["--se-viewport"], build_ready_after=901)
        self.assertIsNone(ui)
        self.assertEqual(details['containerCalls'], [])
        self.assertEqual(details['fixtureCalls'], 0)
        self.assertEqual(details['buildFailures'][0].timeout, 900)
        self.assertEqual(details['buildFailures'][0].output, b'late build progress')

    def test_se_job_covers_real_sequential_handoffs_and_explicit_reserves(self):
        _, _, details = self.run_selection(["--se-viewport"], successful=True, measure_full_budget=True)
        # Actual runner calls:4 toolchain,Seed,catalog/create,boot/bootstatus,
        # XcodeGen,build/install/container,UI,summary/attachments,shutdown/delete.
        self.assertEqual(details['sequentialBudgets'],
                         [60, 60, 60, 60, 240, 60, 60, 60, 600, 120, 900, 600, 180, 1200, 60, 120, 60, 60])
        self.assertEqual(sum(details['sequentialBudgets']), 4560)
        reserves = {'workflowToolchain': 240, 'nativeContracts': 600, 'preparation': 180,
                    'upload': 180, 'observationAndProcessCleanup': 240}
        workflow = Path(__file__).resolve().parents[2] / '.github/workflows/native-reliability.yml'
        minutes = workflow_timeout(job_block(workflow.read_text(), 'native-se-viewport'), 'se')
        self.assertGreaterEqual(minutes * 60, sum(details['sequentialBudgets']) + sum(reserves.values()))

    def test_non_se_group_handoffs_fit_each_workflow_allocation(self):
        actual_seconds = {}
        for group, tests in runner.TEST_GROUPS.items():
            with self.subTest(group=group):
                ui, selected, details = self.run_selection(["--group", group], successful=True,
                    measure_full_budget=True, summary_count=len(tests))
                ui_timeout = 1800 if group in {"layout", "layout-numeric"} else 1200
                expected_handoffs = [60, 60, 60, 60, 240, 60, 60, 60, 600, 120,
                                     600, 600, 180, ui_timeout, 60, 120]
                if group == "replay":
                    expected_handoffs.append(5)
                expected_handoffs.extend([60, 60])
                self.assertEqual(details["sequentialBudgets"], expected_handoffs)
                self.assertEqual(details["summaryCount"], len(tests))
                self.assertEqual(selected, {"group": group, "tests": tests})
                selectors = [item for item in ui[0] if item.startswith("-only-testing:")]
                self.assertEqual(selectors, ["-only-testing:" + test for test in tests])
                actual_seconds[group] = sum(details["sequentialBudgets"])

        root = Path(__file__).resolve().parents[2]
        reliability = job_block((root / ".github/workflows/native-reliability.yml").read_text(),
                                "native-replay-ui")
        selected = job_block((root / ".github/workflows/native-selected-ui.yml").read_text(),
                             "selected-ui")
        for group, seconds in actual_seconds.items():
            reliability_minutes = workflow_timeout(reliability, group)
            reliability_reserve = 840 + 60  # Common job work plus this workflow's partition test.
            self.assertGreaterEqual(reliability_minutes * 60, seconds + reliability_reserve)
            reliability_ceiling = {"replay": 87, "layout": 96, "layout-numeric": 96}.get(group, 86)
            self.assertEqual(reliability_minutes, reliability_ceiling)
            if group in {"replay-route", "layout", "layout-numeric", "help", "help-max-en", "help-max-ko"}:
                selected_minutes = workflow_timeout(selected, group)
                self.assertGreaterEqual(selected_minutes * 60, seconds + 840)
                self.assertEqual(selected_minutes, 95 if group in {"layout", "layout-numeric"} else 85)

    def test_actual_layout_command_gets_1800_seconds_and_other_selections_keep_1200(self):
        cases = [(["--group", "layout"], 1800, 14), (["--group", "layout-numeric"], 1800, 2)]
        cases += [(["--group", group], 1200, count) for group, count in
                  [("replay", 10), ("replay-route", 1), ("help", 4), ("help-max-en", 1), ("help-max-ko", 1)]]
        cases += [([], 1200, 8), (["--se-viewport"], 1200, 2)]
        cases += [(["--only-test", name], 1200, count) for name, count in
                  [("background-export-lifecycle", 1), ("active-slider-drag", 1), ("ui-clarity", 1),
                   ("single-instant", 1), ("large-text", 1), ("recorded-history", 1),
                   ("recorded-route", 1), ("native-save-reentry", 2), ("native-export-dismissal", 1), ("help-capture", 2)]]
        for selection, seconds, count in cases:
            with self.subTest(selection=selection):
                (command, _, timeout), selected, _ = self.run_selection(selection)
                self.assertEqual(timeout, seconds)
                selectors = [item for item in command if item.startswith("-only-testing:")]
                self.assertEqual(len(selectors), count)
                if selection in (["--group", "layout"], ["--group", "layout-numeric"]):
                    tests = self.numeric_tests if selection[-1] == "layout-numeric" else self.layout_tests
                    self.assertEqual(selected, {"group": selection[-1], "tests": tests})
                    self.assertEqual(selectors, ["-only-testing:" + test for test in tests])

    def test_required_container_wait_uses_180_seconds_and_exact_owned_command(self):
        for selection in (["--group", "layout"], ["--group", "help-max-en"],
                          ["--se-viewport"], ["--only-test", "single-instant"]):
            with self.subTest(selection=selection):
                ui, _, details = self.run_selection(selection)
                self.assertEqual(details["containerCalls"], [([
                    "xcrun", "simctl", "get_app_container", "11111111-1111-4111-8111-111111111111",
                    "local.webdashboard.Telemetry", "data"], "app-container", 180)])
                self.assertEqual(details["fixtureCalls"], 1)
                self.assertEqual(details["fixtureDestination"], details["expectedFixtureDestination"])
                self.assertIsNotNone(ui)

    def test_container_nonzero_or_timeout_preserves_failure_without_fixture_or_ui(self):
        command = ["xcrun", "simctl", "get_app_container", "11111111-1111-4111-8111-111111111111",
                   "local.webdashboard.Telemetry", "data"]
        for error in (subprocess.CalledProcessError(7, command, output="partial container"),
                      subprocess.TimeoutExpired(command, 180, output=b"partial container")):
            with self.subTest(error=type(error).__name__):
                ui, _, details = self.run_selection(["--group", "help-max-en"], container_error=error)
                self.assertEqual(details["containerCalls"], [(command, "app-container", 180)])
                self.assertEqual(details["fixtureCalls"], 0)
                self.assertIsNone(ui, "Partial failure output must never become a fixture path")

    def test_matrix_and_se_jobs_preserve_headroom_for_the_required_container_wait(self):
        root = Path(__file__).resolve().parents[2]
        for filename, job in [("native-reliability.yml", "native-replay-ui"), ("native-selected-ui.yml", "selected-ui")]:
            block = job_block((root / ".github/workflows" / filename).read_text(), job)
            expected_values = ({"layout": 96, "layout-numeric": 96, "replay": 87, "replay-route": 86,
                                "help": 86, "help-max-en": 86, "help-max-ko": 86}
                               if filename == "native-reliability.yml" else
                               {"layout": 95, "layout-numeric": 95, "replay": 85, "replay-route": 85,
                                "help": 85, "help-max-en": 85, "help-max-ko": 85})
            for group, expected in expected_values.items():
                with self.subTest(workflow=filename, group=group):
                    self.assertEqual(workflow_timeout(block, group), expected)
        se = job_block((root / ".github/workflows/native-reliability.yml").read_text(), "native-se-viewport")
        self.assertEqual(workflow_timeout(se, "layout"), 100)


if __name__ == "__main__":
    unittest.main()
