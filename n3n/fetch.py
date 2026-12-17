"""Download n8n's list of verified community nodes and the most used packages on npm.

Standard library only. Writes data/verified.json and data/popular.json.
"""
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

VERIFIED_API = "https://api.n8n.io/api/community-nodes"
NPM_SEARCH = "https://registry.npmjs.org/-/v1/search"
KEYWORD = "keywords:n8n-community-node-package"
DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
FIELDS = ["packageName", "npmVersion", "isOfficialNode", "nodeVersions", "displayName"]


def get_json(url, tries=5):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "n8n3-community-nodes"})
            with urllib.request.urlopen(req, timeout=60) as res:
                return json.load(res)
        except (OSError, ValueError):
            if attempt == tries - 1:
                raise
            time.sleep(5 * 2 ** attempt)


def verified_rows(get=get_json):
    """One row per node type; a package with three nodes has three rows."""
    rows, page = [], 1
    while True:
        query = [(f"fields[{i}]", f) for i, f in enumerate(FIELDS)]
        query += [("pagination[page]", page), ("pagination[pageSize]", 100), ("sort", "id:asc")]
        body = get(VERIFIED_API + "?" + urllib.parse.urlencode(query))
        rows += [r["attributes"] for r in body["data"]]
        info = body["meta"]["pagination"]
        if page >= info["pageCount"]:
            # A missing row would show up as a wrong "not verified".
            if len(rows) != info["total"]:
                raise ValueError(f"got {len(rows)} rows of {info['total']}")
            return rows
        page += 1


def group(rows):
    """{package: {"latest": version, "versions": [...], "official": bool, "nodes": [...]}}

    n8n accepts the current version of an entry plus everything in `nodeVersions`
    (see selectVettedVersion in n8n's community-node-types-utils.ts).
    """
    out = {}
    for row in rows:
        name, latest = row.get("packageName"), row.get("npmVersion")
        if not name or not latest:
            continue
        entry = out.setdefault(
            name, {"latest": latest, "versions": set(), "official": False, "nodes": set()})
        entry["latest"] = max(entry["latest"], latest, key=version_key)
        entry["versions"].add(latest)
        entry["versions"].update(
            v["npmVersion"] for v in row.get("nodeVersions") or [] if v.get("npmVersion"))
        entry["official"] |= bool(row.get("isOfficialNode"))
        if row.get("displayName"):
            entry["nodes"].add(row["displayName"].strip())
    for entry in out.values():
        entry["versions"] = sorted(entry["versions"], key=version_key)
        entry["nodes"] = sorted(entry["nodes"])
    return dict(sorted(out.items()))


def version_key(version):
    core, _, pre = version.partition("+")[0].partition("-")
    numbers = [int(p) if p.isdigit() else 0 for p in core.split(".")]
    return (numbers + [0, 0, 0])[:3], pre == "", pre


def popular(pages=8, get=get_json):
    """Most relevant packages by npm's own ranking, then sorted by weekly downloads."""
    out = {}
    for page in range(pages):
        query = urllib.parse.urlencode({"text": KEYWORD, "size": 250, "from": page * 250})
        body = get(f"{NPM_SEARCH}?{query}")
        for obj in body["objects"]:
            pkg = obj["package"]
            out[pkg["name"]] = {
                "name": pkg["name"],
                "version": pkg["version"],
                "weekly": (obj.get("downloads") or {}).get("weekly", 0),
                "description": (pkg.get("description") or "")[:160],
            }
    return sorted(out.values(), key=lambda p: (-p["weekly"], p["name"])), body["total"]


def changes(old, new, today):
    """Packages that entered or left the verified list, newest first."""
    out = [{"date": today, "package": n, "type": "verified", "version": new[n]["latest"]}
           for n in new if n not in old]
    out += [{"date": today, "package": n, "type": "removed", "version": old[n]["latest"]}
            for n in old if n not in new]
    return sorted(out, key=lambda e: (e["type"], e["package"]))


def read(name, default):
    path = DATA / name
    return json.loads(path.read_text()) if path.is_file() else default


def main():
    verified = group(verified_rows())
    if len(verified) < 1000:
        sys.exit(f"only {len(verified)} verified packages: refusing to overwrite the data")
    rows, total = popular()
    if len(rows) < 1000:
        sys.exit(f"only {len(rows)} npm packages: refusing to overwrite the data")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    DATA.mkdir(exist_ok=True)
    before = read("verified.json", {"packages": verified})["packages"]
    events = changes(before, verified, today) + read("events.json", [])
    for name, body in (
        ("events.json", events[:300]),
        ("verified.json", {"date": today, "source": VERIFIED_API, "packages": verified}),
        ("popular.json", {"date": today, "npm_total": total, "packages": rows}),
    ):
        (DATA / name).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(verified)} verified packages, {len(rows)} of {total} npm packages")


if __name__ == "__main__":
    main()
