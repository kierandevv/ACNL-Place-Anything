# Restoring a table after picking up a ground item

A dropped item under a stored table prevents the entire group from loading. Pick it up with Y. Once the pickup finishes and the player is clear, the mod can restore the table, its contents and the selected song without another trip out of range. A second occupied cell still blocks restoration.

## Cause and change

R529 confirmed that a player standing on the table's footprint postpones the group until they step away. At 28 units from the fruit, Y missed it. At 26 units in R530 the fruit entered pocket 12 at sample 1138. The table stayed hidden through sample 1699, then returned on the next trip. The streaming code treated a failed terrain check as permanent until the group left the retention radius.

R531 observed native action 61 with X 41, Z 30 and layer 0 at player offsets 0x8CE–0x8D0. See [ActionPickUpMain](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Ac/dAcPlayer_ActionPosition.h#L49-L60). The mod keeps these two coordinates only when stored records are waiting. After the action changes it checks the ground once and searches nearby dormant floor records for the matching footprint. Only that record becomes eligible. The normal restore path still checks ownership, actors, every tile, height and capacity. This event path needs no recurring terrain scan or new allocation. The [field action tests](field-actions.md) extend this to weed pulling, special finds, filling holes and erasing patterns.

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

## Changes without a pickup action

If another map operation removes a ground item that prevented a saved display from loading, stay nearby and leave the footprint clear. The furniture can now return without walking out of range. Ordinary successful pickups keep their faster event path.

Only a floor record that failed to reserve space with an obstruction on its footprint gets a watch. Two 180-bit sets stored as six words each and two byte counters track pending and previously clear records. No map pointers are retained. While idle or walking, check at most one nearby watched footprint per interval, rotating through the records. A 36-count delay runs down to 1 before the next normal streaming poll. Check at most nine cells. Require two clear observations. A busy player action discards earlier observations so a full-pocket prompt cannot supply a clear reading. A successful field action can still reopen its own footprint immediately. The regular restore checks still decide admission, including player clearance, ownership, buildings, terrain, other actors and memory. A table must load before its attachments. No changes to save files or the dresser format are needed.

### Isolated EUR Welcome amiibo 1.5 tests

R1679–R1682 used four muted Azahar profiles. U and V had a cushion at (43,29) and 30 saved pieces. Y and Z had 32 pieces including a table and two attachments. Block (41,30) on that table. Move away at 490, insert 2001 on the ground at 730 and return at 790. Edits to the field and temporary test stock were in memory only.

- R1679 cleared the fruit directly at 1100. Even at 1600 all affected displays were absent. They returned only after the next distance trip. V restored the obstacle at 1125 and correctly remained blocked.
- R1680 repeated the same sequence. U restored its cushion after 70 updates. Y restored the entire group after 58. Z kept a second obstacle at (40,30) until 1400 and restored all three pieces 46 updates later. V never restored during the temporary gap.
- R1681 used Y at 1130. With full pockets in U and Y the fruit was absent from 1138 through 1342. It returned after cancellation and the display stayed hidden. Free one slot at 1710 and retry at 1740. The normal and retried pickups restored the cushion one update after stepping clear and the loaded table in three.
- R1682 also blocked (44,29) and (44,31). At 1100 clear all three obstructions in U and Y. In V and Z leave the last one. All eligible pieces were back by 1314. Only the last blocked record remained under observation in V and Z.

Run `python tools/compare_ground_changes.py U V Y Z` with the private trace folders. Use the 2,400-row ground format. Word 6 is the active record mask, 7 the second ground item and 8 the dormant mask. R1680 onwards records the retry delay in word 12. R1682 adds the third ground item and watch mask in words 9 and 10. This covers clearing occupied ground while a display is already hidden. Live construction remains a separate check.

## Ground items beneath a visible display

If a map edit puts an item beneath visible furniture, let the furniture disappear before picking up the item. A very early Y press can miss the ground item while furniture collision keeps the player outside pickup range. Approach again and press Y. The furniture returns when the tile is clear and the player steps away.

The live scan reads at most one floor cell during an eligible standing or walking update. It skips attachments, cycles through rotated footprints and requires eight positive observations before hiding a group. Four bytes hold the slot, local cell and hit count. No actor or map pointer persists in this scan. Busy actions, moving furniture, pickup and occupied seating defer removal. Verify ownership and readiness for the entire group, retire children before their support and preserve the saved placement and dresser reservations. The normal blocked-ground retry handles the return. When the tile directly ahead has a ground item, give native pickup priority even before the scan reaches it.

### Live edit checks on EUR Welcome amiibo

R1683–R1686 used the same four isolated profiles and coordinates as the hidden-display tests. Start near the displays and keep the group active through 730. Insert fruit directly in memory. For U and Y remove it at 1250. In V and Z approach at 1080 and press Y at 1130. Step clear at 1390, leave at 1700 and return at 2000. Check the actor mask, pockets, ground item and the parent slot of each child.

- R1683 reproduced the problem. Y collected cushion 2D42 or stereo 2F28 while leaving the fruit.
- R1684 hid the obstructed group by 741. V and Z collected the fruit at 1138 and restored all pieces within three updates of stepping clear. U and Y restored the group by 1321.
- R1685 and R1686 removed the fruit after just five updates in U and Y. No furniture disappeared. In V and Z insert the fruit at 1129. The immediate Y took neither item. The cushion cleared at 1160 and the table at 1169. In R1686 approach again at 1220 and press Y at 1260. Both profiles collected the fruit at 1268. The table and both children were back at 1393, with both links still correct after another distance return.

The same checker reads R1683–R1686. Word 2 is the available pocket, 9 the actor for record 2, 10 the count of its live children and 11 the number linked to its native slot. These were in-memory field changes. This test does not cover construction, multiplayer or permanent map edits.

## Changing entrances

R1702–04 used the four R1683 profiles. Instead of fruit, insert a structure entry in memory so that its last protected tile falls on (43,29) for U/V or (41,30) for Y/Z. Clear the entry at sample 1250, move away at 1700 and return at 2000. Confirm both pocket and ground stay empty throughout. No native building model or permanent public works edit is involved.

- R1702 used slot 55 and renovated town hall 51. Both single pieces and the table with two children remained visible in the protected area.
- R1703 repeated the change at 100 or 730. The existing live scan now checks entrance access on the same single floor cell per eligible update. It still needs eight consecutive blocked observations before releasing a group. The delayed V and Z groups went away at 740 and 738. All four profiles were restored by 1382.
- R1704 used Katrina in slot 56 for U/V and Redd in slot 57 for Y/Z. Insert at 1 before the approach or 730 after loading. Profile U had two affected floor records and recovered both by 1382. V and Z hid their affected groups at 760 and 758. Both tables had their two children linked again at 1299 and after the distance return.

The existing dormant retry checks the entrance and item together. This adds no timer, actor slot or persistent allocation. Each sampled cell can now read 58 structure entries. Frame cost on a physical console remains unmeasured. The test covers doorway changes, not all terrain edits made by native construction. Run `python tools/compare_ground_changes.py U V Y Z` with the private trace directories.

## Live project anchors

A public works entry can be present in the save data while the sampled ground tile is empty. In R1850 all four test layouts still displayed furniture through a simulated street lamp project. The previous scan recognized doors and dropped items. A street lamp has no door.

Placement, movement, restoration and the live scan now reserve the project anchor when the town project has a nonzero state and a regular structure matches its tile and low-byte ID. Event slots and IDs FC through FF cannot establish a match. This uses the existing 58-entry scan. There is no extra actor, allocation or polling loop. An active group waits for safe removal, so brief overlap is possible. Its dresser reservations stay intact.

The EUR Welcome amiibo 1.5 Azahar trials used four isolated Hardware32 profiles. U and V had 30 pieces with a floor item at (43,29). Y and Z had 32 including a table covering (41,30) with two children. Temporarily change slot 55, the count and the [project record](recovery.md#street-lamp-projects-and-stored-furniture) in memory. Keep the tile empty. Move away at 1700 and return at 2000.

- R1850 and R1851 set state 1 and ID 01BE in both records at sample 100 for U/Y and 730 for V/Z. Clear both at 1250. After the fix the affected group disappeared in 11, 10, 13 and 10 updates respectively. Counts recovered after 59, 71, 59 and 71 updates. Both tables regained both native links one update after their counts recovered.
- R1852 started at 100 with state 2 and mismatched structure BD. All pieces stayed visible until the matching entry at 730. The groups disappeared in 10 or 11 updates and stayed hidden through a change to state 4 at 940. Clearing at 1250 restored full counts in 71 updates and both links in 72.
- R1853 set the matching pair at sample zero before any furniture loaded. The affected actors never appeared during the conflict. Remove only the regular structure at 1250 and clear the stale town project at 1650. Both single items returned after 71 updates. Both tables returned after 61 updates with both children linked one update later.

All twelve patched runs recovered their original groups after the distance return. Town files changed during startup. Comparisons across the patched trials verified identical building lists, project records, pockets and dressers for every resident and valid checksums. The R1851 differences were confined to the header, NPC data, town checksum and time field at 0x6E292. The temporary changes were never saved as construction.

Run `python tools/compare_ground_changes.py --projects U V Y Z` with the four private trace directories. Each Pa file has 2,400 rows in the R1683 format. Word 5 holds the regular structure ID, 7 the ground item and 13 and 14 the project state and ID. These trials isolate the anchor. The game still supplies collision for the rest of a structure. A complete player-directed construction sequence and physical timing remain open.

## Wall changes beyond the anchor

A structure can occupy more than its anchor tile. The initial placement check already rejected the game's wall attributes. The live scan and the test for a retry overlooked them. R1854 reproduced both failures on EUR Welcome amiibo 1.5 in Azahar. When the wall appeared during play, the furniture remained. When the wall was there first, the group stayed hidden even after the wall cleared, until it left and re-entered streaming range.

R1855 uses the same native field check at 0x2FCA74 for these paths. If a height check rejects the site before reservation, check for a ground obstruction before giving up. Unobstructed uneven ground alone does not start retries. The live scan still visits one cell per eligible update, and the recovery poll still checks at most one watched footprint per interval. The added field lookup has no separate allocation. Physical frame cost remains unmeasured.

Use the four R1850 profiles and target cells. In the disposable driver only, change the original field attribute from 14 hex to 02 at sample zero for U/Y or 730 for V/Z and restore it at 1250. Leave the building list, project and ground item alone. Word 5 records the native wall result, 13 the field attribute and 14 the original value at injection. Run `python tools/compare_ground_changes.py --walls U V Y Z` on the private trace directories.

- U/Y never admitted the obstructed group. V/Z hid the single piece or table group after 10 updates.
- Full counts returned after 71, 71, 61 and 71 updates in U/V/Y/Z. Both children linked one update after the full count. No trip out of range was needed. The later distance unload and return also passed.
- Both runs retained the four residents' pockets and dresser contents, building list and project record. They simulate field changes independently of the donation and construction sequence.

## Locked spots

A native lock can reserve a tile even if its item is empty and it has no wall. Placing a lock under furniture now hides the affected group after the usual eight positive observations. Remove the lock and stand clear to let the furniture return locally. Ownership, collision, capacity and the other ground checks still apply. The mod never removes the lock itself.

The live scan uses the same wall and locked spot check as placement. The retry uses the placement ground check on each footprint cell before checking town reservations. This adds a lock lookup to the sampled live cell and to relevant retry cells, with no extra scan, timer or saved data. The cost with many locks on a physical console remains unmeasured.

Run `python tools/compare_ground_changes.py --locks U V Y Z` with the four private trace directories. Use the R1854 profiles in muted EUR Welcome amiibo 1.5 Azahar. Call VapeCord's CreateLockedSpot with type 12 hex in room zero without sending a packet and ClearLockedSpot with argument 4. The test driver alone makes these calls. At (43,29) in U/V the lock affects a cushion. At (41,30) in Y/Z it covers part of a table with two attachments. Keep the R1854 trace format with word 5 for the current lock index, 13 for lock presence and 14 for the last creation result.

- **R1890 before the fix.** Lock at update 0 in U/Y or 730 in V/Z. Unlock at 1250. U/Y remained hidden through 1699 and recovered only after leaving and returning. V/Z stayed visible through the lock. All four traces fail the corrected checks.
- **R1891 after the fix.** U/Y stayed hidden during the lock. V/Z hid the affected group ten updates after locking. All four recovered the full count 61–83 updates after unlocking without leaving the area.
- **R1892 transient changes.** A five-update lock at 600 left every group visible. Lock again at 730, briefly unlock from 1100 through 1119 and release permanently at 1250. The groups hid after 10–15 updates and stayed hidden through the brief gap. All four recovered within 83 updates. Both tables had both children linked at 1400 and after the distance round trip.

All twelve trials retained pocket and dresser inventories, building data and the project record. Town and building checks passed without logged exceptions or unmapped accesses. The private profiles were restored after testing. These trials changed locks in memory without saving. They do not cover loading a town with persistent locks or concurrent use of VapeCord's bypass option.

### Save and Quit with a temporary lock

R1894 created the same type 12 hex lock at 730 in all four EUR WA Azahar profiles. After the cushion or table group disappeared, press Start at 960 and confirm at 1068. Close each process after saving. R1895 started fresh processes with the complete saved files and matching layout copies from R1894. It sampled the lock before any attempt to clear it. All four reported FFFFFFFF from the first sample and never called ClearLockedSpot. This lock type did not survive the restart.

All 124 placements returned across U/V/Y/Z (30, 30, 32, 32) and both tables had two linked children each. The layouts and pending files remained byte-identical. Run `tools/check_layout.py` with the saved garden, corresponding layout directory, `--buildings` and the expected count. Save generations remained 31 in U/V and 16 in Y/Z. Pocket and dresser contents, building data and project records matched. The player, building and town checksum checks passed. These results apply to the temporary lock alone. They do not establish the lifetime of event or construction restrictions.

### Disable Item Locks

VapeCord's **Disable Item Locks** now lets outdoor furniture ignore a native tile lock while the option is on. The normal item, wall and town checks still apply. Switching it off lets the live scan hide the group again if the lock remains. No lock is deleted by the mod.

R1893 applied the same DropItemLock and bypassing changes as the menu callback. In all four profiles the game continued to report lock index zero while the setting was on, so the group remained hidden. R1896 checked the setting directly in the mod and recorded both lookup instructions at 005A0210 and 005A0214. Both words changed as expected while the game still returned zero. The test used the VapeCord functions in a private driver. Manual menu input and console code caching remain untested.

- Enable at 890. All four groups returned within 83 updates and both tables finished linking by 974.
- Disable at 1170 with the lock intact. The groups disappeared within 11–28 updates.
- Clear the lock at 1510. All groups and links returned by 1579 and survived the distance round trip.

Run the same `--locks` check above with R1890–96 present. Word 13 in R1893 is the setting. R1896 uses bits 0 through 3 for the setting, effective restriction, patched lookup pair and original pair. Keep the raw lock index in word 5. The trace check covers the save inputs and actor states. Check the archived files separately for saved item ownership.

### Starting with Disable Item Locks enabled

Starting with the setting on exposed a second failure in Azahar 2127.1. In R1897, turning it off restored the two lookup instructions in game memory. A newly created lock occupied slot zero, yet the game kept reporting FFFFFFFF. The group remained visible, and the native clear request left the record in place. Reading VapeCord's flag alone only fixed the other direction.

R1898 tested invalidating the emulator's instruction cache directly on each change. R1899 moved this into the existing input callback. R1900 repeated the original off-to-on route. The callback compares one boolean, including while the town has no displayed items. Only a changed setting on the emulator calls `svcInvalidateEntireInstructionCache`. A change can require the emulator to translate code again. Physical consoles skip the call.

- R1897–99 enabled the setting during plugin initialization. Switch off at 710, create the lock at 730, enable at 1000, switch off at 1190 and clear at 1510. In R1899 the raw result reflected both changes by the next input poll in all four towns. The groups hid, returned, hid again and returned after the actual clear.
- R1900 used the R1896 schedule. The native lookup now returned FFFFFFFF at 891 and index zero at 1171. The cleared position was free at 1510. The two tables retained their attachments after restoration and another trip out of range.
- The `--locks` checker compares raw lookup, effective restriction, actor masks and attachment counts. Bit 4 of word 13 records the matching native lock. R1897 sampled slot zero correctly but used the wrong stride beyond that slot. Only slot zero was allocated. R1898 onward use the verified five-byte stride across all 32 entries. The table probe exists only in the private driver.

R1901 found the live VapeCord menu entry by persistent ID 00120003 at 100, called Enable at 890 and Disable at 1170 and left the patching to its callback. Word 13 adds bit 5 for a found entry and bit 6 for active. Menu activation changed immediately and the callback took effect by the next update. In all four profiles the game lookup, player action and clip, actor mask, table presence and link counts matched R1900 across 2,400 updates per profile. The checker ignores changes in the actual actor addresses. The private driver did not navigate the menu visually. This test does not verify manual operation on a console.

## Loaded tables waiting for clearance

Run `python tools/check_restore_clearance.py local` on the private EUR Welcome amiibo 1.5 Azahar captures. Each of the four runs uses all eight R2178 save copies. Use 3,400 rows of 64 words in the R2162 format. Words 61 and 62 hold player X and Z. Word 63 uses bits 0 through 5 for player refusal, NPC refusal, table restored, unsuccessful attempt, test NPC present and a queued footprint check. The NPC fields apply to the two villager trials.

At X 1296 the first table ends at Z 864. With the player at Z 879 the table appeared at update 3 in all eight R2191 copies. In R2192 hold the player at Z 878.75 until moving to 879 at update 280. The player clearance check refused the table at 3. The table appeared at 281 and its two children at 282 and 283 in all eight copies. This reproduces [R2186 A](recovery.md#restarting-without-an-explicit-save) without a tile crossing. That earlier trace lacks positions, so its cause remains uncertain. Keep the 15-unit collision radius.

R2195 and R2198 put the first available villager at X 1312 Z 832 and move it to X 1232 at updates 280 through 287 respectively in ABCDUVYZ order. Hold the player's starting position at exact contact for the initial approach and reset it at 280. Measure from release to the first table sample.

| Run | Delay in updates, ABCDUVYZ | Full attempts refused by NPC clearance | Extra footprint checks |
|---|---|---|---|
| R2195 original | 2, 1, 15, 14, 13, 12, 11, 10 | 150 | 0 |
| R2198 queued | 2, 1, 3, 2, 1, 3, 2, 1 | 8 | 753 |

The queue stores up to four footprints and no NPC pointers. It checks one occupied footprint every three updates, then wakes the normal restore path when that area clears. Normal admission still validates the current occupants. Overflow uses the original retry path. View rebuilds discard the queue. The host tests cover rotation, duplicate entries, overflow and invalidation.

All 32 boots preserved inventories and matched the expected post-startup layout files. The checks include 370 updates of stable attachments, headings, power and position per boot. The villager trial measures one blocked table at a time with deliberately controlled positions. The extra checks scan active villagers. Reduced delay and fewer full attempts do not establish lower CPU cost on physical hardware.

## Four blocked tables

[Measurements](table-waits.csv) · [Trace checker](../tools/check_table_waits.py)

Use the R2178 copies of EUR Welcome amiibo 1.5 in isolated Azahar profiles. Configure the Hardware32 test build for 32 actors. The small layout has four ranch tables and eight powered children. For the dense layout, add the existing dresser items at indices 12–31 to both layout slots, then rebuild the recovery copy with the same player stamps. These are 16 cushions and four fans. The checker reconstructs the test files and compares the native inventories and outdoor layout files after each boot.

Place the player at X 1296 Z 879. Hold two NPCs on the seams between the left and right tables at X 1344 and Z 832 and 960. In ABCDUVYZ order release the first at updates 420–427. Release the second simultaneously in A–D or 32 updates later in U–Z. Move their X to 1232 for the small layout and 1120 for the dense one. Release time here means the update when the diagnostic changes the coordinate. It does not measure ordinary villager behavior. Record the delay to the first live sample of each table. Check both children against the parent, power, heading and position after the releases.

Use 3,400 rows in the R2195 format. Word 5 is the occupied slot mask and 6 the queued count. Word 61 measures streaming from just before the visitor check through the end of the restore poll, including camera and tile checks in that section. Word 62 counts full restore polls in the low half and queued NPC checks in the high half. In word 63 bits 8–11 mark refusals for the four tables and bits 16–17 record the presence of the two test NPCs. Convert ticks at 268,123,480 Hz. Average over updates 100–419 while blocked and 520–839 after release. Also measure the release window at 420–519 and count occupied slots that cleared between updates. The timings include measurement overhead and can include scheduling outliers. They do not measure the whole frame or physical CPU cost.

R2202 and R2206 also held the player at Z 878.75 until update 280, blocking table zero. They exercise the transition from player to NPC waiting. Exclude them from paired timing comparisons.

| Run | Requested pieces | Policy | Max delay together / staggered | Blocked / release / settled µs | Full count |
|---|---:|---|---|---|---|
| 2201 | 12 | Ordinary retries | 18 / 18 | 10.39 / 54.30 / 2.32 | 8/8 |
| 2207 | 12 | Three-update queue | 12 / 11 | 2.29 / 52.46 / 1.92 | 8/8 |
| 2216 | 12 | Faster follow-up | 6 / 9 | 2.29 / 53.21 / 1.96 | 8/8 |
| 2205 | 32 | Ordinary retries | 14 / 17 | 18.35 / 71.41 / 3.31 | 6/8 |
| 2208 | 32 | Three-update queue | 12 / 11 | 4.98 / 68.88 / 3.26 | 6/8 |
| 2217 | 32 | Faster follow-up | 6 / 9 | 5.33 / 70.80 / 3.32 | 6/8 |
| 2211 | 32 with extra pool | Ordinary retries | 14 / 17 | 18.25 / 56.50 / 1.92 | 8/8 |
| 2212 | 32 with extra pool | Three-update queue | 12 / 11 | 4.85 / 55.02 / 1.90 | 8/8 |
| 2221 | 32 with extra pool | Faster follow-up | 6 / 9 | 5.17 / 55.80 / 1.92 | 8/8 |

The diagnostic disabled queuing for the ordinary retry controls and requested [extra model memory](hardware.md#optional-extra-model-memory) directly in the extra pool builds. The final code checks the next queued footprint one update after a successful clearance. A failed check or an empty queue returns to the three-update interval. No extra arrays or actor references are needed. In the matched four-wait runs the queue made 106 lightweight checks during the blocked window and avoided all 54 full NPC refusals per copy. No probes ran in the settled window. The follow-up improves release latency. It did not reduce the measured release cost relative to the previous queue.

In R2217, Y and Z settled at 30 and 29 active pieces. The same profiles fell short in R2205. R2206 and R2208 instead ended with D at 28 and Z at 29. In every single-pool dense run the traces show a total of 28 occupied slots clearing during release across the eight copies. With extra model memory all 32 slots stayed occupied from 520 to the end and none cleared in the release window. The evidence supports testing the optional pool for these combinations. It does not establish a safe universal console default.

All 88 boots kept the expected inventories and layouts. Each had 370 settled samples with matching table links, power and positions. The live count comes from the plugin registry and does not verify the rendering of every cushion or fan. Physical Old and New 3DS checks remain open.
