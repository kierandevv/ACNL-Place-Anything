# Floor model comparisons on EUR Welcome amiibo 1.5

We checked the catalogue against the earlier item columns in the comparison tables and the observed list in tools/catalog.py. Of 1,654 floor candidates, 785 lacked either kind of record. This identifies gaps in the tables. Some of these models may have appeared in other tests. Wall variants have a separate test plan.

## Display, A and Y

[Paired results](floor-sweep.csv) cover 556 of these models. All 556 now have a paired Display and pickup with matching reach and pickup clips, low state byte and furniture cue starts during interaction. That does not cover every orientation, customization, sound duration or rendered effect.

- R1291 used 80 items including lights, displays and moving decorations. Tap A at updates 280 and 368 for five updates each and Y at 450 in a 520-update trial. R1292–97 used 476 more models with one tap at 280 and pickup at 330 of 400. Open pockets at 15, select slot 12 at 65, choose Display at 120 and face the actor at 260.
- The initial room logger mistook an existing 2DE9 for the test item. R1298 excluded existing actors. An unrelated action 42 interrupted 2AE2, 2AE4 and 2AF0 in the house. R1304 repeated these with controls and three hold lengths. Invalid rows remain visible.
- Twelve class-1 floor decorations incorrectly accepted A outdoors. A tap started clip 159 and could change the actor state. In the house the player ignored the same pieces. R1307 varied approach distance. All twelve share bit 0x04 of byte 4 in ItemIndoor. An empty-handed A now defers to the normal structure check. A heavy tool targeting one of these actors is handled separately. The check excludes upper pieces and other classes. Y still picks up the item.
- R1308 tested the rule and R1311 repeated it in the integrated build. All 36 pairs in R1311 matched, including five and fourteen updates of A and a 46-update hold with right input on updates 306–314. The player could walk without grabbing. This checks the normal A path. See the equipped tool checks below.
- A duration row means a sound handle was active for different lengths with matching starts. Of 29 such pairs across 22 IDs, 21 differed by a single update. For 2D7C, 2D7D and 2E7B the difference reached 11 updates and varied across taps within one scene. Measure repeat distributions before changing native sound timing.

Run `python tools/compare_floor_sweep.py A B C D U V Y Z 0 1 2 3 --output results.csv` using private trace directories. Each trial records 16 little-endian words per update in order. They hold item, sample index, slot 12, input, clip, actor phase, state at 834 hex, two actor cues, actor address, field 61C hex, four player cues and player action. Only measurements go in the repository. Review rows preserve the pre-fix differences.

### Equipped tools

R1320 exposed a regression on both shovel profiles. With A forwarded to the shovel on a passive decoration, the player dug on the occupied tile. Y then filled the hole (action 93) and the item stayed outside. The end of the tool handler now consumes an axe or shovel press on that reachable actor without starting a reach or a ground action. The target check still runs after the game's higher-priority checks.

