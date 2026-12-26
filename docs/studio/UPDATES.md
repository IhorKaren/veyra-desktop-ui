# Studio updates on Windows

Launch the portable root's `Veyra.exe`. It selects Studio on the initial run and after restart. A standalone player without the launcher, worker and embedded verification key cannot install updates.

Studio checks the latest stable release of `IhorKaren/veyra-desktop-ui` at startup. **Settings → About → Studio updates → Download updates automatically** controls background download and preparation. Turn it off for notifications only. The user chooses when to restart. After a successful upgrade, `Veyra.exe --rollback` restores the previous application if retained.

The launcher owns `app/`, `versions/`, `rollback/` and `.veyra-update/`. The default profile lives under `runtime_local/user-data-2.0.0/`. Personal NVIDIA components go under the portable root's `runtime/experimental/`, `runtime/nvidia-vfg/` and `runtime/config/`. Preserve these three directories together. Keep private components, user data and signing keys out of release assets.

## Release process

1. The upstream release watcher reports new upstream versions. Integrate and review them with the Studio changes before building. Upstream binaries cannot serve as Studio updates.
2. Use a version strictly newer than the installed three-part version. Set CMake `VEYRA_UPDATE_PUBLIC_KEY` to the same 64 lowercase hex characters used for the original installation. Leave `VEYRA_UPDATE_TEST_PORT` empty. Build `veyra_qml_ui`, `veyra_portable_launcher` and `veyra_update_worker` together.
3. Run the normal release audit for the application stage. The local helper `scripts/studio/local_stage.py` always marks its output local-only. The release signer rejects these stages.
4. Wrap the approved NVIDIA stage with `python scripts/package-portable-update.py wrap --version X.Y.Z --build BUILD --stage STAGE --output DIST`. For an AMD release, wrap a separately audited AMD stage and supply its ZIP with `--amd` when signing.
5. Sign offline using `python scripts/package-portable-update.py sign --version X.Y.Z --output DIST --nvidia DIST/Veyra-X.Y.Z-NVIDIA-win64-portable.zip --openssl OPENSSL --key KEY`. Supply a PEM file path or use `--key -` with a PEM stream from a key store and the Python cryptography package. Keep a secure backup of the signing key. DPAPI-protected files require the original Windows user profile.
6. After review, publish the ZIP and `Veyra-portable-update-v1.json` together under the fork's exact stable tag `vX.Y.Z`. A draft, prerelease or upstream URL cannot trigger installation. A missing manifest, invalid signature or incorrect package digest blocks activation.

## Local verification

Use a dedicated Ed25519 test key and a loopback port for both builds. Set `VEYRA_DISPLAY_VERSION=X.Y.Z-studio-test` and `VEYRA_UPDATE_TEST_PORT=38471`. Use fresh stage and output directories. Run `local_stage.py --stage STAGE --version X.Y.Z` for each test stage and pass `--test` to both wrap and sign. Never distribute test builds.

Run `python scripts/acceptance/smoke-portable-update.py --base BASE.zip --manifest DIST/Veyra-portable-update-v1.json --port 38471 --output NEW_DIR`. Repeat with separate output directories for `--scenario deferred --rollback`, `--scenario notify-only`, `--scenario bad-signature` and `--scenario bad-archive`. The optional `--profile` fixture copies only capture preferences and presets and checks byte equality after restart. The harness simulates consent to restart in test builds only.
