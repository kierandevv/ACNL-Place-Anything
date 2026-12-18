# Restoring a table after picking up a ground item

A dropped item under a stored table prevents the entire group from loading. Pick it up with Y. Once the pickup finishes and the player is clear, the mod can restore the table, its contents and the selected song without another trip out of range. A second occupied cell still blocks restoration.

## Cause and change

R529 confirmed that a player standing on the table's footprint postpones the group until they step away. At 28 units from the fruit, Y missed it. At 26 units in R530 the fruit entered pocket 12 at sample 1138. The table stayed hidden through sample 1699, then returned on the next trip. The streaming code treated a failed terrain check as permanent until the group left the retention radius.

R531 observed native action 61 with X 41, Z 30 and layer 0 at player offsets 0x8CE–0x8D0. See [ActionPickUpMain](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Ac/dAcPlayer_ActionPosition.h#L49-L60). The mod keeps these two coordinates only when stored records are waiting. After the action changes it checks the ground once and searches nearby dormant floor records for the matching footprint. Only that record becomes eligible. The normal restore path still checks ownership, actors, every tile, height and capacity. There is no recurring terrain scan or new allocation. This change covers ordinary ground pickup. Other ways to clear an obstruction may still require leaving the area.

## Azahar results

The muted EUR Welcome amiibo 1.5 profiles used the [32-piece stereo fixture](wardrobe.md#stereo-transfer-on-removal). A table at (40,29) carried a paper tiger and the playing high-end stereo. A second, inactive robo stereo stayed in the scene. The table and its children were absent while blocked. Track selection stayed on the stored stereo.

| Trial | Last condition removed | Table | Playback state 7 |
|---|---:|---:|---:|
| R532 adjacent player | Pickup finished at 1158 | 1159 | 1177 |
| R532 standing on the fruit | Player left at 1350 | 1353 | 1371 |
| R533 two fruit on the footprint | Second pickup finished at 1408 | 1409 | 1427 |
| R533 first fruit beside the footprint | Second pickup finished at 1408 | 1409 | 1427 |

All 32 actors returned. In R532 the native collision response moved the player from Z 1002 to 1007 once the table appeared. The same separation occurred on the later distance return from Z 1004. Check closer approaches separately. These traces establish engine playback state only. Both copies retained their original layout files, pockets and dresser contents on disk. The game changed other bytes in the disposable garden files during these sessions. No Save and Quit or cold persistence claim is based on these runs.

## Reproduction

Start at (1392,911), move away to (2736,1712) at 490, inject fruit 2001 on the empty tile (41,30) at 730 and return facing north at 790. For R532 stand at (1328,1002) or (1328,976). Press Y at 1130 for four polls. In the standing test move to Z 1002 at 1350. Move away at 1700 and return at 2000. For R533 also put 2002 at (40,30) or (42,30), free pocket 11 in the test copy and stand 26 units south of that fruit. Collect it first at 1130. Face the original fruit from (1328,1002) at 1350 and press Y at 1380. The driver edits the test map in memory and the game performs each pickup.

Run `python tools/compare_ground_restore.py DIRECTORY` with Pa532.bin (2,400 samples) and Pa533.bin (2,000). Repeat with `--standing` on the other profile. Use the [stereo fields](wardrobe.md#stereo-transfer-on-removal) with word 5 for the first ground item, words 7 and 8 for player XZ in R532 or second ground item and pocket 11 in R533. R530 fails the restored-group check at 1203. Host tests exercise all five floor shapes, four turns, distant and unrelated records and the last record slot.
