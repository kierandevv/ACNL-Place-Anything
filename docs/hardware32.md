# Hardware32 trial

This is a candidate for physical testing. [Installation and rollback](hardware.md#experimental-32-piece-hardware-test) · [Previous Azahar trial](density.md) · [Cycle measurements](hardware32.csv)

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

## Pressure and recovery

New 3DS emulation, 350% speed limit, same edition and town. Six more fans replaced cushions. With seven fans, a TV, a lamp and 23 cushions, 23 actors became ready. The largest aligned model block was 89,248 bytes. The guard kept all 32 records backed and left the remaining nine inactive.

Removing six fans via their dresser reservations temporarily reduced the live registry to 17. The game table still reported 23 entries for 12 inputs. The benchmark now discards intervals while those counts disagree. The normal game continues to require agreement before it admits another actor. This diagnostic correction followed the capture.

Restoring the six records as cushions gave 25 ready actors in place. Although 204,600 model bytes were free, the largest aligned block was still 89,248. Leaving the cluster and returning recovered all 32 without a restart. A second distance return and a house visit also restored 32. Both lamp switches worked. The final unload returned 548,696 free model bytes and both full graphics heaps. Avoid moving live game-owned allocations to compact them. Fragmentation remains a practical density limit.

## Remaining checks

The local test driver exercised streaming with temporary records. It did not test cold saves, controller-driven placement of the whole cluster, all furniture combinations or physical hardware. The recorder in the separate benchmark package samples input intervals and heap space. It does not generate the layout. Validate the European original update, compare actual motion and sound on both console classes, then test saving, powering off and reloading on a disposable town. Keep standard limits until these checks pass.
