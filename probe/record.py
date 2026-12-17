"""Add one scenario to results.json: which packages are listed and whether their nodes load."""
import json
import pathlib
import re
import sys


def summarise(listing, types, packages):
    installed = {p["packageName"]: p for p in listing}
    names = [t["name"] for t in types]
    out = {}
    for spec in packages:
        name, _, version = spec.rpartition("@")
        row = installed.get(name)
        out[name] = {
            "version": row["installedVersion"] if row else version,
            "listed": bool(row),
            "failed_loading": bool(row and row.get("failedLoading")),
            "node_types": sum(n.startswith(name + ".") for n in names),
        }
    return out


def main(folder, scenario, version, *packages):
    folder = pathlib.Path(folder)
    listing = json.loads((folder / "list.json").read_text())
    result = summarise(listing.get("data", listing),
                       json.loads((folder / "types.json").read_text()), packages)
    log = [re.sub(r"\x1b\[[0-9;]*m", "", line)[:300]
           for line in (folder / "log.txt").read_text(errors="replace").splitlines()
           if re.search(r"communit|unverified|missing|reinstall|skipping package", line, re.I)]
    path = folder / "results.json"
    rows = json.loads(path.read_text())
    rows.append({"scenario": scenario, "n8n": version, "packages": result, "log": log[:12]})
    path.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"::notice title={scenario} ({version})::"
          + " | ".join(f"{k} listed={v['listed']} failed={v['failed_loading']} types={v['node_types']}"
                       for k, v in result.items())
          + (" || log: " + " / ".join(log[:4]) if log else ""))


if __name__ == "__main__":
    main(*sys.argv[1:])
