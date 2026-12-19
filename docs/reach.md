# Reaching furniture from four sides

Tests use separate copies of the EUR Welcome amiibo 1.5 save in Azahar. Place a single-cell model from pocket 12 at X 240, Z 368 in the house and X 1296, Z 944 in the town. R424 also tried Z 400. Existing furniture there shifted the western approach from +6 to +1. Exclude blocked approaches rather than measuring the displacement as a plugin error.

## Findings

R425 measured the judge's bell (2B22) from four sides. The earlier eight-unit limit left larger offsets untouched outside. At fourteen units the player turned far enough away that the second tap missed. The house moved the player toward the centre on every approach. At the normal contact distance of 31 the measured lateral step fits `14*d/sqrt(d*d+(16*n)^2)` for remaining displacement d and remaining interpolation updates n, initially ten. The earlier linear approximation omitted the curvature. Preserve the collision origin on the last step when returning to idle. The special reaction takes over one update sooner than an ordinary switch.

The R426 automatic washer and several TVs responded even from the rear in town. Item.bin alone did not explain the difference. ItemIndoor.bin has a five-byte record per item. Bit 3 of byte 4 distinguishes the front-only controls in this sample. Read the target's indoor record at use time. Keep the reach animation on every side and gate the actual switch or instrument note. The desktop TV (2F28) is an important exception to a blanket TV rule. In R427 both scenes accepted it on all four sides. The automatic washer (2C40), 2A6C and the toy piano (2ED6) responded only at the front.

## Results

[Four-side measurements](reach.csv) cover 61 models and 488 taps per scene. The 60-model R431 sweep included every one of the 39 front-only single-cell floor models in the reader's classes, with examples of unrestricted furniture and passive clocks. R435 added the campfire and repeated 2B36, 2B22, 2A6C and 2ED6 after fixing the final approach step. All 61 matched player clip, facing, switch changes and note starts. The peak position difference was 0.000153 game units. One instrument (2BE3) had a live handle on four different samples. Audible mixing is still open.

