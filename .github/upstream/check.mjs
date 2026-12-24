import { appendFileSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const upstream = 'Likely7/Veyra-NRVideo';
const fork = 'IhorKaren/veyra-desktop-ui';
const stable = /^v?(\d+)\.(\d+)\.(\d+)$/;

function compare(a, b) {
  const [, major, minor, patch] = a.match(stable);
  const [, otherMajor, otherMinor, otherPatch] = b.match(stable);
  return major - otherMajor || minor - otherMinor || patch - otherPatch;
}

export function latestBuild(releases) {
  const release = releases
    .filter(r => !r.draft && !r.prerelease && stable.test(r.tag_name))
    .sort((a, b) => compare(b.tag_name, a.tag_name))[0];
  if (!release) throw new Error('No stable release found in the latest 100 upstream releases');

  // Replacing a package creates a new asset ID, even when the release tag is reused.
  const assets = release.assets.filter(a =>
    a.state === 'uploaded' && /\.(exe|msi|zip|7z)(\.\d+)?$|^Veyra-portable-update.*\.json$/i.test(a.name));
  if (!assets.some(a => /\.(exe|msi|zip|7z)(\.\d+)?$/i.test(a.name))) {
    throw new Error(`No packages published for ${release.tag_name}`);
  }
  return { tag: release.tag_name, id: release.id, assets: assets.map(a => a.id).sort((a, b) => a - b) };
}

export async function check(api, baseline, notify) {
  const build = latestBuild(await api(`${upstream}/releases?per_page=100`));
  const link = `https://github.com/${upstream}/releases/tag/${build.tag}`;
  const diff = compare(build.tag, baseline.tag);
  if (diff < 0) throw new Error(`Latest release ${build.tag} is older than baseline ${baseline.tag}`);
  if (!diff && build.id === baseline.id && build.assets.join() === baseline.assets.join()) {
    return `[${build.tag}](${link}) matches the tracked release and packages.`;
  }

  const title = diff ? `Review Veyra ${build.tag}` : `Review updated packages for Veyra ${build.tag}`;
  const marker = `<!-- veyra:${build.tag}:${build.id}:${build.assets.join(',')} -->`;
  if (!notify) return `${title} — ${link} (read-only check)`;
  // Use the issues endpoint directly so closed notices count and indexing delays do not matter.
  for (let page = 1; ; page++) {
    const issues = await api(`${fork}/issues?state=all&creator=github-actions%5Bbot%5D&per_page=100&page=${page}`);
    const previous = issues.find(i => !i.pull_request && i.user.login === 'github-actions[bot]' && i.body?.includes(marker));
    if (previous) return `Already reported [${build.tag}](${previous.html_url}).`;
    if (issues.length < 100) break;
  }

  const body = [
    `[Official Veyra ${build.tag} release](${link}) · [Tracked baseline](https://github.com/${fork}/blob/main/.github/upstream/baseline.json)`,
    '',
    '- [ ] Review the release notes and check for replacement packages or revised source archives.',
    '- [ ] Check the desktop UI against the matching upstream code and test capture and presets.',
    '- [ ] After adopting the release, refresh the baseline as described in the README.',
    '',
    'This check only reads release metadata. No upstream code or packages were installed.',
    marker,
  ].join('\n');
  const issue = await api(`${fork}/issues`, { title, body, assignees: ['IhorKaren'] });
  return `Opened [${title}](${issue.html_url}).`;
}

async function github(path, payload) {
  const headers = { Accept: 'application/vnd.github+json' };
  if (process.env.GITHUB_TOKEN) headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  if (payload) headers['Content-Type'] = 'application/json';
  const response = await fetch(`https://api.github.com/repos/${path}`, {
    headers, method: payload ? 'POST' : 'GET', body: JSON.stringify(payload),
    signal: AbortSignal.timeout(30000), redirect: 'error',
  });
  if (!response.ok) throw new Error(`GitHub ${response.status} for ${path}`);
  return response.json();
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const mode = process.argv[2];
  if (mode === '--snapshot') {
    console.log(JSON.stringify(latestBuild(await github(`${upstream}/releases?per_page=100`)), null, 2));
  } else {
    const notify = mode === '--notify';
    if (notify && (process.env.GITHUB_REPOSITORY !== fork || process.env.GITHUB_REF !== 'refs/heads/main')) {
      throw new Error('Notifications are restricted to the desktop fork on main');
    }
    const baseline = JSON.parse(readFileSync(new URL('./baseline.json', import.meta.url), 'utf8'));
    const summary = await check(github, baseline, notify);
    console.log(summary);
    if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, summary + '\n');
  }
}
