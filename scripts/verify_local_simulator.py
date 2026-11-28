"""Read-only admission check for reusing exactly one local iOS Simulator."""

import argparse
import json
import subprocess


def observe_simulators(run):
    devices = run(
        ["xcrun", "simctl", "list", "devices", "booted", "-j"],
        capture_output=True, text=True, timeout=10,
    )
    if devices.returncode:
        raise ValueError("Could not query booted Simulators")

    catalog = json.loads(devices.stdout)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("devices"), dict):
        raise ValueError("Malformed Simulator device catalog")

    booted = []
    for runtime, entries in catalog["devices"].items():
        if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
            raise ValueError("Malformed Simulator device catalog")
        for device in entries:
            if device.get("state") == "Booted":
                if not all(isinstance(device.get(key), str) and device[key] for key in ("name", "udid")):
                    raise ValueError("Booted Simulator identity unavailable")
                booted.append({"udid": device["udid"], "name": device["name"], "runtime": runtime})

    processes = run(["pgrep", "-x", "launchd_sim"], capture_output=True, text=True, timeout=10)
    pids = processes.stdout.split()
    if processes.returncode not in (0, 1) or bool(pids) != (processes.returncode == 0):
        raise ValueError("Could not query Simulator runtime processes")
    if any(not pid.isascii() or not pid.isdigit() or int(pid) == 0 for pid in pids):
        raise ValueError("Malformed Simulator runtime process output")
    return booted, len(pids)


def main(argv=None, *, run=subprocess.run):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-udid", help="Refuse a different booted Simulator")
    args = parser.parse_args(argv)
    result = {"scope": "local-simulator-admission"}
    try:
        booted, process_count = observe_simulators(run)
        result.update(bootedDeviceCount=len(booted), runtimeProcessCount=process_count)
        if len(booted) != 1 or process_count != 1:
            raise ValueError("Expected one booted Simulator and one launchd_sim process")
        device = booted[0]
        if args.expected_udid and device["udid"].casefold() != args.expected_udid.casefold():
            raise ValueError("Booted Simulator does not match the expected UDID")
    except (OSError, subprocess.TimeoutExpired):
        result.update(status="BLOCKED", reason="Simulator observation unavailable or timed out")
    except ValueError as error:
        result.update(status="BLOCKED", reason=str(error))
    else:
        result.update(status="PASS", simulator=device)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