The left-side activity on 301C was a delayed reset to idle at update 218 in both scenes. Its original front activation was still running when the left test started. The long effect masks the results of some subsequent taps. R437 put the front last. Both scenes stayed idle on the rear and sides, then activated on the front. The two-cell-wide bonfire 2C1A in R435 used the wrong approach fixture and is excluded. See the [multi-cell comparison](wide.md) for R449 and end grabs. R426 also saw the internal byte toggle indoors on 29E5, a decoration that the plugin deliberately excludes from power persistence. The [R452 decoration trial](wide.md#static-decorations) separates that live change from saved power. Visible effects and sounds still need independent checks.

R435 also compared six models at the +14 boundary on every side. Both scenes matched clips, facing, switch state and pickup on 2A6C, 2B22, 2B36, 2B39, 2C40 and 2F28. The largest position error was 0.000107. Repeat this comparison using `--offset 14`.

## Capture and replay

Use `python tools/compare_reach.py --catalog Item.bin --indoor ItemIndoor.bin --house house.bin --town town.bin`. Add `--require-front` to reject an incomplete set of front-only models in the selected classes. Use the 16-word [Display format](display.md#repeat-the-audit) with words 5–7 recording player yaw and integer actor X and Z. Words 10 and 11 hold the player's X and Z float bits. Record the switch byte in 13 and the presence of an instrument voice in 14. Use switch offset +0x834 except +0x83C for class 8, +0x8DC for class 42 and +0x836 for class 48. Instrument voice is at audio +0xA4.

Record 2,060 updates. Approach from the front, back, left and right starting at tick 260 and every 420 ticks thereafter. Stand 31 units from the pivot with a six-unit lateral offset in positive X or Z. Press A for five polls at +12 and +202. Return to the front at 1,940 and request pickup at 1,958. The reader compares 378 samples per side, beginning on the first A poll. A response letter indicates activity on that side. A dash means no change. Sound handle lifetime and actual audible output are separate measurements.

## Reach distance

R427 found that moving the player 15 units to either side still activated the outdoor bell. Indoors the player stayed idle. R428 tested ten offsets at sixteen depths. R429 refined the boundaries on the judge's bell and 2B39. The last accepted sideways displacement was 14 and the last accepted depth was 32. Offsets 14.01 and depths 32.01 did not start a reach. These distances are measured from the pivot in game units. Ordinary contact is at depth 31.

R430 found a separate decision between playing the reach and using the item. At depth 31.25 the player activated it on centre but missed at a lateral offset of 0.25. At depth 31.18 both worked. The measured transition fits a squared distance of 0.1 from the contact point when there is a gap. This is an empirical model. During that approach both coordinates move over ten updates. Once in contact, the game uses lateral alignment instead.

For the distance grid move the indoor pivot one tile to X 240, Z 336. The earlier Z 368 setup in R432 obstructed six starting positions per profile at the largest depths. Use `python tools/compare_distance.py house.bin town.bin` for the five-poll bell grid and add `--long` for nine polls on 2B39. Start with the same placement as above. At tick 260, then every 180 ticks, move to each position in the tool's DEPTH and LATERAL lists, with lateral varying fastest. Press A at +12. Return to the front at 29,060 and press Y at 29,078. Record 29,180 rows. The 28-unit approach deliberately overlaps the collision margin. Town pushes the player back before the tap and the house corrects it on the first reach update. Compare motion after that correction and include the initial sample in the clip and state comparisons.

R436 established the baseline across both complete distance grids. Each had 94 idle, 47 reach and 19 use outcomes in both scenes. Across 320 pairs the player clip, facing angle and object state matched at every sampled update. The position test still returns a failure at a threshold of 0.001 game units. Four idle trials per scene pair began at depth 28 with lateral offsets ±14.01 or ±15. Outdoor collision pushed the player out to 31 before input. Indoor collision left those rejected approaches at 28. The remaining 52 flagged pairs had errors up to 0.003815, mostly while approaching from a small gap. Keep these measurements separate from normal grabs at depth 31.

### Fractional steps

R441 replaced direct interpolation across a gap with a step in the player's quantized direction. EUR 0x5657F0 chooses the angle using a ratio table with 1,024 intervals. The vector rotation at 0x569D54 uses the game's sine and cosine tables. Only steps with both a sideways and a forward component need this conversion. The plugin performs no additional per-frame search or persistent allocation.

R443 compared 24 offsets between 0.32 and 14 units at nine and sixteen polls. With a remaining offset of 0.02995 the next update finished the reach. At 0.03172 the same update left a small residual. Use a squared threshold of 0.001 after ten interpolation steps. The widest accepted approach needed a thirteenth step when held.

The [R445 repeat](reach-distance.csv) reduced the number of pairs over the original 0.001 limit from 60 to 14. All 320 clip, yaw and actor state sequences matched. The strict comparison still fails. Eight idle overlaps at depth 28 differ by three units. Two more at that depth differ by 0.003235 at a lateral offset of 0.25. All ten overlap trials begin at different depths at the instant of the tap because outdoor collision has already resolved. Four ordinary gap trials at ±14 and depths 31.18 or 31.25 differ by at most 0.001343.

Use `python tools/replay_reach.py path/to/.code house.bin town.bin` with the same captures and optional `--long`. The reader verifies the local EUR executable, reads its two tables, then predicts the fractional steps at each pivot with single-precision coordinates. It only uses the starting coordinates as position inputs. All 911 town steps matched the predicted coordinates exactly. The peak difference on the 911 house steps was 0.000015259. Different absolute coordinates round differently and can cross an angle lookup boundary. Keep both the direct comparison and the replay. No game tables are included in this project.

### Walking to the collision face

The [walking control](reach-walk.csv) uses the circle pad to reach the item from clear space. It checks whether the discrepancies that start inside the collision margin also occur during ordinary walking. For each model, 16 taps activated the item and 32 were refused in both scenes. All 96 paired routes matched player clips, player yaw and actor state across 208 samples each. The largest coordinate difference was 0.000977. These routes do not establish what happens when loading or moving furniture on top of a player.

R442 exposed a blocked western route near existing house furniture. R444 used X 272, Z 336 to clear it, but that moved the eastern route too close to another object. R446 repeated the sweep at X 240, Z 336. Use R444 for the south, north and west starts and R446 for the east starts. Keep the corresponding town run paired with each house. Both town placements were at X 1296, Z 944.

Run `python tools/compare_walkup.py house444.bin town444.bin house446.bin town446.bin` separately for 2B22 and 2B39. Record 10,940 rows in reach format. Use 48 windows of 220 polls starting at tick 260. In each of the four approach directions use lateral offsets 0, 6, ±14, ±14.01, ±15, ±16 and ±18, positive first. Start 46 units away and walk toward the piece at stick magnitude 150 from +12 through +41. Release the stick, press A at +60 through +64 and let the action finish. Return to centre front at 10,820 and press Y at 10,838. The reader rejects interrupted input, changed actors and failed pocket transfers.

## Moving from an offset

R433 repositioned the player before the judge's bell reaction finished. The next input interrupted the animation at different times and the outdoor character turned while the indoor character walked. R434 waited for idle and tested eight models. R437 removed the forced reposition during the reaction. A second A press 60 polls after the first still cut off the outdoor reaction and rang the bell twice. The indoor reaction completed uninterrupted.

[R434](reach-movement.csv) pushed north, pulled back and turned both ways on 2A6C, 2B22, 2C40 and 2ED6 starting ten units right of centre. It repeated the sequence on 2F28, 2B39, 2C1B and 2AF9 starting ten units left. A tap after each turn checked the newly exposed side. Across 32 movements all player clips, yaw, furniture phases, switch bytes and furniture angles matched. Peak X or Z differences were 0.000061 on the player and 0.000031 on the actor. All eight returned to pockets.

Run `python tools/compare_drag.py house.bin town.bin` per offset. Record 1,340 updates per item. Use the reach format except words 6 and 7 now contain the actor float bits and 14 contains the actor yaw. At tick 260 and every 240 ticks through 980, face north 31 units south of the current pivot and apply the lateral offset. Hold A at +12 through +85, applying the stick from +37 through +45. In order use up, down, left and right. Tap again at +112 through +116 after turns only. Return to the original centred front at tick 1,220 and press Y at 1,238. The reader compares the 215 updates beginning with A in each movement.

## Consecutive bell presses

R438 tested the native action 196 cancellation argument. Setting it to zero let clip 619 run to completion while A was pressed again. The second tap used to break the pose after as few as ten polls. At forty polls it could replay the bell as well. R439 checked the transition back to idle. A gap of 91 or 92 polls still triggered a second outdoor reach. Indoors the first successful repeat in this sequence was at 93. The plugin now ignores a new outdoor furniture press through the first two idle updates after clip 619. It clears the counter on other actions and scene teardown. This does not add a timer to ordinary switches.

R440 used three placements on each side of centre (±6 units). After Display, repeat the four approach windows in back, left, right, front order. The first press starts at +12. For each placement use the next four repeat delays, in order, from 10, 40, 60, 80, 88, 89, 90, 91, 92, 93, 94 and 95 polls. Each press lasts five polls. Compare 378 updates per window. Across 24 pairs the player clip, facing and actor state matched, and the maximum position error was 0.000153. All six pairs returned the bell to pockets. See the interruption tests below.

## Interrupting the judge's bell

R1131 and R1132 exposed a side effect of disabling cancellation for the bell. It fixed the unwanted second ring, but Y and walking then had no effect during the outdoor reaction. With a contact at +10, the room returned to idle at +11 and the pocket received the bell at +12. Outside, it remained on the ground until the separate cleanup input.

Let action 196 run its own interruption check again. During the bell's guard interval, the furniture A probe reports that a new reach is unavailable. An actual A request is consumed. Y still passes through the ordinary pickup and inventory checks. The game handles circle pad movement without a position correction or a synthetic input.

R1135 compared one-poll and four-poll Y presses. All 32 pairs matched the indoor clip, yaw, actor lifetime, shrink state and pocket transfer. Through delay 90 the pocket receives the bell two polls after Y. From 91 onward the normal one-poll transfer applies. Maximum position difference was 0.000092 game units.

Run `python tools/compare_bell_interrupt.py A B C D` with private EUR Welcome amiibo 1.5 trace directories. Use 16 trials of 560 updates per profile. A/C and B/D are room/town pairs with lateral offsets +6 and −6. Display 2B22 north from X 240 Z 399 indoors and X 1296 Z 1007 outside. Apply the offset at 260. Press A at 272–276. Add the DELAYS in the reader to 272 for the interruption. R1135 uses Y, R1136 uses 12 polls of horizontal input at ±150, and R1137 uses five polls of A. Recenter at 464 and collect a remaining bell at 483. Record item, update, pocket 12, action, clip, yaw, player X and Z, delay, actor, variant, actor state, readiness, requested clip, remaining frames and buttons. Compare from 260, including cleanup.

R1136 matched all 32 walking pairs with a maximum position difference of 0.000229. R1137 matched 32 repeated A pairs within 0.000153. Both directions and both lateral offsets preserved the 93-poll repeat boundary. These are separate inputs on a clear test strip. Simultaneous actions, tools, nearby villagers and physical hardware remain separate checks.

## Diagonal approaches

The placement pointer selects one of eight adjacent cells. Reusing it for A misses the furniture directly in front of a player who is turned partway toward the corner. R1143 tested 20 headings on the judge's bell 2B22 and cradle 2B39 from five positions. At each position the house reached at 18 headings and town at four. At some shallower angles the last turn stepped back toward the original heading as the reach returned to idle.

R1145 narrowed the contact limit to 10922 binary angle units, approximately 60 degrees from straight on. At 10923 the room stayed idle. Use the nearer cardinal face first and consider only the adjacent axis within that angle. The existing distance and lateral clearance still apply. Use the contact axis for alignment and carry the last turn through the transition to idle. This first sweep covers the floor reach path. Display, Y and walking into seats still use their original probes.

R1146 repeated the broad sweep and R1147 repeated the boundary sweep. All 400 paired trials matched clips, facing, readiness, switch state and pickup with a peak position difference of 0.000107 game units. The starting pose is assigned directly. This measures stationary A presses rather than turning the stick while walking.

Use `python tools/compare_diagonal.py A B C D U V Y Z` with isolated EUR WA 1.5 trace folders. Use the bell interruption format with trial number and within-trial update in place of delay and variant. Display once per profile, facing north at X 240 Z 399 or X 1296 Z 1007. Wait 260 updates. Each of 100 windows lasts 170 updates. Place the player 31 units from the item with the indicated lateral offset and heading at update zero. Tap A at 12–16. Recenter at 17260 and collect at 17283.

- R1146 pairs U/Y and V/Z for the bell and cradle. Run ANGLES once per offset in OFFSETS.
- R1147 pairs A/C and B/D and uses EDGE with positive offsets for the bell and negative for the cradle.
- R1148 uses U/Y and V/Z and tests SIDES from south, west, north and east at each lateral offset.

R1148 matched all 200 additional pairs across four cardinal faces, including south-facing angles on both sides of zero. The largest measured error was again 0.000107 units. The six hundred comparisons cover two floor models with clear access and five-update taps. They do not establish priority between adjacent objects.

### Approaching a loaded table, stereo or drawer

Place an oil lamp on a ranch table, ranch dresser, kiddie stereo or safe. R1149 showed that a diagonal pointer could land on an empty half of a wide item. A player turned just beyond the reach boundary could even open the stereo. R1150 used the reachable face to select the cell and align to that axis. It still allowed the player to turn back toward the starting angle when the service replaced the hold animation. This could cancel the pending drawer.

R1151 matched all 32 centred pairs, including the final yaw and the lamp, drawer and player clips. The stereo and drawer start their standing turn with a quarter of the remaining angle and a minimum step of 512 capped by the target. The dresser and safe finish their turns over four and seven steps respectively. The panel stays in the standing pose. Only a pending or active service may continue that turn.

R1152 checked lateral offsets of six units and found remaining position and yaw differences. On a six-unit offset the outdoor safe could leave the player over 2.5 units from the centre after opening. The stereo could finish a quarter unit away from its indoor reference. Keep the off-centre run separate from the centred pass.

Follow the [support procedure](tabletop-audit.md#support-test-procedure) with 16 trials per profile. Replace the three support height and lamp X/Z words with player yaw and player X/Z. R1151 uses U/Y and V/Z. R1152 uses A/C and B/D. Cycle through the four supports above in order, alternating columns. Apply the indicated turn from north at update 520. Use the heading and offset lists in `menu` in the comparator. The optional `--menus CENTER OFFSET` takes the two run numbers. R1152 is expected to fail.

### Finishing the lateral step

In R1153 the reach and drawer opening matched until the short dresser finished. The standing action still had two position updates left. The outdoor character reached the right spot, then slid back by 2.55 units. R1154 reproduced that drift with the modern dresser at wider offsets. One of those runs also missed Display entirely. Its pocket still held the dresser at the scheduled lamp injection, so it cannot be used to measure a tap. R1155 kept the final position through those two updates and restored both dresser models. The music menu still differed in yaw when the player settled at the edge of the stereo.

The standing action moves to the lower quarter-unit coordinate over nine updates. A drawer takes over after the first two updates and centres on its contact line. A narrow drawer turns toward that line before the opening pose. The stereo keeps the first standing step as its facing reference while finishing the quarter-unit adjustment. The correction tracks one player during the handoff. It ends on a different action, loss of the menu owner, scene teardown or completion of the measured steps.

R1157 repeated 32 pairs at ±10 and ±14 units on the modern dresser, ranch dresser, kiddie stereo and safe. All matched within 0.000183 units. This covered a north-facing contact, not every rotation or drawer type. The checks compare every sample from setup at 520 through both pickups, including the clip, heading, X/Z, switch and drawer states, pocket and button input.

R1158 entered the native announcement action 42 indoors on trial 7 of U during the stereo tap. The equipment and both pickups survived but that run did not establish matched menu entry. R1160 repeated the full batch. All 32 six-unit pairs matched within 0.000153 units. Use `--menus 1151 1160 --swap-offsets --limits 1157` with the command above. R1160 repeats R1152 in U/Y and V/Z. R1157 uses A/C and B/D. The full check covers 600 floor pairs and 96 stacked pairs across revisions.

## Replaying the 14 distance differences

Run `python tools/compare_reach_rounding.py A B C D` with the four capture directories. The strict R445 report still includes all 14 differences across 320 paired approaches. Both clip and heading match throughout, as does activation.

* Ten differences follow a forced start 28 units from the centre. Town collision pushes the player to 31 before A. Across both items, all ten lateral offsets at 28 then follow their corresponding 31-unit town runs exactly, including both position words for 140 polls. Five offsets per item differ from the indoor start beyond the first poll.
* Four nine-poll reaches at ±14 and depths 31.18 and 31.25 differ by up to 0.001282 and 0.001343 units respectively. R1541 ran the approach calculation on separate copies at house (240, 336) and town (1296, 944) coordinates. The two predictions from each indoor setup reproduced every X and Z bit in the original recordings from poll 0 through 10. All later differences were within 0.001. Repeated single-precision steps at different world coordinates explain the drift.

The new town runs encountered unrelated heading changes during standing action 15. They are excluded from the replay evidence. The original paired captures remain the comparison target. Keep the strict threshold and native movement calculation.

## Competing diagonal A targets

A player standing at an inside corner can be within 32 units of two faces. The two 60-degree reach cones overlap. On EUR Welcome amiibo 1.5, the house favored the last piece displayed in that overlap. Outside the overlap, only the reachable piece was eligible. Picking up the first piece and displaying it again gave it priority indoors even though its actor address was reused.

The previous outdoor search took the closest heading first. This disagreed with the house in 112 of 320 trials, with a peak position difference of 0.700012 units. The updated search checks both eligible faces before committing the target cell and alignment axis. The [restart tests](#save-quit-and-restart-at-the-same-corner) below explain how that order changes on town entry.

### Reproducing the corner test

Run `python tools/compare_competing.py A B C D U V Y Z` with the private trace directories for the baseline and add `--run 1548` for the corrected town captures. Use the distance format, replacing words 6–8 with cradle X, Z and actor, word 9 with the bell actor, and words 13–14 with the bell and cradle switch bytes at +0x834.

* Place the judge's bell 2B22 north and the cradle 2B39 east or west of house X 240 Z 368 or town X 1296 Z 976. Allow 260 updates per Display. R1544 uses that order, R1545 reverses it. R1546 puts the bell south instead, subtracting 32 from the starting Z. R1547 repeats R1544 with a Y pickup at 532 and a fresh bell Display starting at 660.
* At 520 (920 for R1547) begin four sets of ten angles. Move zero or one unit toward the cradle, then repeat both positions one unit toward the bell. Turn from the bell toward the cradle by each entry in ANGLES. Allow 180 updates per pose and hold A at +12 through +16.
* R1544 and R1546 use A/B for east and C/D for west, house first. R1545 and R1547 use U/V and Y/Z. R1548 repeats the four town pairs in order in A/B, C/D, U/V and Y/Z.

R1548 matched all 320 pairs for the 168 polls starting at each tap. Both switch bytes, body clip and heading agreed. The peak X or Z difference was 0.000153 units. The runs include reaches without activation at depth 32. They cover stationary five-poll taps on this pair of models.

### Save, quit and restart at the same corner

R1549 used six new isolated Azahar profiles with identical starting player saves. Each pair had a bell to the north and a cradle to the east. Profiles 4/5 placed the bell first, 6/7 placed the cradle first, and 8/9 placed the bell first then picked it up and displayed it again. The first profile of each pair placed the items in the house. The second used the outdoor Display command. Press Start at 960, confirm at 1068 and repeat at 100-update intervals until the save and quit completes. All six player saves passed the eight player checksums. Each outdoor layout had two intact dresser reservations at generation one.

After a full process restart the house favored the cradle in all three setups. The earlier outdoor implementation used layout slot order, which retained the reversed placement order for profile 7. R1550 differed in 28 of 120 paired trials. Every discrepancy was in that pair at an angle allowing both targets.

The [indoor furniture manager](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp#L370-L399) recreates the floor layer in block Z, block X, local Z, local X order. On town entry, store that key once per layout record, before the streaming system selects nearby actors. This preserves the initial order across camera movement and later movement of a piece. Fresh Display actions use higher ranks and retain their relative order. The 180 keys take 360 bytes total. There is no additional save data.

Run `python tools/compare_competing.py 4 5 6 7 8 9 --cold --run 1551` with the six trace directories. Use 1550 for the failing baseline. Reopen the game, return to the saved corner without displaying either piece and wait 920 updates. Repeat the four ten-angle sets from the live test. Verify the layout separately with `tools/check_layout.py` and the saved town files. The second boot begins with the original saved furniture, without input during the settling period.

R1551 matched all 120 post-restart pairs, including the 28 previous differences. Peak X or Z difference was 0.000153 units. Both state bytes, clip and heading matched for 168 polls per trial. All dresser reservations passed again after the test. This checks two floor actors within one block. The following comparison extends this check to separate blocks.

R1552 repeated all 320 live-placement pairs on the same revision as R1551. No changes in clip, heading or either actor state were detected. Peak X or Z difference was 0.000153 units. Use the live comparison command above with `--run 1552`.

### Competing targets across block boundaries

R1764–66 used the same five-poll tap, ten angles and four offsets on opposite sides of 16-cell block boundaries. The bell is one tile north of the player. The cradle is one tile east or west. A walk away should preserve the most recent Display order. A full restart should instead favor the later block in Z then X order.

Run `python tools/compare_reach_blocks.py local` with the private R1544, R1545 and R1764–66 traces and coldMotor1753 snapshots. STREAM and COLD in the reader list the player cells, direction and Display order. Use the R1544 fields. For a cell (x,z) the starting centre is (32x+16,32z+16). Use the indoor recording that gave priority to the expected piece. Also require the opposite indoor order to produce at least one mismatch per route. This is an indirect comparison against two orders recorded in the house. The town boundary itself is only present outdoors.

- R1764 placed both items over 520 updates, moved to (2736,1712) at 560 and returned at 940. Both actors had to be absent for updates 760–939. Start the 40 approaches at 1320. A through D cross the X boundary between 31 and 32. U, V, Y and Z cross the Z boundary between 31 and 32.
- R1765 began with the R1611 generation 16 fixture in U, V, Y and Z. Use the same placement inputs. Request Save and Quit at 960 and confirm at 1068. Check both new cells, their orientation, the two dresser reservations and the previous generation. R1766 restarted the game and began the approaches at 920. In all four layouts the later block contained the piece displayed **first**. V puts the bell north of the player but in a later X block than the cradle. This distinguishes block order from a simple row sort.

All 320 streamed pairs and 160 restart pairs matched both switch bytes, heading and body clip for 168 updates per tap. Peak player position error was 0.0001832 world units or less. All four saves retained the other 20 placements. The second boot left the committed layout, pending journal and inventories unchanged. The original test profiles were restored. This check covers stationary approaches to these two floor models in EUR WA Azahar.

## Contact changes during a reach

The outdoor switch used the distance at the first press even if the player moved during the reach. In the house, moving from depth 31 to 31.5 while holding A could prevent activation. Moving the other way could allow it. A correction on release or later did not change the decision in the five-poll tests.

The plugin now tracks the expected next position on the current grip. For the first ten updates a simple switch can retain its original face within depth 30–33 and lateral offset ±15. The actor must still be ready. This does not widen initial selection. After displacement, each held step checks the new heading after turning, offset within ±14 and contact at depth 31 or closer. For a positive gap, the squared gap plus squared lateral offset must be at most 0.001 times the remaining step count squared, with at least one step. Release finishes alignment. These bounds fit the measured approaches. The two coordinates and displacement flag live on the single grip and require no per-model allocation or save change.

Run `python tools/compare_reach_change.py local` with private EUR Welcome amiibo Azahar recordings. Use the R445 trace format. Display at 120, start each trial at 260 + 180 times its index, press A twelve updates later and compare 140 samples from the press. Force one change of position or heading at +1 through +6. The reader lists the twelve changes and six finer depth offsets from two starting distances. Check clip, heading, switch byte and relative player position within 0.001 units.

| Capture | Result |
|---|---|
| R1767, bell and cradle before correction | 116 of 144 pairs differed. The switch byte differed in 60. |
| R1770 against R1767 and R1768 house, five polls | All 288 matched, including 140 activations. |
| R1771 against R1772 and R1768 house, nine polls | All 288 matched, including 112 activations. Peak position error across both holds was 0.000123 units or less. |
| R1774 after streaming | All 320 competing approaches matched the R1544–45 house controls with peak error below 0.000184. |

R1773 compared the stationary grid with the previous **town** traces R445 A and C. Eleven of 320 trials diverged in profile V. In cases 13 and 14 the player was already at depth 31 instead of 31.25 at the press and the switch result changed. Three other approaches changed action or clip. The source of the movement is unknown. The reader checks these differences separately. This regression check cannot establish indoor parity for the earlier stationary differences or identify what displaced the player.

R1775 repeated the full grid with a fixed initial clock in all eight profiles. All 320 matched the earlier town recording for the checked fields across 140 samples each.

### Displaced reaches on four more switches

R1998–2001 use the same 12 corrections and six delays described above. Pair A/B for desktop TV 2F28, C/D for automatic washer 2C40, U/V for motor 2C2A and Y/Z for 2AC3. The first profile in each pair is indoors. Use the first six corrections in R1998 and R2000, the other six in R1999 and R2001. Hold A for five polls in R1998–99 and nine in R2000–01. Test the same placed actor throughout each 36-press run. Its switch state can carry over. Compare the first change relative to each starting state with the separate indoor cradle contact decisions. Require the complete state sequence, clip and heading to match the same model in the house. The checker also verifies the exact pocket transfers at 138 and 6759.

R2000 Z diverged at the twelfth press, sample 2252. Both players started at depth 31.5. The outdoor player entered action 15 at 2253 without reaching. A second interruption followed at 2793. All 25 windows from the first missed press onwards differed, including later reaches starting from the opposite switch state. Keep the failed trace separate. It did not record the input handler. R2002 replays the entire Z sequence with a fixed emulator clock and records the previous update's handler calls in word 14. Bit 1 marks a press.

R2003 repeated the contested input in four towns. Leave profile 0 alone. In profiles 1–3, position a walking villager 31 units ahead of the nominal contact point and 0, 8 or 16 units right from 2228 through 2252. Check 140 updates from the press and inspect the upper screen at +85. Profiles 0 and 2 reached the furniture handler and switched at +10. Profiles 1 and 3 entered dialogue with Shari or Rory without a furniture press. In profile 1 contact had already displaced the player to depth 32.236. Profile 3 retained depth 31.5. These forced approaches can overlap the furniture. They establish the input priority in these trials. Pathfinding and the original interruptions remain separate questions. Preserve native dialogue priority.

With the R2002 replay, all 576 paired approaches matched the sampled clip, heading and switch byte over 140 updates. The peak position difference was 0.000123 world units or less. Each model switched in 38 of 72 five-poll cases at +6 and 36 of 72 nine-poll cases at +10. The comparison does not measure rendered hand contact, sound or switch effects. Run `python tools/compare_reach_change.py local` to check the historical differences and the new pairs together.
