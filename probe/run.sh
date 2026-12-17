#!/usr/bin/env bash
# Installs community nodes on n8n 2.x, upgrades the same volume to n8n 3.x and
# records which packages still load. Needs Docker. Runs third-party code: use a
# throwaway machine without secrets.
#   usage: probe/run.sh <n8n 2 version> <n8n 3 version> <out.json>
set -euo pipefail
old=$1 new=$2 out=$3
image=docker.n8n.io/n8nio/n8n
packages=(n8n-nodes-evolution-api@1.0.4 n8n-nodes-palatine-speech@1.2.1 @elevenlabs/n8n-nodes-elevenlabs@0.2.4)
tmp=$(mktemp -d)
jar=$tmp/jar
base=http://127.0.0.1:5678
creds='"password":"Probe-pass-123"'
echo '[]' > "$tmp/results.json"

start() { # version volume [docker args...]
  local version=$1 volume=$2; shift 2
  docker rm -f n8n >/dev/null 2>&1 || true
  docker run -d --name n8n -p 5678:5678 -e N8N_SECURE_COOKIE=false -e N8N_DIAGNOSTICS_ENABLED=false \
    "$@" -v "$volume:/home/node/.n8n" "$image:$version" >/dev/null
  for _ in $(seq 90); do
    # While starting, n8n answers 200 with a plain text page, so look for JSON.
    curl -s $base/rest/settings | grep -q '^{' && return 0
    sleep 2
  done
  docker logs n8n | tail -40; return 1
}

login() {
  rm -f "$jar"
  curl -sf -c "$jar" -H 'content-type: application/json' -d "{\"emailOrLdapLoginId\":\"probe@example.com\",$creds}" $base/rest/login >/dev/null
}

record() { # scenario version
  sleep 5
  curl -sf -b "$jar" $base/rest/community-packages > "$tmp/list.json"
  curl -sf -b "$jar" $base/types/nodes.json > "$tmp/types.json"
  docker logs n8n > "$tmp/log.txt" 2>&1
  python3 "$(dirname "$0")/record.py" "$tmp" "$1" "$2" "${packages[@]}"
}

install() { # package@version -> http code and message
  curl -s -b "$jar" -o "$tmp/reply.json" -w '%{http_code}' -H 'content-type: application/json' \
    -d "{\"name\":\"$1\"}" $base/rest/community-packages
  echo " $(head -c 300 "$tmp/reply.json")"
}

start "$old" base
curl -sf -c "$jar" -H 'content-type: application/json' \
  -d "{\"email\":\"probe@example.com\",\"firstName\":\"P\",\"lastName\":\"P\",$creds}" $base/rest/owner/setup >/dev/null
for p in "${packages[@]}"; do echo "install on $old: $p -> $(install "$p" | cut -c1-200)"; done
record "before" "$old"
docker stop n8n >/dev/null

copy() { docker volume create "$1" >/dev/null; docker run --rm -u 0 --entrypoint sh -v base:/a -v "$1:/b" "$image:$old" -c 'cp -a /a/. /b/'; }
for v in kept explicit lost; do copy $v; done

start "$new" kept; login; record "upgrade, volume kept, variable not set" "$new"
for p in n8n-nodes-chatwoot@0.1.40 @elevenlabs/n8n-nodes-elevenlabs@0.2.4; do
  reply=$(install "$p"); echo "install on $new: $p -> $reply"
  echo "::notice title=install on $new::$p -> $reply"
done
start "$new" explicit -e N8N_UNVERIFIED_PACKAGES_ENABLED=true; login
record "upgrade, volume kept, variable set to true" "$new"

docker run --rm -u 0 --entrypoint sh -v lost:/b "$image:$old" -c 'rm -rf /b/nodes'
start "$new" lost -e N8N_REINSTALL_MISSING_PACKAGES=true; login
record "upgrade, nodes folder lost, N8N_REINSTALL_MISSING_PACKAGES=true" "$new"
docker rm -f n8n >/dev/null
mkdir -p "$(dirname "$out")"; cp "$tmp/results.json" "$out"; cat "$out"
