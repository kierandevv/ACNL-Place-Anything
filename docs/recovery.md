# Save integrity and recovery

## Before updating or uninstalling

Close the game and back up the entire town save and the matching files in `sdmc/Vapecord` as a set. Each resident can have two `Outdoor-<resident>-<slot>.bin` layouts and one `Outdoor-<resident>.pending` recovery copy. A missing file can be normal before the first few saves. Keep the original filenames. Restore files from the same backup date together. An old game save paired with newer valid layout files can still select unintended positions.

To remove the mod, pick up the furniture you want in your pockets, save and quit, then disable the plugin. A displayed item already occupies a regular dresser slot. Without the mod, outdoor models disappear and the items stay in the dresser. Keep the companion files if you plan to reinstall. Moving or replacing a reserved dresser item can detach that display.

If you withdrew a panel or table from the dresser and its attachments vanished, look in their original dresser slots. Withdrawing the support removes its dependent displays. You can undo the drag before closing storage by putting the support back in the same slot.

## If saving was interrupted

1. If the game is still running and says **Layout save failed**, keep the current session open if possible. Check the storage destination and free space. Never remove an active SD card. Save again when the destination is writable. **Layout backup unavailable** means the extra recovery step failed. The plugin will still attempt the ordinary layout write.
2. If the game stopped, copy the complete save and companion files before opening it again. Check a closed copy with the read-only tool below. It checks the player sections and selected layout, including reserved items. The optional `--buildings` check verifies both the building list and the town section. It prints the public works ID, coordinates and raw state when that state is nonzero. A valid checksum alone cannot prove a project is playable. Use the actual resident number.
3. On a normal restart **Recovered outdoor layout** indicates a verified pending copy repaired the missing or damaged layout. Check furniture positions, switch states, dresser and pockets. Save and restart to confirm.
4. If you see **Check outdoor files and dresser**, avoid further changes until you inspect the files and inventory. An older valid slot can restore older positions or settings. If both slots are invalid and there is no usable pending copy, the mod blocks placement. Keep the files and restore a matching backup. Do not create duplicate items to replace missing displays.

```powershell
python tools/check_layout.py path/to/garden_plus.dat path/to/Vapecord --player 1 --buildings
```

For a known layout add `--expect-count 32` to require that many saved records. This count includes blocked and distant furniture. The tool never writes a repair. It reports the staged generation when a newer valid pending file matches the save. A garden backup made after a failed restart can already have different player checksums.

## Switching residents

Each resident sees their own outdoor layout. Keep the companion files for all residents with the same town backup. Select the resident's save slot with `--player 1` through `--player 4` when checking a backup. The reader now rejects an empty resident or town ID before looking for files, even when the slot contains nonzero metadata. This follows the plugin's 44-byte identity check.

### Two-resident Azahar verification

