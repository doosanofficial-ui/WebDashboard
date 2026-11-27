#!/usr/bin/env python3
"""Seed and test Replay UI on a new disposable Simulator; never contacts a physical device."""
import argparse
import hashlib
import json
import datetime
import os
import platform
import signal
import threading
import time
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid
import export_dismissal_fixture as export_fixture
import collect_help_source_inputs as help_sources
import help_capture_provenance as help_provenance
from verify_help_assets import expected_capture_targets
from contextlib import contextmanager, nullcontext
import export_dismissal_observation as export_audit

from verify_ios_lifecycle import output, stage_sources, select_runtime_and_type, verify_summary, record_toolchain, BOOTSTATUS_TIMEOUT_SECONDS
from verify_replay_seed import private_artifact, run_artifact, install_fixture, current_commit
from owned_simulator_boot_log import OwnedSimulatorBootLog
import failure_observation
import bootstatus_observation
from failure_observation import observe_first_failure


APP_INSTALL_TIMEOUT_SECONDS = 600
UI_SUMMARY_READ_TIMEOUT_SECONDS = 60  # Preserve the original summary-only command budget.
APP_CONTAINER_TIMEOUT_SECONDS = 180  # communicate wait; launch/recording/cleanup are additional.
SE_APP_BUILD_TIMEOUT_SECONDS = 900  # Finite SE-only candidate after late progress at the600-second stop.


FULL_UI_TEST_COUNT = 33

# Explicit, disjoint 10 + 1 + 14 + 2 + 4 + 1 + 1 selectors. The two numeric
# recovery cases have their own layout shard without dropping tests or raising deadlines.
TEST_GROUPS = {'replay': ['TelemetryUITests/OfflineReplayUITests/testSessionReplayShowsAnalysisAndSynchronizedRecordedTime',
            'TelemetryUITests/OfflineReplayUITests/testRecordedSignalHistoryContainsOnlySelectedTimePrefix',
            'TelemetryUITests/OfflineReplayUITests/testPlayingLongSliderDragPreservesCapturedUserTarget',
            'TelemetryUITests/OfflineReplayUITests/testNativeExportBackgroundReturnCancelAndReentry',
            'TelemetryUITests/OfflineReplayUITests/testRecordedPlaybackPauseSpeedAndAutomaticEnd',
            'TelemetryUITests/OfflineReplayUITests/testRecordedTimeSeekingAcrossTabsAndEditorReturn',
            'TelemetryUITests/OfflineReplayUITests/testNativeExportCancelReentryAndReplayAcrossTabs',
            'TelemetryUITests/OfflineReplayUITests/testNativeJSONCSVSaveConfirmsCompletion',
            'TelemetryUITests/OfflineReplayUITests/testSetupPresentsLocalWorkflowWithoutServerOrCredential',
            'TelemetryUITests/OfflineReplayUITests/testSeededSessionPickerSnapshotAndReadOnlyControls'],
 'replay-route': ['TelemetryUITests/OfflineReplayUITests/testRecordedGPSRouteContainsOnlySelectedTimePrefix'],
 'layout': ['TelemetryUITests/DashboardEditingUITests/testMoveReleaseUndoRedoAndReentryPreserveNeighbor',
            'TelemetryUITests/DashboardEditingUITests/testResizeReleaseUndoPreserveNeighbor',
            'TelemetryUITests/DashboardEditingUITests/testOverlappingResizeKeepsSelectedHandleUsableForNextResize',
            'TelemetryUITests/DashboardEditingUITests/testLandscapeMoveUsesCurrentMeasuredGeometry',
            'TelemetryUITests/UIClarityUITests/testSyntheticDemoNeverClaimsLiveVehicleAcquisition',
            'TelemetryUITests/UIClarityUITests/testReplayUnknownFreshnessDoesNotBecomeProvenStale',
            'TelemetryUITests/UIClarityUITests/testSelectedSOCProfileIsVisibleBeforeGenericUnavailableSignals',
            'TelemetryUITests/UIClarityUITests/testRecordedTimeAccessibilityAtLargeTextAndLandscape',
            'TelemetryUITests/UIClarityUITests/testSingleInstantRecordingExplainsUnavailableTimeNavigation',
            'TelemetryUITests/TelemetryUITests/testMeasurementExportControlIsVisible',
            'TelemetryUITests/TelemetryUITests/testMeasurementCSVExportControlIsVisible',
            'TelemetryUITests/SmallViewportStatusUIRegression/testStatusAndEditingHelpRemainAccessibleAtMaximumText',
            'TelemetryUITests/UIClarityUITests/testDisconnectedCockpitOffersSetupAndSyntheticDemo',
            'TelemetryUITests/UIClarityUITests/testSyntheticCockpitTrendsContinueAcrossViewSwitch'],
 'layout-numeric': ['TelemetryUITests/DashboardEditingUITests/testSelectedCardKeepsConfigurationAvailableOnDemand',
                    'TelemetryUITests/SmallViewportUIRegression/testSmallViewportLiveAndEditorReachability']}


TEST_GROUPS["help"] = [
    "TelemetryUITests/LocalizationHelpUITests/testCaptureEnglishGuideScreens",
    "TelemetryUITests/LocalizationHelpUITests/testCaptureKoreanGuideScreens",
    "TelemetryUITests/LocalizationHelpUITests/testLanguageSwitchPersistsAndHelpPreservesReplay",
    "TelemetryUITests/LocalizationHelpUITests/testKoreanHelpAtMaximumTextAndLandscape"]
HELP_CAPTURE_TESTS = tuple(TEST_GROUPS["help"][:2])
TEST_GROUPS["help-max-en"] = [
    "TelemetryUITests/LocalizationHelpUITests/testEveryGuideAtMaximumTextShowsWholeNumberedImageAndClosesZoomInEnglish"]
TEST_GROUPS["help-max-ko"] = [
    "TelemetryUITests/LocalizationHelpUITests/testEveryGuideAtMaximumTextShowsWholeNumberedImageAndClosesZoomInKorean"]


# These are re-executions of two layout tests, not two additional unique tests.
SE_VIEWPORT_TESTS = [
    'TelemetryUITests/SmallViewportUIRegression/testSmallViewportLiveAndEditorReachability',
    'TelemetryUITests/SmallViewportStatusUIRegression/testStatusAndEditingHelpRemainAccessibleAtMaximumText']
SE_DEVICE_TYPE = 'com.apple.CoreSimulator.SimDeviceType.iPhone-SE-3rd-generation'


def select_ui_destination(catalog, se_viewport=False):
    if se_viewport:
        filtered = {"runtimes": [dict(runtime, supportedDeviceTypes=[
            device for device in runtime.get("supportedDeviceTypes", [])
            if device.get("identifier") == SE_DEVICE_TYPE])
            for runtime in catalog.get("runtimes", [])]}
        try:
            return select_runtime_and_type(filtered)
        except ValueError as error:
            raise ValueError("BLOCKED: iPhone SE (3rd generation) on iOS 27.x is required; no fallback") from error
    runtime, device_type = select_runtime_and_type(catalog)
    selected = next(entry for entry in catalog["runtimes"] if entry["identifier"] == runtime)
    preferred = next((device["identifier"] for device in selected.get("supportedDeviceTypes", [])
                      if device.get("identifier", "").endswith(".iPhone-17")), None)
    return runtime, preferred or device_type


