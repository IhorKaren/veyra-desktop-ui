# Tracking Veyra releases

Use **Actions → Check Veyra releases → Run workflow** on `main` to run the same
check as the daily schedule. The run summary links to the official release or
an existing notice. The workflow can read code and write issues. It cannot
push changes. Notifications follow the assignee's GitHub settings.

The checker selects the highest stable `vX.Y.Z` or `X.Y.Z` among the 100 most
recent releases from [Likely7/Veyra-NRVideo](https://github.com/Likely7/Veyra-NRVideo/releases).
It ignores drafts, prereleases, separate source tags and images. It compares
the release ID and the sorted IDs of uploaded installers, archives, split ZIPs
and portable update manifests against [baseline.json](baseline.json).
Replacing a package gives it a new ID even if the version stays the same.
Opening and then closing a notice acknowledges that exact build. A replacement
under the same tag can still trigger another notice. The monitor only checks
release metadata. It does not establish UI compatibility.

## Local checks

Run from the repository root with Node.js 22 or later. The tests use local
fixtures. The other commands query GitHub without opening issues.

```sh
node --test .github/upstream/check.test.mjs
node .github/upstream/check.mjs
node .github/upstream/check.mjs --snapshot
```

After adopting a release, confirm that the snapshot matches the build you
tested. Copy the JSON into `baseline.json` and commit it with the update.
To review a reissue, check the release notes for revised source archives
before relying on the original tag.

[GitHub can suspend the schedule](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)
after 60 days of inactivity in a public repository. Re-enable it from the
workflow page if needed.
