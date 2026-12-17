# Active furniture density on Azahar

EUR Welcome amiibo 1.5, 17 December 2026. [Measurements](density.csv) give bytes and emulated milliseconds. Keep the standard ceiling at 24 and the hardware defaults at 12 on Old and 16 on New. A piece needs a live slot, contiguous model space and both graphics allocations. A larger slot table alone cannot guarantee placement.

## Trial build

Run `./build.ps1 -CapacityTrial` for `local/CapacityTrial.3gx`. Use a disposable Azahar profile with a copy of the town and matching outdoor files. Install only this plugin. Write a decimal limit from 1 through 32 to `sdmc/Vapecord/OutdoorLimit.txt` before boot. The trial falls back to 16. Confirm the cap and profile 1 on the new density line in `PlaceAnything.log`. Approach a saved cluster and leave pockets closed for at least 180 stable input intervals. Decode `sdmc/Vapecord/FurnitureBench.bin` with `python tools/benchmark.py path/to/FurnitureBench.bin`. Separate captures by cap. Restore the normal plugin and previous configuration afterwards.

The benchmark records intervals and heap snapshots. The automated measurements below used additional local instrumentation to seed temporary dresser records, move the player and inspect each actor. That driver stays out of the distributed source build. No pocket placement, save or physical console test is implied by this route.

## Allocation changes

The trial compiles 32 work blocks of 2,944 bytes, adding 23,552 bytes of plugin storage. Both 168 KiB graphics heaps stay separate. At 25–32 slots the two CPU descriptor heaps need 23,704 bytes each. Together they exceed the 36 KiB offline allowance. Only the first can borrow offline space, leaving the second on the stage. The split model pool uses 528 KiB. The startup check includes the second descriptor allocation plus the existing 4 KiB margin. Without the vetted offline parent both descriptors stay on the stage and the model pool uses 508 KiB. Both paths stay within the previous combined stage budget. Limits through 24 retain their existing allocation policy.

Host tests cover the exact split boundary and one byte below it, the full 32-bit occupancy mask, reusing the last tabletop slot and rejecting 32 in the hardware limit parser. The earlier test fixture used a fixed 24-slot mask and could underflow its reverse index at 32. Both now follow the compiled width.

## Fixed cluster

Each New 3DS emulation run started with a fresh boot at 100% speed. The test populated one cushion (`2D42`) per position, filling rows 25, 27, 29 and 31 in columns 40, 43, 39, 44, 38, 45, 37 and 46. At input 80 the player moved into range. A ready actor had native state 2 and at least 30 matrix updates. The timing window covers inputs 200–379. Heap columns give minima sampled every tenth input. The model and graphics block columns measure the largest aligned allocation available.

| Live cushions | Inputs to ready | Model block | Graphics block per heap | Full route max ms |
|---:|---:|---:|---:|---:|
| 16 | 47 | 367,776 | 140,928 | 33.545 |
| 20 | 51 | 318,624 | 133,120 | 33.545 |
| 24 | 55 | 269,472 | 125,312 | 33.516 |
| 32 | 63 | 146,592 | 109,824 | 33.545 |

The player walked in both directions. Withdrawing dresser record 1 released live slot 6 and restoring it recovered the original count. A further backed record at capacity stayed stored. At 32 the occupied mask remained `FFFFFFFF` with 33 records backed. At all four limits the active count agreed with the occupied bits throughout. Three departures per run returned the stage, model, offline and graphics measurements to their respective starting values. The empty model block was 564,384 bytes through 24 and 539,808 at 32. Both graphics heaps recovered to 172,032 bytes each.

All four stable windows had median and p95 of 33.426 ms. None of 5,916 intervals exceeded 50 ms. These are game input ticks at 268,123,480 Hz, including the cost of sampling. They cannot measure host or console frame presentation, GPU headroom or audible glitches. These short runs establish recovery on this route. Long sessions and physical tests remain required before raising defaults.

## Mixed furniture

Old 3DS emulation used a fixed 32-slot build. The test replaced three cushions with a green lamp (`2A28`), desktop TV (`2F28`) and either a paper tiger (`2BA3`) or fan (`2C7B`). Each run grew from 16 to 20, 24 and 32 live items without restarting. Windows began at inputs 200, 540, 860 and 1,170. The 32-slot model pool is smaller, so differences between these rows and lower-cap cushion runs include both pool size and item choice.

The tiger run at 100% reached 32 ready actors with 105,632 aligned model bytes left. Removing the last active slot changed the mask to `7FFFFFFF`. Replacing its record recovered `FFFFFFFF`. Two round trips restored the full group. The graphics free counts exchanged sides during streaming as the bank order changed.

On leaving the house all 32 actors became ready again. Two A presses changed the lamp state from on to off and back on. After the final unload both graphics pools were empty and model free space returned to 540,504 bytes. The largest aligned model block changed from 539,808 before entering the house to 536,736 on return. That 3,072-byte difference was already present in the new empty heap before any actors loaded. The final unload matched that new baseline. Track alignment separately from total free space.

The fan repeat at a 250% emulator speed limit reached the same milestones, including slot 31 replacement, both distance returns, 32 ready actors after the house visit, lamp off and on, and full free-space recovery. The fan group left 97,440 contiguous model bytes at 32, just 1,440 above the 96,000-byte single-request threshold. At 24 in the same build it left 195,744. More expensive items could encounter pressure before 32.

Each mixed trace contained 3,378 measured intervals outside the room change. Neither exceeded 33.545 ms. The accelerated run checks simulated timing and memory only. The trial has no evidence for sustained 32-piece performance on a physical system, arbitrary item combinations or saving a 32-piece group.
