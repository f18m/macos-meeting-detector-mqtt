#!/usr/bin/env python3
"""macOS microphone-in-use checker via ioreg XML export."""

import plistlib
import subprocess
import sys


def gather_apple_secondary_audio_nodes():
    try:
        raw = subprocess.check_output(
            ["ioreg", "-a", "-c", "AppleSecondaryAudio"],
            stderr=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        raise RuntimeError("ioreg not found; macOS required")
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"ioreg failed ({exc.returncode})")

    try:
        data = plistlib.loads(raw)
    except Exception as exc:
        raise RuntimeError(f"failed to parse ioreg XML: {exc}")

    def _find_nodes(obj, target_class):
        results = []
        if isinstance(obj, dict):
            if obj.get("IOObjectClass") == target_class:
                results.append(obj)
            for v in obj.values():
                results.extend(_find_nodes(v, target_class))
        elif isinstance(obj, list):
            for item in obj:
                results.extend(_find_nodes(item, target_class))
        return results

    return _find_nodes(data, "AppleSecondaryAudio")


def is_input_device(node):
    name = node.get("device name") or node.get("IORegistryEntryName") or ""
    return any(x in str(name).lower() for x in ("input", "mic", "microphone"))


def check_running_flag(node):
    val = node.get("is running")
    if isinstance(val, bool):
        return val
    if isinstance(val, int):
        return val != 0
    if isinstance(val, str):
        return val.strip().lower() in ("yes", "true", "1")
    return False


def is_mic_in_use():
    nodes = gather_apple_secondary_audio_nodes()
    if not nodes:
        raise RuntimeError("No AppleSecondaryAudio nodes found")

    for node in nodes:
        if is_input_device(node) and check_running_flag(node):
            return True

    if any(check_running_flag(node) for node in nodes):
        return True

    return False


def main():
    try:
        in_use = is_mic_in_use()
    except Exception as exc:
        print(f"Error: {exc}")
        return 2

    print("MIC IN USE" if in_use else "MIC NOT IN USE")
    return 0


if __name__ == "__main__":
    sys.exit(main())