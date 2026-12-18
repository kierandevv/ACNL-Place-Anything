# Receivers, clocks and the metronome

R391–395 used separate offline Azahar profiles with EUR Welcome amiibo 1.5. [The comparison table](receivers.csv) covers every floor model in classes 41, 42, 46, 48 and 57–60. Wall fixtures require separate placement support.

## Why the ticks were short

The shared sequence 626 lets the game ask for a tick. The original outdoor sound extension lacks banks 1611, 1612 and 1615 and the four samples they use from wave archive 2245. R391 showed an apparent tick every second in town, but the sound handle lasted just one update. Indoor ticks typically lasted four. A cue ID alone missed this problem.

R392 tried an individual wave table. This archive uses a contiguous file. The test caused invalid sound reads in Azahar and was discarded. R393 tested a compact contiguous file with the original sample data. R394 repeated the sweep with a revision check and native allocation guards.

The R394 build read three slices of group file 2198 from the player's own archive on the existing sound worker. The original 11,744-byte allocation used the existing stage heap. [The washer update](sound-banks.md) extends this design. No change to the heap reservation or per-actor work size is needed. The checksum covers all three slices before the code adjusts wave offsets. It keeps indices 50–53, flushes the completed block and registers the wave file before the banks. Existing entries, failed reads, an unknown revision or allocation failure leave the table alone. If validation fails after allocation, the stage reclaims that block at unload. No audio data is stored in Git.

## Results

- All 22 receivers matched player clips and switch transitions over two taps, including the two four-state models. This test does not measure the scheduled program audio.
- Across 28 ticking clocks the outdoor first or second handle was active for 12–15 of 378 samples before the change and 46–59 afterwards. The space console kept a handle for all 378. Timing varies with the game clock. A handle is evidence of playback activity, not a listening test.
- Metronome activity rose from 10 to 68 updates, matching the house. Both scenes stopped through states 0 and 1 to 2, then restarted through 3 to 4.
- Both compasses accepted the reach without sound. The test did not measure needle direction. All 54 pieces returned to the original pocket.
- R395 registered fresh banks at seven village entries per profile with Old and New 3DS emulation. The block address stabilised after the first return. Six streaming cycles each restored 32 pieces. The final away sample retained 32 backing records. Neither emulator log showed unmapped reads or invalid audio rates during these runs.

## Reproduction

Use `python tools/check.py --sound path/to/GardenSound.bcsar` for the native archive slice and corruption checks. Run `python tools/compare_receivers.py --catalog Item.bin --house house-tv.bin house-clock.bin --town town-tv.bin town-clock.bin` with local diagnostic captures.

Record 800 updates per model. Use the [Display row format](display.md#repeat-the-audit) with columns 5, 6 and 7 (zero based) replaced by the two sound handles and the gain word. For column 13 sample actor +0x8DC for class 42, +0x836 for 48 and +0x834 otherwise. Ignore this field on passive models. Use five A polls starting at ticks 272 and 462. Compare ticks 272–649 inclusive, then press Y at 698. The report publishes only counts, states and cue IDs. Check live output and visible hand positions separately.
