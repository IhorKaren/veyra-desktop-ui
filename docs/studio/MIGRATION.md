# Veyra Studio desktop migration

**Current state** · The source inventory covers 60 workflows. Studio integrates the desktop shell, workspace, output commands, picture comparison, parameter resets, status strip and appearance controls. Existing pages and dialogs still own feature-specific settings. The Qt components and the native preset engine have separate tests. End-to-end Windows acceptance is outstanding.

**Original inventory baseline** · [Likely7/Veyra-NRVideo v2.2.6](https://github.com/Likely7/Veyra-NRVideo/tree/c1f37dad1611def4bb9c6b5d4c31aa4727779ef7), fork base `b87c5ecd`. The initial fork tracked releases before the Studio UI work began. Upstream already removed startup music in this release. Keep the animation and reduced-motion preferences independent of audio.

## Studio on Veyra 2.2.7

The code now includes [upstream 2.2.7](https://github.com/Likely7/Veyra-NRVideo/releases/tag/v2.2.7). Online video is the sixteenth Settings section. The pinned inventory below records the earlier migration baseline.

The Studio launcher selects the desktop workspace. The original interface remains available by running the player executable directly without `--studio-ui`. See [Studio updates](UPDATES.md) for the managed layout and release procedure.

Studio remembers the selected List preset and its reset values in the profile. Reopening restores the edited session without reapplying the preset. An explicit startup preset takes precedence. The inactive comparison slot stays local to the session. Run `veyra_enhancement_hotkey_tests.exe NEW_DIRECTORY --studio-ui` with a fresh absolute directory to check selection, manual adjustments, source changes, duplicate presets, renaming and deletion.

## Read the inventory

[features.tsv](features.tsv) is the editable map of 60 workflows. Each row names the original operations, proposed destination, stage, source files and an acceptance check. A stage means planned ownership. It does not indicate that the feature has shipped.

Generate a standalone searchable catalog from the repository root with Python 3.10+ and Git. The pinned Git object must be available.

```powershell
python -B scripts/studio/inventory.py --out <report-directory>
```

Open `Veyra-Inventory.html`. Start at **Flows**. Use **Files** to find every planned destination for a component. Use **All** to trace an option across UI labels, code, shortcuts and stored keys. Source links point to the selected upstream revision. The generated file has no external dependencies.

| Index | Pinned source coverage | How to use it |
| --- | --- | --- |
| Files | 139 QML files and 6 JS helpers under `qml/` | A new, missing or ambiguous component fails generation until its owner is reviewed. |
| Settings | 15 sections, 469 section and text entries | Entries include labels, choices, hints, buttons and status messages. Navigation labels are under UI text. |
| UI text | 2,695 other localized source lines | Includes component dialogs, messages and help. Values on the same line are grouped. |
| Shortcuts and Key bindings | 35 customizable actions and 31 reserved or literal entries | Compare stored user overrides with defaults and check context-specific collisions. |
| Preferences | 122 literal keys or references | Review ranges, flags and validators together with state on the bridge. |
| Engine | 11 effect types and 9 frame generation backends | Declarations include conditional features. Preserve the availability checks in the current build. |
| Properties and Methods | 621 Qt properties and 386 invokable declarations across 13 headers | Includes telemetry and internal operations. Inspect callers and write paths before replacing a control. |
| Selectors and CLI | 1,096 QML object name occurrences and 36 entry-point switches | Keep automation names, overlay hit regions, diagnostics and launch behavior working. |

Counts overlap. The static index covers the original Qt desktop UI, including optional modules. Computed values, device negotiation, translations produced in C++ and states visible only at runtime require separate verification. The inventory does not certify every driver, plugin, network service or engine path.

## Architecture and guardrails

- Keep [Main.qml](../../qml/Veyra/Main.qml) in charge of the window, lifecycle, page history, dialog host, controllers and native video geometry. Keep the original C++ bridge, renderer, capture and audio paths. A UI change must not instantiate another decoder, start a second stream or move frames through a web view.
- Bind each control to the existing model and its validation, capability and error states. Feed changes back through the same original handlers. Preserve per-instance identity when layers move. Keep existing object names where possible.
- Maintain one source of truth for the video rectangle. Respect `videoHost`, popup `videoCover` regions, controller insets, masks, DPI and fullscreen transitions. Handle the first frame before layout settles. Never draw the UI into recorded, exported or virtual camera pixels.
- Keep Studio copy in English. Preserve language selection, keyboard navigation, focus trapping, accessible names and reduced motion for original screens. Keep the original route until its replacement passes the corresponding row checks.
- Keep layout state separate from image presets. Preserve the current `.vpreset` content flags for chain, color, frame generation, audio and optical flow. Use copies and a disposable profile for compatibility checks. No migrations of personal data on startup.
- Opt in with `--studio-ui` in a build containing both the QML and the updated C++ bridge. Omit the flag for the original controls. This switch shares the active data directory. Use a disposable profile for integration testing.

## Delivery sequence

| Stage | Workflows | Implementation and exit criteria |
| --- | ---: | --- |
| S0 · Baseline | All 60 | Map UI sources to destinations and tests. Regenerate the catalog and review all changed entries after each upstream update. |
| S1 · Window and controls | 6 | Persistent title bar, window actions, original menu commands, compact controls and focus behavior. Verify resize, minimize, restore, close confirmation, two monitors, DPI and shortcuts before marking complete. |
| S2 · Sources and workspace | 16 | Integrate collapsible left rail, right inspector, bottom dock with right docking, transport, preview framing and source actions. Preserve separate Cinema and fullscreen controls. Verify all hidden states, audio and capture reconnect. |
| S3 · Processing and presets | 20 | Move the hideable chain, List and Node editors, effects, color, HDR, original comparison and preset library. Add reset and A/B as described below. Verify partial preset round trips and unsupported combinations. |
| S4 · Measurements and output | 8 | Connect FPS, processing time and GPU usage to live data, then diagnostics, capture outputs, virtual camera and export. Compare real files, counters and frame pacing on equivalent inputs. |
| S5 · Settings and integrations | 10 | Finish the 15 sections, remote sources, controllers, overlays and updates. Test absent modules, failure recovery, sign-in cancellation and saved preferences. |
| S6 · Acceptance | All 60 | Collect one result for each applicable row in both modes. Document unavailable features and upstream failures separately. Verify rollback, package isolation and update routing before considering a release. |

### Workspace integration

1. [StudioLayout.qml](../../qml/Veyra/StudioLayout.qml) owns session state for the sources rail, inspector, and effect chain. It fits the available width after subtracting the controller inset. View → Restore Studio layout resets visibility, size and placement.
2. [StudioWorkspace.qml](../../qml/Veyra/StudioWorkspace.qml) and [ProPage.qml](../../qml/Veyra/ProPage.qml) share one video rectangle. Original source dialogs and parameter editors receive the same actions. The Tools menu offers screenshots, recording, replay, virtual camera, Auto tune and Node editor. Below 700 logical pixels these actions move into File. View → Original controls restores the upstream header and detailed meters.
3. Verify the highest-priority route with a test source, then a dedicated device session. Open capture, choose format and color interpretation, select audio, apply a copy of a preset, adjust a value and restore the window after fullscreen. Check transport, video bounds and overlay clipping after every dock change.

### Studio pages and dialogs

Studio styles the original page and dialog components in place. The 16 Settings sections retain their capability checks and deep links. The navigation rail switches to icons with tooltips on narrow windows. Keyboard navigation keeps the selection visible. Appearance groups preset colors with HEX entry, and section headings separate long option lists.

Home adapts to one, two or three columns. The optional Studio intro uses a skippable 280 ms fade. Source and pairing dialogs, the preset manager, Export, Auto tune, playlist, controller pages, diagnostics, update notices and onboarding share Studio controls. Cinema and fullscreen keep their transport logic with Studio styling. The separate overlay engine reads the same launch flag for radio, police and GameSub UI. Source subtitles and event data retain their original content.

### Studio editors

[StudioEditorGrid.qml](../../qml/Veyra/StudioEditorGrid.qml) lays out Effects, Frame Generation, Color and Display in one to three columns using the inspector's actual width. Audio uses one or two columns. The right and bottom docks share controls and bindings. A narrow slider row moves the rail below the number. Display shows zoom and the two pan axes in percent. Horizontal and vertical pan each have their own editor in Studio.

The original bridge still owns processing. Denoise, anti-aliasing, super resolution, NR, beauty, latency, masking and HDR use the shared rows and groups. The curve, mixer, grading wheels, crop and node graph keep their own editing surfaces. NR Tuning switches between a plane selector and segmented buttons according to the space available. Nodes shows the same load bars as the main workspace where they fit. Selecting a bar opens performance diagnostics.

### Interaction details

- **Controls** · Keep compact handles and a larger pointer target. Clicking a number opens its editor. Enter commits, Escape cancels. The wheel should step over both the rail and its label. Volume moves by one percentage point. Other controls use the existing snap grid or displayed resolution. Preserve graph zoom outside the control.
- **Reset** · Reveal a small icon on label hover or keyboard focus. Use a short tooltip, no hover fill and a visible keyboard focus indicator. Restore only the selected parameter from the active preset snapshot. If the preset omits that field, explicitly identify a factory reset or disable the preset reset. Keep existing group and layer reset semantics distinct.
- **A/B** · One compact button expands two slots. Store two independent, temporary snapshots of compatible image settings. Retain pending edits when switching sides. Do not overwrite the saved preset, source, audio route, recording or layout. Resolve a changing preset library by identity and content rather than a cached array index. Start with switching one active processing path. Show a busy state during model reload and restore prior state if application fails. Measure the cost before promising instant switching. Preserve the original input comparison, hold and split modes.
- **List and Nodes** · Keep sessions independent. Preserve invalid draft behavior, connection constraints, shared optical flow, single SR and final FG order. Keep offline export and the global NR protection region in List mode. Never convert a graph silently.
- **Status** · Show a number and thin bar for FPS, frame timing and GPU. Derive colors and units from the existing diagnostics. Normalize FPS against target and processing time against the corresponding budget. Label processing time accurately. Show unavailable readings explicitly and avoid changing the telemetry sampling rate.
- **Appearance** · The Studio palette follows Classic, Light, Dusk or the system scheme. Preset colors and six-digit RGB values control panels, the empty preview and the accent. Store each palette's panel color separately. Protect text contrast. The preview background changes the Qt backing rectangle only.
- **Keys** · Preserve X for subtitle delay, F8 for recording, V for held original, Ctrl+Alt+C for original comparison and F7 for screenshots. Honor legacy custom bindings, including Ctrl+S. Introduce Studio actions in Shortcuts without claiming a key already owned by another command.

### Settings ownership

| Original section IDs | Studio destination and checks |
| --- | --- |
| `look`, `window` | Appearance and window. Palette, accent, backdrop, intro, scaling, monitor, geometry, startup and original dock behavior. |
| `play`, `audio` | Playback, decode, network, source memory, audio output, channels and synchronization. Keep local monitoring independent of recording. |
| `record` | Recording, microphone tracks, instant replay, screenshots and virtual camera. Preserve component registration and repair prompts. |
| `sub`, `gamesub` | Track selection, translation, radio, podcasts, lyrics, NPC and police overlays. Test optional data packs separately. |
| `perf`, `compat` | GPU, presentation, diagnostics, OBS, RTSS, renderer choice and restart prompts. |
| `ps5`, `xbox` | Account, streaming and input. Preserve optional Xbox visibility. Keep direct HDMI capture independent of Remote Play. |
| `keys`, `comp`, `about`, `sponsor` | Shortcuts, dependencies and licenses, version, logs, updates, support and links. Keep existing confirmation flows. |

## What has been verified

The opt-in [title bar](../../qml/Veyra/StudioTitleBar.qml) dispatches window, page, source, output, help and preset commands. ProPage includes a collapsible and hideable source rail, list presets, a resizable right or bottom inspector, editable volume, a navigable effect chain and live status bindings. The original timeline still handles seekable media. Cinema and fullscreen use the original commands with Studio styling. Audio groups output and synchronization separately in both interfaces. All 16 settings sections use the upstream page. Studio appearance keys are separate from regular palette and accent preferences.

[StudioComparison.h](../../include/veyra/ui/StudioComparison.h) holds two in-memory List snapshots. The library lookup checks the current index and expected name. The first switch captures the outgoing state. Selecting another preset in a slot replaces that slot. The native preset mask excludes audio during comparison. The bridge validates the candidate through the normal chain path, skips source-preset association for comparisons and retains the existing preview after a synchronous rejection. Opening media, applying a regular preset, resetting the page or switching editor modes ends the comparison. The currently displayed picture remains editable. Normal player session behavior still applies to that picture.

Reset uses a snapshot of supported fields at preset application. NR, beauty and grading references follow successful list insertions, moves and removals. Fields without a preset reference use an explicitly defined default or omit the icon. Volume uses 100% as its default. Original comparison and Reset all remain separate actions.

With PySide6 Essentials 6.8.3, run the following from the root.

```powershell
python -B tests/qml/test_studio_ui.py
python -B tests/qml/test_studio_ui.py --studio-ui
python -B tests/qml/test_studio_workspace.py --original
python -B tests/qml/test_studio_workspace.py
python -B tests/qml/test_studio_workspace.py --editors
python -B tests/qml/test_studio_surfaces.py --original
python -B tests/qml/test_studio_surfaces.py
python -B tests/qml/test_gamesub_settings.py --out-dir "$env:TEMP/veyra-tests/gamesub"
python -B tests/qml/test_police_display_modes.py --out-dir "$env:TEMP/veyra-tests/police"
```

The offscreen checks use Qt 6.8.3. The two module checks each loaded 151 non-singleton QML components plus Theme. The workspace tests created ProPage with an in-memory test player. Original mode checked the video rectangle in five tabs. Studio exercised source dispatch, selection, panel restoration, reset cancellation, per-layer NR reset, A/B selection and popup placement, appearance swatches, HEX input, recording countdown cancellation, telemetry and 240 layouts across five window sizes. The editor test also checks three inspector widths, audio wheel input, a color edit and reset, dynamic sections, NR reset and pad layout, node diagnostics and crop action bounds. The surface tests load Main.qml with isolated synthetic services, route all six pages and exercise the 16 Settings sections at two widths, 16 dialogs, controllers, transport, HUD, diagnostics, startup and onboarding. Append `--shots <existing-directory>` to the Studio editor or surface command for offscreen images with synthetic data. Tests compare QML bounds with the requested viewport. No native video window is created. The separate browser check covered inventory search, area selection, pagination, source links and widths of 375, 870 and 1380 pixels.

### Native tests without a player

From a Visual Studio x64 developer PowerShell in a full source checkout, use an empty disposable output path. The path passed to the second executable must be new.

```powershell
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $out | Out-Null
$flags = @('/nologo','/std:c++20','/EHsc','/utf-8','/Gy','/Iinclude','/DNOMINMAX','/DWIN32_LEAN_AND_MEAN','/DUNICODE','/D_UNICODE',"/Fo$out\")
cl.exe @flags "/Fe$out\comparison.exe" tests/qml/studio_comparison.cpp /link /STACK:33554432
if ($LASTEXITCODE) { throw 'Comparison compilation failed' }
& "$out\comparison.exe"
if ($LASTEXITCODE) { throw 'Comparison test failed' }
cl.exe @flags "/Fe$out\roundtrip.exe" tests/qml/studio_preset_roundtrip.cpp src/engine/PresetLibrary.cpp src/engine/EffectChain.cpp src/engine/PresetStore.cpp /link /OPT:REF /STACK:33554432
if ($LASTEXITCODE) { throw 'Preset compilation failed' }
& "$out\roundtrip.exe" "$out\data"
if ($LASTEXITCODE) { throw 'Preset round trip failed' }
```

Both tests passed with MSVC. In the sparse checkout the three engine translation units came directly from the local HEAD object. Initial checks expected the wrong filename because the library appends a configuration suffix. The final assertion snapshots every file in the disposable directory. Coverage includes refusal of graph, audio-only and invalid inputs, preservation of independent edits, real export/import, NR strengths 0.85 and 0.24, color-only application, unchanged library bytes, audio exclusion during A/B and ordinary audio restoration. These tests do not link QmlPlayerBridge.

**GameSub** · [test_gamesub_settings.py](../../tests/qml/test_gamesub_settings.py) now verifies the retained event payload and timestamp in the status model and checks that the retired presentation slot remains empty. The old test read that slot directly and failed on the unmodified pinned release. The updated fixture passed 52 checks. [test_police_display_modes.py](../../tests/qml/test_police_display_modes.py) passed nine checks.

**Still open** · A full Windows build, native window manager behavior, actual C++ dispatch, real devices, D3D12 overlays, timing, HDR fidelity, recording and persistence remain unverified. Test at 100%, 125%, 150% and 200% scaling. Include negative cases such as lost capture, failed pairing, absent models and unplugged displays. Compare a fixed source and preset against the same upstream build for real and generated FPS, dropped frames, processing time and GPU use.

## Upstream maintenance

The fork's [release watcher](../../.github/workflows/upstream-releases.yml) reports new official builds. For each release, resolve the new tag and run the generator with `--ref <tag>` in a separate report directory. Review changes in settings, menus, capability gates, keys, Qt methods, preset schema and new files. Update the matrix and rerun the affected tests before integrating code. Keep official release notifications separate from installing an official package over a Studio build. Preserve the last working fork build and test profile for rollback. Publication and release remain separate decisions.
