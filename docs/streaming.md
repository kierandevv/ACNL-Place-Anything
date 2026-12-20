# Phase 2 • outdoor streaming and save compatibility

## Walking through 48 saved pieces

[Measurements](cluster-walk.csv) · [Checker](../tools/check_cluster_walk.py)

Use the R2217 layouts on EUR Welcome amiibo 1.5 with a 32-piece cap. In private copies reserve dresser slots 32–47 for cushions at columns 33–36 and 47–50 on rows 27 and 29. Recompute both layouts, the second resident-section checksum and the recovery file using `extend`. Start alternating profiles at X 864 or 1600, Z 912. Use horizontal stick input for up to 240 updates starting at 70 of each 420-update crossing. Walk ten passes, reversing direction between passes. Sample the destination at 390. Record 6,000 rows per boot and compare the first 4,200 town updates.

R2268 encountered a tree at (45,28) and occupied tiles at (48,27), (48,29) and (49,29). R2269 cleared those four cells in copies and updated the native town checksum. NPC contact could still change the route. Keep these observations separate from R2272 onward, which reposition NPCs away from the corridor in the diagnostic driver to isolate streaming. Production never moves villagers for this purpose.

Words 5 and 7 contain player X and Z. Words 6 and 8 form the 48-bit active record mask, word 9 the actor slot mask, words 10–11 the first matrix update mask and 12–13 the 30-update mask. Words 16–47 give the one-based record for each occupied slot. Use the R2225 admission word at 62. R2281 alone records the first sample with a secondary pool in bit 20 of word 60. A negative pool_at value means no observation.

A gap counts one saved piece without a first matrix update for one sample at the specified tile distance, starting at update 70. Use the larger horizontal axis difference to the nearest occupied cell, including both axes of a 2×2 table. Separate records at the same location count separately. A gap is a proxy for possible pop-in. The trace does not determine actual screen visibility or audible changes.

| Run | Model memory and policy | One tile | Two tiles | Three tiles | Actor removals | Model refusals |
|---|---|---:|---:|---:|---:|---:|
| 2272 | Single pool, original | 1,707 | 3,285 | 15,462 | 1,865 | 1,242 |
| 2273 | Single pool, earlier swaps | 1,969 | 2,571 | 10,127 | 1,838 | 1,254 |
| 2276 | Optional pool, original | 0 | 1,216 | 9,356 | 1,680 | 0 |
| 2277 | Optional pool, earlier swaps throughout | 0 | 0 | 1,965 | 1,680 | 0 |
| 2281 | Earlier swaps after allocation | 0 | 0 | 2,082 | 1,680 | 0 |

Each controlled run reached all 80 endpoints in eight copies, saw all 48 models per copy and peaked at 32 simultaneous actors. No child stayed active without its table. All 56 boots preserved inventories and the expected recovery and layout data. The optional pool was requested directly in the test variants. In R2281 it became available at updates 56–193 depending on the profile.

Only use earlier swaps at cap 32 with the secondary heap allocated. R2273 worsened the one-tile result with one pool. The extra rule allows an incoming piece ahead of the last short move to displace a piece five or six tiles away if the incoming piece is at least two tiles closer. A warp clears the direction. Normal eviction exclusions still protect occupied seats, held pieces and active music. R2281 reduced three-tile gaps by 77.7% against R2276 without increasing removals. These tests cover a straight corridor. Turns, physical frame delivery, render visibility and single-pool delays remain open.

## Direction changes in crowded views

The [direction trials](walk-direction.csv) repeat the 148 KiB pressure route with 48 records before Save and Continue and 47 after pickup. Each run has 48 stops. Compare the first three 420-update crossings in each visit. Classify a missing matrix as ahead when the target's X coordinate is strictly ahead of the player tile in the commanded direction. The control had 1,404 missing record samples at distance three, all ahead. These are possible visual gaps, not a count of visible pop-ins.

| Run | Policy after secondary allocation | Gaps at 3 tiles | At 4 | At 5 | Removals |
|---|---|---:|---:|---:|---:|
| 2407 | Previous polling and two-tile margin | 1,404 | 5,444 | 6,600 | 992 |
| 2416 | Poll at tile crossing | 966 | 4,902 | 6,586 | 992 |
| 2417 | Allow a one-tile advantage across the player | 420 | 3,540 | 6,448 | 992 |
| 2418 | Both changes | 288 | 3,140 | 6,346 | 992 |
| 2423 | Immediate poll and projected distance | 260 | 1,409 | 5,189 | 992 |
| 2458 | Final adjacent crossing policy, 240 KiB | 966 | 4,902 | 6,586 | 992 |
| 2459 | Final adjacent crossing policy, 256 KiB | 966 | 4,902 | 6,586 | 992 |

R2417–18 required the old piece to be behind, at least four tiles away and farther than the new piece ahead. R2423 also considered equal distances when projecting one tile forward gave the new piece a two-tile advantage. All five runs matched every stop with zero gaps within two tiles. Reversal tests below check the cost of those gains. Run `python tools/check_continue_walk.py local --direction`.

R2458 repeated the 148 KiB pressure test. R2459 used 128 KiB of pressure. Both matched all 48 stops across pickup and Save and Continue, with zero gaps through two tiles, no model refusals and no model evictions. R2458 reduced missing samples at three tiles by 31.2% versus R2407 with the same number of removals. All eight fixtures use EUR Welcome amiibo 1.5 in Azahar.

### Repeated turns

The [turn trials](walk-turns.csv) start with the same three crossings. At 1260, alternate between X 1210 and 1460 for twelve legs of 190 updates. Sample each target at offset 180 with the four tables and eight appliances ready. Reverse stick direction every 14 updates from 3540 through 4099. Check for continuing removals at rest from 4150 through 4299. The driver moves villagers off the route. Run `python tools/check_walk_turns.py local`.

R2427, R2429 and R2430 limited each leg to 155 stick updates. Four west-end starts reached only X 1392 on the first eastbound leg, so all three runs scored 92 of 96 stops. R2429 required the projected advantage and a strictly closer incoming piece. D had 19 model refusals with 30 one-tile gaps and 46 two-tile gaps across the turn interval. R2430 allowed projected ties as in R2423. It had no three-tile gaps during the twelve legs, but removals rose from 1,304 in R2427 to 1,504. The later driver allows 180 stick updates to reach the first target.

| Secondary pool | Poll at crossing | Turn targets | Turn removals | Three-tile gaps on turns | Four-tile gaps on turns |
|---|---|---:|---:|---:|---:|
| 240 KiB, R2440 | Previous | 96/96 | 1,352 | 2,156 | 10,636 |
| 240 KiB, R2441 | Immediate | 96/96 | 1,352 | 1,524 | 9,676 |
| 256 KiB, R2442 | Previous | 96/96 | 1,352 | 2,156 | 10,636 |
| 256 KiB, R2443 | Immediate | 96/96 | 1,352 | 1,524 | 9,676 |
| 240 KiB, R2454 | Immediate on adjacent crossings | 96/96 | 1,352 | 1,524 | 9,676 |

All five runs held the two-tile replacement margin. None had a model refusal or a gap within two tiles. In the separate rapid interval each immediate-poll run removed eight pieces across the eight profiles, compared with zero for its control. The minimum active count dropped from 32 to 31, and four-tile gaps fell from 152 to 12. No removals continued in the rest interval. R2441 V's rapid traversal differed from R2440 V by up to 1.165 world units on one axis. The traces do not isolate the cause.

R2447 and R2448 repeat the 240 KiB route with a diagnostic reposition to X 1344, Z 912 at update 3535, five updates before the rapid turns. R2447 saw eight two-tile gaps, all for record 25 at 3552–53 in B, D, V and Z. R2448 polled immediately on the jump and added twelve gaps for record 23. At 3536 A had no eligible victim. Its next attempt came at 3547. The earlier control had found a victim at 3538. The trace does not record the camera position.

The final policy polls the next update on ordinary tile crossings after a second heap is allocated at cap 32. A jump past an adjacent tile keeps the previous three-update delay unless an earlier poll is already due. The single-pool policy, full actor exclusions, two-tile distance margin and 12-update idle interval remain unchanged. R2453 returned to the same eight two-tile gaps as the jump control, with 68 rapid removals in each run. No removals continued at rest. These jump results use an artificial reposition and cannot establish visible pop-in during normal play.

### Single-pool turns

Run `python tools/check_walk_turns.py local --single` for the [per-profile results](single-turns.csv). Use the 48-piece repeated turns above with cap 32, no secondary pool flag, no temporary stage allocation and custom building files. R2504 used the current loader. R2505 used the private R2316 [idle cushion transfer](#reusing-an-idle-cushion) only with all slots occupied. R2506 and R2507 additionally allowed the same transfer after a model refusal with at least 24 and 28 active pieces respectively. Each case retained the distance and clearance checks.

The table covers updates 1260–3539 on eight EUR WA Azahar copies per policy. Each of the 96 targets requires the player to reach the endpoint and the four tables and eight devices to pass the readiness, link and power checks. The 32-active count measures all slots at that same update, independently of readiness. Gaps count missing first-matrix samples at the indicated distance. Transfers change the record in an existing slot and count toward outgoing records.

| Run | Device targets | Stops with 32 active | Minimum active | Updates below 16 | Transfers | Gaps at 1 / 2 / 3 tiles |
|---|---:|---:|---:|---:|---:|---:|
| 2504 control | 95 | 73 | 7 | 606 | 0 | 2713 / 3897 / 19408 |
| 2505 full only | 96 | 60 | 8 | 131 | 486 | 623 / 1528 / 20408 |
| 2506 at least 24 | 96 | 36 | 22 | 0 | 814 | 0 / 198 / 43230 |
| 2507 at least 28 | 96 | 48 | 13 | 5 | 735 | 55 / 360 / 25898 |

At update 2960 in R2504 V the player reached X 1471 with 11 live pieces and a 93,784-byte aligned opening. Tables 0 and 2 and their children were absent. R2504 D reached seven at 2291. There were no missing samples on the player tile during the measured turns. All four policies passed the inventory, layout and journal checks. The transfer probes found no position error in the mature cushion actor or sampled matrix coordinates. These checks do not establish rendered visibility or seating safety.

Keep reuse experimental. R2506 eliminated adjacent gaps on the turn legs but more than doubled three-tile gaps. All candidates reduced the number of full stops. A follow-up should measure whether the largest aligned opening actually grows after each retirement and prioritize maintaining coverage when stationary. No changes to shipped allocation policy or limits.

### Free space after removal

Run `python tools/check_walk_turns.py local --heap` with the [R2508 and R2509 captures](heap-turns.csv). These private EUR WA Azahar builds repeat the single-pool turns at cap 32. The native heap methods are identified by checking the ExpHeap type and its vtable entries. Slot 0x3C measures total free bytes. Slot 0x40 measures the largest allocation available with 4,096-byte alignment. Both are needed to distinguish fragmentation from a shortage of total memory.

For removals marked by bit 31 in word 62, record total free bytes immediately before and after retirement in words 14 and 15, and aligned openings in word 63 and the low 24 bits of word 4. Word 61 is the normal aligned opening at the input poll. The direction bits are unchanged. Reject any secondary pool or victim that does not disappear from the active set. Position and slot checks still use the normal trace fields.

R2508 reproduced all 32 phase rows of R2504 across the shared metrics. No immediate change in either heap measurement occurred during any of 2,016 pressure removals. Of those, 1,432 followed a model refusal and the rest followed a full registry. Of the 1,432, **1,419 had at least 96,000 free bytes in total** but no aligned block that large. By the following input sample, 175 had a larger opening and 100 reached the admission threshold.

In 1,201 cases another pressure removal followed on the next update. All 1,201 showed increased total free space before that second removal. Only 67 showed a larger aligned opening. On D at 2258–2271 total free space grew from 166,680 to 368,576 bytes while the opening stayed at 91,708 bytes. At 2291 only seven actors remained. The heap had 513,656 free bytes and an 89,308-byte opening. The measurements show fragmentation but cannot identify the individual allocations separating the free blocks.

R2509 changed the next poll countdown from one to two after retirement for model pressure only. Ordinary movement can still request a poll sooner. The 33 consecutive removals remaining in R2509 show why this is a delay preference. All totals below cover the turn legs only.

| Run | Device targets | Full stops | Minimum live | Updates below 16 | Gaps at 1 / 2 / 3 tiles |
|---|---:|---:|---:|---:|---|
| 2508 control | 95/96 | 73 | 7 | 606 | 2713 / 3897 / 19408 |
| 2509 delayed retry | 95/96 | 63 | 7 | 416 | 3959 / 4568 / 24060 |

Keep the normal countdown. The delay reduced time below 16 actors, but missed the same number of device targets and made nearby gaps worse. The idle interval had no removals in either run. The control still had 300 two-tile gaps at rest, compared with zero in R2509. Investigate how live allocations divide the heap before changing victim selection. Keep the 96,000-byte check and measure both walking and resting coverage.

### Which allocations split the heap?

R2510 repeated R2508 with a private snapshot of the free list whenever it changed. Run `python tools/check_heap_map.py local` for the snapshots and `python tools/check_walk_turns.py local --heap` for the [route checks](heap-turns.csv). Each Map2510 snapshot stores six little-endian 32-bit words (update, heap start modulo 4096, capacity, free count, used count and header offset), then each free block's header offset and payload size. The probe only reads the model heap. The normal build contains no list traversal or recording.

The checker reconstructed all 34,400 native opening measurements across eight profiles. It selects the largest raw free block that can fit four aligned bytes and subtracts its page padding. In six samples another block offered slightly more space after alignment. None could satisfy the 96,000-byte request. Changing the query alone would not resolve this route.

On D at 1316 the Nabiru ornament (record 11, 309C) joined its table. Over two updates the used count rose by 59. Two ranges became occupied, offsets [111184, 171128) and [219792, 221412), totaling 61,564 bytes including allocator overhead. Both stayed occupied through 2291. These are two regions containing multiple allocations. Attribution is based on the isolated admission, lifetime and release, without native allocation owner tags.

At 2291 the actor left the registry. At 2292 both ranges were free and three holes had merged into [58724, 269232). The aligned opening grew from 89,308 to 206,988 bytes. The same update admitted cushion 17, consuming 9,996 bytes elsewhere. This explains one seven-actor dip. It does not justify evicting that ornament whenever space runs low.

R2511 tried loading the higher numbered sibling first during walking when both were eligible, preserving grouped entry and special tail priority. Device targets fell from 95/96 to 80/96. D missed all twelve targets and V missed four. During turns two-tile gaps increased from 3,897 to 7,124 and time below 16 actors rose from 606 to 1,185 updates. Keep ascending order. Neither run reduced the reserve or changed model detail.

### Split releases across the turn route

Run `python tools/check_heap_ranges.py local` for [release counts](heap-ranges.csv) and `python tools/check_walk_turns.py local --heap` for [coverage](heap-turns.csv). The EUR WA Azahar fixture uses one model heap, 48 placements, cap 32, the existing 96,000-byte check and eight town copies.

For updates 70–4298, compare the free ranges at each forced removal with those on the following update. Include the 16-byte block headers. Exclude samples where a new actor joined on the following update. One released range can contain many allocations. A split release exposes two or more separate ranges. This measures the free space recovered at that moment, without identifying an owner for every allocation.

During turns, group consecutive updates with fewer than 12 live pieces. From the first minimum in each group, find the first opening of at least 96,000 bytes through the first update after the group. Compare newly free ranges against the previous sample and identify the outgoing record one update earlier. A new admission can consume part of the release in this second measurement.

In R2510, 19 of 22 such recoveries exposed multiple ranges. The preceding removal was a tabletop item in 16 cases, a table in five and 2C7B in one. Both seven-actor dips on D followed the same sequence with 309C. Across the whole route 764 of 1,152 isolated cushion removals exposed multiple ranges. Cushion releases occupied 12,220–12,364 bytes including headers. These figures describe this fixture, not safe admission limits.

The private builds made the following changes independently.

- R2512 selected native first fit before a restore if the first free block had at least 96,000 bytes after page alignment. Otherwise it selected smallest fit.
- R2513 selected first fit only for plain 2D42 when the first aligned opening was at least 16 KiB and below 96,000 bytes. The ordinary admission check still required an adequate opening elsewhere.
- R2514 kept smallest fit. After a model refusal it preferred the farthest eligible tabletop item if within one tile of the farthest eligible victim. R2515 required equal distance.
- R2516 restricted the R2515 tie break to fewer than 16 active pieces. All selection trials retained the distance, parent, interaction and destination checks.

| Run | Split / isolated releases | Turn targets / 96 | Full stops | Minimum live | Updates below 16 | Gaps at 1 / 2 / 3 tiles |
|---|---:|---:|---:|---:|---:|---:|
| 2510 | 961 / 1403 | 95 | 73 | 7 | 606 | 2713 / 3897 / 19408 |
| 2512 | 1008 / 1470 | 80 | 63 | 6 | 768 | 2898 / 5526 / 22601 |
| 2513 | 729 / 1286 | 91 | 60 | 5 | 766 | 3084 / 4414 / 22726 |
| 2514 | 947 / 1357 | 91 | 73 | 6 | 600 | 3042 / 4257 / 19598 |
| 2515 | 958 / 1346 | 93 | 74 | 8 | 410 | 2050 / 3742 / 19345 |
| 2516 | 987 / 1376 | 93 | 74 | 8 | 581 | 2881 / 4187 / 19906 |

Keep the current policy. R2513 reduced the fraction of split cushion releases from 66.3% to 50.9% but recorded the lowest active count. R2515 reduced one-tile gaps by 24.4% but failed two more device targets than the control. Restricting the tie break in R2516 did not recover those targets. All variants passed the inventory and layout checks. The tests do not establish rendered visibility, and these private allocator changes are excluded from the standard and hardware packages.

### Predicting the next aligned opening

R2510 gives an offline reference. At each single admission, estimate a model's initial footprint from the largest range that stopped being free. At retirement, combine it with immediately adjacent free blocks and subtract the header and page padding. Count a recovery when the next update admitted an actor or had at least 96,000 aligned bytes available. Counting only the sampled opening misses cases where the incoming piece already used that space.

Run `python tools/check_heap_forecast.py local` for the [forecast scores](heap-forecast.csv). Of 1,432 R2510 retirements after model refusal, 74 had no usable estimate. The replay flagged 34, all followed by admissions. It missed 64 recoveries among unflagged samples with estimates. This estimates the original victim's release. It does not simulate the outcome of removing a different actor.

The live Azahar probes on EUR WA 1.5 remembered the main block when an actor's creation added exactly one used block to the forward heap. R2517 used that block alone. Later probes followed up to 96 subsequent allocation nodes once before the next restore or pressure decision and extended the estimate when a block touched either end. Only after a model refusal, inspect up to 64 free blocks and combine adjacent ranges with each eligible actor's estimate. Ignore stale actor identities and keep the original victim if it already predicts enough space. Otherwise prefer the farthest eligible actor predicted to open enough space. The native admission check always runs again. No saved record or live allocation is relocated.

Bit 28 in word 62 marks a changed selection. Live scores count only changed selections followed by retirement. They cover updates 70–4298 on the full turn route. Device, full-stop and gap counts come from the [turn legs only](heap-turns.csv).

| Run | Eligible distance relative to original | Changed picks followed by admission | Device targets | Full stops | Minimum | Updates below 16 | Gaps at 1 / 2 / 3 tiles |
|---|---|---:|---:|---:|---:|---:|---|
| 2510 | Control | — | 95 | 73 | 7 | 606 | 2713 / 3897 / 19408 |
| 2517 | Within two, main block only | 33/33 | 93 | 71 | 10 | 524 | 2692 / 3574 / 19941 |
| 2518 | Within two | 54/54 | 94 | 73 | 6 | 480 | 2815 / 3765 / 19249 |
| 2519 | Within six | 60/60 | 96 | 75 | 9 | 274 | 1903 / 3134 / 17829 |
| 2520 | Equal only | 50/50 | 96 | 71 | 10 | 152 | 1267 / 2723 / 18868 |
| 2525 | Within six, preserve floor preference | 56/56 | 94 | 68 | 6 | 556 | 2885 / 3733 / 19959 |

R2525 kept the original floor victim when an alternative would remove a tabletop item. It could still choose a different floor victim. This protects the attachment only when the normal selection would also keep it.

#### Ten straight crossings

Run `python tools/check_heap_forecast.py local --straight` for [the second route](forecast-straight.csv). Reuse the first crossing inputs every 420 updates in alternating directions. Check the exact expected record masks, matrix readiness, table links, power and position at offset 390. All 320 stops had the expected **count** of 32 east or 22 west. R2521 D at the second stop and V at the tenth had record 28 instead of 9 and 8 respectively. Both showed fewer devices despite a full registry.

| Run | Policy | Matched stops / 80 | Minimum | Updates below 16 | Gaps at 1 / 2 / 3 tiles |
|---|---|---:|---:|---:|---|
| 2522 | Control | 80 | 7 | 352 | 1464 / 2926 / 14119 |
| 2521 | Within six | 78 | 9 | 333 | 1388 / 2967 / 14257 |
| 2523 | Equal only | 80 | 7 | 312 | 1339 / 2897 / 14050 |
| 2524 | Within six, preserve floor preference | 80 | 10 | 328 | 1298 / 2943 / 14121 |

The equal-distance candidate matched all 96 device targets and 80 straight stops. It reduced one-tile gaps by 53.3% on turns and 8.5% on straight crossings. All 84 changes of victim across the two runs were followed by admissions. Two fewer turn stops reached 32 active slots than the control, and the straight-route minimum stayed at seven. Gaps count first matrix updates, not visible frames.

Keep these private trials out of normal builds. The probe reads allocation lists directly and does not establish synchronization with worker threads. A production candidate needs a bounded, synchronized source of occupancy data and a fallback for missing or stale observations. Measure time spent on pressure decisions, test occupied seats and moving villagers, and repeat with different layouts and real hardware before adoption.

#### Synchronized equal-distance trial

The [experimental reader](../core/forecast.hpp) takes a nonblocking lock before reading allocation metadata. A failed acquisition skips the read. A scope guard releases the lock even if validation fails. Check the forward heap start, size, node boundaries, offsets, links and alignment before accepting a hint. Walk at most 96 following used nodes and copy at most 32 free ranges. Release the lock before comparing candidates or invoking the game. Retain the normal choice when the snapshot is unavailable. Predictions never authorize a spawn.

The private EUR WA adapter used the model heap critical section at +0x54 with the lock flag at +0x70. The local executable's free-size method calls the matching unlock routine. The test used TryEnter through 0x34B16C and unlock through 0x138D68. No lock spans actor creation. Compare the used count on separate locked reads and record the tail only for a single increase. Validate the actor and heap identity before extending its span. This is a heuristic because other work can run between reads. The timing builds did not walk either allocation list for diagnostics. The game adapter remains private and the reader is excluded from packaged builds.

Run `python tools/check_forecast_timing.py local` for [per-profile timing](forecast-timing.csv). Trace words 14 and 15 are the elapsed emulated ticks for recording an allocation and choosing between tied candidates. Word 63 has the choice count in the low half and skipped observations in the high half. Divide ticks by 268,123.48 for milliseconds. The columns report nonzero samples and nearest-rank percentiles per profile. Timing excludes the normal eligibility scan and game work such as model creation.

| Run | Route | Targets | Changed choices | Skipped observations | Maximum choice time |
|---|---|---:|---:|---:|---:|
| 2526 | Turns | 96/96 | 50 | 0 | 0.0464 ms |
| 2527 | Straight | 79/80 | 37 | 0 | 0.1132 ms |
| 2528 | Turns with forced lock refusal | 95/96 | 0 | 3338 | 0.0249 ms |
| 2529 | Straight with movement trace | 80/80 | 34 | 0 | 0.0459 ms |

All 121 changed decisions were followed by an admission. R2526 followed R2520 and R2528 followed R2504 for all 4,300 samples in each copy, including actor membership, slot order, aligned opening, selection and player coordinates. Matrix timing is counted separately. R2528 simulated a busy lock by returning false before calling TryEnter. It checks fallback, not actual contention. No natural lock refusal occurred. The maximum per-profile 95th percentile for a synchronized choice was 0.0427 ms in Azahar. This gives no physical CPU or frame delivery guarantee.

Two straight runs diverged from R2523. The comparison checks only the first 105 updates for identical decisions and positions in these two copies, while retaining all endpoint checks and timing samples. R2527 D slowed at 105 before the first changed choice at 221. At 390 it had only reached X 1080.94 instead of below 900. R2529 D passed, but V moved sideways from Z 912 to 911 at 105–106. Action 13, clip 14, facing 49152 and injected stick X −150 were unchanged from 100 through 179. V still reached the west endpoint. The movement trace does not identify a collision owner. See the winter controls below.

#### Winter corridor controls

R2530–33 used disposable EUR WA Azahar towns with the custom buildings, the single model pool and a 48-piece layout. The private probe moved villagers off the route. Half the copies suppressed village furniture restoration. The others had 32 active pieces at update 78. Start at X 1600, Z 912 and hold west from update 70 through 309 while X exceeds 874. All eight R2530 paths matched with the native snowballs left in their original locations.

At update 78 in R2531, position the first native snowball at Y 112 after checking its actor type. Let the game handle motion and collision. Swap which towns load furniture in R2532. Coordinates below are game units. The first difference compares player X and Z to the clear route. The last columns show player X at update 390.

| Snowball X, Z | First difference | Furnished | Empty |
|---|---:|---:|---:|
| 1456, 912 | 105 | 1080.94 | 862.10 |
| 1360, 912 | 130 | 1037.72 | 861.92 |
| 1456, 916 | 106 | 1085.83 | 860.61 |
| 1456, 976 | None | 860.86 | 860.86 |

At update 250 the three obstructing balls were within five units of the lane centre with furniture and over 20 units away without it. The first two furnished routes reproduced R2527 D and R2400 V respectively for all 420 player positions. The original traces lack snowball coordinates, so this establishes a mechanism without identifying the historical collision owner. The smaller sideways change on R2529 V remains unexplained. Keep native snowball collision in gameplay and separate obstructed runs from performance comparisons.

R2532 C stopped before west input or relocation. Azahar logged unmapped reads at address 8 from PCs 0x006F7A60 and 0x006F7A84 with restoration suppressed. Both PCs are in the loop starting at 0x006F79F4. The logged PCs alone do not identify the invalid object. Retain this as an unresolved diagnostic failure. R2533 C repeated the empty control without unmapped reads and matched R2531 Y for all 420 positions.

Run `python tools/check_snow_route.py local` against the archived captures. It checks eight baseline traces and eight pairs with swapped restoration, including R2533 C in place of the incomplete sample. All eight pairs matched throughout. The check also verifies input, actor identity, initial placement, lateral separation at update 250 and the two historical paths. The position overrides exist only in the private probe.

#### Waiting for snowballs during restoration

R2534 placed the first loose snowball on the centre of a saved cushion before restoration. Test columns 44–47 on both sides of the lane, rows 27 and 29. At update 70 seven of eight copies showed a snowball at the same centre as a cushion with at least 30 matrix updates. In C the actor disappeared before that sample. None reproduced the smaller R2529 V displacement.

The plugin now checks the two loose snowball centres before accepting a floor footprint. It follows the tile boundaries in the [decompiled town construction check](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsSnowBallMgr.cpp#L163-L179). It leaves the ball and saved record alone and uses the existing visitor queue to retry. The check runs on footprint requests and queued retries. It adds no per-piece state or frame scan. On EUR WA the instructions at 0x225F28, 0x225F38 and 0x225F3C and their literals identify the manager and array. Check the relative ModuleWinter method address before reading an actor. A mismatch skips the optional check. Verify the original cartridge separately. Built snowmen use the ordinary field item check.

R2535 moved the first ball clear at update 85. C ended with the same unmapped read signature as R2532 C. Its last complete trace block precedes the first town sample. R2537 C completed the separate repeat. R2536 put both balls on opposite cushions and moved the second clear at 140. Only the diagnostic driver relocates them. Run the winter checker above for these results and the 48-record layout, pending recovery, inventory, building and town checks.

| Test | Copies | Active at 70 | Pieces held back | Updates from clearance to actor |
|---|---:|---:|---:|---:|
| One loose ball | 8 | 31 | 8 | 2–5 |
| Two loose balls | 8 | 30 | 16 | 2–5 |

All 24 pieces reached 30 matrix updates 29 updates after first appearing. Each two-ball copy had all 32 slots occupied at 180. Matrix counts do not prove on-screen visibility. Test natural rolling, pocket placement and moves beside a snowball on hardware. The two C failures remain open. Neither is proof that the winter check caused the error, since R2532 predates it.

#### Winter entry and collision counts

R2540–47 used one copy of the R2269 C town, inventory and layout per Azahar profile. Run `python tools/check_winter_entry.py local` against the [private traces](../tools/check_winter_entry.py). The driver left villagers and both loose snowballs under game control. For each profile, rotate through the front door at (2096,2144) and the furniture corridor at (1600,912), with and without restoration. The door is beyond range of the cluster. Use 2,400 input samples per launch including at least 900 field updates. All 32 stationary launches completed. The corridor with restoration settled at 32 pieces. The other three conditions stayed empty.

The native routine at 0x006F79F4 queries collision lists. The clear routine at 0x006F7B9C resets 100 pointer slots. The private driver sampled counts at offset 4 from 0x986BE0, 0x986D78, 0x986F10, 0x9870A8 and 0x994D24 into trace words 49, 51, 53, 55 and 57. The first two lists can clear and refill between samples. A sampled maximum cannot establish an in-frame peak. The driver changes no list entries.

For R2544–47, start in the corridor, reverse direction every 420 updates and check the endpoint at 390. Each launch contains ten crossings in 6,000 input samples. Swap the four furnished and four empty profiles between R2544 and R2545. The usual model set has 318 replacement paths with compact files on C and padded files elsewhere. R2546 used compact files everywhere and R2547 used the stock game. Tests used an isolated copy of each building set.

| Trial | Endpoints reached | Field samples | Retirements | Extra update before first matrix |
|---|---:|---:|---:|---:|
| R2544 usual | 80/80 | 36,177 | 936 | 3 |
| R2545 swapped | 80/80 | 36,177 | 936 | 0 |
| R2546 compact | 80/80 | 36,179 | 936 | 3 |
| R2547 stock | 80/80 | 35,954 | 943 | 69 |

Across 29,504 stationary and 144,487 walking samples, list 0x986F10 held seven entries plus one for each live piece with a matrix and each piece retired on that update. Its sampled maximum was 39. A delay in the first matrix coincided with a delay in the count. This comparison cannot identify the individual colliders or prove that the mesh was visible. All 64 launches passed the town and building checksums, inventory and layout comparisons without logged unmapped accesses. Keep the two earlier C failures open. The results give no reason to increase list capacity or suppress native collision.

#### Diagnostic writes and first matrices

Of the 75 two-update arrivals above, 71 began at a sample whose zero-based input index was divisible by 20. The private driver writes a block to the emulated SD card every 20 samples. R2548 and R2549 used stock buildings and restoration on all profiles. Write every 20 samples on four profiles and every 30 on the rest, then exchange the intervals. The separate snowball trace still used 20-sample blocks for the first 420 field updates. A host build and tests overlapped part of R2548. R2549 ran without that work.

| Run | Samples per write | One update | Two updates | Three to five | Delayed arrivals starting at an index divisible by the interval |
|---|---:|---:|---:|---:|---:|
| R2548 | 20 | 904 | 131 | 12 | 59/143 |
| R2548 | 30 | 945 | 98 | 17 | 38/115 |
| R2549 | 20 | 1,028 | 60 | 0 | 57/60 |
| R2549 | 30 | 1,011 | 52 | 0 | 48/52 |

Both runs reached all 160 endpoints combined and retained the same collision count relationship. All 4,258 newly active records received a first matrix before retirement. No unmapped accesses appeared in these logs. On the repeat, the extra update often followed the diagnostic write interval. Avoid attributing this delay to compact models or to the packaged plugin. Confirm timing with buffered observations outside the timed window before changing admission. These measurements do not distinguish time spent on storage from other work during the same update.

#### Buffered first matrix comparison

R2550 and R2551 used the same private Hardware32 binary, stock buildings, 48-piece layout and ten crossings per launch. Swap the groups between runs. Both groups kept the same 6,000 samples of 20 words in plugin memory and wrote the 480,000 bytes after the last observation. Four profiles also wrote 20 full rows every 20 updates. The other four made no route trace writes during measurement. Neither group wrote a separate snowball trace. Only the diagnostic binary triggered a packaging warning about the remaining plugin heap. The normal plugin contains no such buffer.

Run `python tools/check_winter_entry.py local` on the archived captures. The compact row stores full-row words 0–11, 49, 51, 53, 55, 57, 60, 61 and 63. Cross-check all retained words against each periodic trace. Measure from live record admission to the first observed matrix for that record. Check collision counts, pocket and dresser inventories, saved layouts and the town and building checksums as above.

| Run | Periodic writes, one update | Periodic writes, two updates | Memory only, one update | Memory only, two updates | Endpoints |
|---|---:|---:|---:|---:|---:|
| R2550 | 1,041 | 68 | 1,070 | 0 | 79/80 |
| R2551 swapped | 1,051 | 60 | 1,088 | 0 | 80/80 |
| R2552 snowball test | 1,034 | 54 | 1,048 | 0 | 76/80 |

All 3,206 buffered arrivals had a matrix on the following update. With periodic writes, 182 of 3,308 took a second update. Of those 182, 178 were admitted at a zero-based input index divisible by 20. Prefer buffered measurements when evaluating loader timing. This comparison concerns the first matrix after admission. It does not measure how long a piece waited for a free slot, the first visible frame or console performance.

R2550 U departed from the clear westbound route at update 138 and stopped at X 1025.30. R2552 positioned a native snowball at X 1328, Y 112, Z 912 at update 78 in A, B, U and V. Those four missed the first endpoint. B and U matched R2550 U for all 420 X and Z samples, one with periodic writes and one without. A and V followed different paths. The original run did not record the obstruction. The checker retains the five misses separately and rejects additional missed legs.

#### Single-pool check with 48 records

The [late table fix](developed.md#single-pool-recovery-after-a-late-table) also ran on eight EUR WA Azahar copies walking between groups of furniture. Each reached all 12 turn endpoints. The first column of results checks the same 12 records at each stop. Matrix counts measure readiness, not screen visibility.

| Hardware32 run | All 12 at 30 matrices | 32 active at stop | Updates below 16 | Minimum active |
|---|---:|---:|---:|---:|
| R2553 control | 95/96 | 73/96 | 606 | 7 |
| R2577 wider pool also allowed with 48 records | 90/96 | 76/96 | 826 | 8 |
| R2579 wider pool restricted to 32 records | 95/96 | 78/96 | 680 | 7 |

Keep the smaller budget for larger layouts. R2579 and R2553 matched active masks on A, B, U and V. On C, D, Y and Z the first different admission involved the same requested record with a different allocator result at 31, 24, 17 and 23 active respectively. None was a sibling tie at 30. Initial openings varied by up to 532 bytes. The extra 74 low-occupancy updates in R2579 warrant repeat runs with matched allocator conditions. The moving route remains open.

#### Repeated removals without enough contiguous memory

In R2579 D, updates 2265–2271 removed seven pieces for record 18 while the largest aligned opening stayed at 91,068 bytes. At 2287 the player had moved farther west. Five more removals for record 17 left seven actors. At 2292 the opening reached 221,476 bytes and record 17 joined. The native admission requirement remains 96,000 bytes.

R2580–83 replayed the single-pool 48-record route in eight private EUR WA Azahar towns each. After a model refusal, compare only equally distant candidates that pass the existing safety checks. Prefer the first predicted fit. If none fits, score the aligned opening after merging adjacent holes in the [heap snapshot](../core/forecast.hpp). R2580 takes a strictly larger estimate of at least 48,000 bytes. R2581 accepts any strict improvement. R2583 uses R2580 only after four model-pressure removals since the last non-model-full pool decision. Idle updates do not reset that counter. These are diagnostic policies only.

| Run | Model removals | Longest streak | Minimum active | Updates below 16 | Full stops / 96 | Twelve ready / 96 | Missing matrix samples at 1 / 2 / 3 tiles | Longest completed wait |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| R2582 control | 1,300 | 20 | 7 | 680 | 78 | 95 | 2,993 / 4,201 / 17,797 | 587 |
| R2580 half threshold | 1,097 | 18 | 7 | 358 | 70 | 95 | 1,844 / 3,301 / 20,592 | 1,331 |
| R2581 any gain | 1,149 | 18 | 9 | 469 | 76 | 94 | 2,659 / 3,803 / 19,083 | 1,330 |
| R2583 delayed | 1,099 | 18 | 6 | 344 | 69 | 95 | 1,755 / 3,259 / 20,507 | 1,331 |

The [checker](../tools/check_slot_wait.py) counts consecutive model removals across changes of request in updates 1260–3539. R2582 used the same binary as R2581 with the selector disabled. It reproduced R2579 across 33,600 samples except word 12, repurposed for forecast counters. In seven towns the first difference between R2581 and R2582 was a changed removal. B matched throughout.

At R2581 Y update 4113, cushion 26 passed the pool check but entered the player queue. Z 914.881 was only 13.119 units from the tile edge at 928. The checker accepts this case only when the inactive cushion leaves the nearby mask alone, the actor mask stays unchanged, the player queue grows by one and the measured position violates the 15-unit clearance.

Keep the normal selection. All three alternatives reduced close gaps but increased three-tile gaps and more than doubled the longest completed wait. On Y, cushion 45 entered range at 1352 in all four runs. The control requested it at 1533. R2580 and R2583 first requested it at 2683 and R2581 at 2682. Every first request succeeded immediately. The delay was entirely in selection. Compare the ordering of equally distant pending pieces before changing allocation again. Compare actual screen coverage and hardware timing separately.

#### How long nearby pieces stay missing

Run `python tools/check_slot_wait.py local` on the private EUR WA traces. During updates 1260–3539, start a gap for each record within three tiles of the player without a matrix. End it on a matrix, leaving that radius or the end of the interval. Each record counts separately. The sum of gap lengths must match the four distance totals. This includes pieces that never received a pool request. The camera can affect selection. These measurements do not identify screen visibility.

On R2580 Y, cushions 37 and 45 at (48,27) and (48,29) stayed in range from 1351 and 1352 respectively. Their first three close passes each lasted 128 updates without a matrix. The selector repeatedly tried 37 before 45. At 1545, 1924 and 2313 the largest aligned openings were 94,380, 90,792 and 93,936 bytes. All were below 96,000. Record 45 succeeded as soon as requested at 2683, after 37 at 2682. A long selection wait alone does not imply that an earlier request would have succeeded.

R2584 tested a retry for a piece ahead at range three after two model refusals for the same candidate without a victim. Allow a floor victim at range six. R2586 also allowed range five. Both retained the normal clearance, occupied seat, held actor, music and support checks. Both matched R2579 on every decision, position and matrix sample. The structure opening in word 12 varied on B and C in R2586.

R2585 applied the six-tile retry to R2580. The first divergence on Y was at 1401 after requests for record 33 at 1377 and 1389. The loader removed 29. A and C first diverged at 2124 for the same request and removed 14. The other five copies matched. On Y, record 45 first joined at 1544. It still missed the whole third close pass. The longest completed wait across the eight towns fell to 619 updates. The [checker](../tools/check_slot_wait.py) compares the first divergence with the two prior requests.

R2587 limited the R2580 forecast to requests within range one. R2588 instead limited it to 16 or fewer live pieces. R2589 added the six-tile retry to R2588. R2590 and R2591 instead allowed retries down to five tiles. All used the same 48 records in eight isolated Azahar towns. A full stop counts 32 actors. The ready column requires 30 matrix updates for each of the first 12 records.

| Trial | Minimum active | Updates below 16 | Full stops | Ready / 96 | Longest close gap | Gaps over 60 | Samples beyond 60 |
|---|---:|---:|---:|---:|---:|---:|---:|
| R2579, R2584, R2586 | 7 | 680 | 78 | 95 | 182 | 13 | 1,090 |
| R2580 | 7 | 358 | 70 | 95 | 215 | 37 | 3,167 |
| R2585 | 7 | 335 | 72 | 95 | 200 | 29 | 2,488 |
| R2587 | 6 | 637 | 76 | 94 | 214 | 45 | 4,219 |
| R2588 | 6 | 370 | 74 | 96 | 183 | 22 | 1,658 |
| R2589 | 6 | 370 | 75 | 96 | 180 | 17 | 1,189 |

In R2579 V at 2868, all 11 remaining actors were within three tiles. The opening was 93,784 bytes. The loader kept its protection for nearby actors. Changing the rule at five or six tiles cannot free any of these actors.

R2588 and R2589 both recorded a maximum completed wait of 311 updates. R2589 reduced one-tile and two-tile missing samples to 2,045 and 3,398 from 2,993 and 4,201 in R2579. At three tiles the count rose from 17,797 to 18,489. The first changes from R2588 occurred on C at 2505 and V at 3074. Both removed record 14 for record 33. C still had nine gaps longer than 60 updates, involving records 27, 33 and 41 on three west approaches.

In R2590 seven traces matched R2589 byte for byte. On Y at 214 the visitor queue grew as cushion 26 left the nearby set. That queue handles villagers and loose snowballs. The compact trace cannot distinguish them. Record 26 joined at 2281. In R2591 six traces matched R2589, including Y. A drifted from (864,912) at 58 and U queued record 16 at 226 before admitting it at 1908. Both queued records registered a matrix one update after admission. Keep the two runs separate. Only compare the 13 identical traces directly. Recovery checks covered all 64 boots in R2584–91.

Keep the packaged loader unchanged. In R2589 D, updates 3047–3052 removed records 11, 7, 6, 1, 10 and 3 for record 17, leaving six active. At 3053 the opening reached 155,432 bytes and the request succeeded. Trace the allocation boundaries of these two table groups before relaxing protection any further. Physical frame delivery, visible coverage and simultaneous villagers remain open.

#### Two tables and the six removals on D

R2592 and R2593 reproduced all 4,200 R2589 D samples byte for byte on isolated EUR WA Azahar. The private probes recorded native model-heap free ranges immediately before and after each retirement. R2593 also took the next snapshot before admitting cushion 17. Each immediate snapshot still had the old free list. The following update showed the released ranges, with no intervening allocation in that heap.

| Update | Removed record | Bytes returned by next update | Largest aligned opening after release |
|---|---:|---:|---:|
| 3047 | 11 | 61,616 | 63,616 |
| 3048 | 7 | 46,384 | 81,384 |
| 3049 | 6 | 23,412 | 81,384 |
| 3050 | 1 | 14,800 | 81,384 |
| 3051 | 10 | 48,076 | 83,620 |
| 3052 | 3 | 14,828 | 155,432 |

Run `python tools/check_table_release.py local` with the [subset replay](../tools/check_table_release.py). The initial opening was 63,192 bytes. The main blocks for tables 1 and 3 touched each other. The blocks for 6 and 7 followed them. Table 1 requires 6 and 7 to leave first. Table 3 requires 10 and 11. Replay the 25 valid subsets against the initial free list, coalescing adjacent spans before subtracting the 16-byte header and aligning to 4 KiB. Even the best five removals gave only 83,620 bytes. All six were needed for the 96,000-byte check given these observed releases. This calculation assumes the same freed ranges and no other allocations. It does not rule out changing the original loading order.

The private Heap files contain 18 little-endian samples of 172 words each. For updates 3045–3053 use two samples per update, before and after retirement. Unused samples are zero. Words 0–5 contain the update, decision, eligible mask, heap base, native opening and hole count. Word 6 starts 32 pairs of absolute half-open free ranges. Word 70 starts 32 triples of one-based record and estimated block boundaries. Only observed free ranges are used to replay releases.

#### Loading an attachment before the next table

For equally ranked walking requests beyond six tiles, try a child of an earlier table before another floor piece. Keep the same order between siblings. R2594 used R2589's experimental selector and R2595 used the normal single pool. R2596 restricted R2594 to a last measured opening below three admission budgets. R2597 restricted R2595 to below two. The last opening is only a hint for ordering. Each actual admission still checks 96,000 bytes and all existing guards.

| Turn trial | Minimum | Updates below 16 | Full stops | Twelve ready / 96 | Gaps at 1 / 2 / 3 tiles |
|---|---:|---:|---:|---:|---|
| R2579 normal | 7 | 680 | 78 | 95 | 2,993 / 4,201 / 17,797 |
| R2589 experimental | 6 | 370 | 75 | 96 | 2,045 / 3,398 / 18,489 |
| R2594 experimental with tie change | 8 | 518 | 79 | 95 | 2,754 / 3,986 / 17,300 |
| R2595 normal with tie change | 8 | 588 | 75 | 90 | 2,247 / 5,020 / 20,484 |
| R2596 experimental below 288,000 | 8 | 467 | 79 | 95 | 2,541 / 3,771 / 16,871 |
| R2597 normal below 192,000 | 8 | 636 | 78 | 95 | 2,974 / 4,178 / 17,622 |

R2594 D loaded records 1, 6, 7, 3, 10 and 11 in that order from 1301 through 1315. It had 16 live pieces at 3052. R2594 C missed the first straight approach at 390 with X 1522.12. Later, the visitor queue grew for cushion 47 at 1929 and cushion 46 at 2685 and 3445. Treat this as a disturbed comparison. These deferrals occurred after pool success. The checker requires unchanged live records, removal of only the requested cushion from the nearby set and one new visitor queue entry.

The [slot checker](../tools/check_slot_wait.py) also compares ten alternating straight crossings per town. R2598 used the normal loader. R2599 tested the two-budget rule with an explicit Hardware32 single-pool guard. At offset 390 on all 80 crossings in each run the player reached the target and the live and 30-matrix sets matched the expected 32 east or 22 west. Compact masks cannot verify native table links or power. During updates 70–4199 both runs reached a minimum of eight. Updates below 16 rose from 303 to 329. Missing samples at one, two and three tiles rose from 1,274 / 2,761 / 13,956 to 1,296 / 2,853 / 14,257.

Keep the packaged order. The last opening alone cannot distinguish allocations that will join when a support leaves. Next compare where adjacent tables were allocated relative to free ranges on both routes. Keep the turn and straight results separate.

#### Waiting for a slot on turns

R2553 repeated the single-pool control and R2554 used the synchronized equal-distance forecast. The private Hardware32 probes buffered 4,200 field updates per town before writing. They retained the R2504 inputs, layout copies, building overrides and villager relocation. No deliberate snowball intervention. The private buffers triggered a plugin heap size warning. Neither buffer ships in the normal plugin.

Run `python tools/check_slot_wait.py local` with the [admission checker](../tools/check_slot_wait.py). Each row holds 16 little-endian words. Word 0 packs the field index, profile at bit 16 and direction at bit 28. Words 1–2 are player X and Z. Words 3–6 are the live and first-matrix masks, 7 is slot occupancy and 8–9 are the nearby mask. In word 10, bit 30 marks a pool decision, bits 8–15 give the zero-based record and the low byte reports status. Bit 28 marks a changed choice and bit 31 a pressure retirement. Words 11–13 give model and stage observations and flags. Words 14–15 hold the 30-matrix mask.

Track each record from the first sample where it is nearby and inactive. Restart the clock if it leaves that set. The first pool check divides the interval into selection and time after the first request. The latter includes any later reprioritization. A nearby piece may still be outside the screen, deferred or waiting for support. These intervals do not measure visible pop-in.

| Turn admissions, updates 1260–3539 | Control | Equal distance |
|---|---:|---:|
| Admissions | 1,628 | 1,490 |
| Selection, median / 95th percentile | 158 / 222 | 162 / 223 |
| After first request, median / 95th percentile | 0 / 45 | 0 / 43 |
| Combined, median / 95th percentile / maximum | 167 / 222 / 587 | 178 / 224 / 1,332 |
| Full registry / model refusals | 1,411 / 1,645 | 1,383 / 1,559 |
| Minimum live / updates below 16 | 7 / 606 | 10 / 152 |
| Turn stops with 32 active | 73 / 96 | 71 / 96 |

Intervals are grouped by admission time and can begin before the turn phase. Unfinished waits and those that left range are excluded from percentiles. Count all missing matrix samples separately, even for records never admitted. Each cell below counts record-updates at exactly the indicated player distance. Values are before first request / after first request / admitted without a matrix.

| Distance | Control | Equal distance |
|---|---:|---:|
| One tile | 1,590 / 898 / 225 | 678 / 420 / 169 |
| Two tiles | 2,918 / 792 / 187 | 1,808 / 727 / 188 |
| Three tiles | 13,767 / 4,908 / 733 | 11,752 / 6,399 / 717 |

Neither trial missed a piece on the player tile. Across the complete traces all 2,365 control and 2,215 forecast admissions registered their first matrix one update later. The alternative improved close coverage but held records 37 and 45 on Y in the nearby set for 1,332 updates before admission. The former had already been requested 1,153 updates earlier. Keep the existing policy while testing priority changes against both local gaps and long waits. The compact trace omits device link and power words, so the earlier device tests remain separate.

#### Long waits at three tiles

In R2554 Y the loader first requested cushion 37 at 1530. At 1533 the 4 KiB aligned opening was 93,740 bytes, below the 96,000-byte admission check. The registry had 27 pieces and no eligible victim. At 1912 and 2289 the same request again had no eligible victim. Cushion 45 waited for its first request until 2684. Both tiles were three columns away when the player stopped at column 45. The normal replacement rule protects pieces within six tiles for a request at that distance.

The [slot checker](../tools/check_slot_wait.py) also covers four private EUR WA tests. Keep the synchronized forecast, then consider a plain matching floor cushion six tiles away only after a model refusal at three tiles with no normal victim. Exclude attachments, parents, seated, held, music and unready actors. R2555 tried retirement only on a predicted opening. R2556 and R2557 reused the first matching idle cushion directly under the [existing transfer constraints](#reusing-an-idle-cushion). R2558 waited at least 300 field updates after the first qualifying refusal for that record before considering reuse. Its timer can span separate visits to the nearby set. It clears on normal admission or selection for a transfer. It is a private experiment, unsuitable for tracking ownership across layout changes.

| Turn trial | Transfers | Minimum live | Updates below 16 | Stops at 32 / 96 | Gaps at 1 / 2 / 3 tiles | Longest completed wait |
|---|---:|---:|---:|---:|---|---:|
| R2554 reference | 0 | 10 | 152 | 71 | 1,267 / 2,723 / 18,868 | 1,332 |
| R2555 predicted retirement | 0 | 9 | 341 | 76 | 2,009 / 3,424 / 18,330 | 1,332 |
| R2557 immediate reuse | 427 | 10 | 58 | 39 | 582 / 934 / 21,430 | 2,052 |
| R2558 delayed reuse | 3 | 9 | 289 | 73 | 1,885 / 3,252 / 18,500 | 949 |

R2556 V missed the first two straight endpoints and six rightward turn targets. At 553 the player reached (1072, 944), the centre of cushion 40. The last transfer before this was at 181 and involved different records. The trace lacks the action and seating owner. Preserve this failure separately from the complete R2557 repeat. See the [seating replay](#cushion-40-on-the-return-walk) for action and owner observations.

Bit 29 in the decision word marks reuse. The checker verifies unchanged occupied slots, outgoing and incoming record identities, item and saved properties, and the incoming matrix bit. Reused actors retain their matrix counts. This bit cannot confirm a new transform or seat safety. The three R2558 transfers all occurred on Y, at 1924, 2301 and 3061. Profiles without transfers also differed from R2554, so the aggregate gap changes cannot be attributed solely to reuse. Keep the packaged policy unchanged. None of these variants improved both close coverage and full stops without a regression elsewhere.

#### Cushion 40 on the return walk

R2559 and R2560 repeated the approach in eight isolated EUR WA profiles using the experimental immediate transfer and the normal single-pool policy respectively. As before, the diagnostic driver moved villagers out of the lane. It recorded player action, clip, heading, seat ownership and both loose snowball positions. Run `python tools/check_cushion_walk.py local` against the [private traces](../tools/check_cushion_walk.py). The columns follow the slot trace except word 8 packs action and clip, word 9 packs heading and one-based seat record, and words 11–12 and 14–15 hold ball X and Z.

Start west at (1600,912). In A–D put a loose ball at (1200,912), (1208,912), (1208,911) or (1208,910.85) at update 78. A and B stayed clear of the cushion. C and D veered toward the cushion row and requested a seat at 537. U, V, Y and Z instead replayed the original position at 390, X 932.74939 and Z 930.39020, then let the game handle walking. They requested the seat at 534. The original R2556 V trace did not record the obstruction that caused its initial drift.

All eight paired player traces matched over 4,200 updates for stick direction, XZ, heading, action, clip and seat owner. V and Z reproduced all 3,810 original R2556 V player positions from 390 onward. Both policies showed the following sequence in the six seating cases.

- Enter through action 121 and clip 171. The game held record 40 at (1072,944) with action 124 and clip 174 by update 810.
- West input led to action 125 at 945 and exit clip 175 at 947. Land at (1040,944) by 973 and clear ownership at 974.
- East input requested another sit at 1324. All twelve turn samples showed seated idle, including the six eastbound misses. The neighbouring cushion blocked the east exit. No transfer removed the occupied record.

The missed turn targets are consistent with normal seating. Keep this route separate from unobstructed streaming comparisons. The replay does not prove the original cause of displacement, general transfer safety or rendered pose parity.

#### Snowballs on the exit tile

In R2561 B–D a ball at the middle or north edge of the west landing produced action 127 and blocked clip 178. The player stayed centred. After clearance at 1010 and fresh input, exit began at 1021. In U and V the driver put a ball on the tile at 955, after stand-up had started. Both players landed normally and the game moved the ball west of the landing. In Y and Z a ball two tiles away allowed an ordinary exit. These are forced placements in private copies.

R2561–64 A stopped with unmapped memory accesses. R2562 repeated the original binary, R2563 used stock buildings and R2564 wrote every 20 samples. The last complete block ends at 879. The first ball moved spontaneously at 877, three updates before its scheduled forced relocation. The first bad read in R2564 was logged at 0x00614A68. R2561 and R2563 logged 0x006F7A60, also seen in the earlier C failures. This evidence does not establish whether relocation triggered the error. The earlier failures occurred before their scheduled interventions.

R2565 moved a resting ball earlier at 78. The approach pushed it clear and the first exit succeeded. R2566 and R2567 used the second and first ball separately after 60 unchanged samples at a tile centre. Both blocked the first attempt and permitted the retry. Preserve all four failures. Future probes should skip a moving ball, log its state and retain pre-error observations. The shipped plugin never moves snowballs.

#### Passive winter observations

R2568 and R2569 repeated the cushion approach without writing either snowball position. Both used 20-row trace blocks, repositioned the player at update 390 and kept the normal loading policy. R2568 moved villagers away from the lane. R2569 left them under native control. Word 13 packs the counts from 0x986F10, 0x9870A8, 0x986BE0 and 0x986D78 in successive bytes. The [cushion checker](../tools/check_cushion_walk.py) ignores transitions to or from an unidentified ball when counting motion.

All 16 runs completed without logged unmapped accesses or exceptions. All 67,200 sampled collision counts followed the matrix and retirement relationship above. The probes recorded 22 position changes with villagers moved and 352 with them free. Of the latter, 321 came from Z, where a ball lay directly on the westbound path. A in R2569 passed beside the cushion. The other 15 visits produced seat entry, a successful westward exit and a second sit. The contrast does not isolate villager behaviour because the ball locations varied. Keep R2561–64 A and the earlier C failures open. No forced relocation is required for ordinary play.

## Smaller secondary pool

Hardware32 only, with [extra model memory enabled](hardware.md#optional-extra-model-memory), a verified bank method, cap 32 and a 744 KiB primary pool. The default single pool is unchanged.

| Contiguous stage opening | Secondary heap |
|---|---:|
| Below 352 KiB | None |
| 352 to under 376 KiB | 216 KiB |
| 376 to under 392 KiB | 240 KiB |
| 392 to under 512 KiB | 256 KiB |
| 512 to under 552 KiB | 376 KiB |
| At least 552 KiB | 396 KiB |

For the three smaller fallbacks, wait for a settled request with less than 96,000 aligned model bytes available. When more than 32 records are in the retention area, start earlier at less than 128 KiB. Count retained records only between those thresholds and only before allocation. An invalidated view cannot trigger early allocation. All sizes require 128 KiB of reserve and 8 KiB for overhead before allocation. Check the actual remaining opening before accepting it. Remember the size until teardown. Use the [124,672-byte switching threshold for 240 KiB pools](#streaming-after-a-tv-programme-change) and the existing full-pool routing policy for other free banks except during [216 KiB recovery](#reuse-during-recovery). Never redirect a live bank. The 376 and 396 KiB policies retain their original thresholds.

### Tight stage at 32 active pieces

The optional 216 KiB fallback covers a stage opening from 360,448 through 385,023 bytes. It preserves the same 128 KiB reserve and 8 KiB allowance. Existing larger options still take precedence. The total model pool is 983,040 bytes when this fallback activates. Without the flag or verified allocator method the single-pool behavior is unchanged.

R2600–2602 used the European Welcome amiibo 1.5 Hardware32 driver on eight private Azahar towns with 48 saved pieces, 318 building model overrides and a temporary 176 KiB native stage allocation. The measured opening was 367,776 bytes before the extra pool. R2600 used the previous thresholds with the flag enabled. R2601 added the 216 KiB option. Both routes used the same scripted villager relocation. The comparison covers the 12 turns per town at updates 1260–3539.

| Measurement | R2600 | R2601 |
|---|---:|---:|
| Stops with 32 active | 79/96 | 96/96 |
| First 12 records at 30 matrix updates | 94/96 | 96/96 |
| Lowest active count on turns | 7 | 22 |
| Updates below 16 | 387 | 0 |
| Model refusals / resulting removals | 1,559 / 1,212 | 0 / 0 |
| Missing matrix samples at 1 / 2 / 3 tiles | 2,359 / 3,998 / 18,206 | 0 / 0 / 1,524 |

R2602 reached all 80 alternating straight stops with the expected exact masks, 32 east and 22 west. No model refusals occurred in R2601 or R2602. The [slot checker](../tools/check_slot_wait.py) checks the complete private traces. Word 13 adds the stage fixture bit at 16, native link and power error bits at 17 and 18, and secondary size in KiB at bits 22–30. The error bits check ready devices against their live supports and expected switch states. Matrix counts cannot prove screen visibility or delivered frame rate.

R2603 and R2604 did not open the save menu. The private input driver supplied a pad event but VapeCord reads Start directly. R2605 also supplied the simulated key to the private controller reader. That reader was restored after compilation. The test switched the tabletop device at record 4, picked up one cushion and used native Save and Continue. R2606 started fresh emulator processes from the eight saved towns without issuing new interactions. All 48 pre-save and Continue crossings and 24 cold crossings matched expected records, links and power. The picked-up cushion stayed in the pocket. Both layout copies, pending journal, native checksums and inventories passed. The smallest sampled stage opening on these crossings was 146,336 bytes. Run `python tools/check_continue_walk.py local --tight` for the save and restart checks.

The temporary allocation and test input are absent from packaged plugins. Physical 3DS testing is still needed. Keep the flag optional. The result does not change the single-pool dips on dense routes.

### Stage pressure after loading

The model heaps and stage have separate limits. A model retirement can make room for another model without increasing the largest aligned stage opening. The loader now checks the 96 KiB stage requirement before reporting a model shortage. A full registry still skips the normal pool scan, but checks the stage when a retained piece could otherwise be replaced. During a stage shortage it waits for the next poll. Models outside the retention area still unload normally. The three baseline slots keep their previous admission rule. Moving during a shortage can leave newly approached items temporarily absent.

Run `python tools/check_stage_pressure.py local` against the private EUR WA Hardware32 traces. The eight towns used 48 saved records and a temporary 180 KiB allocation, leaving 363,680 bytes before the optional 216 KiB fallback. R2607 and R2608 tried additional allocations while walking. The 20 KiB and 52 KiB requests in R2607 left at least 122,016 and 103,732 bytes respectively. Neither run crossed the 98,304-byte limit. R2608 B lacked room for the second test phase and D had an occupied footprint. Keep these controls separate from the forced shortage.

For R2609 and R2610, allocate 52 and 96 KiB from update 2400 through 3159. The largest opening fell to 89,248 bytes on A and V. Word 13 adds the second temporary allocation at bit 15 and the first at bit 19. The compact trace still records actor masks, actual stage opening, link and power errors, and replacement decisions.

| Same two towns, 760 updates each | R2609 before | R2610 after |
|---|---:|---:|
| Lowest live count | 2 | 32 |
| Pressure removals per town | 38 | 0 |
| Missing matrix samples within three tiles, A | 11,686 | 3,974 |
| Missing matrix samples within three tiles, V | 11,132 | 4,082 |

One full-registry retirement followed by 37 low-stage retirements in each control repeatedly emptied the registry. R2610 kept exactly the same live records during the shortage in all eight towns. Swaps resumed after release. At updates 3340 and 3530 all eight held 32 pieces with the first 12 at 30 matrices. R2611 applied the shortage during a longer walk at 400–809, starting with 22 or 32 active. No pressure removal occurred. Normal distance unloading left 16 or six active respectively. The next successful request came seven or eleven updates after release.

R2612 reproduced R2579 single-pool behavior byte for byte in all eight 4,200-sample traces. R2613 reused word 12 for the elapsed stage guard ticks and matched the other words. Across 583 nonzero samples the median was 0.00512 ms, the 95th percentile 0.02858 ms and the maximum 0.02864 ms at 268,123.48 ticks per millisecond. These measurements exclude the ordinary selection scan. Azahar timings do not establish physical CPU cost.

R2614 forced the shortage at updates 400–634 before and after a native Save and Continue. The driver switched a tabletop item and picked up a cushion before saving. R2615 started separate emulator processes from those files with the 180 KiB fixture alone. All 48 pre-save and Continue crossing targets and all 24 cold targets matched. Run `python tools/check_continue_walk.py local --tight`. For R2614 the stage minimum column excludes the forced shortage, which is checked separately. D and Z still experienced 32 model refusals and 29 resulting removals after stage memory recovered. No cold crossing had a model refusal. Check both kinds of pressure separately.

### Pool selection after a stage shortage

Compare the private R2614 Save and Continue route with `python tools/check_continue_walk.py local --routing`. Each trial starts with 48 saved records. A 180 KiB temporary stage allocation permits the 216 KiB fallback. Apply the extra stage shortage at 400–634 on both visits. Switch record 4 and pick up a cushion before saving. Count model refusals over the first 1,260 updates of each visit. One request can generate several refusals. A refusal removes an actor only if the outgoing and incoming pieces pass the normal checks.

At 1009 after Continue in R2614 D, the largest aligned openings were 89,888 and 89,008 bytes. At 996 in Z they were 68,804 and 89,008. Neither pool met the 96,000-byte minimum. The stage had already recovered to 142,240 bytes in both towns. Switching after this point cannot admit the request.

| Trial on D and Z | D before / after Continue | Z before / after Continue | Model removals |
|---|---:|---:|---:|
| R2614 existing 144 KiB switch | 6 / 17 | 0 / 9 | 29 |
| R2616 favor the side above 128 KiB even over reuse | 19 / 26 | 0 / 13 | 51 |
| R2617 create below 144 KiB in a crowded view | 6 / 27 | 0 / 0 | 28 |
| R2618 switch at 112 KiB | 0 / 12 | 0 / 0 | 11 |
| R2620 switch at 120 KiB | 0 / 17 | 0 / 13 | 29 |

R2619 tried 104 KiB. D queued record 18 at update 126 on both visits. The record never reached 30 matrices during either set of three crossings. Keep that failed comparison separate. Z had ten refusals after Continue. R2621 repeated the 112 KiB candidate across all eight towns. All 48 crossing stops matched the expected ready sets, table links and power. D reproduced its twelve refusals. V added five after Continue. Across all towns, model removals fell from 29 to 16.

R2622 used a 144 KiB switch while the secondary opening was at least three quarters of its capacity and 112 KiB below that. D had 26 refusals. B missed two west approaches and V queued record 39 in both visits. Those two trials cannot establish comparable full-route results.

R2623 preserved a small secondary opening when the primary had at least 144 KiB and the secondary fell below 112 KiB. V and Z had no refusals and D had twelve. The private selector read the released bank twice. Without a new vacancy, the second check inherited the earlier 144 KiB choice. R2624 used just the 112 KiB switch without that behavior. It regressed to 52 refusals across all towns. R2625 restored the distinction using one bitmap scan but U and Y each had five refusals during a batch. D came up short on the first west approach.

R2626 limited the extra protection to the final slot. D had twelve refusals and eleven removals after Continue. No other town recorded a refusal. B missed the first west endpoint. Its X and Z diverged from the control at update 147, before its first different pool choice at 158. The trace cannot identify the cause. R2627 cold-started all eight saves. All 24 crossing checks passed, including power, table links, the pocket transfer and the remaining 47 saved pieces. No cold model refusal was observed.

R2628 repeated all eight R2626 profiles. The X and Z samples matched the original R2614 positions on all 20,160 crossing updates. All 48 stops passed. Refusals fell from 32 to 12 and model removals from 29 to 11. All remaining refusals came after Continue on D. This result alone did not justify changing normal walking behavior.

The [slot checker](../tools/check_slot_wait.py) also covers separate routes under 176 KiB pressure. R2629 Y queued record 34 and R2631 Z queued record 25. Keep those approaches outside the clean turn totals. R2630 matched all 80 straight stops but Z had 17 model refusals and 14 resulting removals between stops. The prior R2602 control had none. R2632 enabled the alternative only after a stage shortage. That raised the D pre-save refusal count from six to 15. It left twelve D and nine Z refusals after Continue.

#### Reuse during recovery

R2633 tested only the final slot after a stage refusal in D, V and Z. R2634 implemented the rule in the shared allocator. A stage refusal during restoration marks the current secondary pool as recovering. Teardown clears the marker. Only the 216 KiB fallback changes behavior. With 31 occupied slots and no pending actor, a newly released primary bank can reuse its pool when the primary opening is at least 112 KiB and below 144 KiB and the other opening is at least 144 KiB. With no released bank, keep the ordinary selection. The change adds no heap walk, moves no live model and retains the 96,000-byte admission check.

See the [per-town control and recovery metrics](routing-recovery.csv). All 20,160 crossing positions matched R2614. All 48 stops matched. On D after Continue the loader reused the primary at update 978 with 118,560 aligned bytes. Model refusals fell from 17 to 12 and removals from 15 to 11. The minimum active count during that visit rose from 16 to 20. Missing matrix samples at one and two tiles fell from 34 and 243 to 27 and 228. At three tiles they rose from 456 to 470. The other 15 visits retained their occupancy masks. Across the complete route there were 27 model refusals and 25 removals, down from 32 and 29. D before saving and Z after Continue still need work.

R2635 cold-started all eight R2634 saves. All 24 stops matched but B lost 20,480 bytes of stage opening at update 1216 with no request recorded. Its opening fell from 142,496 to 122,016 bytes. This failed the sustained 128 KiB margin check while staying above the 96 KiB admission minimum. R2637 repeated B from the same saved files and retained 142,496 bytes. Keep the original margin failure separate from the successful repeat.

In R2636 A, record 43 entered the visitor queue and was missing at five west stops. In B the stage opening fell from 146,592 to 126,112 bytes at 1455. The decision was a registry refusal. Neither profile produced a model refusal. The [slot checker](../tools/check_slot_wait.py) reports them separately. These traces did not record the allocator. See the [programme change reproduction](#tv-programme-changes-in-a-tight-stage). R2638 repeated the straight walk and matched all 80 stops, with no model refusals or gaps through two tiles.

### TV programme changes in a tight stage

R2642–46 used eight private European Welcome amiibo 1.5 Azahar towns, 48 placements, the optional Hardware32 pool, 318 building overrides and a 176 KiB pressure allocation. R2642 staggered the emulated start from 06:27 by 30 seconds per town. R2643–46 targeted 06:27:30. These are clock settings, not measured in-game transition times. Run `python tools/check_tv_stage.py local` with the private traces. The diagnostic reader sampled the locked stage free list and newest allocations on opening changes and three updates later. None of that instrumentation ships.

In B at updates 1936 and 2006 in the two controls, the aligned opening fell from 146,592 to 126,112 bytes. The newest native heap was `NextTV` (name pointer 0x343600, size 20,480). The programme selector at 0x343390 in the European WA executable loads the stage parent and requests that size. A new block plus its 16-byte header occupied the start of the largest opening. Another block of the same size became free elsewhere. The number of allocations stayed at 172. This is fragmentation during a programme change. No furniture requested space on either update. The older R2389 and R2635–36 logs cannot independently prove ownership.

| Run | Secondary model pool | B after change, bytes | Model refusals | Matched stops |
|---|---|---:|---:|---:|
| 2642 | 216 KiB | 126,112 | 0 | 80/80 |
| 2643 | 216 KiB | 126,112 | 0 | 75/80 |
| 2644 | 204 KiB everywhere | 138,400 | 119 | 80/80 |
| 2645 | 208 KiB everywhere | 134,304 | 28 | 75/80 |
| 2646 | 204 KiB for saved powered TVs in tight stages | 138,400 | 0 | 80/80 |

A had a visitor queued at its five missed stops in R2643. D missed five stops in R2645. A repeated refusal can concern the same model. Comparing only stops would hide the R2644 regressions in D, U and Y.

R2646 checked saved power at allocation time for openings below 372 KiB. It reduced 216 KiB to 204 KiB if any saved piece had power 2 and native family 41. [Late activation](#turning-on-a-tv-after-allocation) supersedes that rule. B and C met the condition. V and Y had TVs saved off. No per-frame scan, changes to TV playback, or resizing of a live pool. R2646 matched R2642 on movement, occupancy, matrices, requests and readiness across 33,600 updates. Missing matrices within three tiles still occur on the walk.

R2647 cold-started the R2634 saves with 180 KiB of pressure. B went from 154,784 to 134,304 bytes at update 1086. All 24 stops matched and each town showed all 47 remaining records over the crossings. Inventory, layout and device checks passed with no model refusals or missing matrices within two tiles after update 70 through the third crossing. These results do not guarantee 128 KiB for every opening. Test lower margins, TV activation after creation, heavier mixtures with powered TVs, occupied seats and physical hardware separately.

### Turning on a TV after allocation

The optional 32-piece pool now checks for any saved TV (family 41), including a set that starts off. Only check at creation when the selected size is 216 KiB and the stage opening is below 372 KiB. Keep 208 KiB if the measured opening covers that pool, 128 KiB of reserve, 20 KiB for the next programme and two 16-byte block headers. Otherwise use 204 KiB. Keep the normal check after allocation. These are estimates because a fragmented stage can have several free blocks. No live models move between heaps.

The two private towns had a tabletop 2F28 on opposite rotations. After the first crossing the driver positioned the player one tile south of the TV and pressed A at 780 and 2310. Both the native state and the layout power changed at 785 and 2315. All 32 slots stayed occupied over playback. The driver returned the player to the walking lane at 2510. The checker verifies the first stop and four further stops after returning. It does not measure the transition from walking into the viewing position or the recorded audio.

| Trial | Temporary pressure | Pool | Smallest opening V / Y after setup | Model refusals V / Y |
|---|---:|---:|---:|---:|
| 2648, saved power only | 176 KiB | 216 KiB | 126112 / 126112 | 0 / 2 |
| 2649, forced | 176 KiB | 208 KiB | 134304 / 154784 | 0 / 0 |
| 2650, forced | 176 KiB | 204 KiB | 138400 / 138400 | 0 / 3 |
| 2651, include switched-off TVs | 176 KiB | 208 KiB | 134304 / 134304 | 0 / 0 |
| 2652, include switched-off TVs | 180 KiB | 204 KiB | 134304 / 134304 | 0 / 3 |
| 2654, switch at 136 KiB | 180 KiB | 204 KiB | 134304 / 134304 | 0 / 0 |

R2649 Y saw no opening change. R2651 and R2654 captured the NextTV relocation in both towns. R2652 Y had three model refusals after playback. In R2654 the 204 KiB pool used the existing 136 KiB switching threshold instead of 144 KiB. This removed the refusals but missing matrix samples within three tiles on Y increased from 172 to 176. V stayed at 100. The 208 KiB pool keeps 144 KiB.

R2653 repeated the uninterrupted straight walk with 208 KiB in B, C, V and Y, 216 KiB elsewhere. All 80 stops and 33,600 movement, occupancy, matrix, admission and readiness samples matched R2642. R2655 cold-started all eight R2634 saves with 180 KiB of pressure. The four TV towns used 204 KiB, the others 216 KiB. All 24 stops matched, with no missing matrices through two tiles after update 70 on the three crossings. Neither run had a model refusal. Run `python tools/check_tv_stage.py local` to verify the private traces. See [first TV placement](#first-tv-placement-from-pockets) for towns with no saved TVs.

### When the camera trails the player

The four extra samples in R2654 Y were a net difference. At update 3603 cushion 45 had its matrix four updates earlier than in R2652. At 3613 cushions 38 and 46 were three and five updates later. The player was walking east and all three differences occurred at a distance of three tiles. These samples measure the first model matrix. They cannot establish screen visibility or the timing of a player's next interaction.

At 32 occupied slots with a 204 or 208 KiB TV pool, the camera can make an anchor six tiles behind the player appear only five away. On a straight walk allow that replacement if the incoming anchor is four tiles ahead and its player or camera range is four. This preserves a two-tile advantage from the player's perspective. Keep the existing clearance, seat, grip, support, audio and stage checks. The rule does not change the camera or player coordinates.

Run `python tools/check_tv_walk.py local` against the private EUR WA Azahar recordings. B, C, V and Y contain saved TVs. The table counts missing matrix samples at exactly three tiles, one per record per update. No matched comparison increased removals or produced model refusals.

| Test | Control | Candidate | Before | After |
|---|---|---|---:|---:|
| Switch on two TVs, 204 KiB | R2654 | R2656 | 236 | 85 |
| Same route, 208 KiB | R2651 | R2657 | 236 | 85 |
| Straight walk, four towns | R2653 | R2658 | 695 | 152 |
| Twelve turns per town, 208 KiB | R2659 | R2660 | 762 | 26 |
| Twelve turns per town, 204 KiB | R2661 | R2662 | 762 | 26 |
| Three cold crossings, four TV towns | R2655 | R2663 | 299 | 128 |

The late TV driver jumps to the set at 620. Y's two-tile samples during this artificial transition fell from 40 to 16. Outside the 620–779 setup interval, both towns had zero gaps through two tiles. The three cushions from the earlier comparison had matrices at all disputed updates. The 40 straight stops matched. All 96 turn targets held 32 actors and all twelve table and device records were ready. Farther pieces can change. At the first turn in B and V the candidate released cushions 23 and 28 behind the player earlier. Cold starts checked all eight towns and matched all 24 stops, with unchanged positions on the three crossings and no gaps through two tiles after update 70.

During rapid reversals following the twelve turns, R2661 B and R2662 B differed from 3561 through 4199, at most 1.16504 world units on one axis. Inputs, live records, matrices and ready masks matched in the rapid interval. R2665–66 repeated B and matched positions throughout, with the control taking the path previously seen in R2662. The cause remains open. Do not infer identical collision behavior from matching counts. Verify physical frame pacing, seating and mixed villager traffic before expanding the rule.

### Rapid turns at cushion corners

Run `python tools/check_cushion_turn.py local` on private EUR WA Hardware32 recordings. Towns B and V have cushions 17 and 18 at tiles (37,27) and (39,27). Their centres are (1200,880) and (1264,880). Measure horizontal distance from the player centre to the nearest point in each 32-unit square, with a 0.0001-unit tolerance. This checks the observed clearance for these cushions only.

R2667 kept both cushions. At update 3554 R2668 retired only actor 17 and R2669 retired only actor 18, marking that record dormant in memory. Each run reversed the stick every 14 updates from 3540 through 4099. All six copies passed the layout, inventory and recovery checks. The private driver still moved villagers out of the lane. During updates 3530–3629 it recorded both snowballs outside the test rectangle (1100 < X < 1350, 800 < Z < 1020) and no tracked villagers inside after relocation. Yaw, player action and clip matched the intact control. Previous player coordinates matched the preceding sample in every case.

| Omitted cushion | First different player position in both towns | Control clearance | Clearance without actor |
|---|---:|---:|---:|
| 17 | 3560 | 15.00004 | 14.73988 |
| 18 | 3584 | 15.00000 | 14.23654 |

Removing the other cushion did not change the first contact at 3560. In R2661, R2662, R2665 and R2666 B the player centre followed the same radius of 15 around (1216,896) for updates 3560–3567. The angle along the arc varied at 3561. Neither path entered the 15-unit clearance around either live cushion over the 560 reversal updates. This rules out clipping those two corners in the recorded samples. It does not identify why the original run advanced farther along the arc or establish indoor equivalence. Do not correct the player position from the plugin on this evidence.

### First TV placement from pockets

If the primary remains at 744 KiB, check the resident's sixteen pockets at the tight 32-slot allocation decision if the layout contains no TV. A carried TV selects the 204 KiB pool and a 128 KiB switching threshold for that pool's lifetime. The check skips non-furniture IDs. A saved TV still takes precedence. The choice is fixed until teardown, even after pickup. No extra scan runs during ordinary walking. The [later allocation policy](#tv-acquired-after-pool-creation) also covers a first TV obtained after allocation when the structure heap permits an extra page.

Run `python tools/check_tv_pockets.py local` with private EUR WA Azahar traces. The four towns A, D, U and Z each began with 48 saved placements. The driver inserted a desktop TV into empty slot 12 in memory at update zero. It opened pockets at 550, tapped that slot at 600 and pressed A at 655. Display moved the TV to dresser slot 159 at 673, at tile (31,28). Actor state reached 2 at 720. Two short taps from contact switched it on at 875 and off at 2605. The native programme heap moved during playback. Pickup at 2791 returned the only pocket copy to slot 1 in A and U or 2 in D and Z. The driver checked runtime ownership and the on-disk control save separately. This was an unsaved placement and pickup cycle.

| Run | Pressure and model pool in KiB | Smallest opening after setup in bytes | Model refusals after pickup |
|---|---|---:|---|
| 2672 control | 176 / 216 | 126112 | 0 |
| 2673 saved-TV policy applied to pockets | 176 / 208 | 134304 | 21 in Z |
| 2674 same policy | 180 / 204 | 134304 | 21 in Z |
| 2675 switch at 128 KiB, D and Z only | 180 / 204 | 134304 | 0 |
| 2676 switch at 128 KiB | 176 / 208 | 134304 | 20 in D |
| 2677 disable earlier camera swaps | 176 / 208 | 134304 | 21 in Z |
| 2678 carried-TV policy | 180 / 204 | 134304 | 0 |
| 2679 carried-TV policy | 176 / 204 | 138400 | 0 |

All 24 post-pickup stops in R2678–79 matched. On each four-town route the walk from update 3010 had 12 missing matrix samples at three tiles and none closer. R2670 tried a blocked placement. R2671 kept the TV at the full registry limit in A and U. In D and Z a four-update press one unit beyond normal contact started a reach but left the TV off. R2672 onward used contact distance, accounting for the game's collision correction. See [reach distance](reach.md#reach-distance).

R2680–81 left the TV in pockets for all 4,200 updates. R2680 matched all 40 stops. In R2681 A the visitor queue included record 43 at update 20. Five west stops lacked that cushion, leaving 35 of 40 matches. The queue also covers loose snowballs and cannot identify the blocker. No model refusal occurred. R2683 repeated A and matched all ten stops. Keep the original failure visible. Verify a TV acquired after allocation, longer save cycles and physical performance separately.

### TV acquired after pool creation

The private EUR WA driver in R2684–87 added one desktop TV to an empty pocket in memory at update 490, after the second pool opened. The earlier pocket test put it there at update zero. All other Display, power, pickup and return inputs used the same timing. This tests item availability and use without simulating a purchase, gift or storage transfer.

| Trial | Temporary pressure | Secondary pool | Opening after programme change | Model refusals |
|---|---:|---:|---:|---:|
| 2684 | 180 KiB | 216 KiB | 122,016 | 0 |
| 2685 | 176 KiB | 216 KiB | 126,112 | 0 |
| 2686 | 180 KiB | 204 KiB | 134,304 | 0 |
| 2687 | 176 KiB | 204 KiB | 138,400 | 0 |

Each set contains A, D, U and Z. All sixteen trials transferred the TV at 673, switched at 875 and 2605, captured the NextTV relocation during playback and returned it to the first free pocket at 2791. R2684 U queued table 0 and R2685 A queued cushion 28. Keep their endpoint differences separate. All 24 post-pickup stops in R2686–87 matched.

### Matched stage shortage with no TV

Run `python tools/check_tv_recovery.py local`. These private tests used the established R2634 route with a switch, pickup, Save and Continue, then another three crossings. For an equal shortage the diagnostic driver took 52 KiB after a 216 KiB pool or 64 KiB after a 204 KiB pool, plus the same 96 KiB request. The resulting aligned openings at 401 were 89,248 bytes and 88,992 after Continue. Do not compare the model refusal counts without matching the shortage. The checker verifies no forced retirement while the opening was below 96 KiB. R2688–89 never entered the save scene because the test Start press did not reach VapeCord's controller check. They are excluded. R2690 onward used a private input adapter and verified the save-room transition, the dresser and pocket changes, and the restored records.

| Trial | Change | D refusals before / after Continue | Z before / after |
|---|---|---:|---:|
| 2690 | 744 KiB primary, 216 KiB secondary | 6 / 12 | 0 / 9 |
| 2691 | 204 KiB secondary with 128 KiB switch | 8 / 31 | 0 / 14 |
| 2692 | 136 KiB switch | 8 / 31 | 20 / 9 |
| 2693 | Prefer the larger opening across a 96,000 + 28 KiB boundary at slot 32 | 22 / 20 | 0 / 14 |
| 2694 | 748 KiB primary with 128 KiB switch | 1 / 11 | 0 / 14 |
| 2695 | Request 752 KiB primary, Z retained 744 KiB | 15 / 11 | 0 / 14 |
| 2696 | 128 KiB switch only if opening the pool at 31 occupied slots | 1 / 17 | 0 / 9 |
| 2697 | Also use 128 KiB below 120 KiB on each selection | 1 / 11 | 0 / 14 |
| 2698 | Decide once at creation using vacancy and primary opening | 1 / 11 | 0 / 9 |
| 2702 | Open the pool one page earlier in crowded views | 1 / 25 | 0 / 9 |

R2693 D diverged from the control trajectory at 1027 after Continue, peaking at 3.4843 world units. Other matched trials compare the two complete 1,260-update crossing paths. R2699–2701 tested R2698 through actual TV Display. They retained the programme margin and matched the stops but D had one early model refusal at 147, before the TV was displayed. Run `python tools/check_tv_pockets.py local` to check these separately.

R2703 limited the earlier request to 31 occupied slots. It removed the pre-placement refusal but left D with 8 refusals before saving and 11 after Continue. Z had 9 after Continue. R2704 added the final-slot recovery rule below. Failures fell to 0 before saving and 20 after Continue across four towns (11 in D and 9 in Z). Corresponding model removals fell from 25 to 19 over the two visits compared with R2690. These are failed requests, not lost items.

The integrated R2705 matched those counts in A, D and Z. U queued table 0 and neither child 4 nor 5 could restore on either visit. The scripted tap missed, leaving record 4 at its original power. Both layouts, the recovery journal and the inventory matched the unswitched pickup case. Keep this fixture out of the matched comparisons. R2711 repeated U with the table accessible. All six stops passed with no model refusals and the switched state persisted.

#### Allocation rule

For the optional Hardware32 pool at 32 slots, a layout without a saved TV can borrow one extra page for the primary model heap when the structure opening is at least 1,163,264 bytes. Keep at least 384 KiB after allocation. If that 748 KiB primary qualifies for the 216 KiB fallback and stage space is below 372 KiB, select 204 KiB to leave room for a later programme change. The original policies still apply to smaller primary heaps. The 128 KiB target is a planning margin. Admission still requires 96 KiB of stage space and 96,000 model bytes. Do not move a live heap.

- When only one slot remains in a crowded view, count the extra page in the early allocation trigger (132 KiB instead of 128 KiB).
- Set the switch point once when creating the 204 KiB pool. Use 128 KiB when the primary opening is below 128 KiB and either 31 slots are occupied or fewer than 124,672 bytes are available. Otherwise use 136 KiB.
- After a stage refusal and with just the final slot free, prefer either heap offering at least 124,672 bytes when the other opening is between 96,000 and 114,687 bytes. This leaves room for a 28 KiB allocation above the model minimum. Never switch with a pending actor.

R2706 and R2707 repeated the first TV test after integration with 180 and 176 KiB of temporary pressure. The minimum stage opening after setup was 134,304 and 138,400 bytes respectively. There were no model refusals. R2708 repeated with the TV present from the start at 180 KiB of pressure. Across the twelve integrated trials all 36 post-pickup stops matched. These tests simulated the TV appearing in pockets and did not save the displayed TV.

#### Preserving the smaller opening after Continue

R2712 sampled both model heaps. On Z after Save and Continue, record 15 used 28 KiB at update 667, reducing the secondary opening from 105,392 to 76,720 bytes while the primary had 138,436 available. At update 996 neither heap could admit record 17. Routing the earlier request to the primary preserved room for another actor. Applying this preference before a shortage and up to 124,672 bytes increased D refusals from 11 to 14 in R2713.

R2717 restricts the change to recovery and the smaller range above. It reuses existing measurements. Across four EUR WA Azahar layouts with 48 pieces and 180 KiB temporary pressure, all 24 stops matched and inventory and journal checks passed. Before saving there were no model refusals. After Continue, Z fell from nine refusals and eight removals to zero of each. D retained 11 of each. A and U had none. Passing a stop does not rule out gaps while walking.

Run `python tools/check_tv_recovery.py local` against private captures. R2712 through R2716 recorded secondary space instead of structure space. R2717 includes the structure reserve check. Exclude two disturbed routes from comparisons. R2714 Z moved before allocation and R2716 D picked up adjacent cushion 33 while 32 was waiting. The checker verifies their saved outcomes separately.

Experimental R2718 also preferred the primary before the shortage when replacing a different item with the last slot free, the primary had at least 124,672 bytes and the secondary had 96,000 to 124,671. Same-item swaps kept normal routing. All 12 D and Z stops passed with no model refusals or pressure removals. This probe sampled secondary space instead of structure space. Before adopting it, bind the outgoing item to its replacement across cancelled or delayed requests and repeat all four layouts with structure checks.

#### Different-item replacements at the active limit

R2719 keeps the R2718 preference only for the next restore attempt. When a validated replacement at 32 active actors would change the item, remember the incoming record number and full item word. Consume that pair at the start of the next poll, even if the poll exits early. A different candidate, a changed item, a pending actor or a delayed retry follows ordinary routing. Finalizing the pool clears the pair. This costs eight bytes per Hardware32 manager and uses the existing heap measurements. No additional actor, model copy or change to the save format is needed.

On private EUR WA Azahar copies A, D, U and Z, all 10,080 sampled positions matched R2614. All 24 stops passed, with the expected layout copies, journal and inventories after the switch, pickup and Save and Continue. The 384 KiB structure reserve held. There were no model refusals or pressure removals across the eight crossings of the shortage. D after Continue previously had 11 of each. Missing model samples at two and three tiles there fell from 221 and 403 to 217 and 391. No other visit lost coverage at distances zero through three.

The deliberate shortage still prevents some loads. At update 635 the extra allocation was released. On all eight visits every piece within one tile had a model matrix from update 648, and within two tiles from 661 through 1259. Before the shortage there were no gaps within two tiles from update 70. In D and Z on both visits, cushion 28 at (39,31) encountered a full registry at 983, entered the active set at 984 at distance three and produced its first matrix at 985. This one-update gap follows successful admission. The checker enforces the near-player deadlines. A matrix is evidence of model setup, not a measurement of screen presentation or hardware frame time.

#### Approaching a crowded row

The last request in a row of four pieces can take eight updates to reach the active set at full capacity. Each replacement first retires an actor, then admits a new one. The model can need one more update to produce a matrix. At walking speed the player may already have moved to the next tile.

On Hardware32 with the 204 KiB late TV reserve, count ties for the best eligible rank in the existing candidate pass. Only when at least four tie, the registry is full and movement is straight, allow the next piece five tiles ahead to displace one at least six tiles behind at camera-adjusted range five or six. Recheck each poll. Ordinary four-tile, stage, held-item, occupied-seat and active-music checks still apply. No extra layout pass or additional transitions per update.

R2720 tried the fifth row without the tie requirement. All straight stops passed. R2722 exposed the cost of that approach after reversing direction. A and U each removed 26 pieces during rapid reversals, D and Z each missed one full-capacity stop, and Z recorded 20 model refusals. Its positions diverged from the control. Reject that version.

R2721 and R2723 used the same initial shortage followed by twelve alternating targets per town, rapid reversals every 14 updates, then rest. All 17,200 sampled positions matched across A, D, U and Z. All 48 targets held 32 actors with all twelve table and device records ready. The comparison checks the inventories and recovery files. Run `python tools/check_tv_recovery.py local` with the private recordings.

| EUR WA Azahar turn interval | R2721 control | R2723 with tie requirement |
|---|---:|---:|
| Missing matrix samples through two tiles | 0 | 0 |
| At three tiles | 24 | 0 |
| At four tiles | 3,104 | 2,462 |
| Actor removals in twelve turns per town | 676 | 676 |
| Model refusals | 0 | 0 |
| Removals during rapid reversals or rest | 0 | 0 |

R2724 repeated the R2719 Save and Continue test with the restricted rule. Cushion 28 produced its first matrix at 983 instead of 985 on both visits to D and Z. All 24 stops and 10,080 player positions matched. There were no model refusals or additional removals. Across the eight walks there were 11 fewer missing matrix samples at three tiles, 221 fewer at four and 118 fewer at five. The forced shortage still delayed nearby models. These are emulator update counts, not physical 3DS frame measurements.

#### Looking beyond the fifth row

All 2,462 missing four-tile samples in the R2723 turn interval were ahead of the player. R2725 allowed three tied requests instead of four. R2726 kept four and also started early when another row lay farther ahead. R2727 integrated the second approach into the existing selection pass. Only consider eligible requests, excluding active, deferred and dormant records and children waiting for their support. Measure a child's position at its support. The extra check runs at full capacity with the late TV reserve. A short final row with no further requests keeps the original schedule to avoid unnecessary swaps at a reversal.

| EUR WA Azahar, four towns | Missing four-tile samples on turns |
|---|---:|
| Four tied requests, R2723 | 2,462 |
| Three tied requests, R2725 | 1,944 |
| Separate scan beyond the fifth row, R2726 | 1,348 |
| Integrated selection, R2727 | 1,348 |

R2727 matched all 17,200 R2723 positions and all 48 turn targets with 32 actors and the twelve table and device records ready. Across turns the missing samples at five tiles ahead fell from 10,802 to 9,900. Behind the player they stayed at 728. There were still 676 removals on turns, none during rapid reversals or rest, no model refusals and no gaps through three tiles on turns. These counts measure model matrices per update. They do not measure rendered frames.

R2728 repeated Save and Continue against R2724. All 24 stops and 10,080 positions matched with 369 fewer missing samples at four tiles and 249 fewer at five. Gaps through three tiles during the forced shortage and recovery were unchanged. The checker also compares the inventories, both layout files and the journal. Run `python tools/check_tv_recovery.py local` with private traces.

#### Short final rows with a trailing camera

For the last fifth row, if fewer than four requests tie and no eligible piece is queued beyond it, retain a two-tile advantage measured from the player. A piece at least seven tiles behind may look six tiles away to a trailing camera. Accept that one-tile camera difference at full capacity with the late TV reserve on a straight approach. Keep the usual handling of clustered rows, turns, occupied pieces and stage limits.

R2729 tested releasing a piece five tiles behind after crossing the tile centre. It reduced four-tile gaps from 1,348 to 1,052 but added 192 five-tile gaps behind the player. Reject that tradeoff. R2730 used the seven-tile rule. On A the player's path diverged at 188 before the recorded active set changed at 192. During rapid reversals the player crossed X 1472 for a single update every 28 updates and two pieces were removed. The cause of the path change is unknown. Check the inventory, journal and route separately and exclude A from the matched comparison.

R2731 repeated the seven-tile rule across all four towns. All 17,200 player positions matched R2727. All 48 turn targets held 32 actors with the twelve table and device records ready. Four-tile gaps fell from 1,348 to 1,156. Five-tile gaps ahead fell from 9,900 to 9,708 and stayed at 728 behind. Turn removals stayed at 676, with zero model refusals and no removals during rapid reversals or rest. There were no gaps through three tiles on the turn legs.

R2732 repeated Save and Continue. All 24 stops matched R2728 across 10,080 sampled positions. Four-tile gaps fell by 44 and five-tile gaps by 52 across the eight walks. A and U had identical coverage. D and Z improved without extra removals. Gaps nearer the player during forced pressure were unchanged. The script checks the inventory, both layouts and the journal after the native save.

#### Standard pool without artificial pressure

R2710 carried the TV through ten crossings per town without any artificially reserved stage memory. With the standard optional Hardware32 pool flag and cap 32, the four towns with saved TVs used 744 KiB primaries and the other four used 748 KiB. All eight opened a 376 KiB secondary. All 80 stops matched with zero model refusals and no missing matrices within two tiles during updates 70–4199. This does not measure physical frame delivery or rule out visible loading farther away. The private input adapter used for Continue was removed before packaging.

#### Screen checks on the 376 KiB pool

The earlier row rules were limited to smaller pools. On the ordinary 376 KiB secondary with Hardware32 enabled and cap 32, a fan sometimes appeared after the camera had already exposed part of its base. Apply the same approach and end-row rules here. This changes which eligible actor can load next. It adds no model slots, extra layout pass or change to geometry, animation or lighting.

Use `python tools/check_screen_turns.py local --ffmpeg PATH_TO_FFMPEG` with NumPy and the private captures. Omitting the decoder checks only the traces. Each isolated EUR WA Azahar profile used its own 48-piece layout with the building replacements enabled, no temporary stage allocation and three crossings followed by twelve turn targets, rapid reversals and rest. R2733 was an incomplete software-renderer attempt. Use R2734 U, R2736 A/D/Z and R2737 B/C/V/Y as controls. R2734 Z stopped short on its first west approach and is excluded. Compare against R2735 U/Z, R2738 A/D and R2739 B/C/V/Y.

All 34,400 sampled positions matched. The 96 turn targets held 32 active pieces with four tables and eight devices ready. Missing matrix samples during turns fell from 1,524 to zero at three tiles and from 9,676 to 2,312 at four. Neither version missed any matrices through two tiles or refused a model on these routes. Rapid reversals in A, C, U and Y still removed two pieces each. No removals continued at rest. The checker verifies the layout copies, journal and inventories after each run. These routes do not invoke Save and Continue.

For the pixel comparison, record muted OpenGL video at 400×480 using Azahar's video dump. The private driver draws the update number ORed with 0xA000 as sixteen black or white 10×10 cells, least significant bit first, starting at (10,4) on the lower screen. Use the first video frame with each code. At left on the upper screen, count pixels in the fan base area (x 0–23, y 50–67) where green exceeds red by more than 40 and blue by more than 30. Inspect the same crop at the same player positions before and after the change.

On westbound approaches in A and U, record 12 received a matrix eight or nine updates earlier. In the control the green base appeared abruptly. At update 1345 in U the count jumped from zero to 217. With the change, counts over updates 1341–1346 were 0, 32, 76, 132, 210 and 274. This measures the fan entering the image. Other pieces, directions, weather and physical frame delivery still need separate checks. The marker and scripted input are absent from the packaged builds.

#### Eastbound cushion entry and rapid reversals

The same OpenGL recordings show two cream cushions (records 36 and 44) entering at the right edge. In the upper screen's final 24 columns, count pixels with red above 180 and red minus blue above 15, using rows 84–104 and 143–171 respectively. Compare the original first matrix update and the preceding four updates in each build. On the U approach at 1522 the upper band went from zero to 340 matching pixels in the control. The revised sequence was 219, 317, 397, 398 and 341. The lower cushion appeared two updates later in the control. Its count jumped from zero to 518 while the revised sequence reached 515 after passing through 57, 205 and 364.

Across 30 eastbound passes (eight each in A and U, seven each in D and Z), both cushions received matrices seven to ten updates earlier. Both bands showed gradual entry and converged within 20 pixels of the control at its first draw. The checker uses identical player positions and timing markers for each pair. These observations apply to these two rows and this camera angle.

The earlier endpoint checks sampled stops. The checker now also follows table groups continuously from update 70 through 4299. Whenever a table anchor is within four tiles, require a matrix and the 30-update readiness flag for the table and both children, shared parent links for the pair, distinct links across groups and the expected power byte for each device. In the eight matched towns 26,448 updates per build had at least one nearby table. All passed. These are actor checks, separate from the pixel tests above.

The rapid input interval ends at 4099 and the rest interval begins at 4150. Include the intervening 50 updates when tracking swaps. From 3540 through 4299 in A, C, U and Y, records 39 and 47 replaced 13 and 18 at 3572 and 3600. Each gained a matrix within two updates and kept it through the end. B, D, V and Z had no swaps. Both builds showed the same replacements.

R2740 delayed a full registry's immediate crossing poll by one update if the player had entered the next tile by less than a quarter of a world unit. On A and U the same swaps occurred at 4104 and 4106, during deceleration. The count of four-tile gaps during rapid input rose from three to 38 per town. Reject the delay. D and Z retained their zero swaps. The packaged loader still polls on crossing. Run the screen checker above to reproduce both comparisons.

#### Northbound visibility and blocked rows

R2741 transposed the corridor into a pond. U could not traverse the route, but the blocked pieces exposed a separate problem. At update 110 six identical dresser notices obscured the screen. After 240 updates seven were visible. A five-second cooldown in R2743 still showed two together because the HUD expires lines after 360 HUD updates. R2745 limits this automatic warning to once per outdoor visit, after the normal diagnostic write. It showed one line at 110, 240 and 360 and none at 500. The door pass keeps its previous suppression. Other actions and error messages are unchanged.

Run `python tools/check_vertical_walk.py local --ffmpeg PATH_TO_FFMPEG` on the private recordings. The warning test matches horizontal intensity differences against the bottom line at 110 in R2741 U. It checks seven possible lines at 13-pixel spacing. The indicator and input scripts are absent from the packaged plugin.

For the walking test, use isolated copies of the 48-record layouts with the two route acres set to zero, the north–south strip cleared and both save checksums and journal rebuilt. In R2742 two table footprints contained ground items after loading. R2744 sampled the ground during play. Move the four table groups one tile outward in the fixture, preserving the child coordinates relative to their support. R2746–47 are the resulting controls. On U one item still occupied (38,33) at runtime. Keep that as a blocked case, checking that table 0 and both children stay stored and that all reservations survive. Exclude U from the unobstructed counts.

The camera shows more ground to the north. At cap 32 with the 376 KiB secondary pool, on a straight northward approach use a point one tile north to rank pieces behind the player and decide which distant piece can leave. Keep the true player tile for admission, collision, candidate ordering ahead and tile crossing detection. The camera itself does not move. R2749–50 also shifted ranks ahead and increased three-tile waits on B, V and Z. R2751–52 shifted only the removal decision and immediately requested some retired pieces again. Both alternatives were rejected.

R2753, R2754 A and R2756 D used the revised rule. R2754 D queued record 21 behind a visitor and diverged at 646. Check that attempt separately. R2755 repeated the earlier cutoff-only binary by mistake and is excluded. Across the seven unobstructed layouts, all 70 endpoints and 29,400 positions matched the controls. There were 1,260 removals in both builds and no model refusals. The ten blocked-case endpoints also matched, with the same three records absent.

| Missing matrix samples across seven layouts | Control | Revised |
|---|---:|---:|
| Within two tiles | 0 | 0 |
| Three tiles | 152 | 152 |
| Four tiles north | 1,057 | 264 |
| Four tiles south | 1,229 | 1,229 |
| Five tiles north | 3,541 | 1,142 |
| Five tiles south | 4,143 | 6,871 |

At five tiles the loader trades southern coverage for northern coverage. On ten northbound approaches in A and D, cushion 22 gained its first matrix eight or nine updates earlier. The checker samples a 43×23 patch at (217,25) across the original appearance and measures the change in pixels with red above 180 and red minus blue above 15. It also checks the bottom 68 rows in matched frames when a five-tile southern piece has already retired. Among 232 such frames in A and 230 in D, the maximum counts of pixels changing by more than 60 in any channel were 44 and zero respectively, out of 27,200 pixels per frame. This comparison covers the recorded field of view. Larger models and different camera settings may still reveal a removal.

#### Tall furniture and tabletop visibility

In six vertical layouts (A, B, C, D, V and Y), replace four southern cushions with a classic clock (29FE), dresser (29E0), lit green lamp (2A28) and powered outdoor sign (2FAA). Keep all four tables and their eight devices. R2757–58 used the original ordering. R2759–60 used the northbound change. The fixture changes both private layout copies, the corresponding dresser slots, the resident checksum and the journal.

All 60 endpoints and 25,200 player positions matched. All 48 records produced matrices in each layout. The run held 1,080 removals in each build and had no model refusals. Four-tile gaps dropped from 1,805 to 1,061. There were four missing samples at three tiles in both runs and none closer. Five-tile gaps increased, as in the original vertical test. In 232 matched lower-edge frames in A and 230 in D the maximum counts of changed pixels above the earlier threshold were 30 and zero. Neither recording showed a large cut at the bottom edge when the taller models retired.

For a screen comparison with the table surfaces exposed, remove just the eight tabletop records from private copies without changing the dresser. Use R2761 D and R2762 A. R2761 A diverged at update 233 and is excluded. At the closest sample to world Z 1140 on each leg, all four supports must be ready, and only the populated runs may show their eight child records. Compare the 80 columns at each side of the top screen against the matched empty-table image. Mark pixels differing by more than 65 in any channel. Across 40 crops, the intersection of the two populated masks divided by the larger mask was at least 88.5% in A and 93.9% in D. This compares groups on screen. Camera framing can hide an individual device and moving parts can change between recordings.

Run `python tools/check_tall_walk.py local --ffmpeg PATH_TO_FFMPEG` to reproduce the comparisons with private captures. Without the decoder it checks the routes, support links, inventory, power records and recovery files only. These runs start from prepared saves and do not exercise the save menu.

#### Paired room and town lighting

R2768 used eight isolated EUR Welcome amiibo 1.5 Azahar profiles. R2767 identified the floor switches for slots 55 and 65 in this room. With the ceiling off, test a lamp (2A28) and sign (2FAA) one tile apart in all four switch combinations. Repeat outside on snow. Stand one tile to the side at eight half-tile intervals. All eight inventories and both reservations per copy passed recovery checks. In each settled window the actor switches and shades matched. With both on, the outdoor point light stayed at the lamp at equal distance and moved to the sign at the next stop.

Run `python tools/check_paired_lights.py local --ffmpeg PATH` with the private fixtures, traces and video. Average RGB changes from both off in fixed screen patches over seven marked frames per profile, rounded to the nearest channel value. Skip the first stop to avoid duplicate entrance markers.

| Active | Indoor hat | Indoor floor | Outdoor hat | Outdoor snow |
|---|---|---|---|---|
| Lamp | +16,+14,0 | +41,+12,0 | 0,0,0 | 0,0,0 |
| Sign | +16,0,0 | +41,0,0 | 0,0,+1 | 0,0,0 |
| Both | +22,+12,−1 | +79,+12,0 | 0,0,0 | 0,0,0 |

The room combines distinct tints. Morning outdoor patches showed less than one channel value of mean change. Compare changes within each camera only. These samples cannot isolate daylight saturation, material response or the contribution of a single nearest light. The hat patch is fixed on screen and can include sky when the camera shifts.

### Night and moving light comparisons

Add `--run 2769` for the same eight profiles at 10:32 PM. With both sources on the indoor floor changed by (+162.54, +23.36, −0.20) and snow by (−0.05, 0.00, +0.02). Indoor red rose by 81.36 for the lamp alone and 81.63 for the sign alone. The difference persists after dark.

R2770 walked out the front door during the longer indoor leg. Exclude that run. For `--run 2771` start one tile west and one north of the lamp. Apply stick Y −94 at updates 180–208 and +94 at 340–368. All four power combinations in each scene matched their unlit control for position, yaw, action and animation ID from update 50 through 799. Both reservations and inventories passed recovery in all eight copies in each accepted run. The outdoor light selected the sign at update 197 and returned to the lamp at 365, exactly when crossing the midpoint in each direction.

Mean RGB changes from both off over 48 marked frames (185–208 and 345–368) in the resident strip x 170–213, y 30–199 include surrounding scenery and camera motion.

| Active | Room | Town |
|---|---|---|
| Lamp | +72.36, +30.52, −0.08 | +0.72, +0.43, +0.29 |
| Sign | +72.40, +0.14, −0.19 | +1.43, +1.03, +0.54 |
| Both | +137.96, +30.61, +0.15 | +1.06, +0.70, +0.41 |

The outdoor source handoff works. A single warm point cannot reproduce the distinct summed indoor tints. The crops measure scene response, not a calibration target for outdoor intensity. Check the game's per-model lighting parameters and material response before changing the light. Preserve the daylight face highlights and the town's own lights.

### Native furniture colours

R2772 sampled the EUR Welcome amiibo 1.5 room counters and colour accumulator. Lamp 2A28 uses class 3 (orange) and sign 2FAA class 2 (red). The four indoor RGB sums were (0,0,0), (0.4,0.2,0), (0.4,0,0) and (0.8,0.2,0). The village table was present but the room counters stayed zero. Only the sign appeared in that outdoor probe. The reason is unknown. Both actors were present on the subsequent paired walks.

The room resolves the item word at 768520. The loop at 1E75BC reads the first colour triplet from the native palette returned by 615404, starting at byte 16 with a 36-byte stride for ten classes. It adds contributions before scaling channels by the maximum if that exceeds one (56A194). The outdoor plugin now caches the class per slot and full item word, reads live palette values and mixes nearby powered pieces in the existing scan. It never changes the room counters. If the optional code signatures fail, keep the old warm light. Maps with their own light file still take precedence.

Keep the nearest pivot and native attenuation. Weight each RGB contribution fully to four tiles, then linearly in squared distance to zero at eight. Scale the normalized sum by 0.8 and use one quarter of that for the highlight. These are outdoor exposure choices. No new light objects, heap allocations, hooks or save fields.

Run the paired checker with `--run 2773` (night), `2774` (morning), `2775` (night after the profile guard refactor) and `2776` (previous lighting, morning off and both). All accepted walks passed inventory, reservation, pose, switch and nearest-source checks. The new builds held diffuse (0.32,0.16,0), (0.32,0,0) and (0.64,0.16,0) respectively for the lamp, sign and pair across both handoffs. R2775 moving strip changes were (+0.65,+0.33,0), (+1.66,−0.03,+0.15) and (+2.16,+0.47,+0.02). The previous night pair measured (+1.06,+0.70,+0.41). The combined colour now reflects both pieces. The point still illuminates far less of the scene than the indoor environment.

Morning R2774 and R2776 used the same walking inputs. With both on, two 28 by 14 face patches at updates 191 and 197 contained 378 red samples at or above 250 versus 358 previously, and three near-white pixels versus one. With both off those counts were 352 versus 356 and two versus three. Source tint can increase red saturation. Check more sun angles, white clusters and remakes before settling exposure. Compression and separate runs limit pixel precision. No physical illumination or frame pacing result yet.

### Daylight exposure

For R2777 use snowman lamp 2A77 and lantern 2C17 in the same room and town positions. Each contributed (0.4, 0.4, 0.4) indoors. Together they reached (0.8, 0.8, 0.8). Wisp started dialogue in R2777 U and R2778 Y. The paired checker uses the completed R2778 U walk as the unlit reference for R2777 and excludes both interrupted walks. The earlier outdoor pair reached 0.64 per diffuse channel in sunshine.

Read the town hour and minute at AD56B0 +7 and +8 only after validating the date accessor at 2FB41C and its literal. If the signatures or time are invalid retain the previous exposure. The ceiling on the normalized sum falls from 1 to 0.5 between 05:00 and 08:00, holds through 16:00 and rises to 1 by 19:00. These are tuning choices. The same scale applies to all channels and the highlight. No extra scene object or per-lamp clock query. Cloud cover, seasons and indoor ambient lighting are separate concerns.

Use `tools/check_paired_lights.py` with the private recordings and `--run` as below. Tests used EUR Welcome amiibo 1.5 in Azahar.

| Run | Observation |
|---|---|
| 2779 | At 08:32 one white source stayed at 0.32. Two reached 0.40. The two moving face samples still had eight near-white pixels with both on, identical to R2777. |
| 2781 | At 17:32 the pair reached 0.604. |
| 2780 | At 22:32 the pair reached 0.64. |
| 2782 | Alternate old, capped, capped, old over four 50-update windows within each stationary pose. Sample updates 30–44 in each window at the two unobstructed side stops. Exclude the initial camera swing and the stop behind the snowman. |

For R2782 count pixels with all channels at least 250 in two 28 by 14 face patches, 60 frames and 23,520 pixels per setting per profile. With both on the count fell from 159 to 122. With neither on it rose from 50 to 80. The single-source controls changed from 131 to 116 and 114 to 132. Red alone reached 250 in 12,902 versus 12,822 samples with both on. Idle motion and video compression affect these small differences. This verifies the ceiling and suggests a modest reduction in white clipping in this pose. It does not establish a consistent visual improvement across all angles.

All accepted captures passed inventory and layout recovery. The host suite checks all 1,440 minutes, invalid input, unchanged single-source output and mixed-colour ratios. Check larger groups, different weather, remakes and physical frame delivery separately.

### Customised lamps and 32 lanterns

The EUR Welcome amiibo 1.5 Azahar tests used isolated profiles with the same walking input and all four saved switch combinations. Run `python tools/check_paired_lights.py local --ffmpeg PATH --run 2784` and repeat with 2786. Each walk checks the full item words on both actors and in the recovered layout, the native colour classes at update 150, the room accumulator or village light, poses and both handoffs.

| Run | Green lamp item words | Native classes in both scenes | Indoor sum with both on | Outdoor diffuse with both on |
|---|---|---|---|---|
| 2784 | 04002A28 and 08002A28 | 3 and 3 | (0.8, 0.4, 0) | (0.64, 0.32, 0) |
| 2786 | 04012A28 and 08022A28 | 4 and 6 | (0.4, 0.4, 0.4) | (0.32, 0.32, 0.32) |

The second pair produced green and magenta contributions independently. Both together produced neutral white. In R2786 the indoor strip changed by (+72.62, +61.53, +48.88) and the outdoor strip by (+1.09, +0.96, +0.74). This confirms the native colour selection for these copies. Scene brightness still differs. This fixture starts with saved item words and does not test the shop or a live customisation change.

Run `python tools/check_lantern_cluster.py local --ffmpeg PATH --run 2785` for night and 2787 for morning. Use four columns at x 39, 40, 42 and 43, rows 25–32, all lanterns 2C17. U is dark, V and Y power opposite alternating columns, Z powers all 32. R2787 V began at Z 891.9375 instead of 880 before stick input. The reason is unknown. The checker uses its matched repeat R2788 V.

All eight accepted walks reached actor state 2 for all 32 at update 35. From updates 50–799 every slot, shade, switch, nearest powered position and active diffuse and highlight peak matched. The single shared point reached 0.8 at night and 0.4 in daylight. V and Y changed sources five times each. Z changed six times including a lateral change on the return. Inventory and all 32 reservations passed recovery. These are short light-model runs on the 32-slot profile. They do not measure sustained hardware frame delivery or heavier combinations.

At update 180 the four sampled glass patches averaged 134–141 unlit and 243–246 with all on at night. The daylight control was already 242–247 and all on measured 244–248. Treat the daytime visual comparison as unresolved. The checker reports this separately from the state checks. The two-piece fixture shows the same issue without crowding. At update 203 with the snowman lamp off, the glass in R2777 A/C went from RGB (231,221,236) to (252,251,243) indoors. Outdoors in R2779 U/Y it went from (251,253,248) to (252,253,251). These small morning patches are close to saturation outdoors before the point light comes on. Test a shaded location and the material response before changing it.

### Lamp switch timing

R2789 compared side approaches on the same saved pair in the house and village. The lantern (2C17) used the ordinary five-step fade. The desk light (2C7E) and outdoor sign (2FAA) paused and flickered indoors but used the ordinary fade in town. All three outdoor materials lagged one update. The round electric sign (2FCB) requires a wall. The unsupported floor fixture does not provide a reference for it.

Indoor code at 570124 selects the startup sequence when bits 4–5 of parameter byte 27 equal one. The village skips the dispatch. Its light update previously passed zero for that choice. R2790 and R2791 restored the sequence with a separate tick hook but the tap arrived after the actor tick, still one update late. Discard that hook. After a successful manual lamp switch, set the native material target with the model's startup flag. If the transition starts, advance it once at 6A9590 and submit channel 3 at 4F22E0 as the house does at 5701E8 and 57021C. The usual actor tick handles subsequent frames. No extra per-frame calls or hooks. Saved switch restoration keeps its existing path.

Check `python tools/check_lamp_switch.py local --run 2792` and `--run 2793 --ffmpeg PATH` for morning and night. Use private EUR Welcome amiibo 1.5 captures. Face east from one tile west of the model and hold A for four updates at 220, 340, 460 and 580. The first two floor reaches moved the resident slightly without switching in either scene. The last two switched at 465 and 585. Reach clip, switch edges and shade controller values matched across all 620 compared updates per floor pair in both runs. Indoor action 98 and outdoor action 196 remain distinct. All checked fixtures passed inventory and layout recovery.

R2793 Z used a simple panel with a saved round sign facing west. Two cycles at 230/350 and 470/590 matched the floor sign's material sequence relative to contact. R2792 Z lacked the panel and is excluded. In the night recordings the indoor and outdoor floor sign and mounted sign patches first brightened at +15, dipped after +17 and +22, and darkened again after switch-off. This verifies a shared sequence. The [direct wall comparison](wall.md#round-electric-sign-on-all-four-walls) followed in R2794–96. Physical hardware checks remain open. Morning glass saturation is a separate issue.

#### Fluorescent light on the ground

In R6119 the desk light and outdoor sign flickered on cue, but their light on the snow reached full brightness before the model lit. The indoor floor instead followed the material submitted one update earlier. A manual startup now reads that same native brightness from the validated actor during the shared light pass. It carries just the source bit and previous value. A change of source set cancels tracking. An invalid sample falls back to full strength on the next update and a stalled startup ends after 36 updates. The game still controls the model animation. No extra hook or per-item update loop is required.

Use `python tools/check_lossless_lights.py local --ffmpeg PATH` on private EUR WA Azahar PNG captures. R6119 A/B/C are the indoor lantern, desk light and sign. U/V/Y supply the previous town behaviour and R6121 U/V/Y use the revised plugin. Use the R2789 fixtures at night, stand a full tile west and tap every 120 updates from 220 through 1060. The first two attempts only align the player in both scenes. Compare three full cycles starting at 465, 705 and 945. Check clip, shade, recovery and brightness over 32 updates from activation and seven from switch-off. Compare the indoor floor at (115,165), 36×25, with snow at (266,98), 10×14. The earlier ground crop overlaps the sign itself.

The fluorescent ground response starts at +16, dips at +20 and +25 and reaches full strength at +30. The ordinary lantern still reaches full strength at +5. Normalise each patch to its own unlit and steady states. The maximum difference from indoors across the three cycles was 2.6% for the lantern, 2.3% for the desk light and 2.5% for the sign. Both fluorescent fixtures previously differed by the entire brightness change during startup. The next comparison adds an already illuminated neighbour. Physical hardware needs a separate test.

#### Switching beside a lit snowman lamp

R6122 put the same three fixtures one tile south of a powered snowman lamp (2A77). In town the point jumped from Z 912 to 944 and its diffuse red channel from 0.32 to 0.64 on contact. The reverse jump occurred at switch-off. The snow therefore brightened before the fluorescent model started. In the house the ground followed the switched model's brightness with the same delay as the single-light test.

A manual tap changing one source now blends the visible diffuse colour, highlight and position towards the new values. The existing point remains active throughout. The lantern uses five equal steps. Fluorescent startup follows the native material, including both dips. Switch-off returns to the remaining lamp over five updates. This adds 16 bytes to shared state, with no extra point, allocation or furniture scan. The initial blend required equal height and at most one tile between pivots. The [wider comparison](#switching-across-wider-gaps-and-wall-panels) extends that limit. A second change in the source set or a pivot moving beyond the allowed distance or height cancels it. The moving-pivot guard has a host test. The emulator pairs below stand still.

Use the shared checks in `python tools/check_lossless_lights.py local --ffmpeg PATH`. Start with the previous fixtures and set the first power bit in both scenes. R6122 A/B/C provide the house records and U/V the original outdoor pairings. Use R6123 Y for the original sign. R6124 U/V tested the first blend. R6125 U/Y and R6126 V test the guarded version. Wisp interrupted R6122 Y and R6125 V. Both are excluded. Repeat the corresponding profile five minutes later at the same in-game hour. Use the same 39 updates and ground patches per cycle as the fluorescent comparison above.

| Switched item | Original mean error | Revised mean error | Largest revised difference |
|---|---:|---:|---:|
| Lantern | 15.4% | 3.5% | 23.2% |
| Desk light | 71.1–71.2% | 6.9% | 23.0% |
| Outdoor sign | 71.1–71.2% | 6.0% | 21.4% |

The measurements cover three on/off cycles per pair. The checker compares position, full light range, all diffuse and highlight channels and the snowman switch on each update. The visual numbers are fractions of the normalised local brightness change. A single moving point still produces nonlinear brightness at different distances on snow. The largest differences occur during the transition. Matching the controller does not establish identical illumination across the entire scene. Wider layouts and different heights need separate comparisons. The next test covers movement.

#### Walking during fluorescent startup

With both lamps powered, the nearest light changes as the resident crosses the midpoint. The walking code spreads this change over twelve updates. During a fluorescent startup, the switch code then scaled the already moving position by the flickering brightness a second time. This pulled the light back towards the snowman. Once the nearest lamp changes with the same set of powered sources, the walking code now owns position for the rest of that transition. The bulb still controls the colour. The extra flag fits beside the existing shared flag.

Run `python tools/check_walk_switch.py local` on the private EUR WA 1.5 traces. Use the R6122 paired layouts, with the snowman powered and the desk light or outdoor sign initially off. R6127 B/C supply the indoor references, V/Y the previous outdoor behaviour. R6128 V/Y repeat the outdoor route with the fix. Walk north at full stick for 25 updates starting 3, 10 and 17 updates after contacts 465, 705 and 945 respectively. Reverse for 25 updates. At +98 the probe resets the approach for the next tap. Each measurement ends before that reset. All six private profiles passed layout and inventory recovery.

| Crossing after activation | Earlier first step | Revised first step |
|---|---:|---:|
| +12, before the first flash | 0 | 0 |
| +19, during the first dip | 7.84 | 0.80 |
| +26, during the second dip | 6.96 | 0.80 |
| Southbound returns at +51, +58 and +65 | 2.67 | 2.67 |

Both models produced the same results in game units. All twelve crossings followed the expected twelve-step path from their current pivot, including zero travel when already at the snowman. After translating room coordinates, player positions matched within 0.001 game unit, with matching headings, player clips and shade controller values. Diffuse and highlight channels stayed identical to the earlier outdoor trace. The comparison measures the light position and controller, without a claim about identical brightness across the moving camera or physical frame delivery.

#### Switching across wider gaps and wall panels

R6129 compared four more paired layouts on EUR Welcome amiibo 1.5. The snowman stayed lit while the player switched the other piece eight times. The old outdoor pivot jumped immediately, even during the fluorescent delay. On the wall, the point moved from (1360,136,912) to (1357,148,944). The previous equal-height check excluded both the candlestick and round sign.

R6130 allowed a three-dimensional separation up to 96 game units and a height change up to 12. Both pivots then fall within the native 100-unit range. Moving the single point between the lamps produced a bright patch between the floor fixtures. R6131 reduces that transient intensity using horizontal separation. For horizontal distance D in tiles above one and transition fraction u, divide the interpolated colour and highlight by `1 + u(1-u)(D²-1)`. This preserves both endpoints and hue. It adds no allocation or actor scan. The calculation runs only while a manual handoff controls the pivot. A wider separation or larger height change retains the previous immediate switch.

Use `python tools/check_spaced_lights.py local --ffmpeg PATH`. The checker reconstructs the four seeds with `spaced`, checks post-run recovery and verifies both powered states, player clip, material progression, light radius, position and colour. Use R6129 A–D for house references and R6129–31 U/V/Y/Z for the outdoor comparison. Compare three settled on/off cycles per item at five 12×12 patches in the same outdoor camera. The table shows the largest single-update change in mean red, and the largest increase above the brighter steady endpoint. Units are channel levels out of 255.

| Switched piece | Jump before → revised | Excess in first blend → revised |
|---|---:|---:|
| Lantern, three tiles | 76.0 → 61.5 | 45.4 → 4.5 |
| Desk light, two tiles | 75.4 → 46.2 | 21.0 → 0.9 |
| Rococo candlestick on panel | 63.8 → 18.1 | 5.5 → 5.2 |
| Round electric sign on panel | 62.5 → 17.5 | 6.4 → 5.5 |

The model timing matched indoors. These are MPEG-4 patch averages and cannot establish exact pixel parity. The three-tile case still changes sharply near the lantern. One shared point cannot keep independent pools at both endpoints. Larger gaps and physical hardware still require checks.

#### Walking through a wide light transition

R6132 exposed a brightness step when the resident crossed the midpoint of the desk light and the snowman lamp during startup. The switch had reduced the intensity between the fixtures. The walk took over the position correctly, but immediately discarded that reduction. R6134 retains the remaining fraction in one float and restores intensity linearly over the twelve walking steps. The bulb may finish starting before those steps end. A new tap or change of powered sources clears the old fraction.

Run `python tools/check_spaced_walk.py local --ffmpeg PATH` on the R6129 fixtures in private EUR Welcome amiibo 1.5 profiles. R6132 supplies the original routes. R6133 disables drawing only for the outdoor furniture light. R6134 repeats the long walk with the fix. Apply full stick north for 25 updates, then south for 25. For floor items, begin 3, 10 and 17 updates after taps reach the switch at 465, 705 and 945. For the panels, begin 26, 30 and 34 updates after contacts at 470, 710 and 950. Reset the approach at updates 563, 803 and 1043.

On the long indoor wall routes the player reached Z 239 and stopped at the edge of the room. The outdoor walk continued, with two extra running updates per reversal. R6135 repeated the two wall pairs with 12 updates per direction to stay clear of the edge. Both short wall pairs and both long floor pairs matched player position within 0.001 game unit after translation, heading, clip and material progression. The long outdoor wall routes remain in the lighting checks. The post-run layout and inventory checks passed for the compared profiles.

Compare the mean red channel of a 20×20 patch at (243,115) in the desk light footage, subtracting the matched dark walk on each update. The first step at 728 fell from 17.36 to 3.58 levels and at 975 from 12.73 to 4.50. All outdoor pivot samples remained unchanged. The only diffuse and highlight changes were the two recovery intervals on the desk light. These are measurements at the two affected crossings, not a whole-scene brightness comparison.

### Point light height and range

R2813 kept the player at (1328,112,944) on a snowy night with the same four saved lamp and sign combinations as R2768. In private diagnostics only, vary point height above the floor and attenuation end distance. Leave the materials switched on and zero the point's diffuse and highlight contributions for the final reference interval. U has both switches off throughout. Run `python tools/check_light_spill.py local --ffmpeg PATH`. Check pose, actor states, source location, colour, actual end distance, inventory and recovery. Exclude the opening camera movement. Sample six marked frames per 80-update interval.

Mean changes in red from the final reference with both models powered are below. The nearest source was the sign. The adjacent lamp remained on.

| Height | End distance | Face | Lamp shade | Ground in front | Ground to side |
|---:|---:|---:|---:|---:|---:|
| 16 | 100 | 8.60 | 13.57 | 0.33 | 0.19 |
| 24 | 100 | 9.01 | 24.02 | 0.29 | 0.10 |
| 32 | 100 | 13.55 | 38.33 | 0.37 | 0.18 |
| 48 | 100 | 10.54 | 53.66 | 0.39 | 0.11 |
| 64 | 100 | 12.07 | 56.73 | 0.33 | 0.04 |
| 24 | 150 | 9.19 | 28.29 | 0.47 | 0.07 |
| 24 | 200 | 12.67 | 30.07 | 0.55 | 0.33 |
| 24 | 100 repeat | 9.02 | 24.09 | 0.55 | 0.08 |

Ground changes stayed below one channel value. The unlit control also drifted by up to 0.60 on the ground. Increasing the end distance or raising the source brightened parts of the player and furniture without establishing useful ground spill. Keep the existing height and range. Inspect how terrain receives lighting separately. These patches do not establish behavior on other ground materials or in other weather.

### Terrain lighting

The stock village point light selects sets 0 and 3 (mask 9). The snow in this scene receives set 1. The mod adds bit 1 to its own point when a powered source contributes. The existing colour, distance, fade and nearest origin are unchanged. This adds no light object, per-piece allocation or hook. The extra fragment lighting on terrain still needs a GPU timing check on hardware.

On EUR Welcome amiibo 1.5, 2AE064 reads the byte at point +A6 and 2AE068 writes the fragment index at +124. Check both instructions once when requesting the optional village light. A mismatch preserves the old mask. Leave game-owned and custom point lights alone.

Run `python tools/check_light_spill.py local --ffmpeg PATH` with one additional option per comparison. These private Azahar captures use the R2813 positions and switch combinations.

- `--channels` checks R2815. Two rounds added 0.10 to red at the ambient, diffuse and fragment ambient setters in turn. Even with both devices off, nearby ground gained 23.48, 9.23 and 23.55 red levels in the first round. Reject a global adjustment.
- `--masks` checks R2816. With both devices on, mask 1 brightened the face and shade but changed nearby ground by only 0.34. Mask 2 brightened nearby ground by 75.78 and side ground by 58.96. Neither 4 nor 8 alone lit those patches.
- `--terrain day` and `--terrain night` check R2818 and R2819. In each capture alternate the new mask and the original one while holding power steady. Check the source and applied masks, original parameter copy, light colours, actor positions, saved layouts and inventory. R2817 V stalled before recording input. The full night comparison used a fresh set of profiles.

Mean red increase in the first six sampled frames of the first enabled interval against the final original-mask interval, on a 0–255 scale.

| Devices | 08:32 front | 08:32 side | 22:32 front | 22:32 side |
|---|---:|---:|---:|---:|
| Off | 0.02 | 0.12 | 0.29 | 0.03 |
| Orange lamp | 8.01 | 15.65 | 8.61 | 22.79 |
| Red sign | 24.58 | 22.24 | 37.37 | 29.25 |
| Both | 26.95 | 25.22 | 75.66 | 58.88 |

Both patches gained more than five levels in all 30 powered test intervals. Original-mask controls and unpowered comparisons stayed within one level. These thresholds apply to this scene only. The light still combines sources. Check bare grass, paths, nearby water, weather, dense layouts and physical hardware separately.

### Walking between lights

R2820 exposed a 32-unit jump on the snow when the resident passed the midpoint between 2A28 and 2FAA. R2821 moves the existing point to its new source over 12 updates when the same powered slots remain active. On reversal the transition starts from the current position. R2821 cancelled transitions on any change of powered slots. The [mixed furniture correction](#mixed-furniture-under-stage-pressure) keeps them running across unrelated changes. One moving lamp still tracks its model. The scene path resets the transition state. There is no second scan or extra light. Distances over 96 units snap to avoid sweeping light through a dark gap.

Run `python tools/check_light_transition.py local --ffmpeg PATH` on the private EUR WA Azahar captures. Both runs used A through D with the four outdoor switch combinations. The position, yaw, action and clip matched in all eight walks from updates 50 to 799. Check both reservations, inventory, mask, colour and point position. In each direction compare the mean red level on the ground below the sign against the unpowered walk, then measure the largest change between consecutive marked updates. Use x 220–279 and 20 rows starting at y 189 outbound and 174 returning to keep the sign feet out of the measurement.

| Crossing | Original peak | Transition peak |
|---|---:|---:|
| Towards the sign, update 197 | 46.38 | 2.81 |
| Towards the lamp, update 365 | 31.43 | 3.78 |

These measurements cover two adjacent lights on snow. The transition is an outdoor approximation. It does not create independent pools. Reversals, source removal, empty sets, single-source movement, slot 31 and long gaps have host tests. Repeat with multiple heights, dense groups, live pickup and quick reversals on hardware.

### Lighting registry cost

Run `python tools/check_light_aisle.py local --registry --ffmpeg PATH` on the private EUR WA single-point captures. R2887 used a linear membership search per visual actor. R2888 tries the last confirmed slot first and searches the live 38-entry registry on a miss. The slot byte fits the existing eight-byte lamp record. A match still requires the actor's current item word, lifecycle state and expected method table before applying light. The palette pointer stays local to one pass and is fetched on demand. The host test moves, replaces and removes actors at every slot.

The diagnostic builds used cumulative counters in words 61–63 for registry comparisons, palette calls and point updates. Require exactly one pass per update over 60–1319, with 32 ready lanterns and 18 crossings per recording.

| Powered lanterns | Registry comparisons before / after | Palette reads before / after |
|---|---:|---:|
| 0 | 528 / 32 | 0 / 0 |
| 16, either alternating layout | 528 / 32 | 16 / 1 |
| 32 | 528 / 32 | 32 / 1 |

The two builds matched on all 5,040 paired updates for resident position, yaw, action, clip, actor and power masks, light position, range, tint and light sets. All eight recordings had a marked frame for every checked update. Largest free blocks sampled every 60 updates stayed at 548,000, 67,768 and 191,176 bytes. All initial layouts and inventories recovered. Median spacing was 33.426 ms in both builds. These counts apply to steady slots. They do not establish a console frame-rate improvement. See the [registry replacement test](#registry-replacement-test) for moving between loaded groups.

### Registry replacement test

Run `python tools/check_registry_churn.py local` against private EUR WA Azahar captures R2889 and R2890. Use the 32-slot single-point configuration with 48 saved lanterns on columns 39, 40, 42 and 43 at odd rows 21–43. Walk along column 41 ten times per copy, alternating directions. A had all lights off, B and C used opposite alternating columns and D had all on. The driver moved nearby villagers clear. This isolates lighting and streaming from NPC navigation.

The diagnostic build ran a full 38-entry search alongside each hinted lookup and compared both the membership result and the exact registry index. Record cumulative full-search comparisons, hint changes, mismatches and calls in words 13–16. Words 61–63 count actual hinted comparisons, palette reads and passes. Compare updates 70–4199. A removal means a previously live layout record left the active set. Another piece can reuse the same slot without changing the hint.

| Route | Records with matrix updates | Live range | Removals per copy | Hint changes per copy |
|---|---:|---:|---:|---:|
| R2889, two occupied sites | 46 | 22–32 | 155 | 8–10 |
| R2890, clear sites | 48 | 24–32 | 160 | 8 |

Records 26 and 47 correspond to town items 00CC at (42,33) and 007D at (43,43). Both stayed out of the active set throughout R2889. R2890 cleared only those two tiles in disposable copies, using the five-acre row stride. Every eligible record within three rows of the player had a matrix update in the current actor lifetime. A matrix alone cannot prove on-screen visibility.

Across 80 crossings and 1,260 removals, all 1,037,208 lookups agreed. The hinted path made 1,039,126 comparisons against 17,008,644 for the full search. Each pass fetched the palette once when lit or zero times when dark. Ready actors matched the expected power and shade masks. The light stayed within two tiles per axis and retained its expected range and colour. The three sampled free-block minima were 548,000, 67,768 and 191,176 bytes. All three readings repeated at the same phase on each return to either endpoint. Inventory and layout recovery passed in all eight copies.

The full search in the diagnostic build adds work. Do not use these runs as a frame-time benchmark. Repeat with mixed models, allocation pressure and physical hardware before drawing conclusions about console performance.

### Mixed furniture under stage pressure

Run `python tools/check_mixed_registry.py local` on the private EUR WA Azahar recordings. Use the clear R2890 route with six repetitions of eight items in registry order. Each group has a lantern, desk light, cushion, green lamp, exotic lamp, desktop TV, snowman lamp and paper tiger. The four profiles exercise all lights off, two alternating layouts and all lights on. Each profile walks ten lengths. The driver moves villagers away and uses the single-point path. The pressure builds hold a separate 148 KiB stage allocation. No live heap is moved.

| Run | Secondary heap | Change | Stops with 32 actors / 40 | Minimum at a stop | Minimum in motion |
|---|---:|---|---:|---:|---:|
| 2891 | 376 KiB | Original | 40 | 32 | 24 |
| 2892 | 240 KiB | Original under pressure | 32 | 28 | 21 |
| 2893 | 376 KiB | Local lighting fix | 40 | 32 | 24 |
| 2894 | 240 KiB | Local lighting fix under pressure | 32 | 28 | 21 |
| 2895 | 248 KiB | Larger allocation | 40 | 32 | 21 |
| 2896 | 240 KiB | Switch banks at 128 KiB | 40 | 32 | 21 |
| 2897 | 240 KiB | Create earlier at 144 KiB | 38 | 27 | 22 |

**Lighting.** A distant lamp entering or leaving the active set could cancel interpolation between nearby emitters. Keep the original slot bit during a transition and require both endpoints to remain available. The normal and pressure controls each had 98 point movements over eight units on the fully powered route. R2893 and R2894 had zero, with a maximum of 7.543 units. The paired input paths, actors, power, shade, light colour, range and sampled free blocks matched. Gaps over 96 units still snap intentionally. The alternating routes had peak jumps of 115.378 and 128 units and need separate visual checks.

**Memory.** R2896 kept the primary eligible down to 128 KiB instead of switching at 144 KiB. [R2910](#streaming-after-a-tv-programme-change) supersedes this threshold. This preserves the allocation size, free-bank validation and admission margins. The minimum sampled stage opening was 150,688 bytes compared with 142,496 for R2895. R2896 recovered all 32 at every stop but still reached 21 live actors in motion. No eligible record within three rows lacked a matrix during the checked windows. The probes do not prove continuous visibility. See the [TV save tests](#mixed-tv-save-under-pressure) for the same pool during playback.

Across 280 crossings all 48 records appeared on every route. The reference search agreed on 2,288,380 lookups through 4,628 removals. Recovery checks covered all 28 copies. R2895 and R2897 are diagnostic alternatives only.

### Mixed TV save under pressure

Run `python tools/check_mixed_tv_save.py local` with the four private R2898 and R2899 EUR WA Azahar profiles. Repeat R2896 with 48 saved pieces, the 148 KiB reservation and 240 KiB pool. In R2898 face the desktop TV at (40,31), press A at update 560 and use Save and Continue. Start R2899 from each resulting save without another switch input.

All four changed to power state two at update 565. Generation 43 retained all 48 placements with only that TV changed. The recovery journal, town and building checks and all residents’ pocket and dresser comparisons passed after both runs. The TV remained active, ready and powered with a matrix in updates 700–1999 before and after Continue and 700–3100 after cold boot. A and C held 32 active pieces throughout those windows. B and D held 27 initially, 32 after Continue and 27 on cold boot. The 32-slot setting does not guarantee 32 loaded pieces.

The cold runs crossed 08:35 without a detected programme allocation change. Power restoration alone cannot confirm a picture, sound or programme transition.

R2900 repeated the switch on fresh copies, moved the player aside at update 670, then used Save and Quit. At 08:30 all four pictures changed to a landscape within five updates either side of the minute. A and D exposed a new 20 KiB NextTV allocation on that update. The largest free stage block dropped from 150,688 to 130,208 bytes, 864 bytes below the planning target but above the 96 KiB admission floor. B and C already showed NextTV at 568. B had 130,208 bytes free in its largest block and C had 189,748 at the transition.

R2901 cold-booted those four saves. The nature sequence continued across 09:00 with no cut on the minute. It advanced in every recording. Both runs held 32 active actors from 60 updates before the clock boundary through 350 afterwards. B and D rose from 30 to 32 after stepping aside. All four title returns and cold boots passed the same generation, layout, inventory and journal checks as R2898.

For video verification pass the FFmpeg executable as a second argument to `check_mixed_tv_save.py` with NumPy installed. The checker reads the lower-screen markers and compares the same 39 × 23 screen interior at offsets −60, −5, +5, +60 and +350. Across −5 to +5 the mean absolute channel difference was 71.35–88.23 at 08:30 and 0.13–0.22 at 09:00. These measurements confirm visible playback in the private Azahar runs. Audio, physical console headroom and additional allocations during the reduced opening need separate checks.

### Streaming after a TV programme change

Use `python tools/check_tv_crossings.py local --ffmpeg PATH` with NumPy and the private EUR WA captures. Start with the four 48-piece layouts above. After the first walk, reposition for the TV at update 420, switch at 560 and step aside at 670. Wait through 08:30. From 2520, walk ten alternating lengths down column 41. The comparison covers those 4,200 updates per copy. Count every active model request that encountered ModelFull, including retries. A gap is one record within three rows lacking a matrix in its current lifetime for one update.

| Run | Secondary pool | Switching threshold in bytes | Minimum live | Stops at 32 | ModelFull | Gaps |
|---|---|---|---|---|---|---|
| 2902 | 240 KiB | 131,072 | 25 | 40/40 | 16 | 0 |
| 2904 | 236 KiB | 131,072 | 16 | 38/40 | 48 | 86 |
| 2908 | 236 KiB | 124,672 | 31 | 40/40 | 0 | 0 |
| 2910 | 240 KiB | 124,672 | 31 | 40/40 | 0 | 0 |

**Keep R2910.** The earlier choice could route a load to a primary opening of 121,544 bytes while the secondary held 130,224. A 28 KiB allocation then left 92,872 bytes in the primary, below the 96,000-byte admission requirement. For a 240 KiB pool use the existing replacement allowance of 96,000 + 28,672 bytes as the switching threshold. Leave the initial pool creation rule, bitmap validation, pending loads, graphics checks, model quality and other sizes unchanged. This adds no per-frame scan.

R2910 recorded 152 successful admission checks per copy and 152 single-update vacancies. The powered TV stayed ready. All 48 pieces appeared and no stage refusal occurred even at a 130,208-byte opening. R2904 recovered 4 KiB of stage space but lost visible furniture in A and C. At 3988 the dark screen near the top was absent and by 3995 it was back. The optional FFmpeg check counts dark pixels in the same 20 × 14 crop at both updates. R2908 corrected that gap, but on the diagnostic jump to the TV B and D still dipped to 23 versus 24 with 240 KiB. Both 236 KiB variants stay experimental.

R2912 repeats the R2896 continuous route in daylight with the new threshold. Run `python tools/check_mixed_registry.py local`. After startup, updates 100–4199 held 31–32 actors in all four copies, up from 21–32. The longest run below 32 fell from 31 updates to two. All 40 stops filled. The fully powered route kept its 7.543-unit maximum light movement. This comparison checks the daylight ceiling at 08:00–08:59 separately from the earlier night runs. See the [camera jump and save checks](#equal-distance-replacements-after-a-camera-jump). Other layouts and physical performance still need separate tests.

### Equal-distance replacements after a camera jump

Use the R2910 route in `tools/check_tv_crossings.py`. After the initial length the test driver jumps from one end to the TV at update 420 and steps aside at 670. At 423 in B and D the next request was record 35. The first eligible piece was record 0, while equally distant record 3 had the exact requested item word. Releasing 0 left the primary with 84,680 bytes after loading 35. The next two replacements left the secondary with 68,784 bytes. Both were below 96,000. Only 27 pieces stayed active until the step aside. The count then dipped to 24 before recovering at 705. Records within four rows still had matrices. This was a capacity loss, with no demonstrated visual gap on that jump.

For Hardware32 with the 240 KiB secondary pool, prefer the first exact item word match among equally distant eligible pieces. Keep all distance, readiness, seat, grip, music and support checks. Reuse the existing search. No new model, buffer, cache or allocation is needed. R2918 released 3 for 35 and held openings of 109,256 and 113,840 bytes through the first four replacements. The count was back to 32 at update 430. All 704 replacements across the four repeated-item layouts matched item words. Different catalogues may have no match.

R2920 instead favoured a larger secondary opening when both heaps were below the replacement allowance. Both approaches held 31–32 pieces on the jump and reached 32 at all 40 subsequent stops each. R2920 had 85,168 bytes left in the secondary in the corresponding V and Z trials. Select R2918 because it preserved both openings above the admission minimum and kept the existing heap selection policy.

**Save and restart checks.** Run `python tools/check_mixed_tv_save.py local PATH_TO_FFMPEG` with NumPy. R2914–17 tested the preceding threshold change. R2922–25 repeated the same sequence with equal-distance selection. Each set covers four Save and Continue trials, four Save and Quit trials and a cold boot from each resulting save. The old B and D approaches again dropped to 24 before saving. With matching enabled all 20 outdoor visits including the four returns from Continue stayed at 31–32 through updates 420–709. There were no ModelFull events in that interval. From 710 through 3100 on the first visits and cold boots, and through 1999 on Continue returns, all 32 were live. Ready lamp power and shade bits matched the layout.

All eight revised saves retained the 48 records with the TV switched on, passed the journal and inventory checks and restored playback without a switch input. In R2924 V and Y the largest stage opening fell from 150,688 to 130,208 bytes at 08:30 when NextTV moved. The other six first exposed NextTV at 568. All eight showed the scheduled picture change. Cold recordings add a sample 350 updates before 09:00. Require two changes above 30 mean absolute channel levels with at least one at or after the central sample interval. The nature programme can repeat a forest shot or change frames across 09:00. Requiring exactly one specific pair to differ incorrectly rejected R2917 Y, which changed three other times. This checks visible playback only. Check other footprints, occupied seats, supports, custom items, audio and real hardware separately.

### Ranch tables and customized lamps in a dense layout

Run `python tools/check_mixed_tables.py local --ffmpeg PATH` against private EUR WA Azahar captures. Start with the mixed route and 148 KiB pressure reservation. On every fourth row put a customized green lamp at X 39, a cushion at 40 and a ranch table at 42–43 with a desk light at its southeast corner. Alternate the complete lamp item words 04012A28 and 08022A28. The other row in each group keeps the exotic lamp, TV, snowman lamp and paper tiger. Across the six groups this gives 48 saved pieces. The driver moves villagers clear and walks along column 41.

| Run | Policy | Minimum during walks | Full stops | Missing nearby matrices | ModelFull decisions |
|---|---|---|---|---|---|
| 2928 | First eligible at equal distance | 14 | 22/40 | 634 | 647 |
| 2926 | Prefer matching item words | 30 | 40/40 | 0 | 2 |
| 2930 | Match and favour the larger secondary opening below the replacement allowance | 24 | 40/40 | 0 | 50 |

Count one missing matrix per record per update within three rows, using each desk light’s actual tile. Check updates 2520–6719 for the ten walks. The stop at update 390 in each length checks active counts. A full stop alone cannot establish visibility. At updates 5669 and 6512 in A and C the top right of the picture included the distant table and lamp. The same crop was empty in U and Y on R2928. The checker measures orange and dark pixels in the crop and checks the full item word, ready state, switch and shade flags separately.

Keep R2926. At 3938 in B and D the two largest model openings were 90,664 and 81,072 bytes. Another actor retired, leaving 30 active. The next two updates restored 31 and then 32. The separate jump to the TV at 420 dipped to 24 in A and C, with all 32 back before switch input at 560. R2930 improved that jump to 26 but stayed at 27 after stepping aside in A and C until the player resumed walking. Neither diagnostic alternative ships.

**Persistence.** R2932 used Save and Quit in four copies. R2933 cold-booted each save and repeated the walks with no A input. Both generations, recovery journals, inventory bytes and all 48 placements passed. The new layout changed only the TV power, generation and fingerprint. All 16,800 paired walk samples matched R2926 for player position, active records, matrix and readiness masks, power, shades, desk light heights, support indices and admission decisions. All 40 cold stops reached 32. The same one-update dips to 30 occurred in V and Z. Across R2926, R2932 and R2933 no live desk light lacked its table. All 258,920 ready desk light samples linked to the expected native table slot and had height 136. The tests use one support type, one attachment per table and two lamp remakes.

### Model space for streamed tables and TVs

Run `python tools/check_mixed_tables.py local --ffmpeg PATH` on the private EUR Welcome amiibo recordings. Repeat the ranch table route above. The first approach covers updates 110–419, the jump and step aside cover 420–709, and the ten walks cover 2520–6719. The minimum is the lowest active count across all four profiles in that phase. The last column counts missing model matrices within three rows during the ten walks. Every trial in this table filled all 40 stops.

| Run | Primary / secondary KiB | First approach | Jump | Walks | Missing nearby matrices |
|---|---|---|---|---|---|
| 2926 | 744 / 240 | 24 | 24 | 30 | 0 |
| 2934 | 748 / 240 | 21 | 31 | 30 | 0 |
| 2936 | 748 / 236 | 21 | 31 | 20 | 42 |
| 2938 | 748 / 240, switch at 128 KiB | 24 | 31 | 21 | 6 |
| 2940 | 744 / 240, allocate earlier with a tabletop item | 22 | 24 | 31 | 0 |
| 2942 | 752 / 240, switch at 132 KiB | 31 | 31 | 25 | 0 |
| 2944 | 756 / 240, switch at 136 KiB | 31 | 31 | 25 | 0 |
| 2946 | 760 / 240, switch at 140 KiB | 31 | 31 | 31 | 0 |
| 2948 | 764 / 240, switch at 144 KiB | 31 | 31 | 31 | 0 |
| 2950 | Conditional 760 / 240 | 31 | 31 | 31 | 0 |
| 2952 | Conditional 760 / 376, no artificial pressure | 31 | 31 | 31 | 0 |

**Hardware32 through R2955.** At 32 slots with verified optional pool routing, more than 32 saved pieces, at least one attachment and a saved TV, allow a 760 KiB primary when the structure heap has at least 1,175,552 contiguous bytes. Keep the 4 KiB allowance and check the actual 384 KiB reserve after allocation. Decide once before loading any models. For this primary paired with a 240 KiB secondary, use 140 KiB for the crowded-view creation trigger and bank switch. Keep the 96,000-byte model admission floor and the 96 KiB stage check. All other pool sizes keep their prior switching thresholds.

The extra 16 KiB over R2926 avoids repeatedly retiring models while waiting for a contiguous opening. In R2944 V at 6101 the largest blocks were 92,872 and 93,360 bytes, both too small. In R2950 all four profiles held 31–32 during movement and the jump, without any ModelFull decision. R2948 used another page with no improvement on this route. The daytime TV allocation can still reduce the stage opening to 130,208 bytes. Test smaller secondary pools, more varied table heights, multiple attachments, occupied seats and physical frame delivery separately.

**Save and Quit.** R2954 retained all 48 placements and inventory words in four saves. In D, update 179 shows a snowball on the tile for lamp 16 at (39,29). The approach minimum was 30. The lamp stayed out of the live set, with no ModelFull event during the checked approach and save. The trace did not record the specific collision refusal. The saved lamp word remained intact. R2955 D shows the lamp back on that tile at 179 after restarting. Use the two frames to distinguish this observation from a model heap failure.

All four R2955 cold starts kept TV power with no switch input. The 16,800 walk updates matched R2950 for player positions, live records, readiness, matrix masks, power, shade, support links, attachment heights and admission decisions. The checker verified 105,558 ready desk light samples on cold restart. The ten walks reached 32 at all 40 stops with no nearby matrix gaps. These captures cover one repeated layout. Other furniture combinations still need verification.

### Restoring around a snowball

A TV blocked by a snowball could hold up other pieces. The next tile change could put that TV back at the front of the search before the next poll. Once an occupied footprint leaves the nearby set, check for another candidate on the next update, including when the registry is full. Keep the usual wait when the candidate is still in the set. This preserves the one-transition limit per update.

Run `python tools/check_blocked_stream.py local` with the private captures. Four EUR Welcome amiibo Azahar profiles followed identical player coordinates across three trials with the 760 / 240 KiB pools. A native snowball covered TV 37 or 13 until update 285. Count each missing nearby model matrix once per record per update from 110 through 284, excluding the blocked TV.

| Run | Poll change | Missing nearby matrices | TV first drawn after clearing |
|---|---|---:|---|
| 2992 | Original | 1,106 | 287 |
| 2994 | Full registry only | 10 | 287 or 289 |
| 3004 | Full and open slots | 0 | 287 |

No TV overlapped the ball during the measured obstruction. The test positions the ball directly. Check normal rolling and villager movement separately on hardware.

### Memory limits with tables and TVs

Run `python tools/check_table_fallbacks.py local` on the private captures. Use the same 48 records and four routes as the mixed table comparison. The optional 32-slot pool checks the largest contiguous openings before allocation and retains the building reserve. A stage load in the table means a test allocation held for the walk, in KiB. A full stop has 32 live actors. The minimum and gaps cover only the ten walks per profile. A missing matrix near the player is a warning. It does not measure delivered frames or prove a visible hole.

| Run | Stage load | Primary / secondary KiB | Minimum active | Full stops / 40 | Nearby gaps |
|---|---:|---|---:|---:|---:|
| 2958 | 180 | 760 / 204 | 13 | 26 | 160 |
| 3014 | 180 | 792 / 204 | 31 | 40 | 0 |
| 3012 | 176 | 792 / 208 | 31 | 40 | 0 |
| 3020 | 148 | 792 / 208 | 31 | 40 | 0 |
| 3022 | 0 | 792 / 376 | 31 | 40 | 0 |
| 2962 | 148 | 736 / 0 | 9 | 0 | 6,162 |
| 3016 | 148 | 736 / 240 | 10 | 34 | 392 |
| 3018 | 148 | 740 / 240 | 19 | 38 | 2 |
| 3026 | 148 | 740 / 240, earlier activation | 31 | 40 | 0 |

**Hardware32 with verified routing.** For the saved TV and table combination above, a contiguous building opening of 1,208,320 bytes permits a 792 KiB primary. Otherwise retain the 760 KiB choice where it fits. At 792 KiB use the 140 KiB switch and equal-distance matching with the small secondary pools. Reduce a 240 KiB secondary to 208 KiB to offset the extra 32 KiB. With 204, 208 or 376 KiB already selected, the extra 32 KiB comes from the building heap. The measured building opening after allocation was 443,868 bytes. No change to model detail, actor cap or admission checks.

With only 1,156,572 bytes available, the old 8 KiB rounding discarded one usable page. R2962 and R3026 use this same opening. At 32 slots allow 740 KiB there, leaving 398,812 bytes. For 736 or 740 KiB use a 240 KiB secondary when the stage opening is at least 376 but below 532 KiB. Keep 396 KiB when it fits. R3016 starts with only 1,152,476 bytes. See the [two-page follow-up](#two-extra-pages-for-the-secondary-pool) for the revised 736 KiB route. At 740 / 240 only, a live tabletop item and 27 occupied slots can trigger secondary allocation within the crowded threshold. Applying this early trigger at 736 KiB reduced full stops from 34 to 32 in R3008.

R3026 still dropped to 22 on the initial approach with 34 model admission refusals across the four profiles. The subsequent jump and ten walks held 31–32. All four 792 KiB trials held 31–32 across all three phases.

The controls also include naturally obstructed records 47 in R2956 A, 13 in R2976 D and 41 in R2980 D. Exclude these from direct memory comparisons. The walks check lamp links, heights, power, TV switching and unchanged save data. Repeat on physical hardware, especially the 736 KiB case and 760 KiB with a small secondary.

### Two extra pages for the secondary pool

On the first failed swap in R3016 A at update 3945 the largest free blocks were 95,800 and 93,360 bytes. Neither met the 96,000-byte model admission check. Retiring another piece did not immediately enlarge either opening. The count fell as the game kept trying to restore nearer pieces.

Repeat the same 48-record walk with the 148 KiB stage load and a 396,448-byte opening before the second pool. Use `python tools/check_table_fallbacks.py local --ffmpeg PATH`. The first approach and the repeated walks are separate. The final two columns count missing matrices within three rows and failed model admissions during the ten walks per profile.

| Run | Primary / secondary KiB | Early activation with tabletop | Approach minimum | Walk minimum | Full stops / 40 | Nearby gaps | Refusals |
|---|---|---|---:|---:|---:|---:|---:|
| 3016 | 736 / 240 | No | 24 | 10 | 34 | 392 | 230 |
| 3032 | 736 / 244 | No | 24 | 21 | 40 | 16 | 34 |
| 3034 | 736 / 244 | Yes | 25 | 21 | 40 | 16 | 32 |
| 3028 | 736 / 248 | No | 24 | 31 | 40 | 0 | 0 |
| 3044 | 736 / 248 | Yes | 31 | 31 | 40 | 0 | 0 |
| 3026 | 740 / 240 | Yes | 22 | 31 | 40 | 0 | 0 |
| 3046 | 740 / 248 | Yes | 31 | 31 | 40 | 0 | 0 |

In R3044 and R3046 all eight profiles saw all 48 records over the course of the walks. The 80 stops filled, the powered TV stayed ready and the save snapshots were unchanged. In A, C, U and Y the orange table and dark desk light passed the pixel checks at updates 5669 and 6512. These are two sampled views per recording.

R3030 V had a snowball on paper tiger 39 at update 108. The record never appeared. Including this obstructed profile, the earlier 736 / 248 trial with early activation filled 35 of 40 stops with 577 missing matrices and no model refusals during the walks. Keep the obstruction in the checker and compare to R3044 separately.

Use 248 KiB only for the verified 32-slot router with a 736 or 740 KiB primary and a stage opening of at least 384 but below 532 KiB. This leaves the 128 KiB reserve and 8 KiB allowance at allocation. Keep the previous 240 KiB route from 376 to below 384 KiB and the full secondary from 532 KiB. The new pool uses the same bank switching and equal-distance preference as 240 KiB. Allow early activation with a live tabletop item and at least 27 occupied slots in the crowded band. These trials do not resolve the smaller openings, prove performance on a console or cover the 760 KiB primary under pressure.

### Narrow openings during TV playback

These controls repeat the 48-record comparison with pressure on both the building and stage heaps. The test holds extra native allocations throughout the walk. All four profiles in each run saw all 48 records. All reached both ends and preserved the save snapshots. The TV column counts updates during walks when the powered TV lacked a ready model matrix. It does not track the audio stream.

| Run | Building opening, bytes | Stage opening, bytes | Primary / secondary KiB | Walk minimum | Full stops / 40 | Nearby gaps | TV absent | Refusals |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| 3048 | 1,152,476 | 392,352 | 736 / 240 | 10 | 34 | 392 | 42 | 230 |
| 3050 | 1,152,476 | 388,256 | 736 / 240 | 10 | 34 | 392 | 42 | 230 |
| 3052 | 1,177,052 | 367,776 | 760 / 208 | 14 | 28 | 220 | 84 | 486 |
| 3054 | 1,177,052 | 363,680 | 760 / 204 | 13 | 26 | 160 | 106 | 432 |

A 248 KiB secondary requires 393,216 bytes at allocation with the current allowance and reserve. Neither 736 KiB trial had that opening. At 760 KiB the TV programme also has a separate 20 KiB allowance. Keep the 96,000-byte gate for each incoming model and test both directions before changing how replacements choose a heap.

### Last replacement at 736 KiB

For the 736 / 240 KiB pair, allow the second pool to open in the crowded band when a tabletop piece is already live and at least 27 slots are occupied. Remember the pair when creating the pool. At 31 occupied slots with no pending actor, if **both** openings are at least 96,000 bytes and below 124,672 bytes, choose the larger opening for the incoming piece. A tie uses the primary. Outside that interval keep the normal choice, including reuse of a just-freed bank. This decision uses the existing measurements.

The two changes worked together. In the screening runs, taking the larger opening alone in that band helped R3082 Y but dropped Z to 19. Activating earlier alone had already regressed R3008. With both changes, R3088 A and B held 31–32. R3096 C and D did too with a broader rule, so the full repeat used the narrower one. Keep R3086 Z separate from the 760 KiB comparisons. A snowball occupied paper tiger 31 at update 144.

| Controls → revised | Stage opening | Walk minimum | Full stops | Nearby gaps | TV absent | Model refusals |
|---|---:|---:|---:|---:|---:|---:|
| R3048 → R3128 | 392,352 | 10 → 31 | 34 → 40 | 392 → 0 | 42 → 0 | 230 → 0 |
| R3050 → R3130 | 388,256 | 10 → 31 | 34 → 40 | 392 → 0 | 42 → 0 | 230 → 0 |

Both repeated approaches and camera jumps also held 31–32 without refusals. These tests use 48 saved records, a 32-actor limit, six desk lights on tables and four power patterns per run. They do not establish a minimum for other layouts, especially those without tabletop objects.

### Intermediate building space for tables and TVs

Only a 32-slot layout eligible for the larger TV and tabletop pool can use this step. With a contiguous building opening of 1,200,128 through 1,208,319 bytes, allocate a 784 KiB primary. Use the same 140 KiB switch and equal-distance model preference as 792 KiB with the small secondary pools. Keep the existing 240 KiB secondary when it fits at this step. Only 792 KiB transfers 32 KiB from that pool. The older 760 KiB route still applies below 1,200,128 bytes where eligible.

The comparison held the stage loads from R3052 and R3054 fixed while changing the space available to buildings. The trials with a 780 KiB primary each filled 38 of 40 stops and dipped to 16 active pieces. In R3120 B at update 6101 the largest model openings were 92,888 and 76,976 bytes. Another page made room for the return swap in R3132. The intermediate step costs 24 KiB more than 760 KiB and retains the existing 384 KiB building reserve and page allowance. On the 784 KiB routes the measured opening went from 1,201,628 to 398,812 bytes.

| Run | Primary / secondary KiB | Stage load KiB | Walk minimum | Full stops / 40 | Nearby gaps | TV absent | Refusals |
|---|---|---:|---:|---:|---:|---:|---:|
| 3120 | 780 / 208 | 176 | 16 | 38 | 44 | 30 | 46 |
| 3122 | 780 / 204 | 180 | 16 | 38 | 44 | 30 | 46 |
| 3132 | 784 / 208 | 176 | 31 | 40 | 0 | 0 | 0 |
| 3134 | 784 / 204, obstruction in V | 180 | 15 | 30 | 754 | 27 | 219 |
| 3142 | 784 / 204, repeat | 180 | 31 | 40 | 0 | 0 | 0 |
| 3136 | 784 / 240, missing supports | 148 | 20 | 29 | 3,598 | 20 | 148 |
| 3140 | 784 / 240, repeat | 148 | 31 | 40 | 0 | 0 | 0 |
| 3138 | 784 / 376 | 0 | 31 | 40 | 0 | 0 | 0 |

In R3134 V a snowball occupied record 20 beside the TV at updates 173 and 445. Record 20 never appeared. Avoiding overlap is correct. Other nearby pieces also disappeared during that walk, with 219 model space refusals. A different loading order can change fragmentation. Reproduce with a controlled obstruction before attributing the other losses to the ball alone. Keep the original capture and check it independently of the repeat.

R3136 B lacked records 34 and 35. At update 117 a snowball was visible in the support footprint. R3136 D lacked records 10 and 11. The surface looked empty at 220. The [return view and controlled replay](#restoring-around-tables-blocked-by-snowballs) identified a snowball. Neither capture showed an orphan lamp or changed save. The missing matrix counts include the absent supports and their children. Capture the actual clearance result for each support cell in a repeat.

Run `python tools/check_table_fallbacks.py local --ffmpeg PATH` with the private captures. Check both camera turns at 5669 and 6512 in the southbound copies, all attachment links and heights, power, snapshots and memory floors. The walks do not measure console frame time.

### Restoring around tables blocked by snowballs

**R3136 D identified.** On the northbound approach the snowman lamp hid a snowball. The southbound view at update 3040 shows it directly behind the lamp. At the same support in R3152 D a controlled snowball reproduced the entire sequence through update 4199, including the player coordinates, registered actor and record masks, ready and drawn masks, both model openings and the admission decision each update. R3136 B and R3134 V also matched their controlled counterparts. The separate stage opening can vary. No ground clearance failures appeared in the controlled runs.

In private copies of EUR Welcome amiibo on Azahar, place the first native ball at X 1392 and Z 1200 or 816 to obstruct support 34 or 10. The desk light belongs to the following record. The second test places the ball at X 1264 and Z 1008 on record 20 beside the TV. Move the ball to X 1808 and Z 1040 at update 4200. Keep the second ball outside the lane. Only the diagnostic driver changes the balls. Normal play reads their positions.

Use `python tools/check_obstacle_recovery.py local --ffmpeg PATH`. Four power patterns per case use the 784 KiB primary and 240 KiB secondary for tables or 204 KiB for the TV route. Count rejected restore attempts separately from periodic occupancy checks. The first four walks cover updates 2520–4199, excluding the obstructed records from the nearby count. The next six cover 4200–6719 and include all records. A gap counts one missing matrix within three rows for one update. TV misses count updates without a ready matrix for record 21.

| Walk phase across eight profiles | Minimum active | Nearby gaps | Model refusals | TV misses |
|---|---:|---:|---:|---:|
| R3152 / R3154 blocked | 20 | 0 | 300 | 24 |
| R3184 / R3186 blocked | 18 | 18 | 89 | 0 |
| R3152 / R3154 after clearance | 10 | 379 | 284 | 486 |
| R3184 / R3186 after clearance | 21 | 3 | 37 | 0 |

A tile crossing used to reset all visitor checks. Keep nearby entries until they clear, leave range or the layout changes. Continue checking at most one footprint every three updates, with a faster follow-up after a release. The queue holds four entries and no actor addresses. This cut rejected restore attempts from 792 to 24. All eight routes kept the ball clear and restored all 48 records over the walks. The table and child never separated into an orphan lamp. In B the pair became ready at 4205, one update later than the control. D first returned to the pair at 4389. The three post-clearance gaps came from waiting for support 10 on C immediately after the ball moved.

**Replacement policy.** R3156 / R3158 retained the queue alone. R3160 / R3162 chose the larger opening if both were below 124,672 bytes. R3164 / R3166 did this when either opening fell below that threshold. R3172 / R3174 also opened the tight secondary earlier. Continuing to override the choice unconditionally in R3180 D dropped to 19 and recorded 23 gaps after clearance. R3184 / R3186 repeat the R3172 / R3174 behavior with production guards.

The 784 KiB primary can open the 204 KiB TV fallback below 148 KiB of primary space when at least 27 slots are occupied, a visitor footprint is queued and the retained records exceed capacity. The ordinary admission checks, stage allowance and TV reservation still apply. At the final replacement, with a 204 or 240 KiB secondary and a queued footprint, prefer the larger of two valid openings if either falls below 124,672 bytes. Leave pending actors on their current bank. No live model moves between heaps.

This improves recovery but leaves two issues. The blocked walks had nine short missing-matrix samples each in V and Z where the baseline had none. Table A still dipped to 21 and recorded 36 refusals after release. Check both before expanding this policy. No hardware performance conclusion follows from these private tests.

**Adjacent budgets and clear controls.** With both balls out of the lane, R3188 and R3190 reached 32 actors at all 80 stops. They held 31–32 on the walks with no refusals, nearby gaps or TV misses. The orange support and dark lamp passed the two sampled frame checks on each southbound profile. With no artificial stage pressure, R3192 used 376 KiB. The blocked table walks held at least 30. On release C temporarily dropped to 26 and had six nearby gaps. Neither phase saw a model refusal.

For a 208 KiB secondary the early opening rule alone increased post-clearance gaps from 60 in R3198 to 132 in R3194. Applying both early opening and the new replacement rule in R3200 produced 172. Keep the original choice of heap for 208 KiB and limit early opening to stage space below 364,576 bytes. This is the existing cutoff for 208 KiB plus 128 KiB reserve, 20 KiB for the programme and two block headers. The queue change still applies. The 208 KiB control dipped to 17 after release. See the [return walk fix](#desk-lamp-on-the-return-walk). In the final repeat, R3206 matched the R3198 phases at 208 KiB and R3210 matched R3186 at 204 KiB. All 88 captures passed the recorded expectations, including the known failures.

### Desk lamp on the return walk

**Visible failure on EUR Welcome amiibo.** R3206 U used the 784 / 208 KiB pair with a temporary snowball beside the TV. At update 5679 the largest openings were 94,744 and 93,360 bytes. Both fell short of 96,000 bytes. Occupancy dropped from 32 to 20 as the game tried to admit the next row. The distant table and lamp were missing from the upper right at 5696. The support had appeared by 5705 but the lamp was still missing. The first lamp matrix arrived at 5706. The clear route showed both at the earlier updates.

**Change.** At the creation of the 208 KiB secondary, check for a 784 KiB primary, a queued obstacle and enough space in the primary for a model admission plus a 28 KiB replacement. If all three hold, preserve the larger-opening preference for the lifetime of this bank pair. The packing of the heaps outlasts the obstacle. The decision uses an existing flag and existing free space measurements. It resets when the arena is finalized. Keep the pending request lock, original allocation thresholds and existing rules for all other pool sizes.

At update 96 the first opening was 133,848 bytes on U and Y, compared with 109,272 on V and Z. The change applies only to the first pair. Compare all four copies after the ball moves at update 4200. A gap is one missing nearby matrix per record per update. A TV miss counts a sample without a ready matrix for powered record 21.

| Run | Change | Minimum active | Gaps | Model refusals | TV misses |
|---|---|---:|---:|---:|---:|
| 3206 | Previous behavior | 17 | 60 | 114 | 0 |
| 3222 | Keep preference after any obstruction | 18 | 24 | 110 | 86 |
| 3226 | Apply preference only outside the blocked view after an obstruction | 14 | 112 | 94 | 544 |
| 3230 | Require replacement room at allocation | 31 | 0 | 0 | 0 |
| 3238 | Integrated allocation rule | 31 | 0 | 0 | 0 |

Run `python tools/check_lamp_return.py local --ffmpeg PATH` on the private captures. The checker compares the dark lamp silhouette in the top 29 rows at X 266–293 on U and Y. It requires the failure on both sampled R3206 frames and the lamp on both R3230 and R3238 frames. The recorded player path and pre-clearance measurements match the control in R3238. The checks also cover both heap sizes, TV power, support links, obstruction clearance and save snapshots.

With both balls moved away before the first request, R3240 and R3242 held 31–32 actors during the walks, filled all 80 stops and passed the two sampled visibility checks per southbound copy. The 36-capture audit includes those eight clear controls.

Do not apply this choice to the 204 KiB secondary. R3228 B and D dropped to ten pieces after clearance when trying a different opening rule and the same replacement preference. The unchanged 204 KiB behavior in R3236 matched R3210. There are still nine nearby gaps each on B and D during the obstruction. The 208 KiB walks still dip to 20 with the ball present. The [northbound repeat](#northbound-tv-continuity-with-a-blocked-tile) addresses the four TV readiness misses each in V and Z. These remain separate from the fixed return walk.

### Northbound TV continuity with a blocked tile

R3238 V and Z removed powered TV 21 while trying to admit record 47. At update 3164 the player was near row 39 and the TV was on row 31 outside the camera view. Neither opening (91,380 and 93,360 bytes) met the 96,000-byte check. The TV actor lost its registration and matrix for part of the swap. It returned at 3167 and was ready at 3168. In those captures the programme allocation address and saved switch state did not change. These samples do not establish an audible dropout.

In the 784 KiB primary layout with an obstacle queued, open the tight secondary below 148 KiB of primary space if at least 27 slots are occupied and the retained set exceeds capacity. The 204 KiB option already used that threshold. Apply it to the 208 KiB option only while the last tile movement was northward, where the camera sees a longer approach. Southbound walks keep their previous load order. The reserve, overall model budget and power logic are unchanged.

| Northbound trial | First secondary update | Missing TV updates per walk set | Lowest count during blocked walks |
|---|---:|---:|---:|
| R3238 previous | 96 | 4 | 23 |
| R3246 prefer another equally distant actor | 96 | 4 | 23 |
| R3250 defer retiring powered TV for distant requests | 96 | 3 | 23 |
| R3254 earlier allocation with preference while blocked | 93 | 0 | 31 |
| R3262 earlier allocation with preference retained | 93 | 0 | 31 |
| R3266 integrated repeat | 93 | 0 | 31 |

The two earlier allocation trials used an opening of 150,232 bytes instead of 109,272 bytes. The repeat retained the existing preference for the lifetime of the bank pair. Both southbound profiles kept their original opening of 133,848 bytes at update 96. Their minimum while obstructed is still 20 with 26 refusals each. All four copies held 31–32 during the six walks after clearance.

The same `python tools/check_lamp_return.py local --ffmpeg PATH` command validates the TV and the return lamp together. Compare player coordinates, model counts, saved TV power, matrices, secondary timing and outdoor save snapshots. Inspect the northbound desk lamp at 3560 and the two southbound samples at 5696 and 5705. R3264 matched the previous 204 KiB approach. R3268 and R3270 held 31–32 and filled all 80 clear stops. These tests measure the scripted approaches only. Repeat with other cameras, arbitrary obstacles and hardware.

### Southbound allocation controls

Look at the first southbound route in R3266 U. The secondary opened with 28 slots occupied. After actor 32 loaded, the largest secondary opening was 93,360 bytes. At 3148 the primary fell from 105,176 to 80,600. Neither could then cover another 96,000-byte request. The first failure followed at 3160. The grouping of allocations matters even if the town initially displays all 32 models.

Use the 784 / 208 KiB configuration with record 20 blocked until 4200. Each screening run pairs a southbound starting direction with a northbound one. The minimum column covers all updates during each set of walks. A refusal means a request failed the model space check. A gap counts a missing nearby matrix for one update. Exclude the obstructed piece until release. The northbound controls held 31–32 in R3272–86. Numbers below are for the southbound starting direction.

| Run | Southbound change | Minimum blocked / cleared | Refusals blocked / cleared | Gaps blocked / cleared |
|---|---|---:|---:|---:|
| 3266 | Previous route | 20 / 31 | 26 / 0 | 0 / 0 |
| 3272 | Activate at 26 occupied | 16 / 17 | 61 / 56 | 46 / 27 |
| 3274 | Activate at 27 occupied | 24 / 14 | 40 / 71 | 0 / 132 |
| 3276 | Activate at 29 occupied | 21 / 31 | 36 / 0 | 0 / 0 |
| 3278 | Prefer primary at 30 occupied | 14 / 12 | 45 / 62 | 25 / 93 |
| 3280 | Activate at 27, prefer primary at 29 | 18 / 14 | 49 / 89 | 12 / 102 |
| 3282 | Prefer primary at 29 | 17 / 15 | 39 / 56 | 28 / 72 |
| 3284 | Activate at 27, prefer primary at 30 | 25 / 16 | 12 / 54 | 3 / 70 |
| 3286 | Prefer primary at 31 | 24 / 19 | 14 / 76 | 0 / 27 |

All eight changes were rejected. R3276 avoided nearby gaps but failed five admissions during the initial approach and increased refusals during the blocked walks. Keep the initial approach and post-clearance checks alongside the minimum actor count.

### Equal priorities during blocked walks

In R3266 U, at 3147 the next incoming piece was a customised lamp with a different model from the outgoing piece. It used the remaining large opening. Deferring distant variants reduced refusals on that route, but R3294 Z dropped to ten actors when the delay also applied to plain items. R3302 failed 25 admissions at the camera jump. Neither delay is enabled.

Instead, when walking north or south in the tested 784 / 208 KiB configuration with exactly one queued single-tile footprint and the larger-opening preference active, break exact ties at six tiles or farther in favour of an item with no high-word flags. Compare the original ranks before the tie. A nearer piece keeps its priority. A lone custom piece stays eligible, even if there is no matching replacement. The check runs in the existing search. It does not scan the layout again or change the model, customisation, pose or location. It leaves grouped town entry, the pending queue and the actor limit unchanged.

R3304 and R3306 tested northward motion only. The first missed five admissions in the opposite control. The second interrupted TV readiness on D. R3308 used both directions but started at eight tiles. That case failed 25 requests at the camera jump. R3310 used both directions from six tiles. Both profiles held 31–32 across the approach, jump and walks. In R3322 the result repeated across all four power patterns. R3320 retained the earlier 204 KiB behavior, including nine gaps each in B and D while blocked.

**Multi-tile exception.** R3330 applied the preference when a snowball covered a table. One profile improved, but the row with support 10 on Y recorded 68 gaps after clearance, up from 12 in R3328 C. The table and its child occupy two actor slots and have a different load order. R3334 limited this preference to one single-tile obstruction. The [later wide-table comparison](#a-table-obstructed-after-the-second-heap-opens) tests a separate rule for the return walk. R3328 A reached 12 after clearance. D had 349 TV misses while blocked and 367 after release. Include the blocked support, its attachment and the surrounding pieces in the comparison.

R3334 repeated the single-tile test with the footprint check enabled. Both southbound runs improved from a minimum of 20 active pieces and 26 model refusals each to a minimum of 31 and zero refusals. All four power patterns kept 31–32 active pieces through four blocked and six clear walks each. No nearby model matrices were missing except for the deliberately obstructed item. TV readiness held and the lamp passed the marked frame checks. Those samples cannot establish continuous visibility or audible playback.

R3338 matched R3328 on the wide tables, including the existing failures. The supports returned at updates 4359, 4205, 4204 and 4397. The unobstructed controls R3344 and R3346 completed 80 walks across the two budgets with at least 31 active pieces. All eight isolated save copies were restored unchanged.

Run `python tools/check_southbound.py local --ffmpeg PATH` on the private Azahar captures to repeat the 80 recording comparisons, including rejected trials. Run `python tools/check_lamp_return.py local --ffmpeg PATH` for the previous TV and lamp controls. These results apply to EUR Welcome amiibo in Azahar. Test the same routes on hardware before raising limits.

### A table obstructed after the second heap opens

R3328 used the same 784 / 208 KiB pools for all four approaches. B and C found the snowball at update 7. A and D opened the second pool at 91 and 93 but found the obstacle only at 149 and 169. This left the latter pair using ordinary bank selection even with a table and child waiting.

R3352 selected the larger free block on tight final swaps once the wide obstruction appeared. R3354 enabled that choice from creation instead. Both had the same phase totals on all four routes. B and C were unchanged. On A the minimum after clearance improved from 12 to 20 and nearby matrix gaps fell from 55 to 9. D lost TV readiness on 14 blocked updates and seven later updates, down from 349 and 367. However, its blocked minimum fell from 18 to 17, nearby gaps rose from 12 to 41 and its support and lamp returned at 4400 instead of 4397. Reject both changes in isolation.

R3356 applied the equal-rank preference northbound and R3358 southbound after detecting any wide obstruction. Both interrupted the TV on B. In R3360 the 784 / 208 KiB pair remembers the approach to the first wide obstruction only if it opened without a queue and with room for a replacement. Prefer a plain model in a distant tie on the opposite approach to that same record. Keep the existing single-tile rule. No extra layout scan or change to model data, reserve or admission size is required.

| R3360 route | Blocked minimum | Nearby gaps | Model refusals | TV misses | Clear minimum | Nearby gaps | Model refusals | TV misses | Pair ready |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 24 | 0 | 11 | 0 | 31 | 0 | 0 | 0 | 4363 |
| B | 19 | 16 | 34 | 0 | 20 | 31 | 27 | 0 | 4205 |
| C | 26 | 0 | 15 | 0 | 20 | 12 | 25 | 0 | 4204 |
| D | 19 | 6 | 14 | 12 | 20 | 15 | 33 | 0 | 4396 |

A regained the table and lamp four updates later than R3328 with the player still over five tiles from its anchor. D regained them one update earlier. B and C matched R3328. The four R3362 single-tile controls matched R3334. On D, TV record 21 lost readiness from 3999 through 4010. The recording shows its picture at 3997, an empty space at 4005 and a partially visible set at 4014. The pressure eviction at 3999 followed the removal of record 20. The largest openings were 84,696 and 93,464 bytes. Neither met the 96,000-byte admission requirement.

**Keeping a powered TV resident.** R3364 and R3366 protected a powered TV within the retention radius while an obstruction was queued and fewer than 24 or 30 pieces were active. Both repeated R3360. The queue emptied at 3984 when the player walked out of range. R3368 and R3370 kept that protection after the queue emptied. Both saved the TV but dropped to 16 actors and delayed the table and lamp until 4406. The R3368 recording showed the cost. At 4005 the purple lamp at the lower left disappeared. At 4014 the orange table at the top right disappeared. Neither protection is enabled.

**Remembering the return.** R3372 discarded the approach once the queue emptied. R3374 did that on northbound approaches only. R3372 also changed A’s loading order from 3945 without changing the phase totals. Both gave D a blocked minimum of 17 with 13 nearby gaps, 17 refusals and 14 TV misses. Keep the first approach with its record until the model heaps are detached. It can only affect selection while that same wide piece is the sole queued obstruction.

**Floor models and attachments at equal rank.** In R3360 D the desk lamp on record 43 loaded before the customised lamp on 40. At 3971 the primary opening fell from 109,272 to 84,696 bytes. In R3376 only a plain floor model could break the tie on a southbound return past the obstructed table. An attachment can still load first when closer or when it is the only eligible record. R3378 let only attachments break that tie. D fell back to 41 nearby gaps while blocked and 21 TV misses over the ten walks. Use the floor rule. Leave the northbound and single-tile preferences alone.

In R3376 D the minimum was 30 with the support and its child blocked and 31 after clearance. All ten walks had zero nearby gaps outside the obstruction, zero model refusals and zero missed TV samples. Both pieces were ready at 4389. The recording showed the TV and purple lamp at 4005 and the orange table at 4014. The desk lamp was present at 4366 and 4379. These checks sample the rendered picture. They do not verify uninterrupted sound.

The integrated R3380 D route matched R3376. Against R3328 D the minimum rose from 18 to 30 while blocked and from 16 to 31 after clearance. TV misses fell from 716 to zero over the ten walks. A still had 11 model refusals while blocked but none after clearance. The R3382 single-tile control uses the same build. These tests use isolated EUR Welcome amiibo 1.5 Azahar profiles with the 32-piece override. They do not establish capacity on a physical 3DS.

**Visible gaps in R3380.** On B the desk lamp on record 11 appeared between 3560 and 3576. On C the lamp on record 3 appeared between 6540 and 6549. Both tables were already in view. See the [entry fix](#tables-blocked-during-town-entry). The comparison script checks those failures against R3360 and compares the integrated motion, live sets, matrices and heap openings with the earlier runs.

Run `python tools/check_wide_recovery.py local --ffmpeg PATH` with the private captures. Check activation, first queued update, identical player coordinates, obstruction retries, saved inventory, support links and TV state. A missing matrix does not by itself prove a visible gap.

### Tables blocked during town entry

In R3380, B and C both found a blocked table at update 7. On B, the table at 10 loaded at 3552. By 3553 neither opening (94,992 and 89,264 bytes) met the 96,000-byte minimum for the lamp at 11. It only loaded at 3571. On C, the incoming row starting at 0 had to wait for an opening of 132,264 bytes at 6542. Its desk lamp loaded at 6545. Reproduce with the same two snowballs, 318 building overrides, 48 mixed records, 784 / 208 KiB pools and ten walks. Clear the occupied tile at 4200.

R3384 allowed the second pool from 26 active pieces below 160 KiB. B still opened at 96. C opened at 96 instead of 99. C lost ten admissions during the initial approach, even though its six clear walks had no model refusals. R3386 waited for less than 128 KiB. B opened at 99, C at 102. Their minimum counts after clearance fell to 14 and 11, with 375 and 18 TV misses respectively. Neither threshold was adopted. A and D kept their original opening times in both tests.

**Decision.** R3388–96 tried changing the order of equally ranked pieces while keeping the old pool timing. R3390 B fell to eight actors and departed from the reference path at 5995, so exclude its later results from matched comparisons. R3398–3402 allowed the second pool below 176 KiB from 26 occupied slots. Both directions opened at 93 with 174,808 bytes still free in the primary pool. On a northbound entry keep the original tie order (R3398). On a southbound entry prefer an unflagged item in a distant tie while that record is the sole obstruction (R3400). Applying the preference to both directions caused 15 nearby gaps on B. The integrated change is limited to the crowded 784 KiB primary and the stage range for the 208 KiB TV pool. It keeps the primary and secondary capacities, model admission minimum, stage reserve and model detail unchanged.

| EUR WA 1.5 Azahar | Minimum blocked / clear | Model refusals | Nearby gaps | Pair ready |
|---|---:|---:|---:|---:|
| B before | 19 / 20 | 61 | 47 | 4205 |
| B R3412 | 30 / 30 | 0 | 0 | 4205 |
| C before | 26 / 20 | 40 | 12 | 4204 |
| C R3412 | 30 / 30 | 0 | 3 | 4204 |

Across the 20 walks the TV stayed ready. The three remaining samples were the cleared support itself on C at 4200–4202. Both routes held at least 31 actors from 4203. On B the desk lamp was visible at 3560, 5244 and 6090. On C it was already visible at 6540, before its former appearance at 6549. R3412 A and D matched R3380 throughout, including A's 11 model refusals. R3414 matched all four R3382 single-tile runs.

Run `python tools/check_entry_tables.py local --ffmpeg PATH` for 40 private captures including the rejected trials. It checks opening times, inventory, links, player paths, TV state, matrix gaps, model refusals and the marked lamp frames. The physical 3DS, multiple moving obstructions and other pool sizes still need separate tests.

### Walking south past a blocked table

In R3412 A, 11 failed admissions came from two incoming records. On the second southbound crossing the game tried record 33 four times at 3517–3520. The largest free blocks were 84,696 and 85,168 bytes. Record 37 then failed seven times between 3524 and 3544. After an opening reached 112,808 bytes it loaded at 3545. The active count dipped to 24 but no unblocked model within three rows lost its matrix. The snowball moved at 4200. The table and lamp were ready at 4363, while the player was still over five tiles away.

Use eight copies of the same A save to isolate order from initial power and approach direction. R3416 allowed only floor items to win an exact tie against a distant variant. Its first change was at 3118 when the custom lamp at 8 took precedence over the desk lamp at 11. The minimum after clearance fell to 18. R3418 and R3420 preferred plain models while walking south without a queued obstruction. They delayed restoration until 4390. R3422 and R3424 tested the same preferences walking north without a queue. Neither prevented the shortage. R3426, R3428 and R3430 moved the six-tile cutoff to five, seven and eight. Five repeated the baseline. Seven repeated R3416's phase totals. Eight restored the pair at 4359 but recorded 55 gaps after clearance.

R3432–38 changed ties on either the first or later southbound passes while the table was queued. The first pass changed the minimum to 23 for nine refusals. Later passes left totals unchanged. R3440–46 varied the heap choice for the final slot. Reusing the previous bank with both openings below 124,672 bytes (R3444) removed all 11 walk refusals but introduced ten on the initial approach and dropped to 22 there. R3442 preferred the secondary when the primary was roomy and the secondary tight, introducing nine refusals after the camera jump. Neither tradeoff is acceptable.

R3448–62 kept exact matches first, then varied how to break a tie between equally distant outgoing records. Matching the same base model regardless of customisation left 11 refusals. Prioritising attachments, floor models or records with saved power increased that count to 13. Prioritising a record without saved power (R3460) dropped to 12 active pieces and 199 nearby gaps after clearance. Retain the original outgoing selection.

R3464–78 varied incoming order on distant northbound ties. Preferring attachments before other plain records left 11 refusals. Letting most floor pieces beat attachments reproduced the 18-piece post-clearance minimum. Sorting by item ID in either direction reached 19 and 15 respectively. Extending the preference for either custom records or attachments outside the queue did not improve the minimum.

R3480–94 tested opening the second bank in a crowded southbound view before the obstruction was known. The 160, 176, 184 and 208 KiB triggers all opened at 88 with 162,520 bytes free. These were the same allocation, since the player only then met the movement and density conditions. The camera jump had 27 refusals and the blocked walks had 22 with the existing tie rule. Removing the tie rule increased blocked refusals to 40. Keep the earlier 176 KiB trigger restricted to a known obstruction.

R3496–3502 sent one of the first four loads back to the primary while waiting for a wide obstruction. R3504–10 delayed the second heap until 29 or 30 slots were occupied, with and without the later balancing rule. R3496 and R3508 reduced blocked retries to seven at the cost of four after the camera jump. Both still needed until 4363 to restore the pair. R3498 and R3502 reached 4359, but both lost TV readiness on the clear walks. Reject these changes.

R3512–26 varied the final ties on the northward return. At 3155 in the reference the game released record 32, admitted lamp 3, released 33 and admitted the customised record 0 at 3158. Records 32 and 0 have matching item words. R3518 let the variant precede the attachment and admitted 0 at 3156. The large opening still fell to 84,696 bytes at 3158, this time when admitting lamp 3. This shifted the shortage to other requests and increased blocked refusals to 15.

R3528–42 applied the outgoing preference only while walking north with one queued record. Protecting customised furniture when replacing a piece with a tabletop item increased blocked refusals to 28 and caused seven nearby gaps after clearance. R3544–58 tested the northbound camera cutoff, row lookahead and return preference. None improved the original 11 refusals. R3550 reached 4359 but logged 48 refusals before clearance and 56 after it.

R3560–74 varied the order of distant arrivals during the first southbound obstruction. In R3566 the more distant side of the row won an exact tie. This kept the minimum at 30 during blocked walks but shifted 11 refusals to the initial approach, where the minimum was 21. Preferring the rightmost piece in R3570 or reversing eligible records in R3560 reached 20 during blocked walks.

**Choosing between two successful orders.** R3576–90 combined the preference for plain items with a second choice between equally ranked pieces. R3580 favoured the smaller X coordinate. R3590 preferred an uncustomised attachment on a live table to an equally ranked plain floor model. Both removed all model refusals during the approach, camera jump, four blocked walks and six clear walks. Choose R3590 because it finishes an existing table without depending on which side the table is on.

The rule applies when the 784 / 208 KiB bank pair was opened before the obstruction, the player encountered the wide obstruction walking south and is walking south again with only that same record queued. The existing six-tile distance and exact priority checks apply. A closer piece keeps priority. An attachment with an absent support cannot win. No extra layout scan, allocation, model reduction or save-format change is involved.

**Integrated run.** R3592 A matched R3590 on the same player path. At 3158 the larger opening retained 109,272 bytes instead of falling to 84,696. The minimum rose from 24 to 30 on the four blocked walks. After clearance all six walks held 31–32. There were no model refusals, TV readiness misses or nearby matrix gaps outside the obstructed pair. The table and its attachment were still ready at 4363, four updates later than R3328 but unchanged from R3412. The timing difference remains open. Video checks sampled the TV and desk lamp regions at 3516, 3521, 3544, 3554, 4359 and 4364. These checks cannot establish uninterrupted sound or every frame of visibility.

The three other wide routes and all four single-tile controls matched the earlier traces for motion, live pieces, model openings, matrix and power masks and admission decisions. Across these eight profiles, 80 walks had no model refusals or TV readiness misses. The only nearby gap counted after clearance was support 10 on C at 4200–4202. These are EUR Welcome amiibo 1.5 Azahar observations with the optional 32-piece cap.

Run `python tools/check_south_table.py local --ffmpeg PATH --csv docs/south-table.csv` with the private captures to regenerate the [comparison table](south-table.csv). It includes A's baseline, 88 trials and the integrated repeat. The other seven control pairs are verified separately by the same command. The minimum columns count active actors. Refusals count unsuccessful attempts including retries. Gaps count missing nearby record matrices per update. Pair readiness is the first update after the obstruction clears with both matrices ready.

### Single-tile obstruction with a 204 KiB TV pool

Compare R3186 against the same 48-piece fixture with record 20 blocked by a snowball until 4200. The 784 KiB primary had 150,232 bytes free when the secondary opened at update 93. Northbound profiles V and Z had five model refusals on the first approach, followed by 32 during four blocked walks and nine missing nearby matrices each. Southbound U and Y had six refusals each during the initial approach but none during the walks. Keep the six clear walks and camera jump in every comparison.

R3596–3610 repeated V across the eight isolated profiles. R3596 used the existing plain-item tie rule while the obstruction was queued. At 156 the ordinary order started with the customised lamp on 8. R3596 loaded 9 first, then table 10, its lamp 11 and finally 8. R3602 gave the preference to floor models only, loading 8 before 11. Both avoided the five initial refusals.

R3596 and R3608 kept 31–32 active throughout all four phases. R3602 lost 338 TV samples during the blocked walks despite its clean initial approach. Applying the R3596 preference to southbound U in R3612 produced 51 nearby gaps and eight TV misses after clearance. Limiting it to southward motion in R3616 avoided the gaps but shifted six model refusals to the blocked walks. R3620 achieved clean walks with the same six original approach refusals. Do not count only the final walking segment.

In the original V recording the nine gaps were records 33 and 34 at 3961–3964 and 34 at 3965. The models were entering the bottom edge of the view. These are missing matrix samples. The images alone did not confirm an on-screen disappearance.

R3628–42 tested changing the tie rule after the obstruction left the nearby queue. R3644–58 varied the directions and tried keeping the preference even with an empty queue. None kept all phases clean for U. R3660–74 tested opening the bank at 26, 28 or 29 occupied slots. R3662 and R3666 paired the plain-item rule with 26 and 28 slots respectively. Both held 31–32 across the approach, camera jump and ten walks. Prefer the normal 28-slot opening in this layout. At 96 the primary opening had fallen to 133,848 bytes, below the ordinary 140 KiB threshold. It was unnecessary to force an earlier allocation.

When a single tile is blocked and the player walks south, skip the early allocation for that obstacle. The normal memory checks still run, including an immediate request when the primary falls below the admission minimum. On a northbound approach the existing early allocation still applies. Allow unflagged items to win exact distant ties when using the 784 / 204 KiB pair with one single-tile obstruction in the queue. Keep the wide-table rule at 208 KiB. No extra per-actor storage is used.

**Integrated repeat.** R3676 matched R3666 southbound and R3596 northbound. All four power patterns kept 31–32 active pieces through the approach, camera jump and ten walks each. Across the four approaches and 40 walks, model refusals fell from 86 to zero. During the four blocked walks per profile, missing nearby matrices fell from 18 to zero excluding the obstructed piece. The TV retained registration, power, matrix and readiness. The obstructed piece returned at 4202 or 4280 as before, depending on direction. The two northbound videos retained the desk lamp and showed the cushion and table entering the lower edge. The check uses warm colour contrast against snow because the cream upholstery at dawn can be too yellow for a white-pixel test. No audio comparison was made.

Run `python tools/check_tv_fallback.py local --ffmpeg PATH` to audit 68 captures. These comprise 40 screening trials, four original 204 KiB records, eight previous 208 KiB controls and 16 integrated repeats. R3678 and R3680 matched the single-tile and wide 208 KiB controls respectively, including the three expected samples while the previously blocked support returns. R3682 had no obstruction and completed 40 walks with at least 31 actors and 32 at all stops. The tests cover the EUR Welcome amiibo 1.5 emulator fixture. They do not establish hardware headroom or results on different memory budgets.

### Wide obstructions with a 240 KiB secondary

R3184 combined a 784 KiB primary and a 240 KiB secondary in the same 48-piece town. On A, blocking table 34 also kept lamp 35 out of the active set. The initial approach and camera jump both held 30–32 active pieces. The fourth row of incoming models on the next southbound pass left openings of 80,600 and 89,264 bytes at 3561, below the 96,000-byte admission minimum. There were 11 retries for record 44. After the snowball cleared at 4200, both pieces were ready at 4363. A later northbound crossing hit openings of 94,744 and 93,360 bytes at 5679. The active count eventually dropped to 21 with 36 failed requests after clearance. None of these retries caused a missing matrix within three rows. B had two retries, C had 13 and D had none.

R3684–98 compared eight approaches to ordering distant ties on the same A save. Seven eliminated the retries and retained the same return time. Allowing plain items to win ties only on northward motion (R3686) left five refusals. Preferring plain items in both directions (R3684) kept at least one opening of 109,744 bytes or more throughout the walks. Excluding attachments from that preference (R3690) left as little as 105,176 bytes during the blocked walks. Neither rule changes the 96,000-byte minimum.

R3700–06 tried the distant tie changes with B and C, where the obstacle was already known before opening the second bank. R3700 reduced blocked refusals on C to six but increased those on B to nine. R3702 limited the preference to floor items. This removed blocked refusals on B but delayed the return from 4205 to 4208 and caused 20 refusals on the clear walks. R3706 reached 75 nearby gaps on C after clearance.

R3708–22 kept D's return at 4389. On B and C the second pool now opens at update 93 when a wide support is already waiting, at least 26 slots are occupied, model space is below 176 KiB and the stage can fit 240 KiB but not 256 KiB with reserves. R3724, R3726 and R3728 eliminated the failures. R3728 also lets plain items win distant ties in either direction. The minimum of the larger opening during walks rose from 105,176 to 129,752 bytes on B and from 109,272 to 117,464 on C compared with R3724. Restricting the preference to southward travel in R3730 delayed C to 4208 with 18 subsequent refusals and seven nearby matrix gaps.

R3740 held a snowball in place until 4200. Four 6,720-update traces matched R3684 A, R3728 U and V and R3708 A. Across four blocked and six clear walks per route, model refusals fell from 62 to zero. At least 30 pieces stayed active during blocked walks and at least 31 from 4203 onwards. The table and lamp were ready at 4363, 4205, 4204 and 4389 respectively, unchanged from R3184. C still had three nearby matrix gaps during the first three updates after clearance. The powered TV kept its picture state through the walks.

R3732 and R3734 let snowballs move between scripted positions. On B the first ball crossed the table edge at 2388. The table registered at 2392 and both pieces were ready at 2395. The first ball stopped reporting coordinates on B at 3884, V at 333 and Z at 147. R3742 U lost the first coordinate pair at 3262 despite resetting the position each update. On V and U the single item registered on that update and was ready one update later. Missing coordinates cannot establish a physical crossing time. These runs are separate from fixed comparisons.

R3750 U lost the coordinates at 98 and registered the item at 100. R3712 C and R3718 V had movement after the table returned, at 6099 and 5531 respectively. The daytime repeat R3758 U retained both coordinates and matched R3676 A across all 6,720 updates for player position, occupancy, actor and render masks, both model openings and admission decisions. R3742 V, Y and Z matched the other three 204 KiB controls. All four R3744 routes matched R3592 with 208 KiB. All four unobstructed R3746 walks held at least 31 active with no nearby gaps, TV losses or refusals.

Run `python tools/check_table_fallback.py local --ffmpeg PATH_TO_FFMPEG` against the private traces and captures. The video checks sample the TV and lamp regions on A and the support and lamp on clear U and Y. These measurements cover EUR Welcome amiibo in Azahar. The 760 KiB primary and physical hardware still need separate tests.

### When only 760 KiB fits beside the buildings

R3052 and R3054 used 1,177,052 contiguous building bytes. After reserving the 760 KiB primary, 398,812 bytes remained. The stage opening of 367,776 or 363,680 bytes allowed a 208 or 204 KiB secondary with the TV allowance. Keep the 96,000-byte per-request check on each pool separately.

R3760 and R3762 kept both snowballs away from the saved furniture and tried the 140 KiB switch with equal-distance matching. On A at update 163 the largest aligned openings were 84,696 and 93,360 bytes. Neither accepted the next model. The registry dropped to 22 before the primary opening reached 122,640 bytes at 181. Across the walks, A and C improved from 124 to 11 refusals each, but B and D went from 119 to 201 each. On each of those two routes the powered TV lacked a ready matrix for 686 updates. Reject this change alone.

R3764–70 tried opening before the last primary allocation when the retained set exceeded 32. This worked on A, C, U and Y, opening at 88 and holding 31–32 through the initial approach, camera jump and walks. B, D, V and Z still opened at 93 and fell to 13. R3772 used a live tabletop attachment at 27 occupied slots in place of the retained count. B opened at 84 and A at 88. Both completed all ten stops at 32. Opening at 26 slots instead (R3776 and R3778) cost C and Y ten refusals and one full stop each.

R3774 U and V each stopped after 1,580 pre-route samples. The first unmapped reads were at 0x00614A68 and 0x006F7A60 respectively. Both ended at PC zero with LR 0x00584E44. The driver flushed every 20 rows. The last saved input index was 1579. In the U and V controls R3786 and R3790, the player and obstacle script started at 1598, inside the next batch. The first occupied slot appeared at 1601. The missing final batch prevents ruling out an initial position write in R3774. The same read sites occurred in R2561–64. Keep the launch failures separate from memory comparisons and investigate whether they recur without private driver inputs.

R3784 and R3786 repeated the earlier production rule with both snowballs away from the furniture. The approach, camera jump and walking measurements matched R3052 and R3054 on each profile. R3788 and R3790 used the integrated rule. When a saved TV and attachments qualify for 760 KiB and a 216 KiB offer must shrink to allow for the programme, allow the secondary to open at 27 occupied slots with a live attachment and less than 176 KiB of primary model space. Apply the 140 KiB switch and equal-distance model matching to both resulting sizes. All reserves and the pending-actor checks remain in place.

| Previous → integrated | Secondary | Walk minimum | Full stops | Nearby gaps | TV absent | Refusals |
|---|---:|---:|---:|---:|---:|---:|
| R3784 → R3788 | 208 KiB | 14 → 31 | 28 → 40 | 220 → 0 | 84 → 0 | 486 → 0 |
| R3786 → R3790 | 204 KiB | 13 → 31 | 26 → 40 | 160 → 0 | 106 → 0 | 432 → 0 |

Run `python tools/check_tight_tables.py local --ffmpeg PATH_TO_FFMPEG` on the private captures. Each integrated profile covers 6,720 outdoor updates. Check table and lamp crops at 5669 and 6512 on A, C, U and Y. The TV column counts missing ready matrices during walking. It does not measure sound or frame pacing. Both profiles that failed in R3774 started successfully under the previous and integrated rules. These comparisons cover clear routes in EUR Welcome amiibo on Azahar.

### Winter launch timing and collision records

Run `python tools/check_winter_launch.py local` and `python tools/check_tight_tables.py local` with the private traces. EUR Welcome amiibo 1.5 in Azahar, same 48 records, 318 custom building paths, four saved power combinations per stage load. A–D used 176 KiB pressure and U–Z used 180 KiB when the primary expanded. After automatic town selection the driver left villagers and snowballs alone. Inputs 1500–1659 (zero-based) were written individually. The first route update occurred at 1597 or 1598.

| Runs | Player action | Launches | Peak count at 0x986F10 |
|---|---|---:|---:|
| R3792 and R3794 | Stay at the door | 8 | 7 |
| R3796 and R3798 | Move once to one end of the rows | 8 | 31 |
| R3800 and R3802 | Repeat with collision shape logging | 8 | 31 |
| R3804 and R3806 | Walk to the opposite end and back | 8 | 39 |

At the door the original 536 KiB pool stayed in place. Moving to (1328,720) or (1328,1376) triggered expansion to 760 KiB at route update 3. The stationary trials settled at 24 pieces. During the walks the secondary opened at update 84 going north or 88 going south. All 16 endpoints held 32 pieces. All 28,867 route samples matched the earlier count of seven plus drawn and newly retired records. Inventory, layout recovery and town and building checksums passed. No unmapped access or exception appeared in these logs.

On this executable the calls at 0x614A40, 0x614A64, 0x614A88 and 0x614ABC query 0x986BE0, 0x9870A8, 0x986F10 and 0x986D78 in that order. The call at 0x6F7A5C supplies two shape pointers. A logged return address alone cannot identify which object was invalid. R3800–06 sampled the second list from input 1500 onwards. All four entries stayed 44 bytes apart with mask 0x200, shape at entry +16 and shape type 2. These are input-time observations. They do not rule out an in-frame fault. Keep R3774 open and retain single-update logging for future reproductions. No production collision patch follows from these observations.

### Blocked tables and wandering villagers at 760 KiB

Run `python tools/check_table_visitors.py local --ffmpeg PATH_TO_FFMPEG`. The private driver adds a single position to the normal villager clearance check through update 4199. It covers the table at record 34 or 10 and prevents the lamp above it from loading. Remove the position at 4200. All 32 trials kept both records out while blocked. The test does not create a walking actor. The first 16 trials also left real villagers free to cross the lane. Snowballs remained under game control throughout.

**Natural encounters.** R3808 A and R3810 V opened dialogue after the player pushed Butch and Queenie respectively. Use the recordings at 4320 and 5400. Retain missed stops separately, including seven on A where the player did not return to the table. The checker requires the exact missed endpoints for interrupted routes. Ordinary routes still require all stops. R3810 U also had a snowball on record 32. On four real villager deferrals the nearest sampled position moved outside the 15.5-unit margin before the furniture registered. The nearest actor can change, so this measures the position observed, not individual paths.

| Trial and record | Deferred | First observed clear | Registered | Ready |
|---|---:|---:|---:|---:|
| U 13 | 3059 | 3069 | 3118 | 3119 |
| Y 44 | 5248 | 5269 | 5273 | 5274 |
| Y 45 | 5249 | 5269 | 5275 | 5276 |
| Z 41 | 3137 | 3314 | 3316 | 3317 |

**Visible loss.** In R3808 B at 5667 the primary and secondary openings measured 94,120 and 72,880 bytes. A series of model refusals retired the powered TV. Its ready matrix was absent from 5667 through 5694. Check the dark bezel in the upper screen crop X 142–180, Y 0–32 at 5664, 5670 and 5682. It vanishes in the latter two samples and remains visible in all three on R3788 B. A change to the TV programme can change the picture colours.

**Controlled walks.** R3820–26 moved nearby NPCs out of the lane after update 4. Every route reached all ten endpoints, saw all 48 records and registered no other obstruction. Count gaps within three rows, excluding the intentionally blocked pair through 4199. A gap is a missing model matrix for one record on one update. The TV column counts updates without a ready TV matrix.

| Trial | Secondary KiB | Minimum active | Nearby gaps | Refusals | TV absent |
|---|---:|---:|---:|---:|---:|
| R3820 current | 208 | 11 | 602 | 662 | 138 |
| R3822 current | 204 | 8 | 684 | 710 | 155 |
| R3824 reserve two slots | 208 | 12 | 341 | 322 | 42 |
| R3826 reserve two slots | 204 | 11 | 606 | 488 | 88 |

Neither experiment is enabled. R3816–18 tried earlier allocation, a preference for plain items on distant ties and balancing the final slot. On B this cleared the approach but still left 49 refusals after clearance. R3824–26 counted the waiting pair against the limit while queued. This reduced refusals but left visible-range gaps after the queue emptied. Investigate the sequence of pressure removals after the first failed request, including the initial 93,172 and 81,072 byte openings on R3810 U at 3101. Keep the clear controls and the native 96,000-byte admission minimum.

### Model fragmentation during the TV disappearance

R3828 and R3830 repeated the controlled A, B, U and V visitor routes. The private probe sampled the native free lists under their heap locks. Words 13–14 for primary models, 8–9 for secondary models and 59–60 for the stage contain the sum of free block sizes and the second-largest usable opening after 4 KiB alignment. Words 50–52 retain the native largest openings. These are private measurements. Production does not scan the lists.

| Route | Failed admissions across 6,720 updates | Minimum combined free bytes at a refusal |
|---|---:|---:|
| A | 163 | 230,744 |
| B | 220 | 228,020 |
| U | 176 | 226,648 |
| V | 218 | 223,924 |

All 777 refusals had more than two requests' worth of free bytes across the two heaps. Neither heap had a contiguous 96,000-byte opening. Player positions, actor masks, render and power masks and admission codes matched the corresponding R3820 and R3822 controls. The primary opening differed on one early V sample at update 8. Both model openings and the stage opening matched from 110 through 6719.

On B at 5667, the update when the TV retired, the primary had 440,804 bytes free, split across openings no larger than 94,120 bytes. The runner-up was 93,960 bytes. The secondary had 174,580 bytes free with two openings of 72,880 and 69,016 bytes. The stage had 284,368 bytes free, including separate openings of 154,784 and 103,732 bytes. These are snapshots taken after the update. They do not guarantee the allocator can combine any two blocks.

#### Testing a third model heap

Diagnostic builds only. Reuse the blocked-table routes and verify the initial stage opening after the secondary allocation. Ask the native factory for a 100 KiB locked heap. Reject a failed creation, invalid type, size, parent, nonempty heap, opening below 96,000 bytes or any reduction of the largest stage opening. Destroy rejected candidates immediately. The trial redirects free banks only and keeps the previous selection while a model is pending. The sampled stage opening can fall by the 20 KiB TV programme allocation later. Require at least 128 KiB even then. These runs do not test teardown on house entry, saves or physical hardware.

R3832–34 requested the heap on the first model shortage in the ordinary direction. Only C, with the larger 189,748-byte stage opening, kept the candidate. R3836–38 requested it in reverse. This worked on the seven other profiles with 154,784 bytes available. R3840–42 opened both banks at the first floor piece with a nonzero power field after 16 occupied slots. R3844–46 tried a floor piece with nonzero high item bits instead, using the ordinary direction above 180 KiB and reverse otherwise. Extra snowballs affected R3836 C and R3844 C. Keep their traces but exclude both from the aggregates for their respective experiments.

| Trial | Compared routes | Minimum active during walks | Nearby gaps | Refusals | TV missing updates |
|---|---:|---:|---:|---:|---:|
| R3820–22 current | 8 | 8 | 1,286 | 1,372 | 293 |
| R3832–34 forward | 8 | 8 | 1,327 | 1,398 | 297 |
| R3836–38 reverse | 7 | 14 | 412 | 800 | 844 |
| R3840–42 power field | 8 | 16 | 391 | 728 | 116 |
| R3844–46 high item bits | 7 | 13 | 194 | 496 | 389 |

R3848–50 used the same high-item-bit rule. For settled requests at 27 or more occupied slots with less than 180 KiB in the primary, prefer the secondary when it can fit a whole request. Below 27 slots use the primary if it can fit one. All eight approaches and camera jumps stayed at 30–32 with no missing nearby matrices, TV misses or model refusals. C, D, Y and Z had no refusals in any phase. B restored the pair at 4209 and kept the TV bezel visible at updates 5664, 5670 and 5682. V still lost TV readiness at 4003–4013 and 5689–5960, even with the same initial stage reserve. A and U each recorded 48 refusals before clearance and 14 afterwards. Do not promote this version based on the B video.

Run `python tools/check_model_openings.py local --ffmpeg PATH_TO_FFMPEG` on the private captures. The third-heap trials repurpose words 59 and 60 for the usable opening and two flags indicating an attempt and selection respectively. The checker preserves the previously observed V failure. Future passing builds must keep both the TV state and the visible picture. A count of missing ready matrices alone cannot establish how long the TV was in the camera view.

#### SpareTrial on Azahar

Build with `./build.ps1 -SpareTrial` for the EUR Welcome amiibo emulator profile. This creates `local/SpareTrial.3gx`. Use the isolated PoolTrial setup with `Vapecord/OutdoorLimit.txt` set to 32. The identifying log line starts with `Outdoor pool trial + spare`. The standard and hardware packages do not request this heap. The measurements here use the private route driver, which also applies memory pressure. Installing the standalone build does not create a blocked tile or force allocations.

R3852–54 kept the R3848 switching rule and let plain items win distant ties during movement when a visitor was blocking restoration. On V the green TV programme was visible at 5682 and 5693. R3850 V lost it at the latter sample. On Y a second snowball blocked record 40 at 179. There were ten later model refusals on Y starting at 6522. The measurements cannot establish whether the snowball caused them. R3856–58 repeated all eight without another obstruction. R3860–62 left the table clear. R3864–66 tried the switch and tie changes using only two model heaps. They still had 342 refusals during the walks and dropped to 14 active pieces.

The integrated R3868–70 trial only starts early for a 760 KiB primary with a tight 216 KiB offer in the TV reserve band, at least 16 occupied slots and an incoming floor item with high item bits. It reverts to normal allocation timing if the spare cannot be retained. The tie change only applies once the spare exists. C and Y therefore opened at 81 instead of 90. The host tests check the eligibility boundaries, pending selection, live bank ownership and restoring three owners for destruction.

| Controlled walks | Minimum active | Nearby gaps | Model refusals | TV missing updates |
|---|---:|---:|---:|---:|
| R3820–22 previous two heaps | 8 | 1,286 | 1,372 | 293 |
| R3848–50 before tie change | 15 | 89 | 211 | 283 |
| R3856–58 prototype repeat | 30 | 6 | 0 | 0 |
| R3868–70 integrated trial | 30 | 6 | 0 | 0 |

R3872–74 repeated the clear controls with the integrated trial. All 80 stops reached 32 active pieces. The minimum while walking was 31 with no missing nearby matrices, TV readiness losses or model refusals. The TV bezel check also passed on the obstructed R3868 B at 5664, 5670 and 5682.

On the blocked routes C and Y each had three nearby matrix gaps at clearance. The pair was ready at 4363, 4205, 4204 and 4389 on A–D and U, V, Y, Z respectively. Check single-tile and simultaneous obstructions and resolve the return failures below before considering hardware. The reserve check covers the largest opening at allocation. It does not guarantee future capacity for every stage request.

#### SpareTrial after saving

The [trace checker](../tools/check_spare_saves.py) reads 57 private EUR WA Azahar launches with 48 saved records, six table lamps, a switched TV and 318 building overrides. The 760 KiB primary ran beside a 208 or 204 KiB secondary and a 100 KiB spare under forced pressure. All eight cases use the same game revision.

- R3876–83 and R3896–98 produced eight Save and Quit and sixteen Save and Continue snapshots. All retained the previous layout, the exact generation 43 update with TV power, matching checksums, pockets and dresser contents. Sixteen cold starts preserved both layout files. On R3883 Y a snowball blocked table 34 and lamp 35 stayed absent with it. R3899 Y reopened that same save with the footprint clear and restored all six pairs.
- R3884–86 made two house round trips per case. All 24 outdoor visits kept at least 31 active pieces without a model refusal from updates 110 through 809. Across 16 house entries and 24 save exits the finalizer saw all three owners each time. Stage allocation count fell by seven and structure count by one. These counts alone cannot exclude leaks.
- R3888–90 deliberately allocated the spare from the opposite end. All eight rejected it once, restored the largest stage opening to 367,776 or 363,680 bytes and later loaded the normal secondary. All six lamps attached.

**Original failure after Save and Continue.** R3880–82 repositioned the player after returning. Seven cases dropped to 18 or 20 active pieces. R3896–98 removed the forced moves after return and walked four legs from the saved position. A, C, U and Y held at least 31 pieces without refusals. B, D, V and Z each fell to 13 on leg three with 26 model refusals across the walk. TV record 21 lost its ready matrix on updates 1090–1104 while power remained 2. All eight ended at 32. The checker records this failure for comparison. It does not establish screen visibility at that distance.

R3912–14 reversed only the stick direction after saving. The failures followed the north-first route across all four power combinations and both secondary sizes. Each south-first run stayed at 31–32 pieces. On R3896 B, the largest openings at update 1059 were 88,792, 80,816 and 60,096 bytes. None met the native 96,000-byte model check. Further removals did not enlarge those openings until update 1094. Test alternate packing without lowering the admission limit.

#### North-first return experiments

Run `python tools/check_spare_saves.py local` for 65 reference launches and 17 integrated returns. Each failed north-first walk had 51 missing nearby piece samples in 1,680 updates, counting missing matrices within three rows. Each south-first control had zero. Use `--experiment 3928` with the private logs to report an experimental group of eight instead. Each line lists minimum active count, missing nearby samples, model refusals and updates without the ready TV matrix, then obstruction codes and final count. The experiment checks the saved files independently. Completing the report does not imply the walk passed.

- R3928–30 tried switching at 120, 140, 160 and 180 KiB respectively on A–D and U, V, Y, Z. At 120 and 140 the minimum was 14 with 22 nearby misses on each route. At 160 C stayed at 31–32, but Y fell to 23 with 12 refusals. D repeated the drop to 13. Exclude Z from clear comparisons because record 13 was obstructed.
- R3944–46 tried breaking distant ties on clear walks. Prefer a plain model, a plain floor model, a plain tabletop model or a plain model only when heading north, respectively. Only Z passed. D had 191 updates without a ready TV matrix with the same north-only preference. Keep the original ordering.

R3960–62 changed the occupied count for switching pools from 27 to 24, 25, 26 or 28. The first three still fell to 13 in both sizes. At 28, D passed but Z fell to 23. In R3976–78 the last replacement at 31 occupied slots tried the larger opening, the smaller opening, the pool that just freed a bank, or the larger opening only when one was tight. Only reusing the released bank passed at both sizes. The other three fell to 18, 19 and 18 pieces respectively in the 208 KiB case.

R4008–10 integrated reuse into the spare trial for all four power settings. When both ordinary pools meet the 96,000-byte check, compare the previous and current bank bitmaps. A newly free secondary bank favours the secondary. A newly free primary or spare favours the primary. Without a new vacancy keep the existing choice. A qualifying customized piece can still use the spare first. Pending actors keep their pool. R4024–26 reversed the route. Y had a person at record 8 on entry and stopped at Z 1369 on the second leg, outside the four-unit tolerance around 1376. R4042 repeated Y on a clear route. Keep the interrupted run separate.

| Save and Continue, four legs per walk | Walks | Minimum active | Nearby gaps | Model refusals | TV missing updates |
|---|---:|---:|---:|---:|---:|
| Original north first | 8 | 13 | 408 | 208 | 120 |
| Original south first | 8 | 31 | 0 | 0 | 0 |
| Reuse north first | 8 | 31 | 0 | 0 | 0 |
| Reuse south first | 8 | 31 | 0 | 0 | 0 |

All 16 clear walks with reuse ended at 32. Each saved file passed the pocket, dresser, layout and TV power checks, including the interrupted run. The tests cover this particular 48-record route under forced pressure. The spare remains disabled on hardware. The earlier forced jumps need a separate retest.

R4000–02 replayed the longer blocked-table controls with reuse. The table and lamp returned at the same updates as R3868–70. The six nearby gaps at clearance remained. R4004–06 repeated the clear route with 31–32 active pieces, all 80 stops at 32, no nearby gaps, no model refusals and no missing TV updates. Use `python tools/check_model_openings.py local` to check the saved traces. These are actor and matrix checks. They do not measure physical frame delivery or the TV audio mix.

#### Ten legs after saving

R4072–74 used ten 420-update legs from the saved position in the same EUR WA trial. The checker follows ready lamps from update 110 to 4199. R4076 repeated C with the TV tile clear. The eight clear walks reached 32 pieces at each of 80 stops, with at least 31 active, no nearby matrix gaps, no model refusals and no missing TV updates.

In C a snowball blocked TV record 21 before A. The TV stayed off. Both layout files and inventories matched the original fixture. The recovery journal retained generation 42 with the new town stamp. The TV first became ready at return update 911. The third leg had 31 model refusals, a drop to 19 active pieces and another TV absence on updates 1065–1090. Legs five through ten were clear. Reproduce this separate obstruction before calling the route reliable with snowballs.

#### Forced jumps after saving

R4056–58 deliberately changed the player's position from the middle of the preloaded layout to one end, walked the full row, jumped back to the TV at 420 and moved back to the middle at 670. The earlier four-leg fix did not prevent losses on these jumps. Seven unobstructed returns fell to 18–20 actors with 12–15 refusals per run during updates 110–809. A also had a snowball on record 24. Keep this artificial stress test separate from ordinary walking.

R4136–38 gave replacements priority after freeing one distant slot. Southbound walks stayed at 30–32 with one refusal each and no TV gaps. Northbound walks still fell to 18 with 16 missing TV updates each. This change remains diagnostic only.

R4154 tested two to five vacancies in the 204 KiB northbound case. Two kept at least 31 pieces without refusals or nearby gaps. Three and four fell to 15 and five fell to 21. Southbound with 208 KiB, R4168 tried two, three and five and fell to 14, 21 and 18 respectively. R4186 and R4200 used distance ordering after entry with one, two, four and eight vacancies. Only the northbound two-slot case avoided refusals. These are screening runs with different power settings, not a full cross-comparison.

R4216–18 screened a directional rule. R4232–34 changed the stick input without changing the starting end, so exclude those runs. R4248–50 used the integrated rule. R4264–66 reversed both the position and the stick. A person blocked table 34 at the start of R4266 Z, the pair became ready at 155 and the later crossing fell to 17 with 17 missing TV updates. Count that interruption separately and use R4270 Z for the clear crossing.

In SpareTrial only, when the player has jumped vertically and a replacement is ready to request, stop removing distant actors once there is one vacancy for a southern victim or two for a northern one. Preserve the original walk, entry and memory checks. The rule is based on the measured packing of these rows. Other layouts may differ.

- During updates 0–109 the 16 clear integrated runs kept at least 30 active, up from 24 in the original clear cases. Newly approached models still took time to draw. Missing nearby samples fell from 124 per clear jump to 77–103.
- During updates 110–809 all eight southbound crossings kept at least 30 active, with seven refusals in total and no missing TV or nearby samples. Five northbound crossings stayed at 31–32. Three fell to 18 with 15 refusals and 16 missing TV updates each. The earlier R4216 D also fell to 18 despite following the same positions as B. The first difference in the sampled primary opening appeared at 183. Check why it sometimes falls from 121,560 to 105,176 bytes there before treating this as resolved.

Run `python tools/check_spare_saves.py local` for the 180 private transition traces. Expected failures are checked separately. No diagnostic inputs are part of the standalone build.

#### Northbound memory after a jump

R4280–82 compared one to four polls between a matching retirement and the next restore attempt on the northbound walk. D still fell to 18 with 14 model refusals. R4296–98 used the original delay and all eight passed. Do not add a fixed pause. The private driver samples free blocks under the native heap lock. The plugin does not scan the free list.

R4328–30 and R4344–46 added the preload interval after Save and Continue. Although the loader can issue four requests, these routes added at most one actor per sampled update. On R4344 A and B, the same primary heap and record order first produced different free lists on the third actor, record 12. At preload sample 90, A still had 740,508 free bytes and B had 724,040. At 92 B had 128 more free bytes. By the start of the walk the largest aligned opening was identical at 174,808 bytes. That measurement alone cannot predict the next replacement. These observations identify the timing of the difference, not the thread responsible.

On R4280 D the second opening measured 10,368 bytes before replacing exotic lamp 36 with another copy at 4. The largest opening fell by 16,384 bytes, then to 84,696 after the next replacement. On R4282 Z the second opening had 14,592 bytes and the largest stayed at 121,560 through that lamp replacement. The later 101,080 bytes still met the unchanged 96,000-byte check. R4312–14 screened four ways to order equal-distance records. Loading from the east passed on A and U, including U with the alternate free list. A snowball on record 34 interrupted V.

R4344–46 tried the easternmost eligible record first on all eight northbound jumps. R4360–62 applied this order only after the spare trial refilled a distant row north of the player. A turn south, lateral movement or a waiting visitor cancels that preference. It applies only at equal priority at least six tiles away and keeps the support requirement. Record order on the row containing the lamp changed from 4–7 to 7–4, moving the lamp behind the other three requests. All eight integrated runs kept 31–32 active during updates 110–809 with zero nearby gaps, model refusals or missing TV updates. The earlier screening run included both observed preload layouts. The integrated run saw only the more common layout. Recheck under additional pressure before expanding the trial.

#### Two blocked tables

R4104–06 and R4120–22 used two controlled visitor positions at the centres of tiles on separate wide tables, 128 world units apart. They exercise the plugin's normal occupancy checks. They do not model two independently walking villagers. Both records reached the deferral queue together. Neither table nor its lamp appeared while blocked. Every route eventually saw all 48 records ready with matrices. The [checker](../tools/check_dual_tables.py) excludes the blocked pairs from nearby gap counts only until their own clearance. Each row below combines eight walks.

| Waiting period | Minimum active | Nearby gaps | Model refusals | Missing TV updates |
|---|---:|---:|---:|---:|
| Both blocked, 2520–4199, either schedule | 20 | 0 | 134 | 0 |
| Both cleared together, 4200–6719 | 16 | 192 | 159 | 40 |
| Only outer cleared, 4200–4619 | 17 | 35 | 87 | 20 |
| Inner cleared later, 4620–6719 | 15 | 205 | 102 | 0 |

The first refusals preceded either clearance. C and Y dropped to 16 after simultaneous clearance. A and U dropped to 15 when the second pair cleared later. Both schedules preserved the saved files and power checks. Treat the temporary losses as open defects. Run `python tools/check_dual_tables.py local` to compare the private recordings.

R4376–78 repeated simultaneous clearance with the northbound fix. All pairs returned. D began with 31 active instead of 28 during the first approach. It then had 57 refusals during the walk instead of eight, and the inner pair returned at 4305 instead of 4302. No other case changed its phase measurements. The trace does not establish the cause of that variation. R4392–94 repeated staggered clearance with the same results as R4120–22.

R4408–10 experimentally gave eastern records priority while both visitor positions were queued. D and Z fell to 13 with 22 missing TV updates each after clearance. A snowball blocked record 26 on A beyond the simulated clearance. Exclude A from the comparison. Do not extend the new rule to occupied rows.

#### Reserving space for two blocked tables

These EUR WA Azahar diagnostics are excluded from the gameplay build. The [dual-table checker](../tools/check_dual_tables.py) checks both footprints on every update, validates links, power, inventory and reserve sizes, and separates overlapping snowball observations from the controlled comparisons.

- R4440–42 removed the preference for plain items when both visitor positions were queued. The eight simultaneous-clearance walks had 364 model refusals and 110 missing TV updates against 293 and 40 in R4104–06. Keep the original preference.
- R4472–74 stopped admitting pieces beyond six tiles while two positions were queued and at least 30 pieces were active. Six comparable walks still fell to 16 with 350 refusals. Snowballs blocked records 0 and 38 throughout B and Z respectively. Reject the distance restriction.
- R4504–06 and R4520–22 tried the spare for any pending-free request when both other pools had less than 96,000 contiguous bytes. No sampled refusal had a full opening in the spare. Exclude A from the first set because a snowball occupied record 31 and V from the second because another blocked table 18 until 2764. Seven simultaneous-clearance walks still fell to 16. With staggered clearance, A and U improved from 15 to 26 after the second clearance and had no nearby gaps in that interval. C and Y still had 54 each. Keep this fallback experimental. The two improved routes do not demonstrate a general fix.

R4536–38 kept that fallback but delayed further removals for requests six or more tiles away after a model refusal. The simultaneous-clearance walks produced 646 refused updates and dropped to 14 active pieces. With staggered clearance R4552 C left the intended column and missed the first stop. Exclude it. R4554 Y dropped to 13 and missed the TV for 375 walking updates. Reject the delay. A refused update can repeat a pending request, so count these separately from missing actors.

#### An extra primary page for blocked tables

R4568–70 tested 764 KiB in the same 1,177,052-byte opening that normally selects 760 KiB. That left 394,716 bytes after allocation. It covered the 384 KiB structure reserve but did not include the full pre-allocation page allowance. This diagnostic sizing is excluded from SpareTrial. A snowball obstructed record 15 until 4519 on V. The other seven walks had 23 nearby gaps, 115 model refusals and no TV misses.

R4600–02 reduced the artificial building pressure by one page. With a 1,181,148-byte opening and the 764 KiB pool, the same 398,812 bytes remained as in the original test. Both secondary sizes retained the existing TV reserve and 96,000-byte admission check. Across eight walks simultaneous clearance gave 140 refusals, 23 nearby gaps and no missing TV updates. Minimum active rose from 16 to 20 against R4104–06. The difference in available structure space matters. These measurements do not apply to towns still restricted to 760 KiB.

R4640–42 reproduced the 764 KiB measurements. R4672–74 kept the same initial structure opening and used 760 KiB. Refusals rose to 293, with 192 nearby gaps and 40 missing TV updates. All eight matched pairs had identical player coordinates for the first seven complete legs. The approach diverged slightly on later legs. Over those seven matched legs, the extra page reduced nearby gaps from 152 to 23, refusals from 232 to 131 and missing TV updates from 20 to zero.

R4656–58 sent both directions but all ten stop samples in each run had the same position. The initial approach worked. The cause is unverified. Exclude all eight from walking totals. R4688–90 repeated the 760 KiB staggered control at the same building pressure and matched R4120–22. R4712–14 repeated 764 KiB with additional input and action telemetry and reached all endpoints. A and U each fell to 12 active. TV record 21 was missing for 364 updates on each, including updates 5246–5609 on A. At 5245 the spare opening on A was 101,056 bytes. The regular banks were below 96,000 bytes and the pending request was for a plain piece.

R4744–46 let a plain model use the spare when both regular pools were below 96,000 bytes. A pending allocation stays on the selected pool. Across eight staggered walks, nearby gaps fell from 240 to 32 and refused updates from 323 to 184 against the 760 KiB control. Missing TV updates increased from 20 to 40, although this was much better than 752 with the extra page alone. Waiting until at most 16 pieces were active in R4776–78 made this worse. A and U each lost the TV for 379 updates after clearance. Reject that threshold.

The integrated SpareTrial selects 764 KiB only for initial structure openings from 1,179,648 through 1,200,127 bytes. Only this step enables the additional fallback. R4792–94 reproduced the simultaneous results and matched the R4672–74 positions for the first seven legs. R4808–10 reproduced the staggered results. Each row covers eight walks with 48 records. Gaps count missing nearby pieces per update. TV misses count updates without both draw and readiness for record 21.

| Clearance | Primary and routing | Minimum active | Nearby gaps | Refused updates | TV misses |
|---|---|---:|---:|---:|---:|
| Together | 760 KiB control | 16 | 192 | 293 | 40 |
| Together | 764 KiB with fallback | 20 | 23 | 140 | 0 |
| Staggered | 760 KiB control | 15 | 240 | 323 | 20 |
| Staggered | 764 KiB with fallback | 16 | 32 | 184 | 40 |

C and Y each missed 12 TV updates between clearances. A and U each missed eight after the second clearance. No refusal coincided with a spare opening of at least 96,000 bytes on these 16 walks. Check the TV eviction decision at both transitions before enabling this outside SpareTrial. Standard and Hardware32 builds remain unchanged.

#### Powered TV eviction on staggered clearance

R4744–46 and R4808–10 reproduced the same four removals. In C and Y the request for record 39 encountered a full model pool at 4410. In A and U record 46 hit the same condition at 5269. In each case the loader explicitly retired powered desktop TV 21. Its live bit fell on that update. The checker requires both a draw and ready state before ending the missing interval.

R4812–14 excluded powered TVs within eight tiles from victim selection. The missing TV count fell from 40 to 22 but nearby gaps rose from 32 to 514. C and Y dropped to 11 active pieces. Reject this policy. All eight traces retained their saved layouts.

R4816–18 increased the primary heap to 765 KiB in the same 1,181,148-byte opening. The requested size still left the full 384 KiB reserve and page allowance. The 4 KiB-aligned largest-block query again reported 398,812 bytes. This query does not measure total free memory. All eight walks reproduced the 764 KiB phase results including the four exact removal and recovery intervals. Reject the extra allocation.

The first TV admission was at update 34 on A with the secondary pool already open and at update 28 on C before it opened. Next compare where the game allocates the TV and the surrounding models, and which adjacent releases create usable space. Keep the 96,000-byte admission check.

#### Bank lifetime during the staggered walk

R4820–22 reproduced the four losses. Its first diagnostic looked up a model allocator using the actor table index. That association is unreliable. On A, record 4 appeared to change pools at update 154 even though it stayed live. Discard those pool assignments.

R4840–42 recorded the native allocation bitmap and allocator pointers directly. In the private route trace words 45–47 use two bits per native bank in ascending order. Zero is unused, one is primary, two is secondary and three is spare. Word 30 is the manager allocation count. Word 49 records the secondary selection, overridden by bit 1 in word 60 for the spare. These fields apply only to the bitmap diagnostic. Run `python tools/check_dual_tables.py local` with the private traces.

For all eight walks the new bank appeared on the admission update and the old bank disappeared one update after retirement. The checker pairs a single admission with its new bank, verifies the selected pool, rejects pool changes while allocated and checks every release against the prior retirement. This proves the timing on these samples. It does not locate individual allocations within a heap.

On C the largest primary opening was 77,100 bytes at 4409. Record 20's bank released at 4410 and the opening reached 95,916 bytes, still 84 bytes short. TV 21 retired at 4410 and its bank released at 4411 with 118,440 bytes reported. On A the opening stayed at 84,696 bytes through the release of the TV bank at 5270. It reached 96,272 bytes on the next update when record 23's bank released. These are aligned openings sampled after the update, not total free bytes.

R4844–46 reserved the spare strictly for overflow. Both regular openings had to fall below 96,000 bytes before a customized floor model could use it. Across eight staggered walks nearby gaps rose from 32 to 434, refused updates from 184 to 764, and TV misses from 40 to 559. V alone had 463 missing TV updates after both visitors cleared. Reject this restriction. Keep the early option for customized floor pieces.

R4852–54 let another eligible piece without a saved on state replace a powered TV as the removal candidate at equal distance. All four TV removals shifted one update later. A and U each regained one TV update. C and Y still lost 12 each and their minimum active counts fell from 16 to 15. The eight walks had 34 nearby gaps, 186 refused updates and 38 TV misses. Reject this tie preference. All four groups R4820–22, R4840–42, R4844–46 and R4852–54 passed the independent saved-file checks. Neither alternate policy is in gameplay builds.

#### Free blocks around the TV

R4872–74 added locked snapshots of the primary free list to the eight staggered walks. The diagnostic writes a separate Hp file after unlocking. Each little-endian frame has four unsigned 32-bit words for update, heap base modulo 4096, heap size and free-block count, then offset and length pairs for free payloads. The verifier checks bounds, header spacing and the native aligned opening at every sample from 4370–4425 and 5240–5285. Gameplay builds do not walk this list.

| Profiles | Update | Free bytes | Largest aligned opening | Payload range producing it, end excluded |
|---|---:|---:|---:|---|
| C and Y | 4409 | 474,060 | 77,100 | 311496–389716 |
| C and Y | 4410 | 492,876 | 95,916 | 311496–408532 |
| C and Y | 4411 | 494,652 | 118,440 | 311496–431056 |
| A and U | 5269 | 331,220 | 84,696 | 694328–782336 |
| A and U | 5270 | 353,760 | 84,696 | 694328–782336 |
| A and U | 5271 | 352,444 | 96,272 | 438736–535864 |

On C and Y, record 20's release extended one block to 97,036 raw bytes. The required alignment consumed 1,120 bytes. The block crossed 96,000 usable bytes only after TV 21 released. On A and U, the TV release coincided with a separate 70,900-byte aligned opening at payload 438736–510492. Record 23's release extended that opening by 25,372 bytes. Update 5271 also admitted record 46. These samples establish timing and adjacency of free regions. They do not assign every allocation in those regions to an individual model.

R4876–78 gave plain floor pieces priority over plain tabletop items when breaking a tie with a customized piece on the southbound approach with one visitor still waiting. The outer pair came back two updates later on A and U. All eight walks combined still had 32 nearby gaps, 184 refusals and 40 missing TV updates. Reject this tie change.

R4880–82 selected the secondary pool at 26 occupied slots when it had the larger opening and could admit the model. Pending requests retained their pool and the spare still took precedence. The minimum active count improved from 16 to 18. Through the first clearance the trial reduced gaps from 32 to 10. After both tables cleared, gaps increased from zero to 30. Overall refusals rose from 184 to 228 and TV misses from 40 to 41. Reject the earlier switch. All 24 walks in this section passed the saved-file and bank checks, and all 2,448 primary snapshots matched the native opening. No gameplay package changed.

#### Distant model ordering and input isolation

The native heap query compares raw payload sizes among blocks that fit at least four bytes after alignment. Ties keep list order. The verifier now checks that query separately from the best aligned opening. Both values agreed on all 2,448 snapshots from R4872–82. This agreement is specific to these captures. The R2510 walk above had six differences. Preserve the 96,000-byte aligned admission check.

R4884–86 tried sorting equally ranked distant groups by ascending base item ID at rest. Exclude these eight walks. The pre-script button word included Start on every profile between updates 2418 and 3285. No test command sent Start. Positions then repeated for at least nine stops. The source of the input is unknown. The layout and native save files passed recovery checks. This does not establish the cause of the earlier R4656–58 interruption.

For the repeat, the private driver stores raw held buttons in word 31 and clears held, pressed, released and stick state before supplying its scripted controls. Word 16 must be clear before test input. This affects only the isolated driver. The gameplay plugin continues to accept ordinary player input.

R4908–10 completed the isolated repeat. At equal distance rank beyond six tiles, the trial sorted by the base model ID while stationary. A and U admitted records 18, 19, 16, 17 instead of 16 through 19. A, C, U and Y all admitted 20, 22, 23, 21 instead of 20 through 23. All four kept TV 21 through the ten legs. New TV losses appeared on D, V and Z. The eight walks reached 159 nearby gaps and 66 missing TV updates. Reject the bidirectional rule.

R4916–18 limited model sorting to tied records on the same row south of the stationary player in the 764 KiB trial. Northbound starts retained their original admission order at first. At update 432, after the scripted relocation to the centre, they loaded 38 instead of 37 with 31 slots occupied. Totals were 156 nearby gaps, 304 refusals and 60 TV misses. Reject sorting at all occupancy levels.

R4940–42 used the southern tie rule below 27 occupied slots, the normal secondary switch point. A snowball held table 18 and its child 19 out of B. Exclude B from the seven comparable walks. R4944–46 repeated the same build with all eight routes clear of extra obstructions. TV misses fell from 40 to zero and refused updates from 184 to 166 relative to R4872–74. Nearby gaps rose from 32 to 46. The additional seven updates each on C and Y affected tabletop record 3, three rows away at updates 6537–6543. Only 29 pieces were live at their final sampled stop instead of 32.

#### Keeping the TV drawn during clearance

In the first 764 KiB ordering trial, a stationary grouped restore below 27 active pieces now compares base item IDs for equally ranked candidates on the same southern row beyond six tiles. Tabletop children use the table's ID and still require their support. On a full northbound walk with no queued visitors, a last sampled model opening below 100 KiB favours a plain item over a customized item at equal rank from six tiles out. The existing northbound jump rule takes precedence. The earlier snapshot affects ordering only. Admission still checks current space. Neither change scans the heap or adds a per-frame allocation.

R4948–50 tested this combination on staggered clearance. R4920–22 used the same diagnostic binary on simultaneous clearance. The numbers are totals over eight walks per schedule, excluding the two deliberately blocked pairs while blocked. A TV miss is a sample without both a draw and ready state for powered TV 21. It does not measure sound continuity or visible pixels.

| Schedule | Ordering | Minimum active | Nearby gaps | Refused updates | TV misses |
|---|---|---:|---:|---:|---:|
| Together | R4792 | 20 | 23 | 140 | 0 |
| Together | R4920 | 20 | 23 | 136 | 0 |
| Staggered | R4872 | 16 | 32 | 184 | 40 |
| Staggered | R4948 | 16 | 46 | 180 | 0 |

All 16 walks reached 32 active pieces at the final stop. In C and Y the seven extra missing samples shifted from tabletop item 3 to item 11, now at 5659–5665 three rows away. The staggered change therefore remains experimental. Repeat with other TVs, seats and moving villagers before widening its scope. Standard and Hardware32 builds keep their previous policy.

R4972–74 preferred the easternmost model instead of a plain piece in that tight northbound case. After the second clearance, the eight walks had 290 nearby gaps and 59 missing TV updates. Reject this alternative.

#### Keeping the same request after retirement

R4948–50 used the plain-item preference only when all 32 slots were full. On C at 5641, record 9 won the tie. The loader removed record 41, leaving 31 occupied slots. At 5642 the preference switched off and record 8 took its place in the queue. The primary opening fell from 98,448 to 73,872 bytes. The seven missing samples for lamp 11 followed at 5659–5665. Across the eight staggered walks the requested index changed 12 times between a full-registry retirement and the next poll. R4920–22 had 20 changes on simultaneous clearance.

R4976–78 kept the same preference with 31 slots occupied. None of the eight staggered walks changed the requested index on those consecutive polls. Refused updates fell from 180 to 162 and nearby gaps from 46 to 42. TV 21 stayed ready and drawn. On C and Y, lamp 11 returned on time but lamp 3 missed five samples at 6537–6541. On C the primary opening was 94,352 bytes when record 1 loaded through the secondary at 6520. The opening saved for ordering then described the secondary, even though the primary remained short.

R4984–86 repeated the 31-slot preference with simultaneous clearance. The 20 request changes fell to zero, with the same 23 nearby gaps and 136 refusals. However, R4976 C and R4978 Y both finished at 30 active pieces, so this policy alone is insufficient.

R5000–02 remembered a primary opening below 96,000 bytes while the secondary pool was selected. A snowball blocked record 22 on Y. R5006 repeated Y without that obstruction. All seven clear walks and the Y retry avoided nearby misses after the second clearance. C and Y both finished with only 27 pieces, including the final observation at 6719. Reject the rule. R4988–90 checked the same policy in the simultaneous case on seven profiles while Y ran the separate staggered retry.

R5012–14 tried staying in the secondary pool after a secondary admission when 31 slots were occupied, the primary had less than 100 KiB available and the secondary still offered 112 KiB. R5012 B had another snowball at 42, blocking that table and child 43. Exclude B. On Y the first change from R4978 occurred on the southbound replacement at 5202. Record 35 went into the secondary instead of the primary. Y later fell to 14 active and missed 34 TV updates. Reject the bidirectional policy.

R5032–34 kept the secondary preference only for northbound requests without the customized floor flag. It requires a previous secondary selection, 31 occupied slots, no pending allocation, less than 100 KiB on the primary and at least 112 KiB on the secondary. Spare selection still has priority. The rule runs in the 764 KiB SpareTrial only. On C and Y the two admissions of record 7 at 5667 and 6508 used the secondary pool. The primary opening remained 98,448 bytes. This kept the next table and lamp from waiting for a release.

| Schedule | Runs | Minimum active | Nearby gaps | Refused updates | TV misses |
|---|---|---:|---:|---:|---:|
| Together | R5016–18 | 20 | 23 | 136 | 0 |
| Staggered | R5032–34 | 16 | 32 | 146 | 0 |

R5036–38 repeated the staggered walk with the integrated SpareTrial changes and matched all three phase totals. All eight staggered walks in each run reached 32 active pieces at each of the last five stops. The remaining 32 nearby gaps occurred between clearances. The seven extra samples each on C and Y after clearance are gone. The simultaneous walks retained the previous gap count and all ended at 32. Neither schedule changed the requested index between a full retirement and the next sampled request on consecutive walking updates. These diagnostic tests check model presence and saved files. They do not establish console performance or uninterrupted audio.

#### Gaps before the return

The [dual-table checker](../tools/check_dual_tables.py) now compares missing draw matrices by record and update on the R5016 and R5032–38 controls. C and Y account for all gaps. In both schedules, the first table (10) missed updates 4200–4202. Its visitor left at 4200 and the game admitted it at 4202. In simultaneous clearance the lamp on that table (11) missed 4820–4827 on C and 4820–4828 on Y. In staggered clearance the lamp on a different table (39) missed 4399–4411 on each. No other record contributed. Do not subtract the short post-clearance delay when comparing these policies.

R5040–42 restored normal tie ordering on any southbound approach with one visitor queued. This changed the first approach on A and U at 103, before the second visitor was in range. Exclude C where a snowball held table 46 until update 242. The other seven walks had 183 nearby gaps and 333 refused updates, including 168 gaps after the second clearance. Reject this broad change.

R5048–50 extended the northbound plain preference to 30 occupied slots. C and Y requested 9 instead of 8 at 4803, but both requests failed for model space. No other walking admission code changed. The timing of all 23 nearby gaps remained identical. Keep the original threshold.

R5080–82 tried the eastern tie break on a northbound approach without queued visitors when the last model opening was below 96,000 bytes. This changed request order only. In simultaneous clearance the eight walks had 30 gaps instead of 23, including 18 on Y. Reject this rule.

R5064–66 used the eastern tie break in the 764 KiB trial only on a southbound approach with one queued visitor within three tiles of the player or camera. The existing eastern tie break applies to equally ranked pieces at least six tiles away. On C and Y, table 34 and its lamp 35 entered the secondary pool at updates 4310 and 4313. The earlier version loaded records 33 and 34 there. Lamp 39 no longer missed 4399–4411. Across eight staggered walks, gaps fell from 32 to six, refused updates fell from 146 to 124, and the minimum active count rose from 16 to 21. The TV stayed ready and drawn. The remaining six gaps are the three updates on each route for table 10 after the obstruction clears. The visitor polling rate, admission checks and heap sizes are unchanged.

R5084–86 used the integrated SpareTrial code with simultaneous clearance. It retained 23 nearby gaps at the same updates and a minimum of 20 active pieces. No TV misses occurred. B and V each gained one refused update before clearance. Across all eight walks that raised refusals from 136 to 138. The first admission-code difference on B was at 3927. The extra refusals did not increase nearby gaps. R5096–98 repeated staggered clearance with the integrated code. All three phase totals and the six missing samples matched R5064–66. All 16 integrated walks ended at 32 active pieces and preserved the saved files. Both schedules still need physical measurements.

#### Visitor check cost

R5112–14 kept the three-update visitor check and R5116–18 checked the next queued footprint immediately when it was within three tiles of the player or camera. Both used simultaneous clearance. Word 31 of these private traces counts calls from the queue to the obstruction check. It does not count all actor queries or measure CPU time. Both versions checked at most one queued footprint per update.

Exclude A from the paired comparison. In R5116 snowballs also blocked records 7 and 42, keeping 7, 42 and 43 absent. Across the other seven pairs the faster policy raised checks from 8,286 to 12,278 over 6,720 updates per walk. C and Y each went from 1,121 to 1,692 checks. The queue released the farther table first at 4201, then requested table 10 at 4202, the same update as the control. Table 10 still missed three samples each. All 17 later lamp misses also occurred at the same updates. Keep the existing cadence.

R5120–22 tried an eastern tie break when walking south with no queued visitor and a previously selected primary opening below 100,096 bytes, one page above the model minimum. U had a separate actor obstruction on record 2 at update 5 and restored it at 8. Exclude U. C showed eight missing TV updates early in the return but accumulated 348 by the end. Across seven walks the gap count rose to 38. Reject this rule.

#### Southbound ordering under primary pressure

R5124–26 tried a plain item first at equal rank instead of the easternmost record. The 764 KiB SpareTrial uses this rule only while moving south with no queued visitor, when the previous selection was primary and the sampled opening was below 100,096 bytes. This includes one alignment page above the 96,000-byte admission minimum. The order only affects candidates six or more tiles away. Active, pending and obstructed records retain all their existing checks.

On U a snowball blocked table 10 until update 4262. This run had 19 missing TV samples after the controlled clearance, including a drop to 13 active pieces in that interval. Keep that condition open. Exclude it from the matched comparison. R5146 repeated U separately without a snowball, reproduced the original two phase totals and kept the TV active. The difference alone does not establish which allocation caused the interruption.

The seven clear simultaneous walks had 21 nearby gaps. On C the lamp delay fell from eight to six samples. On Y it stayed at nine. Table 10 still took three samples on each. R5132–34 used staggered clearance with all eight profiles and retained six nearby gaps, 124 refused updates and zero TV misses.

R5148–50 repeated the simultaneous test with the integrated code. This time U passed, but a snowball on V blocked record 17 until 3877. All 48 records appeared on that walk, but at 5688 the loader retired TV 21 for record 46. The TV missed 30 updates. R5154 repeated V separately without the snowball and reproduced its two control phases without TV losses. Both sets of seven unobstructed walks had the same 21 nearby gaps. Their respective clean retries added no gaps. These comparisons do not isolate the effect of the ordering change on snowball recovery. Keep both interrupted walks in the checker and keep the new rule out of Hardware32.

#### Replaying the winter interruptions

Two isolated EUR Welcome amiibo 1.5 Azahar profiles ran ten legs each through the same 48 records. The diagnostic passes a fixed point through the snowball footprint check. U uses game coordinates (1360, 816) through tick 4260 and V uses (1296, 944) through tick 3875. Both visitor points clear at 4200. Native obstruction checks remain enabled. This reproduces the blocked footprints without moving a snowball or simulating its physics.

Run `python tools/check_snow_returns.py` with the private traces in `local`. The checker verifies the saves, heap snapshots, bank assignments, visitor positions, snowball exclusion and player route. Across 6,720 updates per walk R5182 matched the original R5126 U and R5150 V in active, drawn and ready masks, requests, primary and secondary openings and obstruction codes. U restored the table at 4262 and V restored record 17 at 3877. All 48 records appeared and 32 were active at the last stop.

| Trial | U nearby gaps | U TV misses | V nearby gaps | V TV misses |
|---|---:|---:|---:|---:|
| R5178 previous order | 123 | 29 | 0 | 0 |
| R5182 plain first under pressure | 145 | 19 | 11 | 30 |
| R5186 secondary or spare | 145 | 19 | 0 | 0 |
| R5190 three obstructions and secondary check | 2 | 0 | 28 | 0 |
| R5210 three obstructions alone | 2 | 0 | 28 | 0 |
| R5214 three wide footprints and secondary check | 2 | 0 | 0 | 0 |

Nearby gaps count missing record updates within three rows from tick 2520, excluding deliberately blocked records while obstructed. The TV measure counts updates without both drawing and readiness. These counts overlap. They do not measure audio or wall time.

U lost TV 21 at tick 5266 for ten updates in both trials. Its second loss changed from 19 updates at 6107 to nine at 6085. V lost the TV for 30 updates at 5688 only with the new order. Reverting the ordering alone leaves U unresolved.

R5186 allowed plain-first after the queue cleared only when the last secondary opening could admit a model or the last spare selection was a plain piece. V kept the TV and had zero nearby gaps, while U repeated R5182. On V the first changed request came at 4731 and the first changed active mask at 4775.

R5190 required the secondary opening alone for plain-first after clearance. It also kept ordinary order for southbound ties while at least three footprints were blocked. On U the first changed request was at tick 161. The primary opening differed by 20,480 bytes at tick 190. From 4200 onwards U went from 162 model refusals to zero and the minimum active count rose from 13 to 28. The two remaining nearby misses were the returning table. On V the TV stayed present, but model refusals rose from 29 to 66 and nearby gaps from 11 to 28. Do not promote this combination.

R5210 kept the three-obstruction rule but removed the secondary check after clearance. All active and drawing masks matched R5190. Only three V request codes differed, starting at 6492. This isolates the V setback to the earlier ordering decision on these routes.

R5214 kept the R5190 secondary check. At a poll without a pending request, remember whether the secondary opening was at least 96,000 bytes. Require that flag for the southbound plain-first rule after clearance. During southbound travel with three or more obstructions, keep ordinary order only when each of the first three queued footprints spans more than one tile in width. This kept the earlier U decision and avoided applying it to V. Both TVs stayed drawn and ready. From tick 4200 U had a minimum of 28 active pieces with zero model refusals and V had 26 with nine refusals. Both ended at 32. This is a private candidate. Repeat with the full set of simultaneous and staggered walks, a fourth obstruction and moving actors before changing the distributed loader. Hardware32 is unchanged.

#### Wider winter controls

R5216–18 repeated the R5214 ordering with two simultaneous clearances, four lamp power patterns and the 204 and 208 KiB secondary pools. The same table missed three updates each on C and Y. Their lamps missed six and nine updates respectively. All eight walks saw all 48 records with no TV loss. Model refusals after clearance rose from 67 to 72 across the walks. The extra five were on Y. At tick 4380 Y had just admitted record 39 while walking south. Its secondary opening was 93,360 bytes. On the interrupted V winter walk the first different request at 4731 followed a northbound load at 4426. This suggested checking the direction of the previous memory sample.

R5224–26 staggered the two clearances. C, D, V and Y missed the last stop. In the C and D recordings at 282 seconds the game is asking what to do. The driver did not request Start. It cleared the button word before logging it and then overwrote the raw copy with the visitor count, so a zero in word 16 cannot rule out external input. The private VapeCord callback still accepted Start independently. The cause of the interruptions remains unverified. Keep all four interrupted traces in the checker and exclude their totals.

R5228–30 repeated just those four profiles with the private Start callback restricted to scripted commands and word 16 sampled before replacement. All four retries reached all ten stops. With the four uninterrupted walks this yielded six nearby gaps, 124 total model refusals and no missing TV updates, matching R5132–34. The normal VapeCord controls are unchanged.

R5242 A/B and R5246 U/V used the same 204 KiB secondary pool, with an additional point at (1360, 1328) covering table 42 until 4320. The four slots of the visitor queue were occupied together. Relative to the three-obstruction walks the player positions first differed at 3018 and 3438. Across the matched pairs, input and X/Z coordinates agreed for all 6,720 samples. Both orders restored table 42 and lamp 43 at 4396/4398 on the first route and 4324/4326 on the second. Nearby misses were two and six, with zero TV loss and zero and 24 post-clearance model refusals respectively. Both ended at 32 active. This checks one fourth location and release schedule only.

#### TV sound during winter returns

R5250 A/B repeated R5182 with a diagnostic in `updateTelevision`. R5254 U/V used the wide-queue rule and accepted a tight primary sample for southbound tie breaking when the last nonpending poll was already southbound or the secondary opening was at least 96,000 bytes. A previous northbound sample with no fallback could otherwise change the first replacement after turning. The integrated SpareTrial caches one boolean using the existing poll. It makes no extra heap queries. It keeps ordinary order for distant southbound ties when the first three queued footprints each span more than one tile in width.

Run `python tools/check_snow_returns.py 5250 5254` to compare the two pairs and a clear control (C/Y, both with 204 KiB secondary). The driver captures raw buttons before clearing, then replaces input. Word 62 stores the native TV call count in its low half and the audio channel in its high half. These probes did not record the shown programme. Words 31, 6, 8 and 9 hold the last source pointer, projected Z, world Z and frame argument. Ignore latched values on updates without calls.

| Route | Earlier TV missing | Earlier sound updates missing | New TV or sound updates missing | Nearby missing item updates before → after |
|---|---:|---:|---:|---:|
| A → U | 19 | 21 | 0 | 145 → 2 |
| B → V | 30 | 31 | 0 | 11 → 0 |

The TV picture measure uses the ready and drawn bits. The earlier sound gaps were 5267–5277, 6086–6095 and 5689–5719 inclusive. After each gap the game used a different source from the one immediately preceding it. Both new routes kept the same source for all 6,153 polls from 567 through 6719, with one update on audio channel 12 each. Where both versions called the sound routine, the projected Z, world Z and frame argument matched. The C/Y control had identical requests and active, drawn and ready masks with 31 model refusals after clearance, removing the five additional Y refusals. These are native audio calls. The mixed recording alone cannot attribute a sound to the TV or prove that its gain and pan matched indoors.

R5272–74 and R5288–90 used the integrated trial logic with all eight profiles on each clearance schedule. All 160 scheduled stops passed. All 16 walks saw every record, with no missing TV picture or native sound update. The simultaneous walks returned to 64 model refusals before clearance and 67 afterwards. The staggered walks had 64, 35 and 25 across their three phases. Both groups again had six nearby table misses in total per schedule, plus 15 lamp misses on simultaneous clearance only. The minimum active count after simultaneous clearance was 20, so a 32-slot cap still cannot promise 32 continuous actors. Hardware32 stayed byte-identical in both European packages.

#### Northbound camera and the returning lamp

R5278 and R5280–82 recorded two bursts of 0x100 in the raw button word before the diagnostic replaced input. R5310 and R5304–06 repeated the walks with no raw buttons. The checkers verify the exact earlier intervals and require the other 63 words to match across all 6,720 updates on each route. R5310 reproduced the two integrated winter results with the original source continuously updated, two nearby table misses on U and no nearby misses on V.

R5304 C and R5306 Y tried changing only the replacement view during a northward walk. While the 764 KiB trial had no queued obstruction, fewer than 28 active actors and less than 96,000 bytes in the selected bank, the diagnostic limited the trailing camera Z to player Z for ranking outgoing pieces. The actual game camera remained unchanged. The control was R5272 C and R5274 Y.

C released record 33 at 4811 instead of 4821. Lamp 11 drew at 4816 instead of 4826. Y first released 33 at 4815 and the lamp drew at 4823 instead of 4829. That reduced lamp misses from 15 to three and model refusals after clearance from 43 to 41 across this pair. Both still missed table 10 for three updates after clearance. No later nearby misses or TV loss appeared. On C, record 33 was admitted again at 4823. The two runs differed in its drawing mask for 44 updates. Check the screen edges and reloading cost of those extra swaps before using this camera change. It remains outside the integrated trial.

The marked R5272 C and R5304 C frames at 4819 show an incoming tabletop lamp at the upper edge on the trial. The cushion and table are still visible at the lower edge in both. This spot check does not establish visibility over the whole crossing. The actor masks and picture are separate measurements.

#### Avoiding a second load on the northbound turn

The early retirement test used one distance to release a piece and a different distance to request it once memory recovered. The trailing camera made the southern row look closer than pieces ahead of the player. C loaded 150 models over the ten legs, up from 148. It retired record 33 at 4811 and admitted it at 4823, then retired 28 at 4849 and admitted it at 4859.

The new SpareTrial rule applies only with the narrow pool, northward travel without lateral motion, no queued obstruction and a camera trailing the player. Use the player's Z instead of the trailing camera Z to rank candidates behind the player. Keep this ranking through refill. For selecting an outgoing actor, apply the same cutoff only with a vacant slot and a sampled model opening below 96,000 bytes. All eligibility and collision checks still apply. No extra heap query, per-piece history or camera movement is needed.

| Route | Condition | Lamp misses | Post-clearance model refusals | Model admissions during ten legs |
|---|---|---:|---:|---:|
| C, 208 KiB | R5272 control | 6 | 12 | 148 |
| C | R5304 early retirement | 0 | 11 | 150 |
| C | R5344 stable rear rank below 28 active | 0 | 11 | 148 |
| C | R5336 stable rear rank and cutoff below 32 active | 0 | 11 | 148 |
| Y, 204 KiB | R5274 control | 9 | 31 | 151 |
| Y | R5306 early retirement | 3 | 30 | 151 |
| Y | R5346 stable rear rank below 28 active | 3 | 30 | 151 |
| Y | R5338 stable rear rank and cutoff below 32 active | 0 | 29 | 151 |

R5344/46 used private profiles A/U with the same input and Y seed as C/Y. The 28-piece threshold applied to retiring pieces only. At 4805 on Y there were exactly 28 actors and the previous cutoff delayed further retirements until 4811. With the 32-piece cutoff the lamp was admitted at 4818 and drawn at 4819. The two short reloads of 16 and 17 already present on Y at 5256–5263 remain. The checker counts a return within 60 updates of retirement as a short reload.

Use `python tools/check_north_return.py local --ffmpeg <executable>` with the private captures. It checks the player route, attachment links, bank ownership, TV calls, nearby gaps and turnover. The optional picture comparison samples the lamp base at update 4825 in each marked recording. The control showed a bare tabletop on C and sky on Y. Both revised views showed the lamp. This crop checks the incoming edge only.

R5312/14 left town at 2032/2084 measured updates and went through room 96 before returning. The scripted buttons did not request Start. Exclude both from walk totals. The resulting generation 43 layout and journal passed the saved TV power, inventory, resident, building and town checks. The cause of the save is unknown. Subsequent tests also removed physical bindings while the private profiles ran and restored their configurations afterwards.

Across R5336–38 and the integrated R5368–70, the eight simultaneous-clearance walks each kept all 48 records in the observed set. Nearby misses fell from 21 to six. Only table 10 missed updates 4200–4202 on C and Y, with the first admission at 4202. Model refusals after clearance fell from 67 to 62, including one fewer on each of B and V. The ten-leg model admission counts on all eight profiles matched their R5272–74 controls. The integrated builds kept the 384 KiB building reserve and the same actor cap. These tests do not establish physical CPU headroom.

R5384–86 repeated all eight staggered controls. The six nearby table misses, 124 model refusals and zero TV losses matched R5288–90. All 160 end stops passed across the two integrated schedules. R5374 repeated the three-obstruction winter controls with two and zero nearby misses and no TV losses. R5392–94 repeated the staggered C and Y controls.

#### Distinguishing a TV handoff from a lost source

The original TV probe recorded the audio channel passed to the update function. Channel 12 alone does not identify the show. R5384–86 saw one change of source in each run with one call per update, a frame reset and a 601-update cycle both before and after the change. The checker requires each recorded reset at its original tick. Those traces lack the shown programme ID, so the reason for their source changes is unresolved.

R5374, R5392–94 and R5400–02 added the low byte of the shown programme to bits 24–31 in word 62. The diagnostic checked the live TV manager against the furniture manager at offset 0x4A0, and its current sound handle at 0x274 against the handle receiving the update, before sampling 0x2C. R5374 and R5392–94 reported weather (255) with a 601-update cycle. For R5400–02 the private clock target moved 25 seconds later. C changed from weather to exercise (14) at update 2806 and Y at 2679. Both source pointers changed at that exact update. The exercise animation wrapped after 2,861 updates. The audio channel stayed at 12. No call, TV matrix or readiness loss occurred. This verifies game-side continuity on these routes. Audible mix comparisons are still needed.

#### Short reloads while crossing the rows

Use `python tools/check_north_return.py local` with the private traces. Count admissions over the ten legs, starting from the live set at 2519. A short reload means the same record became live fewer than 60 updates after retirement. Count it even if the model occupied a different bank on return. R5368–70 had 14 such returns and R5384–86 had 13. Two patterns account for most of the cost.

**Distant row behind the camera.** On D and Z, records 32–35 left at 3566–3569 and loaded again at 3577–3585. All four left again by 3629. None came within nine tiles in Z during those short lifetimes. Waiting tables left slots open. The camera kept the distant row eligible even after the player was ten tiles away. R5432–34 and R5448–50 tried suppressing the selected incoming record when its support or floor anchor was at least ten tiles south while travelling straight north. Each walk went from 152 to 148 loads and four short reloads to zero. Counts fell to 28 instead of 32 during the crossing around 3590 but agreed at every end stop. No nearby gap appeared. B and V were the alternate profiles for the staggered Z seed.

**Equal-distance retirement.** On Y, records 16 and 17 were released just before lamp 19. The needed secondary opening appeared after 19 left. R5408–10 gave a tabletop attachment priority over a floor item at the same distance while moving straight south with the previous opening below 96,000 bytes and no visitor outstanding. R5416–18 repeated with staggered clearance on A and U using the Y seed. All ordinary safety checks still applied.

The first changed Y retirement at 5257 selected 19 instead of 17. The secondary opening reached 122,032 bytes at 5258, one update earlier. Record 17 stayed drawn. Record 19 drew again at 5263. The two short reloads shifted to 16 and 19, so that count stayed at two. Total loads fell from 151 to 150, post-clearance model refusals fell from 29 to 19 and the stop at 5430 regained the 32nd piece. The other three walks matched the original requests. All eight targeted walks kept the exercise programme updating with a 2,861-update cycle.

**Combined trial.** R5464–66 limited the ten-tile exclusion to northbound walks with a queued obstruction, and excluded the distant anchor during candidate selection so the next eligible record could still load. R5480–82 integrated this with the southbound attachment preference. Both rules are confined to the 764 KiB SpareTrial. The actual camera, active cap and model quality are unchanged.

| Eight walks per schedule | Simultaneous | Staggered |
|---|---:|---:|
| Admissions before → after | 1,207 → 1,198 | 1,205 → 1,197 |
| Short reloads before → after | 14 → 6 | 13 → 5 |
| Model refusals after the last clearance | 62 → 52 | 25 → 25 |
| Missing nearby updates | 6 → 6 | 6 → 6 |

No stop lost active pieces. Visitors still delayed the two returning tables by three updates each. The optional FFmpeg check compares eight D captures at updates 3575–3632 with R5368. Over the lower 60 rows of the top screen, the largest mean absolute channel difference was 8.47 on a 0–255 scale, and no channel differed by more than 70. These samples cover only one crossing. Check immediate reversals and other camera angles before hardware adoption.

R5502 U and V kept their earlier snowball recovery times and model refusal counts. Both screens stayed ready and drawn across the measured return walks. Programme 14 changed to 20 at 985 and 680, then to 2 at 2780 and 2475 respectively. The audio source changed on both transitions with no missing call. Both traces recorded a frame reset on the final commercial update one poll before the news appeared. The checker preserves this detail for later indoor comparison.

#### Reversing toward the skipped row

R5528–42 paired the same Z fixture with the ten-tile exclusion disabled and enabled in isolated EUR Welcome amiibo 1.5 Azahar profiles. Both loaders kept the southbound attachment preference. Two visitors blocked tables 10 and 18 through update 4199. Record 21 was on and showed the news. The test changed stick input without teleporting the player during the walk.

| Path | 208 KiB control / trial | 204 KiB control / trial | Admissions per walk | Short reloads | Refused updates |
|---|---|---|---:|---:|---:|
| Return through the row | R5528 D / R5532 B | R5530 Z / R5534 V | 177 → 176 | 7 → 6 | 13 → 13 |
| Six turns | R5536 C / R5540 A | R5538 Y / R5542 U | 160 → 160 | 4 → 4 | 8 → 8 |

At 3582 turn south on both paths. On the longer return keep going until 3684 and turn north. For the shorter turns change direction again at 3636, 3660, 3684, 3708 and 3730. At the usual stop sample 3750 the player is deliberately moving north. Check the return to Z ≤ 730 at 3850 instead. All other endpoint checks still apply.

The control had two pieces of row 32–35 live at the first reversal and all four ready and drawn by 3587. The trial had none live at the reversal, admitted them at 3599, 3602, 3605 and 3607 and had all four ready and drawn by 3608. Player Z was 935.51, about 7.8 tiles north of the row anchor. On the longer return the player crossed Z 1184 by 3684. All pairs matched in X, Z and stick input over 6,720 updates. No unblocked record within three rows was missing in the measured legs. This checks the central aisle. Contact at the sides of the row still needs its own comparison.

Run `python tools/check_row_reversals.py local --ffmpeg <executable>`. The checker verifies saved data, model banks, lamp links, visitor exclusion, TV updates and motion. The optional video check compares the bottom 60 rows of the upper screen at every marked update from 3582 through 3800. Across 876 paired crops the highest mean absolute channel difference was 1.36 on a 0–255 scale and the largest individual channel difference was 47. These measurements cover the incoming edge on this route only.

#### Side contact after a reversal

R5560–66 used the longer path and held right for updates 3684–3701 before turning north. The previous and revised loaders had matching player X/Z positions throughout both 204 and 208 KiB walks. The player started the push at X 1327, reached 1329 by 3686 and stayed there through 3701. The west edge of table 34 is X 1344. The linked tabletop lamp remained present.

R5596 A and R5598 U used the same seed and input but supplied an extra obstruction to the loader at (1360, 1200) from 3569 through 3799. This kept table 34 and its lamp out after their initial retirement. The diagnostic adds no physical object. The player reached X 1388.01 by 3701 in both trials. The driver reset the position at 3720 to rejoin the route. Only the approach and contact before that reset count toward the comparison. These two controls are excluded from ordinary walk totals.

The R5560 D recording has a loose snowball that is absent in R5564 B. The checker flags differences above 60 channel levels on updates 3651–3665 and 3734–3749 and verifies that they stay within X 242–283 on the lower edge. Neither interval overlaps the rightward command. Keep this pair separate from clean video comparisons.

R5592 D and R5596 B repeated the 208 KiB test. The same positions, refusal count and admission counts returned. All 219 matched crops passed the ordinary comparison without the snowball exception. R5596 B and R5596 A are separate private profiles. Use the same reversal checker to validate all seven pairs and both held-out controls.

### Turning between lantern rows

R2822 used the [32-lantern layout](#customised-lamps-and-32-lanterns) at night with the terrain and transition changes. The player walked the centre line 18 times per cold start. With every lantern powered the shared point crossed the aisle 18 times. The player's X shifted from 1328 to 1329 or 1327 when turning. That was enough to change the winning column between X 1296 and 1360.

For source selection only, remember the last player coordinate on each horizontal axis and update that coordinate once the difference exceeds two world units (one sixteenth of a tile). A turn can still advance along the aisle. Real distance continues to control which sources contribute and how fast the tint fades. Starting a scene or losing all active sources clears the history. This costs two floats of persistent state. Near a tie the selected source can stay on the previous side until the resident moves farther.

Run `python tools/check_light_aisle.py local --ffmpeg PATH` with the private EUR WA Azahar recordings. A starts with all 32 off, B and C power opposite alternating columns and D powers all 32. Apply stick Y ±94 from updates 180 through 1129, reversing at Z above 992 or below 854. Compare updates 60–1319. All twelve cold starts reached 32 ready actors at update 35. Check the item, shade and power masks, player movement, animation, point position, colour ceiling, inventory, saved layouts and recovery journal. Each walk includes 21 samples of the largest allocatable block in three heaps.

| Run | Fully lit lateral crossings | Largest point step with all lit | Longest interval across four walks |
|---|---:|---:|---:|
| R2822 before, night | 18 | 6.39 | 35.90 ms |
| R2823 after, night | 0 | 3.83 | 38.80 ms |
| R2824 after, morning | 0 | 3.83 | 63.88 ms |

All 15,120 requested screen markers were present. The median emulated input interval was 33.426 ms in every walk. The six intervals above 40 ms all followed diagnostic writes in R2824 A, B and C. The diagnostic flushes every 20 updates. Other intervals peaked at 33.545 ms. The largest blocks stayed at 548,000 bytes in the stage heap, 67,768 in the network heap and 191,176 in the model arena. These samples cannot establish real GPU presentation times, total free memory or long-term hardware stability. Each run reloaded a prepared save. No new in-game save was requested.

R2825 repeated the [adjacent lamp and sign test](#walking-between-lights) after this change. Deliberate crossings still started at updates 197 and 365. Peak ground steps were 3.11 and 3.93. One point still lights the group. Verify separated groups, slopes and multiple heights independently.

### Independent light switches

R6136–R6139 compared a stationary powered snowman lamp with a lantern or desk light in EUR Welcome amiibo on Azahar. R6136 supplied the standard town and short indoor references. For four tiles use R6138 indoors. Moving both pieces south one tile cleared the north wall. Each layout had four on/off cycles at 120-update intervals. Run `python tools/check_independent_switches.py local --ffmpeg PATH` with the private recordings to verify actor positions, player clips, shade states, light timing, inventories and journal recovery.

R6137 still used a ten-update radius sweep on each point. The desk light illuminated the ground 16 updates early on every start. R6139 routes a manual switch after grouping, only when one point goes from empty to that single source or back. Two fixed fade states reuse the same material scan. The lantern takes five steps and the fluorescent point follows the preceding shade sample, including its dark interval and flicker. The snowman kept its position, range and RGB throughout all 32 switches. All 3,680 checked town updates matched the indoor timing in R6139.

Largest adjacent change in mean red over a 12 × 12 snow patch at (226, 134), using the last three cycles to exclude initial camera motion, in 8-bit units:

| Switched piece | Tiles | Standard R6136 | Earlier trial R6137 | Revised trial R6139 |
|---|---:|---:|---:|---:|
| Lantern | 3 | 61.55 | 9.97 | 9.08 |
| Desk light | 2 | 46.15 | 9.62 | 8.66 |
| Lantern | 4 | 76.03 | 9.68 | 9.06 |
| Desk light | 4 | 75.79 | 10.28 | 9.08 |

The trial divides the light budget. Its steady patch change was about 38 units versus 76 with one point. Smaller jumps alone cannot establish an exposure match. The revised desk light stayed within one unit of dark during startup in both layouts. The R6136 single-point jump beyond 96 units prompted the [distant switch correction](#distant-single-point-switches). See [rapid fluorescent restarts](#rapid-fluorescent-restarts) for both point orders and dense groups. Physical hardware checks are still required before considering a change of default.

### Distant single-point switches

The standard build rejected manual transitions outside the 96-unit walking limit. A lamp four tiles away therefore took the full point at contact, even during a fluorescent dark interval. For a manual change of one source on the same level, beyond 96 and through 256 units, R6142 keeps the point at one of the two endpoints. It never draws an illuminated path through the gap. A change of nearest lamp during the transition hands control back to movement. Other height differences, streaming changes and ordinary walking retain their previous rules. The two extra flags fit alongside the existing flags, with no second process, per-frame allocation or extra actor scan.

Use `python tools/check_distant_switches.py local --ffmpeg PATH` with the [independent switch fixtures](#independent-light-switches). R6140 faded around the midpoint and lost the early desk light flickers. R6141 followed the submitted shade but left a fully dark step in an ordinary switch. R6142 reduces the old light to half, then runs the new one at 25%, 50%, 75% and 100%. Switch-off reverses this sequence. On a fluorescent start the first positive shade submission halves the old light. The following update starts the new light at the actual submitted amount, preserving the dips.

Maximum adjacent change in the same snow patch over three cycles on EUR Welcome amiibo Azahar:

| Four-tile pair with powered snowman | R6136 | R6140 | R6141 | R6142 |
|---|---:|---:|---:|---:|
| Lantern | 76.03 | 31.31 | 26.03 | 19.76 |
| Desk light | 75.79 | 31.32 | 26.01 | 19.76 |

The final patch retained about 76 units of steady contrast. The desk light contributed no early increase there. Both nearby controls retained identical point state, range, position and colour over 920 updates each. The four final profiles passed clip, material, inventory and journal checks across eight switches each. Host tests also cover separations of 97 and 256 units. A single point still cannot illuminate both ends simultaneously. See [walking between distant lamps](#walking-between-distant-lamps) for movement tests. Rapid switch restarts and physical 3DS appearance remain open.

### Walking between distant lamps

R6143 confirmed that crossing the midpoint between two powered lamps four tiles apart still moved the standard point 128 units in one update. During desk light startup the light also doubled in strength at the first crossing. R6145 holds the outgoing position for five updates, places the point at the destination at zero intensity on the sixth, then restores the destination over six updates. Scale the outgoing diffuse and highlight from the actual previous sample. One counter tracks dimming so turning around partway through uses the current brightness. No additional light or furniture scan is required. This applies only to the single point, same-height gaps over 96 units and a change of nearest source with both endpoints powered before and after. The point still cannot light both endpoints at once.

Run `python tools/check_distant_walk.py local --ffmpeg PATH` with private EUR Welcome amiibo Azahar captures. Use the four-tile room and town fixtures from the [switch comparison](#independent-light-switches). R6143 supplies indoor and outdoor routes. R6144 suppresses drawing the owned point outdoors. R6145 repeats the outdoor routes. After contacts at 465, 705 and 945, wait 3, 10 and 17 updates respectively. Apply full stick north then south for 31, 21 and 31 updates per direction. Restore the approach 98 updates after contact. The middle route reverses eight updates after the first crossing, at one-third intensity.

| Pair with snowman lamp | Peak before | Peak after | Crossings |
|---|---:|---:|---:|
| Lantern | 97.26 | 24.01 | 6 |
| Desk light | 96.20 | 28.05 | 6 |

The metric is the largest adjacent change in mean red after subtracting the dark control, in 12 × 12 patches at X 240 and Y 55, 85, 115, 145 and 175. Sample from one update before through eleven after each crossing. All twelve windows fell below 40% of their original peak. Indoor player coordinates after translation matched within 0.001 unit, with matching heading, animation clip and shade progression across 920 updates per pair. Inventory and journal checks passed. Host tests reverse at each of the twelve steps. See [distant wall panels](#distant-wall-panels) for vertical offsets. Dense changing groups and physical hardware still need separate checks.

### Distant wall panels

The wall point is 12 units above a floor lamp. Beyond the 96-unit interpolation limit, both manual switching and walking required identical heights. A distant panel therefore moved the single point at full brightness. Accept up to 12 units vertically, use the same squared 3D distance for walking and move all three coordinates when the walking fade reaches zero. Larger vertical offsets keep their fallback. This adds no persistent state. Host tests cover both directions, switches at 97, 128 and 256 horizontal units, all twelve reversal timings and rejection of a 13-unit height difference on a distant switch.

Run `python tools/check_panel_walk.py local --ffmpeg PATH` on the private EUR Welcome amiibo captures. Use a powered snowman at Z 816, with the panel at Z 944 facing the player. In the room use slots 35 and 78. The snowman is farther to the side indoors, so compare the player's motion and material timing separately from the outdoor light measurements. R6146 supplies the original town, R6147 suppresses the point and R6148 uses the height fix. Apply full stick north then south for 30, 21 and 30 updates per direction starting at 496, 740 and 984. The final return was still moving at the scripted reset on 1043, so the last A press missed indoors and outdoors. Use the seven earlier switches and six crossings per panel for the outdoor comparison.

| Panel | Peak on switches, before → after | Peak on crossings, before → after |
|---|---:|---:|
| Rococo candlestick 2DD9 | 81.00 → 30.94 | 97.53 → 21.10 |
| Round electric sign 2FCB | 82.10 → 26.54 | 97.31 → 22.10 |

Use the same five [dark-control patches](#walking-between-distant-lamps) from one update before to eleven after contact or crossing. Each of the 26 peak changes fell below 40% of its original value. These short windows cover the dark interval of the fluorescent sign. Check its later flicker separately against the room shade and the stationary RGB samples. A single point cannot reproduce both pools of light simultaneously.

R6149 and R6150 moved the reset to 109 updates after the cycle start. Both completed all eight taps on each panel. At stick input 105 with 28/25/28 updates per direction, 195 of 920 position samples per panel differed after translation. At 70 with 32/29/32 updates the count was 192. Indoor travel slowed near the wall while clip, heading and material matched. R6151 repeated the 105 route with the scripted walking start shifted half a tile west to room X 320 and town X 1312. Positions matched within 0.001 unit across all 920 samples per panel. This control isolates a proximity difference. No movement adjustment was made. The [panel row comparison](#speed-beside-a-continuous-panel-row) explains the difference.

### Speed beside a continuous panel row

The east room wall continued past the player while the outdoor panel ended after one tile. R6152–R6154 replayed the R6149–R6151 inputs on private EUR Welcome amiibo Azahar copies with VapeCord and an input recorder. The recorder returned before Place Anything reserved memory or installed gameplay hooks. It called the original input reader, replayed the approach and sampled the player. No furniture was spawned outdoors. All six indoor traces matched the enabled runs exactly for player position, heading, animation clip, power and shade over updates 190–1109. On the half-tile offset routes, outdoor positions also matched with and without the panel. The empty outdoor control stayed idle instead of playing the switch clip.

R6155 and R6156 added simple panels 2FE3 at X 42, Z 26–28, in line with the existing support at Z 29. Keep the lamp at Z 25 and the mounted item at Z 29. Use the same approaches and stick values as R6149 and R6150. The following northward speeds at update 512 are game units per update, after the player has cleared a single panel. Both mounted items gave the same results.

| Stick | Indoor wall, mod disabled | Outdoor panel row | Single panel | Open town, mod disabled |
|---|---:|---:|---:|---:|
| 105 | 3.2994 | 3.2994 | 3.8800 | 3.8800 |
| 70 | 2.3204 | 2.3204 | 2.6891 | 2.6891 |

Across four continuous-row walks, all 3,680 positions matched the indoor controls within 0.001 unit after translation. Heading, clips, power and material timing also matched. Keep native movement handling. Extending the slowdown beyond the panel would make the open path slower than the control.

Run `python tools/check_panel_speed.py local`. The control traces carry zero memory-ready and progress fields plus recorder marker 61520000 hex. Use CDYZ for R6152 and R6153, ABUV for R6154, YZ for R6155 and UV for R6156. The earlier ABUV attempt at R6153 used the wrong approach IDs and is excluded. The checker compares control inventories and layout files with the seeds and validates the six-piece layout and recovery journal for each row test. These are emulator observations on a straight wall. They do not establish corner behavior or physical console timing.

### Two independent points on Azahar

Build with `./build.ps1 -LightTrial` to create `local/LightTrial.3gx` for a private EUR Welcome amiibo 1.5 emulator profile. This build has no test input or save fixture. It runs the experiment automatically in an eligible offline town. Keep the normal plugin backed up and restore it after testing. The standard and physical hardware builds retain one point.

The game creates an optional village point at 1908FC via 529374. The trial requests one additional process from the same manager only for the mod's own light with verified terrain support and a largest stage block above 128 KiB. The threshold is experimental. The normal process path remains available if the second request returns null. The game stores the most recently created point at 94F6A4. Keep the pair only for the scene and check the current instance before accepting the first callback. The manager schedules and releases both. A successful process request alone cannot prove that every later allocation will succeed.

The first point scans visual actors once and prepares both groups. The trial stores up to 32 entries in a fixed buffer, including positions, tabletop lifts and copied tints. It retains no actor pointers there. A [pair of emitters](#moving-and-collecting-two-lamps) keeps independent points. With three or more candidates, [keep two powered lamps separate](#three-lamps-on-a-moving-table) even when the others are dark. For larger powered groups consider horizontal axes spanning at least 96 units. Split across the wider central gap, preferring the longer axis on ties. Switched-off emitters still contribute to the boundary. Each group selects its nearest lit piece. Nearby groups [share exposure](#dense-two-point-lighting). Check how moving or removing the outermost piece and streaming new groups affect the boundary.

Run `python tools/check_separate_lights.py local --ffmpeg PATH` against the private recordings. Use four copies with neither, left only, right only and both switches on. The measurements below subtract the dark control from the mean ground RGB over 15 marked frames at updates 300–580. Both pieces are on in the table.

| Run and source placement | Left ground | Right ground |
|---|---|---|
| R2827 single point, orange lamp and red sign | 60.07, 14.75, −0.35 | 0.01, 0.00, 0.00 |
| R2828 two points, same devices | 29.55, 14.03, 0.46 | 23.98, −0.01, 0.17 |
| R2834 two points, green and magenta remakes of 2A28 | 0.45, 29.60, 0.05 | 41.21, 0.77, 40.79 |

R2828 assigned devices by item in a diagnostic prototype. R2834 used the trial's position grouping with a private sampler at cap 32. Both two-point runs matched the sum of the isolated ground changes within one level per channel. R2826 used an adjacent layout. R2831 had an unmatched inventory fixture. Exclude both. A flower occupied the right lamp site in R2832 D. The repeat R2833 D also lacked the second lamp. R2834 moved both lamps from row 28 to 29, retaining columns 39 and 43, and verified both complete item words.

R2829 and R2830 compared the diagnostic prototype with the single-point control over two house visits per switch combination. Both point updates resumed outside. The current point pointer cleared indoors. The largest stage block measured 547,872 bytes initially and 544,800 after each return with two points, versus 548,000 and 544,928 with one. The 128-byte difference describes one free block only. These checks compare returned source states, inventory and layout recovery. See the follow-up [house and fallback tests](#two-point-recovery-through-house-visits).

### Two-point recovery through house visits

Run `python tools/check_light_returns.py local --ffmpeg PATH` against the private paired green and magenta remakes on EUR WA Azahar. Each run has four saved switch combinations, three house visits and four outdoor observations per profile. Check 70 settled outdoor updates each time, the two full item words, power and material state, process count, point position and colour, inventory and layout recovery. Check that both point counters stop and the current instance clears during 136 indoor samples per visit. Compare ten marked frames per outdoor window, excluding dialogue. Wisp covered the snow in R2836 A. Reject that run and require the idle action and clip in the checker.

- R2835 used the original spatial grouping with both processes available on every load. Both colours returned separately after all 12 house visits.
- R2838 and R2840 used the original and revised spatial grouping respectively. Begin with both processes available. On the first return substitute exactly 128 KiB for the largest-block check. On the next return simulate the second creation returning null. Allow both on the last return. The trial used one point for both failure cases and recovered separate colours on the last return in every profile. These probes simulate decisions, without exhausting the emulator heap or failing a later graphics resource allocation.
- At creation the actual largest block was 8,123,700 bytes on the first visit and 7,091,508 on returns. At rest the two-point profiles had 547,872 bytes initially and 544,800 on returns. Both fallback cases had 544,928 on return. The early threshold cannot predict the final stage margin.

### Dense two-point lighting

Run `python tools/check_light_aisle.py local --ffmpeg PATH --pair` with the private [lantern aisle](#turning-between-lantern-rows). R2837 selected anchors in actor order. Alternating columns in B left the second group dark, while the mirrored C pattern activated both. R2839 split the layout across the aisle. Both alternating patterns now have two points 96 units apart. With all lamps on, the points remain 64 units apart. The two points follow the same depth through all 18 crossings per walk.

R2841 and R2842 added shared exposure. If a combined colour channel exceeds the existing ceiling, reduce both sources proportionally as their positions approach. Keep the existing colour balance and leave points at least 100 units apart unchanged. At 64 units with two bright white groups, each night peak changes from 0.8 to 0.56384. This is a tuning choice. R2842 D had a snowball at site 21 (40,30) and only 31 ready models. Use R2843 D for the full daylight comparison.

| Fully lit aisle | Fraction of centre patch with at least two RGB channels at 250 or higher |
|---|---:|
| Night, single point R2823 | 0% |
| Night, two points before sharing R2839 | 1.241% |
| Night, two points after sharing R2841 | 0% |
| Morning, two points after sharing R2843 | 1.227% |

The patch covers x 153–219 and y 120–139 on 16 even updates from 150 through 180. This only measures near-white pixels in this view. Bright daylight and saturated individual channels still need review.

Across the single-point reference and four trial sets, all 20 accepted walks matched player position, facing, action and clip. All 25,200 requested markers appeared. The median interval was 33.426 ms. The maximum was 81.142 ms after a diagnostic write in R2841 C. Other updates peaked at 33.545 ms. All accepted two-point walks had stable largest-block samples of 547,872, 67,768 and 191,176 bytes in the stage, network and model heaps. This measures emulator input intervals and recorded markers. Check actual GPU load and longer sessions before enabling hardware support.

### Moving and collecting two lamps

In the Azahar trial, a pair now keeps one point per emitter even when the pieces move together. Prefer the previous nearest slots to avoid transferring a surviving lamp to the point that is fading after pickup. For a new pair use X, then Z, then slot order. Only larger groups need the central gap test. The regular single-point build is unchanged.

Run `python tools/check_moving_lights.py local --ffmpeg PATH` against private EUR WA captures. Load green and magenta 2A28 remakes at X 1264 and 1392, both at Z 944, in all four switch combinations. Hold A from update 270, push twice towards the other lamp, pull twice, release at 950 and press Y at 1040. R2844 and R2845 move the right lamp. R2846 moves the left lamp.

- R2844 lost the second point for 200 updates (490–689) when the right lamp was powered. At two tiles of separation the previous grouping combined both colours at the moving lamp. In the both-on capture at update 580, green below the stationary lamp measured 79.29 and below the moving lamp 109.71. R2845 measured 112.60 and 75.73 respectively in the same patches.
- R2845 and R2846 passed 32 one-tile moves and eight pickups. Each active light matched its model pivot during movement. Check the actual resident position for the four-tile intensity falloff. At 159 units a full channel measured 0.26208, returning to 0.32 inside the inner radius. This led to the [slide lighting correction](#following-the-visible-slide).
- The player used clips 159, 162/163, 160/161 and 37. The selected remake appeared in pocket three at 1041 and its dresser reservation cleared. The actor disappeared at 1048. When lit, its attenuation end fell from 100 to zero in ten steps by 1050. The other lamp kept its original switch state and source. These are in-session transfers followed by recovery checks against the initial save. No save was requested after pickup.

See [rapid switching](#rapid-lamp-switching) and [three lamps on a moving table](#three-lamps-on-a-moving-table) for additional checks. See [the lantern and table test](#carrying-a-lit-lantern-on-a-table) for moving supports.

### Following the visible slide

R2845 and R2846 exposed a one-update change in the stationary lamp's contribution when a floor slide ended. The player animation moved through the tile while the collision origin stayed at the start. At handoff, the measured distance fell from 159 to 127 world units on the first push and rose from 127 to 159 on the last pull. The light therefore crossed the four-tile falloff boundary in one update.

During a moving floor grip, use the animation root already sampled for furniture audio. Require the same player and a ready listener. Return to the world position on handoff. An independent tabletop slide still uses the stationary player. No extra skeleton query, hook or per-item storage is needed.

Use `python tools/check_moving_lights.py local --ffmpeg PATH` for the original captures and the new mirrored pair routes R2847 and R2848 and single-point route R2849. Check the sampled X against the animation listener during the step and the world coordinate otherwise. Compare source position and colour with each lamp's contribution, including the combined tint in the single-point build. The largest absolute change per update in the stationary lamp's channel during each 26-update window is below.

| Light reference | First push | Last pull |
|---|---:|---:|
| Collision origin | 0.057923 | 0.057923 |
| Animation root | 0.003991 | 0.004777 |

The end levels remain 0.26208 and 0.32. These measurements describe the game's light parameters. The stationary lamp can be off camera during the slide. They do not measure the same percentage change in screen brightness.

R2849 C rejected both eastward pushes. The cause is unknown. The remaining scripted pulls left the lamp two tiles away from its expected position. Treat this run separately. Check both cancelled windups for stationary light, unchanged lamp position and intact reservation. Use the completed R2850 C repeat for motion and pickup. Across the corrected lighting runs the test covers 12 completed routes, 48 one-tile moves and 12 pickups. These checks use private copies with the normal single-point or trial two-point path instrumented for input and recording. Physical timing remains open.

### North and south floor slides

Run `python tools/check_moving_lights.py local --ffmpeg PATH` with the private EUR WA recordings. Turn the east–west fixture through a quarter turn and place the same remakes at X 1296, Z 880 and 1008. Approach from 31 units outside the moving piece. R2851 pushes the southern lamp north, R2852 pushes the northern lamp south. R2853 uses the normal single-point path with both approach directions across the four switch combinations. Each route includes two pushes, two pulls and pickup.

Wisp intercepted A in R2852 C and R2853 D. Action 15 was already active before the press. The recordings show the dialogue closing. No grip or transfer occurred during the checked interval (updates 269–299). Keep these checks separate and use R2854 C and R2855 D for uninterrupted comparisons. These interruptions do not establish why the earlier R2849 C pushes failed after windup.

The 12 completed routes added 48 moves and 12 pickups. Compare the player action and clip, moving lamp pivot, collision coordinate and light reference with each corresponding east–west route after subtracting the two fixture centres. The largest positional difference through update 1040 was 0.0000611 world units rounded up. The action and clip samples agreed. Peak intensity steps remained 0.003991 for the first push and 0.004777 for the last pull where the stationary source contributed. Check the exact remake in pocket three, the cleared dresser reservation and recovery against the pre-test save separately. These routes did not write a new in-game save.

### Carrying a lit lantern on a table

Run `python tools/check_carried_light.py local --ffmpeg PATH` on the private EUR WA Azahar recordings. R2856 used the two-point trial and R2857 used normal lighting. Each restored a ranch table (29F0) at (40,28) and a lantern (2C17) on its southwest cell. A and C had the lantern off. B and D had it on. Approach from the south, push north twice, pull back twice, then turn four times in the same direction. A and B used clip 164. C and D used 165. Release and pick up the lantern with Y.

All eight routes completed, covering 32 one-tile moves, 32 quarter turns and eight tabletop pickups. Compare the resident and model paths across power states and lighting builds. Rotate the lantern's initial local offset (−16,+16) by the table yaw each update. The largest horizontal component error against the recorded model pivot was 0.0111 world units. The lantern's actor coordinates could lag that pivot by a full 32 units. On the four lit routes the point tracked the model pivot within 0.0001 units per horizontal axis. The floor, lantern actor and light heights were 112, 136 and 160. R2857 also sampled both model heights throughout motion.

Check 290 marked frames per route. In the table crop (columns 120–284, rows 35–104), count pixels with all three channels at least 230. Samples during the push (320), turn (829) and after four turns (1248) contained 73–88 such pixels when lit and zero when dark. After pickup (1460) all eight samples had zero.

Clip 166 started at 1402. The lantern entered pocket three at 1404, freeing its dresser reservation. The lamp shrank in state 6 through 1410. The light's end distance reached zero at 1413. The table remained. Check recovery against the original saved state, with no in-game save requested after pickup. This covers one support height and a single emitter. It does not establish multi-lamp handoffs, wall mounting or physical frame delivery.

### Two lights on one moving table

Run `python tools/check_table_lights.py local --ffmpeg PATH` against the private EUR WA Azahar two-point trial. R2858 switched and picked up the southwest lantern (2C17). R2859 targeted the southeast desk light (2C7E) and reversed the turns. Each run started with all four combinations of saved power on a ranch table.

All eight routes passed. Two pushes, two pulls and four turns followed the same support path for each direction regardless of power. Across updates 200–1649, each powered item kept its own light within 0.001 horizontal units of its model at light height 160. The maximum model offset error relative to the rotating table was 0.0111 units. The switch changed at 1365. Pickup transferred the selected item to pocket three at 1524 and its actor disappeared at 1531. Each fade changed range by ten units per update. The other lamp retained its state and position.

At updates 320, 829, 1248, 1400 and 1600 the crop above contained 78–92 near-white pixels with the lantern on and zero without it. This measures the lantern highlight only. Desk light checks use the native light position, range, tint and activation. Recovery matched the initial saves without saving the pickup. Other support heights, indoor brightness comparisons and physical performance remain open.

### Three lamps on a moving table

The same `check_table_lights.py` command compares R2861 and R2862. Add a powered exotic lamp (29E6) on the northwest cell to the four R2859 layouts. R2860 used a green lamp that was ineligible for tabletop placement and is excluded. Turn the table, switch the desk light and pick it up. Across updates 200–1649 count a missing point whenever at least two lamps are lit but only one point is active.

| Initially lit in addition to the exotic lamp | Before | After |
|---|---:|---:|
| Neither | 159 | 0 |
| Lantern | 1,324 | 0 |
| Desk light | 1,165 | 0 |
| Both | 1,324 | 0 |

The compact table never spanned the 96 units required for a spatial split. Counting the third lamp, even when dark, disabled independent assignment. The trial now records powered slots in one 32-bit mask during the existing scan. When exactly two are lit, or a compact group has no spatial split, retain a powered secondary anchor if possible. Otherwise isolate one powered slot distinct from the previous primary. A lone survivor can stay on the secondary point. This uses the existing two processes.

The support paths matched and all eight recovery checks passed. With one or two powered lamps, R2862 also checked the points against the expected pivots within 0.02 units horizontally at height 160. With all three lit, two lamps share a point. The active count cannot prove the brightness or exact position of the shared light. See the [distant lamp comparison](#a-dark-lamp-beyond-the-table) for the next test. Rapid reversals and actual frame delivery remain open.

### A dark lamp beyond the table

Add a switched-off green floor lamp (2A28) at (45,29) to each R2862 layout. Run `python tools/check_table_lights.py local --ffmpeg PATH` against the private recordings. The table still starts at (40,28). R2863 used the previous two-point trial. When all three tabletop lamps were lit, the widest gap separated the dark lamp from the table and one process went unused. This lasted 159 updates in B after switching the desk light on and 1,165 in D before switching it off. A and C never powered all three at once.

R2864 rejects a split with no lit piece on one side. It can still choose the other axis, then use the compact assignment if neither works. The trial now skips both axis scans entirely when at most two candidates are powered. The host tests cover dark pieces to either side, a valid alternate axis and both traversal orders in a 32-lamp aisle.

All four R2864 routes retained the expected active count. For every update from 200 through 1649, check the distant actor remained present and off. Compare the unordered active point positions, RGB values and ranges against R2862 without that actor. All 5,800 comparisons matched exactly, including the desk switch and pickup. The recovered layouts retained all five records. This measures active light parameters. The rendered contribution during fade and physical GPU time remain unverified.

### Rapid lamp switching

Run `python tools/check_lamp_reversals.py local --ffmpeg PATH` against the private EUR WA Azahar recordings. The first 13 use two lamps. Use the R2859 table, lantern and desk light with all four initial power combinations. Start at update 260. Send ten two-update A presses per block at intervals of 8, 9, 10 and 11 updates, allowing 150 updates per block. First target the desk light. Repeat the four blocks alternating between the desk light and lantern. The harness sets the resident position before each press to isolate switching from walking time. Finish with Y on the lantern.

R2865 C lost the desk light's assignment as soon as it switched off. At update 271 the original point still had range 10 while a second point began at range 10 at the same position. R2865 D moved a fading point between lamps at 879. Active flags alone missed both problems. Compare all positive ranges, including those on inactive points, with independent ten-unit steps per lamp.

The trial retains the nearest slot bit until the native fade ends. It clears movement and listener history immediately and keeps no actor pointer. R2866 B encountered Wisp at 255 and missed the first four switches. Record that separately and repeat B in R2867. R2868 isolated the change from the single-point build. All four final routes passed 80 switches each, including 20 mid-fade restarts across C and D. No positive range jumped between lamps or appeared twice at the same pivot. Clip 159 started one update before each power change and clip 12 returned five updates after. Pickup used clip 166 at 1522, occupied pocket three at 1524 and removed the lantern actor at 1531. Recovery matched the initial files without saving the pickup.

These checks measure point position, range and timing. Check visible brightness during fades and reassignment with more than two lit pieces separately.

### Rapid fluorescent restarts

R6157 exposed an extra material tick when turning off a desk light during startup. The town actor advanced after the player released A but before dispatch. At update 873 the indoor shade had reached zero while the outdoor one still showed 0.1. The animation counter could also differ while the lamp looked dark. At release, keep the current and submitted levels and the phase word for the one queued fluorescent switch if still starting. Use those scalars only for a successful manual shutdown with a ready material, before the existing first shade step. Clear the snapshot at dispatch, retirement or room reset. This adds no per-actor storage or new scan.

Run `python tools/check_rapid_shades.py local --ffmpeg PATH` on the private EUR Welcome amiibo captures. Use the R6138 room pair and R6136 four-tile town pair. In U and V move the snowman one tile east to reverse which trial point owns the switched piece. For A and B replace slot 34 of the 32-lantern aisle with a desk light. Use alternating and fully lit surrounding columns respectively. Press A for two updates ten times per block at 8, 9, 10 and 11 update intervals starting at 220, 340, 460 and 580. Follow with four presses per block at 16, 20, 24 and 28 update intervals starting at 700, 850, 1000 and 1150.

R6161 Hardware32 and R6162 two-point trial each matched all 56 switch edges, heading, reach clips and seven material words per route against R6157 indoors. Each build covered six outdoor routes and 6,660 compared updates. The dense runs had 32 active actors in Hardware32 and 24 in the trial, with 32 saved reservations in each. Inventory and recovery checks passed. The original R6157 V route entered action 15 and missed four inputs, so exclude it from baseline counts. Z, A and B each went from 628 updates with at least one differing material word to zero. This count includes counter differences, not just visible frames.

Two additional corrections apply only to the experimental two-point build.

- If a tap interrupts an independently lit fluorescent lamp, decay the last submitted level by 0.2 per update using the full tint. R6158 had 30 point timing differences in each desk light assignment. R6162 had zero. The other lamp retained its position and diffuse tint.
- If both points are occupied, keep a newly switched fluorescent lamp out of the powered group until the update following its first positive shade sample, with a 36-update bound. In R6158 the second pivot moved away from its resting position on 330 of the first 480 sampled updates in each dense layout even though the desk shade was dark. R6162 kept both points steady through those rapid taps. During updates 580–679, the largest range in mean red over four 12 × 12 patches fell from 48.69 to 0.24 for A and 38.51 to 0.03 for B. Exclude the initial camera tilt.

These tests do not establish independent illumination for more than two active sources, the response to simultaneous changes on different fixtures, or real 3DS performance.

### Alternating lamps during startup

R6165 Z turned the ground light on at update 231 when the second desk light was tapped. Neither shade had emitted yet. Across U, V and Z the standard path had 16, 16 and 46 updates respectively with a positive enabled radius while both previous shade samples rounded to zero at six decimals. R6171 had zero in all three. In the two-point trial R6164 B also shifted the aisle light from x=1392 to 1360 at 231. R6172 B kept x=1392 through 238.

Track pending fluorescent starts by slot in the existing light scan. On overlapping taps the standard path uses the previous shade gain before combining tints. Ignore residuals below 0.000001, including the observed 2^-25 after shutdown. Keep the independent fade for an isolated tap. The trial delays each pending start separately when both points are busy. Drop absent slots and clear on retirement or scene reset. Samples expire after 36 updates without a fresh tap. The fixed tracker uses 32 floats, 32 age bytes, two masks and a flag. It retains no actor pointers.

Run `python tools/check_alternating_lamps.py local` on the private EUR Welcome amiibo captures. Compare R6165 rooms A–D with R6171 Hardware32 and R6172 trial. Face east beside the south desk light and alternate with a lantern or a second desk light one tile north. Reset the player beside the target on each press. Begin at 220, restart every 140 updates and press A for two updates four times per block at intervals of 8, 10, 12, 14, 16, 20, 24 and 28 updates. Include pairs starting with the north light on or off and two aisle layouts with both targets off.

- The initial Y setup failed the tile clearance check at (42,28) in R6173 Y. Retain that protection. R6173 U/V use the same two reserved lamps in the cleared aisle fixture. R6172 Z was in player action 15 on the first press and missed seven taps. R6174 Z repeated that route from idle.
- Each build passed 256 switch edges across eight routes and 9,200 updates of heading, animation clip, both power states and both seven-word shade records. Inventory and recovery checks passed. Dense routes had 32 active in Hardware32 and 24 in the trial. These checks do not measure full scene exposure, natural walking between taps or physical hardware.

R6176 corrected a second fade after overlapping taps. When a group went dark and lit again the engine grew the point radius from 10 to 100 while the shade was already controlling brightness. The shortest fluorescent pulses could end before the ground received light. Set the radius to 90 before the native increment for a lit mixed group, just as for a single tap. Leave the unlit radius at zero. No extra state or scan is required.

The same checker now verifies both RGB triplets against the two prior indoor shade samples and checks enabled state and radius on every paired update. R6171 U/V/Z and R6173 U had 6, 6, 48 and 45 short-radius updates. R6176 had zero across the four pairs (4,600 updates). All eight routes passed the state and recovery checks again, including the four 32-actor layouts. These are point parameters, not measured brightness at every ground pixel.

### Three lamps during rapid switches

The same checker compares R2869 and R2871 using a powered yellow exotic lamp in the northwest corner of the table. All four profiles retested the 80 inputs, reach clips, lantern pickup and recovery. R2870 B spent the start of the route in action 15 and missed 13 switches. Use the complete R2871 repeat for the comparison.

With three powered lamps, grouping by the previous nearest slots sometimes combined yellow and white at the nearer white lamp. Across updates 200–1499 the yellow contribution moved from its pivot for 8, 198, 8 and 63 updates respectively. The trial now checks for two distinct native colours when neither spatial split works. It groups identical colours and preserves the secondary assignment where possible. No extra light process or persistent buffer is needed. Missing tints and three or more colours retain the previous fallback.

R2871 kept the yellow contribution at (1296,160,912) with range 100 throughout all four tests. In profiles B and D the lantern starts on. Across 100 frames per profile at updates 410–509, the mean green channel in a snow patch (columns 114–146, rows 118–127) ranged from 144.68–160.16 and 141.24–144.69 before the fix. Afterward the ranges were 141.28–144.69 and 141.20–144.68. The two white lamps still share one point when all three are lit. The [handoff tests](#smoothing-a-shared-light) address abrupt movement between those lamps. Compare those transitions against indoor footage before claiming a visual match.

Successful switches used to queue a stack of notices over the right of the top screen. In those same frames, the notification crop (columns 286–393, rows 90–229) had 1,164–1,198 pixels per frame with all channels above 220. R2871 had zero. All builds now keep successful switches in the diagnostic log and suppress their HUD notices. Failure feedback is unchanged. Only the emulator trial uses two light processes.

### Smoothing a shared light

Use `python tools/check_lamp_reversals.py local --ffmpeg PATH` on the same three-lamp recordings. When switching changed the nearest white lamp, the point could jump 32 units. In the two-point trial a change of group membership can now move a point over eight updates if the new pivot is at the same height and within 32 units. A reversal starts from the current position. Larger gaps and changes of height still snap. The existing twelve-update transition between nearest lamps in a stable group is separate.

Measure the first marked frame of each update 410–509 in B and D. The green step is the largest change in mean green across the snow patch above. The RGB step is the largest mean absolute channel change across two wider strips beside the player (rows 100–143, columns 85–159 and 216–284). Both use 0–255 channel levels.

| Trial | Largest position step in four routes | Green step B / D | RGB step B / D |
|---|---:|---:|---:|
| R2871 original | 32 | 3.35 / 3.48 | 17.20 / 17.20 |
| R2872 position only | 4 | 26.65 / 26.77 | 11.84 / 11.47 |
| R2874 fade moving point | 4 | 3.33 / 3.55 | 3.73 / 3.85 |
| R2876 fade both | 4 | 1.97 / 1.70 | 4.10 / 3.70 |

Moving the point without adjusting intensity made the nearby snow flash. R2874 interpolated reciprocal intensity for positive channels during motion. R2876 also eased the stationary lamp's contribution when both points were already active and the groups changed. This adds one shared counter. R2876 had the smallest peak in the snow patch and a slightly higher B peak in the wider strips than R2874. All 320 R2876 switches passed. The screen measurements cover two profiles and a specific night scene. They cannot establish an indoor match or console frame cost.

Run `python tools/check_table_lights.py local --ffmpeg PATH` to replay the R2873 position-only and R2875 final table checks. In both sets of four recordings the table followed the original route and the yellow point followed the back corner within 0.02 units per horizontal axis. In B, the front point moved four units per update toward the desk light after switching on and back toward the lantern after pickup. In D it returned to the lantern after switching the desk light off. The eight routes retained the expected active counts and recovered their initial saves.

### Indoor tabletop lamp comparison

Run `python tools/check_table_reach.py local --ffmpeg PATH` with the private EUR WA captures. The house has its ceiling light off, a ranch table at room slot 44 and an exotic lamp, lantern and desk light at upper slots 27, 35 and 36. The town uses the R2861 table layout. Load four combinations of lantern and desk light power, leaving the exotic lamp on. Face north 31 units south of the targeted lamp. The driver sets the approach position before each press.

R2877 is the indoor reference for the rapid two-update taps from R2876. All 320 switch contacts already matched, but outdoor clip 159 held for three extra updates per press. Tabletop lamps were taking the generic decoration path. All builds now use the ordinary switch release timing for an upper item identified by the existing lamp classification. Floor switches, wall actions, non-lamp decorations and the separate lighting experiment retain their respective routing.

R2878 matched indoor power, clip and return to standing for all 320 taps. Clip 159 began two updates after the press, contact followed on update three and idle returned on update five. The game used action 98 indoors and the plugin used 196 outdoors. The four lantern pickups matched clip 166, shrink state and actor removal timing.

R2879 indoors and R2880 outdoors held A for 1–18 updates, first on the desk light and then on the lantern. R2880 A began in dialogue action 15. Use the complete R2881 A repeat. Across 144 pairs, player clips, standing timing, switch and shade states matched. The first two lengths switched on update three. Lengths 3–17 switched one update after release began in the input trace. Length 18 did not toggle either item.

For updates 410–509 of R2877 and R2878, sample the lantern glass in columns 137–145 and rows 106–111 indoors and columns 127–134 and rows 60–64 outside. Mean RGB levels were 248–249 indoors and 252–253 outdoors when on. When off they were 225–247 indoors and 140–146 outdoors. The indoor camera, room illumination, nearby lamps and floor differ from the village. See the [neighbour lighting controls](#unlit-lantern-glass) before changing the model. This confirms switch contrast in both scenes and leaves brightness parity open.

### Unlit lantern glass

Run `python tools/check_lantern_glass.py local --ffmpeg PATH` on the 36 private EUR WA Azahar recordings, including the follow-up below. Use the same table as the reach test, start with the lantern off and vary the exotic lamp behind it and the desk light to its right. A–D are in the main room with the ceiling off. U, V, Y and Z use the outdoor two-point trial. R2882 kept the low outdoor camera. R2883 and R2884 pressed A twice on the desk light to reset the camera and restore its initial power before measurement.

Mean of all three channels on a 0–255 scale, first marked frame per update from 410 through 509. Each crop is 9 by 6 pixels. The top left is (137,106) indoors, (134,128) outdoors in R2882 and (129,37) outdoors in R2883–84. Compare changes within a row. The scenes have different light sources, materials and camera angles.

| Scene | Both off | Exotic only | Desk only | Both on |
|---|---:|---:|---:|---:|
| R2882–83 house at night | 151.11 | 224.51 | 235.82 | 247.32 |
| R2882 town at night, low camera | 136.06 | 136.19 | 145.90 | 145.66 |
| R2883 town at night, play camera | 143.28 | 142.73 | 152.85 | 152.84 |
| R2884 house in the morning | 218.22 | 240.19 | 243.80 | 244.48 |
| R2884 town in the morning | 252.29 | 251.99 | 252.31 | 252.36 |

With both neighbours off at night, the play camera and house differed by 7.83 levels. With both on they differed by 94.48. The rear lamp alone raised the indoor reading by 73.40 and changed the outdoor reading by less than one level in either camera. The house mixes illumination across the room. A local outdoor point produces a different response on this surface. The experiment does not separate surface orientation, shadow, weather and ambient colour.

In all 12 pairs the lantern's target, current and submitted material values were zero in the measurement window. Switch it on at 653 and off at 853. Each five-update fade, the material counters and the player clip matched between scenes over 590 updates per pair. All 24 recovery checks passed. The morning town reading is already near saturation with no powered furniture. A fixed brightness increase would leave no useful daylight headroom. The [position and cedar controls](#exchanging-the-lamps-and-testing-cedars) isolate the position effect.

### Exchanging the lamps and testing cedars

R2885 repeated R2883 at night with the desk light behind the lantern and the exotic lamp on the right. Compare the same 100 frames and crops. Keep the power settings attached to positions when exchanging the two models. Check the player clip and lantern material sequence again after measuring the glass.

| Scene | Both off | Rear only | Right only | Both on |
|---|---:|---:|---:|---:|
| House, exotic behind | 151.11 | 224.51 | 235.82 | 247.32 |
| House, desk behind | 150.96 | 235.80 | 224.43 | 247.27 |
| Town, exotic behind | 143.28 | 142.73 | 152.85 | 152.84 |
| Town, desk behind | 142.87 | 142.84 | 152.35 | 152.64 |

Indoors the response followed the lamp model. Outdoors the right-hand source raised the reading by 9.48–9.57 levels. The rear source changed it by less than one level in either arrangement. This is consistent with a directional response on the visible face of the glass. It does not identify a particular material parameter or prove that the rear source fails to illuminate other surfaces.

R2886 started from R2884 U with all three lamps off. On disposable copies place a single cedar (79 hex) at (40,27), (39,29), (42,29) or (39,28). All sites were empty. Check the tree and exposed glass in frame 418. Mean glass readings were 252.28, 252.25, 252.25 and 252.28 against 252.29 without a cedar. The trees were visible but none produced measurable shade on the glass. The four material sequences matched the control. A shaded daylight comparison remains open. Verify that a test location actually darkens the model before using it to tune exposure.

## Independent lamp and sign states

Run `python tools/check_light_walk.py local --ffmpeg PATH_TO_FFMPEG` with the same private A and D layouts. R2759 has both the lamp and the sign on. R2763 switches only the lamp off, R2764 only the sign, and R2765 both. The copies differ in saved switch flags and checksums. The checker reconstructs the expected files from the original layouts. All four conditions matched the same 4,200 player positions, active sets and matrix masks in each town. Both devices had a matrix at the closest sample to Z 1360 on all ten legs per condition.

The samples use the mean across all RGB values on a 0–255 scale. For the lamp use columns 235–279 and rows 38–99. For the sign use columns 240–282 and rows 108–157. Compare on and off while keeping the other switch fixed. Both regions brightened in all 40 paired checks per device. The lamp region gained 7.43–19.76 and the sign region gained 4.51–12.53. These differences verify the saved appearance of both devices when loaded together.

The player crop at columns 182–221 and rows 65–125 changed much less. Comparing both on with both off, mean red changed by +0.87 in A and +0.78 in D. In D individual differences ranged from −1.33 to +1.32. Compression and movement can affect differences this small. The outdoor manager still selects a single nearest source. The test does not establish combined light spill, indoor brightness parity or identical transitions as the nearest source changes.

### Earlier fallback measurements

The [walking tests](fallback-walk.csv) use the R2302 corridor and the exact endpoint checks below. The private EUR WA driver enabled the optional method at cap 32. R2352–54 forced smaller allocations in an otherwise normal stage. R2352 waited for the primary to fall below 96,000 bytes and borrowed 192 KiB. It recorded 133 model refusals. R2353 used 256 KiB at the same threshold and had no refusals. R2354 reserved 256 KiB below 128 KiB and reduced two-tile gaps from 44 to zero. The later [Continue comparison](#walking-after-save-and-continue) tests when to use that earlier threshold.

R2358 and R2367 used a temporary 128 KiB native child heap in the stage after the primary moved into structure memory. This left a measured 416,928-byte opening. The driver released the temporary child at bank teardown. R2358 used the new selection logic. R2367 kept the old minimum opening of 512 KiB. The artificial allocation and simulated controls are absent from the packaged builds.

| Policy at the same stage pressure | Exact stops / 80 | Model refusals | Gaps at 1 / 2 / 3 tiles | Minimum live | Minimum stage after allocation |
|---|---:|---:|---:|---:|---:|
| Previous minimum, R2367 | 79 | 1,309 | 1,832 / 3,432 / 15,491 | 6 | No allocation |
| On-demand fallback, R2358 | 80 | 0 | 0 / 44 / 2,454 | 12 | 154,784 bytes |

Both runs reached all 80 destinations. The old policy missed tabletop item 9 at U's fourth east stop. Each R2358 copy allocated the fallback once, with primary openings between 68,828 and 95,412 bytes. Gaps count missing matrix updates, not visible frames. A refusal counts each attempted admission, including retries.

The [house test](fallback-house.csv) used the same pressure allocation with eight 32-piece saves. R2362 checked initial town entry and three house returns per copy. All 32 approaches had 32 ready actors, matching tabletop poses, links and power, with no model refusals or pressure evictions. D, U, Y and Z used the fallback on each approach. A, B, C and V never needed it. The smallest measured openings during the checked intervals were 151,712 stage bytes and 402,908 structure bytes. Tests compared inventories and layouts without saving. These emulated runs do not establish physical console headroom or cover every building allocation.

Run `python tools/check_fallback_pool.py local` and repeat with `--house`. Walking word 60 bits 20 and 21 mark the allocated and selected secondary pool. Word 63 reports stage space. R2358 and R2367 use words 14–15 for temporary and secondary heap sizes. House traces follow the door approach format with word 61 holding stage space in bits 0–19, secondary KiB in 20–29 and the temporary allocation check in bit 31.

### Saving with the fallback active

Use `python tools/check_fallback_saves.py local` on the private EUR WA captures. Each save starts from the R2358 setup with 48 records and the 128 KiB temporary stage allocation. Walk the first three crossings, then face north at X 1296. Tap A at update 1420, move to the cushion approach at 1580, walk north for five updates at 1690, and pick up the cushion with Y at 1810. Start at 2065 and A at 2173 and 2273 request Save and Quit. Add Down at 2235 for Save and Continue.

For even profile indices the cushion uses shelf 39 and X 1616. Odd indices use shelf 32 and X 1072. Both start at Z 912. The occupied site stopped the player at Z 911. Pickup moved the cushion to the first empty pocket by update 1811. Cold starts repeated the route without pickup, passed Z 900 and returned to the table at 1900. The test compares all 48 initial and 47 remaining record indices across the three crossings using the 30-update masks.

The checker constructs generation 43 from generation 42 by zeroing the selected ten-byte record, flipping just the two power bits of device 4 for a successful switch, and updating the generation and checksum. It compares both files byte for byte, the native save stamps and pending layout, all four residents' pockets and dressers, the town and building checksums and the eight tabletop devices' power and sibling links. Walking words 14 and 61 change at update 1260 to generation and packed dresser/pocket item IDs. A continued visit starts a new sample sequence.

- R2371 and R2372 used Z 892. A did not change the device at this distance. Keep these as pickup-only observations. R2378 and R2383 repeated at Z 879 and restored the changed power. Both initial quit drivers stopped on the save screen after writing the files. They did not verify return to title.
- R2376 used Z 879 and Save and Continue. R2377 booted from the resulting files. The first 420 updates after Continue had eight model refusals (D one, V six, Z one). No saved item within one tile lacked its first matrix update during samples 70–419. This route needs separate performance follow-up.
- R2387 repeated Continue and placed the player at the table after returning to town. All eight profiles matched the saved power at 250. A at 270 restored the previous power by 410 without another save. A and B no longer needed a secondary pool on this approach.
- R2389 continued pressing A on the save screen until returning to title in all eight copies. Six used the fallback during pickup and save. B and C had only 396,448 stage bytes available at refusal, below the required 401,408. They kept the single pool with 18 and 40 model refusals respectively. Both still saved the correct inventory and layout.
- R2388 started with fresh copies from R2387 for A/B/U/V and R2389 for C/D/Y/Z. In each copy flip the low bit of the final checksum byte in slot 1, leaving generation 42 and the journal intact. All eight recovered generation 43 byte for byte, restored all 47 remaining pieces over the walk and kept the cushion in pockets. The six copies using the fallback at the table and the two without it (B and C) all responded to the second A press at 2150. The switch reversed by 2260 without another save.

The three initial pairs used 4,800 samples per boot. R2387–89 used 5,400. Every cold restart passed the inventory and layout checks. The recovery result applies to a damaged newest slot with a matching journal on EUR WA Azahar. It does not cover simultaneous journal loss or physical SD faults.

### Walking after Save and Continue

R2389 B and C lost 20,480 bytes of aligned stage space at updates 507 and 133 respectively. Neither sample recorded a furniture admission. The opening fell from 416,928 to 396,448 bytes. Those traces lack allocator names. The later TV reproduction explains a matching drop in B but does not identify the original requests. A separate failure appeared in R2376 after Continue even with the secondary heap active. Both heaps could fall below 96,000 aligned bytes. R2394 V reproduced this with 94,636 bytes in the primary and 89,008 in the secondary at update 129.

Run `python tools/check_continue_walk.py local` for the [per-copy measurements](continue-walk.csv). Use the same EUR WA corridor, 48 saved records and 32 active slots. Reserve a 148 KiB temporary stage child to reproduce the smaller opening, or 128 KiB for the previous case. Three 420-update crossings precede the switch, pickup and Save and Continue sequence from R2376. Repeat three crossings after returning to the village. Verify the 47 remaining records, inventory, journal, links and power. After east-side pickup an additional distant record may fill the free slot. Require every other expected record and 32 ready actors there. West-side pickup reduces the west count to 21.

| Stage test allocation | Run | Secondary policy | Matched stops / 48 | Refusals before / after | Gaps at 1 / 2 tiles combined |
|---|---|---|---:|---:|---:|
| 148 KiB | 2393 | Previous minimum, no pool | 48 | 321 / 390 | 598 / 1,692 |
| 148 KiB | 2394 | 240 KiB on demand | 48 | 0 / 12 | 0 / 81 |
| 148 KiB | 2395 | 248 KiB on demand | 48 | 0 / 11 | 0 / 86 |
| 148 KiB | 2400 | 240 KiB early | 47 | 0 / 0 | 0 / 0 |
| 148 KiB | 2407 | 240 KiB with density check | 48 | 0 / 0 | 0 / 0 |
| 128 KiB | 2396 | 264 KiB on demand | 48 | 0 / 5 | 0 / 80 |
| 128 KiB | 2403 | 256 KiB on demand | 48 | 0 / 8 | 0 / 86 |
| 128 KiB | 2402 | 256 KiB early | 48 | 0 / 0 | 0 / 0 |
| 128 KiB | 2408 | 256 KiB with density check | 48 | 0 / 0 | 0 / 0 |

On-demand trials waited for less than 96,000 bytes. Early trials switched below 128 KiB. R2400 V reached only X 1038 at its first west stop despite sustained input. The [winter controls](#winter-corridor-controls) reproduce that path. R2407 and R2408 use the earlier threshold only when the retained set exceeds the actor cap. Both kept at least 150,432 stage bytes free in the measured windows. Each still had 1,404 three-tile gaps and a minimum of 12 active pieces. The tests establish neither uninterrupted rendering nor physical frame rate. The 128 KiB reserve and 8 KiB overhead allowance are unchanged.

R2412 repeated the [32-piece house route](fallback-house.csv) with the density check. All 32 rows matched R2362 apart from the run number, including the pool size, stage and structure openings, player position and ready count. No extra pool was allocated in A, B, C or V.

## Checking which pieces return

Run `python tools/check_stream_order.py local` to reproduce the [order comparison](stream-order.csv) on the private R2302 walking fixtures. At each stop, check the two 32-bit words of the active record set and the set with at least 30 matrix updates. R2302 produced the same record sets across all eight copies, with mask `F0F0E739CFFF` in the east and `0F0F18C63335` in the west. These expectations are specific to this route. Check each active table's unparented marker, a shared link below 38 for its two children, distinct links across tables and the saved power of each child against byte +834. This checks consistency between siblings. The trace does not include the native table slot needed to independently verify link ownership.

Count a missed stop if any of those checks or the endpoint position fails at update 390. For each pass walk backwards from 390 until a check fails. The first update of the uninterrupted match gives the settling time, with 391 for a miss. Also report the total updates and longest continuous interval below 16 active actors after initial warmup. These are game updates, independent of emulator speed.

R2336–38 change only ties among incoming pieces at the same player or camera distance during ordinary walking. R2336 sorts by base item ID. R2337 starts with the lowest projection along the direction of travel. R2338 reverses that projection. Keep the previous rank as the last tie breaker. Preserve grouped entry and the special last tabletop request. R2342–44 change only ties among equally distant eligible actors selected for removal. Prefer the highest ordinary view rank, most matrix updates or fewest matrix updates respectively. R2348 measures distance to the nearest footprint cell instead of the game anchor for all shapes. None of these trials transfer an actor or reduce allocation reserves.

R2337 Y at update 1230 demonstrates why counts alone are insufficient. The east stop had 32 actors, but record 13 (fan) occupied a slot while tabletop device 9 was absent. At update 1132 the registry was full and the request had no eligible victim. The fan anchor was only one tile farther away than the table anchor. The two-tile replacement margin kept both from changing places. At update 3750 a separate model refusal left only 29 actors.

| Run | Matched stops / 80 | Gaps at 1 / 2 / 3 tiles | Minimum live | Updates below 16 | Longest dip below 16 |
|---|---:|---:|---:|---:|---:|
| 2302 control | 80 | 1,464 / 2,926 / 14,119 | 7 | 352 | 32 |
| 2336 | 80 | 1,571 / 2,716 / 12,359 | 9 | 372 | 28 |
| 2337 | 78 | 1,714 / 3,307 / 13,802 | 7 | 364 | 32 |
| 2338 | 79 | 1,458 / 3,009 / 13,971 | 5 | 357 | 36 |
| 2342–44 each | 80 | 1,464 / 2,926 / 14,119 | 7 | 352 | 32 |
| 2348 | 80 | 1,956 / 3,197 / 14,672 | 7 | 386 | 32 |

Keep the existing order. R2336 settled by update 305 on every pass compared with 343 for the control, but had more adjacent gaps and spent longer below half capacity overall. R2338 lost two devices at U's final east stop. R2342–44 gave no measurable advantage here. The normal matrix counter saturates at 30, so those last two removal rules cannot distinguish ages among mature actors. R2348 preserved endpoint membership but increased gaps at every measured distance. These results concern the single-pool walking route only.

## Reusing an idle cushion

Private EUR WA Hardware32 trials reused a loaded plain cushion (2D42) when an identical one entered range. Both records kept their dresser reservations. After the destination clearance check, the active slot switched to the incoming record and its loan. The collision footprint and both native position samples moved together. The trial required the same rotation and height, no attached pieces, no saved power or song, and a ready actor outside the current grip and seat. No model detail changed.

The [walking comparison](stream-reuse.csv) uses the same 48 records and ten crossings per copy as the single-pool experiments below. R2306 allowed transfers under any qualifying pressure. R2315 also allowed earlier directional replacement of matching cushions. R2316 required a full 32-slot registry and used normal distances. R2317 combined that restriction with earlier replacement.

| Run | Transfers | Forced evictions | Model refusals | Gaps at 1 / 2 / 3 tiles | Minimum live | East 32 / west 22 |
|---|---:|---:|---:|---:|---:|---:|
| 2302 control | 0 | 1,504 | 1,288 | 1,464 / 2,926 / 14,119 | 7 | 40 / 40 |
| 2306 | 966 | 709 | 1,532 | 162 / 1,206 / 17,168 | 6 | 36 / 40 |
| 2315 | 937 | 829 | 1,788 | 251 / 1,965 / 15,719 | 9 | 34 / 39 |
| 2316 | 609 | 1,002 | 1,070 | 967 / 2,174 / 13,554 | 7 | 40 / 40 |
| 2317 | 529 | 1,150 | 1,273 | 1,296 / 2,179 / 12,093 | 6 | 40 / 40 |
| 2321 | 607 | 1,039 | 1,191 | 892 / 2,171 / 13,557 | 8 | 39 / 40 |
| 2322 | 1,000 | 764 | 1,743 | 29 / 1,281 / 18,945 | 10 | 36 / 38 |
| 2323 | 975 | 750 | 1,666 | 160 / 1,377 / 18,433 | 6 | 36 / 39 |

R2315 U stopped at X 1551 on the first east approach, short of the required X > 1580. Keep this failed route in the table. Every other route reached all ten endpoints. R2316 reduced adjacent gaps by 34% from the control with no loss at either end, but still dipped to seven. Counts measure missing matrices per record per update. A reused actor retains its update counter. The diagnostic also checked native and matrix X/Z against the new record from 30 accumulated matrix updates onward. No mismatch flags fired. This does not measure visible frames.

R2309 and R2310 compared ordinary restoration with the R2306 policy. On each of eight copies the target (shelf index 32 or 39) occupied the transferred slot until pickup. Five northward input updates stopped the player at Z 911 from Z 912. Positions, player clip, action, facing and both inventory words matched the control through pickup. Y at update 555 moved exactly one cushion to pockets at 556. Save and Quit retained 47 entries at generation 43. R2311 cold starts passed Z 900 through the cleared space. All residents' inventory bytes matched the expected transfer, and both layout generations and the current journal passed checks.

### Collision at both locations

At the first R2316 transfer opportunity, freeze subsequent streaming to prevent an immediate reload when the player returns to the old site. R2327 kept the original actor, R2328 transferred it and R2332 removed it without replacement. The eight copies exercised three record pairs (40 to 20, 39 to 18 and 17 to 16). Start 32 world units south of each centre, first at the old site and then at the new one. Apply five updates of northward input starting at offsets 60 and 130. Compare 31 samples per approach using `python tools/check_stream_collision.py local`.

The occupied site stopped the player after one unit in all cases. Following transfer, the old site allowed 11.761 units of travel on A, C and Y and 13.580 on the other five copies. Every sampled position, player clip and action matched the removed-actor control at that site. The unoccupied destination also matched the removal control before transfer. Both layout files and the residents' inventories stayed unchanged. This rules out residual collision on those approaches only. The fixture moved villagers away from the corridor and did not exercise seating or live restoration during the return.

Run `python tools/check_stream_reuse.py local` and `python tools/check_stream_pickup.py local` against the private captures. Word 62 bit 29 marks a transfer, bits 8–15 give the new record and bits 16–23 give the previous record plus one. Word 60 bits 28 and 29 flag actor and matrix position errors. Keep the optimization experimental until the remaining checks in [the plan](plan.md) pass.

### Consecutive removals under model pressure

In R2316 V, at updates 2689–2708, the same request for cushion 17 caused 20 consecutive removals. The largest aligned opening went from 67,372 to 88,560 bytes. Another removal at 2724 left seven active actors. The opening reached 181,376 bytes at 2725 and restoration resumed. All requests retained the 96,000-byte check.

The checker counts a run when consecutive town samples carry both model refusal 53 and the retirement bit in word 62. It includes a final unfinished run. Across all eight copies R2302 had 60 runs of at least eight removals, with a maximum of 19. R2316 had 44, with a maximum of 20.

R2321 preferred the farthest matching cushion among eligible victims when all slots were full. R2322 extended that preference to model refusals. R2323 limited the preference to matches within one tile of the farthest eligible distance. All three kept the ordinary replacement distances and excluded tables with active children. The counts of runs of eight or more fell to 49, 1 and 12 respectively.

Reject these three policies for now. Even R2322 left only 18, 15, 15 and 15 active actors on four east stops in C, U, Y and Z. Aligned openings there ranged from 67,328 to 95,104 bytes. The final probes reported model pressure without an eligible victim. Fewer consecutive removals can still leave a fragmented heap with a stalled restoration. Require endpoint recovery alongside the gap and minimum counts.

## Single-pool swap experiments

[Per-copy traces summarized](single-walk.csv) · [Comparison checker](../tools/check_single_walk.py)

Use the R2272 walking route with 48 saved pieces, an active cap of 32 and no secondary heap. Count ten endpoints per profile across ABCDUVYZ. At update 390 in each crossing, the original build had 22 active pieces at the west end and 32 at the east end. Check both the count and the endpoint position. The minimum active count during a crossing is a separate measurement. Repeated model refusals can remove several actors before the largest free block grows.

R2284 and R2285 delayed new requests more than four tiles away when more than 32 records were inside the retention radius and the model opening dropped below 128 KiB. R2285 also enabled earlier directional swaps. R2288 and R2289 repeated these variants but expired the hold after two restore polls with no player tile change. A private event value of 200 in the low byte of word 62 records a hold. The fixed buffer left some end positions partially loaded. The temporary buffer restored endpoint coverage in R2288 without improving one-tile gaps.

R2292 and R2293 instead gate only the early replacement of an actor five or six tiles away for a closer one ahead of the player. Require a full registry and check the largest contiguous opening before removing the actor. The driver marks a refused early replacement in bit 30 of word 62. R2292 uses the 96,000-byte request minimum and R2293 uses 112 KiB. Neither lowers the ordinary admission checks.

R2297 and R2298 poll immediately on tile crossings. R2297 refuses all experimental early replacements, while R2298 combines the faster poll with the 112 KiB gate. R2302 removes the experimental gate and uses the final policy. Previously a crossing could wait two additional updates before reconsidering the next piece. The revised single-pool Hardware32 configuration at cap 32 runs the usual restore check on that crossing. This changes neither the one-transition budget per ordinary update nor the 12-update idle interval. Lower caps and configurations with a verified secondary-pool method retain the previous timing.

Each row aggregates 80 crossings across eight isolated EUR Welcome amiibo 1.5 copies. Use the first-matrix definition above. Full east counts endpoints with 32 live actors out of 40. At each west endpoint only part of the cluster is in range. The trials use matching stick commands and endpoint targets. Exact player coordinates can vary with collision and the time at which an actor appears.

| Run | One tile | Two tiles | Three tiles | Actor removals | Model refusals | Full east |
|---|---:|---:|---:|---:|---:|---:|
| 2272 | 1,707 | 3,285 | 15,462 | 1,865 | 1,242 | 40 |
| 2273 | 1,969 | 2,571 | 10,127 | 1,838 | 1,254 | 39 |
| 2284 | 1,724 | 3,237 | 15,328 | 1,732 | 1,134 | 30 |
| 2285 | 2,026 | 2,605 | 10,555 | 1,758 | 1,156 | 29 |
| 2288 | 1,770 | 3,280 | 15,415 | 1,795 | 1,186 | 40 |
| 2289 | 1,960 | 2,588 | 10,220 | 1,801 | 1,226 | 39 |
| 2292 | 2,179 | 3,023 | 12,116 | 1,847 | 1,268 | 40 |
| 2293 | 1,976 | 3,197 | 13,901 | 1,841 | 1,235 | 40 |
| 2297 | 1,464 | 2,926 | 14,119 | 1,883 | 1,288 | 40 |
| 2298 | 1,633 | 2,835 | 12,689 | 1,854 | 1,266 | 40 |
| 2302 | 1,464 | 2,926 | 14,119 | 1,883 | 1,288 | 40 |

Prefer R2302 for the smaller number of adjacent gaps and full endpoint coverage. Compared with R2272, gaps fell 14.2% at one tile, 10.9% at two and 8.7% at three. Removals rose by 18 and model refusals by 46. A refusal counts a check, including retries. The worst active count still dipped to seven while walking. This change does not resolve fragmentation. All 40 final west stops retained 22 pieces. All 48 items received a matrix update during each final walk, inventories and layouts matched, and the checker found no active child without its table. These data cannot establish when a particular model became visible or whether console frame delivery improved.

## Limits and controls

The offline EUR Welcome amiibo 1.5 build for Azahar now tracks up to **180 pieces per resident**. Each display holds one real regular dresser slot, including each tabletop piece. Clothes and other items already in the dresser reduce your available capacity. A resident with 52 other dresser items can display up to 128 pieces. No game save fields were expanded.

Up to **24 nearby actors** can be live. A heavy group can exhaust the model or graphics budget sooner. These limits apply across the loaded area, including the edges of neighbouring acres. Try spreading crowded groups apart. A refused Display leaves the item in pockets. A saved piece waiting for room remains in the dresser. Leave its slot untouched. Pick up an active piece with Y to reclaim the slot.

Use pockets → furniture → **Display** as before. No new menu, cheat setting or hotkey is required.

## Furniture during the door fade

[Power and tabletop restoration](restoration.md) covers the subsequent fix for delayed shades, power and parent links.

Previously, restoration waited for normal player input and then polled every twelve updates. Blocked tiles could add a full poll interval each. On a cold start or a house exit the mod now starts during the opening circle. It waits for the village manager, local player, map, offline state and resident inventory. Only the restore path can run during the loading flag, while the door action (72) still owns input. Ordinary placement and interactions still require a fully loaded room.

At most four requests run per door update. Each request rechecks the model and graphics space including outstanding actors. A blocked or retiring piece ends the batch. Subsequent updates can try other records. If a pass exhausts its candidates with temporary deferrals, retry after three updates during the door animation. See the [endurance tests](endurance.md). Repeated blocked-tile alerts are limited to one during this early pass. If the door window is unavailable the normal input path polls immediately on entry. Walking, actor caps, save files and model quality are unchanged.

### Azahar measurements

EUR Welcome amiibo 1.5, offline, 650% speed limit, [developed layouts](developed.md). Each row covers a cold entry and two real house returns per profile. A diagnostic driver shifted the furniture grid around the house in memory for A, leaving some tiles unavailable. For the full cluster it moved the player to the saved grid in B and C. The driver recorded local player updates, native state, first model matrix, room loading, input and game ticks. It did not save those test movements.

| Run | Profile and test | First request | Last model drawing | First input |
|---|---|---:|---:|---:|
| R304 baseline | A, 17 models by update 210 | 77 | 178 | 66 |
| R304 baseline | C, 32 models | 77 | 109 | 66 |
| R305 after loading flag, one per update | C, 32 | 23 | 55 | 66 |
| R306 after loading flag, up to four | B and C, 32 | 23 | 34 | 66 |
| R308 during fade, standard build | A, 18 and C, 24 | 2 | 12–13 | 66 |
| R309 during fade, Hardware32 | A, 18 | 2 | 18 | 66 |
| R309 during fade, Hardware32 | B and C, 32 | 2 | 13 | 66 |

Drawing means every counted actor reached native state 2 and had at least one model matrix. The existing longer interaction checks still apply. In C the last model went from 1.52–1.54 seconds after control to 1.77 seconds before control in game time. R307 screen captures showed incomplete scenery with the later start. R308 showed furniture through the opening circle at update 12 and the surrounding models by update 20. A lamp shade could still change as its state settled. No guarantee covers every visible frame, tabletop dependency or console.

The longest measured R309 interval after input resumed was 46 ms through update 210. Transition work still took up to 192 ms in a single interval. This moves work earlier and does not eliminate loading time. Keep the conservative physical defaults until real hardware tests cover the fade and memory pressure.

## Upgrade, backup and recovery

Back up the town, both matching `sdmc/Vapecord/Outdoor-<resident>-<slot>.bin` files and any `Outdoor-<resident>.pending` file together before changing builds. The plugin accepts the 46-byte versions 1 and 2 and the 256-byte versions 3 and 4. It selects the newest valid generation with the correct resident, checksum and slot parity. A normal load leaves both slots unchanged. A verified newer pending copy can repair its slot on load.

When the layout changes, the mod stages a copy before the game commits and verifies the alternate slot afterward. The previous generation stays available. The native save and companion files remain separate writes. See [recovery steps and failure tests](recovery.md) before making further changes. Run the read-only audit on a closed copy.

```powershell
python tools/check_layout.py 'path/to/garden_plus.dat' 'path/to/sdmc/Vapecord'
```

Use `--player 2` for the second resident. Older builds cannot load version 5 and may instead pick an older generation. Restore a matching backup before downgrading. For uninstallation, collect furniture and save first.

## How the loader works

- The camera target can trail the player. Rank pieces by the smaller of their player and camera distances, using the larger horizontal axis difference in tiles. A camera target over four tiles from the player is treated as stale. Break ties toward movement and the camera. Predict one tile ahead only after a short move.
- Consider pieces within ten tiles, with one extra tile ahead. Retain existing actors through thirteen tiles under normal conditions. A table and its children use the same ground anchor. Restore a support first and unload its children first.
- Cache nearby and retained records in two six-word masks until a player or camera tile changes or the layout changes. Subtract active, dormant and deferred bits before scoring candidates. Scan set bits in ascending order to preserve tie breaks. Skip the eviction scan if no request is pending and all active anchors are retained. Refresh remote ownership in slices of twelve. Recheck a candidate before loading it. Inspect all reservations on initial indexing and before a manual placement. Active loans still receive live checks.
- At rest the game polls every twelve eligible input updates. A tile crossing shortens the wait to at most three. A successful nearby restore can schedule the next request one update later. Peripheral restores wait three. Outside the door fade, each scan starts or retires at most one actor. Native animation, collision, sound and graphics updates for live actors keep their usual cadence.
- If space is tight, only retire a farther actor when the incoming anchor is at least two tiles closer. Keep the inner three tiles protected. Inside six tiles only an incoming piece within two tiles can displace another. Check terrain and occupancy first. Preserve seats in use, gripped items, children on tables and playing music within retention range. Temporarily obstructed actors yield to other requests.
- The live actor mask remains 32 bits for 24 slots. Saved and deferred records use six 32-bit words each. The index and save scratch buffers have fixed sizes. File buffers live outside native callback stack frames. Version 5 stores a 12-byte header, 180 ten-byte entries and a four-byte fingerprint (1,816 bytes). A tabletop item retains the high X flag and a one-based support index including 180.

## Azahar checks

These checks used muted, offline Old 3DS emulation and disposable copies. The test driver populated groups with synthetic furniture and moved between checkpoints. It also supplied directional stick input and the normal Display, pickup and save controls. The installed plugin excludes that driver.

| Trial | Observations |
|---|---|
| R248 | Sampled the camera target at rest, during stick movement and after jumps. |
| R250 | Loaded a previous 24-piece file and added 104 backed cushions in the free dresser slots. Save and Continue wrote generation 5. Pickup and pocket Display at (86,55) changed the count from 128 to 127 and back. Save and Quit wrote generation 6 with the lamp off. |
| R251 | Cold-started generation 6. All eight groups returned. The lamp switched back on. In a separate 59-record pressure test, 52 candidates competed for 24 slots. Moving the table and its child to record numbers 180 and 179 in memory preserved the parent link across house visits. |
| R252 | A separate clone used the R251 code with the other 52 dresser slots cleared for a maximum-capacity fixture. Save and Continue and Save and Quit wrote generations 7 and 8. All 180 reservations and eight player checksums passed. A 181st Display retained the paper tiger. A cold restart restored the lamp state and all 180 distinct placements across 13 checkpoints. |

Five routes visited the same 13 locations. Four showed all 180 placements ready. On the first reverse route, the checkpoint after 135 updates missed the cushion at (83,68). The following route restored it. Standing on that tile deliberately postponed the cushion until the player moved. Three more approaches and a reverse run with 211 updates per stop all restored it. The cause of the original miss is unconfirmed. All 180 dresser items stayed intact.

The [checkpoint data](streaming.csv) count an actor as ready in state 2 after 30 model updates. During the R251 stick-input test between two groups, all saved anchors within five tiles horizontally and four vertically of the player had at least one matrix at each of 13 checkpoints. This rectangle is a diagnostic approximation. It cannot prove frame-by-frame absence of visible pop-in. Extremely dense groups can leave individual pieces waiting for an actor or sufficient contiguous memory.

Real hardware, other editions and other regions still need separate verification. The 180-piece test used light furniture and controlled movement. Do not assume every combination of 180 pieces can render together or that emulator timings predict physical frame delivery.
