import assert from 'node:assert/strict';
import test from 'node:test';
import { check, latestBuild } from './check.mjs';

const asset = (id, name = 'Veyra-NVIDIA-win64-portable.zip') => ({ id, name, state: 'uploaded' });
const release = { tag_name: 'v2.2.6', id: 1, assets: [asset(11), asset(3, 'Setup.exe')] };
const baseline = { tag: 'v2.2.6', id: 1, assets: [3, 11] };

test('selects the highest stable version numerically, ignoring draft, preview and source releases', () => {
  const build = latestBuild([
    { ...release, tag_name: 'v3.0.0', draft: true },
    { ...release, tag_name: 'v2.9.0', prerelease: true },
    { ...release, tag_name: 'v2.2.11-sources' },
    { ...release, tag_name: 'v2.2.9' },
    { ...release, tag_name: 'v2.2.10' }, release,
  ]);
  assert.equal(build.tag, 'v2.2.10');
});

test('a reordered package list and an extra image cause no issue calls', async () => {
  const api = async path => {
    assert.equal(path, 'Likely7/Veyra-NRVideo/releases?per_page=100');
    return [{ ...release, assets: [...release.assets, asset(12, 'chart.png')] }];
  };
  assert.match(await check(api, baseline, true), /matches/);
});

test('a new tag is visible in read-only mode without writing anything', async () => {
  const api = async (path, body) => {
    assert.equal(body, undefined);
    return [{ ...release, tag_name: 'v2.2.7' }];
  };
  assert.match(await check(api, baseline, false), /Review Veyra v2.2.7/);
});

test('replaced assets and new versions each get a single notice, including after closure', async () => {
  const issues = [];
  let current = { ...release, assets: [asset(12)] };
  const api = async (path, payload) => {
    if (payload) {
      assert.equal(path, 'IhorKaren/veyra-desktop-ui/issues');
      assert.deepEqual(payload.assignees, ['IhorKaren']);
      const notice = { ...payload, state: 'closed', user: { login: 'github-actions[bot]' }, html_url: 'test' };
      issues.push(notice);
      return notice;
    }
    if (path.startsWith('Likely7/')) return [current];
    assert.match(path, /issues\?state=all/);
    return issues;
  };
  assert.match(await check(api, baseline, true), /updated packages/);
  assert.match(await check(api, baseline, true), /Already reported/);
  current = { ...current, tag_name: 'v2.3.0', id: 2 };
  assert.match(await check(api, baseline, true), /Review Veyra v2.3.0/);
  assert.match(await check(api, baseline, true), /Already reported/);
  assert.equal(issues.length, 2);
});

test('missing, incomplete or older releases fail visibly', async () => {
  assert.throws(() => latestBuild([]), /No stable/);
  assert.throws(() => latestBuild([{ ...release, assets: [] }]), /No packages/);
  await assert.rejects(check(async () => [{ ...release, tag_name: 'v2.2.5' }], baseline, true), /older/);
});
