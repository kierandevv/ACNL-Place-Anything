# Restoring a table after picking up a ground item

A dropped item under a stored table prevents the entire group from loading. Pick it up with Y. Once the pickup finishes and the player is clear, the mod can restore the table, its contents and the selected song without another trip out of range. A second occupied cell still blocks restoration.

## Cause and change

R529 confirmed that a player standing on the table's footprint postpones the group until they step away. At 28 units from the fruit, Y missed it. At 26 units in R530 the fruit entered pocket 12 at sample 1138. The table stayed hidden through sample 1699, then returned on the next trip. The streaming code treated a failed terrain check as permanent until the group left the retention radius.

R531 observed native action 61 with X 41, Z 30 and layer 0 at player offsets 0x8CE–0x8D0. See [ActionPickUpMain](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Ac/dAcPlayer_ActionPosition.h#L49-L60). The mod keeps these two coordinates only when stored records are waiting. After the action changes it checks the ground once and searches nearby dormant floor records for the matching footprint. Only that record becomes eligible. The normal restore path still checks ownership, actors, every tile, height and capacity. There is no recurring terrain scan or new allocation. The [field action tests](field-actions.md) extend this to weed pulling, special finds, filling holes and erasing patterns.

## Azahar results

The muted EUR Welcome amiibo 1.5 profiles used the [32-piece stereo fixture](wardrobe.md#stereo-transfer-on-removal). A table at (40,29) carried a paper tiger and the playing high-end stereo. A second, inactive robo stereo stayed in the scene. The table and its children were absent while blocked. Track selection stayed on the stored stereo.

| Trial | Last condition removed | Table | Playback state 7 |
|---|---:|---:|---:|
| R532 adjacent player | Pickup finished at 1158 | 1159 | 1177 |
| R532 standing on the fruit | Player left at 1350 | 1353 | 1371 |
| R533 two fruit on the footprint | Second pickup finished at 1408 | 1409 | 1427 |
| R533 first fruit beside the footprint | Second pickup finished at 1408 | 1409 | 1427 |

All 32 actors returned. In R532 the native collision response moved the player from Z 1002 to 1007 once the table appeared. The same separation occurred on the later distance return from Z 1004. See [player clearance](#player-clearance-on-return) for the subsequent fix. These traces establish engine playback state only. Both copies retained their original layout files, pockets and dresser contents on disk. The game changed other bytes in the disposable garden files during these sessions. No Save and Quit or cold persistence claim is based on these runs.

## Reproduction

Start at (1392,911), move away to (2736,1712) at 490, inject fruit 2001 on the empty tile (41,30) at 730 and return facing north at 790. For R532 stand at (1328,1002) or (1328,976). Press Y at 1130 for four polls. In the standing test move to Z 1002 at 1350. Move away at 1700 and return at 2000. For R533 also put 2002 at (40,30) or (42,30), free pocket 11 in the test copy and stand 26 units south of that fruit. Collect it first at 1130. Face the original fruit from (1328,1002) at 1350 and press Y at 1380. The driver edits the test map in memory and the game performs each pickup.

Run `python tools/compare_ground_restore.py DIRECTORY` with Pa532.bin (2,400 samples) and Pa533.bin (2,000). Repeat with `--standing` on the other profile. Use the [stereo fields](wardrobe.md#stereo-transfer-on-removal) with word 5 for the first ground item, words 7 and 8 for player XZ in R532 or second ground item and pocket 11 in R533. R530 fails the restored-group check at 1203. Host tests exercise all five floor shapes, four turns, distant and unrelated records and the last record slot.

## Player clearance on return

R534–R541 supersede the close-range behaviour above. If you pick up a dropped item and remain very close to the empty spot, step away slightly. Furniture waits until its collision can return without moving the resident. The selection of a stored song is unchanged.

### Measurements and implementation

R534 sampled the four edges and four corners of a ranch table and a desktop TV in separate disposable EUR Welcome amiibo 1.5 towns. At each edge the game pushed the player to 15 units from the footprint. At a corner it pushed to about 10.6066 units along each axis. At exactly zero separation the static probe did not consistently resolve an overlap. The restoration check treats that location as occupied. One northeast table sample at 19 units per axis also drifted slightly. That sample was outside the measured contact boundary and its cause is unknown.

R535 then unloaded each piece and returned the player just inside that margin. All 16 returns displaced the player. R536 added a circle against the rotated floor rectangle. A squared-distance check allows exact contact and avoids a square root. The same test runs before replacing a distant actor under memory pressure. Attached items continue to use the original tile test since the support owns collision.

R536 removed the displacement but waited 12 updates after the player stepped clear. R539 caches up to four blocked footprints as five bytes each, plus one count. A 30-unit diameter can overlap at most four distinct 32-unit tiles. While blocked, the code checks only those cached rectangles on input updates. Moving clear makes that record eligible for the next ordinary admission check. A view rebuild discards the cache. No actor pointers or heap allocations are added.

| Trial | Result after stepping clear |
|---|---|
| R539 isolated table and TV | Actor present on the next sample in all 16 cases. No XZ displacement. |
| R540 single obstruction | Both approaches restored the table at 1351, all 32 pieces at 1353 and playback state 7 at 1369. A second distance return restored the table at 2181. |
| R541 two ground items | Both layouts restored the table at 1461, all pieces at 1463 and playback at 1479. The first pickup alone never restored the table. |

These are actor and playback samples in muted Azahar. They do not establish the first visible frame, speaker output or physical 3DS timing. Host tests cover all five shapes and four rotations, including exact corner contact, simultaneous releases across record mask words and cache reset.

### Repeating the clearance checks

- For R539, place just one record at index 2 with anchor (40,29), turn 0. Use 29F0 and 2F28 in separate copies. Starting at sample 300, repeat eight 300-update trips in order south, east, north, west, southeast, southwest, northwest, northeast. Move away to (2736,1712) at +0 and return at +100. Stand 14 units beyond the midpoint of an edge or 10 beyond each axis at a corner. Increase the gap by one unit at +210. Record 2,700 samples, using word 5 for the zero-based trip and words 7–8 for player XZ as floats. Run `python tools/compare_player_clearance.py TABLE_TRACE TV_TRACE`. R535 and R536 both fail the check.
- Repeat the R532 setup as R540. At 790 stand at (1328,1007). At 1090 move to Z 1002 or 976, press Y at 1130 and step back to 1007 at 1350. On the second return at 2000 stand at Z 1006 until 2180, then step to 1007.
- For R541 use R533 with Z 1007 at 790, Z 1002 at 1090 and (1328,1007) at 1190. Repeat the second pickup and step to Z 1007 at 1460. Use the previous ground restore command with `--clearance` to check R540 and R541. Keep `--standing` for the second profile.
