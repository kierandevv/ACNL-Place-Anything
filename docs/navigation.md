# Dense villager navigation

## What changes during play

Leave a continuous walking lane. A one-tile aisle can work on clear, level ground. A villager close to the edge of the next tile can block a push or turn. Wait for them to pass and try again. A sealed enclosure has no usable exit.

The game still owns walking, collision, animation and the requested destination. Ordinary outdoor walks can take temporary detours. Special scripts, doors, events and interactions that bypass this walk routine need separate checks.

- **Slides and turns.** The layout changes to its destination at the start of the animation. Previously the old tile became available too early. Keep the rectangle covering the old and new footprints blocked until the actor leaves native states 3–5. A turn uses the same rectangle for admission and steering.
- **Pickup.** Keep the floor footprint through state 6 even when the actor has left the active list. The last piece in town receives the same protection. A tabletop item adds no extra obstacle.
- **Clearance.** Read current villager positions once per footprint check. Apply the same 15.5 world units of clearance used by walking collision, including the player's retreat tile for a pull. Do not retain pointers into the villager list.
- **Route changes.** Invalidate cached directions at both ends of a move or shrink. Skip an unnecessary return to the centre when the villager is already aligned within half a unit of the next leg. A room reset drops the temporary bounds.

## Loose snowballs

