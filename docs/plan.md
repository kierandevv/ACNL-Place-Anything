# Progress and acceptance criteria

Scope agreed 15 December 2026. Target the latest official updates on original and Welcome amiibo titles in Europe, North America, Japan and Korea. Pre-update executables are out of scope. Verify the actual version and executable for each title. [Title IDs and VapeCord considerations](vapecord.md)

| Target | Azahar | Physical 3DS |
|---|---|---|
| EUR Welcome amiibo 1.5 | Desktop TV visible after Display and movement. Interaction pending | Pending |
| EUR original 1.5 | Needs profile comparison | Second test target |
| USA, JPN, KOR, both editions | Pending executable comparisons | Pending |

## Required placement workflow

The mod enables native pocket placement automatically. Open inventory outdoors, choose a piece and select Display to place it in front of the player. Keep ordinary drops separate. A VapeCord menu, hotkey or item spawner must never be required to place furniture. The next test must begin in pockets.

## Milestones

- [x] Locate manager, allocation path, factory and native slot count in the EUR update by static analysis.
- [x] Test an allocation-free rectangular placement registry on Windows and compile for ARM.
- [x] Build a single VapeCord plugin with a manager inspector and one-shot native chair request.
- [x] Replace the diagnostic menu with an automatic pocket Display action. Host tests cover action mapping and direction. The tester confirmed Display appeared and could be selected.
- [x] Trace the empty pool to missing village setup. Add the campground furniture module and process to the experimental village load path. Verify the command sequence on the host.
- [x] Reconstruct the TV crash and reject the unlinked furniture reference. Add a bounded stage heap experiment for the module file.
- [x] Confirm that the stage buffer did not resolve the TV import. Restore native file allocation and test the fixed total memory budget on the host.
- [x] Confirm native village module loading and TV actor creation. The tester reported collision and shadow with no visible model.
- [x] Trace the missing TV to flat model coordinates in a curved village scene. Apply the native camera-relative transform only to the tracked model.
- [x] Confirm the desktop TV casing and stand render outside and remain visible after player movement in Azahar 2127.1.
- [ ] **Current gate** — [Test on Azahar](test.md). Check camera alignment, TV power, paper tiger and pine chair on separate boots. Test entering and leaving a building. Verify rendering, collision, sitting, standing, clean unload and indoor regression. If the actor vanishes or cannot be used, trace initialization, field lookup and the player interaction checks before changing placement rules.
- [ ] Verify an interactive light and a multi-cell table. Measure model banks, heap, and frame time in a fixed camera path with no furniture, one object, mixed objects and repeated unloads.
- [ ] Extend pocket placement with preview, terrain and access checks, rotation, pickup and rollback. Commit inventory only after confirmed initialization. Test full pockets, failed loads and room changes.
- [ ] Store placements separately per town with versioning, recovery and save synchronization. Preserve customization, orientation and states. Test interrupted writes, day changes, building construction, uninstall and conflicting map edits.
- [ ] Budget active actors using measured headroom. Stream by distance with hysteresis, keep occupied seats live, throttle loads and release resources on transition. Verify collision and NPC paths when culled. Do not increase the game's native pool blindly.
- [ ] Compare the updated original EUR executable, then test on real hardware with conservative limits and recovery backups. Repeat on Old and New 3DS, with and without optional VapeCord features.
- [ ] Audit every furniture ID against its indoor behavior. Track chairs, beds, audio, clocks, lights, storage, tables and supported objects, wall-mounted pieces and special interactions separately. Resolve outdoor wall support and layered placements. Require per-item evidence before claiming full coverage.
- [ ] Port by matched functions, data and revision guards across all eight titles. Test both environments and document known conflicts for each. Keep multiplayer disabled until synchronization and unmodified clients are addressed.

No release has been requested. Maintain the table as observations arrive.
