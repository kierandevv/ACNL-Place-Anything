# Wide furniture and decoration state

These are offline EUR Welcome amiibo 1.5 measurements on disposable Azahar profiles. The player uses Display in pocket 12, then A and Y. The plugin does not need a menu for these interactions.

## Choosing the point to reach

The actor position can be one end of a TV at one instant and the other end after the player walks around it. R447 also showed that the player does not slide toward a single central point on the bonfire. A ten-unit offset from its middle remained unchanged. With a 22-unit offset the player moved toward the nearer end tile, leaving 18.716 units at the start of warming.

For an ordinary floor reach, project the player position onto the rectangle connecting the outer tile centres of the current rotated footprint. Use that displacement in the facing direction for reach distance. Only correct the lateral component beyond an end centre. This also handles a one-cell footprint, where the rectangle reduces to a point. The placement registry already records the bounds, so the calculation takes constant time and needs no extra table, allocation or model. A child on a table still has its own interaction point. Seats, beds, storage and special dialogue keep their separate approaches.

## Four-sided tests

R448 ran into a town obstruction at the northeast corner of the square items. R449 moved the placement two tiles south and checked the bonfire, 2B08, 2BEE, 2E58, 2A5F, fireplace, 2AB7 and 2B45. In 224 paired approaches all player clips, facing angles, actor states and instrument note starts matched. Peak coordinate error was 0.000107. The two instruments each sounded seven times in the front tests and stayed quiet on the other sides. This checks the onset of the voice only.

R450 and R451 showed why an empty approach tile is important. Existing furnishings in the copied house displaced the player during the reach. For subsequent large tests use Y to pick up interfering pieces in the temporary room before starting measurements. No test room edits are saved. A failed comparison is never a reason to bypass terrain, storage or collision checks in the plugin.

[Combined results](wide.csv) include four two-cell, four four-cell, all six six-cell and all twenty nine-cell floor candidates in this catalogue. Across 952 paired taps, 936 had the reach clip two updates after the press in each scene. The other 16 were on two-cell items. All 147,560 paired updates agreed on clips, facing and the sampled actor byte. Maximum player displacement difference was 0.000107 units. The state column cannot establish a visible effect or the final state of a sequence longer than the 155-update window.

