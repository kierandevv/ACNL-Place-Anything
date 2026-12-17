# Developed towns and cold saves

Hardware32, European Welcome amiibo 1.5, Azahar, offline. These are three synthetic building layouts derived from one disposable town. Each has 30 extra public works projects, 50 normal building records and one event record. LayeredFS reported the 318 distinct building replacement paths in each profile. Only a subset of those models appears in any given town.

| Layout | Emulation | Added styles | Distinct normal IDs | Custom files | Ready after the fix |
|---|---|---:|---:|---|---:|
| A | New 3DS | 12 | 32 | Original padded set | 32 |
| B | Old 3DS | 6 | 26 | Original padded set | 32 |
| C | New 3DS | 20 | 40 | Static compact copy | 32 |

The cluster used eight fans, a green lamp, a desktop TV and 22 ordinary cushions. A local diagnostic driver populated the first layout in memory on each disposable copy and supplied movement and menu inputs. Restarts only moved the player to the cluster. No save states or layout reinjection were used on reload. The driver ran muted with a 650% speed limit. This measures correctness under repeated loads. Physical console timing and manual placement need separate tests.

## Two independent failures in C

1. The original padded override set produced 1,352 UnmappedAccess log entries even with the plugin disabled. The same no-plugin check produced zero with stock buildings and zero with the compact set. The untouched padded configuration failed this test. Avoid saving if the game reports memory errors.
2. With the compact set and the plugin enabled, all 32 records had dresser backing but zero actors restored. One native actor occupied work block zero with no model allocations. Counting it against the mod's registered actors kept the restore queue waiting indefinitely.

The fix provides one extra native work block and bank, adding 2,944 bytes of plugin work storage. The standard buffer is now 73,600 bytes and the 32-piece buffer is 97,152 bytes. Only a settled, untracked actor in an aligned block with the observed EUR vtable 0x8F8120, item word 0x206B and state 2 can be excluded once. Additional or unknown entries still count. The furniture masks, model budget, reserve checks and save format are unchanged. In C the native actor retained index 0 and the desktop TV used index 32.

## Static building test copy

Run from the repository with the emulator closed. Use a new destination outside the source. Keep the original files for live building editors that rely on fixed lengths.

```powershell
python tools/compact_strc.py path/to/romfs/Strc disposable/romfs/Strc
```

The utility copies the directory and removes only all-zero tails past the declared end of a little-endian CGFX file with matching DATA and IMAG section lengths. Other files pass through unchanged. The 318 files shrank from 15,413,248 to 5,657,534 bytes on disk. Byte comparisons verified that every declared payload stayed intact. Disk savings do not measure free runtime memory. Use just the copied Strc folder in an isolated LayeredFS profile. The tool does not install anything. No player saves or building assets are included.

## Repeat the save checks

1. Back up the save and its matching Outdoor files together. Use [Hardware32](hardware.md#experimental-32-piece-hardware-test) with an explicit limit of 32 in a disposable profile.
2. Save and Continue with the lamp on. Move far enough to unload all actors twice, returning each time. Switch the lamp off. Save and Quit, close Azahar, then start the game again.
3. Check the lamp and every actor. Switch on and Save and Continue. Save and Quit without changing the layout. The outdoor generation should stay unchanged on the clean save. Restart and check again. Switch off, Save and Quit and repeat the cold check.
4. On a closed copy run the read-only audit. Set the expected count to the **total saved placements** for that player. A town can have more saved placements than currently active pieces.

```powershell
python tools/check_layout.py path/to/garden_plus.dat path/to/Vapecord --buildings --expect-count 32
```

The audit checks the building CRC32C, eight player checksums, latest usable layout and matching dresser reservations. Also compare the reported generation and power with the expected values. An older valid file alone cannot prove the latest save succeeded.

## Results on the corrected build

All **nine cold restores** returned 32 matching actor IDs, each in native state 2 after at least 30 matrix updates. All six distance returns also reached 32. There were zero layout errors in the recorded samples. The lamp followed the sequence below. A and B had already passed three earlier cold loads each before the actor fix.

| Layout | First cold load, off | Second, on | Third, off | Backed on final load |
|---|---:|---:|---:|---:|
| A | Generation 12 | 13 | 14 | 32/32 |
| B | Generation 12 | 13 | 14 | 32/32 |
| C | Generation 8 | 9 | 10 | 32/32 |

Each profile ran Save and Continue twice and Save and Quit three times. The clean quit preserved the previous generation. Final player and building checksums passed, pocket item bytes and normal building records stayed unchanged, and the final two layout files per profile matched their reserved items. The final off-state placement payload was byte-identical across all three profiles.

Each cold return used a 761,856-byte model heap. At 32 ready actors, the largest aligned openings were 171,228 model bytes and 402,908 structure bytes. The latter is only 9,692 bytes above the 384 KiB reserve. Keep the [fallback](heavy.md) and standard limits. More demanding buildings can still constrain the opening.
