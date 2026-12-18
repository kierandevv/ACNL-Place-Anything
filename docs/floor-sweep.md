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

R1321 tested the twelve decorations with the regular shovel and axe. In all 24 trials the player stayed idle, the actor state stayed unchanged and Y put the item back after stowing the tool. Four judge’s bell controls reached clip 619 and triggered again after stowing. Use [the equipped tool procedure](engine.md#reproducing-the-tool-checks), one tool per seven trials in town, shovel on U and V, axe on Y and Z. The checker also reads the initial R1320 shovel failures from A and B. These checks do not cover digging beside an actor or diagonally across its corner.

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
