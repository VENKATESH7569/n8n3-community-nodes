// Finds community node packages in pasted text and compares them with n8n's
// verified list. Runs in the browser; nothing is sent anywhere.
(function (root) {
  const NAME = /(?:@[a-z0-9][a-z0-9._~-]*\/)?n8n-nodes-[a-z0-9._~-]*[a-z0-9]/gi;
  // What may follow a name: `@1.2.3`, `": "^1.2.3"`, ` 1.2.3`, ` v1.2.3`, a tab...
  const VERSION = /^(?:@|["']?\s*[:=]?\s*["']?)\s*[\^~=v]*(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]*[0-9A-Za-z])?)/;

  function parse(text) {
    const found = new Map();
    for (const m of text.matchAll(NAME)) {
      const name = m[0].toLowerCase();
      if (name === 'n8n-nodes-base') continue; // n8n's own nodes
      const rest = text.slice(m.index + m[0].length).split('\n', 1)[0];
      const version = (VERSION.exec(rest) || [])[1] || null;
      if (!found.has(name) || (!found.get(name) && version)) found.set(name, version);
    }
    return [...found].map(([name, version]) => ({ name, version }));
  }

  const base = (name) => name.split('/').pop();

  function check(item, verified) {
    const entry = Object.hasOwn(verified, item.name) ? verified[item.name] : null;
    if (!entry) {
      const same = Object.keys(verified).filter((n) => base(n) === base(item.name));
      return { ...item, status: 'unverified', same };
    }
    if (!item.version) return { ...item, status: 'unknown-version', latest: entry.latest, versions: entry.versions };
    const ok = entry.versions.includes(item.version);
    return { ...item, status: ok ? 'verified' : 'other-version', latest: entry.latest, versions: entry.versions };
  }

  const api = { parse, check, base };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.n8nCheck = api;
})(typeof self !== 'undefined' ? self : this);
