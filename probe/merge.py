"""Keep only the expected fields of a probe result and write data/probe.json.

The probe machine ran third-party code, so nothing else in its file is trusted.
"""
import json
import pathlib
import re
import sys
import time

SCENARIOS = ("before", "kept", "explicit", "lost")
NAME = re.compile(r"(@[a-z0-9._-]+/)?n8n-nodes-[a-z0-9._-]+")
VERSION = re.compile(r"\d+\.\d+\.\d+[0-9A-Za-z.+-]*")


def version(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError(f"bad version: {value!r}")
    return value


def clean(rows):
    out = {}
    for row in rows:
        if row["scenario"] not in SCENARIOS:
            raise ValueError("unknown scenario")
        packages = {}
        for name, p in row["packages"].items():
            if not NAME.fullmatch(name):
                raise ValueError("bad package name")
            packages[name] = {"version": version(p["version"]),
                              "loads": not p["failed_loading"] and int(p["node_types"]) > 0}
        out[row["scenario"]] = {"n8n": version(row["n8n"]), "packages": packages}
    if set(out) != set(SCENARIOS):
        raise ValueError("missing scenarios")
    if not all(p["loads"] for p in out["before"]["packages"].values()):
        raise ValueError("a package did not load before the upgrade: the probe proves nothing")
    return out


if __name__ == "__main__":
    result = {"date": time.strftime("%Y-%m-%d", time.gmtime()),
              "scenarios": clean(json.loads(pathlib.Path(sys.argv[1]).read_text()))}
    pathlib.Path("data/probe.json").write_text(json.dumps(result, indent=1) + "\n")