def verify_group_results(root):
    executed = []
    for group, tests in TEST_GROUPS.items():
        selection = json.loads((root / group / "selection.json").read_text())
        if selection != {"group": group, "tests": tests}:
            raise ValueError(f"Unexpected/missing group selectors: {group}")
        process = json.loads((root / group / "test-process.json").read_text())
        if (not isinstance(process, dict) or process.get("launched") is not True
                or type(process.get("exitCode")) is not int or process["exitCode"] != 0
                or process.get("timedOut") is not False or process.get("firstFailure") is not None):
            raise ValueError(f"Native test process did not finish successfully: {group}")
        if (root / group / "first-failure-observation.json").exists():
            raise ValueError(f"Group retained an original failure: {group}")
        complete = json.loads((root / group / "ui-completion.json").read_text())
        if (complete != {"group": group, "executedTests": len(tests), "result": "passed"}
                or type(complete.get("executedTests")) is not int):
            raise ValueError(f"Missing/invalid successful group completion: {group}")
        verify_summary(json.loads((root / group / "summary.json").read_text()), len(tests))
        executed.extend(tests)
    if len(executed) != FULL_UI_TEST_COUNT or len(set(executed)) != FULL_UI_TEST_COUNT:
        raise ValueError(f"Expected exactly {FULL_UI_TEST_COUNT} disjoint UI tests")
    print(f"OFFLINE REPLAY FULL GATE PASS: {FULL_UI_TEST_COUNT} tests across {len(TEST_GROUPS)} groups, zero failures/skips")


def phase_resource_snapshot():
    """Kernel/environment metadata only; no external probe inside a command deadline."""
    host = os.uname()
    value = {"cpuCount": os.cpu_count(), "architecture": host.machine,
             "operatingSystem": host.sysname + "-" + host.release + "-" + host.machine,
             "kernelVersion": host.version, "runnerImage": os.environ.get("ImageOS"),
             "runnerImageVersion": os.environ.get("ImageVersion"),
             "physicalMemorySampled": False,
             "scope": "In-process kernel/environment snapshot; no platform processor or sysctl probe"}
    if hasattr(os, "getloadavg"):
        value["loadAverage"] = list(os.getloadavg())
    return value


