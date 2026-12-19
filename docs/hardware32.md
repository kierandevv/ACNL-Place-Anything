# Hardware32 trial

This is a candidate for physical testing. [Installation and rollback](hardware.md#experimental-32-piece-hardware-test) · [Previous Azahar trial](density.md) · [Cycle measurements](hardware32.csv)

The [heavy furniture update](heavy.md) can replace the empty stage-backed model pool with a larger one after the buildings load. The figures below describe the initial allocation and earlier stress runs.

## Public seating allowance

The current Hardware32 test build reserves 36 work blocks for up to 32 displays and four public seats. See [bench trials and limits](developed.md#public-benches-and-fountains). Older measurements below predate this change.

## Memory layout

At the same 32 actors the previous build kept one graphics descriptor heap in stage memory. The hardware trial shifts 16 KiB from the device transfer back to the offline parent at startup. This is one unit of the game's ARM subtraction instruction. All startup literals and both console branches still have to match before the change. The total root reservation, DLL size, audio memory and graphics areas stay fixed.

| Allocation | Previous 32-slot trial | Hardware32 |
|---|---:|---:|
| Offline descriptor allowance | 36 KiB | 48 KiB |
| Required contiguous offline opening | 96 KiB | 108 KiB |
| Descriptor heaps using offline memory | 1 | 2 |
| Model pool with split | 528 KiB | 536 KiB |
| Model pool without split at 32 | 508 KiB | 492 KiB |
| Graphics per physical area | 168 KiB | 168 KiB |
| CPU actor work | 92 KiB | 92 KiB |

Both 23,704-byte descriptor heaps and header allowances fit in 48 KiB. Keep 60 KiB free in the offline parent at selection. Check ownership on both creations. If the offline check fails, both descriptors remain on the stage. In this fallback the hardware trial has less space for models than the previous trial. The game can reach the memory warning sooner. No graphics resources, switches, lighting, models, textures, audio or animation updates were removed or shared between actors.

Use the regular hardware profile for normal play. The dedicated build applies the new split even at its initial 12 or 16 cap. It accepts 1 through 32 from the test file. This setting limits simultaneous nearby actors. It does not change the 180-record companion file or reserve dresser space.

## Azahar route

On a muted disposable EUR Welcome amiibo 1.5 profile, Old 3DS emulation, use the [fan layout](density.md#mixed-furniture). Only the local driver seeds temporary dresser records and sends inputs. The packaged plugin uses the normal pocket workflow. The first pass grows from 16 to 20, 24 and 32. Later passes start with all 32 records. Each pass withdraws the backing item for slot 31, replaces it, leaves and returns twice, enters and exits the house, switches the green lamp twice and unloads the group. The desktop TV and fan must still be present. Ready means native state 2 and at least 30 matrix updates.

The 550% speed limit accelerates this route. All times measure simulated game input intervals. They cannot establish frame presentation or sound quality on a physical console. Each pass records 3,380 samples. The room transition and final open interval are excluded. Timing percentiles use adjacent samples with 32 ready actors at both ends. Heap sizes are in bytes, sampled every tenth input. The return column counts eligible input updates from resuming the outdoor trace. It excludes door loading.

## Ten-pass result

The route completed 10 house visits, 20 distance returns, 10 last-slot withdrawals and replacements, and 20 lamp changes. The occupied mask went from all bits set to `7FFFFFFF` and back on each withdrawal and replacement. The lamp switched off and on after each house visit. The full group was ready 74 outdoor updates after resumption on all ten returns.

Of 33,780 measured intervals, 23,675 had 32 ready actors at both ends. Each pass had a median, p95 and p99 of 33.426 ms at full density. The longest interval anywhere on the measured route was 33.545 ms. No measured interval exceeded 50 ms.

| Measurement in bytes | Previous fan trial | Hardware32 |
|---|---:|---:|
| Largest aligned model block at first full group | 97,440 | 105,632 |
| Margin above a single 96,000-byte request | 1,440 | 9,632 |
| Stage block | 107,828 | 103,732 |
| Offline block | 75,960 | 67,768 |
| Smaller graphics block at full group | 102,016 | 102,016 |

The extra 8,192 model bytes cost some spare stage and offline space. The minimum observed stage block stayed 5,428 bytes above the 98,304-byte guard. Each empty group recovered 548,696 free model bytes and 172,032 bytes in each graphics area. As in the earlier run, the first house visit moved the aligned empty model block by 3,072 bytes. The next nine visits ended at the same 544,928 aligned bytes. There was no downward trend over this route.

## Pressure and recovery before the allocator change

New 3DS emulation, 350% speed limit, same edition and town. Six more fans replaced cushions. With seven fans, a TV, a lamp and 23 cushions, 23 actors became ready. The largest aligned model block was 89,248 bytes. The guard kept all 32 records backed and left the remaining nine inactive.

Removing six fans via their dresser reservations temporarily reduced the live registry to 17. The game table still reported 23 entries for 12 inputs. The benchmark now discards intervals while those counts disagree. The normal game continues to require agreement before it admits another actor. This diagnostic correction followed the capture.

Restoring the six records as cushions gave 25 ready actors in place. Although 204,600 model bytes were free, the largest aligned block was still 89,248. Leaving the cluster and returning recovered all 32 without a restart. A second distance return and a house visit also restored 32. Both lamp switches worked. The final unload returned 548,696 free model bytes and both full graphics heaps. Avoid moving live game-owned allocations to compact them. Fragmentation remains a practical density limit.

## Fragmentation follow-up

[Trace results](fragmentation.csv) · EUR Welcome amiibo 1.5 on muted Azahar. The previous pressure run exposed two limits. With all seven fans, the pool had only 93,156 bytes free in total. After six fans were exchanged for cushions there were 204,600 free bytes, but the largest aligned opening was just 89,248. The second case was avoidable fragmentation.

### Change

In Hardware32 at limits 25–32, choose the game's **smallest fit** policy once when the first bank creates its private model heap. Each allocation uses the smallest suitable hole, keeping a large opening available for subsequent requests. The original policy uses the first hole that fits. The native allocator still owns alignment, locking, splitting, merging, freeing and teardown. No live pointers are moved. No resource quality or update settings change.

The EUR `sead::ExpHeap` layout has the policy byte at offset `0x74` and the used-list count at `0x90`. The native setter assigns the policy byte. Check the heap type, requested size, zero used count and original policy before selecting mode 1. Any failed check leaves the existing policy intact. No change to indoor heaps, graphics heaps, standard builds or the 96,000-byte aligned admission check per incoming or pending model. Smallest fit may inspect more free blocks during allocation. There is no extra scan per rendered frame.

### Controlled comparison

New 3DS emulation at a 500% speed limit. R277 and R278 used the same temporary layout, model pool and movement sequence. Only the model allocation policy changed. Add records to reach 16, 20, 24 and 32. At update 1,360 remove the six extra fan reservations together. At 1,510 replace them with cushions. Measure at 1,660 before leaving the area. A ready actor has reached state 2 and at least 30 matrix updates.

| Check | First fit | Smallest fit |
|---|---:|---:|
| Ready with seven fans | 23 | 23 |
| Aligned block after withdrawal | 96,020 | 96,020 |
| Ready in place after replacement | 25 | 32 |
| Total free model bytes after replacement | 204,600 | 108,348 |
| Largest aligned model block after replacement | 89,248 | 96,020 |
| Empty model bytes after unload | 548,696 | 548,696 |

The smaller total free count reflects seven more live actors. The remaining contiguous margin above a single request was only 20 bytes on this run. An earlier dresser experiment gave equal results for the two policies. Neither a full group nor successful recovery is guaranteed for every allocation order.

### Repeated withdrawals

R279 ran ten consecutive passes under Old 3DS emulation with an 850% limit. Each began with 32 records under pressure. Passes 1–4 used seven fans, passes 5–7 used eight, and passes 8–10 used seven and a paper tiger. A green lamp and desktop TV remained in every mix. Ordinary cushions filled the other positions. Replacing six fans with cushions left one or two fans in each final mix. The three pressured groups reached 23, 21 and 22 ready actors respectively before replacement.

Each pass checked the in-place count, two distance returns, a house visit and two lamp switches. Verify the row at each checkpoint against the dresser reservations. The aligned block can fall below 96,000 after a successful final request. The guard operates before allocation, so the next request waits for space.

R280 used New 3DS emulation with an 800% limit and repeated the three mixes one at a time. Starting at update 1,100, remove one fan reservation every 80 updates and replace it with a cushion 40 updates later. Measure the pressured count at 1,099 and the in-place result at 1,660. All routes use the temporary driver, so these measurements cover dresser reconciliation and streaming. Manual Y pickup and pocket placement need separate checks.

All ten R279 passes reached 32 ready actors in place. The mask had all 32 bits set on both distance returns and after the house visit. All 20 switches changed the lamp state as expected. Both graphics heaps recovered 172,032 bytes each and the model pool recovered 548,696 free bytes after every unload.

### Loading order

Smallest fit alone recovered 25, 26 and 24 actors in the three R280 sequential tests. One distance return also stopped at 31 by its checkpoint. The same 32 backed records recovered after house entry. Grouping nearby requests by base item ID in R281 reached 32 in all three. The allocator can merge adjacent holes when similar items leave together. Tests that prioritised adjacent tiles (R282) or limited grouping to the first 12 live slots (R283) again stopped at 25, 26 and 24. Those variants were discarded.

Hardware32 above 24 now groups the inner six tiles on entry or after a distant jump. It uses the existing movement direction to keep ordinary walking approaches nearest-first. The group key uses the base item ID, including the supporting table for a tabletop item. Distance and direction break ties. Outside the inner area the previous ranking applies. Ownership, occupancy, blocked cells, interaction protection and the distance requirement for displacing another actor still apply. Under pressure a lower-ID group can load before a closer item in those six tiles. A step onto a neighbouring tile restores normal distance ordering. This changes restore order only. Pocket Display still targets the tile in front of the player.

R286 repeated sequential replacements on New 3DS emulation at 825%. R287 repeated simultaneous withdrawals on Old 3DS emulation at 850%. Both used the final guarded allocator and movement-aware ranking. The three mixes follow R279 in order. All timings are simulated input intervals, excluding the room transition and open last interval. The CSV reports bytes, milliseconds and counts. The lamp columns are the state after each switch, with 0 off and 1 on.

The six final passes each reached 32 ready actors in place, after two distance returns and after a house visit. The lamp switched off and back on each time. Total free model memory and both graphics pools returned to their empty baselines on each departure. The largest measured interval stayed below 33.55 ms. This route targets fragmentation under changing load. It does not prove that the original seven or eight fans can all coexist with every other record.

| Final fixture with cushions filling the remaining slots | Ready before six swaps | Sequential recovery | Batch recovery |
|---|---:|---:|---:|
| TV, lamp, one fan | 23 | 32 | 32 |
| TV, lamp, two fans | 21 | 32 | 32 |
| TV, lamp, fan, paper tiger | 22 | 32 | 32 |

## Remaining checks

The local test driver exercised streaming with temporary records. It did not test cold saves, controller-driven placement of the whole cluster, all furniture combinations or physical hardware. The recorder in the separate benchmark package samples input intervals and heap space. It does not generate the layout. Validate the European original update, compare actual motion and sound on both console classes, then test saving, powering off and reloading on a disposable town. Keep standard limits until these checks pass.
