#!/usr/bin/env python3
"""Runs hire_signal.py against hire_signal_cases.json. Run: python3 test_hire_signal.py"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from hire_signal import _parse_time, assess  # noqa: E402

cases = json.loads((pathlib.Path(__file__).parent / "hire_signal_cases.json").read_text(encoding="utf-8"))
failed = 0
for c in cases:
    r = assess(c["job"], _parse_time(c["now"]))
    text = " | ".join(r["dead"] + r["warnings"] + r["positives"] + r["notes"])
    problems = []
    if r["verdict"] != c["expect"]["verdict"]:
        problems.append(f"verdict {r['verdict']} ({r['score']}), expected {c['expect']['verdict']}")
    problems += [f"missing '{s}'" for s in c["expect"].get("contains", []) if s not in text]
    problems += [f"unexpected '{s}'" for s in c["expect"].get("absent", []) if s in text]
    if problems:
        failed += 1
        print(f"FAIL {c['name']}: {'; '.join(problems)}\n     got: {text}")
    else:
        print(f"ok   {c['name']} -> {r['verdict']} {r['score']}")
print(f"\n{len(cases) - failed}/{len(cases)} passed")
sys.exit(1 if failed else 0)
