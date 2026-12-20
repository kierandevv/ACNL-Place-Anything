# European 3DS test build

**Experimental and offline only.** On 19 December the player confirmed that the European original cartridge works after both startup corrections. The earlier failure logs identified a New 3DS running title `00086400` at cap 16. The passing log, exact installed plugin hash, active limit on that boot and sustained performance are still unverified. This report establishes startup only.

The [32-slot capacity trial](density.md) is for an isolated Azahar profile. The separate [Hardware32 trial](#experimental-32-piece-hardware-test) supports an explicit 32-piece override. Keep 12 on Old or 16 on New for the first physical run.

The latest build keeps [nearby lighting transitions](streaming.md#mixed-furniture-under-stage-pressure) running when distant pieces stream in. At the optional 32-piece setting, the 240 KiB secondary model pool now switches heaps at 128 KiB. Repeat dense crossings with lights and TVs, then verify Save and Continue, cold reload and TV playback. The physical limits and defaults are unchanged.

### Lighting trial

The 20 December Hardware32 test packages with [corrected TV volume](receivers.md#saved-tv-volume-in-town), [native lamp colours](streaming.md#native-furniture-colours), [daylight exposure](streaming.md#daylight-exposure), [switch timing](streaming.md#lamp-switch-timing), [terrain lighting](streaming.md#terrain-lighting) and [nearby light transitions](streaming.md#walking-between-lights) have plugin SHA-256 `E05EC35EA2F915AF4A5AD8F15BFB039B40B55834BA44A0EEC94540BBD2A8478E`. [Successful switches](streaming.md#three-lamps-during-rapid-switches) now log without a pop-up. Check the [tabletop lamp reach](streaming.md#indoor-tabletop-lamp-comparison) with a quick tap, a longer press and a sustained grab. For [dense layouts with TVs and tabletop items](streaming.md#model-space-for-streamed-tables-and-tvs), test the optional pool at 32 with the [792 KiB primary and smaller fallbacks](streaming.md#memory-limits-with-tables-and-tvs). If the log reports a 736 or 740 KiB primary, check for [248 KiB of secondary model memory](streaming.md#two-extra-pages-for-the-secondary-pool) when stage space permits. Check the [last replacement](streaming.md#last-replacement-at-736-kib) near the end of a long return walk. With a 784 KiB primary, test powered TVs and walk past a snowball. Watch for other lamps disappearing as the obstructed tile comes into view. Check [snowball recovery](streaming.md#restoring-around-tables-blocked-by-snowballs) by clearing a blocked table footprint. The lamp should return on its support. On the [return walk](streaming.md#desk-lamp-on-the-return-walk), look at the far edge of the screen for a desk lamp appearing later than its table. Check nearby pieces and the TV as you walk away and back. With a ball beside a powered TV, try [both approach directions](streaming.md#northbound-tv-continuity-with-a-blocked-tile) and listen for a programme restart. Repeat with the ball blocking a wide table. For the [204 KiB fallback](streaming.md#single-tile-obstruction-with-a-204-kib-tv-pool), approach the TV from both ends. Check the cushion and table entering the bottom of the screen. Check the [single-tile route](streaming.md#equal-priorities-during-blocked-walks) separately from [a wide table blocked during a walk](streaming.md#a-table-obstructed-after-the-second-heap-opens). Also start with a [table blocked during entry](streaming.md#tables-blocked-during-town-entry). Walk back through the rows from both ends and check that distant desk lamps appear with their tables. On a [southbound approach](streaming.md#walking-south-past-a-blocked-table), walk back and forth before clearing the ball. Check that the desk lamp remains on its table. Watch the powered TV near the top of the screen while walking away from the blocked table. Record any missing table, attachment or TV picture separately. Check the reported heap size and leave the building reserve intact. These builds [prefer matching models at equal distance](streaming.md#equal-distance-replacements-after-a-camera-jump), [select the model heap during dense walks](streaming.md#streaming-after-a-tv-programme-change), [recheck the last actor slot](streaming.md#lighting-registry-cost), use one point and [follow floor slides](streaming.md#following-the-visible-slide) for light intensity. The [two-point trial](streaming.md#two-independent-points-on-azahar) is separate and emulator-only. Physical startup and lighting on this build are unverified. Walk between [two rows of lanterns](streaming.md#turning-between-lantern-rows) and turn repeatedly. Watch for light sweeping sideways when you turn in place. Try an orange lamp beside a red sign after dark. Check for a coloured pool on the ground and watch for abrupt jumps or slowdowns when walking between them. Switch each separately, walk past both and check the colour after entering and leaving a building. Check the face in sunlight as well. Switch on the desk light and outdoor sign. Expect a brief pause and flicker. The lantern should fade up smoothly. Check [candle and wall light timing](wall.md#light-emitting-effects) by switching a candle and a mounted sconce twice each. If the optional colour checks fail the plugin retains warm lighting.

The [spare bank experiment](streaming.md#sparetrial-on-azahar) is disabled in these packages. If the [760 KiB primary](streaming.md#when-only-760-kib-fits-beside-the-buildings) pairs with a 204 or 208 KiB secondary, walk the rows in both directions with a TV powered and lamps on tables. Pause at each end, then repeat after a programme change. Record brief picture loss separately from audio interruption or missing attachments.

For the [240 KiB secondary pool test](streaming.md#wide-obstructions-with-a-240-kib-secondary), leave a snowball on one tile of a wide table's saved footprint. Walk the row in both directions, then roll the ball clear and repeat. Check that the lamp returns with its support and the nearby TV stays on. Record the pool sizes and any late or missing models.

### Optional wall placement

The Hardware32 packages include an empty `OutdoorWalls.flag` beside the SD folder. Installing the package leaves your existing choice alone. To try new mounts, back up your town and matching layout files, power off and copy the flag to `SD:/Vapecord/OutdoorWalls.flag`. Restart and check the Outdoor HW32 line in PlaceAnything.log for `walls 1`. Only the file's presence matters. Keep the usual device limit.

Place a simple panel or wide glass partition, face its front and choose **Display** on a compatible item in pockets. Press **Y** to take the mounted item before the panel. To disable new mounts, move the flag off the card with the console off and restart. Check for `walls 0`. Existing mounts remain recoverable on this build. Collect them and save before downgrading. Physical memory and scripted NPC routes still need testing.

See [dense villager navigation](navigation.md) for the movement and pickup checks.

## First test on the European original

1. Confirm the game is updated to 1.5. Back up the town, the matching `Vapecord/Outdoor-*.bin` and `Vapecord/Outdoor-*.pending` files if present (see [recovery](recovery.md)), and your existing plugin folder. Use a disposable town or a save you can restore. Do not override a version warning.
2. Use the **Original** package for title `0004000000086400`. The separate Welcome amiibo edition uses **Welcome**, title `0004000000198F00`. The title ID stays the same when the original game is updated.
3. With the console off, use the installer below or copy the contents of the matching package's `SD` folder to the card root. Keep just **one** .3gx in the selected title folder. This build already includes VapeCord. Preserve any existing plugin and language data first. The package does not include firmware or game data.
4. Use a console already set up with a compatible [Luma3DS plugin loader](https://github.com/LumaTeam/Luma3DS/blob/master/sysmodules/rosalina/data/config_template.ini). Enable the plugin loader in Rosalina. Keep wireless play and optional cheats off throughout the test. Do not change CPU or clock settings during a comparison.
5. On startup expect **Pocket Display enabled**. If it reports a profile failure, stop the test without saving. Copy `Vapecord/PlaceAnything.log` from the card for review. The HW1 or HW32 line identifies the low title ID, detected hardware, active limit, address shifts, early memory result and profile result. A mismatch includes the first failing address. If no hardware line appears, also note the exact title ID, version and whether the VapeCord menu opened.
6. First test one chair on clear ground via pockets → **Display**. Confirm the animation, pocket removal, collision, sitting, standing and Y pickup. Place a lamp and a TV, toggle both, enter a building, then return. Confirm ordinary indoor furniture still works. Stop before saving on any unexpected behaviour.
7. On the backed-up test town, use Save and Continue, then Save and Quit and a cold restart. Recheck placement, rotation, sound, power, Y pickup and the dresser. Keep save files and both companion files together. A game save and companion file write are separate operations.

## Windows setup

Run from the project root in PowerShell 7. Substitute the actual card root for `X:\`. The installer checks the expected language data, preserves existing shared data and backs up a single existing Vapecord_Public.3gx. An unknown extra plugin or incompatible language file stops installation.

```powershell
./hardware.ps1 Install -Edition Original -SD 'X:\'
./hardware.ps1 Check -Edition Original -SD 'X:\'
./hardware.ps1 Restore -Edition Original -SD 'X:\'
```

Run Restore only when you are done testing. It restores the previous plugin or disables the new file if none existed. It keeps shared assets and companion files. If you copied manually, use your own backup. Collect furniture with Y and save before removing the mod or restore the matching pretest backup.

The current installer records the active plugin SHA-256 on the first line of `Vapecord_Public.3gx.outdoor-sha256`. The second line stores the hash of the `.before-outdoor` file or `none` if there was no plugin. If the backup goes missing, changes or appears unexpectedly, Install, Check and Restore stop before changing the plugin. Recover the backup from your independent copy. Keep both files with the plugin and use this version of the installer for rollback.

A one-line marker from an older install cannot prove the backup is intact. The installer warns and retains the previous restore behavior. Verify the backup separately before proceeding. A subsequent Install records the current backup state. The hash detects accidental changes and does not protect against changes to both files.

### Reproducing the installer tests

After building Hardware32 run `./tools/test_hardware.ps1` in PowerShell 7. It packages both editions and uses new disposable card directories under local. No SD argument is accepted. Tests cover existing and absent plugins, a second install, a missing or altered backup, a newly introduced backup, migration of a one-line marker, restoration and preservation of a pending file. Both editions previously restored a deliberately damaged file. All four cases passed after the change. Physical SD writes and power loss still require separate testing.

A clean export of 6ef422d and a fresh local clone of the pinned VapeCord commit reproduced both existing plugin files byte for byte. SHA-256 for the standard Azahar build was `D210B4750FD8ED54AC54E7289466006E6256A35416D0A96EBC8E83F7CB10DCFE`. Hardware32 was `C6CBC6A5BDD1C4ED88FC8474F5FF36DBD225910017423E85AB310115FE93C485`. This comparison used the same Windows toolchain for both builds.

## Optional extra model memory

Hardware32 can borrow **376 or 396 KiB** from the town stage for a second model pool. At cap 32 with a 744 KiB primary pool, [216, 240 and 256 KiB fallbacks](streaming.md#smaller-secondary-pool) can help when neither larger allocation fits. This is experimental. Start with a backed-up offline town and keep the default cap for your first test. No console has verified this option yet. Keep stock buildings for the first comparison.

1. Follow the Hardware32 setup below. Verify the same layout first without the flag. A cap of 25–32 is required for the extra pool.
2. Power off and copy the empty `OutdoorPool.flag` from beside the package SD folder to `SD:/Vapecord/OutdoorPool.flag`. This setting is shared between the European editions and independent of the wall placement flag.
3. Restart. Check the newest HW32 line and the following **Outdoor extra model pool** line in `Vapecord/PlaceAnything.log`. A method of `00000000` means the extra pool is disabled for that executable. A nonzero method means the startup check passed. The game allocates the extra pool only under model pressure if there is enough contiguous memory. With the flag enabled and the 744 KiB primary pool, **Model pool bytes** reads 761856 before allocation, 983040, 1007616 or 1024000 with the smaller fallbacks, 1146880 with the compact pool or 1167360 with the full pool. Without the flag the single pool can reach 765952 bytes or 782336 for a qualifying [32-piece group](heavy.md#single-pool-clearance-at-32-pieces).
4. Check nearby furniture, lights and ordinary buildings after leaving and returning, then enter and leave the house several times. Record any missing pieces, slowdowns or crashes. Stop without saving if something goes wrong. Power off and remove the flag to return to one pool. The installer leaves existing flags in place.

The same flag allows each 168 KiB graphics heap to grow to 192 KiB when its parent has at least 580 KiB contiguous. The model pool and graphics checks use separate memory areas. Model detail, effects and the save format are unchanged. A dense layout can exceed the available memory after disabling the option. Collect extra pieces before intentionally reducing the cap.

## Experimental 32-piece hardware test

Use **Hardware32** only on a backed-up offline town. The [stress test](hardware32.md) covers EUR Welcome amiibo on Azahar. Physical performance and the original European executable remain unverified. The standard Hardware package retains its previous memory layout and maximum of 24. Do not combine plugins.

If a town uses custom building files, read the [memory warning](developed.md#custom-building-warning) before testing. A densely developed test town with padded files produced memory errors even with plugins disabled. Use stock buildings for a control. Check that public benches and a nearby display remain usable after walking away and returning. The expanded work buffer has passed these distance checks on Azahar. Console testing is pending.

For the European original cartridge, copy the contents of `local/Hardware32-Original/SD` to the card root or use the commands below. Substitute `Welcome` for the separate European Welcome amiibo edition. To capture timing windows, add `-Benchmark` to both installer commands and use the matching benchmark package.

```powershell
./hardware.ps1 Install -Hardware32 -Edition Original -SD 'X:\'
./hardware.ps1 Check -Hardware32 -Edition Original -SD 'X:\'
```

1. Boot at the default cap first. In `Vapecord/PlaceAnything.log` check the newest **Outdoor HW32** line for the correct title, Old or New, memory 1 and profile 1. Stop without saving on any mismatch.
2. With the game closed, set `Vapecord/OutdoorLimit.txt` to a single decimal number in plain ASCII. Try 24, then 28, then **32**, restarting after each edit and confirming the cap in the log. The package includes a ready-made 32 setting beside the SD folder. Copy it into the card's `Vapecord` directory when ready. Both editions share this file. Installation leaves any existing limit file in place.
3. Use pockets → **Display**. Try ordinary cushions first, then swap three for a desktop TV, fan and green lamp. Walk across the cluster, toggle the lamp, move a chair and pick it up, then return through a door. Check for missing actors, audio breakup and uneven motion. An expensive mix can hit a memory warning below 32. Check the refused piece stays in pockets.
4. Check [fragmentation recovery](hardware32.md#fragmentation-follow-up) on a disposable town. Start with a lamp, TV and seven fans. Fill nearby space with ordinary cushions until the first warning. Confirm the refused item stays in pockets. Pick up six fans with Y. Refill the openings and continue toward 32 without leaving. Record the count before and after a house visit. The automatic test used simultaneous dresser changes, so hand placement can give a different allocation order.
5. For [heavy layouts](heavy.md), check the latest **Model pool bytes** line after a successful placement or restoration. A value from 655360 to 765952 or the new 782336-byte value indicates an expanded primary pool. A value of 548864 or 503808 indicates the original stage allocation at cap 32. With the larger pool try seven fans, a desktop TV, a green lamp and 23 cushions. Walk away twice and return. Enter a building, then verify all 32, the TV, lamp, house exteriors and doors. Record the cap, pool size and items if a warning appears.
6. Collect `PlaceAnything.log` and, for the benchmark, `FurnitureBench.bin` after each run. Note the console model, cap, item mix and any stutter. Test saving only on a disposable town after normal movement and transitions pass.
7. Restore the prior limit file or remove the new one to return to 12 or 16. To revert the memory change, reinstall the standard package or use the Restore command above. Reverting just the text file keeps the experimental memory layout.

## Standard capacity and profiling

Initial test ceilings are 12 active actors on Old 3DS and 16 on New 3DS. These settings are provisional. The startup heap split and two graphics areas are unchanged. One extra native work block accommodates a town actor in [developed layouts](developed.md). The [graphics bookkeeping](graphics.md#memory-and-fragmentation-follow-up) now scales with the cap. Old and New defaults reserve 21,488 and 27,248 bytes respectively, down from 35,888 bytes. The town model heap can grow from 520 to 552 KiB when the existing offline memory pool has enough space for bookkeeping. The fallback uses the previous model budget. These are per-scene choices and do not change saved items. Each resident can save up to 180 records subject to free dresser slots. The model, stage and graphics checks can refuse placement below the selected ceiling.

To set a test ceiling, put a single decimal number from 1 to 24 in `Vapecord/OutdoorLimit.txt` on the card. Use plain ASCII with no BOM. Restart the game. Remove the file to restore the default. This setting applies to both European test titles. The standalone Azahar density trial also reads it.

Use the separate **Hardware-Benchmark** package or add `-Benchmark` to Install and Check. Keep each run's `Vapecord/FurnitureBench.bin` separate. Copy the previous file off the card before starting a different configuration. The recorder writes a 768-byte window per 180 eligible game-thread intervals. It reports input cadence, largest stage and model blocks, and total and aligned graphics space. File writes and the recorder can affect timing. Compare with a normal build and inspect the screen and audio directly.

```powershell
python tools/benchmark.py 'X:\Vapecord\FurnitureBench.bin'
```

Start with empty, one, three, six and eight pieces. Include duplicates, large furniture, a table and children, a lamp, a TV and a stereo. Hold each group steady for at least a minute. Walk through the group, turn, push, pick up a middle piece, replace it and visit a house ten times. Increase to 12, 16, 20 and 24 only while the previous step stays stable. Check repeated saves and a longer walk. Stop on crashes, missing models, audio dropouts, repeated stutter or lost items. Report the console model, edition, limit, sequence of items, first failing action and log files. Safe hardware limits require measurements on each device class.

## Build and validation

For the experimental candidate run `./build.ps1 -Hardware32` followed by `./hardware.ps1 Package -Edition Original -Hardware32`. Substitute Welcome for the other title. Add `-Benchmark` to both commands for the recorder.

```powershell
./build.ps1 -Hardware
./build.ps1 -Hardware -Benchmark
./hardware.ps1 Package -Edition Original
./hardware.ps1 Package -Edition Welcome
./hardware.ps1 Package -Edition Original -Benchmark
./hardware.ps1 Package -Edition Welcome -Benchmark
python tools/verify.py --original 'path/to/decrypted/update/code.bin'
```

Use the original European 1.5 **update** (`0004000E00086400`) for the final command. The verifier accepts an uncompressed .code or readable NCCH. The known Welcome amiibo executable has a pinned SHA-256. The original verifier reports the digest and tests the proposed instruction and data map. It does not certify an unknown binary. No game executable or personal save belongs in the repository.

Two physical New 3DS boots on European original title `00086400` reported shifts `0/40/40` and stopped at `0058CEFC` before memory setup. The Welcome amiibo call `EB049E25` targets `006B4798`. The cartridge instruction `EB049E2F` targets `006B47C0`. The runtime and offline verifier now translate just that target by 40 bytes on original. Both still require an exact instruction match. A subsequent cartridge boot passed this call and stopped at `006B40F0` with `E3A00001`, matching Welcome amiibo at `006B40C8`. Translate the four checks at 6B4090, 6B40F0, 6B4100 and 6B4104 by 40 bytes and retain all four expected words. The player reported success after this change. Both builds 9eea6b4 and 7d9090c contain it. A failed scan records up to 16 mismatches before refusing startup. Include any following `Outdoor guard` lines when sharing the log. Leave the New 3DS at 16 for that test.

### Testing failed startup

On isolated EUR Welcome amiibo 1.5 Azahar boots, the unmodified Hardware32 binary from 9eea6b4 logged `memory 1 | profile 1` and enabled Pocket Display. For two private negative tests, flip bit zero of the first 2 or 20 literal expected instruction words in a disposable plugin source copy. Leave the game and verifier unchanged. Both boots reported `memory 0 | profile 0` and refused to enable. The logs matched the exact sites and expected and observed words in order, with 2 and 16 entries respectively. The first mismatch appears in the header and counts toward 16. A full buffer can hide later failures. Restore the normal plugin after testing. These results verify the diagnostic behaviour on the emulator. The physical success report above is independent of these emulator tests.

The pinned VapeCord address table has 513 distinct European pairs in the inspected range. 455 agree, 58 differ by 40 bytes. The hardware build checks two boundary groups independently, translates ARM branches and known code pointers, and checks both sides of the startup heap changes. It rejects ambiguous boundaries and mismatched guards. A passing check cannot establish that every original-edition service behaves identically. The base VapeCord plugin has its own startup behaviour even if the outdoor additions refuse a profile.

The regular Azahar build remains restricted to European Welcome amiibo. R253 used that edition in muted, isolated Old and New 3DS emulation. Both hardware plugin boots passed their checks. Instrumented runs restored 12 of 24 nearby pieces on the 128-piece town on Old, and 16 mixed pieces on New after two house returns. The 17th stayed in pockets. The eight-piece override allowed middle dresser pickup and replacement and refused a ninth. The 24-piece override restored all 180 distinct placements across 13 checkpoints. No physical console or original EUR update executable was available for those runs.
