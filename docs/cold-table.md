# Independent tabletop movement across two saves

Two disposable EUR Welcome amiibo 1.5 towns ran offline in muted Azahar with the 32-piece hardware trial and scripted controls. Each used a copy of the developed town. Three existing dresser reservations were arranged in the copied layout before boot. The game performed both saves. No test wrote to the normal profile.

## What changed

When a tabletop item slid, the relative offsets moved its visible model. Its actor still reported the original world position. R512 reproduced a full tile of error in both directions, even after turning the TV. The existing pickup search used the correct layout cells and could hide the error.

At the end of the slide or once a turn reaches idle, the plugin copies the footprint centre into current and previous XZ and commits world yaw. The same routine runs when the support finishes moving. Surface height, the animated attachment transform, item state and save format stay unchanged. The independent path visits only the moving item and adds no work while idle.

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

## Push and pull timing

R1076 compared a flat-screen TV on a ranch table in the house and village. Holding L+A indoors still moved the whole table. Independent sliding is an outdoor extension. Its reference is the path of the TV carried by the table, with the player and support held still outside. Normal A-only movement keeps the walking step and moves the table.

The original 12-update interpolation started two updates early and finished eleven early. It also used the same acceleration for pushing and pulling. The revised path keeps two stationary updates and uses the measured displacement of the indoor TV for each direction. Twenty intermediate positions per direction take 80 read-only bytes. Exact arrival on update 23 commits the actor position. The six-update wind-up, stationary grip during independent travel, collision checks, loan and layout format stay unchanged.

R1077 compared both modes with the wide TV. R1078 moved a desktop TV on the left and right and picked it up again. No tested TV differed from the indoor arrival update. Maximum Z error was 0.0002442 units for independent travel and 0.0000306 for the whole table. All four desktop pickups started clip 166 at 1062, returned the TV at 1064 and retired its actor at 1071.

R1079 used northward input on both rotated saves. On the south-facing approach that requested a pull from the near cell, so the test withheld its save. R1081 reversed the stick for south. Both rotated, fully occupied towns saved generation 16 with only the intended TV position changed. Each retained both support links, all reservations and inventories, the generation 15 fallback and the matching save stamp. R1082 cold loaded 32 actors in both towns, pulled each TV back, switched it off and returned it to pocket 12 with 31 other actors still active. The last actions were unsaved.

### Reproducing the slide measurements

Run `python tools/compare_surface_slide.py A B C D --cold BEFORE AFTER Y Z`. Letters denote private trace folders. BEFORE contains the R511 generation 15 archives E and F. AFTER contains Y/1081 and Z/1081. Use `--wide 1076` to reproduce the early motion at tick 575.

- Use the [paired turn setup](rect-turn.md) and 1,200 updates for R1077–1078. A/B are indoors and C/D outdoors. Face north from (240,399) or (1296,1007). Start Display for 29F0 at 0, then the TV at 260. For R1077 use 2D31, with L on A/C only. For R1078 use 2F28 with L in all profiles and approach 32 units east for B/D after placing the table. Start 80-update holds at 540 and 790. Push then pull at offsets 27–35. R1078 presses Y at 1060.
- R1081 starts as R513 with Y facing north on E and Z facing south on F. Repeat the holds with L and add another push at 1040. Press Start at 1300 and confirm at 1408. R1082 pulls at the first hold only, taps A at 810 and presses Y at 1060. Record 1,540 samples each.
- Record item, tick, pocket 12, action, clip, player Z, table and TV model Z before curvature, TV height, TV actor pointer, TV and table actor Z, TV state, table pointer, local TV Z and held buttons as 16 little-endian words. Coordinates are floats. On the cold runs substitute active mask for item and TV switch state for local Z.

## Paired tabletop interactions

R1083–1091 used an indoor ranch table and four disposable 32-actor villages. Each village held two items in adjacent cells on the same rotated table. The initial pairs were prepared in copies of the generation 15 fixture. Both subsequent saves used the game's Start menu. This tests use, restoration and pickup. The outdoor placements in this comparison were seeded.

| Town | Left item | Right item | After the first save | After the second save |
|---|---|---|---|---|
| U | Metronome 2BF4 | Laptop 2D56 | Stopped, screen on | Running, screen off |
| V | Pop-up book 2D00 | Bread box 2D9C | Poses 3 and 1 | Poses 1 and 3 |
| Y | Hamster cage 2B69 | TV with VCR 2C1B | Switch 0, pose 3 | Switch 1, pose 1 |
| Z | Judge's bell 2B22 | Globe 2B7B | Both returned to idle | Both returned to idle |

R1083 approached sideways. Only the metronome and VCR refused the tap, consistent with the [reach tests](reach.csv). R1087–1089 faced both items forward. Each player clip, pose and input agreed across 340 updates per interaction for all 24 comparisons with R1090. The hamster cage loop remained active through both switch states in the room and town. The bell and globe never recorded a power selection.