R453 and R455 supplied the large models. The original R453 house run on 303A entered player action 42 with clip 28 during the test. R455 repeated 303A cleanly. On 3032 and 303C in R455, the same action started before the first tap and lasted 451 updates. R457 recovered 3032, but house action 42 interrupted 303C again after tap 17 (zero based), changing the facing on approaches 18 and 19. R458 delayed setup by 180 updates and recovered 303C. R461 identified the same action and clip as a [house announcement](#house-announcement) in a later trial. The earlier captures did not record the message number. These interruptions are excluded from the idle comparisons and need a separate interruption test.

### Reproduction

Run `python tools/compare_wide.py --catalog Item.bin --house house.bin --town town.bin` on the [reach capture format](reach.md#capture-and-replay). Supply multiple files after each scene argument for combined results. The reader uses the item dimensions and original target cell, independent of any mid-test pivot change. Use target X 240, Z 368 in the house and X 1296, Z 1008 outdoors. For a two-tile-wide piece the centre lies 16 units east of that cell. Move the centre north by 16 units per additional row.

Collect 5,980 updates per item. At tick 260 and every 200 updates thereafter stand 31 units beyond the outside tile centre. At each offset approach from front, back, left and right. Use the offsets in `compare_wide.contact`. Press A for five polls beginning 12 updates after repositioning. Compare 155 updates starting with the press. Return to the placement approach at 5,860, then press Y at 5,878. Use `--require-large` to check coverage of every six- and nine-cell floor candidate. For a documented invalid first attempt, `--repeat ID` excludes that first pair and requires a second complete pair. Unexplained duplicates fail validation.

For the table, supply paired R449, R453 and R455 files followed by R457 for 3032 and R458 for 303C. Use `--repeat 303A --repeat 3032 --repeat 303C --require-large`. The interrupted 303C pair from R457 is outside this input set.

## Moving from either end

[Movement results](wide-movement.csv) cover 2A5F, 2C44, 2C1A and 2B08. Each end had a push, pull and both turns. Across 32 paired movements the player clip and yaw, actor phase, switch byte and final orientation agreed. Peak errors were 0.000061 units for the player and 0.000031 for furniture. See the [large movement trial](#six-and-nine-cell-movements) for the remaining shapes.

Use the [movement procedure](reach.md) with `--catalog Item.bin --end west` or `--end east` in compare_drag.py. Approach facing north at X minus 10 or plus 42 relative to the target tile. Reverse the two turn directions on the west end. Compare R454 house and town for west. For east, compare R454 house against R456 town at X 1296, Z 976. Both R454 and the R456 control at Z 1008 stalled on 2A5F. The control reported 65542 on the pull, meaning the player retreat failed the ground check. The driver then tried to pick up at the expected return position and could not advance. The terrain check stays enabled.

## Six- and nine-cell movements

[Large movement results](large-movement.csv) cover every six-cell and nine-cell floor candidate in the EUR WA catalogue. At each end of each of 26 models the player pushed north, pulled south, turned the piece a quarter turn and turned it back. Each turn included a follow-up tap. Y returned the item to the pocket. In the 208 paired movements, all 44,720 updates matched on player clip, facing, actor phase, sampled switch byte and actor angle. Peak coordinate differences were 0.000061 for the player and 0.000031 for the actor. This verifies the existing movement code on clear ground in these orientations. Full rotations, other starting angles, obstacles during movement and sound output need separate tests.

Repeat the movement procedure above using target X 240, Z 368 indoors and X 1296, Z 976 outdoors. Stand 42 units either side of the target X. On a three-by-two piece the live pivot shifts 16 units toward the player, so the lateral offset from that pivot is 26 and the depth is 47. On a three-by-three piece the offset stays 42 and the depth is 63. For the pull subtract 32 from the starting Z. Use `--require-large` with each end to check catalogue coverage. Both the player and object must be idle at the start and end of every 215-update window.

R459 was exploratory. R460 supplied both town runs and the west house run except 2F48. R461 supplied the west house 2F48 and the complete east house run. R460 included 303F twice. Compare the second occurrence with the first within each selected run before keeping the first. Each repeat passed. No test modified the normal Azahar profile.

### House announcement

R459 house 2F48 and R460 west house 2F48 entered action 42 after the first turn. In R460 east house 2FD9 and R461 west house 2FC9 the announcement interrupted the push sequence before the pull, preventing the planned pickup. Stop that sequence if the expected item does not return. Never replace a missing pickup with a new item in the same run.

R461 on 2FC9 captured file 0, message 5 and animation 28 from the active player state (action data at +0x8CA, bytes 0, 2 and 3). This is the [last cockroach announcement](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Player/dPlayerApi.cpp#L4380-L4382). The [message table](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/script/dSysPlayerLabel.h#L16) confirms the ID. The test reader rejects action 42 during a movement. Leave the game's announcement handling intact.

## Static decorations

In R426 the internal state at actor +0x834 changed indoors on 29E5. The outdoor filter had skipped the entire interaction. R450 reproduced this with a six-cell sandbox. The plugin now lets the validated native method change a decoration's live state and returns before writing a power setting, marking the layout dirty or reporting a powered switch. A saved power restoration cannot replay these transient changes.

R452 compared eleven decorations including 29E5 and garden gnome 2B2B with exotic lamp 29E6. Each received two taps from each side. All clips, facing and actor state changes matched and all items returned to pockets. The eleven decorations retained zero in the outdoor power field throughout. The lamp recorded both saved settings. To repeat, use the single-cell reach procedure and record one plus the tracked layout power in column 14, with zero indicating no matching record. Do not use that column for instrument notes in this trial. This test does not establish that a static model should have a visible light.

## Consecutive turns

### Changing sides

[Four-sided results](turn-circuit.csv) compare 208 turns on the six six-cell and twenty nine-cell candidates. From each starting end, turn four times in the same direction. Release A after each turn, then start from the next side of the same pivot. The yaw returns to zero and Y returns the item. Across 44,720 paired updates, the recorded clips, facing, actor position, switch byte, phase and yaw matched. Maximum player position difference was 0.000061 units.

Use `tools/compare_drag.py` with `--circuit --end west --catalog Item.bin --require-large` and repeat with east. Use the same four 240-update sections as the movement trial. Rotate the starting displacement, player facing and stick together by one quarter turn between sections, as in `quarter_turn`. Omit the tap after turning. Indoors use X 240 Z 368. Town uses X 1296, Z 976 for six cells and Z 1008 for nine. R463 at Z 976 displaced the player before the nine-cell press by 7.98 units. R465 at Z 1008 refused a turn for six-cell models. The table uses R465 for the house and nine-cell town runs, and R471 for the six-cell town runs after the pivot fix. R467 also passed the six-cell town comparison before that change. The new call only runs for rectangular pieces.

### Holding A

Repeated turns from a fixed stance can move the model. In R462 the fourth sandbox turn was refused in the copied room. R464 gave both ends adequate clearance, and the sandbox moved two tiles in both scenes when gripping separately for each turn. The west pivot moved 25 updates late outdoors. R466 held A through all four stick inputs. On the west end the indoor player could still complete four turns, but outdoors the old pivot made the third turn overlap the player. Both scenes refused that turn at the east end.

R468 compared actor X, previous X and local offset at +0x14, +0x20 and +0x5D8. At the end of the second west turn the offset changed from +16 to -16 indoors. Outdoors it waited for release. At the transition back to hold, the plugin now calls the game's rectangular pivot selector at 0x5738CC with the player position and the normal zero flag. It runs once after a successful floor turn while A is held, after verifying the live actor, facing, dimensions and actor flag. The native routine updates the pivot while preserving the model centre. The saved placement still describes the occupied cells. No additional actor storage, per-frame search or relaxation of collision checks is needed. The selector and both shape handlers have runtime and offline instruction checks.

[Continuous results](turn-held.csv) cover 2A5F, 2C44 and all six six-cell models from both ends. Of 64 stick inputs, 44 turned and 20 stayed in hold like the house. All 15,152 paired updates matched the sampled clips, player facing, actor phase, switch state, yaw and pivot. Player position differed by at most 0.000061 units. The west six-cell pivot now shifts at tick 562 in both scenes. R469 first confirmed the correction. A house announcement interrupted 303F after its last turn, so the final table uses the first six records from R470 and both from R472.

Use `--continuous` instead of `--circuit` and the same end and catalogue arguments. Use house X 272 for west and 208 for east, town X 1296 Z 976. At tick 260 place the player at the starting end facing north once. Hold A from 272 through 1065 and apply nine polls of right stick from the west or left stick from the east at ticks 297, 537, 777 and 1017. Compare ticks 272 through 1218 inclusive. Diagnostic column 8 may show 518 for the expected overlap refusal starting at tick 778. For six cells pick up from X minus 64 on the west or plus 64 on the east. For two cells use X on the west or X plus 32 on the east.

### Pickup after the turn

R470 also tried Y at the original X on the east approach to 2A5F after the two accepted turns. The actor pivot was 32 units east and 31 north of the player. The house accepted Y and the town missed. R472 confirmed pickup at the pivot X in both scenes. R478 reproduced the original position and passed after the search change below.

### Continuous turn joint checks

R1464–1466 exposed a frozen outdoor grip after the first reach. An indoor announcement (action 42) interrupted the east approach to 2FDA in R1464. Later attempts in the same room were invalid because the previous item was still present. For the final repeat, use a fresh process after each group of at most three items.

Repeat the continuous route above with R1475 (2FDA, 303F, 307E), R1476 (2F48, 2FC9, 2FD9) and R1477 (2A5F, 2C44). Run `python tools/compare_turn_joints.py A B C D` with trace directories in west room, west town, east room and east town order. The Pa rows restart the update index per item. Arms and Feet use the [joint layout](engine.md#grip-cycle-and-foot-timing) with a continuous index.

Across 16 approaches all 44 accepted and 20 refused turns matched the room. The player collected each piece. On updates 280–1065 the maximum measured hand difference was 0.003998 game units and the maximum foot difference was 0.117157. These cover lateral offsets from the player and separation between paired joints. They exclude the initial transition and do not measure vertical clearance.

### Near pickup search

Y previously reused the single tile chosen for an A interaction. The indoor [SearchFtr implementation](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp#L536-L603) instead checks the tile in front, the player's tile, then the directions at yaw +45 and −45 degrees. Each probe is relative to the player tile. Compare squared XZ distance to the candidate tile centre. The floor radius is 48 units and the upper layer has 49.6. Upper items on the selected cell take priority. After the first furniture probe, [ground pickup priority](pickup-priority.md) uses the game’s projected pickup point. A diagonal floor candidate must pass the game's movement test at EUR WA 0x69168C. Both that entry and the call from the native furniture search are checked against the local game. The mod uses at most four near-cell lookups, skips the search with no active actors and allocates no additional actor or save data.

R473 reproduced the missing diagonals with a single 2A6C. A house obstacle displaced several starts on the negative X side. R476 moved that house target to X 272. The [mirrored grid](pickup-grid.csv) had 24 successful pickups and 16 misses in each scene. In the 100 updates from each Y press the pocket transfer, actor disappearance, shrink phase and player clips all matched. On success the item returned at +1, clip 37 started at +2, the actor disappeared at +8 and the player returned to clip 12 at +28. The forced starts at (±22, 22) kept those coordinates indoors but moved to approximately (±26.607, 26.607) outdoors before the press. Those two pickups matched despite a collision difference.

R474 was invalid because the runner still sent turn inputs instead of displaying the second piece. R475 placed 2A6C to the west and 2ED6 to the east of the empty front tile. Facing north, the house chose west and the town missed. With 2ED6 directly in front, both picked it up. R477 repeated both layouts after the fix. The first Y press selected the same piece, left the other actor in place and played clip 37 on the same updates in each scene. R478 repeated the continuous-turn procedure for 2A5F and 2C44, always returning to the original target X for Y. Both items returned to pockets from both approaches, including the east case with the pivot one tile off centre.

To repeat R476, run `python tools/compare_pickup.py --house east.bin west.bin --town east.bin west.bin` with the corresponding scene paths. Each file uses 500 updates per entry in GRID and the movement trace format. Display 2A6C at house X 240 or 272, Z 368 or town X 1296, Z 976. Set the relative position at tick 260, mirroring X for west. Press Y at 272–275. Return to centre at 380 and use Y again at 392–395 only for a missed pickup. Require the item back before starting another trial.

[Reaching across a table](table-pickup.md) extends this search to the far upper layer. The player also turns toward the model during pickup. R493 repeated the two 2A5F and two 2C44 approaches against the R478 house runs. Facing matched for the first 90 updates after Y in all four.

R492 repeated the mirrored floor grid against the R476 house files. The reader now also compares heading for 100 updates. Pickup outcomes, clip timing, shrink state and inventory still match. The strict comparison exits with failure because of the two forced corner overlaps above. Each has 99 unequal headings. The other 38 approaches match exactly.

At the forced corners the absolute X and Z offsets immediately before Y were 26.6065673828125 and 26.60662841796875 outdoors, versus 22 and 22 indoors. These select entries 1023 and 1024 respectively in the EUR angle table at 0x975404. The entries are 8187 and 8192. The final difference is five angle units (about 0.027 degrees). Investigate how collision handles the initial overlap before changing the angle calculation. Keep the strict test, including the two differences. See the later [competing-item and corner trials](pickup-priority.md).

## Corner pickup controls

R1542 and R1543 repeated the R476 setup on both sides with 2A6C. Use `python tools/compare_pickup_corners.py U V Y Z` with the east house, east town, west house and west town capture directories. All 40 pairs agreed on the pickup result, clip, shrink phase and pocket transfer. Each side and run had seven successful pickups through 32 units per axis and three misses at 34, 36 and 38. At 38 the house corrected both offsets to about 37.3934 before Y, so that miss is not an equal-distance comparison.

R1542 reproduced both 22-unit overlaps. It also found a five-unit final heading difference on the west side at 26.6067. The house represented the absolute X offset as 26.606704711914062 and Z as 26.606689453125. Town represented both as 26.606689453125.

R1543 started both scenes at the exact town contact offsets from the forced overlap, then at 26.606689453125 on both axes. The indoor player reproduced both outdoor headings, including the five-unit shift. All 20 pairs matched heading for 100 polls each. Keep the original strict failures as collision and precision evidence. Snapping the angle would change the result for equal inputs.

## Returning to large furniture after a move

R1604 and R1605 tested all six 3×2 and twenty 3×3 models on EUR Welcome amiibo 1.5 in isolated Azahar towns. Each one passed two trips through the house door. The first followed a northward push, the second followed a quarter turn. All 52 returns matched the preceding live footprint, saved anchor, model pivot, yaw, dresser shelf and full item. This included the shifted six-cell anchor. All 104 movements completed, and Y returned each piece to pocket 12. These are live transitions without saving. A cold launch must be tested separately.

Use `python tools/compare_large_visits.py A B C D U V Y Z --catalog Item.bin` with the private trace directories. R1604 uses one 2,040-poll trial each in A and B for 2F48 and 3039. R1605 divides the remaining models in ascending ID order into eight consecutive groups of three. Count only eligible town polls, pausing during loading, in the house and for 199 setup polls on return. Increment the visit count only on reaching room 3. Exit south after 120 house polls. The controller excludes prior outdoor layouts. Dresser transfers are live in the disposable session.

Display at X 1296, Z 976. Use the east approach from the movement procedure at 260, 840, 1080 and 1660. Push, pull, turn left and turn back. Enter the house from X 2096, Z 2144 at 500 and 1320. Return to the piece at 650 and 1470. Check Y at 1938. Record 16 little-endian words for item, continuous poll, pocket 12, player action, clip, cumulative visits, actor X and Z as floats, saved X/Z/rotation/pocket as four bytes, actor, one-based dresser shelf, shelf contents, actor phase, footprint bounds as four bytes with exclusive ends, yaw and held input. The actor pool can reuse the same address. Verify actual door actions, absence while out of range and fresh resident state on return.

### Pushing against the back wall

All 26 models stopped at the back wall and could then be pulled one cell away. Outdoors, 2A6C occupied the centre of the first blocked row. The player clips, facing angles, actor phases, actor angles, buttons and pocket timing matched the room over 590 polls per pair. Peak translation error after subtracting the scene offset was 0.000031 world units. This compares movement against an obstruction on level ground. It does not imply identical placement searches near a wall or test every obstacle material.

Use the same command as the visit tests. Clear the back dresser from X 240 Z 239 before the indoor run. Use X 240 with front tile Z 272 for six cells or Z 304 for nine. Outdoors use X 1296 Z 976 with 2A6C at Z 912 or 880 respectively. Allow 260 setup polls for the blocker. Display the large piece at relative poll 0. Start 10 units right of centre and 31 south of the front tile at 260 and 500. Hold A from +12 through +85 and press north or south at +37 through +45. At 740 stand at centre X and 63 south, then pick up at 758. Collect the blocker at 880. Use the movement trace fields with a continuous poll index. Compare 260 through 849 inclusive. The reader checks the entire roster against Item.bin.

R1606 aimed one row too far north. The house placed the sandbox to the side and refused the teddy. R1607 A/B use the corrected targets with 860 rows, paired with R1608 U/V at 1,260 rows. The extra X 272 attempts are excluded because the house changed the target and one trial entered action 42. Divide the remaining 24 models as in the visit tests, now in four groups of six. Pair R1610 A/C/U/Y indoors with R1609 B/D/V/Z outside. Record 1,260 polls per trial, including 260 indoor setup polls. The initial R1609 house captures were interrupted by action 42 on 3035, 3037 and 303E. R1610 waited through that action during setup or immediately after closing pockets, sending B for four polls every 22 updates. Word 8 counts excluded polls. Each profile excluded 165 polls overall. No polls were skipped during measured movements.

## Large furniture across cold restarts

### Private setup

Use isolated EUR WA 1.5 profiles U, V, Y and Z with the Hardware32 test configuration. Keep all native save data and binary traces private. Each group starts with the same 20 backed placements, generation 16, first layout record unused and dresser index 159 empty. The starting test layout came from a 32-piece copy with the records at X 39 through 43 removed, including the table and both children. The other dresser contents stayed in place. Pocket 12 is the only free pocket. The initial native save, both layout generations and recovery copy go under `start`. Archive each subsequent snapshot under `<run>/<profile>`. Use the four private trace directories for Pa files.

R1611–13 use 2F48 in U and Y and 3039 in V and Z. U and V push only. Y and Z also turn the item. R1614–31 use the remaining 24 models in ascending order in groups of four. Each group runs the same three steps, including the turn. The driver changes only test inputs, positions and temporary pocket contents. Normal game play handles movements, the occupied footprint, inventory refusal and saving.

1. Place the item in pocket 12 at poll 320. Choose Display facing north at target X 1296, Z 976. Push at 600 from 42 units east of the approach. In the turn cases grip again at 840 and turn left. Request Save and Quit at 1400 only after verifying the move, rotation, empty pocket, backing and player state.
2. Restart Azahar. Hold the player on tile (40,28) at X 1296, Z 912 through poll 249 and leave them there until 350. Step clear to X 1328, Z 975. Put 2A6C in the last empty pocket at 540 and press Y at 580. Dismiss the refusal with B. Clear the temporary filler at 1150 and retry Y at 1200. Request Save and Quit at 1400 only after pickup succeeds.
3. Restart again. Visit the same positions for 2,000 polls without pressing a button or saving. The piece should be back in pocket 12 with no active outdoor instance or layout reservation.

The first two traces each contain 1,640 eligible town polls. Use the large-visit fields above with the number of free pockets replacing visit count. The probe tracks the active slot, not the separate shrinking model after pickup. When the slot is empty, X and Z report player position. Input values are sampled before their effects.

An early R1618 capture stopped because the monitoring script tried to read a file during publication. The interrupted copies passed the [read-only audit](recovery.md) with 20 placements at generation 18 in U, V and Z and 21 placements at generation 17 in Y. The picked-up items were in pockets in the first three. Y retained its previous dresser reservation. The runner now retries a locked or incomplete file. R1618 was repeated from the R1617 snapshots. Only the repeated run counts toward the comparison.

### Save results

Run `python tools/check_large_saves.py snapshots U V Y Z --catalog Item.bin` with the private directories above. The 26 rotated models and two push-only controls passed 56 Save and Quit operations and 56 cold restarts. The reader checks the native player and building checksums, every resident's pockets and dresser, the full placement payload, previous layout generation, journal contents and save stamps. The final passive launch keeps the last saved journal. The game sets bit 1 at file offset 0x57AA on boot, so the first player checksum can differ from the one in the journal. See the [recovery tests](recovery.md).

For each model the occupied footprint stayed clear of the live actor until the player stepped away at 350. The slot appeared at 351 and the pivot, bounds, rotation and resting phase matched at 352. The full-pocket refusal entered player action 41 at 581. The item stayed backed until the successful second attempt. The reservation cleared and the piece entered pockets at 1201. Pickup clip 37 followed at 1202. No stale placement or duplicate reservation appeared on the final restart. These results cover the player occupying a saved cell, not a new building on that cell or another town's terrain.

R1623 Y had an extra closed-state bit on 303A, the only opening-and-closing model in this group. R1632 U restarted from that exact generation 17 save, using the second step's approach with actor pose +0x834 in word 5 instead of the free pocket count. The closed pose was 1 at 352. Tap A for five polls at 580. Opening began at 586 and reached pose 3 at 675. Save at 1400. The generation 18 placement payload differed only in the state field, from 7 to 11 including the unchanged quarter turn. R1633 U repeated the approach without input and restored pose 3 at 352. Both inventories matched. This extra branch is separate from the 56 saves and restarts.