R2014–19 used private EUR Welcome amiibo copies. The original test town had one active resident. The synthetic second slot used a distinct player ID and name in the same town, an empty dresser and a second house. The first fixture lacked the house and the second resident stayed in action 70. Discard that setup and the early menu input that selected the mayor. R2019 verified the active key after selecting the second resident from the native menu. All eight [adjacent seat visits](navigation.md#turning-between-adjacent-seats) in B, D, V and Z matched the R2006 indoor references for action, clip and heading. Peak position error was below 0.000123 units.

R2020 started four copies of the same two-resident fixture with the mayor's R1983 profile 0 layout, generation 12. As player two, display the stool and ranch chair in both orders and on both sides. Enter the centre seat, try the blocked side and exit south. Press START at 960 and confirm at 1068 and 1168. Only the last two slots in player two's dresser changed across the four residents' inventories. Both items were supplied through the test pocket in memory. The mayor's two layout files and journal stayed byte-identical.

Each restart begins independently from the same R2020 snapshot. R2021 selects player two and R2022 the mayor. R2023 and R2024 make the same choices with only player two's regular slot omitted. The pending file remains in place. Move away at 450 and return at 800. Inspect samples 320, 740 and 1150.

Across 16 fresh launches, player two loaded both seats in all eight starts, including four repairs that recreated the missing file byte for byte. In all eight mayor starts, the mayor loaded 32 records with 17 active actors at both nearby checkpoints in this configuration. Neither test chair appeared for the mayor. The four mayor starts with a pending repair left the second player's regular file absent and journal untouched.

Run `python tools/compare_residents.py local` on the private captures. The two-resident seed is `second2019/garden_plus.dat`. R2019 uses the R2006 format plus a separate four-byte active key. R2020 uses 1,200 rows with the key and generation in words 0 and 7. The restart runs replace input and landing width with layout count and active mask. Verify native save counters, building and town checksums, all player CRCs, pocket and dresser bytes, the second player's journal stamp and the exact files present for each resident. This tests separate offline sessions. It does not establish simultaneous play, naturally created additional residents or physical hardware behavior.

### Switching without restarting Azahar

Use the R2020 snapshots for four private EUR Welcome amiibo 1.5 profiles. Select player two from Continue, move to (1296,1007) facing north at gameplay sample 160 and pick up the centre seat with Y at 350. Use Save and Quit at 650 with confirmations at 758 and 858. Select the mayor and repeat without picking up anything. Return to the title screen again and load the last visit. Each profile stays in a single emulator process for all three visits. Verify the active resident against the live player identity before counting a switch.

- R2025 is the selection control. The final Down input came too early and selected the mayor twice. All four runs are checked as repeat mayor loads. They do not count as returns to player two.
- R2026 selects player two on the last visit. Each of the four runs loaded the remaining chair or stool and returned the collected seat in pocket 12. Only player two's dresser slot 178 and pocket 12 changed (zero-based). The mayor's 32 records, including the nine live panels among 17 nearby actors at the test point, stayed separate. Both mayor layout slots and the journal remained byte-identical.
- R2027 uses the same route and a private driver that fails the first regular layout write for player two after native commit. The staging write and subsequent recovery path run normally. All four first title returns retained generation 1 instead of advancing to 2. After the mayor saved, all four returns to player two recovered generation 2 with exactly one remaining seat. Its file matched the journal payload, and the earlier slot and all three mayor files stayed intact.

Run `python tools/compare_resident_switch.py local` with the private snapshots and captures. Each trace contains 8,000 rows of 16 little-endian words. Record visit, overall sample, room, visit age, gameplay sample, input, live resident key, layout key, generation, pocket 12, saved record count, actors with 30 matrix updates, corresponding seat and panel counts, player action and active slot mask. Check room 94 for title and 96 for the quit transition. The R2027 four-byte fault marker contains the affected resident key. The native counter advances five times per run for three openings and two saves. These cases exercise offline selection in a synthetic two-resident town.

### Reopening the same resident after a write failure

The mod used to return early whenever the requested resident already owned the layout in memory. That is appropriate for ordinary room transitions, which must retain unsaved changes. After Save and Quit the native commit can succeed while the layout write fails. Selecting the same resident again then skipped recovery. The furniture looked right in memory even as the regular file stayed one generation behind. Startup changed the player's checksum, so a later cold boot could lose the opportunity to apply the pending layout.

The game-start hook now marks the next outdoor load as a new session. It consumes the original resident checksums even when the resident key is unchanged. A newer matching recovery file goes through the normal generation, dresser and slot checks. When neither write succeeded, a dirty layout can remain in memory for another save if the original player checksums match the last commit and no newer matching recovery copy is available. This fallback cannot survive process exit. There is no new save format or per-frame file access.

Use the same four R2020 starting saves and the resident switch checker. R2028–30 have 5,000 samples per run. On the first title return choose player two again at menu age 360 with Down, followed by A at 421. Stop after the second visit. Verify the title generation, original slot, pending payload, both inventories and final slot independently.

- R2028 replicated the old failure in all four profiles. The second visit showed one seat and one collected item but still reported generation 1. Only the pending file had generation 2. Its original checksum pair no longer matched the rewritten player record.
- R2029 repeated the same injected publication failure with the fix. On all four reloads the regular generation 2 file matched the pending payload. The recovery retained generation 1 and preserved the other resident's files.
- R2030 uses ordinary writes. R2031 repeats R2027 with the intervening mayor save. R2032 uses U, V, Y and Z with the R2020 seeds in order. Fail both the pending and regular writes once. Reopen player two, save normally and reopen player two a third time. Confirm both fault markers independently.

All 12 R2030–32 profiles reached generation 2 with only the centre seat transferred. The four R2032 profiles kept generation 1 in memory during the second visit, then wrote generation 2 on the successful retry. These failures are simulated inside the diagnostic plugin. They do not test physical media loss.

### Switching residents after both writes fail

If the native save succeeds but the regular layout write fails, the plugin records a checksum of that committed layout and its player stamps. When a different resident starts, the plugin has one last chance to write the first resident's recovery file before replacing the layout in memory. It checks the original resident key and both player checksums, leaves a newer matching journal alone and verifies the encoded layout against the recorded checksum before writing. Only the original resident's next load can validate the dresser and publish the repaired slot. This uses the existing journal buffer and adds no per-frame work or file format change.

Keep the game open and retry saving with the affected resident whenever possible. The switch retry requires writable storage. Closing the game before either copy can be written still loses unsaved layout changes.

Repeat the R2027 resident sequence using the four R2020 seeds. Fail the first pending and ordinary writes for player two. Use `python tools/compare_resident_switch.py local` to check the two fault markers, both residents' files and inventories and all three visits. R2033 did not trigger Start and is excluded. Use the 8,000-sample profiles 0–3 for R2034–36.

- R2034 reproduced the missing retry in all four runs of the previous build. The pocket and remaining seat appeared correct because the dresser check removed the stale display. Both files still held generation 1.
- R2035 wrote generation 2 to the recovery file on the resident switch. After the mayor saved, all four returns to player two published the same payload to the regular slot. The mayor's files stayed byte-identical.
- R2036 changes one captured player checksum in profiles 0 and 1 and the remaining seat's in-memory rotation in 2 and 3, immediately before the retry. Record guard reason 1 or 2 as a little-endian word. All four runs left the old files untouched.
- R2037 starts U, V, Y and Z from the four R2035 final saves in order. Select player two, position the player as in R2027, send no pickup or save input and record 2,400 samples. The traces contained 941–942 gameplay samples, short of the planned 1,000. All four loaded generation 2 with the remaining seat. R2038 was excluded because renaming the diagnostic files accidentally changed an instruction guard. The plugin refused to start. The replacement diagnostics use the production guard.
- R2039 repeats those cold starts with 3,200 samples. At gameplay sample 1,070 place the player in front of the remaining seat and press Y at 1,150–1,153. The first pickup filled the last free pocket. All four trials showed the full-pocket action 41 and retained the seat.
- R2040 uses the same four R2035 saves in profiles 0–3. At sample 1,070 move item 3057 from pocket 13 to empty dresser slot 178 in diagnostic memory. Record sample, pockets 12–13 and dresser slots 178–179 as five little-endian words at 1,070, 1,150, 1,300 and 1,500. In all four runs the second seat transferred from dresser slot 179 to pocket 13. The first seat and item 3057 stayed put. No seat actor remained.

The 12 cold starts preserved both residents' on-disk layouts and inventories. The second pickup was deliberately left unsaved. These checks use private synthetic EUR Welcome amiibo saves on Azahar and simulated write failures. Physical SD failure is untested.

### Saving the last pickup

An empty layout is a valid save. A missing layout can cause an older placement to be selected, so the last pickup must publish a new generation with zero records.

R2041 repeats R2040 in profiles 0–3 using the R2035 final saves. After Y at gameplay sample 1,150, press Start at 1,550 and confirm at 1,658 and 1,758, holding each input for four samples. Stop at the title screen after 4,200 samples. All four Save and Quit runs retained generation 2 in slot 0 and wrote an empty generation 3 to slot 1 and the matching pending copy. Player two kept both seats in pockets 12 and 13, item 3057 in dresser slot 178 and an empty slot 179. No other pocket or dresser bytes changed.

R2042 restarts each R2041 save in a fresh Azahar process. Keep the journal and capture the initial layout files before boot. Select the second resident and use the same position at sample 160. Send no further input. Record 3,000 total samples and capture gameplay sample number, pockets 12–13 and dresser slots 178–179 at 400 and 1,400 as five little-endian words.

| Profile | Files before boot | Verified after boot |
|---|---|---|
| 0 | Both slots intact | All files unchanged |
| 1 | Slot 1 missing | Rebuilt slot 1 |
| 2 | Slot 1 truncated to 113 bytes | Replaced the partial slot |
| 3 | Both slots missing | Rebuilt slot 1 from the journal alone |

All four loaded generation 3 from the first sampled gameplay update. No stale actor or placement appeared. The repaired files matched the originals byte for byte. The mayor's layouts, all inventories and the older slot where present stayed unchanged. Run `python tools/compare_resident_switch.py local` with the private captures. These are simulated file failures on EUR Welcome amiibo in Azahar.

## Write and load order

- After the game serializes the player and before its commit request starts, a dirty outdoor layout is encoded at the next generation. The plugin writes and verifies a 1,828-byte pending file. Its first 1,816 bytes are the ordinary version 5 format. The trailer holds both stored player CRC32Cs and a 32-bit FNV-1a checksum of all preceding bytes. No fields are added to the native save. The existing I/O buffer is reused.
- The two guarded EUR commit calls at `0x608660` and `0x609C64` always forward the original request and result. Failure to stage cannot cancel the game save. The existing post-commit call at `0x60908C` writes and verifies the alternate normal slot. Successful publication clears the dirty flag. The previous generation stays intact. A same-generation pending copy is inert.
- The game can change player flags and rewrite the native save before the first outdoor frame. The call at `0x5CCE70` during SvApplyGameStart captures up to four resident keys and pairs of stored checksums before that change. No game pointers are retained. At first outdoor load compare the selected resident against the original values. Keep the newest valid regular slot unless a strictly newer pending layout passes the checksum, resident, layout and full dresser checks.
- Repair writes the recovered generation to its parity slot and verifies it without advancing it. Normal loads do not rewrite layouts. The mod never fills an empty dresser slot from a layout. A blocked tile stays reserved until the obstruction clears. [Ordinary Y pickup](ground-restore.md) now triggers a local retry. A changed dresser slot invalidates the display instead of moving or copying the item.

The native save and SD files are still separate writes. This protects the tested interruption window. It cannot restore destroyed native data, guarantee recovery from media failure, or identify every unrelated rollback. A resident match alone is insufficient to trust a pending layout. A checksum is an integrity check, not proof of authenticity.

## Azahar results

R316–R319 used muted, disposable EUR Welcome amiibo 1.5 profiles derived from the [developed-town test](developed.md). Each cluster began with 32 backed pieces. Controller automation used the native save menus. Fault injection was confined to diagnostic copies. No release includes the driver.

| Scenario | Observed result |
|---|---|
| R316, Save and Continue followed by Save and Quit | Both stored player checksums matched before commit, after commit and on disk. |
| R317, skip publication after Save and Quit or write only 113 bytes | Both first attempts fell back to generation 14. Startup changed player byte 0x57AA from E4 to E6 and changed the first checksum. Matching only at first outdoor input missed the pending file. |
| R318, same interrupted and torn fixtures with the early checksum capture | Both repaired generation 15 and loaded all 32 actors with the lamp on. One profile advanced from January 16 to 17 using an isolated one-day clock offset. Both saved generation 16 afterward. |
| R317/R318, pick up lamp with Y and skip publication after Save and Continue | Recovered generation 23 with 31 backed displays. The lamp moved to a pocket, decreasing the dresser lamp count by one. A clean save retained the pickup. |
| New staged copy paired with the previous native save | Ignored generation 11. Loaded generation 10 with the lamp off. This simulates an uncommitted native save. |
| Both normal slots damaged, matching pending file intact | Recovered 32 actors at generation 16. |
| Newest slot and pending copy damaged | Warned and used the previous generation with 32 backed actors. |
| All three copies damaged | Warned and showed zero actors. A game save left the damaged files byte-identical for diagnosis. |
| Full pockets | Y reported full pockets. Save and Quit and restart kept 32 backed pieces and zero empty pocket slots. |
| Unwritable destination | A directory occupied the destination filename. Save and Continue reported failure and kept the dirty state. Restoring the file and saving again published generation 21. Cold reload retained the new lamp power. |
| Changed dresser ownership | Swapping two different reserved items detached only their displays. After save and reload, 29 of 31 remained. Neither item was generated or deleted by recovery. |
| Public works project or dropped item over the lamp | Moved an existing building record onto the anchor in one closed copy. Placed a ground item there in another. Both loaded 31 actors and kept 32 reservations. Saving left the layouts unchanged. Removing the obstruction and restarting restored all 32. This checks completed map changes, not the construction ceremony. |
| R319, furniture disabled | With all outdoor hooks and memory changes disabled, a controller-only test plugin reached town. The live 80 pocket bytes and 720 dresser bytes matched the backup exactly. This tests ownership after disabling the mod, not an SD uninstall on console. |

The skipped-write driver allowed native saves to finish and omitted only the final layout publication. These are controlled filesystem states, not power cuts on a real console. Host tests also flip each of the 1,828 pending bytes in turn, reject wrong save stamps, keys and reservations, and exercise incomplete slot files.

## Street lamp projects and stored furniture

If construction covers a display, keep the matching layout files and leave the reserved items in the dresser. A [matching project anchor](ground-restore.md#live-project-anchors) can temporarily hide a whole table and its contents. The group can return after the site and ground clear and the player steps away.

The building list and the town project have separate CRC32Cs. On EUR Welcome amiibo the town checksum at 0x53424 covers bytes 0x53428 through 0x718FF. The project starts at 0x6E2A4, with state at +2 and the structure at +12. See [SvTownData](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Sv/dSvTown.h#L610). The checker reports the state without assuming a donation or ceremony completed.

Use private copies only. R1706 tried project states 1 and 2 with street lamp BE but no matching building. The game cleared all four records. R1707 retained projects in the four copies with matching regular building slot 55 at (41,30). State 1 remained 1 and 2 became 4. The two flag controls and the two adjacent-structure controls lacked a matching regular entry. None retained the project.

R1708 advanced the clock a day in those four copies. C and D had no furniture at the site and retained all 32 actors. Y and Z kept the table and both children hidden. In the four other copies, use fresh matching pairs at (43,29). A, B, U and V each hid one piece. In every case the native wall predicate covered the anchor while its ground item was empty and no lock was present.

For R1709 close the copies and clear just the project, matching building and its count, then update the two checksums. Preserve unrelated changes from the prior day. Restart without editing either furniture layout. Across the eight profiles all 252 placements returned, including both tables with two linked children each. The four residents' pocket and dresser contents matched the pretrial copies. This tests cold recovery with prepared project data. Player-driven construction, donations and demolition remain open.

Run `python tools/compare_projects.py local` with the private traces. Each 16-word sample records actor count, index, four project words, active mask, wall mask, dormant mask, table actor, child count, linked count, placement mask, ground item, lock and input. The 5-by-5 masks use bit 12 for the anchor. Sample them every 100 updates after settling.

## Adjacent tables and interrupted saves

R2092–98 use disposable EUR Welcome amiibo 1.5 profiles in muted Azahar. Run `python tools/check_adjacent.py local` on the private snapshots and traces. The initial layout is prepared in copies. The game performs the pickups, Save and Quit operations, and recovery.

### Layout and controls

1. For A/B/C/D/U/V/Y/Z use n from 0 through 7. Start from the corresponding R2006 pre-save. Clear the first resident's pockets in the copy. Reserve dresser slots 0–5 for two ranch tables (29F0), metronome (2BF4), laptop (2D56), judge's bell (2B22) and globe (2B7B). Recalculate both player checksums.
2. Seed generations 39 and 40 with the same six pieces. Table anchors are (40,29) and (42,29) with height 112. Place the four upper items in columns 40–43. The left two use row 29 and the right two row 30 for even n. Reverse rows for odd n. Turn each piece by (n + dresser slot) modulo four. Use pocket and reservation numbers matching the dresser slots. In U/V/Y/Z use record order 4, 2, 1, 5, 3, 0 and point each child at its parent record plus one. This tests children appearing before their support in the file.
3. R2092 starts from `adjseed{lab}`. Face north from Z 1007 at each target column centre. Press Y for four updates at 360 and 480 on the inner pair, near first. Press Start at 900 and confirm at 1008 and 1108. R2093 starts from `mount2092{lab}/post`. Target the outer columns west then east and collect the two tables at 600 and 720. Save again.
4. R2094 starts from the R2092 saves with just the last checksum byte of generation 41 XORed with 1 in `adjbad{lab}`. Keep the matching pending copy and repeat R2093. Require the original generation 41 bytes back in the repaired slot, correct actors and pickups in town, and valid generation 42 and recovery copy after saving.
5. Record 3,600 rows of 64 little-endian words in Pa files. Store profile, tick, room, gameplay sample, buttons, clip, action, generation, 16 pocket words, then up to six groups of item, yaw, XYZ and slot in the high half with parent in the low half. Finish with count, player XZ and heading. The plugin index differs from the engine slot by one on C. R2097 and R2098 repeat C's initial and damaged boots using the actual slot found by matching the actor pointer in the game's table.

### Results and the blocked table

All 24 main saves passed. Seven layouts restored both tables, all four children and the expected rotations. D's flower at (41,29) blocked the left table. The table and both attached items stayed reserved while the right-hand table remained usable. All eight checksum failures recovered generation 41. The previous file, resident identity, inventory ownership, saved links and native checksums passed. Direct slot checks on C confirmed both supports and the correct children in both repeats.

R2095 uses two copies of the D result from R2093. Stand on the flower at 350, press Y at 372 and move away at 480. The three actors appeared on 481–483. The laptop's parent index was still unset at 483 and both links were valid at 484. In Z only, move out of streaming range at 900 and return at 1100. Both copies restored all three pieces and saved the flower in pocket 0. Capture 4,200 rows with Start at 1500 and confirmations at 1608 and 1708. The unchanged layout remained at generation 42.

R2096 restarts both saves and picks up the metronome, laptop and table at 360, 480 and 600. The flower remained in pocket 0. The table used the next available pocket, 6. Both generation 43 layouts were empty and each of the six furniture pieces had exactly one pocket copy. These checks cover a damaged layout checksum with an intact matching pending copy. They do not simulate loss of the SD card or an interrupted native save on hardware.

## Cold starts for floor appliances and opening poses

R2099–2101 cover all 53 floor-placeable models in classes 8, 9, 10, 42 and 48 on EUR Welcome amiibo 1.5. The wall appliance 2CD6 is excluded. These cases use the saved pose bits. The two resting states can mean different things for different models.

Run `python tools/check_floor_poses.py local` with the private Azahar snapshots. For each A/B/C/D/U/V/Y/Z copy, start with R2092's A seed town and replace the first seven dresser slots and layouts. Use the IDs in each column from top to bottom as slots 0–6.

| Tile X,Z | A | B | C | D | U | V | Y | Z |
|---|---|---|---|---|---|---|---|---|
| 40,28 | 303A | 2C91 | 2E58 | 3025 | 3082 | 2A96 | 2B45 | 2E37 |
| 39,25 | 2E56 | 2E57 | 2E63 | 2F9C | 2FA2 | 30A6 | 30C6 | 2B46 |
| 42,25 | 2B55 | 2B84 | 2B85 | 2B86 | 2BAA | 2BF4 | 2C1B | 2C32 |
| 39,32 | 2C40 | 2C41 | 2C84 | 2CA5 | 2D00 | 2D3A | 2D53 | 2D5D |
| 42,32 | 2D9C | 2DA9 | 2E50 | 2E72 | 2E88 | 2E9F | 2ECD | 2EDC |
| 45,25 | 2EE0 | 2EE2 | 2EE7 | 2EED | 2F06 | 2F21 | 2F22 | 2F63 |
| 45,29 | 2F9B | 2FB5 | 2FF9 | 2FFB | 301D | 2B84 | 2B85 | 2B86 |

Seed generations 39 and 40 with turn zero, height 112 and saved pose 1. Recompute the second resident-section checksum for the first player and both layout fingerprints. Boot from `poseSeed{lab}` and then use the preceding `mount{run}{lab}/post` files for each subsequent boot. Position the player facing north on the centreline 15 units past the south edge, 40 updates before tapping. Hold A for five updates starting at 320 and repeat every 180 updates. Start at 1700, confirm at 1808 and 1908 and wait for title.

Capture 4,400 rows of 64 words in Pa files. Use the eight leading fields from the adjacent-table test, followed by seven groups of item, class, native pose, saved pose, actor state, pending budget and actor XZ. Two-cell furniture can switch pivot ends on approach. During collection the driver appended these traces to R2092–94. Preserve the joined recordings privately, check both consecutive zero-based tick sequences and separate after the original 3,600 rows. Both suites passed again after separation.

All 24 Save and Quit operations passed. Each of 56 placements including three repeats changed from pose 1 to 2, back to 1 on the next launch, then to 2 again. The 50 [indoor references](appliances.csv) matched transition duration in both directions. For 2C1B, 301D and 2BF4 the check covers the observed state sequence and persistence only. The metronome passes through state 1 while stopping. Each previous layout stayed intact and the updated payload changed only generation, saved pose bits and checksum. All pocket and dresser bytes stayed unchanged. These tests do not measure sound, screen contents, startup appearance before update 250 or hardware performance.

## Neighbouring floor lights across restarts

R2107–09 exercise the 66 non-wall class 1 light candidates from the EUR Welcome amiibo 1.5 catalogue on muted Azahar. Use `python tools/check_group_lights.py local` with the private captures. The first trial, R2106, used rows 25, 28 and 31. No actor appeared in the sixth position (45,28) across eight town copies. B also entered action 15 at 741. The recordings do not identify the obstruction or caller. Keep that trial out of the successful counts.

### Setup

Use eight copies of the cleared A town from the adjacent-table test. In order ABCDUVYZ, take every eighth item starting at that profile's zero-based index from the ordered list in the checker. Wrap around for six repeats. Arrange nine models at X 39, 42 and 45 on each of Z 25, 29 and 32 in row order. Give each the corresponding pocket and dresser index, turn zero and height 112. Alternate saved poses 1 and 2 by profile plus index parity. Prepare resident checksums and layout generations 39 and 40 in `litSeed{lab}`.

Use the [floor pose route](#cold-starts-for-floor-appliances-and-opening-poses) with 140 updates between taps. Start from the previous save for each new boot. In Pa records, follow the eight leading fields with nine groups of item ID, native power at 834 hex, shade flag at 7A3 hex, saved power and pending restore counter. Words 53–60 contain point light enable, falloff, light XYZ, player XZ and light pointer.

### What the test measures

The village uses a single point light. From update 250 through 1649 the verifier checks the source against the nearest eligible switched-on piece using player position at the preceding poll. Either source is valid on a tie. Item 2A14 is switchable but excluded by the plugin's point-light rule. The check also covers the initial fade to 100 in ten steps and rejects a saved-off source during startup. It measures state flags, light placement and falloff. It cannot establish the rendered shade, brightness on scenery or physical GPU performance.

R2109 A entered action 15 at 881 and returned to idle at 1174. Lamps 4–6 (zero-based) missed their changes. The rest switched normally. The verifier checks the interruption and all nine saved values separately. R2110 repeats A from the unmodified R2108 result. There is no input-owner trace for the interruption.

Across 24 completed sequences, all 216 taps changed the targeted switch and shade flag at +6. Other switches retained their previous values. The nearest light check passed through every settled movement and tap, including the additional interrupted sequence. All 25 saves passed player, building and town checksums, resident inventory comparisons, previous generation checks and pending recovery comparisons.

## Saved switch flags on the first update

R2114 and R2117 used the [nine-piece light route](#neighbouring-floor-lights-across-restarts) for all [136 switch cases](switches.csv) in muted EUR Welcome amiibo 1.5 Azahar copies. Across 144 placements the first actor sample had the on flag at 7A3 hex for 59 saved-off switches. The affected models were in classes 2, 6 and 61. Their state at 834 hex and their saved power were already correct. The next update corrected the flag, so a settled-state check missed the discrepancy. These traces do not establish whether the player saw a flash or heard a sound.

The plugin now sets both switch bits through the game's guarded setter during stationary creation for those saved-off devices. It checks the linked table and method before calling the setter. The regular restore path still verifies the state after initialization. Fresh Display, unknown power and the save format are unchanged. This adds no polling or per-actor storage.

To reproduce with private saves and Pa traces, use `python tools/check_cold_switches.py local`. The columns in ITEMS are the eight power0 profiles followed by eight power1 profiles, each in ABCDUVYZ order. The first row holds all eight 3×3 models and eight 2×2 models. Repeated cases fill the final row. Use the same sites, height, indexing, initial generations and sampling as for the nine lamps. Seed power as one plus the parity of the column, row and batch sum. Each tap holds A for five updates starting at 320 plus 140 times the zero-based row. Save and Quit at 1700 with confirmations at 1808 and 1908. Restart from each preceding save.

R2120–22 and R2123–25 covered the first and second batches respectively. All 136 models started in both states over three launches per profile. The first switch flag matched the save for all 432 placements. All 432 taps changed just the intended switch at +6. The verifier follows native motor state 2 for ten updates on shutdown. On 2B36, 2C19 and 2C1A it expects hand warming clip 608 at +7, 609 at +72 and idle at +104. All 48 saves passed the previous and current layout, recovery journal, inventory and checksum checks. This test covers Save and Quit on the floor. The [lamp comparison](wall.md#mixed-wall-and-floor-lights-after-restart) also covers supported actors.

The same flag issue affected floor lights. The revised `python tools/check_group_lights.py local` checks the first actor sample and every subsequent update through the start of the settled checks. R2107–10 had 113 incorrect initial flags including the interrupted sequence. R2126–28 repeated the three full cycles with the setter enabled for class 1 as well. All 216 initial flags matched their saves. All 216 switches passed the power, nearest-light and fade checks. The 24 saves retained their expected layouts and recovery copies. See [wall lights](wall.md#mixed-wall-and-floor-lights-after-restart) for the supported models.

## Pickup interruptions and recovery after an unchanged layout

The native inventory checksums can change on a save that leaves the outdoor furniture exactly where it was. The old plugin skipped the recovery file in that case. Its checksum pair no longer matched the save. If the newest regular layout was then damaged, loading selected the previous generation, which could have different power settings or positions.

After a successful offline commit, the plugin can now update the last 12 bytes of an existing matching recovery file. These bytes contain the two player checksums and the file checksum. It rereads and verifies the result. Both regular slots and the layout generation stay unchanged. For Save and Quit, the game unloads a clean layout before confirming the save. The plugin keeps only its resident key and generation (eight bytes) and rereads that slot for the same resident after confirmation. A new session or layout load clears this information. The ordinary path for changed layouts still stages the next generation before the native commit.

The update requires matching ownership, generation, layout contents, dresser reservations and a valid recovery file. It skips missing or damaged journals and does not invent missing furniture. The write happens on save, with no file checks during normal movement. An interrupted checksum update can still leave the recovery copy unusable. Keep the regular slots, pending file and native save together when backing up.

### Pickup tests

Run `python tools/check_pickup_interruptions.py local` with the private EUR Welcome amiibo 1.5 Azahar traces and snapshots. All test inventory changes and injected animations were confined to disposable copies.

* R2158 uses the [two-cell TV setup](tabletop-audit.md#a-two-cell-tv-across-different-supports) with one ranch table per trial. Use the long 1,240-update interval. Fill the pockets with 2BC7 at 620 except for the test openings. Press Y at 700. In A/U, full pockets triggered action 41 from 701 through 813. Use B every 24 updates from 778 to dismiss. Both scenes kept the TV attached and on. Clear pocket 5 at 980 and retry at 1000, then clear 9 at 1100 and take the table at 1140.
* B/V start with pockets 1 and 12 free and fill 1 at 702. C/Y start with only 12 free and clear 1 at 702. Both scenes transferred at 704 to the first pocket still free, then took the table at 1001 after opening pocket 5. D is the one-free-slot control. Z fills its last opening at 702 after starting the pickup. The outdoor reach played, but the TV stayed attached and powered until the successful retry. The verifier compares D/Z only before the inputs diverge.
* R2159 uses outdoor U/V/Y with slots 1 and 12 free. Replace clip 166 with clip 159 at +1, +2 or +3 through the same native animation call. All three cancelled the transfer and left no pending pocket sound. The retry succeeded. Z lets the original pickup complete. Record the same 3,700 rows as R2157, using word 8 for filler and empty masks from 620. On R2159 words 26–29 contain the original requested clip with replacement result in the upper half, subsequent requested clip, pending pickup and pocket sound bits and current animation frame.

### Cold checks and damaged slots

Use the eight [R2136 layouts](tabletop-audit.md#powered-items-on-adjacent-tables). Record 3,400 Pa rows of 64 words with the R2136 fields through word 60. End with the replacement result, requested animation and pending transfer/sound bits. Stand at X 1296 Z 879 and press Y at 320. Use Start at 650 and A at 758 and 858 for Save and Quit. Save and Continue adds Down at 820.

1. R2160 fills every pocket at 290 in A/B. In C/D leave slot 12 free and fill it two or three updates into pickup. U/V/Y/Z leave slot 12 free but replace the pickup clip at +1, +2, +3 and +3. All eight native saves retained the displayed items. All had an old player checksum in the recovery file.
2. R2161 and R2162 retry and inspect the result. On retry, clear the pocket matching the zero-based profile number at 290. Save after the successful pickup. Restart without saving again. Generation 43 contained 11 pieces and the returned item occupied the freed pocket. R2165, R2166 and R2168 repeat these three stages with the fix.
3. R2163 starts from separate copies of R2160 with only the last checksum byte of slot 0 toggled by one bit. All eight loaded generation 41, with the eight child power settings reversed. R2164 tried refreshing an active layout after commit, but Save and Quit had already cleared it. The final build retains its identity across this transition.
4. R2165 and R2169 run the failed pickups again with Save and Quit and Save and Continue respectively. R2167 and R2171 repeat the damage test on those saves. Verify the recovered generation and all actor flags, pivots and links, the original slot bytes and the full inventories.

The host recovery test also rejects a different key, generation, changed power, corrupt journal and unusable checksum pair. It simulates cutting the 12-byte update after each byte. Physical SD writes and actual power loss still need separate testing.

All 16 repaired layouts matched the original generation 42 files byte for byte. Both regular slots stayed unchanged during the preceding clean saves. The corrected retries and subsequent restarts passed in all eight copies. This verifies the specific interrupted pickups and simulated checksum damage on EUR Welcome amiibo in Azahar.

### Recovery files that must stay untouched

R2172 and R2173 repeat the failed pickups above in separate EUR Welcome amiibo 1.5 Azahar copies. Start from the same R2136 files each time. Change only the pending file using `guarded_files` in [the pickup checker](../tools/check_pickup_interruptions.py).

| Profile | Pending file |
|---|---|
| A | Missing |
| B | Final four bytes missing |
| C | Incorrect outer checksum |
| D | Invalid layout checksum inside an intact envelope |
| U | Different synthetic resident key |
| V | Generation 43 with unrelated player checksums (1, 2) |
| Y | Previous generation 41 |
| Z | Generation 42 with the previous eight power settings |

Recalculate checksums after the deliberate changes in U through Z. Both regular slots remain intact throughout the setup. These cases test refusal to refresh an unrelated or invalid recovery copy when the furniture has stayed put.

All eight Save and Quit runs and eight Save and Continue runs changed the native pocket checksum and advanced the save counter by two. Both layout slots and every supplied pending file stayed byte-identical. A stayed absent. Each continue returned to the village with four tables, eight attached items and the expected power states at generation 42.

R2175 starts from R2172. Free the same pocket as in R2166, retry Y and save. Each changed layout produced generation 43 and a fresh recovery file. All eight matched the respective healthy R2166 controls byte for byte across layout files and resident inventories. The valid generation 42 stayed in slot 0.

R2176 restarts from R2175 without saving. All eight runs restored 11 pieces with the expected attachments and power states. The picked-up item remained in its pocket and the outdoor files stayed unchanged. Run `python tools/check_pickup_interruptions.py local` with the private traces and snapshots to repeat the comparison. Physical SD write failures and other title profiles still need separate tests.

### Repeated saves inside a house

Saving twice without going outside exposed a recovery gap. The first Save and Continue cleared the remembered resident key. The second native save could change the player's inventory checksum again while the outdoor layout stayed unloaded. Both regular layout files remained good, but if the newest later failed validation, its backup no longer matched the save.

Keep the resident key and generation across commits. The next town load or new game session clears that identity. No actor or inventory pointer survives through this mechanism. Each indoor commit still checks the active resident, reloads the matching slot and validates the generation, dresser reservations and journal before updating its final 12 bytes.

#### Reproduction on EUR Welcome amiibo 1.5 in Azahar

R2177 used the earlier code and R2178 used the fix. Start each visit from the corresponding R2136 copy with four tables and eight powered items. Walk through the front door. At indoor update 140 put item 2BC7 in empty pocket 0 in the test copy. At 220 press Start, then A at 328 and 428. Add Down at 390 for Save and Continue. Repeat 900 updates later with pocket 1 on the two-save routes.

| Copies | First save | Second save |
|---|---|---|
| A, U | Continue | None |
| B, V | Quit | None |
| C, Y | Continue | Continue |
| D, Z | Continue | Quit |

Record 4,200 rows of 64 words per visit. Words 0–4 contain the case index, update, room, indoor counter or FFFFFFFF and input. Words 5–8 carry active and unloaded keys followed by active and unloaded generations. Check all resident inventories and native checksums. In both builds, both layout slots stayed byte-identical. All four double saves left a stale journal in R2177. All eight visits ended with matching journals in R2178.

R2181 and R2182 each restarted eight private copies after flipping one bit in the last checksum byte of slot 0. Use the R2162 town trace format. Before the fix the four two-save cases fell back to generation 41, reversing all eight child power settings. The single-save controls recovered generation 42. After the fix all eight recovered generation 42 and restored slot 0 byte for byte. Check actor positions, attachments and power over 370 updates per boot. Native startup advances the save counter once and can change the first player checksum after Quit. The inventory checksum and all pocket and dresser contents stayed intact.

Run `python tools/check_house_saves.py local` with the private captures.

### Restarting without an explicit save

The game writes at startup. After Save and Quit this changed the first player checksum in four of eight R2182 copies. The backup still carried the earlier pair. R2183 damaged the latest slot in those eight copies and restarted again without an intervening manual save. All four Quit cases fell back to generation 41 and reversed the eight child power settings. The four Continue cases recovered generation 42.

On opening the village, check the pending copy against the pre-startup checksums before considering any change. If startup changed the checksums, refresh only the same resident's matching generation and layout, with all reservations still backed. Recheck the original stamp after reopening the file for writing. Apply the same rule after a successful slot repair. The refresh writes and verifies the 12-byte trailer. It adds no per-frame work.

Use [the house save checker](../tools/check_house_saves.py) with the same R2178 saves and R2162 trace format on EUR Welcome amiibo 1.5 in Azahar.

- R2186 started A through D with both slots intact and U through Z with the last checksum byte of slot 0 toggled by one bit. All eight had valid recovery copies for the new native save. The four Quit journals changed only in the trailer. In A, table 0 appeared at update 281, after the diagnostic reset the player's position at 280. The children appeared at 282 and 283. From 284 all links, positions and power states matched for 370 updates. The trace does not establish the cause of the delay.
- R2187 toggled the same bit on all eight resulting saves and restarted. All eight repaired slot 0 byte for byte without changing slot 1, the journal or any resident inventory. Each restored four tables with eight attached devices at generation 42.
- R2188 repeated A unchanged. All four tables and eight devices were present by update 250. In B and D, invalidate the first or second player checksum respectively while preserving the journal checksum. C, U, V, Y and Z use the earlier guard fixtures for corruption, another resident key, newer unrelated data, older data and different power states. All seven ineligible journals stayed byte-identical, as did both layout slots.