The six stateful items wrote only their two power fields per town, plus the generation and checksum. The previous layout remained intact. The triggers left both the committed payload and pending copy unchanged. All eight game saves passed building, player, inventory, support and dresser checks. The final boot repeated both interactions and picked up the right-hand item without saving. All four pickups returned one item on update 1384 and left 31 actors. The prepared pairs were restored to the pre-test snapshots afterwards.

### Beat and lid recordings

R1086 tapped the metronome at 810, one update later in its beat than the village. R1090 tapped at 809, aligning the beat phase. On the aligned run even the coast to rest agreed. Use R1086 A as an audio reference. Two 1,440-sample stereo excerpts starting 160 samples before 149.7561 and 151.098 seconds identify the accent and ordinary beat. In U, test each against the other cue and a stopped interval. All 88 beat onsets in the three sampled intervals matched the intended cue. Median correlations were .684, .637 and .687. The largest stopped control was .132. Recorded beat intervals were within seven milliseconds of the sampled cue spacing. This measures the mixed output, with listening on hardware still pending.

R1088 V released the lid cue 010008E3 at offset 20. The room released it at 21. Keep that observation visible in the checker. R1091 repeated nine alternating taps, and both environments held 010008E4 for 16 updates and 010008E3 for 15. All nine 7,000-sample opening or closing excerpts matched the corresponding indoor cue. Minimum correlation was .276 and maximum quiet control .063. No artificial hold or gain adjustment was added.

### Replaying the paired checks