def run_owned_phase(command, log, receipt, timeout, best_effort_recording=False, ensure_group_cleanup=False, group_cleanup_timeout=0, *, check=True):
    """Record one bounded phase and stop only its newly owned POSIX process group."""
    if os.name != "posix":
        raise ValueError("Owned phase requires POSIX process groups")
    from verify_replay_seed import owned_progress
    began = time.monotonic()
    deadline = began + timeout
    evidence = {"command": command, "startedUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "timeoutSeconds": timeout, "timedOut": False,
                "groupTermSent": False, "groupKillSent": False, "launched": False,
                "resources": phase_resource_snapshot(), "progress": [],
                "phaseStartedMonotonic": began,
                "resourceSnapshotElapsedSeconds": time.monotonic() - began}
    child = None
    boundary_simulator = failure_observation.simctl_device(command)
    completion = {}
    # Fixed numeric observations only; no new probes, threads, I/O or readiness claims.
    boundaries = {'schemaVersion': 1,
        'clockScope': 'Monotonic call observations; not kernel execution or notification delivery',
        'eventSetStartedMonotonic': None, 'eventSetReturnedMonotonic': None,
        'eventObservedByMainMonotonic': None,
        'progressCalls': 0, 'progressLatestStartedMonotonic': None,
        'progressLatestReturnedMonotonic': None,
        'progressAtCompletionStartedMonotonic': None, 'progressAtCompletionReturnedMonotonic': None,
        'saveCalls': 0, 'saveLatestStartedMonotonic': None, 'saveLatestReturnedMonotonic': None,
        'saveAtCompletionStartedMonotonic': None, 'saveAtCompletionReturnedMonotonic': None}
    evidence['completionBoundaries'] = boundaries
    def observe_boundary(key):
        try:
            boundaries[key] = time.monotonic()
        except Exception:
            boundaries[key] = None  # Unknown must not reuse a previous call's timestamp.
    completion_ready = threading.Event()
    primary_outcome = threading.Event()  # Cancel optional work before cleanup/metadata can block.
    stop_claim = threading.Lock()
    stop_started = False
    stop_deadline = None
    stop_returned = threading.Event()
    waiter = None
    checkpoint = None
    def note_failure(error, destination, source, observed=None, code_before_stop=...):
        try:
            timed_out = isinstance(error, subprocess.TimeoutExpired)
            destination['firstFailure'] = failure_observation.failure_snapshot(
                error, (child.returncode if child is not None else None)
                if code_before_stop is ... else code_before_stop, source, observed,
                sample_resources=not timed_out)
            if boundary_simulator and child is not None:
                if timed_out:
                    # Cached identity only: native/resource context must not gate TERM.
                    destination['firstFailure']['ownedBoundary'] = {
                        'pid': child.pid, 'simulator': boundary_simulator,
                        'skipped': 'Owned cleanup takes priority after Timeout',
                        'kernelExecTimestamp': None}
                else:
                    destination['firstFailure']['ownedBoundary'] = failure_observation.child_boundary(child, boundary_simulator)
        except Exception:
            pass  # Optional in-process metadata cannot change the phase verdict.
    def wait_for_completion():
        # Freeze the original verdict before cleanup or optional metadata.
        # This existing waiter also owns failure termination: main may be blocked
        # starting a diagnostic child or writing a receipt at the phase deadline.
        error = None
        observed = None
        code_before_stop = None
        try:
            completion["waitStartedElapsedSeconds"] = time.monotonic() - began
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(command, timeout)
            code = child.wait(timeout=remaining)
            observed = time.monotonic()
            completion['observedElapsedSeconds'] = observed - began
            if observed > deadline:
                raise subprocess.TimeoutExpired(command, timeout)
            completion['exitCode'] = code
            if code and check:
                error = subprocess.CalledProcessError(code, command)
        except subprocess.TimeoutExpired:
            error = completion['error'] = subprocess.TimeoutExpired(command, timeout)
        except BaseException as caught:
            error = completion['error'] = caught
        finally:
            if observed is None:
                observed = time.monotonic()
            code_before_stop = child.returncode
            primary_outcome.set()
            try:
                if error is not None:
                    try:
                        stop_owned_group('completion-waiter')
                    except BaseException as cleanup_error:
                        # An optional cleanup failure cannot replace the frozen verdict.
                        completion['cleanupErrorType'] = type(cleanup_error).__name__
                    note_failure(error, completion, 'completion-waiter', observed, code_before_stop)
            finally:
                observe_boundary('eventSetStartedMonotonic')
                completion_ready.set()
                observe_boundary('eventSetReturnedMonotonic')
    def recording_error(error):
        evidence.setdefault("recordingErrors", []).append(str(error))
        try:
            print("Phase evidence could not be recorded: " + str(error), file=sys.stderr)
        except OSError:
            pass
    def save():
        boundaries['saveCalls'] = min(boundaries['saveCalls'] + 1, 65535)
        boundaries['saveLatestReturnedMonotonic'] = None
        observe_boundary('saveLatestStartedMonotonic')
        try:
            receipt.write_text(json.dumps(evidence.copy(), indent=2), encoding="utf-8")
        except OSError as error:
            if not best_effort_recording:
                raise
            recording_error(error)
        finally:
            observe_boundary('saveLatestReturnedMonotonic')
    def record_progress():
        boundaries['progressCalls'] = min(boundaries['progressCalls'] + 1, 65535)
        boundaries['progressLatestReturnedMonotonic'] = None
        observe_boundary('progressLatestStartedMonotonic')
        try:
            progress = owned_progress(child.pid, log, began)
            evidence["progress"].append(progress)
        except OSError as error:
            if not best_effort_recording:
                raise
            recording_error(error)
        finally:
            observe_boundary('progressLatestReturnedMonotonic')
    def group_cleanup_error(operation, error):
        evidence.setdefault("groupCleanupErrors", []).append({
            "operation": operation, "type": type(error).__name__,
            "errno": getattr(error, "errno", None), "message": str(error)})
    def stop_owned_group(owner='phase-caller'):
        nonlocal stop_started, stop_deadline
        if child is None or not stop_claim.acquire(blocking=False):
            return
        try:
            if stop_started:
                return
            stop_deadline = time.monotonic() + 20  # Existing two ten-second cleanup waits.
            stop_started = True  # Claim once; a concurrent/late caller never signals again.
            evidence.update(groupStopOwner=owner, groupStopFinished=False)
        finally:
            stop_claim.release()
        try:
            evidence["groupStopRequestedElapsedSeconds"] = time.monotonic() - began
            try:
                os.killpg(child.pid, signal.SIGTERM)
                evidence["groupTermSent"] = True
            except ProcessLookupError:
                pass
            except OSError as error:
                group_cleanup_error("term", error)
            try:
                child.wait(timeout=max(0, min(10, stop_deadline - time.monotonic())))
            except (OSError, subprocess.TimeoutExpired) as error:
                group_cleanup_error("leader-wait", error)
            # Leader exit does not imply that its descendants exited.
            try:
                os.killpg(child.pid, 0)
            except ProcessLookupError:
                evidence["groupStillExistsAfterLeaderWait"] = False
            except OSError as error:
                evidence["groupStillExistsAfterLeaderWait"] = None
                group_cleanup_error("probe", error)
            else:
                evidence["groupStillExistsAfterLeaderWait"] = True
            if evidence["groupStillExistsAfterLeaderWait"] is not False:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                    evidence["groupKillSent"] = True
                except ProcessLookupError:
                    pass
                except OSError as error:
                    group_cleanup_error("kill", error)
            try:
                child.wait(timeout=max(0, min(10, stop_deadline - time.monotonic())))
            except (OSError, subprocess.TimeoutExpired) as error:
                group_cleanup_error("final-reap", error)
            evidence["groupStopFinished"] = True
        finally:
            stop_returned.set()
    if timeout <= 0:
        evidence.update(timedOut=True, elapsedSeconds=0, exitCode=None,
                        finishedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
        save()
        raise subprocess.TimeoutExpired(command, 0)
    try:
        stream = log.open("w", encoding="utf-8")
    except OSError as error:
        if not best_effort_recording:
            raise
        recording_error(error)
        stream = open(os.devnull, "w", encoding="utf-8")
    with stream:
        save()
        try:
            evidence["launchRequestedElapsedSeconds"] = time.monotonic() - began
            child = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, start_new_session=True)
            evidence.update(pid=child.pid, processGroup=child.pid, launched=True,
                            launchReturnedElapsedSeconds=time.monotonic() - began)
            waiter = threading.Thread(target=wait_for_completion, name="owned-phase-wait", daemon=True)
            waiter.start()
            try:
                checkpoint = bootstatus_observation.checkpoint_for(
                    command, child, receipt.parent, began, deadline, primary_outcome)
            except BaseException:
                pass  # Optional setup cannot change the original waiter or deadline.
            save()
            record_progress()
            while True:
                interval = 15
                if checkpoint is not None:
                    try:
                        interval = checkpoint.wait_seconds()
                    except BaseException:
                        checkpoint = None
                if completion_ready.wait(timeout=interval):
                    break
                if checkpoint is not None:
                    try:
                        checkpoint.observe_once()
                    except BaseException:
                        checkpoint = None  # Never retry a broken optional checkpoint.
                record_progress()
                save()
            observe_boundary('eventObservedByMainMonotonic')
            # Freeze the pre-cleanup call intervals; final progress/save must not overwrite them.
            for operation in ('progress', 'save'):
                for boundary in ('Started', 'Returned'):
                    boundaries[operation + 'AtCompletion' + boundary + 'Monotonic'] = boundaries[
                        operation + 'Latest' + boundary + 'Monotonic']
            if 'error' in completion:
                raise completion['error']
            code = completion['exitCode']
            if code and check:
                raise subprocess.CalledProcessError(code, command)
            if ensure_group_cleanup:
                stop_owned_group()  # Optional diagnostic worker owns all inherited probe descendants.
        except BaseException as error:
            # The final best-effort receipt write happens in finally. Keep a
            # live reference so callers can inspect errors added there too.
            try:
                error.ownedPhaseEvidence = evidence
            except (AttributeError, TypeError):
                pass
            try:
                evidence['callerReceivedFailureMonotonic'] = time.monotonic()
                if 'firstFailure' in completion:
                    evidence['firstFailure'] = completion['firstFailure']
                else:
                    note_failure(error, evidence, 'phase-caller')
            except Exception:
                pass
            evidence["timedOut"] = isinstance(error, subprocess.TimeoutExpired)
            if child is None and isinstance(error, OSError):
                evidence["launchError"] = {"type": type(error).__name__, "errno": error.errno,
                                           "message": str(error)}
            elif child is not None:
                stop_owned_group()
            raise
        finally:
            primary_failure = sys.exc_info()[0] is not None
            # A busy claim can still be publishing its state. Read both fields
            # under the same lock before deciding whether cleanup is pending.
            with stop_claim:
                claimed_stop_started, claimed_stop_deadline = stop_started, stop_deadline
            if claimed_stop_started:
                # A simultaneous main failure must not abandon the waiter that
                # claimed cleanup. Await only its remaining original budget;
                # never repeat signals or reset either command/cleanup deadline.
                evidence['groupStopAwaitedByCaller'] = not stop_returned.is_set()
                stop_returned.wait(timeout=max(0, claimed_stop_deadline - time.monotonic()))
                evidence['groupStopReturnedBeforeCaller'] = stop_returned.is_set()
            if waiter is not None and waiter.ident is not None:
                waiter.join(timeout=1)
                evidence['completionWaiterStopped'] = not waiter.is_alive()
            if "waitStartedElapsedSeconds" in completion:
                evidence["childWaitStartedElapsedSeconds"] = completion["waitStartedElapsedSeconds"]
            if 'cleanupErrorType' in completion:
                evidence['completionCleanupErrorType'] = completion['cleanupErrorType']
            if 'observedElapsedSeconds' in completion:
                evidence['processCompletionObservedElapsedSeconds'] = completion['observedElapsedSeconds']
            if child is not None:
                try:
                    record_progress()
                except OSError as error:
                    evidence["progressRecordingError"] = str(error)
            if ensure_group_cleanup and child is not None:
                cleanup_began = time.monotonic()
                cleanup_deadline = cleanup_began + group_cleanup_timeout
                evidence['groupCleanupConfirmationBudgetSeconds'] = group_cleanup_timeout
                evidence['cleanupIsAdditionalToCommandBudget'] = True
                while True:
                    try:
                        os.killpg(child.pid, 0)
                    except ProcessLookupError:
                        evidence['groupExistsAfterCleanup'] = False
                    except OSError as error:
                        evidence['groupExistsAfterCleanup'] = None
                        group_cleanup_error('final-probe', error)
                    else:
                        evidence['groupExistsAfterCleanup'] = True
                    remaining_cleanup = cleanup_deadline - time.monotonic()
                    if evidence['groupExistsAfterCleanup'] is False or remaining_cleanup <= 0:
                        break
                    time.sleep(min(0.01, remaining_cleanup))
                evidence['groupCleanupConfirmationElapsedSeconds'] = time.monotonic() - cleanup_began
            evidence.update(exitCode=child.returncode if child is not None else None,
                            elapsedSeconds=time.monotonic()-began,
                            finishedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
            try:
                save()
            except OSError as error:
                print("Phase receipt could not be recorded: " + str(error), file=sys.stderr)
                if not primary_failure:
                    stop_owned_group()
                    raise

    return evidence

def run_seed_phase(command, log, receipt, timeout):
    """Keep the Seed producer's existing bounded phase interface."""
    return run_owned_phase(command, log, receipt, timeout)


def owned_posterboard_signatures(simulator, deadline=None, clock=None):
    """Read recent reports only for this created UUID; never expose other reports."""
    clock = clock or time.monotonic
    directory = Path.home() / "Library/Logs/DiagnosticReports"
    evidence = {"reports": [], "directoryAvailable": None, "observationErrors": [], "metadataScanIncomplete": False, "scannedDirectoryEntries": 0,
                "scope": "PosterBoard .ips from last five minutes matching created Simulator UUID; scan at most1second/200 entries; at most20 files/2MiB each. Missing reports do not exclude a crash."}
    if deadline is not None and clock() >= deadline:
        evidence.update(metadataScanIncomplete=True, notRunReason="diagnostic-deadline-reached")
        return evidence
    evidence["directoryAvailable"] = directory.is_dir()
    began = clock()
    recent = 0
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                if (evidence["scannedDirectoryEntries"] >= 200 or clock() - began >= 1
                        or (deadline is not None and clock() >= deadline)):
                    evidence["metadataScanIncomplete"] = True
                    break
                evidence["scannedDirectoryEntries"] += 1
                if not entry.name.startswith("PosterBoard") or not entry.name.endswith(".ips"):
                    continue
                if entry.stat().st_mtime < time.time() - 300:
                    continue
                if recent >= 20:
                    evidence["metadataScanIncomplete"] = True
                    break
                recent += 1
                path = Path(entry.path)
                try:
                    with path.open("rb") as stream:
                        raw = stream.read(2 * 1024 * 1024 + 1)
                    if len(raw) > 2 * 1024 * 1024:
                        evidence["observationErrors"].append("Oversized report skipped")
                        continue
                    text = raw.decode("utf-8")
                    if simulator.lower() not in text.lower():
                        continue
                    header, end = json.JSONDecoder().raw_decode(text)
                    body = json.loads(text[end:].strip()) if text[end:].strip() else header
                    if not isinstance(header, dict) or not isinstance(body, dict):
                        raise ValueError("Invalid report mapping")
                    if body.get("procName") != "PosterBoard" or simulator.lower() not in body.get("coalitionName", "").lower():
                        continue
                    images, threads = body.get("usedImages", []), body.get("threads", [])
                    index = body.get("faultingThread")
                    frames = threads[index].get("frames", []) if isinstance(index, int) and 0 <= index < len(threads) else []
                    evidence["reports"].append({"file": path.name, "procName": "PosterBoard",
                        "captureTime": body.get("captureTime", header.get("timestamp")),
                        "coalitionName": body["coalitionName"], "exception": body.get("exception"),
                        "termination": body.get("termination"), "firstFrames": [
                            {"image": images[f["imageIndex"]].get("name") if isinstance(f.get("imageIndex"), int) and 0 <= f["imageIndex"] < len(images) else None,
                             "symbol": f.get("symbol"), "imageOffset": f.get("imageOffset")} for f in frames[:8]]})
                except (OSError, ValueError, UnicodeError, TypeError, AttributeError, KeyError, IndexError, RecursionError) as error:
                    evidence["observationErrors"].append(type(error).__name__)
    except OSError as error:
        evidence["observationErrors"].append(type(error).__name__)
    return evidence


def capture_simulator_bootstrap_failure(simulator, results, failure_phase="bootstrap", deadline=None, clock=None):
    """Gather owned evidence within one shared optional budget; never retry a failure."""
    clock = clock or time.monotonic
    if deadline is None:
        deadline = clock() + failure_observation.DIAGNOSTIC_BUDGET_SECONDS
    simulator = str(uuid.UUID(simulator)).upper()
    screen = results / "simulator-bootstrap-screen.png"
    commands = [
        ("state", ["xcrun", "simctl", "list", "devices", simulator, "--json"]),
        ("logs", ["/usr/bin/log", "show", "--style", "compact", "--last", "5m", "--info",
                  "--predicate", 'eventMessage CONTAINS[c] "' + simulator + '"']),
        ("screenshot", ["xcrun", "simctl", "io", simulator, "screenshot", "--type=png", str(screen)])]
    evidence = {"simulator": simulator, "failurePhase": failure_phase, "phases": [], "screenshotCaptured": False,
                "diagnosticDeadlineMonotonic": deadline,
                "scope": "Read-only diagnostics for created UUID after " + failure_phase + " failure; no retry"}
    for phase, command in commands:
        entry = {"phase": phase, "success": False}
        remaining = deadline - clock()
        if remaining <= 0:
            entry["notRunReason"] = "diagnostic-deadline-reached"
            evidence["phases"].append(entry)
            continue
        try:
            run_owned_phase(command, results / ("simulator-diagnostic-" + phase + ".log"),
                            results / ("simulator-diagnostic-" + phase + ".json"), min(10, remaining))
            entry["success"] = True
            if phase == "screenshot" and screen.is_file():
                with screen.open("rb") as stream:
                    evidence["screenshotCaptured"] = stream.read(8) == b"\x89PNG\r\n\x1a\n"
        except (OSError, subprocess.SubprocessError) as error:
            entry.update(errorType=type(error).__name__, error=str(error))
        evidence["phases"].append(entry)
    if clock() >= deadline:
        evidence["posterBoard"] = {"reports": [], "metadataScanIncomplete": True,
                                  "notRunReason": "diagnostic-deadline-reached"}
    else:
        evidence["posterBoard"] = owned_posterboard_signatures(simulator, deadline=deadline, clock=clock)
    (results / "simulator-bootstrap-diagnostics.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return evidence


FAILED_RESULT_OUTPUT_LIMIT_BYTES = 2 * 1024 * 1024
RESULT_GROUP_CONFIRMATION_SECONDS = 1


def read_ui_test_summary_output(bundle, results):
    """Retain summary output and ownership evidence within the existing numeric budget."""
    log = results / "result-read-command.log"
    receipt = results / "result-read-process.json"
    if any(path.exists() or path.is_symlink() for path in (log, receipt)):
        raise FileExistsError("Result reader evidence already exists; use a new result directory")
    recorded = run_owned_phase(
        ["xcrun", "xcresulttool", "get", "test-results", "summary", "--path", str(bundle)],
        log, receipt, UI_SUMMARY_READ_TIMEOUT_SECONDS, ensure_group_cleanup=True,
        group_cleanup_timeout=RESULT_GROUP_CONFIRMATION_SECONDS)
    # Leader exit alone does not prove that inherited writers have stopped.
    if (not isinstance(recorded, dict) or recorded.get("launched") is not True
            or recorded.get("groupExistsAfterCleanup") is not False):
        raise ValueError("Result reader owned-group cleanup is unconfirmed")
    return log.read_text(encoding="utf-8")


def collect_failed_test_results(bundle, results, deadline, clock=None):
    """Retain failed native evidence only after its entire owned writer group stops."""
    clock = clock or time.monotonic
    evidence = {"diagnosticDeadlineMonotonic": deadline, "phases": [],
                "outputLimitBytesPerPhase": FAILED_RESULT_OUTPUT_LIMIT_BYTES,
                "cleanupScope": "TERM/reap and group confirmation are additional to command budgets; not a20second wall guarantee",
                "scope": "Optional parsing of the failed native result; never a passing test verdict"}
    commands = [
        ("summary", ["xcrun", "xcresulttool", "get", "test-results", "summary", "--path", str(bundle)]),
        ("attachments", ["xcrun", "xcresulttool", "export", "attachments", "--path", str(bundle),
                         "--output-path", str(results / "screenshots")])]
    available = bundle is not None and bundle.is_dir()
    for phase, command in commands:
        entry = {"phase": phase, "success": False}
        remaining = deadline - clock()
        if not available:
            entry["notRunReason"] = "xcresult-unavailable"
        elif remaining <= 0:
            entry["notRunReason"] = "diagnostic-deadline-reached"
        else:
            entry["timeoutSeconds"] = min(10, remaining)
            log = results / ("failed-result-" + phase + ".log")
            receipt = results / ("failed-result-" + phase + "-process.json")
            entry.update(stdoutLog=log.name, processReceipt=receipt.name,
                         groupCleanupConfirmationBudgetSeconds=RESULT_GROUP_CONFIRMATION_SECONDS,
                         cleanupIsAdditionalToCommandBudget=True)
            bounded = [sys.executable, str(Path(__file__).with_name("bounded_command_output.py")),
                       str(FAILED_RESULT_OUTPUT_LIMIT_BYTES)] + command
            recorded = None
            try:
                recorded = run_owned_phase(bounded, log, receipt, entry["timeoutSeconds"],
                                           ensure_group_cleanup=True,
                                           group_cleanup_timeout=RESULT_GROUP_CONFIRMATION_SECONDS)
            except Exception as error:
                entry.update(errorType=type(error).__name__, error=str(error))
            if recorded is None:
                try:
                    with receipt.open("rb") as stream:
                        raw = stream.read(FAILED_RESULT_OUTPUT_LIMIT_BYTES + 1)
                    if len(raw) > FAILED_RESULT_OUTPUT_LIMIT_BYTES:
                        raise ValueError("Oversized process receipt")
                    recorded = json.loads(raw)
                except Exception as error:
                    entry["processReceiptError"] = type(error).__name__
                    recorded = {}
            if not isinstance(recorded, dict):
                entry["processReceiptError"] = "InvalidProcessReceipt"
                recorded = {}
            entry["groupExistsAfterCleanup"] = recorded.get("groupExistsAfterCleanup")
            entry["groupCleanupConfirmed"] = (recorded.get("launched") is True and
                                               entry["groupExistsAfterCleanup"] is False)
            entry["groupCleanupConfirmationElapsedSeconds"] = recorded.get("groupCleanupConfirmationElapsedSeconds")
            if not entry["groupCleanupConfirmed"]:
                entry["evidenceUnavailableReason"] = "owned-group-cleanup-unconfirmed"
            elif "errorType" not in entry:
                try:
                    with log.open("rb") as stream:
                        raw = stream.read(FAILED_RESULT_OUTPUT_LIMIT_BYTES + 1)
                    if len(raw) > FAILED_RESULT_OUTPUT_LIMIT_BYTES:
                        raise ValueError("Oversized native result output")
                    if phase == "summary":
                        summary = json.loads(raw)
                        if not isinstance(summary, dict):
                            raise ValueError("Native summary must be an object")
                        (results / "failed-summary.json").write_text(json.dumps(summary, indent=2))
                    entry["success"] = True
                except Exception as error:
                    entry.update(errorType=type(error).__name__, error=str(error))
        evidence["phases"].append(entry)
    (results / "test-result-collection.json").write_text(json.dumps(evidence, indent=2))
    return evidence


def prepare_simulator(simulator, results, boot_log=None):
    try:
        try:
            for phase, timeout in (("boot", 60), ("bootstatus", BOOTSTATUS_TIMEOUT_SECONDS)):
                command = ["xcrun", "simctl", phase, simulator]
                if phase == "bootstatus":
                    command.append("-b")
                run_owned_phase(command, results / ("simulator-" + phase + ".log"),
                                 results / ("simulator-" + phase + ".json"), timeout)
        finally:
            if boot_log is not None:
                try:
                    boot_log.request_stop()
                except Exception:
                    pass  # Optional observation must preserve the boot outcome.
    except (OSError, subprocess.SubprocessError) as original_error:
        deadline = time.monotonic() + failure_observation.DIAGNOSTIC_BUDGET_SECONDS
        try:
            observe_first_failure(original_error, results, simulator, 'simulator-' + phase,
                                  run_phase=run_owned_phase, deadline=deadline)
        except Exception:
            pass
        try:
            capture_simulator_bootstrap_failure(simulator, results, deadline=deadline)
        except Exception as error:
            # Optional evidence must not replace the bootstrap error, including a broken stderr.
            try:
                print("Bootstrap diagnostics unavailable: " + str(error), file=sys.stderr)
            except Exception:
                pass
        raise


def cleanup_simulator(simulator, results):
    """Attempt both operations on our created UUID; keep the primary failure intact."""
    evidence = {"simulator": simulator, "success": True, "phases": []}
    receipt = results / "simulator-cleanup.json"
    first_cleanup_failure = None
    recording_failed = False
    receipt_failed = False
    for phase in ("shutdown", "delete"):
        entry = {"phase": phase}
        try:
            recorded = run_owned_phase(["xcrun", "simctl", phase, simulator],
                                       results / ("simulator-" + phase + ".log"),
                                       results / ("simulator-" + phase + ".json"), 60,
                                       best_effort_recording=True)
            entry["success"] = True
            if recorded and recorded.get("recordingErrors"):
                entry["recordingErrors"] = recorded["recordingErrors"]
                evidence["success"] = False
                recording_failed = True
        except (OSError, subprocess.SubprocessError) as error:
            if phase == "shutdown":
                phase_evidence = getattr(error, "ownedPhaseEvidence", None)
                phase_receipt = results / "simulator-shutdown.json"
                phase_log = results / "simulator-shutdown.log"
                try:
                    recorded_phase = json.loads(phase_receipt.read_text(encoding="utf-8"))
                    complete = (isinstance(phase_evidence, dict)
                                and phase_evidence.get("launched") is True
                                and phase_evidence.get("completionWaiterStopped") is True
                                and not phase_evidence.get("recordingErrors")
                                and phase_log.is_file()
                                and recorded_phase.get("launched") is True
                                and recorded_phase.get("exitCode") == phase_evidence.get("exitCode"))
                except (OSError, ValueError, TypeError, AttributeError):
                    complete = False
                entry["phaseEvidenceComplete"] = complete
                if not complete:
                    recording_failed = True
            if first_cleanup_failure is None:
                try:
                    snapshot = failure_observation.recorded_failure(results, 'simulator-' + phase, error) or failure_observation.failure_snapshot(error)
                except Exception:
                    snapshot = None
                first_cleanup_failure = (error, 'simulator-' + phase, snapshot)
            entry.update(success=False, errorType=type(error).__name__, error=str(error))
            evidence["success"] = False
        evidence["phases"].append(entry)
        try:
            receipt.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        except OSError as error:
            receipt_failed = True
            if first_cleanup_failure is None:
                try:
                    snapshot = failure_observation.failure_snapshot(error)
                except Exception:
                    snapshot = None
                first_cleanup_failure = (error, 'cleanup-receipt', snapshot)
            evidence["success"] = False
            try:
                print("Cleanup receipt could not be recorded: " + str(error), file=sys.stderr)
            except Exception:
                pass  # Optional diagnostics must not skip the next owned cleanup phase.
    # A failed shutdown can be a CoreSimulator client crash after XCTest. A
    # successful UUID-specific delete still proves that the owned device was
    # removed. Keep the shutdown error in the receipt, but do not turn a
    # passing test into a failure when deletion and all evidence succeeded.
    if (first_cleanup_failure is not None and first_cleanup_failure[1] == 'simulator-shutdown'
            and evidence['phases'][-1]['success'] and not recording_failed and not receipt_failed):
        evidence['success'] = True
        evidence['shutdownWarning'] = 'Shutdown failed; owned Simulator delete succeeded'
        try:
            receipt.write_text(json.dumps(evidence, indent=2), encoding='utf-8')
            first_cleanup_failure = None
        except OSError as error:
            evidence['success'] = False
            first_cleanup_failure = (error, 'cleanup-receipt', failure_observation.failure_snapshot(error))
    # Delete is attempted before any extra diagnostic work for cleanup-only failures.
    if first_cleanup_failure is not None:
        error, phase, snapshot = first_cleanup_failure
        try:
            observe_first_failure(error, results, simulator, phase, run_phase=run_owned_phase, snapshot=snapshot)
        except Exception:
            pass
    return evidence["success"]


def selection_includes(selected_tests, target):
    """XCTest class/module selectors include their child test methods."""
    for selected in selected_tests:
        selected = selected.removeprefix("-only-testing:")
        if target == selected or target.startswith(selected + "/"):
            return True
    return False


def create_result_directory(results):
    """Refuse reuse while preserving and retiring any previous success receipt."""
    if results.is_dir():
        completion = results / "ui-completion.json"
        if completion.exists() or completion.is_symlink():
            completion.rename(results / ("ui-completion.previous-" + uuid.uuid4().hex + ".json"))
    results.mkdir(parents=True, exist_ok=False)


@contextmanager
def owned_ui_workspace(results):
    """Keep the body error if owned workspace finalization also fails."""
    original_error = None
    entered = False
    try:
        with tempfile.TemporaryDirectory(prefix="telemetry-offline-ui-") as directory:
            entered = True
            try:
                yield Path(directory)
            except BaseException as error:
                original_error = error
                raise
    except BaseException as cleanup_error:
        if entered and cleanup_error is not original_error:
            failure_error = original_error if original_error is not None else cleanup_error
            failure_phase = "workspace-body" if original_error is not None else "workspace-cleanup"
            try:
                observe_first_failure(failure_error, results, None, failure_phase,
                                      collect_diagnostics=False)
            except BaseException:
                pass  # Metadata must not replace the primary error or authorize more probes.
            try:
                (results / "workspace-cleanup-failure.json").write_text(json.dumps({
                    "phase": "workspace-cleanup", "errorType": type(cleanup_error).__name__,
                    "secondaryToBodyError": original_error is not None,
                    "bodyErrorType": type(original_error).__name__ if original_error is not None else None,
                }, indent=2))
            except BaseException:
                pass  # Cleanup evidence is optional and must not replace either original error.
            if original_error is not None:
                raise original_error from cleanup_error
        raise
    if original_error is not None:
        raise original_error  # A resource manager must not suppress a failed run.


def publish_ui_completion(results, group, count):
    """Publish only after all required cleanup/output; partial writes stay unpublished."""
    pending = results / (".ui-completion-pending-" + uuid.uuid4().hex + ".json")
    pending.write_text(json.dumps({"group": group, "executedTests": count, "result": "passed"}, indent=2))
    pending.replace(results / "ui-completion.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result-directory", type=Path, required=True)
    parser.add_argument("--seed-artifact", type=Path, required=True,
                        help="Qualified executable for this exact commit; no shard rebuild fallback")
    parser.add_argument("--seed-manifest-sha256", required=True,
                        help="Trusted producer job output, supplied separately from the downloaded artifact")
    parser.add_argument("--build-jobs", type=int, choices=range(1, 9),
                        help="Limit local xcodebuild compile jobs; omitted for CI's existing behavior")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--se-viewport", action="store_true",
                           help="Re-execute the two viewport tests on iPhone SE (3rd generation), iOS 27.x only")
    selection.add_argument("--group", choices=TEST_GROUPS, help="Disjoint portion of the full UI CI gate")
    selection.add_argument("--only-test", choices=["background-export-lifecycle", "active-slider-drag", "ui-clarity", "single-instant", "large-text", "recorded-history", "recorded-route", "native-save-reentry", "native-export-dismissal", "help-capture", "help-ko-landscape", "replay-speed", "analysis-sync", "seeded-picker", "setup-adapter-entry", "signal-dashboard", "profile-files", "invalid-custom-pid", "setup-replay-stop"],
                        help="Run one new native lifecycle test; default executes all twenty-five UI regressions")
    args = parser.parse_args()
    results = args.result_directory.resolve()
    create_result_directory(results)
    focused_methods = {"native-export-dismissal": "testNativeExportCancelReentryAndReplayAcrossTabs", "background-export-lifecycle": "testNativeExportBackgroundReturnCancelAndReentry", "seeded-picker": "testSeededSessionPickerSnapshotAndReadOnlyControls",
                       "active-slider-drag": "testPlayingLongSliderDragPreservesCapturedUserTarget",
                       "analysis-sync": "testSessionReplayShowsAnalysisAndSynchronizedRecordedTime",
                       "recorded-history": "testRecordedSignalHistoryContainsOnlySelectedTimePrefix",
                       "recorded-route": "testRecordedGPSRouteContainsOnlySelectedTimePrefix",
                       "invalid-custom-pid": "testInvalidHexRequestIsRejectedBeforeAnyVehicleAction",
                       "setup-replay-stop": "testSetupStopIsDisabledDuringReplay"}
    app_focused_methods = {"setup-adapter-entry": "testAdapterProfileImportAndLiveControlsAreVisible",
                           "signal-dashboard": "testSignalCatalogAddsNumericWidgetToDashboard",
                           "profile-files": "testAdapterProfileFilesExportAndImportRoundTrip"}
    selected_tests = ["-only-testing:TelemetryUITests/TelemetryUITests/" + app_focused_methods[args.only_test]] if args.only_test in app_focused_methods else ["-only-testing:TelemetryUITests/LocalizationHelpUITests/testKoreanHelpAtMaximumTextAndLandscape"] if args.only_test == "help-ko-landscape" else ["-only-testing:TelemetryUITests/OfflineReplayUITests/testRecordedPlaybackPauseSpeedAndAutomaticEnd"] if args.only_test == "replay-speed" else ["-only-testing:" + test for test in HELP_CAPTURE_TESTS] if args.only_test == "help-capture" else ["-only-testing:TelemetryUITests/OfflineReplayUITests/testNativeExportBackgroundReturnCancelAndReentry", "-only-testing:TelemetryUITests/OfflineReplayUITests/testNativeJSONCSVSaveConfirmsCompletion"] if args.only_test == "native-save-reentry" else ["-only-testing:TelemetryUITests/UIClarityUITests/testRecordedTimeAccessibilityAtLargeTextAndLandscape"] if args.only_test == "large-text" else ["-only-testing:TelemetryUITests/UIClarityUITests/testSingleInstantRecordingExplainsUnavailableTimeNavigation"] if args.only_test == "single-instant" else ["-only-testing:TelemetryUITests/UIClarityUITests"] if args.only_test == "ui-clarity" else ["-only-testing:TelemetryUITests/OfflineReplayUITests/" + focused_methods[args.only_test]] if args.only_test else [
        "-only-testing:TelemetryUITests/OfflineReplayUITests",
        "-only-testing:TelemetryUITests/TelemetryUITests/testMeasurementExportControlIsVisible",
        "-only-testing:TelemetryUITests/TelemetryUITests/testMeasurementCSVExportControlIsVisible",
        "-only-testing:TelemetryUITests/UIClarityUITests",
        "-only-testing:TelemetryUITests/DashboardEditingUITests",
        "-only-testing:TelemetryUITests/SmallViewportUIRegression",
        "-only-testing:TelemetryUITests/SmallViewportStatusUIRegression",
        "-only-testing:TelemetryUITests/LocalizationHelpUITests"]
    if args.only_test == "invalid-custom-pid":
        selected_tests = ["-only-testing:TelemetryUITests/CustomPIDUITests/testInvalidHexRequestIsRejectedBeforeAnyVehicleAction"]
    if args.only_test == "setup-replay-stop":
        selected_tests = ["-only-testing:TelemetryUITests/SetupReplaySafetyUITests/testSetupStopIsDisabledDuringReplay"]
    clarity_count = sum(test.startswith("TelemetryUITests/UIClarityUITests/") for test in TEST_GROUPS["layout"])
    expected_count = 2 if args.only_test == "native-save-reentry" else clarity_count if args.only_test == "ui-clarity" else 1 if args.only_test else FULL_UI_TEST_COUNT
    if args.only_test == "help-capture":
        selected_tests = ["-only-testing:" + test for test in HELP_CAPTURE_TESTS]
        expected_count = 2
    if args.group:
        selected_tests = ["-only-testing:" + test for test in TEST_GROUPS[args.group]]
        expected_count = len(TEST_GROUPS[args.group])
        (results / "selection.json").write_text(json.dumps({"group": args.group, "tests": TEST_GROUPS[args.group]}, indent=2))
    if args.se_viewport:
        selected_tests = ["-only-testing:" + test for test in SE_VIEWPORT_TESTS]
        expected_count = len(SE_VIEWPORT_TESTS)
        (results / "selection.json").write_text(json.dumps({
            "reexecution": "se-viewport", "repeatOf": "layout",
            "requiredDeviceType": SE_DEVICE_TYPE, "tests": SE_VIEWPORT_TESTS}, indent=2))
    root = Path(__file__).resolve().parents[1]
    toolchain = record_toolchain(results)
    simulator = None
    boot_log = None
    container = None
    bundle = None
    help_capture_enabled = any(selection_includes(selected_tests, test) for test in HELP_CAPTURE_TESTS)
    # Help captures require untransformed App sources. Export diagnostics remain
    # available in the replay group/focused test, which do not capture Help.
    export_audit_enabled = not help_capture_enabled and selection_includes(
        selected_tests, "TelemetryUITests/OfflineReplayUITests/testNativeExportCancelReentryAndReplayAcrossTabs")
    with owned_ui_workspace(results) as workspace:
        seed_artifact = private_artifact(root, args.seed_artifact.resolve(), workspace / "seed-artifact",
                                          toolchain, platform.machine(), current_commit(root),
                                          args.seed_manifest_sha256)
        fixture = workspace / "fixture"
        fixture.mkdir(mode=0o700)
        run_artifact(seed_artifact, fixture, results)
        (results / "seed-admission.json").write_text(json.dumps(seed_artifact["manifest"], indent=2))
        print("SEED ADMISSION AND FIXTURE PASS: trusted producer digest/private bytes; before Simulator", flush=True)
        staged = workspace / "source"
        stage_sources(root, staged)
        if export_audit_enabled:
            (results / "export-audit-source.json").write_text(json.dumps(export_fixture.instrument_export_sources(root, staged), indent=2))
        # Every selection containing Help captures, including the default full
        # run, binds the same recursive inventory to staged App/test sources.
        help_inputs = None
        if help_capture_enabled:
            help_inputs = help_sources.begin_capture(root, staged, current_commit(root))
            (results / "help-source-inputs-before.json").write_text(json.dumps(help_inputs, indent=2))
        failure_phase = "bootstrap"
        try:
            catalog = json.loads(output(["xcrun", "simctl", "list", "runtimes", "--json"]))
            runtime, device_type = select_ui_destination(catalog, args.se_viewport)
            selected = next(r for r in catalog["runtimes"] if r["identifier"] == runtime)
            simulator = str(uuid.UUID(output(["xcrun", "simctl", "create", "OfflineReplay-" + uuid.uuid4().hex,
                                              device_type, runtime]).strip())).upper()
            (results / "environment.json").write_text(json.dumps({**toolchain, "runtime": runtime, "runtime_version": selected["version"],
                "runtime_build": selected.get("buildversion"), "device_type": device_type,
                "simulator": simulator, "scope": "Simulator fixture only; no vehicle/GPS acquisition"}, indent=2))
            print((results / "environment.json").read_text(), flush=True)
            try:
                boot_log = OwnedSimulatorBootLog(simulator, results)
                boot_log.mark_boot_started()
            except Exception as error:
                try:
                    (results / "simulator-boot-stream-start-error.json").write_text(json.dumps({
                        "errorType": type(error).__name__, "scope": "Optional early event collection unavailable"}))
                except OSError:
                    pass
            prepare_simulator(simulator, results, boot_log=boot_log)
            failure_phase = "app-build"
            output(["xcodegen", "generate", "--spec", str(staged / "project.yml")], timeout=120)
            derived = workspace / "derived"
            base = ["xcodebuild", "-project", str(staged / "Telemetry.xcodeproj"), "-scheme", "Telemetry",
                    "-destination", "platform=iOS Simulator,id=" + simulator,
                    "-derivedDataPath", str(derived), "CODE_SIGNING_ALLOWED=NO",
                    "-parallel-testing-enabled", "NO", "-collect-test-diagnostics", "never"]
            if args.build_jobs is not None:
                base.extend(["-jobs", str(args.build_jobs)])
            if export_audit_enabled:
                base.append(export_fixture.SWIFT_CONDITION)
            run_owned_phase(base + ["build-for-testing" if help_capture_enabled else "build"], results / "build.log",
                            results / "build-process.json", SE_APP_BUILD_TIMEOUT_SECONDS if args.se_viewport else 600)
            help_run = None
            if help_capture_enabled:
                # These final app/XCTest/runner products are installed/tested as-is.
                # No rebuild or historical capture can satisfy the finish contract.
                failure_phase = "help-product-prepare"
                help_run = help_provenance.prepare_run(derived / "Build/Products", help_inputs, simulator)
                (results / "help-capture-run-before.json").write_text(json.dumps(help_run, indent=2))
            application = (derived / "Build/Products" / help_run["productsBefore"]["application"]["path"]
                           if help_run is not None else derived / "Build/Products/Debug-iphonesimulator/Telemetry.app")
            failure_phase = "app-install"
            failure_observation.observe_call(lambda: output(["xcrun", "simctl", "install", simulator,
                    str(application)], timeout=APP_INSTALL_TIMEOUT_SECONDS),
                    results, "app-install", APP_INSTALL_TIMEOUT_SECONDS)
            failure_phase = "app-container"
            container = Path(failure_observation.simctl_output(["xcrun", "simctl", "get_app_container", simulator,
                                     "local.webdashboard.Telemetry", "data"], results, failure_phase,
                                     timeout=APP_CONTAINER_TIMEOUT_SECONDS).strip())
            failure_phase = "fixture-install"
            install_fixture(fixture, container / "Library/Application Support/Telemetry")
            if args.only_test == "profile-files":
                profile_source = root / "scripts/fixtures/synthetic-profile-files.json"
                profile_bytes = profile_source.read_bytes()
                profile_json = json.loads(profile_bytes)
                if (profile_json.get("id") != "synthetic.files.roundtrip"
                        or profile_json.get("host") != "127.0.0.1"
                        or profile_json.get("schema_version") != 1):
                    raise ValueError("Profile Files test requires the exact local-only synthetic fixture")
                target = container / "Library/Application Support/Telemetry/adapter-profile.json"
                target.write_bytes(profile_bytes)
                (results / "profile-files-fixture.json").write_text(json.dumps({
                    "source": str(profile_source), "sha256": hashlib.sha256(profile_bytes).hexdigest(),
                    "target": "owned Simulator app container/Library/Application Support/Telemetry/adapter-profile.json",
                    "scope": "synthetic loopback profile; no adapter connection"
                }, indent=2))
            if export_audit_enabled:
                export_audit.install_marker(container, current_commit(root))
            bundle = results / "ReplayUI.xcresult"
            command = (help_provenance.test_command(derived / "Build/Products", help_run, bundle, selected_tests)
                       if help_run is not None else base + ["-resultBundlePath", str(bundle)] + selected_tests + ["test"])
            (results / "command.json").write_text(json.dumps(command, indent=2))
            failure_phase = "ui-test"
            try:
                with export_audit.RunnerHeartbeat(results / "runner-heartbeat.json") if export_audit_enabled else nullcontext():
                    run_owned_phase(command, results / "test.log", results / "test-process.json",
                                    1800 if args.group in {"layout", "layout-numeric"} else 1200)
            finally:
                try:
                    failure_observation.observe_ui_test_log(results / "test.log", results / "ui-test-log-observation.json")
                except Exception:
                    pass  # Optional log parsing cannot replace the original UI result or cleanup.
            failure_phase = "result-read"
            summary = json.loads(read_ui_test_summary_output(bundle, results))
            (results / "summary.json").write_text(json.dumps(summary, indent=2))
            native = results / "native-exports"
            native.mkdir()
            own_storage = container.parents[3] / "Containers/Shared/AppGroup"
            for path in own_storage.rglob("telemetry-measurements-*.*"):
                if path.suffix in (".json", ".csv"):
                    shutil.copy2(path, native / path.name)
            output(["xcrun", "xcresulttool", "export", "attachments", "--path", str(bundle),
                    "--output-path", str(results / "screenshots")], timeout=120)
            verify_summary(summary, expected_count)
            if help_inputs is not None:
                failure_phase = "help-source-verify"
                completed_inputs = help_sources.finish_capture(root, staged, help_inputs, current_commit(root))
                (results / "help-source-inputs.json").write_text(json.dumps(completed_inputs, indent=2))
                failure_phase = "help-product-verify"
                capture_run = help_provenance.finish_run(derived / "Build/Products", help_run, completed_inputs,
                    results / "screenshots", bundle, expected_capture_targets((staged / "App/AppHelpView.swift").read_text()))
                (results / "help-capture-run.json").write_text(json.dumps(capture_run, indent=2))
        except Exception as original_error:
            deadline = time.monotonic() + failure_observation.DIAGNOSTIC_BUDGET_SECONDS
            try:
                observe_first_failure(original_error, results, simulator, failure_phase,
                                      run_phase=run_owned_phase, deadline=deadline,
                                      collect_diagnostics=failure_phase != "ui-test")
            except Exception:
                pass
            if failure_phase == "ui-test":
                try:
                    collect_failed_test_results(bundle, results, deadline)
                except Exception:
                    pass  # Optional artifact/receipt errors cannot mask the native test failure.
            if simulator and failure_phase != "bootstrap":
                try:
                    capture_simulator_bootstrap_failure(simulator, results, failure_phase=failure_phase,
                                                       deadline=deadline)
                except Exception as error:
                    try:
                        print("Simulator diagnostics unavailable: " + str(error), file=sys.stderr)
                    except Exception:
                        pass
            raise
        finally:
            if simulator:
                primary_failure = sys.exc_info()[0] is not None
                cleanup_error = None
                if export_audit_enabled and container is not None:
                    try:
                        # After the original verdict/failure latch; fixed file only, bounded owned worker.
                        run_owned_phase([sys.executable, str(root / "scripts/export_dismissal_observation.py"), simulator, str(results)],
                            results / "export-audit-worker.log", results / "export-audit-worker.json", 5,
                            best_effort_recording=True, ensure_group_cleanup=True)
                    except Exception:
                        pass
                try:
                    cleaned = cleanup_simulator(simulator, results)
                except Exception as error:
                    cleaned = False
                    cleanup_error = error
                    try:
                        (results / "simulator-cleanup-error.json").write_text(json.dumps({
                            "errorType": type(error).__name__, "primaryFailurePreserved": primary_failure}))
                    except OSError:
                        pass
                finally:
                    if boot_log is not None:
                        try:
                            stream_evidence = boot_log.finalize()
                        except Exception as error:
                            stream_evidence = {"collectorCleaned": False, "errorType": type(error).__name__}
                            try:
                                (results / "simulator-boot-stream-finalize-error.json").write_text(json.dumps(stream_evidence))
                            except OSError:
                                pass
                if cleanup_error is not None and not primary_failure:
                    raise cleanup_error
                if boot_log is not None and not stream_evidence["collectorCleaned"] and not primary_failure:
                    raise RuntimeError("Owned boot event collector cleanup unresolved; see simulator-boot-stream.json")
                if not cleaned and not primary_failure:
                    raise RuntimeError("Owned Simulator cleanup failed; see simulator-cleanup.json")
    gate = "SE VIEWPORT RE-EXECUTION" if args.se_viewport else "OFFLINE REPLAY UI"
    print(f"{gate} PASS: {expected_count} executed tests, zero failures/skips; Simulator fixture, not hardware evidence", flush=True)
    publish_ui_completion(results, args.group, expected_count)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--verify-groups":
        verify_group_results(Path(sys.argv[2]))
    else:
        main()