R1321 tested the twelve decorations with the regular shovel and axe. In all 24 trials the player stayed idle, the actor state stayed unchanged and Y put the item back after stowing the tool. Four judge’s bell controls reached clip 619 and triggered again after stowing. Use [the equipped tool procedure](engine.md#reproducing-the-tool-checks), one tool per seven trials in town, shovel on U and V, axe on Y and Z. The checker also reads the initial R1320 shovel failures from A and B. The diagonal tests below cover the later ground decision separately.

### Repeating short sounds

R1317 tested 20 taps per placement at intervals of 72 updates, four placements per model in each scene. The first tap began at 280, pickup at 1740 and the trial ended after 1840 updates. All 480 sound starts came six updates after A. The checker above also reads this run.

| Item | Sound | Room duration, mean (range) | Town duration, mean (range) |
|---|---|---|---|
| 2D7C | 100093C | 16.925 (14–21) | 17.000 (14–21) |
| 2D7D | 100093C | 16.188 (14–21) | 16.538 (14–21) |
| 2E7B | 100093D | 22.825 (18–29) | 22.488 (18–28) |

The durations count updates with the cue present on the actor. The range within a single scene explains why comparing one tap can be misleading. Mean differences were at most 0.35 updates. We left native timing intact.

## Sitting and lying down

[Recorded trials](rest.csv) include 167 additional seats and 62 additional beds plus 29E2, 29EA and 29DF as controls. R1312–14 recorded 168 seat comparisons. Action 42 interrupted R1313 in the house during 2DBF. The next two attempts targeted a stale actor. We excluded indices 42, 44 and 46, then repeated 2DBF, 2DC5 and 2DD5 twice each in R1316 with two control trials.

All 173 valid seat pairs used clips 171, 174 and 175. All 64 bed pairs used 185, 187 and 194. Movement action, clip and yaw matched through exit. Clip and yaw still matched during pickup. After subtracting the scene offset, the largest axis differences from approach through the end were 0.000122 units on seats and 0.000916 on beds. This checks player coordinates, not individual bones.

R1315 exposed a separate problem. All 64 beds played 100095A and 100095B outdoors, the standard hammock pair. The house used ten distinct pairs. The village compares the actor item against 206C hex at 690E5C and 6911B0. A false result selects the hammock sounds. R1318 kept that fallback and reproduced the problem. The new hooks return true for a tracked bed in town so the game dispatches through its own furniture sound table. Other actors keep the game's comparison. Neither hook runs during idle playback.

R1319 matched every bed's cue IDs and starts at updates 309 and 390. The seat cue starts also matched. Cue presence differed for up to four updates per seat trial and six per bed trial. Further checks include side approaches, occupied exits, rolls and the unmodified village hammock on hardware.

Run `python tools/compare_rest.py A B C D U V Y Z --output results.csv`. Use the Display sequence above in trials of 600 updates. Walk north from 37 units away at 276, reverse at 375 on seats or 387 on beds, face the actor again at 478 and pick up at 500. The last five trace words are player XYZ floats, yaw and action. The report stores cue starts as update/ID. R1315 rows are the original failure and R1319 rows show the correction.

### Rolling and leaving the bed

R1337 compared both directions of travel on all 25 double beds. All played clips 190 and 191 after the respective one-update transitions 188 and 189. The first player audio handle started 1000955 at 387 and 477 in the house and in town. The common bed 2C81 was a single-bed control and exited on the far side with 195. All 26 pairs returned the item to pockets. The largest player coordinate difference on any axis was 0.000916 units after removing the location offset.

The exit tile is at the head of the bed. With a northward approach from X 240 and Z 405 in the room, the player rests at X 267 and exits at X 272, Z 337 on a single bed. An obstacle at X 240 leaves the exit free. We discarded R1338 because the obstacle was absent, and R1340 because it was one tile to the side. Both allowed re-entry from the opposite direction during the attempted recovery. The checker requires the TV to remain present for the whole trial and the player to enter the blocked roll state.

Run `python tools/compare_beds.py U V Y Z` with the four private trace directories. Use the same format as the seat trials but record the first player audio handle in place of the state byte's word. The second player handle in R1337 and the TV actor in later runs replace field 61C. Use 760 updates for the unblocked comparison. After entry, walk north at 385, then south at 475 and 565 for double beds. Pick up at 660. For the obstacle comparison use 880 updates. Place the TV at X 272 and Z 336 for singles or 304 for doubles. Translate by 1056 and 608 in town. Attempt the far exit at 385 on singles or after rolling at 385 on doubles, at 475. Reverse at 580 and again at 670 on doubles. Pick up at 780.

R1342 covered all 40 single beds and R1343 covered all 25 doubles with a repeated 29DF control. The blocked side triggered clip 188 for 16 updates and 192 for 36, followed by rest. Sound 1000956 started at 402 for singles and 492 for doubles. The double beds rolled at 387 and 582 with 1000955. All 66 pairs left on the clear side, returned to pockets and played 1000557 at 801. The player action through exit, yaw, clips and measured cue starts matched. Maximum per-axis position error was 0.000916. These trials used the same heading for every bed.

## Complete floor Display and pickup comparison

[The trial index](floor-catalog.csv) has one measured pair for each of the 1,654 EUR WA floor candidates. R1322–32 added the 866 models outside the earlier groups on this page. Each new trial used 360 updates with Display at 120, a fresh approach at 260 and Y at 290. Use the same 16 words as the A tests. We checked both scenes independently, including cases where the same error in both scenes could appear to match.

- The exact item left slot 12 at 138. The tracked actor appeared on that update, played growth sound 1000950 at 165 and changed phase at 184 and 185.
- Every Y request returned the original item on the next update. The actor entered phase 6 with cue 1000951, stayed through Y+7 and was gone at Y+8. Player clip 37 ran from Y+2 through Y+27.
- The first idle clip after the pocket close was at 233 indoors. Outdoors it was at 235 in 840 pairs and 236 in 814. The [plain pocket control](receivers.md) showed the same delay, so the plugin keeps the native close timing.
- Run `python tools/compare_floor_catalog.py A B C D U V Y Z 0 1 2 3 --catalog path/to/Item.bin --output results.csv`. The verifier independently checks the item set, including all seven interrupted trials described above for which we have successful repeats. It selects the last valid pair per ID. The index column counts alternating comparisons within each run, starting at zero.

These results combine several builds on one test save. Timing and actor phases do not establish correct rendering, interaction, collision or persistence in all conditions. They exclude the [119 wall candidates](wall.md), customization variants and other executable profiles.

## Rotated bed exits

Use the 880-update blocked test with the same TV, stick durations and Y input. Translate by 1056 and 608 for town as before. Rotate the approach, obstacle and both stick directions together. Use the following indoor setup coordinates. The second Display column is the starting position for placing a double bed. The two obstacle columns are the player positions for placing the TV facing back toward the bed.

| Walk toward | Display single | Display double | TV for single | TV for double | Approach at 260 |
|---|---|---|---|---|---|
| West | 303,336 | 303,304 | 209,304 | 177,304 | 309,336 |
| South | 272,273 | 240,273 | 240,367 | 240,399 | 272,272 |
| East | 209,304 | 209,304 | 303,336 | 335,336 | 203,304 |

R1383 used 303,336 to Display the double bed. The first 29DF roll ended at 240,341 with the TV beside the exit. Both scenes played 195 and let the player out. Using 303,304 in R1389 put the TV across the exit. A blocked test must include both the failed exit and a successful pickup after leaving the other side.

R1390–91 started the southbound approach at Z 267. On 29F5 the room pushed the player to 271 at update 278 while town advanced to 267.776 in room coordinates. The room reached the bed one update earlier. Keep these starts separate from approaches within the room.

R1382 and R1388 cover the westbound singles. R1389 and R1395 cover the westbound doubles. R1392–93 approach from the west, walking east. The original order matches R1342–43. Start eight pairs later and wrap for R1395–99, then thirteen pairs later for R1402–03. These are offsets into lists of 20 single and 13 double pairs. The last double pair includes the repeated control.

Two early approaches need separate treatment.

- R1382 Z on 2AE7 matched clips and heading. At update 301 the town player was displaced by 1.417 in X and 3.089 in Z relative to the room. The paths converged by 306. R1388 passed. There is no nearby actor log for R1382, so the cause of that transient remains unconfirmed.
- R1392 Z on 2A0B had a villager at X 1232, Z 912 at update 260. The player started at 1259,912 and moved to X 1261.252 before the first stick input at 276. In the room the player stayed at X 203, equivalent to 1259 in town. The outdoor player reached the bed one update early. From R1392 on the optional town log Near plus run number stores four floats per update, giving update number, squared horizontal distance to the nearest villager and that villager's X/Z.

An indoor interruption can start clip 28 just after closing the pocket. Later attempts in that profile sometimes still have the previous bed on the floor. For example, R1382 U returned 2A63 during the trial for 2A9A. The verifier requires a clean matched attempt for every model and direction. After a clip 28 interruption it also compares each stranded town trial with a passing house trace for the same item and direction. It stops allowing alternate references once a pair passes again. Neither of the two movement differences above counts toward coverage.

R1396 and R1402 both lost the indoor 2ED2 trial. R1406 repeated just pair 16 (zero-based) in the original order. R1397 and R1403 covered the doubles. R1398 and R1399 completed the eastbound repeats. All 65 beds now have a clean blocked comparison on all four approaches, including the original northbound trials. The verifier also checked 43 town trials against an alternate passing room recording. These figures cover one flat test area. The two disturbed approaches remain recorded separately.

| Direction of travel | Single models | Double models | Alternate room comparisons | Per-axis error below |
|---|---:|---:|---:|---:|
| West | 40 | 25 | 22 | 0.000184 |
| South | 40 | 25 | 15 | 0.000901 |
| East | 40 | 25 | 6 | 0.000184 |

## Public works hammock

R1404 located the hammock in two isolated EUR WA towns. On disposable copies W and X substitute project C8 at 40,29 for the synthetic project at index 20 and recompute the building CRC. R1405 used eight 400-update trials per town. Alternate X 1296 and 1328. Walk from Z 1024 facing north in W and Z 864 facing south in X. Apply full stick from 40 through 83. At 210 through 229 walk back toward the starting side on trials 0, 1, 4 and 5, and across the hammock on the others.

The sixteen words per sample are trial, update, side (1 or 2), input, clip, selector calls, two audio handles' cue IDs, actor item, requested item, dispatch branch, player XYZ, yaw and action. Read the audio handles from the player before the selector and the hammock afterwards. Run `python tools/compare_beds.py U V Y Z --turns A B C D --hammock W X` with private trace directories.

All 16 entries used the original comparison of 206B with 206C (branch 2). Both 100095A at update 84 and 100095B at 213 played every time. The player entered with 185 or 186, rested with 187 and exited with 194 to Z 975 or 195 to Z 913. Final X was 1328. The original saves, settings, test commands and plugin binaries were restored and compared byte for byte. Physical playback still needs confirmation.

## Occupied seats and blocked exits

R1634–R1637 compared 44 indoor and outdoor pairs on EUR Welcome amiibo 1.5 in isolated Azahar profiles. The 11 models include the exotic bench, massage recliner, ranch chair, polka-dot stool, box corner sofa and space captain's seat. R1636 approached both ends of 2A0F and 2F2A. R1637 tried east on the corner sofa and approached the captain's seat from the east.

Press Y while seated at updates 610–613. Try a side exit at 650–677, either clear or with 2A6C on the landing tile. If still seated, leave through the open face at 740–767. Turn back at 835, collect the seat at 855 and collect any blocker at 950. All 44 pairs retained the seat on the first Y. Eleven side exits succeeded, eleven triggered refusal action 127 and 22 stayed seated without a side attempt. The largest player coordinate difference after subtracting the scene offset was 0.000427 game units. Compare input, facing, clip, actor presence, pocket item and action through the exit. At pickup compare the clip and transfer, since the outdoor action number differs.

### Villagers in the way

R1638 held a walking villager at the centre of the chosen seat or landing tile. The stool could skip the normal approach check and start action 123 directly. All four tested seats allowed the player to stand through the villager. On the ranch chair, the player reached Z 1007 against the villager at 1008 and was then displaced sideways by over 20 units. These are forced overlaps to test collision handling. They do not measure how often villagers take these routes.

Check only the selected tile before the fallback sit request. On exit keep the game's nonzero obstruction codes at 4E18B0 and check the proposed landing cell only after a clear result for a seated player on an outdoor display. R1641–R1642 showed that the captain's seat and the ranch chair's east side still allowed contact after guarding 4E4C24 and 4E4EB4. The third call at 4E4B4C handles that side. Each check uses the existing villager list without copying it or allocating memory.

R1644 held the villager on the seat at 490–583 or in front at 610–703 for 29EF, 2A6A, 2F8D and 2E51. Retry the approach at 616 and leave at 740. R1645 blocked west and east for 29EF and 2A6A, then tried the same direction or south. All four occupied approaches stayed standing. All twelve occupied exits triggered 127. All sixteen clear retries and subsequent pickups passed. A villager arriving during the stand animation and a second resident sitting alongside the player remain separate cases.

R1643 repeated the 32 pairs from R1636 with all three checks installed. All passed, bringing the combined total to 76 pairs with 19 side exits, 19 refusals and 38 unchanged seated states. Maximum axis error stayed at 0.000427. The trace checker also rejected the original stool entry in R1638 C and the missed exits in R1641 Z and R1642 V.

Run `python tools/compare_seat_exits.py A B C D U V Y Z` with the eight private trace directories. Each trial has 1,040 little-endian rows of 16 unsigned words. Read item, sample, pocket 12, input, clip, phase, two diagnostics, blocker, seat, another diagnostic, player XYZ as float bits, yaw and action. For villager trials word 6 (zero based) is the truncated squared distance to the test target and word 8 identifies the villager. For house and town comparisons pair adjacent directories in that order.

## Villagers and bed exits

R1653 held a villager on the target tile before getting out of bed in eight private EUR WA 1.5 Azahar profiles. All eight stood through the villager. In D the player slid almost 30 units along X. R1654 checked the opposite side and missed the same obstruction.

Keep the native result at the two calls from bed sleep (6575DC and 65764C). Only for result 3, a request to stand, check the local outdoor furniture cell. Rotate the resting yaw by −16384 for the first call and +16384 for the second. A villager blocking that adjacent tile returns result 0 so the game plays the directional refusal. Result 2 still rolls on the bed. Reuse the [seat landing](navigation.md#walking-across-a-seat-exit) for actions 134 and 135. No extra route workspace or save data is needed.

R1656 covered north and R1655 covered west, south and east. Each direction tested both sides of 2C81 and 2AE7 and both sides of 29DF twice. The far side of 29DF required a roll at 625. Hold the villager in place from 700 through 784. Try to leave at 715, retry at 805 and press Y from the original approach at 920. All 32 attempts played 189 then 193 or 188 then 192, returned to 187, and exited with 194 or 195 on retry. All reached the intended cell and returned the bed to pockets. In all 24 R1655 trials cue 1000956 started at 732, 17 updates after the input, matching the earlier indoor blocked trials. This measures cue onset, not speaker output.

R1657 repeated the westbound 2AE7 approach with eight live villagers placed at X 1360 and Z 944 ± 32, 40, 48 or 56 at update 520. Aim across the approach until 615. Compare with R1655 D west. In five trials the villager came within 31.5 units and displacement began between 529 and 539, before action 128 at 550. The largest single-axis difference was 13.506 units. All paths converged by 567, before rest at 600. The other three matched throughout. Input, clips, yaw and action matched in all eight. Preserve ordinary walking collision. The earlier R1382 trial lacks a villager log so its cause remains uncertain.

Run `python tools/compare_bed_villagers.py A B C D U V Y Z` on private trace directories. Use 1,040 rows per trial in the seat format. Words 6–8 give squared villager distance to the target, reservation width and villager pointer. Word 10 gives the first player sound cue in R1655 or the reserved X and Z packed as X × 256 + Z in R1656. In R1657 words 6, 7 and 10 hold the walk update count and villager X and Z float bits.
