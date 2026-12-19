# Developed towns and cold saves

## Cold approach and house visits

[Run measurements](door-approaches.csv) · [Verification script](../tools/check_door_approaches.py)

A house transition clears the remembered last record. In the single-pool Hardware32 configuration at limit 32, an initial group of tables could load its high-cost appliances before smaller floor items. This left too little contiguous memory for the last requests. The earlier distance test had two villagers standing on the tables during initial loading, which changed the order.

For a group with exactly 32 records in the retention area, at least 16 already in loading range and all its attachments in loading range, include the remaining floor records in the batch. Keep the final nearby attachment by record index behind other eligible requests unless the grouped loader already has a matching successful order. An attachment with no other eligible request can load immediately. This scheduling choice does not estimate individual asset sizes. Other combinations can still hit the memory limit. No radius beyond the existing 13-tile retention area is used. The normal limit, opt-in second pool and allocation guards are unchanged.

### Private EUR Welcome amiibo 1.5 Azahar route

Use the eight R2217 32-piece inputs with custom building replacements. Start stationary at X 1296 Z 892 with no forced NPC positioning. At update 530 position the player at the house entrance and use the stick and A to enter. Leave using downward stick input. Repeat for three complete house visits. After each exit, set the next starting position once the town has loaded. The first two returns use horizontal stick input starting at update 45, from X 1600 and X 1056 respectively at Z 912. The last repeats the stationary start. Check the room sequence and player displacement independently. The diagnostic positions the player at route endpoints. It does not walk the entire distance from the house.

R2248 used X 1792 for the eastern start. The player stopped at X 1678 with only 18 pieces in range. Exclude it from paired results. R2252, R2256 and R2264 use the same open routes. The eastern approach stops near X 1486 and the western one near X 1310. Capture 6,000 rows of 64 words in the R2243 format. Word 3 packs the visit number above the local update and word 4 also contains held input. Inspect updates 420–519 on each visit for ready actors, correct attachments and power states. Validate the native inventory, resident, outdoor files and checksums after each boot.

| Run | Policy | Full approaches | Model refusals through update 519 |
|---|---|---:|---:|
| R2252 | Previous order | 17/32 | 592 |
| R2256 | Defer one attachment only when all 32 are already near | 24/32 | 302 |
| R2264 | Include the remaining retained floor pieces | 32/32 | 0 |

Each run covers eight launches, 24 house round trips and 16 directional approaches. Refusals include retries for the same record. No run evicted an actor under pressure. The smallest sampled structure opening was 398,812 bytes. Inventory and attachment checks passed. These trials did not measure the visual delay of the last attachment, long walks across terrain, larger groups crossing the active limit or physical hardware performance.

## Returning to a full cluster

[Per-profile results](dense-returns.csv) · [Trace checker](../tools/check_dense_returns.py)

