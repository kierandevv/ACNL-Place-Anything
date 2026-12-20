# Heavy furniture capacity

### Single-pool clearance at 32 pieces

Hardware32 can use a 748 KiB primary pool with the active limit set to 32 and no secondary pool method enabled. This adds one 4 KiB page only when the measured structure opening is at least 1,163,264 bytes. That includes 384 KiB of reserve and one more page for alignment and metadata. The native allocator must still leave the reserve available after creation. Smaller openings use the previous sizing rules. At 32 slots the optional second pool can also use that primary page in [towns without a saved TV](streaming.md#allocation-rule). Other limits keep their previous budgets. Actor admission still requires 96,000 contiguous model bytes and the existing graphics and stage checks.

A [late table](developed.md#delayed-table-and-model-pressure) can require four more pages. Hardware32 can select **764 KiB** at the first empty-heap expansion if the structure opening is at least 1,179,648 bytes, the active limit is 32, the extra pool method is off, and exactly 32 stored pieces form one retained group with attached items. The loader must have refreshed its view, with all attachments and at least half the records nearby. The same 384 KiB reserve and 4 KiB allowance apply. The choice is made once for that heap. Adding pieces later does not resize an occupied heap. Towns already storing more than 32 pieces retain the previous budget.

R2225 and R2229 repeated the [four-table villager release](ground-restore.md#four-blocked-tables) on the same eight dense EUR Welcome amiibo 1.5 Azahar saves. In R2225 Y and Z, the final tabletop request reached 31 active pieces with 92,872 aligned model bytes left. The game still had 548,000 aligned stage bytes. The mod selected more distant actors for removal. For 14 consecutive attempts the largest opening stayed at 92,872. Only then did it grow to 144,172 bytes. The missing tabletop item loaded but the full cluster did not return. Y settled at 30 and Z at 29.

R2229 added 4,096 bytes to the opening available for that request in each layout. Both Y and Z reached 96,968 bytes before loading the last child. All eight copies kept all 32 records live from update 520 through the end of the trace with no removals. The smallest sampled structure opening was 398,812 bytes. Inventories, recovery files, attachments and powered states matched the controls. The 968-byte admission margin applies only to these two mixes. Other layouts can still exhaust the pool.

Run `python tools/check_single_pool.py local` on the private traces. Use R2217 inputs with word 5 for occupied slots, 6 for live record bits and 61 for the last model opening before admission. Word 62 packs the event, candidate and one-based replacement record into the low three bytes with bit 31 indicating removal. Word 63 is the last stage opening in R2225 and the current structure opening in R2229. Do not compare those two columns as the same heap. Repeat on physical consoles and in towns with custom buildings before changing defaults.

[Developed towns and cold saves](developed.md) · [Measurements](heavy.csv) · [Hardware setup](hardware.md#experimental-32-piece-hardware-test) · [Earlier allocation results](hardware32.md#fragmentation-follow-up)

The [optional second model pool](panel-density.md#balancing-stage-and-graphics-memory) can add 376 or 396 KiB after this primary pool has moved into structure memory. [216, 240 and 256 KiB fallbacks](streaming.md#smaller-secondary-pool) are available at cap 32 in tighter stages. The measurements below use only the primary pool.

The original Hardware32 expansion at limits of 25–32 used a **640–744 KiB model pool** when the town has sufficient space. The previous 536 KiB pool could fit 23 of 32 items with seven fans and 21 with eight. Those measurements used a desktop TV, green lamp and ordinary cushions in the other positions. Keeping all 32 records and replacing fans with cushions worked around that limit. This test keeps the fans in place.

## Where the memory comes from

The EUR Welcome amiibo town reserves a 5 MiB structure heap inside the stage heap. After the buildings loaded in the disposable town, the largest aligned opening was 1,164,764 bytes on first entry and 1,164,780 on return. This capacity is already included in the device budget. Only the building manager and its child allocations can normally use it. The trial gives the model pool its own locked child there, then returns the original empty pool to the stage.

At 744 KiB the new child uses 761,856 bytes, an increase of 212,992 bytes over the 548,864-byte stage pool. It leaves the existing audio and graphics budgets alone. The extra sound bank looked like a possible source based on archive sizes. The runtime measurement showed only 23,444 bytes between the final allocation and the end of sound heap 4 after the two TV heaps and the extra sequences loaded. Neither audio nor image assets have been altered.

## Ownership and fallback

1. Keep the existing stage allocation until the first offline town request with no occupied game entries and no registered models. Attempt the change once per scene. The stock and standard hardware builds skip it.
2. Verify the game heap type, parent, size and zero used blocks. Require the expected native destructor and a town structure heap at `0x952C68` belonging to that same stage. Reserve 384 KiB of headroom and a 4 KiB alignment margin, then round the rest down in 8 KiB steps. Require at least 640 KiB for the new pool and cap it at 744 KiB. The minimum contiguous opening is 1,052,672 bytes.
3. Create the replacement through the native bank factory using the existing heap name. Verify allocation, parent identity and the remaining reserve. Check every bank still points at the original pool before changing any pointer. Release the candidate on failed validation. A failed check keeps the stage-backed pool and its normal admission rules.
4. Switch the empty banks together and free the old pool. No live allocation is copied. The first bank remains the owner. The existing teardown clears borrowed pointers and lets the game destroy the child once. A new scene starts with the stage pool and makes its own choice. Neither the plugin nor the bank owns the structure parent.
5. Keep checking 96,000 contiguous model bytes per new or pending request, 98,304 bytes of stage headroom after the first three actors and both graphics areas. Each model retains its native state, textures, animation and sound resources. A lower active count remains possible.

The 384 KiB structure reserve is an engineering margin. A different town, more buildings or custom model overrides can leave less headroom. Physical measurements and late building changes still need verification. No limit increase is applied automatically.

## Route and interpretation

Tests used a muted disposable European Welcome amiibo 1.5 town on Azahar. The local driver seeds 16, 20, 24 and 32 temporary dresser-backed records. It approaches the cluster, leaves and returns twice, enters a house, returns, switches a green lamp off and on, then unloads the group. No item is replaced during these sustained tests. The test driver's synthetic records and input controls are excluded from the hardware packages.

The CSV uses bytes, ready actor counts and simulated milliseconds. Ready requires native state 2 and 30 matrix updates. Read the four in-town checkpoints at updates 1,300, 1,660, 1,950 and 2,380 and the house return at 2,650. Heap columns report minima across updates 1,200–1,359. Lamp columns show power after each input. Timing covers 3,378 input intervals per pass, excluding door loading and the last open interval. Accelerated emulation records game ticks. Displayed frame delivery and real console performance require separate measurements.

### Preliminary runs

R292 tried a fixed 704 KiB pool on Old 3DS emulation at 850%. It reached 32 with seven to nine fans. The ten-fan layout with a paper tiger initially reached 31. Eleven fans without the tiger reached 30. The first pass did not mark its temporary layout dirty. On house return the game correctly reopened the underlying disposable save, so that return and lamp check are invalid. A 128 ms interval appeared while no furniture was active on that return. The CSV retains the row. Later fixtures explicitly mark their temporary records dirty. R293 repeated the seven-fan case on New 3DS emulation and exercised the fallback before the adaptive sizing change.

### Adaptive sizing

R294 used Old 3DS emulation. R295 used New 3DS emulation. Both had a 900% speed limit. R294 tested seven through eleven fans, increasing by one every second pass. Each pair used a TV, lamp and cushions. The second pass of each pair replaced one cushion with a paper tiger. The first checkpoint, both distance returns and house return were checked independently. A pool that can open one more model does not guarantee a free actor slot.

R295 deliberately reported one byte less than the 1,052,672-byte minimum at the initial allocation check. That test only changes the input to the headroom check. It does not fill actual structure memory. After a house visit the real opening was available again. The next pass kept seven fans throughout. Passes 3–5 kept a desktop TV, green lamp and fan and added the first 6, 10 or 14 of the following items, with cushions filling every remaining slot.

1. Exotic chair, ranch chair, green chair, classic clock, kiddie wardrobe and robo stereo.
2. Paper tiger, judge's bell, lab chair and sprinkler.
3. Hamster cage, globe, modern lamp and cabin clock.

These runs test the cost of loading the individual models. Only the lamp is actively switched. Full interactions, controller-based placement, audible output, physical 3DS performance and cold saves at these densities are outside this result.

### Sustained heavy clusters

All ten R294 passes reached 32 ready actors with every record backed. The same count returned on 20 distance returns and ten house visits. Both graphics heaps returned to 172,032 bytes and total model free space returned to 761,688 bytes on every unload. At least 402,908 aligned structure bytes remained. The longest measured game input interval was 33.545 ms to three decimal places.

| Cluster with TV, lamp and cushions | Previous 536 KiB pool | 744 KiB pool | Aligned model bytes left at 32 |
|---|---:|---:|---:|
| Seven fans | 23 | 32 | 191,708 |
| Eight fans | 21 | 32 | 171,244 |
| Nine fans | Untested | 32 | 150,764 |
| Ten fans | Untested | 32 | 130,284 |
| Eleven fans | Untested | 32 | 109,804 |
| Eleven fans and a paper tiger | Untested | 32 | 97,516 |

The last mix left only 1,516 bytes above one model request. Other combinations can still encounter an earlier memory warning. The structure reserve depends on the town. The old pool remains available as the fallback when the new one cannot be created.

### Mixed items and teardown

The forced R295 fallback reached 23 on first approach, 24 on each distance return and 32 after the next town entry selected 744 KiB. All 32 items stayed backed throughout. The other four passes reached 32 immediately and after each transition. The most varied mix left 93,420 contiguous model bytes after the final item loaded. The pre-allocation check applies before each request. Remaining space can fall below 96,000 once a request succeeds.

Across the 14 final runs that started with the larger pool, all 28 distance returns and 14 house returns restored all 32 actors. The lamp changed state on both presses in each run. Four instrumented town exits measured 4,480,824 free structure bytes immediately before the native bank finalizer and 5,242,712 afterwards, a gain of 761,888 bytes each time. This accounts for the 761,856-byte pool and 32 bytes of overhead. Other building allocations had already been released at this teardown checkpoint. The test driver sampled heap sizes without exporting any game assets or saves.

R296 repeated the seven-fan mix on Old 3DS emulation at 900%. The driver supplied the exact minimum opening on the first town and its first return. The game selected 640 KiB. The next house return supplied a 1,076 KiB opening and selected 688 KiB. The final return used the actual opening and selected 744 KiB. All three passes held 32 actors at every checkpoint and recovered the empty pool. Only the sizing input was constrained, so this verifies actual allocations at those sizes without reproducing a heavily developed town.

Host tests cover intermediate sizes, rounding, the exact threshold and one byte below it, all-bank ownership, a foreign last pointer, and cleanup after switching heaps.