If a saved piece is missing in winter, check for a snowball on its tiles. Roll it clear to let the piece return. The mod keeps the furniture stored while the tile is occupied. A snowball can also block a new placement or move. The check uses the centre of the snowball and applies when the game profile supports it. See the [winter tests](streaming.md#waiting-for-snowballs-during-restoration).

## Placement refusals

When **Display** cannot place a floor item because a villager is too close, the message reads **Someone is in the way**. Wait for the villager to pass, then select Display again. If a second position fits, the game uses it immediately. **Clear the tile ahead** still applies to terrain and ground items.

The placement search checks stored pieces, elevation, live furniture, ground and town restrictions before the villager list. A failed villager check releases the candidate cells immediately. Only an actual overlapping position sets the new message flag. An unavailable villager manager still prevents placement without attributing it to a person. A later successful candidate wins. Only a successful spawn can move the item out of pockets. The change adds no per-frame checks or save data.

### Repeated Display tests

Run `python tools/compare_placement_refusals.py local` against the private EUR Welcome amiibo profiles. R2059 and R2060 use 24 attempts per boot on A, B, C, D, U, V, Y and Z. Start with the R2006 town copies and empty in-memory outdoor layouts. Seed one ranch table in pocket 12 only at the beginning of each boot. Every 400 updates face north at Z 1007 and X 1296 (1264 on D). Open pockets at 15, touch the slot at 65, confirm at 120 and close at 210. Press Y at 300 only if the table left the pocket. Check every transfer, actor phase and return, including the attempt immediately after each refusal.

- R2059 used ordinary NPC positions. Of 192 attempts, 187 used the first position, two used the other side and three failed. All three refusals had a listed NPC inside the clearance area of both candidates. For example, in A trial 14 the NPC was at X 1296 and Z 936. Both table footprints included that point. The next attempt succeeded. The older R2049, R2051 and R2055 recordings lack NPC positions, so this cannot identify their original blockers.
- R2060 substituted test positions only for the first eight placement queries per profile. Use a villager in the shared column at Z 944 on trials 1 and 7, the east column on 3, the west column on 5, and a distant position on even trials. The driver changes the coordinates supplied to the clearance check without moving game actors. On D trial 7, face the flower at (41,29) from X 1328. All 15 shared-column refusals reported the person, eight east obstructions selected the other side and 40 attempts used the first position. The flower blocked both candidates with item AE and retained the ground message. The remaining 128 attempts used live positions and all succeeded.

Record 16 little-endian words per sample. The first eight are input, update, pocket item, Display result, candidate count, active table state plus one or zero if absent, and player X/Z. Each candidate uses four words for minimum cell (X high, Z low), reason, detail and ground flags. Reasons 1–5 are stored overlap, person, height, accepted and field refusal. NPC detail packs the live X/Z in eighths of a unit, even when the control substitutes a test position. Field detail identifies the blocked cell and the low 16 flag bits give the ground item.

R2061 replayed the [two-cell tabletop sequence](tabletop-audit.md#two-cell-turns-from-either-end) outdoors with live positions only. Repeat the R2055 order twice per profile, pairing A and B, C and D, U and V, Y and Z on the same items. Use 940 updates per attempt. Skip the upper placement, turns and pickups if the table was refused. Words 5–7 now hold the table phase, upper phase (999 if absent) and player clip. All 80 table placements used the first candidate, including the 2E96 trials. Both turns and pickups completed each time. This replay did not reproduce the earlier R2055 refusal. Across R2059–61, all 24 disposable boots retained their on-disk pocket, dresser and layout bytes.

## Turning between adjacent seats

A player on the polka-dot stool enters action 174 for 16 updates before trying a side exit or turning back to the front. This action number is distinct from seated animation clip 174. Previously the outdoor player update cleared the occupied actor after the first turn update. The native seat lookup restored it when the turn ended. R2006 recorded 15 missing ownership samples per turn across eight turns. The seat still rendered. The gap removed its protection against streaming and ground reconciliation. Keep the actor through action 174 as well as actions 121–127. A turn alone never reserves the landing.

Run `python tools/compare_adjacent_seats.py local` on private EUR WA Azahar traces. Display the neighbour first at 120 and the centre seat at 380. Use ranch chair 29EF and polka-dot stool 2A6A in both orders, with the neighbour to the west or east. At 520 and 840 approach each seat from the south. Walk north at +16, try Y at +90, push toward the other seat at +130 and exit south at +220. Collect the centre seat at 1180, then free test pocket 12 in memory and collect the neighbour at 1280. Do not save.

- R2004 started both approaches 37 units away. At the west seat only, the indoor player shifted from depth 37 to 33 before moving. This made entry two updates earlier in the house. R2006 and R2007 start the second approach at 33 in both scenes to compare identical positions.
- R2006 paired A/B, C/D, U/V and Y/Z indoors and outdoors. R2007 repeated the outdoor inputs after the fix. Across eight visits the player retained the correct seat during every turn. Seated Y left both seats intact. The other seat blocked all side exits. The clip, action and heading matched indoors from 520 through 1159. The largest axis difference was 0.000123 units or less after subtracting the scene offset.
- R2005 and R2008 used the same seat orders outdoors in B/D/V/Z and 0/1/2/3. Space the visits 420 updates apart. Position a listed walker on the front landing from +200 through +294. Move them clear at +295 and retry at +315. Delay both pickups by 200. All eight front exits were refused, all eight retries succeeded and the landing was reserved only after a successful check. Movement, clips, actions and landing timing matched before and after the fix. This controls a walking NPC. It does not test another human player or a scripted event.

Use 1,400 rows for R2006–07 and 1,600 for R2005 and R2008. Each row contains 16 little-endian words. Record item, sample, pocket 12, held input, clip, centre phase, neighbour phase, occupied actor, neighbour actor, centre actor, landing width, player XYZ floats, yaw and action. For the villager runs replace the occupied actor with NPC X/Z packed high/low. R2008 records the occupied actor in place of neighbour phase.

### West approach and a blocked placement

R2009 checked the R2004 difference before displaying either test seat. In each of four indoor profiles and four town profiles, set the player at 24 positions for ten samples each with no input. Use indoor X 208, 240 and 272 at both Z 368 and 336 plus depths 31, 33, 35 and 37. Add (1056, 112, 608) in town. At X 208 the house corrected Z 403 and 405 to 401 on the next sample. The player remained idle. None of the other sampled locations shifted. No test chair was present, so changing outdoor seating timing to compensate would introduce a mismatch on clear ground.

Move the seats one tile north to Z 336 and 944 respectively. Start the R2006 schedule after the 240 control samples and use depth 37 for both approaches. The west approaches now matched through entry without adjusting either starting distance. Seven complete outdoor sequences, including three additional east placement controls, matched their indoor references over 14 visits. The largest player axis difference was 0.000123 units or less.

- In R2009 D the first Display kept the stool in pocket 12. Exclude this open side from occupied-seat comparisons. R2010 D reported Blocked. R2011 D traced the refusal to the tile reservation. The same east layout succeeded in B, V and Z. R2012 D found yellow cosmos (00AE) at (41,29) without a wall, lock or structure reservation.
- R2013 D left pocket 13 empty in the disposable fixture. After the same refusal, position the player on the flower at 500 and press Y at 522. Action 61 started at 523. Pocket 13 received 000D293E at 530. Restart the placement sequence at 680 without replacing the stool in pocket 12. Display at 800 transferred that stool at 818. Both seat visits, blocked side exits, clear front exits and pickups passed. The test made no town save.

Run the adjacent seat checker above. R2009–12 have 1,640 samples, R2013 has 2,080. Use the R2006 fields with absolute sample indices. During placement R2010–13 put the result in word 7. From R2011 the next byte identifies the failed check (4 for reservation). In R2012 word 10 at refusal contains the ground ID with flags for wall, lock and structure in bits 16–18. R2013 uses word 10 for pocket 13 until sample 1200.

## Search budget

Clear paths skip the search and terrain checks. Start a blocked walk with a 15 × 15 search. When that window clips a route, a 35 × 35 fallback can reach around longer rows. A far goal can also extend from a boundary. Check ground and height along candidate paths and reuse results during replanning. An occupied goal can end the walk at a nearby reachable tile.

One packed node per tile holds the terrain status and the direction back to its parent. The queue doubles as the reverse path. Each of 16 routes stores up to 21 turns or endpoints plus a starting centre. If the route is longer, resume with the wider search at the last cached turn. Reverting to the smaller window there caused a loop in a winding host test. The shared search, routes and floor index stay under 5 KiB by compile-time assertion. The temporary move and pickup bounds are separate fixed fields. There is no new heap allocation or save format.

## Azahar comparison

Muted, isolated European Welcome amiibo 1.5 profiles with the Hardware32 override. The test driver chose a live walking villager, checked membership in the NPC list, set the starting position once per case and requested a native walk. It simulated grip, stick and pickup inputs. The native schedule could resume after arrival. Driver controls, temporary layout substitutions and trace collection are absent from distributed plugins.

The initial layout had four rows at Z 25, 27, 29 and 31, each spanning X 37–40 and 43–46. The New profile moved a cushion at (40,31). The Old profile substituted a two-tile alpine dresser in memory. Both started with 32 active actors. The first control used (44,30), which contained a native town item. The scored control ends at (42,30).

| R332 first run | New, cushion | Old, dresser |
|---|---:|---:|
| Direct aisle | 165 | 165 |
| Cross an occupied row | 211 | 215 |
| Push into walking lane | 374 | 373 |
| Pull out of lane | 191 | 217 |
| Turn | 138 | 361 |
| Reverse turn | 166 | 327, turn blocked |
| Pickup during approach | 246 | 248 |
| Direct walk through former footprint | 84 | 84 |

Values are movement updates to the first arrival signal within four world units of the requested goal. Each case sampled 600 updates. Slide revisions occurred at 41 and 64, accepted turns at 35 and 50, pickup at 61 and 68. At 61 the item was in the pocket and 31 actors remained. The last walk crossed (40,31) along X 1296. Median emulated interval was 33.426 ms and maximum 34.197 ms across the within-case samples. These timings include instrumentation and do not measure physical hardware.

R327 had already aimed across the old tile at the start of the pull. R328 held the detour through motion. In R330 a near-edge approach prevented a push before the villager entered the tile. In R331 the dresser turned back successfully with clearance. In R332 the villager reached X 1358.3 on update 34, within the swept edge at X 1344 plus 15.5. The turn was refused, orientation stayed unchanged and the walk continued. In the R332 repeat the villager was at X 1360.7 on update 34. The same reverse turn succeeded, the villager arrived at update 225 and the reopened lane again took 84 updates. An intervening boot produced no walking samples and is excluded.

A separate 32-actor test put 15 pieces across X 32–46 at Z 29. The requested walk ran from (39,30) to (39,28). R329 ended it on update 1 at the starting point. R332 routed around the end and reached the original goal at update 600. Host tests additionally cover 32-cell barriers on both axes, a sealed barrier, sub-tile margins, route invalidation and a staircase exceeding the turn cache.

## Physical follow-up

Start with the default cap. Repeat the aisle, dresser turn, pull and pickup near a walking villager. Confirm that the blocked move succeeds after the villager leaves and that the reopened tile can be crossed. Repeat after a building visit and streaming out and back. Check spontaneous schedules, conversations, special events and sustained frame times separately on console. Record the town location, model, build, active limit and direction for any stall.

## Walking across a seat exit

A check when the player starts to stand can miss a villager arriving during the animation. R1646 placed the walking villager one tile to the side at update 650 and aimed across the landing. The player finished standing on target but could slide afterwards without input. On the massage recliner X changed from 1296 to 1270.2 by update 730. R1647 started the walk two tiles away at 610 and reproduced the push on approaches already in progress.

Reserve one cell for ordinary walking routes after a successful exit check. Reuse the existing route workspace and invalidate cached directions when the reservation starts and ends. Hold it through actions 125 and 126 and idle action 6 on the landing tile. Release on movement, other actions, room reset or the last active piece leaving. There is no change to the saved layout. In R1649 and R1650 the first implementation missed the last pickup because listener updates had stopped. The checker rejects all six stale reservations from R1649.

### Azahar verification

R1651 and R1652 repeated the two schedules in eight isolated EUR WA profiles each. Pair opposite approaches on the ranch chair, polka-dot stool, massage recliner and space captain's seat. Request an exit at 650, retry at 740 if seated, reposition for pickup at 835 and press Y at 855. The driver placed a villager once, then supplied a temporary crossing goal on native walk updates through 737. Native movement, collision and scheduling continued.

| Run | Moving during first successful stand at 651 | Minimum separation | Largest idle displacement through 834 |
|---|---:|---:|---:|
| R1651 | 6 | 31.250 | 0.293 |
| R1652 | 3 | 33.609 | 0.000 |

Only count an active walk with an updated target and at least one unit of net movement during the stand. Five more initial exits succeeded without meeting that movement threshold. In R1652 C the player stood on retry. In D the walker stopped at X 1323.91, Z 1008.28, still within the 31.5-unit margin on both axes. Both attempts played refusal 127. Y left the occupied stool in place. All 15 successful exits ended in pickup and cleared the reservation by update 857.

Use the [seat trace checker](floor-sweep.md#villagers-in-the-way) with the same profile order. In these two runs word 5 is the landing reservation width, 6 counts redirected goals, 7 and 10 are villager X and Z as float bits and 8 identifies the villager. The earlier 76 house and town pairs are historical controls. These tests do not establish behaviour for scripted movement or another resident sharing a seat.

### Forced crossings during stand-up

A reservation steers ordinary walks. An actor moved directly onto the landing can still push the player once they are standing. The same push occurs when the crossing starts later during idle. Keep native player collision enabled. These tests impose villager coordinates in a private driver. They do not show that a normal event script follows this path.

Repeat R2008 with its two adjacent seats, but omit the retry at +315. Use the four R2008 starting saves and command values 1–4. Move a listed walker along Z 1008, west in profiles 0 and 2 and east in 1 and 3. From +200 clamp the signed X offset to ±48, moving two units per update to cross the landing centre at the first idle sample (+249 on the chair, +266 on the stool). Move the actor clear to Z 1104 at +305. For early release, stop writing coordinates until that last reposition. R2046 delays the entire villager window by 48 updates.

| Run | Last controlled approach | Valid visits | Final displacement on the largest axis |
|---|---|---:|---:|
| R2043 | Through the player and past the landing | 8 | 6.365–79.761 |
| R2044 and R2047 even profiles | Two units from centre, one update before idle | 10 | 2.868–61.350 |
| R2045 and R2047 odd profiles | One tile from centre, 16 updates before idle | 8 | 0.000 |
| R2046 | Through the already idle player | 8 | 70.515–79.787 |

Use `python tools/compare_seat_crossings.py local` with the R2008 trace format. R2044 profile 0 and R2047 profile 3 had no walker in the window. R2045 profile 1 refused the first Display and kept the stool. Exclude those six visits. R2047 repeated the two missing seat orders successfully in profiles 0 and 1.

Across 34 valid visits, pocket, input, player clip, action and yaw matched R2006 indoors from +90 through +319. Position matched within 0.001 units through the first idle sample. Measure final displacement at +419 relative to that indoor landing, after offset correction. The reservation survived the stand and released one update after leaving the tile in all 15 displaced exits that crossed a tile boundary. Both seats could be picked up after repositioning. A forced overlap can still displace an idle player by more than two tiles. A natural event that moves a villager through the player needs its own reproduction before changing collision or restricting player control.

## Crossing during bed exits, throws and pushes

The following EUR Welcome amiibo 1.5 Azahar trials use eight muted, disposable profiles. Place one live villager beside the target at the start of each test window and supply a temporary goal on the opposite side during ordinary walk updates. Leave the native movement, collision and animation enabled. Count a moving case only when the walk hook ran and the actor moved at least one unit during the measured interval. A crossing after release requires positions beyond both edges and a sample within three units of the centre.

### Getting out of bed

R1658 and R1660 use the northward setup from [villagers and bed exits](floor-sweep.md#villagers-and-bed-exits). Send a walker across the target at 715 as the player gets up. The double bed far exit includes a roll. Hold the stick away from the bed from 785 through 824. Repeat the crossing at 850. R1660 waits up to 480 polls for a recent walk before starting each window.

All 16 stand animations reserved the landing at 716 and released it at 787, one update after walking began. Thirteen had active walks during stand-up. The closest of these came within 31.75 units of the player. Maximum horizontal drift through the idle interval was under 0.02 units. Four R1658 and all eight R1660 walkers crossed the released tile. Each test collected the bed after walking away.

### Throw and push

Use 29EF, 2A6A, 2F8D and 2E51 with a walker from west and east on each. Display at (1296,976). Start the crossing at 397 in R1659 and R1661 or 398 in R1662 and R1663. Growth starts at 444. Hold A at 620 and push north at 650. Aim at the old tile again from 648 or 657 respectively. Check both occupied cells through the slide from 657 to 679. Probe the old tile again at 790. In R1663 move the player three tiles south of the old position at 740 to separate furniture clearance from ordinary player collision. Collect the piece at its new position with Y at 1080.

| Run | Active throws | Active pushes | Crossed old cell afterwards |
|---|---:|---:|---:|
| R1659 | 6 | 3 | 3 |
| R1661 | 3 | 5 | 3 |
| R1662 | 6 | 7 | 2 |
| R1663 | 5 | 6 | 8 |

R1659 B and Z entered action 15 on A. The piece stayed placed and neither case counts as a push. In R1661 V the approaching walker moved inside the 31.5-unit clearance margin at 398. Display was refused and the item stayed in pockets. The other 29 pushes completed with clip 162 followed by 163 and successful pickup. In R1664 repeat the westbound stool throw alone, selecting a walker during 398–435. Four of eight trials had active walks and all eight returned the stool to pockets. Across runs all eight setups had an active walk in each measured phase. These tests cover one-cell northward pushes on flat ground.

Run `python tools/compare_villager_crossings.py A B C D U V Y Z` with the private trace folders. Use the [seat format](floor-sweep.md#occupied-seats-and-blocked-exits) with 1,200 rows per run or 760 for R1664. Word 5 is reservation width on beds or furniture phase on throws. Word 6 counts redirected walk updates. Words 7 and 10 record villager X and Z as float bits and word 8 identifies the walker. The selected villager may change between windows.

## Floor index and ordinary walking

The previous direct check visited active slots until it found an obstruction. Terrain searches also scanned the placement registry for each candidate cell. A panel with a mounted light consumes two actor slots but only its floor actor contributes collision.

Divide the 80 × 64 playable grid into 20 column strips and 16 row strips, each four tiles wide. Each strip stores a 32-bit mask of floor slots. Rebuild on the first walk after a navigation revision. A cell query intersects the two strip masks. A segment query includes one extra tile on either side of its bounding rectangle for the 15.5-unit walking margin. Both continue to use the exact footprint and segment checks on the remaining candidates. Temporary landing, pickup and moving bounds still have priority.

The index and revision cost 148 bytes. The route window origins range from −1 to 78, so storing them as signed 16-bit coordinates saves 64 bytes across 16 routes. The combined host workspace is 5,104 bytes. The host test checks every tile and 20,480 directed segments against 32 rotated footprints, then moves and removes slots and clears the index.

### EUR Welcome amiibo observations

R1673 placed the player beside the [saved panel layouts](panel-density.md#walking-through-the-panel-rows) and left villagers alone for 6,000 polls in each of four isolated profiles. Only profile 2 recorded villagers near the panels, for 2,077 polls. The walking hook saw 2,750 updates across the profiles and redirected 236. Six redirected updates signalled a stop, all with a goal on an occupied panel. R1674 started four walkers beside the rows across the profiles, once per actor, and left goals and scheduling untouched. There were 7,323 walk updates, 471 redirects and 24 redirected stops, all targeting occupied panels. No sampled villager centre entered a panel cell in either run. A redirected update is one sample, not a complete journey. These observations preceded the index change.

R1675 and R1677 ran the original and indexed tests on the same queries during the 32 maintained panel walks from R1668. The first prototype exceeded the combined 5 KiB host budget. The smaller R1677 version completed all 32 routes with identical decisions and 18,273 slot checks against 392,182 originally, a 95.34% reduction. This counts visits to registry slots during queries. It excludes index refreshes, bit operations, terrain calls and rendering. R1676 and R1678 compared the same decisions during the throw, push and pickup sequence from R1663. No disagreement occurred. The final run included six moving throws, six moving pushes and seven complete crossings of the old cell. Hardware timing is still open.

Run `python tools/compare_floor_index.py P0 P1 P2 P3 A B C D U V Y Z` with private trace folders. R1673–74 use 16-word rows. Read nearby and overlap counts in words 2–3, ready counts in 4–6, walk updates in 7 and redirects, dropped samples and redirected stops in 13–15. Walk files contain three words for sample, actor and flags followed by six floats for current, requested and steered X/Z. Flag bits 0 and 1 indicate stop and changed target. R1675 and R1677 replace panel fields 13–15 with baseline visits, indexed visits and disagreements. R1676 and R1678 use the push format with disagreements in word 12.

## Player contact beside panels

R1956–62 used the R1917 starting layouts from the [dense panel tests](panel-density.md) in four isolated European Welcome amiibo 1.5 Azahar profiles. Walking goals and schedules remained game-controlled. To test movement outside the ordinary walking callback, start a villager between the player and a panel. Hold the Circle Pad toward the panel for 90 polls and observe another 55. Compare with restoration suppressed in the driver.

For each of three starts at polls 300, 750 and 1200, choose a listed NPC 30 polls earlier, favouring the last walker. Set its starting position from 20 polls before the start through the start poll and leave it alone thereafter. Start the player one tile behind. For sideways approaches use X 1328 facing west or 1360 facing east, at Z 944 or 880. For northbound approaches use X 1264, 1296, 1392 or 1424 and Z 1040.

R1959–60 tried an additional approach from Z 784. Two profiles returned the player to the house area instead of the intended starting point. Those profiles lacked loaded panels during the measured attempts. Exclude both runs from the comparison. R1961–62 use the same northbound approach on all four profiles.

Use `python tools/compare_panel_contact.py local` with the private traces. Each of the 1,600 rows has 16 little-endian words. They hold input, sample, selected and total NPC centre overlaps, ready actors, panels, lit mounts, walking callback count, selected NPC, player X/Z, NPC X/Z, most recent callback poll for that NPC, player clip and action. Positions are float bits. Count a close approach below 31 world units during input. Exclude position jumps over eight units per poll from continuous movement counts. Still check every loaded sample for overlap, including discontinuous cases.

R1963 favoured the listed villager whose last recorded walk was earliest. This increased the chance of observing a stationary NPC without suppressing the walking code. The driver selected the first listed NPC if it had no recorded walkers. A callback-free result requires no ordinary walk callback for the selected actor in the entire 145-poll window. Contacts can involve the same villager across multiple windows.

| Run | Direction and build | Ready pieces | Continuous close approaches | Discontinuous | Callback-free among continuous | Entered a panel cell among continuous |
|---|---|---:|---:|---:|---:|---:|
| 1956 | Sideways, empty | 0 | 11 | 1 | 3 | 8 |
| 1957 | Sideways, Hardware32 | 24–25 | 9 | 3 | 4 | 0 |
| 1958 | Sideways, experimental pool | 32 | 12 | 0 | 6 | 0 |
| 1961 | North, empty | 0 | 12 | 0 | 2 | 9 |
| 1962 | North, experimental pool | 32 | 12 | 0 | 0 | 0 |
| 1963 | North, earlier walker | 32 | 9 | 3 | 1 | 0 |

On the empty ground controls, the selected villager entered a future panel cell in 17 of 23 continuous approaches. With all 16 panels and 16 lit mounts present, no listed NPC centre entered a panel cell during the sampled windows. Seven of the 33 continuous approaches had no ordinary walking callback. This measures spatial separation during player input. It does not prove that a particular event script completed or that an NPC can never become stuck. The Hardware32 override was 32 but its single model pool did not load every piece here. Keep the experimental pool separate.

The 32 disposable boots including the rejected controls retained all pocket and dresser bytes and matching layout records. Building, player and town checksums passed. The contact runs used no save input.

## Sideways movement before a tabletop tap

R2138–44 replay the [R2133 A approach](tabletop-audit.md#powered-items-on-adjacent-tables) in muted EUR Welcome amiibo 1.5 Azahar copies. Use `python tools/check_table_contact.py local` with the private recordings. Start from the R2132 A post-save. For empty ground use the same native files and empty generations 39 and 40 with no pending file. Use the same eight positions and A timings as R2133, without saving. At update 880 the driver places the player at X 1296 Z 1007 facing north. The fifth tap starts at 920. The adjacent tabletop cell begins at X 1312.

| Trial | Condition | At or beyond X 1312 at press |
|---|---|---|
| 2138 | Tables, normal villager positions | 0 of 8 |
| 2141 | Tables, release villager at 880 | 1 of 8 |
| 2142 | Empty ground, release at 880 | 1 of 8 |
| 2143 | Tables, force continuing contact | 7 of 8 |
| 2144 | Empty ground, force continuing contact | 7 of 8 |

R2139 and R2140 repositioned the first listed actor only at 880. It returned to its prior coordinates at 881 in every case. Exclude these from contact counts. R2141–44 prefer the last walker at 850 and fall back to the first listed actor. In ABCDUVYZ order use offsets of 2, 6, 10 and 14 units west, first at the player's Z and then six units south. Position the actor from 860 through 880. For sustained contact continue through 919 with X increasing by 0.56 per poll after 880. These deliberate overlaps test collision response. They do not measure normal villager paths or how often players will be bumped.

In R2141 D the villager kept walking after release. Its centre stayed 29.8–30.1 units from the player from 885 through 920. With zero stick and button input the idle player crossed at 900, reaching X 1325.28 at the press. On empty ground R2142 D crossed at 898 and reached 1313.27. The old R2133 A trace crossed at 902 and reached 1322.14. R2133 A and R2141 D both kept 2D9E on and switched 2E91 on at 926. In R2143 U the player moved past the left edge and neither switch changed. All measured fifth taps with tables respected the cell at the press. Keep native contact and target selection. A villager can account for this movement, but R2133 did not record nearby actors.

Record 3,300 Pa rows of 64 words. After the usual eight fields, record raw held input and stick, a spare word, the live record mask and eight packed upper item IDs with state and saved power in the high two bytes. Word 20 holds the active NPC count. Words 21–56 hold up to twelve pointer and XZ triples. End with the selected actor, its last walk callback sample, previous player XZ, current XZ and yaw. All 56 boots retained inventory bytes and layout files and passed player, building and town checksum checks. Native boot bookkeeping can change other save bytes.
