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

## Recorded ticks, chimes and television programmes

R1025–1028 used the EUR Welcome amiibo Hardware32 diagnostic with isolated, muted Azahar profiles. Run `python tools/compare_receiver_audio.py AUDIO A B C D` with NumPy. AUDIO contains private files a1025A.pcm through a1028D.pcm (signed little-endian 16-bit stereo at 32,728 Hz). A/B are room trace folders and C/D are town folders. Each folder contains Pa1025.bin through Pa1033.bin. Retain identification excerpts locally. The offsets and thresholds are specific to these captures.

| Output | Room and town | Median correlation | Control |
|---|---|---:|---:|
| 2A07 tick | A/C | .630 | .122 |
| 29FE tick | B/D | .574 | .117 |
| 2A6C programme | A/C | .125 | .048 |
| 2F28 programme | B/D | .142 | .048 |
| 29FE chime | B/D | .513 | .038 |
| 2A13 chime | A/C | .563 | .044 |
| 2A35 chime | B/D | .277 | .026 |

Use the weaker stereo channel after aligning on mono. For ticks, compare one 1,800-sample indoor tick on second differences over 26 one-second intervals, with the other outdoor clock as a control. For TV, align on two seconds at 117 seconds, then test sixteen later one-second windows allowing 15 ms drift. The control uses the outdoor clock recording without a TV and a wider search. The TV scores are lower in the ambient mix. Common audio in the later programme windows is evidence beyond the on/off click. It cannot identify every broadcast or prove identical levels. For chimes compare twelve one-second windows from 115 seconds to the same clock outside and the alternate outdoor model.

R1025–1028 Display at 483 and pick up at 1640. Each of 1,800 rows stores item, tick, pocket 12, menu, two handles, first cue, input, actor byte 834 hex, distance gain, pan, second cue, clip, actor readiness, action and gain. For R1026 tap at 640 and 1360. The TVs switched on at 646 and off at 1366. R1027–1028 simulate an hour change by replacing only the clock actor's cached hour at 680 with 11 while the game showed 12. Replace columns 3, 7, 8–10, 12 and 14 with bytes 8AF, 8BB, 8A4–8A6, 8B0 and 8B1 hex. In both scenes 29FE and 2A13 requested cue 01000863 twelve times at 45-update intervals. 2A35 requested 01000864 twelve times at 35-update intervals. The first request was at 682. 2A07 updated the countdown without either chime cue.

R1033 made no clock edits. Start a few minutes before 13:00 and let the game cross the hour during the test. Use 6,640 rows in the chime format with pickup at 6480. Both 2A35 and 29FE crossed from 12:59:59 to 13:00:00. In each scene both requested a single chime on the next update. This trial checks cue timing. Recorded sound was tested separately in the twelve-strike trials.

## Clock hands

R1029–1032 compared the local [clock hand joints](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Other/dClockHands.h) against the game time for all 28 floor clocks. The largest angular error was .00512°. Seventeen models also had samples at the same in-game minute in both scenes, with matching matrix components within .0001. The first four models were observed across a minute change. This checks the sampled joint transforms. It does not verify each visible dial or texture.

Use B/D then A/C for 29FE and 2A07 in R1029 and 2A35 and 2A13 in R1030. Record 2,920 rows and pick up at 2780. R1031 and R1032 each test the next twelve clocks in CSV order, alternating B/D and A/C, six consecutive 920-update trials per profile with pickup at 800. Store item, continuous tick, pocket 12, actor hour, minute, second, saved-matrix flag, joint index and the first eight floats of the transform. Cycle through live hour, live minute, reference hour and reference minute. Compare rotation relative to the reference in the face's local plane. Using the projected vertical axis would distort tilted models such as 2A97. Expect 30° per hour plus .5° per minute on the hour hand and 6° per minute on the minute hand.
