# Independent tabletop movement across two saves

Two disposable EUR Welcome amiibo 1.5 towns ran offline in muted Azahar with the 32-piece hardware trial and scripted controls. Each used a copy of the developed town. Three existing dresser reservations were arranged in the copied layout before boot. The game performed both saves. No test wrote to the normal profile.

## What changed

When a tabletop item slid, the relative offsets moved its visible model. Its actor still reported the original world position. R512 reproduced a full tile of error in both directions, even after turning the TV. The existing pickup search used the correct layout cells and could hide the error.

At the end of the 12-update slide or once a turn reaches idle, the plugin now copies the footprint centre into current and previous XZ and commits world yaw. The same routine runs when the support finishes moving. Surface height, the animated attachment transform, item state and save format stay unchanged. The independent path visits only the moving item and adds no work while idle.

## Measurements

| Trial | Right table turn | Left table turn |
|---|---|---|
| R511 turn, save and quit | TV (41,30) turn 1, tiger (40,30) turn 3 | TV (40,29) turn 3, tiger (41,29) turn 1 |
| R512 slide after restart | Actor Z 976, model 944 | Actor Z 944, model 976 |
| R513 fixed replay | Both 944 | Both 976 |
| R514 repeat slide, turn TV, save and quit | TV (41,29) turn 0 | TV (40,30) turn 0 |
| R515 restart and press Y from original side | Near tiger returned, TV stayed | Near tiger returned, TV stayed |

R512 and R513 differed only in the TV actor XZ word on samples 436–1223 inclusive in both 1,700-sample runs. In R513, Y from the opposite side returned the TV. R515 took the nearer diagonal tiger first with clip 166, consistent with the [near probe order](table-pickup.md). Both pickups were unsaved. All 32 records, both support links, the building checksum, eight player checksums and all four residents' pocket and dresser contents passed after each save. Only the three intended placements changed on the first save and only the TV changed on the second.

## Repeating the check

Use generation 14 with zero-based layout indices 2, 3 and 8 for ranch table 29F0, paper tiger 2BA3 and desktop TV 2F28. Their dresser slots are 178, 163 and 179. Start the table and tiger at (40,29), the TV at (40,30), with turns 0, 2 and 0. Both children point to record 2. Keep pocket 12 empty. Use a fresh emulator process for each run.

- R511 starts at X 1296 Z 1007 facing north. Hold A at 392–465 and turn right or left at 417–425. Press Start at 600 and confirm at 708. Archive the layout files and game save after quitting.
- R512–514 start facing the TV at X 1328 Z 1007 north for right, X 1296 Z 913 south for left. Hold L+A at 390–469 and push forward at 417–425. At 620 switch to the opposite side on the same X, facing the table. Hold L+A at 640–719 and stick right at 667–675. Tap A at 920 and press Y at 1220 for R512–513. In R514 instead press Start at 900 and confirm at 1008. Archive the second save separately.
- R515 starts on the original R513 side. Press Y at 420. Record 800 samples.

Use 16 little-endian unsigned words per sample. Record actor count, zero-based index, pocket 12, player action, clip, player yaw, three actor XZ pairs packed as X high and Z low, three world yaws in table/tiger/TV order, TV model XZ (menu in R511), player X, player Z and held buttons. Each archive contains garden_plus.dat and the two Outdoor binary slots. Keep all private inputs local.

Run `python tools/compare_cold_table.py BASELINE_GARDEN FIRST_ARCHIVE SECOND_ARCHIVE TRACE_DIRECTORY`. Add `--left` for the other direction. Use Pa511.bin, Pa513.bin, Pa514.bin and Pa515.bin. With `--run 512` the original recordings fail at sample 436.

This checks positions at integer precision and ownership in this fixture. See [two-cell TV turns](rect-turn.md) for the rectangular case. Audio mixing, other revisions and physical consoles still need separate evidence.
