"""Print the newest stable n8n 2.x and 3.x releases, one per line."""
import os
import re
import urllib.request
import json

from .fetch import version_key

URL = "https://api.github.com/repos/n8n-io/n8n/releases?per_page=100"


def newest(releases):
    found = {}
    for rel in releases:
        m = re.fullmatch(r"n8n@((\d+)\.\d+\.\d+)", rel["tag_name"])
        if m and not rel["prerelease"] and m[2] in "23":
            found.setdefault(m[2], []).append(m[1])
    return [max(found[major], key=version_key) for major in "23"]


if __name__ == "__main__":
    request = urllib.request.Request(URL, headers={"User-Agent": "n8n3-community-nodes"})
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(request, timeout=60) as res:
        print(*newest(json.load(res)), sep="\n")