R2233 repeated the [single-pool test](heavy.md#single-pool-clearance-at-32-pieces) in EUR Welcome amiibo 1.5 on Azahar with the new 748 KiB limit. The first approach fit all 32 pieces in each profile. When the player left, the entire aligned opening returned. On the next approach, without two NPCs over the tables, the scheduler placed tabletop devices early. The final cushions could then fail the unchanged 96,000-byte admission check. Only 50 of 96 returns reached 32 ready pieces. The minimum ready counts were 29 in D, 31 in U and Y, and 30 in Z.

When a tabletop or mounted item completes a single-pool group of 32, the mod remembers the record mask and that last index in memory. On a subsequent grouped restore of the same nearby records, it leaves that item until the other eligible pieces have loaded. The ordinary walking priority stays in effect while moving. Changing the layout clears the hint. It holds no actor pointers, does not change saved data and never bypasses collision, attachment or memory checks. A different group, an initial load or a scene reset cannot rely on an earlier fit.

### Route and checks

Use the same eight R2217 layouts and initial villager release schedule. R2238 repeats R2233 with the fix. For R2239 use the B building section from R1970 in seven profiles and C in profile C with the compact models. Replace only the building section at 0x4BE80 through 0x5033B in private copies. Each town has 50 normal buildings. The normal building ID counts are 32 in R2233 and R2238, then 26 and 40 in R2239. LayeredFS reported 318 distinct structure replacement paths per launch. This does not mean every model appeared on screen.

Record 7,400 rows of 64 words. Starting at town update 700, move to X 2096 Z 2144 for 160 updates, then return to X 1296 Z 879 for 220 updates. Repeat 12 times. This is a diagnostic distance jump in a running town. It does not cover normal walking or indoor transitions. Words 5 and 6 are the slot and record masks. Word 60 marks each matching actor with at least 30 matrix updates. Words 61 and 63 give the largest aligned openings in the model and structure heaps. Check the final 40 distant updates and final 20 nearby updates per cycle, including eight tabletop links, poses, power and coordinates. Verify all resident inventories, both layout slots and the current recovery file against the expected controls.

### Results and clearance

R2238 reached all 32 on 96 of 96 returns. All had at least 30 matrix updates by 63 updates after the jump. This is a readiness threshold, not a measure of first visible appearance. R2239 reached 32 on 94 of 96 returns. On Y trips 10 and 11, table 0 and both children stayed absent. The aligned model opening was 158,408 bytes, above the admission threshold. That trace lacks positions and cannot identify the cause. The group returned on trip 12.

R2243 repeated the second route with clearance flags in word 4 and player X and Z in words 5 and 7. Table 0 sets bit 0 for player overlap, bit 8 for an NPC refusal and bit 3 for an unsuccessful restore. There were 95 full returns. D trip 2 began at Z 879. By the next update the native position had moved to Z 878.779 and remained there. At update 1243 flags were 9, confirming that the player overlapped the table clearance by 0.221 units. The 117,980-byte model opening still exceeded the required 96,000. The same three records were absent. This reproduces a possible explanation for Y and does not prove that Y had the same cause.

R2244 reset the approach position a second time 120 updates after each return. All 96 reached 32. The earlier overlap did not recur in this run, so it does not directly test release after that specific obstruction. The separate [boundary tests](ground-restore.md#loaded-tables-waiting-for-clearance) deliberately reproduce and release a player overlap.

### Delayed table and model pressure

Repeat the R2239 route on the current EUR WA Hardware32 code using the [return checker](../tools/check_dense_returns.py). R2570 kept the original Z 879 landing. R2571–74 deliberately used the R2243 overlap at Z 878.7791748046875 and moved to Z 879 after 120 updates. All use the 32-piece limit, custom building overrides, resident inventory and both layout copies. Compare the pending file contents to the expected layout and validate its fingerprint, dresser reservations and two checksum words against the actual native save. The native checksum words can change between boots.

R2570 Y completed all 12 returns. Across all copies 94 of 96 returns ended with 32 ready. C trips 3 and 8 ended with one occupied footprint waiting, with record 26 or the group 3, 10 and 11 absent. This queue covers both villagers and loose snowballs. On C trips 9 and 12 a villager blocked table 0 on the first attempt. It returned at +16 and +157 respectively. On trip 11, record 23 joined at +173 and reached its 30th matrix at +202, two samples into the last 20. The original R2239 Y gaps cannot be assigned to a particular obstruction from the surviving trace.

| Approach after player clearance | All 32 ready | Observation |
|---|---:|---|
| R2571 normal single pool | 72/96 | D settled at 29, Z at 30 |
| R2572 change sibling order | 84/96 | D stayed at 29 and Z initially loaded only 30 before the first jump |
| R2573 retire the final tabletop item first, D and Z only | 24/24 | Temporary dips to 26 and 22 |
| R2574 normal policy with [optional pool](hardware.md#optional-extra-model-memory) | 96/96 | No pressure removals during the return cycles |

The table and its children stayed absent during the forced overlap. The table joined at +121. In R2571 on D and Z the second child encountered an aligned opening below 96,000 bytes at +123. Fourteen consecutive pressure removals followed before the child could load. Reversing the order of two remaining siblings at 30 active pieces fixed Z on return but disturbed its initial restore. R2573 instead picked the ready last attachment at the first refusal. It took five removals on D and nine on Z, including the attachment. Neither experiment is enabled in the packaged build.

In R2574 the extra pool was live on seven copies by town update 983. B completed without allocating it. All empty primary openings stayed at 760,520 or 761,052 bytes according to alignment. All 96 returns had 32 ready pieces by +152 including the 120-update hold. This is an emulator result for the opt-in configuration. Keep the physical hardware limits and defaults unchanged.


#### Single-pool recovery after a late table

R2575 and R2576 reached 96/96 with up to 24 and 16 KiB extra respectively and a narrower ordering rule. When the usual last attachment and any remembered tail are already active, Hardware32 breaks a tie between two siblings at 30 active pieces in favor of the higher record. This preserves the initial loading order when the usual last piece is still waiting.

R2578 limits the [extra 16 KiB](heavy.md#single-pool-clearance-at-32-pieces) to a single 32-record group with attachments at heap creation. A, C, D and U qualified. B, V, Y and Z kept the smaller pool. The minimum structure opening was 398,812 bytes. Each of the eight EUR WA Azahar copies completed 12 forced returns. Table 0 joined at +121, child 5 at +122 and child 4 at +123. D and Z still had 101,064 and 101,596 contiguous bytes respectively before the last admission. All 32 reached 30 matrix updates by +152. No pressure removals occurred in the 220-update return windows. Inventory, layout recovery, attachment and power checks passed. This test deliberately clears the player after 120 updates. Other obstructions can still delay restoration.

See the [48-record control](streaming.md#single-pool-check-with-48-records) for moving between groups.

#### Earlier return series

Across 384 post-change returns, 381 reached 32. All 40 boots including the baseline preserved expected inventories and outdoor files. Each profile returned to the same empty aligned model opening on every trip, either 764,616 or 765,148 bytes. The smallest sampled structure opening was 398,812 bytes. These checks do not establish physical console performance, unrestricted capacity or absence of leaks in other heaps.

## Original developed town fixtures

Hardware32, European Welcome amiibo 1.5, Azahar, offline. These are three synthetic building layouts derived from one disposable town. Each has 30 extra public works projects, 50 normal building records and one event record. LayeredFS reported the 318 distinct building replacement paths in each profile. Only a subset of those models appears in any given town.

| Layout | Emulation | Added styles | Distinct normal IDs | Custom files | Ready after the fix |
|---|---|---:|---:|---|---:|
| A | New 3DS | 12 | 32 | Original padded set | 32 |
| B | Old 3DS | 6 | 26 | Original padded set | 32 |
| C | New 3DS | 20 | 40 | Static compact copy | 32 |

The cluster used eight fans, a green lamp, a desktop TV and 22 ordinary cushions. A local diagnostic driver populated the first layout in memory on each disposable copy and supplied movement and menu inputs. Restarts only moved the player to the cluster. No save states or layout reinjection were used on reload. The driver ran muted with a 650% speed limit. This measures correctness under repeated loads. Physical console timing and manual placement need separate tests.

## Extra model pool with custom buildings

R1970–73 repeat the [Hardware32 panel comparison](panel-density.md#hardware32-with-regular-graphics-sizes) on EUR Welcome amiibo 1.5 in Azahar. Each town held 50 normal buildings, 16 simple panels and 16 mounted lights. All profiles used cap 32, regular graphics heaps and a disabled wall placement flag. The trials compare restoring existing mounts with and without `OutdoorPool.flag`.

| Layout | Profile | Emulated device | Distinct normal IDs | Replacement set | Lights |
|---|---|---|---:|---|---|
| A | 0, 1 | New, Old | 32 | Padded | Repeated |
| A | 2, 3 | New, Old | 32 | Padded | Mixed |
| B | B | Old | 26 | Padded | Mixed |
| C | C | New | 40 | Compact | Mixed |

Profiles 0–3 use the same R1917 saves as the stock runs. For B and C, copy the matching building section including its checksum at offsets 0x4BE80 through 0x5033B from the corresponding developed town into a disposable copy of profile 2. Keep its town and furniture records together. The location of the house and panel cluster must be clear. C uses the compact building files because the padded set failed independently of the plugin.

Run `python tools/compare_extra_pool.py local --buildings` with the private snapshots and traces. Use the same timing as R1964–67, with LayeredFS enabled throughout. Start with the flag absent for R1970 and present for R1971–73. R1972 visits the house three times and saves. R1973 starts from that save in a fresh process. The native counter advances once even on a normal boot, so the checker expects advances of one, one, two and three from the seed. It checks all 50 building entries, each resident's inventory, layout records and links, save checksums, and the emulator logs for all 318 distinct replacement paths and memory errors.

All six single-pool controls stopped at 24 pieces. With the extra pool all six reached 32, including 16 lit mounts. All 18 house returns, six cold starts and 24 distance returns with the flag enabled restored the full group. Each resident retained the expected inventory. The 50 normal building entries, outdoor generation, support links and saved placement records matched their starting values. The 24 logs reported 318 distinct replacement paths each and no unmapped accesses or application exceptions.

The [later memory balance trials](panel-density.md#balancing-stage-and-graphics-memory) repeat these checks after mixed lamp replacements. In the original trial the minimum sampled stage opening after allocating the extra pool was 139,424 bytes in A and B and 189,748 bytes in C. A and B had only 8,352 bytes above the 128 KiB guard at that checkpoint. C differs in layout as well as asset padding, so the gap cannot be attributed to compaction alone. These samples do not measure total free memory, unsampled loading spikes or performance on a physical console. Keep the extra pool optional.

## Two independent failures in C

1. The original padded override set produced 1,352 UnmappedAccess log entries even with the plugin disabled. The same no-plugin check produced zero with stock buildings and zero with the compact set. The untouched padded configuration failed this test. Avoid saving if the game reports memory errors.
2. With the compact set and the plugin enabled, all 32 records had dresser backing but zero actors restored. One native actor occupied work block zero with no model allocations. Counting it against the mod's registered actors kept the restore queue waiting indefinitely.

The initial fix provided one extra native work block and bank, adding 2,944 bytes of plugin work storage. At that revision the standard buffer was 73,600 bytes and the 32-piece buffer was 97,152 bytes. Only a settled, untracked actor in an aligned block with the observed EUR vtable 0x8F8120, item word 0x206B and state 2 could be excluded once. See the [public bench tests](#public-benches-and-fountains) for the current rules. The furniture masks, model budget, reserve checks and save format are unchanged. In C the native actor retained index 0 and the desktop TV used index 32.

## Static building test copy

Run from the repository with the emulator closed. Use a new destination outside the source. Keep the original files for live building editors that rely on fixed lengths.

```powershell
python tools/compact_strc.py path/to/romfs/Strc disposable/romfs/Strc
```

The utility copies the directory and removes only all-zero tails past the declared end of a little-endian CGFX file with matching DATA and IMAG section lengths. Other files pass through unchanged. The 318 files shrank from 15,413,248 to 5,657,534 bytes on disk. Byte comparisons verified that every declared payload stayed intact. Disk savings do not measure free runtime memory. Use just the copied Strc folder in an isolated LayeredFS profile. The tool does not install anything. No player saves or building assets are included.

## Repeat the save checks

1. Back up the save and its matching Outdoor files together. Use [Hardware32](hardware.md#experimental-32-piece-hardware-test) with an explicit limit of 32 in a disposable profile.
2. Save and Continue with the lamp on. Move far enough to unload all actors twice, returning each time. Switch the lamp off. Save and Quit, close Azahar, then start the game again.
3. Check the lamp and every actor. Switch on and Save and Continue. Save and Quit without changing the layout. The outdoor generation should stay unchanged on the clean save. Restart and check again. Switch off, Save and Quit and repeat the cold check.
4. On a closed copy run the read-only audit. Set the expected count to the **total saved placements** for that player. A town can have more saved placements than currently active pieces.

```powershell
python tools/check_layout.py path/to/garden_plus.dat path/to/Vapecord --buildings --expect-count 32
```

The audit checks the building CRC32C, eight player checksums, latest usable layout and matching dresser reservations. Also compare the reported generation and power with the expected values. An older valid file alone cannot prove the latest save succeeded.

## Results on the corrected build

All **nine cold restores** returned 32 matching actor IDs, each in native state 2 after at least 30 matrix updates. All six distance returns also reached 32. There were zero layout errors in the recorded samples. The lamp followed the sequence below. A and B had already passed three earlier cold loads each before the actor fix.

| Layout | First cold load, off | Second, on | Third, off | Backed on final load |
|---|---:|---:|---:|---:|
| A | Generation 12 | 13 | 14 | 32/32 |
| B | Generation 12 | 13 | 14 | 32/32 |
| C | Generation 8 | 9 | 10 | 32/32 |

Each profile ran Save and Continue twice and Save and Quit three times. The clean quit preserved the previous generation. Final player and building checksums passed, pocket item bytes and normal building records stayed unchanged, and the final two layout files per profile matched their reserved items. The final off-state placement payload was byte-identical across all three profiles.

Each cold return used a 761,856-byte model heap. At 32 ready actors, the largest aligned openings were 171,228 model bytes and 402,908 structure bytes. The latter is only 9,692 bytes above the 384 KiB reserve. Keep the [fallback](heavy.md) and standard limits. More demanding buildings can still constrain the opening.

## Public benches and fountains

R1856–65 used the isolated EUR Welcome amiibo 1.5 U/V/Y/Z layouts from the [ground tests](ground-restore.md#wall-changes-beyond-the-anchor). These are controlled building placements on disposable copies. A town with a yellow bench could restore **zero** displays even far from the bench. The registry waited for a layout record for the game's own seat.

R1859 captured invisible seats 2064 and 2065 at vtable 8EA738 in settled state 2. The game uses one work block for each public bench. Exclude only recognized, settled, untracked actors aligned inside the work buffer from the count that needs matching layout records. Count every occupied block against actual capacity. Keep the existing hammock check. Unknown actors still prevent admission when the counts disagree.

- R1858 used stock models. The fountain B7 at (42,30) blocked a three-by-three area, including an off-centre display in U and a display plus the three-piece table group in Y. The yellow bench A8 at (42,29) prevented all restoration in V and Z. R1859 reproduced the bench failure for A8 through AB.
- R1860 and R1861 covered all eight public benches A8 through AF. Each blocked one stored piece. U/V restored 29 of 30 and Y/Z restored 31 of 32, including both children linked to their table. See the [sitting trials](#sitting-on-public-benches) for interaction checks.
- R1862 replaced existing buildings starting at slot 19 with two, three, one and four benches respectively, away from the display area. The 33-block pool restored 30, 30, 32 and 29 displays. R1864 repeated the same stock-model trial with 36 blocks. All 30, 30, 32 and 32 displays loaded. In Z all 36 blocks had distinct actors.
- R1865 repeated R1864 with the compact static building files for 2,400 updates. Move away at 800 and 1700, returning at 1100 and 2000. All four profiles unloaded every display twice, retained their native seats and regained 30, 30, 32 and 32 displays after each return. Both tables had two linked children. All sampled work offsets were distinct and aligned. No unmapped accesses or exceptions appeared in the logs. Pockets and dressers stayed unchanged across the four residents. This trial did not save a new layout.
- The standard build retains 25 blocks. Hardware32 now allocates 36 blocks of 2,944 bytes (105,984 bytes, an increase of 8,832). Up to four public seats can coexist with 32 displays if other resources allow. Additional seats can reduce available space. The selectable limit, display masks, model and graphics budgets are unchanged. Physical results remain open.

### Sitting on public benches

R1867–70 tested the eight public benches A8 through AF in four muted EUR Welcome amiibo 1.5 Azahar towns with stock buildings. Place the bench at (42,31) in slot 55. R1867 and R1869 disabled display restoration in the test driver. R1868 and R1870 loaded the usual layouts. The bench footprint excluded record 7, leaving 29 displays in U/V and 31 in Y/Z. R1866 at row 34 was discarded because the player returned to the house before the approach.

For each style, approach both ends twice. Start at X 1360 or 1392, Y 112, Z 1080 facing north. Hold north on updates 40–83 and south on 210–229 of each 320-update trial. All 32 pairs matched on player position, heading, action and clip for every sample. Entry clip 171 appeared at 65, rest 174 at 90 and exit 175 at 213. The player sat at Z 1015, stood at Z 1039 and kept the chosen X.

Wood and Zen benches used invisible seat 2064 and cue 01000959. The other six used 2065 and 01000957. All entry cues started at 80 and all exits used 01000958 at 213. On the first metal bench approach the last active entry handle sample was 84 in the control and 83 with displays. This is a handle timing measurement. See the [recorded duration comparison](#public-bench-audio) below. Console playback remains open.

Run `python tools/compare_projects.py local --sitting` with the private traces. Each row records trial, sample, profile, input, clip, display mask, two player cues, native seat item, two seat cues, XYZ, yaw and action. The comparison checks both endpoints, reports handle duration differences separately and rejects missing or interrupted cues. Pockets and dressers were unchanged. None of the 16 logs contained an unmapped access or exception. These checks cover front entry and forward exit only.

### Public bench side entry and blocked exits

R1871–76 used the same profiles and 16-word samples as the front-entry test. Each file contains four 360-update trials. Hold the approach direction at 40–83, request an exit at 210–225 and try the alternate direction at 280–292. Check with `python tools/compare_projects.py local --exits`.

| Runs | Setup and result |
|---|---|
| R1871 and R1874 | With display restoration disabled at (42,31), approach from the front at both ends and exit west or east. Then enter from each side and exit south. |
| R1872 and R1875 | Restore 29 or 31 pieces. Entry from the west and exit to the west matched the controls through the landing. The east landing at (44,31) held a display. Both attempts per style returned to sitting and allowed a south exit. |
| R1873 and R1876 | Move the bench to (42,30) and restore 30 or 32 pieces. Enter from the east. All four attempts per style to stand south onto (43,31) were refused. The east exit worked on retry. |

All 48 blocked attempts started cue 01000547 at 211, showed clip 178 and action 127 at 212, then returned to seated clip 174 at 249. No player centre entered the occupied tile. The south retry played 01000958 at 283. The east retry played 01000954 at 282 and 01000958 at 298. This covers stationary furniture, not villagers moving in mid-animation.

After an unobstructed west exit the player was standing at (1328,1008) by 255. The separate walk south at 280 diverged in U/V at 283, beside the piece at (40,31). Y/Z matched the control throughout. Compare the west exit through 279 and the west approach through 359.

### Public bench audio

R1877 and R1879 repeated the front approaches without restoring displays. R1878 and R1880 loaded 29 or 31 displays. All 64 entry and exit cues across A8–AF were 1.5937 to 1.6793 dB louder with displays. The furniture listener was also projecting public seats into indoor sound space. R1881 traced both sound calls to the seat position at actor offset 0x2E0. For a matching work block and public seat type, keep the game's outdoor transform at sound start and update. This check also covers the [public hammock](#public-hammock-audio).

R1882 and R1883 repeated the loaded runs after the change. All 64 active durations matched the controls, with gain differences from −0.0223 to +0.0218 dB and minimum channel correlation 0.9999933. Metal bench entry lasted 2,803 samples in all three conditions. The earlier handle observation did not predict a cut in these recordings.

Run `python tools/compare_bench_audio.py local` with NumPy and the private traces and stereo files. The muted Azahar recording build isolated cues 01000957 through 01000959 by silencing unrelated sources. Extract the 32,728 Hz audio with FFmpeg `-map 0:a:0 -c:a copy -f s16le`. Stopping after capture left incomplete container tails. Check all eight bursts and trailing silence per file and compare input and player positions across 1,280 updates. These measurements exclude the full mix and physical speakers. R1871–83 passed building and town checks with unchanged inventories and no logged unmapped accesses or exceptions.

### Public hammock audio

R1884–87 used the same recording method with public project C8 at (42,31) and only cues 0100095A and 0100095B audible in the capture. Run `python tools/compare_bench_audio.py local --hammock` on the private recordings and traces. R1884 and R1886 disabled restoration in the driver. R1885 and R1887 loaded displays. Alternate X 1360 and 1392 for four 400-update trials per profile. Walk toward the hammock on updates 40–83 and return to the starting side on 210–229.

- R1884–85 approached from Z 1088 in U/V with 29 displays and Z 928 in Y/Z with 31. Twelve pairs matched throughout. The other four started at X 1392, Z 928 on the tile occupied by cushion record 6 at (43,29). The walk diverged at update 42. The loaded player reached the hammock two updates earlier, starting clip 186 at 65 and the entry cue at 82. From contact at 63 through 103 the player matched control updates 65–105. The checker excludes the overlapping walk at 42–62 and compares the remaining rest and exit without shifting.
- R1886–87 repeated all eight north approaches from the clear tile at Z 976. Input, clip, action, position and heading matched throughout all eight pairs. Clip 186 began at 54 and the cue at 71. The exit clip and sound began at 213 in every run. No timing compensation was added to the plugin.

All 48 entry and exit recordings matched active durations with absolute gain differences below 0.0004 dB and channel correlation above 0.99999. The captured containers ended early on shutdown. All eight bursts per file and at least one second of trailing silence were present. Building and town checks passed with unchanged inventories and no logged unmapped accesses or exceptions. These are isolated Azahar results. The following trials cover opposite-side exits in the outdoor mix. Physical playback remains open.

### Crossing the hammock with outdoor audio

R1888 and R1889 repeated the four approaches per profile in muted EUR WA Azahar with the diagnostic audio filter removed. Start at Z 1040 in U/V or 976 in Y/Z. Hold the original approach direction again at 210–229 to leave on the far side. Compare the control with restoration disabled against 29 displays in U/V and 31 in Y/Z. Run `python tools/compare_bench_audio.py local --crossings` with the private traces and recordings.

All 16 pairs agreed on player clip, action, heading and position across 400 updates each. Entry began at 54 and rest at 103 from the south or 91 from the north. Exit at 213 used clip 195 toward the north or 194 toward the south. All returned to idle at 250 and ended at X 1392 and Z 977 or 1039 respectively. Building and town checks passed with unchanged inventories and no logged exceptions or unmapped accesses.

The recorded mix contained all 32 expected sounds in each condition. Use the first isolated R1884 entry and exit from the same approach direction as references. Locate four occurrences each by matching first differences. Check spacing against the trace, then require the unshifted waveform to beat every circular shift in each channel. The incomplete container tails occurred after all measured windows with over a second to spare.

Projected gains were 0.9442–1.1493 in controls and 0.9320–1.1572 with displays. The largest paired difference was 0.0960. Median loaded/control ratios across four plays ranged from 0.9877 to 1.0047 by profile, cue and channel. The regression check allows 0.15 absolute variation per play and 5% for each median ratio. Background audio contributes to these estimates. They establish cue presence and similar levels in these recordings. They cannot establish exact sample identity or loudness on console speakers.

### Custom building warning

In R1856 adding a 51st normal building to the padded model set produced memory errors at the title screen in U/Y/Z and later exceptions at PC zero, LR 00B30B4C. V reached town with the bench failure. R1857 reproduced the early memory errors in the same three profiles with plugins disabled. This isolates the early errors only. R1858 with stock buildings and R1863 with compact static copies had no unmapped accesses or exceptions in those logs. R1863 used the seat fix and restored 29, 29, 28 and 31 displays. Avoid saving after a memory error. Preserve original files for editors that need fixed lengths.

Run `python tools/compare_projects.py local --seats` with private captures. Pa files use the R1708 format with slot 55 and regular count in words 3 and 4. Read the 5×5 masks around (42,30) for U/Y and (42,29) for V/Z. Workers files sample 38 entries every 100 updates. Each has six little-endian words for actor address, vtable, item, state, work offset and support index. All snapshots and game assets stay local.
