#!/usr/bin/env python3

import json
import sys
import time
import subprocess
from pathlib import Path

GPU = Path("/sys/bus/pci/devices/0000:01:00.0")

GREEN = "#88DD99"
YELLOW = "#E5C07B"
BLUE = "#88BBFF"
RED = "#FF6666"
ORANGE = "#FF9966"
GRAY = "#999999"

profile_cache = "?"
profile_updated = -float("inf")


def read_file(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def block(text, color):
    return {
        "full_text": text,
        "color": color,
        "separator": True,
        "separator_block_width": 12
    }


def gpu_status():
    status = read_file(GPU / "power/runtime_status")
    state = read_file(GPU / "power_state")

    if status == "suspended" and state == "D3cold":
        return block("RTX: OFF", GREEN)

    if status == "suspended":
        return block("RTX: SLEEP", GREEN)

    if status == "active" and state == "D0":
        return block("RTX: ON", YELLOW)

    if status == "active" and state == "D3cold":
        return block("RTX: CHECK", RED)

    return block("RTX: " + (state or "?"), GRAY)


def cpu_temperature():
    for hwmon in Path("/sys/class/hwmon").glob("hwmon*"):
        if read_file(hwmon / "name") != "coretemp":
            continue

        for label in hwmon.glob("temp*_label"):
            if not read_file(label).startswith("Package id"):
                continue

            sensor = label.with_name(
                label.name.replace("_label", "_input")
            )

            try:
                temp = int(read_file(sensor)) / 1000
            except ValueError:
                continue

            if temp >= 90:
                color = RED
            elif temp >= 80:
                color = YELLOW
            else:
                color = BLUE

            return block(f"CPU: {temp:.0f}°C", color)

    return block("CPU: ?", GRAY)


def tlp_profile():
    global profile_cache, profile_updated

    now = time.monotonic()

    if now - profile_updated >= 10:
        profile_updated = now
        profile_cache = "?"

        try:
            result = subprocess.run(
                ["tlp-stat", "-s"],
                capture_output=True,
                text=True,
                timeout=3
            )

            for line in result.stdout.splitlines():
                if line.strip().startswith("TLP profile"):
                    profile_cache = (
                        line.split("=", 1)[1]
                        .strip()
                        .split("/")[-1]
                        .split()[0]
                    )
                    break

        except (OSError, subprocess.TimeoutExpired):
            pass

    colors = {
        "SAV": GREEN,
        "BAL": YELLOW,
        "PRF": ORANGE
    }

    return block(
        "TLP: " + profile_cache,
        colors.get(profile_cache, GRAY)
    )


for line in sys.stdin:
    data = line.strip()
    prefix = ""

    if data.startswith(","):
        prefix = ","
        data = data[1:].strip()

    try:
        blocks = json.loads(data)
    except ValueError:
        print(line, end="", flush=True)
        continue

    if isinstance(blocks, list):
        extra = [
            gpu_status(),
            cpu_temperature(),
            tlp_profile()
        ]

        print(
            prefix + json.dumps(extra + blocks),
            flush=True
        )
    else:
        print(line, end="", flush=True)
