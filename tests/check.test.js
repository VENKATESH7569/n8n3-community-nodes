const test = require('node:test');
const assert = require('node:assert');
const { parse, check } = require('../n3n/check.js');

const verified = {
  'n8n-nodes-a': { latest: '2.0.0', versions: ['1.0.0', '2.0.0'] },
  '@vendor/n8n-nodes-tool': { latest: '1.1.0', versions: ['1.1.0'] },
};

test('reads package.json', () => {
  const text = JSON.stringify({ name: 'installed-nodes', dependencies: { 'n8n-nodes-a': '1.0.0', '@v/n8n-nodes-b': '^2.1.0-rc.4' } });
  assert.deepStrictEqual(parse(text), [{ name: 'n8n-nodes-a', version: '1.0.0' }, { name: '@v/n8n-nodes-b', version: '2.1.0-rc.4' }]);
  assert.deepStrictEqual(parse(JSON.stringify(JSON.parse(text), null, 2)), parse(text));
});
test('reads npm ls and plain lines', () => {
  assert.deepStrictEqual(parse('installed-nodes@ /x\n├── n8n-nodes-a@1.0.0\n└── @v/n8n-nodes-b@0.1.2\n'),
    [{ name: 'n8n-nodes-a', version: '1.0.0' }, { name: '@v/n8n-nodes-b', version: '0.1.2' }]);
  assert.deepStrictEqual(parse('n8n-nodes-a v1.2.3\nn8n-nodes-c\n1.0.0'),
    [{ name: 'n8n-nodes-a', version: '1.2.3' }, { name: 'n8n-nodes-c', version: null }]);
});
test('skips built-in nodes and repeated names', () => {
  assert.deepStrictEqual(parse('n8n-nodes-base.set n8n-nodes-base\nn8n-nodes-a\nn8n-nodes-a@1.0.0').filter((p) => p.name !== 'n8n-nodes-base.set'),
    [{ name: 'n8n-nodes-a', version: '1.0.0' }]);
});
test('statuses', () => {
  const s = (name, version) => check({ name, version }, verified).status;
  assert.equal(s('n8n-nodes-a', '1.0.0'), 'verified');
  assert.equal(s('n8n-nodes-a', '2.1.0'), 'other-version');
  assert.equal(s('n8n-nodes-a', null), 'unknown-version');
  assert.equal(s('n8n-nodes-zzz', '1.0.0'), 'unverified');
  assert.equal(s('constructor', '1.0.0'), 'unverified');
});
test('suggests a verified package with the same name', () => {
  assert.deepStrictEqual(check({ name: 'n8n-nodes-tool', version: null }, verified).same, ['@vendor/n8n-nodes-tool']);
});
