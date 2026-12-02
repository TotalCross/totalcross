#!/usr/bin/env python3
# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

"""Validate native long-constant probe output against independent Python integers."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys


LONG_VALUES = (
    -(1 << 63), -2147483649, -2147483648, -2147483647,
    -131073, -131072, -131071, -32769, -32768, -32767, -1, 0, 1,
    32767, 32768, 32769, 65535, 65536, 65537,
    131071, 131072, 131073, 2147483647, 2147483648, 2147483649,
    9007199254740991, 9007199254740992, 9007199254740993, (1 << 63) - 1,
)
RUNTIME_VALUES = (-32769, -32768, -32767, 32767, 32768, 32769, 65535, 65536, 65537)
INSTANCE_VALUES = (32767, 32768, 32769, 65535, 65536, 65537, -(1 << 63), (1 << 63) - 1)
INT_VALUES = (-(1 << 31), -32769, -32768, -32767, -1, 0, 1,
              32767, 32768, 32769, 65535, 65536, 65537, (1 << 31) - 1)
DOUBLE_VALUES = ("0.5", "32768.0", "65536.0", "-12345.25")


def expected_values():
    values = {
        "static.constant": 32768,
        "static.scalar": 32768,
        "instance.scalar": 32768,
        "local.scalar": 32768,
        "parameter.direct": 32768,
        "return.literal": 32768,
        "arithmetic": 9007199254740993,
    }
    for index, value in enumerate(LONG_VALUES):
        values["static.array[%d]" % index] = value
        values["parameter.array[%d]" % index] = value
    for index, value in enumerate(INSTANCE_VALUES):
        values["instance.array[%d]" % index] = value
    for index, value in enumerate(RUNTIME_VALUES):
        values["runtime.array[%d]" % index] = value
    for index, value in enumerate(INT_VALUES):
        values["int.array[%d]" % index] = value
    for index, value in enumerate(DOUBLE_VALUES):
        values["double.array[%d]" % index] = value
    return values


def is_affected_immediate(key, expected):
    if not 32768 <= expected <= 65536:
        return False
    return (key in ("static.scalar", "instance.scalar")
            or key.startswith("static.array[")
            or key.startswith("instance.array[")
            or key.startswith("runtime.array[")
            or key.startswith("parameter.array["))


def double_bits_as_long(value):
    return struct.unpack(">Q", struct.pack(">d", float(value)))[0]


def load_output(path):
    values = {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("LC|"):
            continue
        parts = line.split("|", 2)
        if len(parts) != 3 or not parts[1]:
            raise ValueError("malformed probe line: " + line)
        key, value = parts[1], parts[2].strip()
        if key in values:
            raise ValueError("duplicate probe key: " + key)
        values[key] = value
    return values


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--sdk-jar", required=True)
    parser.add_argument("--expect", choices=("baseline", "candidate"), required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    observed = load_output(args.log)
    expected = expected_values()
    missing = sorted(set(expected) - set(observed))
    extra = sorted(set(observed) - set(expected))
    if missing or extra:
        raise ValueError("probe keys differ: missing=%s extra=%s" % (missing, extra))

    mismatches = []
    for key, wanted in expected.items():
        got = observed[key]
        if key.startswith("double.array["):
            equal = float(got) == float(wanted)
        else:
            equal = int(got) == wanted
        if equal:
            continue
        predicted = (double_bits_as_long(wanted)
                    if isinstance(wanted, int) and is_affected_immediate(key, wanted)
                    else None)
        if args.expect == "baseline" and predicted is not None and int(got) == predicted:
            mismatches.append({"key": key, "expected": str(wanted), "observed": got,
                               "observedHex": "0x%016x" % int(got), "kind": "predicted-double-bits"})
        else:
            raise ValueError("%s: expected %s, got %s" % (key, wanted, got))

    if args.expect == "candidate":
        if mismatches:
            raise ValueError("candidate must preserve every exact long value")
        outcome = "candidate_exact"
    else:
        required = {"static.scalar", "static.array[14]", "runtime.array[4]"}
        failed_keys = {item["key"] for item in mismatches}
        if not required.issubset(failed_keys):
            raise ValueError("baseline did not reproduce affected sites: missing %s" %
                             sorted(required - failed_keys))
        if not any(item["observedHex"] == "0x40e0000000000000" for item in mismatches):
            raise ValueError("baseline did not produce historical 32768.0 bit pattern")
        outcome = "baseline_defect_reproduced"

    summary = {
        "status": "pass",
        "expectation": args.expect,
        "outcome": outcome,
        "observedHistorical32768Bits": "0x40e0000000000000" if args.expect == "baseline" else None,
        "predictedBaselineMismatches": mismatches,
        "comparedValueCount": len(expected),
        "sdkJarSha256": sha256(args.sdk_jar),
        "probeLogSha256": sha256(args.log),
    }
    Path(args.output).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as failure:
        print("long-constant native output validation failed: " + str(failure), file=sys.stderr)
        sys.exit(1)