Use `python tools/compare_table_pairs.py AUDIO ROOT A B C D U V Y Z`. Letter arguments are private trace folders. ROOT contains U, V, Y and Z with before and R1087–1089 snapshots named by number. AUDIO contains a1086A.pcm, a1087U.pcm through a1089U.pcm and both R1091 B/V stereo files in the [switch format](sound-banks.md#switch-recordings-and-startup-power).

- A through D use the items in the table in order. Display the table and then left and right items from pocket 12 at offsets 0, 260 and 520. Face north on Z 399 at X 240 or 272. Tap left and right at 809 and 1240, then 1640 and 2070 for R1090. Use 810 for the first tap of R1086. Record 2,480 updates.
- Start from the right-turn R511 layout, replacing only items 3 and 8 and their backing reservations in private copies. Set turn 0 and the initial states listed in the checker. Use X 1296 or 1328 on Z 1007. Tap left at 530 and right at 960. Press Start at 1420 and confirm at 1528 on the first two boots. On the third boot use Y at 1380 instead. Capture 1,660 updates per boot.
- R1091 uses the right item of B and a restart of V after the second save. Tap every 241 updates starting at 810 for nine taps. Record 3,060 updates.
- The 16 words are active mask, update, pocket 12, player action, player clip, two poses, two primary cue IDs, two saved powers, two secondary cue IDs, save tick, player X and input mask. In the indoor and R1091 rows substitute actor readiness for saved power. Compare cue IDs across both handles because the pocket throw can occupy the first handle.

## Cold pickups after an independent slide

R2067–75 use the [two-cell slide reference](tabletop-audit.md#sliding-two-cell-furniture) on a ranch table in EUR Welcome amiibo 1.5. Each group of eight saves has two independent restarts from the same files. The first restart tests reaching across the table with Y. The second tests pulling the item back before pressing Y. Neither pickup is saved.

### Test setup

Use disposable copies only. On the save run the diagnostic clears the old in-memory placements, leaves existing dresser contents intact and supplies the table and then the upper item in pocket 12. This replaces a fixture item on U and V. The game handles Display, the slide and Save and Quit. On both restarts the normal layout loader runs without clearing placements or seeding pockets. The driver positions the player at X 1296 (1264 on D), Z 1007 facing north after 140 ready town updates. Timing below starts at that repositioning and does not measure the door fade.

| Save and Quit | Far pickup | Pull and near pickup | Two-cell items in catalogue order |
|---|---|---|---|
| R2067 | R2068 | R2069 | 1–8 |
| R2070 | R2071 | R2072 | 9–16 |
| R2073 | R2074 | R2075 | 17–20 and controls 1–4 |

Open pockets at 15 and 275, touch the item 50 updates later and confirm Display after another 55. Hold the independent grip from 540 through 619, with stick input from 567 through 575. Push on the save run. Press Start at 750 and confirm at 858 and 958. On the pickup runs press Y at 710, with the grip and reverse stick input only on the second restart.

### Verification

Run `python tools/check_cold_slides.py local` with the private captures. Use `mount2006{lab}/pre` for seeds, `mount{run}{lab}/post` for snapshots and `azdense{lab}/user/sdmc/Vapecord/Pa{run}.bin` for 3,400 rows per boot in ABCDUVYZ order. Each row has 16 little-endian words covering item, tick, room, gameplay sample, buttons, pocket 12, player clip, layout generation, placement result, both actor pointers, upper XYZ, table Z and parent index.

The verifier checks the previous generation, the new layout and its recovery copy against the native player checksums. It checks the two dresser reservations and all four residents' remaining inventory bytes against the prepared fixture. On restart the game writes other native data, so compare resident identity, inventories and player, building and town checksums, plus both layout slots and the pending file byte for byte. This experiment measures actor positions, attachments, input, clips and inventory. It does not capture the rendered transform, sound or power response after restart.

### Results

All 20 models plus four repeats passed 24 Save and Quit operations and 48 cold pickups. Each slide committed at sample 597. On restart the table actor appeared at sample 3, the upper actor at 4 with the correct far Z of 944 and the attachment index at 5. The pull moved only the upper item back to Z 976. Table Z stayed at 960. Y at 710 started clip 167 across the table or 166 on the near side at 712. Pocket 12 received the upper item at 714. Its actor disappeared at 721 and the table remained. All inventory, checksum and layout comparisons passed. No gameplay change was needed for these cases.

## Appliance poses and sound timing after cold loads

R2145–49 compare all 30 tabletop models in classes 8, 9, 42 and 48 with both two-cell TVs. Use `python tools/check_table_poses.py local` with the private EUR Welcome amiibo 1.5 Azahar traces and save copies. These sessions used the Hardware32 diagnostic on the village side. No normal emulator profile or physical card was changed.

### Results

All 80 outdoor taps matched the indoor button, reach clip and native furniture state for 150 updates each when starting from the same pose and metronome beat. The comparison includes taps on opposite ends of wide items. All 40 pickups matched indoor input and player clip for 40 updates, with clip 166 starting at +2 and pocket transfer outdoors at +4. The 24 Save and Quit snapshots passed checks for native checksums, resident inventories, positions, rotations, attachments, power, previous layout and pending journal.

The outdoor checks observed 330 sound starts including beats. Of 80 tap pairs, 72 matched all three sampled sound handles by cue ID throughout the window. Eight had a one-update difference at release. Positive values mean the outdoor handle lasted longer.

| Item | Initial pose | Difference | Occurrences |
|---|---|---|---|
| 2C1B | 1 | −1 | 1 |
| 2CA5 | 3 | +1 | 2 |
| 2E88 | 1 | −1 | 1 |
| 2EED | 3 | −1 | 1 |
| 2F06 | 1 | +1 | 1 |
| 2F21 | 3 | +1 | 1 |
| 2FB5 | 1 | +1 | 1 |

Eight of 60 repeated indoor taps also differed by one update at release. Both directions on 2E88 started cue 010008F5. The older [floor report](appliances.csv) recorded one cached ID change because the ID stayed the same. Keep native sound timing. This checks handles, not audible volume, masking, hardware output or the rendered picture. Retain the earlier R1088 bread box observation.

The first indoor metronome stop at 1520 occurred 16 updates after the accent. The two outdoor stops were 72 and 48 updates after the accent. Comparing those taps directly yielded 32 and 16 unequal pose samples. R2149 A and B delayed the indoor taps by 56 and 32 updates respectively. At matching phase both stop sequences and the corresponding cues agreed. The actor enters state 1 at the next 40-update boundary relative to its running start and reaches state 2 another 21 updates later in these recordings.

### Reproduction

* Use the [four-table setup](tabletop-audit.md#powered-items-on-adjacent-tables) in poseTopA/B/C/D/U/V/Y/Z. Take the corresponding column of ITEMS in the checker. Put five children facing south on the near rows, first at X 40 and 42 on row 26, then at 40, 41 and 42 on row 30. The first child spans two cells. Alternate saved pose 1 and 2 by profile plus child index parity.
* R2145 and R2146 hold A for five updates at 320 plus 220 times the child index. Approach the first piece from the left cell on the first boot and the right on the second. R2147 uses Y. Save as in the four-table setup after each run. Keep 4,400 rows with five nine-word child groups. Replace the flag with class and the state with the native pose byte. Append three live cue IDs from audio offsets 4C, 50 and 54 hex to each group. Keep words 56–63 as before.
* R2148 uses a fresh indoor copy per column. Clear the dresser at 16. Display a ranch table at 260 and the first four items of the column in sequence, substituting 2FF9 for the repeated 2A96 in Z. Start at 520 with 720 updates per item. Use the [pocket controls](tabletop-audit.md#reproduction) at X 240 Z 399. Tap A at +280 and +500 for five updates each, then Y at +660. R2149 replaces the second items in A and B with metronomes and adjusts the first tap as above. Neither indoor run saves.
* Record 6,200 indoor rows of 32 words. After the usual eight leading fields record pocket 12, item, one-based table slot, actor pointer, pose byte, class, one-based parent slot, three live cues and XYZ float bits. Pad the remaining words. The checker compares live IDs without relying on handle order and rejects changed onsets or missing cues.
