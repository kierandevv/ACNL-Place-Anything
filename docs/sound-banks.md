# Furniture sounds and instrument notes

## Two sources during turns

R2485–87 used a fireplace (2C44) and a tabletop merry-go-round (2B3C) in EUR WA Azahar. Each run covered four house and town pairs, approaching from either half and reversing the first turn. With A both pieces turned. With L+A the outdoor toy turned independently while the house turned the loaded base.

Run `python tools/compare_turn_loops.py local` on the private stereo captures. R2485 retained both loops and the quarter-turn cue. R2486 and R2487 isolated the fireplace and toy respectively. Align each solo once before the first turn and subtract both at unchanged volume. All eight 18-second windows contained only two residual bursts, each 14,206–14,208 frames long. First-difference correlation with the R2480 A turn rounded to 1.00000 for all 16. This checks the filtered mix through both turns. It does not measure masking by town ambience.

On upper pickup the toy handle was last present at update 1263 indoors and 1264 outdoors. Both began shrinking at 1264. The fireplace handle lasted through 1420 in both scenes. The turn windows exclude pickup. The following runs isolate the audible difference.

## Tabletop motor pickup

R2488 recorded the toy with the shrink cue. R2489 isolated the shrink cue and R2491 delayed pickup by 60 updates to obtain uninterrupted toy playback. Subtract the aligned shrink cue and find the first stereo frame differing by more than one signed sample unit from the control. Negative offsets mean the motor started fading before the first nonzero shrink sample.

| Pair | House | Town before | Town after R2492 |
|---|---:|---:|---:|
| AC | -110 | 953 | -143 |
| BD | -143 | 953 | -115 |
| UY | -143 | 946 | -150 |
| VZ | -143 | 953 | -165 |

At 32,728 Hz the former delay was 32.5–33.5 ms. The corrected offsets are within 1.1 ms of the corresponding house trials. Run `python tools/compare_pickup_fade.py local` on the private captures. The comparison allows 5 ms of variation.

The support refreshed its child loop immediately before the transfer. R2490 traced this at animation frame 4. The loop hook now checks the same pickup decision as the transfer, verifies the sound owner and checks for pocket space before skipping that refresh. Only the transfer advances the pickup counter and changes ownership.

R2492 C/D/Y/Z returned the toy at update 1264 with seven shrink updates. In A/B/U/V the diagnostic filled pockets at 1262. The motor stayed active continuously from 444 through 1423. Seconds 25–29 of motor playback matched uninterrupted stereo sample for sample. After freeing one pocket at 1380 the second Y returned the toy at 1424. These are EUR WA Azahar tests of a merry-go-round on a fireplace. Console listening remains open.

## Motors on different supports

Run `python tools/compare_table_motors.py local` with the private EUR WA Azahar recordings. R2493 repeated the fireplace route with a mixer (2C2A) and Nabiru ornament (309C). A at 705 started the upper item. The fireplace handle stayed active from 184 through 1420. Its isolated stereo audio matched exactly from second 34 up to second 41 of playback, spanning pickup of either upper item. The whole fireplace recordings had correlations above 0.9998 but differed around other events including removal of the base.

R2494–97 used five 960-update trials per pair in the [support height order](../tools/compare_support_turns.py). Display the support then the upper item 260 updates later. Tap A at 540 for the mixer and ornament. Leave the merry-go-round running. Use Y at 710 and 840. The upper item entered shrink at 714 and the base at 841. Both original item words returned to separate pockets in all 60 pairs.

On 2BA0 the front tap opens storage in both scenes. R2494 U/Y remained in that menu, invalidating the following trial. Use R2497 U/Y for this mixer column. R2495 and R2497 sent B at 610 and 660 on 2BA0. The closed menu allowed both pickups and the next trial. Count this support as a storage priority check for the two initially idle items.

| Recording | Paired output |
|---|---|
| R2494 and R2497 mixer | All 19 running mixers held the motor from 546 through 713. Seventeen compared windows matched exactly. Maximum duration difference was 710 samples (21.7 ms). |
| R2495 ornament | Eleven ticks per running ornament from 560 to 710 at intervals of 15 updates. All 209 stereo bursts matched sample for sample, each lasting 1,889 frames. |
| R2496 merry-go-round | All 20 ran from 444 through 713. Minimum correlation 0.99977. Maximum duration difference was 178 samples (5.4 ms). |

For continuous sounds compare from first nonzero sample to one second before the shorter recording ends. Check total length separately. The merry-go-round recordings differ around pocket closing, especially 1.26–1.56 seconds after onset. The final gain field differed by at most 0.00000012 over updates 470–490. From seconds 2 to 5 only two channel samples across all 20 pairs differed, each by one signed PCM unit. The timing comparison below separates these changes from variation in elapsed game time. These isolated recordings do not cover masking by ambient sound or console playback.

## Repeated motor timing

Run `python tools/compare_motor_timing.py local` on the private captures. R2498 used support 300B for three mixer and three merry-go-round trials in each of eight Azahar profiles. Keep the R2494–97 inputs except for closing pockets 16 updates later in the final trial. R2500 delayed Y from 710 to 770, moved the base pickup to 880 and delayed the toy pocket close from 470 to 510. R2499 left pockets open during the mixer run and is excluded.

For the mixer, compare the interval between first hold and shrink against elapsed stereo playback. In the earlier 19 pairs the two 710-sample differences included 16.7 ms more elapsed game time outdoors. After accounting for that, every pair differed by less than 5 ms. On 300B a 195,539-frame recording and a 194,829-frame recording both occurred in the same house. One outdoor repeat reached 196,407 frames with 5,699 ms of hold time. Total lengths still vary.

For each R2498 trial, align the recording and its R2500 control at the first nonzero sample. Find the first difference over two signed sample units in either channel. Subtract elapsed game time from the first hold to shrink for the mixer or to the first gain increase for the toy. This compares durations with different starting points. A negative result does not mean the motor stopped before pickup.

| Difference in milliseconds | House, 12 trials | Town, 12 trials |
|---|---:|---:|
| Mixer | −41.73 to −34.03 | −43.78 to −35.93 |
| Merry-go-round | −39.22 to −30.11 | −40.06 to −34.18 |

The toy gain rose from 0.3125 to 1 in eight equal steps starting 12 updates after B in both scenes, including delayed controls. The recordings vary within each scene and the ranges overlap. No consistent extra update was observed. Keep the native ramp and decay. These checks cover filtered Azahar playback only.

## Pickup in the full mix

R2501 repeated the [two-source route](#two-sources-during-turns) with the normal audio mix. Run `python tools/compare_pickup_mix.py local`. Use the last two isolated shrink sounds from R2489 and the two player rustles from R2502 after room preparation. The older shrink recording predates the motor hold correction and isolates only 01000951. Confirm the corrected hold in R2501 and R2502.

All 16 pickups had both sounds. Compare first differences in each stereo channel with the corresponding isolated recording. Minimum correlation was 0.480 for shrink and 0.556 for rustle. The largest control score was 0.084 in windows 2.5 seconds before the match. Rustle followed shrink by 684–689 ms for the toy and 723–733 ms for the fireplace. The difference between these intervals and elapsed game time from shrink to expected rustle was at most 14.1 ms. This detects a signal in the mix and does not measure perceived loudness.

The isolated shrink clips matched sample for sample. Player cue 01000557 lasted 12,337 stereo frames in both scenes but outdoor amplitude was 89.3–90.5% of the house recording. R2503 bypassed the outdoor Display option, dropped the toy normally and picked it up with Y at 320. The control returned the toy to pocket zero without an outdoor furniture actor. At the same coordinates it also requested the native player sound at 600, 800, 1000 and 1200.

| Player position | Furniture rustle peak | Native pickup peak | Four direct requests |
|---|---:|---:|---|
| House, X 240 or 272 | 5481 | 5481 | 5481 each |
| Town, X 1296 | 4894 | 4892 | 4892, 4965, 4965, 4965 |
| Town, X 1328 | 4958 | 4890 | 4890, 4955, 4955, 4955 |

The outdoor furniture rustle was within 1.5% of ordinary pickup amplitude at both positions. Keep the native player level. A fixed boost would make the rustle louder than other pickups. The tests do not establish the cause of the native variation, console audibility or masking during stereo song release.

## Quarter turns

[R2474–76 results](turn-audio.csv) cover 88 paired stick inputs across 39 models on EUR WA Azahar. All 84 successful turns started cue 010007DA once at the same update indoors and outside. The isolated stereo recordings lasted 14,206–14,208 frames at 32,728 Hz. Each matched its reference duration and 71 matched sample for sample. Maximum peak error was 23 and maximum RMS error was 1.5343 in signed 16-bit units. No half-turn cue appeared.

R2474 covered all 26 six- and nine-cell models, five wheeled or roller models and 2B10. On 2F48 an indoor interruption began after both turns. The trace reached clip 28 at update 466, over five seconds after the preceding sample. Retain the two sound comparisons and compare motion up to release. R2475 repeated 2F48 through pickup and added seven two- and four-cell models.

For 2A5F, 2C44, 2AB7 and 2B45, the first left input in R2475 left the player holding the item and the furniture stationary in both scenes. The right input then succeeded. The four zero-frame rows indicate no rotation sound. The filter excludes refusal sounds. R2476 used right then left from the same starting tile. All eight turns succeeded with identical indoor and outdoor PCM.

Run `python tools/compare_turn_audio.py local` with the [recording setup](#recording-procedure), passing only 010007DA and 01000965. Record eight trials per profile in R2474, two in R2475 and one in R2476. Face north at the front, hold A at 320–464 and send left at 347–358 and right at 412–423, reversing the order for R2476. Check state 3 and sound at 348 and 413, player clips 165 and 164 beginning one update later for 24 updates each, actor angle and Y pickup. Keep onset drift within 50 ms across each recording. This covers floor furniture from one approach. The next two sections cover tabletop sound and the full outdoor mix.

### Loaded tables and independent turns

[R2477–80](table-turn-audio.csv) used the flat-screen TV 2D31 and desktop TV 2F28 on a ranch table 29F0. Holding A turns the table and carries the TV. Outdoors, L+A leaves the table fixed and turns only the TV. Indoors L+A turns the entire table, so there is no direct indoor equivalent for the independent control.

The first isolated comparison differed in stereo balance. R2479 traced this to the equipment input. Right on the D-pad at 550 equipped the net outdoors but rotated the camera indoors. Indoor relative X went from 16 at 549 to 37.3553 at 731. Outdoor X stayed at 16. R2480 skipped this input. The support's projected coordinates, distance gain and pan then matched across the grip. All four loaded-table turns matched sample for sample.

On the four independent turns the TV emitted the sound at its own height and location. The table stayed stationary. Compared with the indoor table sound, both channels had 95.94–97.51% of the reference amplitude, with correlation above 0.99998. The nonzero span was one stereo frame shorter. Keep the sound on the moving item. Matching the reference level by playing it on the stationary table would misplace the source.

Player clips, yaw and turn timing agreed. Peak errors in lateral hand offsets and hand separation during the 48-update turn windows were below 0.004 world units in R2480 and 0.023 in the equipment trials. This measures three aspects of the pose, not full 3D hand contact.

Run `python tools/compare_table_turn_audio.py local` with the private recording directories below. Use the [R1462 route](engine.md) with A/C and U/Y holding L+A, B/D and V/Z holding A. The first four profiles use 2D31, the others 2F28. Hold from 705 through 1169, turn at 730 and 950, then pick up at 1260 and 1420. Record 1,600 updates in 160-row batches. In Pa replace columns 2, 6 and 14 with tick low, table phase and parent index. In Arms replace 2, 8 and 9 with tick high and counts of quarter-turn handles on table and TV. R2479–80 add Pos files with 24 floats per update, recording XYZ and nine audio object words for each actor. R2477, R2479 and R2480 use the isolated rotation filter. R2478 repeats the equipped town route with normal audio.

### Rotation across support heights

[R2482–83 results](support-turns.csv) cover one support at each of the 20 heights in the EUR WA catalogue, from 2 to 32 world units. These are 20 of the 194 possible supports. Each holds the same oil lamp. All 40 loaded-support turns matched the indoor sound sample for sample. Independent turns kept the base fixed and played the cue on the lamp. All 40 independent recordings correlated above 0.99999 with the indoor support sound after aligning by at most one stereo frame. Each channel's measured amplitude ratio was within 0.0001 of the ratio predicted by the two sound objects' distance gains. The measured ratio ranged from 0.94939 to 1.00000. The lamp's height and distance explain the lower level without a volume adjustment.

**Grip entry.** With identical input timing, hand separation differed by up to 1.436503 units over the first four samples. After the second Display, idle began at 493 indoors and 496 outside. At 540 both players started the grip from different points in the idle animation. From 544 through 674 the maximum difference in lateral hand offsets and hand separation was below 0.004 units. R2484 repeated 300B, 3012, 29F0 and 2A2A, starting the grip 47 updates after idle began in each scene. The first four samples then differed by at most 0.000107. The timing adjustment is confined to the control trial. Preserve the [game's own pocket close timing](floor-sweep.md#complete-floor-display-and-pickup-comparison).

Run `python tools/compare_support_turns.py local` with the private R2480 recording layout, using support ID as word zero of Pa and Arms. Use five 960-update trials per profile, distributing the supports in the checker's order across A/C, B/D, U/Y and V/Z, house first. Display the support at 0 and oil lamp 2D02 at 260. Hold A in R2482 or L+A in R2483 from 540 through 671, with right stick input at 565–573 and left at 645–653. Check sound starts at 566 and 646 and pickup clips after Y at 710 and 840. R2484 uses one trial per profile and shifts the grip and stick inputs together. The host suite with `--catalog` and `--indoor` checks the recorded heights against the item tables.

### Rotation in the outdoor mix

R2478 detected all eight table and TV turns. The lowest first-difference correlation across both channels was 0.8694. R2481 repeated the R2474 town inputs without the sound filter. All [64 floor turns](turn-mix.csv) matched their indoor reference, with a minimum score of 0.3970 and maximum control of 0.0484.

Run `python tools/compare_turn_audio.py local --mix`. Find the first floor turn within one second of 74.4 seconds, then predict later turns within 80 ms using the captured clock. For tables, search within one second of the corresponding neutral outdoor recording. Compare with a window four seconds earlier. Require a score of 0.20 or higher and a lead of at least 0.15. This identifies the sound in these mixes. Physical speaker balance remains untested.

## Rollers and floating furniture

The [paired recording results](roller-audio.csv) cover 80 pushes and pulls on 36 models in EUR WA 1.5 on Azahar. All matched the indoor duration. Of these, 64 matched both channels sample for sample. The largest peak difference was 20 in signed 16-bit units and the highest RMS error was 0.641 rounded to three decimals. These recordings isolate the sounds. They do not measure masking in the outdoor mix or speaker output.

| Run | Models and approach | Results |
|---|---|---|
| R2472 | All 23 class 55 models, office cabinet, tricycle and seven floating models. Push north and pull back. | 64 comparisons using cues 010008A4 through 010008A7. The floating sounds lasted 57,188–57,190 stereo frames depending on the trial. |
| R2473 | Stroller, clackercart, sticker tape liner and lawn mower from opposite ends. | 16 comparisons. Feeding tape east produced 19,382 frames of tape sound. Reversing west produced 21,421 frames of scrape. All four mower movements matched the indoor motor exactly. |

Run `python tools/compare_roller_audio.py local` with the [private recording setup](#recording-procedure). Use the listed cue IDs as the recording filter for R2472. For R2473 pass 01000876–01000878, 010008A8 and 010007D8. Keep villagers off the test route. Record eight 600-update trials per profile in R2472 and two in R2473. For the second R2473 trial, approach from the opposite side. The liner moves on X and the others on Z. Buffer 300 updates per trace write. Group audio using 200 ms of silence because the next mower sound can start less than 300 ms after the previous one ends. Check all onsets against the game clock within 50 ms of drift across the recording. Require matching cue, travel, grip, pickup, duration and the same stereo tolerances used for large slides.

### Checking bank coverage

With `--sound`, `tools/check.py` now follows all 575 bank references from 562 cues in sequences 626, 627 and 629 in the hash-checked European sound archive. Thirteen cues have two references. Exclude banks supplied by groups 0, 1 and 6 and check for standalone bank files outside group 5. For the remaining 18 house banks, the compiled host test requires exactly one entry per bank across the compact and on-demand lists. This catches a missing loader entry. Runtime registration, successful allocation and actual output still need emulator or hardware tests.

## Large furniture slides

R2460 reproduced a silent push and pull in EUR Welcome amiibo 1.5 on Azahar. The seven large models in the outdoor test all produced cue 01000964 at updates 354 and 419. None reached the isolated stereo recording. Office cabinet 2F58 played both times on the same build using cue 010008A6. The indoor 3037 reference gave 35,199 stereo frames per movement. An indoor interruption prevented the second B trial on 3036.

The game calls this cue SE_ACT_FUR_CMN_SLIDE_BIG. Sequence 629 was already present. Group 5 bank 1765 and waves 62–63 were missing. The existing optional sound worker now reads the two original ranges at group offsets 621A0 and DB560, checks their combined hash and binds the waves before registering the bank. All qualifying pieces share **19,520 bytes** of device memory per town visit. A fresh approach can retry a failed reservation. The normal heap headroom checks and disposal path still apply. The plugin ships no samples.

R2461–62 confirmed that loading the bank restored the sound. R2461 B reached indoor clip 28 before pickup, so R2462 repeated the affected models. R2463–64 checked the remaining large footprints. Across the 26 six- and nine-cell models, 13 used the large cue, two used the floating cue and 11 used a regular floor scrape. The final build requests the bank only for those 13 IDs. A large footprint by itself is insufficient. R2463 C's 303D push had RMS error 2.70 and a 46 ms timing difference six updates into travel. Later tests buffer 300 trace rows instead of writing every 20 during the move.

[R2465–67 results](slide-audio.csv) cover all 13 large slide models plus the cabinet. All 36 push and pull comparisons passed including repeats. The slide lasted 35,199 stereo frames and the cabinet lasted 25,810. The highest absolute difference was 10 and the highest RMS error was 0.7921. Both cabinet movements matched sample for sample. R2466 B encountered indoor clip 28 after releasing 3038, with over one second between samples 465 and 466. Retain its audio result and use the fresh R2467 B/D repeat of the same build for the uninterrupted motion check. The buffered 303D trials passed the original thresholds.

### Recording procedure

Use disposable EUR WA profiles A/B/U/V indoors and C/D/Y/Z outdoors respectively. Use the R1721 [movement route](engine.md#r172022--special-movement-sounds) twice per launch. Replace trace words 2 and 14 with the high and low halves of the system tick. The private recording filter passes only the large slide and cabinet cues. It is absent from both playable builds. Capture 32,728 Hz stereo signed 16-bit PCM. The diagnostic processes stop after the trace is complete, leaving unfinished video containers. Check the extracted audio for complete bursts with at least one second after the final sound.

Run `python tools/compare_slide_audio.py local` with Pa files under `voice2460<profile>/user/sdmc/Vapecord` and `voice<run><profile>.pcm` under the same local root. Check each model's motion, input, pocket transfer, cue identity and timing, then compare both channels from the first through the last nonzero sample. Allow 50 ms of clock difference in the push-to-pull interval, peak error 50 and RMS error 2 in signed 16-bit units. This isolates the movement sound. The full outdoor mix, playback under memory pressure and physical console output still need separate tests.

### Slide recovery under memory pressure

R2469 Y reproduced a second way a large slide could go silent. The game lacked space at placement and at the first grip. Releasing the temporary allocation while A was held left the bank missing for the entire push and pull. All eight moves completed with valid cue handles but silent output. Z freed the same reservation before the grip and recovered.

On each successful floor push or pull wind-up, request the missing bank again. Skip the queue if already ready. This leaves the existing six-update wind-up, movement checks, allocation limits and audio dispatch unchanged. It adds no per-frame retry. A busy worker or continued memory pressure can still prevent playback.

R2470 repeated the four setups. All 32 moves produced 35,199 stereo frames each, with RMS error at most 0.7531 against the R2466 A indoor reference. All eight banks were verified across 16 outdoor visits. Each of 12 house returns counted eight releases, and the largest free blocks in both heaps remained stable after the first return. R2468 was exploratory. Its reservations began after the bank was already present, and Y's first push was blocked. Keep that run out of the recovery comparison.

R2471 disabled the recording filter. All 32 movements were identifiable with town music and environmental sounds present. Match the first difference of each stereo channel against the same indoor reference, retaining the lower correlation. Use the first push at 74.5 ± 1 seconds as a time reference. A four-second radius also picked up the louder pull, which uses nearly the same waveform. Predict subsequent onsets from the game clock within 80 ms. Require correlation of at least 0.20 and a lead of 0.15 over a control four seconds earlier. The lowest match was 0.3395 and the highest control was 0.0397. These results establish sound identity in this mix. They cannot establish equal perceived loudness on console speakers.

#### Test route

Use one 3037 at a time in muted EUR WA Hardware32 Azahar profiles, with villagers moved off the route. Repeat the 600-update movement test four times, entering the house and walking out between trials. Queue all seven additional instrument banks at update 5 in C, Y and Z or 184 in D. C loads the eight banks in the structure heap, D in the stage heap. In Y and Z reserve temporary structure memory at 100, leaving about 407,000 contiguous bytes. Release at 275 in Z or 330 in Y. Press A at 320, start moving at 347 and check the cue at 354. These trials force competing loads without needing seven more furniture actors.

Use `python tools/check_slide_banks.py local` with the same private recording directories. Alongside each movement trace, write Bank files at updates 0, 150, 255, 310, 325, 350, 460 and 580. Each snapshot has 16 little-endian words covering visit, update, mode, queued mask, ready mask, verified registration and checksum mask, stage and structure ownership masks, cumulative release count, refused mask, largest free blocks, temporary allocation addresses, current job and archive pointer. Bit 7 is the slide bank. Bits 0–6 represent the instruments. See [results by visit](slide-banks.csv).

## Seven silent instruments

The voice handle and note clock could both be correct when the player heard nothing. The village loaded the shared sequence but lacked seven instrument banks in house group 5. The compact wave archive ended at 61. These instruments need waves 64–77. The toy piano (2ED6) was one of them.

| Item | Cue in hex | Bank file | Wave indices |
|---|---|---:|---|
| 2ED6 | 01000969 | 1766 | 64–65 |
| 2F91 | 0100096A | 1767 | 66 |
| 2FA0 | 0100096B | 1768 | 67 |
| 2F86 | 0100096C | 1769 | 68 |
| 2FA1 | 0100096D | 1770 | 69 |
| 2FA6 | 0100096F | 1772 | 70–74 |
| 2EE6 | 01000970 | 1773 | 75–77 |

Display or restoration queues each required bank once per town visit. The native sound worker reads the two ranges directly into one aligned device allocation. It checks the combined hash before updating that bank's wave offsets and publishing the address. The original samples keep their encoding and rate. The regular house path is unchanged. If the bank is still unavailable, pressing A requests another load and reports that music is unavailable. The player may need to tap again. No additional files belong on the SD card.

The seven blocks cost at most 243,104 bytes together before allocator overhead. The largest individual request is 86,400 bytes. Repeated placements share a loaded bank until scene teardown. Prefer the stage heap if 128 KiB plus one page can remain, otherwise check the structure heap with its 384 KiB reserve plus one page. Neither the initial heap split nor the model and TV reservations changed. R1793 used an extra 243,104-byte staging array and exceeded the 2 MiB plugin warning threshold. The final build removes that array.

### Reproducing the audio comparison

Run `python tools/compare_instrument_audio.py local` with NumPy, the four private trace directories under local/azdense{A,B,C,D}/user/sdmc/Vapecord, and their aRUNPROFILE.pcm recordings. R1791 used [the 35 instruments](instruments.csv) and repeated 2AB7 to complete the final pair. Use A/C for even indices and B/D for odd, house first. R1794 and R1799 used the twelve entries in RETEST. Use the R1002 fields from [note timing](timing.md#repeated-instrument-presses). In the retests replace the menu and audio fields at indices 3–4 with the ready mask and pending work. Record the instrument's actual cue at index 11.

Each trial lasts 1,040 updates. Face north at house (240,367) or town (1296,1007). Open pockets at 15, touch slot 12 at 65 and choose Display at 120. Tap A eleven times starting at 300, every 60 updates for five updates. Pick up at 960. All 396 paired presses in R1791 passed the voice onset, clip, gain and clock checks. The seven models above all scored below 0.10 in the recording. R1792 confirmed the cue assignments. Its last A/C pickup failed and that run is excluded from the output check.

At 32,728 Hz compare a 7,600-sample mono window with an indoor excerpt of the same instrument and signed note, allowing 190 ms of alignment in either direction. Use the recording offsets in the reader. They are specific to these boots. Whiten overlapping 512-sample frames to reduce background music. Compare the strongest match with the strongest control taken 30,000 samples earlier. Require at least 0.16 and a lead of at least 0.10. These empirical thresholds measure signal identity, not loudness. Stopping the private emulators after capture left the Matroska trailers incomplete. Every scored PCM window was present.

R1794 and the post-cleanup R1799 each passed 132 paired presses. Every corrected model matched in both recordings. The weakest corrected R1799 result was 0.184 against 0.064 for 2EE6. Across R1791 and the twelve-model retests, every floor instrument has at least one matching recorded note. This does not verify every pitch, polyphony, or physical speakers.

### Releasing the device blocks

R1795 forced all seven requests while 32 actors were ready. All four emulator profiles crashed entering the house. R1796 reproduced the crash with all seven allocations left in the stage parent. No additional banks, a single bank and an experimental explicit free all completed the transition. Invalidating the sound addresses alone left the parent allocations in place. The final implementation submits disposal through the sound heap callback, waits for the original SoundHeap::Clear to finish at the guarded call at 0x2BD0F8 and frees each block through its recorded owner. The callback itself cannot safely assume the driver has finished reading the data.

R1797 and R1798 use four isolated EUR WA profiles each. Move to (1296,912) at 100, queue all seven banks at 280 and inspect at 345. Enter the house and walk out again. Each 16-word snapshot holds visit index, ready mask, verified bank mask, cumulative release count, active slots, ready actors, stage and structure openings, archive address and seven block addresses (R1797) or parent addresses (R1798). The diagnostic verifies each allocation's hash and native registration. The masks are forced for this pressure test, independently of the displayed models.

All 24 house returns at 32 pieces and 12 at 16 pieces restored the full actor count and all seven banks. Each return counted seven releases. Minimum stage openings were 302,240 and 103,732 bytes respectively. Both parent openings were stable after the first return in each profile. These timings and allocations still need physical console checks.

### Leaving while a bank loads

R1801 exposed a race in six of twelve house entries. Room exit cleared the shared effect heap reference before the worker identified the instrument request. The ordinary sequence loader then received the request. All six visits recovered. Queue only against the registered instrument heap and retain that identity through sound heap teardown. A pending matching request cancels when its loader is gone.

Use the R1797 setup with three entries per profile. Near the door at (2096,2144), request 2EE6 at update 55 and press A at 59–61. Delay the first three requests for cue 01000970 before dispatch in A/C and inside the handler in B/D. The delay exists only in the diagnostic build. Queue all seven banks on the last return.

| Run | Active | Delay | Pending at musicExit | Fell through | Cancelled |
| --- | ---: | ---: | ---: | ---: | ---: |
| R1800 control | 32 | 2.5 s | 0/12 | 0 | 0 |
| R1801 before fix | 16 | 8 s | 12/12 | 6 | 6 |
| R1802 fixed | 16 | 8 s | 12/12 | 0 | 12 |
| R1803 fixed | 32 | 8 s | 12/12 | 0 | 12 |

All 24 delayed exits after the fix drained before heap clear. All actors returned and all seven banks registered on each final visit. R1803 ended with 303,264 bytes available in the largest stage block and at least 493,036 in the structure heap.

Replay with the instrument checker above. Retain fields 0–8. Fields 9–14 count delays, pending requests at musicExit, dispatch misses, cancellations, handled requests and pending jobs at heap clear. Field 15 packs the current job and two visit masks starting at bits 8 and 16 for pending work at door input and during sampled room loading. R1800 lacks those masks. The overlapping runs observed pending work at the door and in musicExit, outside the sampled loading flag.

### Rapid floor instrument taps

R1804 exposed 27 extra reach frames per instrument at four updates between presses. Eleven pairs reproduced it. The twelfth outdoor trial kept 2F91 in pockets during Display and is excluded. R1805 and R1806 also found missing second notes when the hand was still up.

With a two-update initial tap, the house continues the same reach at a gap of three updates, sounds a note during the return to idle at four or five and reaches again at six. A longer first press moves those boundaries. The fix checks the hand pose and fresh A edge while the instrument still owns the grip. During the two following input updates the same actor can sound without restarting the reach. Tabletop input keeps its own targeting rules.

Use the R1799 trace fields and setup. R1808 uses only the first pair of instruments. Begin 15 double taps at update 300, 40 updates apart. Hold the first press two polls in A/C or one in B/D. Cycle the gap between press starts through 3, 4 and 5. For each group of three use a second hold of 1, 2, 3, 4 or 21 polls. R1809 uses all twelve retest models. Begin six blocks at 300 through 800 in steps of 100. During the first 70 updates of each block, start two-poll presses every 4, 6, 8, 10, 12 or 14 updates respectively.

The checker compares note starts, cues, clocks, player clips, actor states, gains, bank readiness and pickup. R1808 passed 60 paired notes and R1809 passed 684. R1810 repeated R1809 with the remaining 23 models in CSV order and 2AB7 as the last control. All 1,368 paired presses passed. The combined R1809 and R1810 tests cover 25 single-cell, eight two-cell and two four-cell instruments. Across all three runs the checker now requires identical A hold durations, live actor phase 2 and an empty display slot in pockets until pickup. Press Y at 960 for five polls. The item returned at 961, clip 37 ran from 962 through 987 and idle clip 12 returned at 988 in every trial.

R1811 repeated the six blocks with one-poll presses every 2 through 7 updates on 2BEE, 2CF0, 2EE6 and 2ED6. All 452 paired attacks matched. At the fastest setting each instrument produced 35 attacks during one continuous 71-update hand pose. The checker requires a different live voice handle on every attack in all four runs. In R1811 each scene had 428 attacks with the previous handle still present one update earlier.

The emulator traces do not measure overlapping speaker output or require identical chord choices.

## Restoring appliance poses without an extra switch sound

R1827 and the paired R1828 exposed an extra opening on 2B45. The room already had pose 1 when sampled after re-entry. Town entered transition 0 at 984, reached 1 at 1035 and retained cue 0100083D through 1057. The previous correction in [R81](engine.md#r81--restoring-power-and-audio) fixed stale motors by replaying a transition. It could also replay the lid sound.

R1829 set both native power flags before the first stationary update. Guard the class 10 actor table and switch method before calling the existing switch initializer. Only restore a known saved state. Leave Display and normal A handling alone. Retain the old transition fallback if the actor still reaches the wrong resting pose. The actor count, save format and heap sizes are unchanged.

R1830 and R1831 exercised all nine floor models in class 10, first with a changed pose and then untouched. R1831 B stopped in the house at action 42 and clip 28 during its final repeat of 2C40. R1836 repeated that washer and 2E57 from fresh boots. All 21 completed pairs restored the expected pose and cue set, then matched the first switch cue onsets, player clips and pickup. The wall item 2CD6 is outside this check. Recurring handles can still expire at different times. For example R1830 on 2E57 lost its first outdoor 010008FE at 1353 while the house kept it until the next start at 1360. These traces identify requests and live handles, without measuring mixed sound.

Run `python tools/compare_appliance_restore.py local` on the private EUR WA profiles. Use A/C and B/D, room first. Each 1,600-row trial records two 800-update windows separated by a house exit and return or the reverse. In each window face north at (272,431) or (1296,1007) at 180 and 460. Display from pocket 12 at 310 in the first window. Tap A for five updates at 520 when changing the initial pose and always in the second window. Pick up at 720 in the second window. The 16 words are item, sample, pocket 12, action, clip, pose, visit phase, saved power plus one or zero if absent, two live cue IDs, cached cue, audio flags, actor phase, actor address, room and buttons.

### Cold saves

R1832–35 used the private generation 16 motor fixture with 20 placements. U, V, Y and Z tested 2C40, 2C41, 2B45 and 2E57. Display at 440 on boot one. Tap at 800 on boots one and two. Pick up at 800 on boot three. Save at 1400 after each of those boots. On boot four check the pocket without saving. Use the motor save trace with live cues in words 6 and 7. All 12 saves retained the other 20 placements, inventory, checksums, journal stamp and previous generation. Both stored poses restored without extra opening or closing requests. The final boots returned each appliance to pocket 12 with no remaining reservation.

R1837–40 and R1841–44 repeated the same four-boot cycle. The verifier now chooses the expected pose from the model ID. The spherical radar occupies rows 29 and 30. The other eight models start at row 30. The nine floor models passed both power states and final pickup. In total, 12 cycles including three repeats produced 36 saves and 12 passive reloads. All retained the 20 other placements, inventory outside the test slots, fallback generation and journal stamp.

| Runs | U | V | Y | Z |
| --- | --- | --- | --- | --- |
| R1832–35 | Automatic washer 2C40 | Washer/dryer 2C41 | Amazing machine 2B45 | Crew's monitor 2E57 |
| R1837–40 | Hologram machine 2E50 | Captain's monitor 2E56 | 24-hour-shop sign 2ECD | Brick oven 2F9C |
| R1841–44 | Spherical radar 2E58 | Crew's monitor 2E57 | Hologram machine 2E50 | 24-hour-shop sign 2ECD |

### Crew's monitor beep length

R1830 showed an earlier handle release outside. R1845 and R1846 measured the actual output of cue 010008FE. Every profile produced seven duration groups from about 290 to 668 ms in approximately 63 ms steps. Both scenes requested beeps every 24 updates during steady operation. The isolated recordings contained sound in all 448 measured windows. Median RMS per profile and run ranged from 298.83 to 302.11 in signed 16-bit sample units. Shorter handle lifetimes tracked shorter recordings in both scenes. The tests support leaving the native sound lengths alone. They cannot identify the individual sample in the earlier unrecorded R1830 event.

Run `python tools/compare_crew_monitor.py local` with NumPy. Use the room return protocol above, replacing fields 10 and 11 with the two raw handles and using the [private cue filter](stereo-mix.md#isolated-phonograph-release). A and B are indoors, C and D outdoors. In R1845 use two 1,200-update windows. A and C switch off at 520. B and D leave the monitor running. All switch at 1720 and pick up at 2300. Count requests in the powered part of the second visit, ending before shutdown or pickup. The profiles have different amounts of time in range during restoration.

R1846 stays in one scene for 3,200 updates. Switch at 520 and 800. Count 91 requests per profile before Y at 3000. Register the audio using the first twelve starts after the quiet interval. Check a 1,960-frame stereo window centred 170 ms after each predicted start. Do not count the shortened sound at pickup. For duration measurements split on 10 ms of silence. Two outdoor pairs were too close to split, leaving 360 separately measurable beeps. The Pearson correlation of handle lifetime with recorded length was 0.917–0.941 across the four profiles. The recorder stopped without closing the containers. The checker requires at least one second of trailing audio and the expected cadence. This comparison excludes other cues and physical speaker response.

## Washer and clock allocation history

R396 measured both voice handles while opening and closing furniture. The washer switches worked but their lid sounds stopped after the first update. Bank 1529, including waves 40–48 of archive 2245, belongs to the indoor group. The same bank supplies the closing cue for 303A.

There were 11,668 bytes left in sound heap 4 after the clock update. The two TV heaps each need to accommodate program changes. The largest TV group in the local archive occupies 128,960 bytes before accounting for overhead in a 131,072-byte heap. A reading on a quiet channel is a poor guide to what another channel needs.

In R399 the sound worker read three shared sequences into a 45,152-byte aligned plugin buffer. These commands run on the CPU. Each sequence registers a small token on the stage sound heap. On teardown its callback submits the CPU range to the game's own audio disposal queue. The compact sample archive stays in device memory, preserving the original wave files and bank indices. Five slices total 66,048 bytes. The four banks and the wave archive share one stage allocation.

R399 measured 2,420 free bytes after setup. This is a tight margin. Do not infer space for another sound bank. The device reservation and both TV heaps stayed unchanged. No files are generated from the player's archive for distribution. A sequence failing identity or allocation checks falls back to the native sequence loader. A failed sample allocation leaves those effects unavailable.

## Paired tests on EUR Welcome amiibo 1.5

- [Appliances and opening furniture](appliances.csv) covers the 50 floor models in classes 8–10. The baseline is R396. R401 replaced 303A, 3082, 2E57, 2E50, 2C40 and 2C41 using a clear room approach at X 272, Z 431. An earlier attempt at Z 271 targeted existing room furniture and was excluded. At the original approach the large 303A could not be placed indoors. The final comparison checks both switch transitions and return to pockets.
- In R399 the first or second handle was live for 200 updates on 2C40 and 199 on 2C41 in both scenes. R401 saw a one-update difference on 2C40. R399 also checked a clock, the metronome and three receivers after moving the command buffers.
- R400 alternated the optional VapeCord move feature in two emulator profiles with 32 records. Each registered the new banks seven times and submitted 18 sequence disposals across six returns. Both restored 32 nearby pieces in each streaming cycle. The last away sample retained 32 backed records. Neither log showed unmapped reads or invalid DSP rates.
- [Instrument tests](instruments.csv) sample the note voice at audio +0xA4. The ordinary furniture handles did not identify these notes in R396. R397 established the separate handle path. R402 repeated all 35 floor instruments after the memory change. A live voice cannot establish correct pitch, loudness or physical speaker output.

Run the [receiver protocol](receivers.md#reproduction) with `--group appliances` or `--group instruments`. For class 8 sample state +0x83C and for 9 and 10 use +0x834. For instruments record +0xA4 in column 5. Require two rising edges at updates 2 and 192. The adjacent word is not a second note. Keep raw pointers local.

## Switch effects and the village sound budget

R403 found three mismatched player sequences and twelve short-lived effects among the 136 floor switches in classes 2, 6, 7, 61 and 63. A handle can appear briefly even when the sample bank is missing. For example, candle 2C7C went quiet after two active samples outdoors compared with 34 in the house. The [warming action](engine.md#warming-hands-and-releasing-a-switch) has a separate cause.

R411 tried banks 1536, 1628 and 1629 alongside the existing four. The R411 wave set preserved indices 40–53 and 57–61. The worker reads 103,072 bytes for the seven banks and original waves together. There is no resampling. To fit them, group 6 keeps its first embedded sequence and moves the next 27 command streams (files 673–699) to 41,632 bytes of additional aligned plugin memory. This costs CPU-addressable memory even when no furniture is playing. Both TV heap reservations stay unchanged. R411 measured 6,964 bytes free in outdoor sound heap 4 on the test route.

The worker borrows the first shared command buffer as scratch before the three shared loads. Check the group prefix and sequence bytes against the supported archive before allocating. Publish the 27 CPU addresses first, then let the original group loader register the remaining entries. A fourth token submits this range for disposal on scene change. Keep the standard group path when validation fails. Extra samples can then be unavailable. The host archive test checks the full directory, retained file contents, command boundaries, moved dependency list and rejection of altered data.

R413 repeated [all 136 switches](switches.csv) using the [two-tap protocol](receivers.md#reproduction) with `--group switches`. Place at X 272, Z 400 in the house and stand at Z 431. All 136 returned to pockets and matched player clip and switch transitions. In each scene 107 models had active handles. On the twelve previously short cases, the new activity counts differed by at most one update. Across the full set there were 12 cached cue discrepancies and 15 activity duration differences. The largest gaps were six updates each on 2D66 and 2FF5. These remain audible comparison targets. The reader now flags loss of more than half the reference activity for review even if the handle briefly existed.

R414 alternated VapeCord Move Furniture during six house returns on each of two isolated profiles (Old and New 3DS emulation). All seven entries per profile registered the wave archive, seven bank addresses and 27 command streams with sequence headers in the expected CPU range. Each profile recorded 24 disposal callbacks. On the six nearby samples all 32 records had matching IDs and ready actors. The final distant sample kept 32 backed records and no resident actors. Neither log showed unmapped accesses or invalid audio rates. These muted tests do not establish audible mix or console stability.

See the [record player bank expansion and switch regression](stereo-mix.md#sound-heap-and-switch-regression) for the current wave set, command storage and repeated house returns.

## Switch recordings and startup power

R1044 identified a different fault behind the six extra active samples on karaoke system 2D66 and EKG machine 2FF5. The original measurement started at the tap, missing the preceding idle period. In the longer recording the outdoor loops were already running at update 529, although the device state was off. Indoors the loop started at 647, one update after the power change.

R1045 exposed disagreement between the monitor's logical power, initial flags and sound object. The [sound object's loop gate](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Sound/dSoundObjFurniture.h) checks the audio state. R1046 synchronized the initial audio flag on Display. All 13 electronic switches then matched the indoor power samples, including both loop lifetimes. A candle remained on as expected.

R1048 tested leaving range before the first tap. Both untouched devices returned powered on. R1049 traced the monitor initializer to its current power byte at 7A3 hex. R1050 used the native setter at 576F40 hex before a stationary actor initialized, setting both initial and current power. An untouched display with no saved selection defaults to off. The existing layout still uses 1 for explicit off and 2 for on. R1051 applied the setter to fresh Display as well. The game has already created the sound object at that point, so synchronize its initial flag too. Limit the change to verified class 63 monitors, without adding hooks, new save data or per-update work.

Use `python tools/compare_switch_audio.py AUDIO A B C D` with four private trace directories and the same PCM format as the [receiver tests](receivers.md). Compare second differences in the two channels with earlier indoor cues, and compare the same templates with a window ten seconds earlier outdoors. Across twelve recovered effects and two electronic devices, all 30 sampled excerpts scored at least .24, exceeding controls by at least .15. These are selected windows. They verify sound identity, not a complete mix or equal loudness. R1044 room A entered action 42 after the fifth Display. R1047 repeated that interrupted group before scoring it.

For R1044–1047 and R1051 take the item sequences in the checker, alternating B/D and A/C. Use 1,160 updates per trial. Display at 483, tap at 640 and 830, pick up at 1060. Record item, continuous tick, pocket 12, menu, two voice handles, first cue, buttons, switch byte, distance gain, pan, second cue, clip, readiness, action and gain. For R1045–1046 replace menu and both mixer columns with the words at sound +78, sound +8C and actor +764 hex. For R1051 use actor +7A0 for the last of these. R1050 uses 3,080 rows of that format in the village. Leave range at 700, return at 950, tap at 1320, repeat the trip at 1700 and 1950, turn off at 2400 and pick up at 2800.

### Electronic devices across saves

R1052–1056 used two isolated 30-piece towns on EUR Welcome amiibo 1.5. U (New 3DS emulation) saved the karaoke system untouched, then on, then off. V (Old 3DS emulation) saved the EKG machine on, then off, then on. On the fourth boot each picked up the device and saved again. The fifth boot used no input. All ten boots passed power, item ownership, inventory and layout checks. Each pickup returned one device and freed dresser slot 159. The passive reload left the journal unchanged.

Append `--cold ROOT U V` to the switch comparison. ROOT contains U and V subfolders, each with before and 1052 through 1056 snapshots of the native save and sidecars. U and V arguments point to trace folders. For 1,800 updates record item, tick, pocket 12, menu, sound +78, actor +7A0, active mask, buttons, matching record count, dresser slot, backing item, switch state, both cue IDs, player action and save tick. Use Display at 483 on the first boot, tap at 740 when changing power, Y at 740 for pickup and Start at 1560 for saves.

Power and audio need separate checks. The first EKG and karaoke starts took three updates from the switch change to the loop handle. The second EKG start took 301. R1057 started both devices repeatedly in three updates. R1058–1060 replayed the same V off save from R1053 in W (New) and X (Old). Each boot toggled the EKG eight times from update 740 at 420-update intervals. In R1059 X the furniture manager granted all four starts and the switch cues played, but neither sampled handle showed the loop. The other five boots started all four loops in three updates.

### Shared loop channels in town

The 31-piece town has eight fans. R1061–1063 checked raw handles across six more boots. All 24 starts took three updates. In R1066 X the [furniture manager](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundFurnitureMgr.cpp) admitted the EKG, but the shared sound player stayed full. Its lowest priority sound was a mole cricket (010007AE, priority 64). The EKG (010009BD, priority 60) could not displace it. Player 8 has three slots. Fan 0100082A and environmental loops use the same player. Switch clicks use a separate player. This reproduces a cause of silence. The earlier traces lack the player list needed to attribute each delay to an insect.

R1069 held the cricket through the first two starts. Both profiles lost those starts, then recovered for the last two. R1070 and R1072 let a duplicate fan expire while the EKG had a grant. The second start lost both fans for one update at tick 1588 because a retiring voice still looked active. R1073 checked the surviving owner's grant before releasing a live copy. In both profiles the fan stayed present and all four EKG starts succeeded. The first took four updates when the cricket acquired a slot during the handoff. The next three took three updates. Idle limits, native priorities, voice counts and save data are unchanged.

The call at EUR WA 2D2A48 hex runs only after the furniture manager grants a hold. Outside with a live listener, check the three group counts. Only a pair plus a distinct request needs the three-entry priority list. When ambience competes, preserve the higher priority copy. A live voice about to yield also checks the other owner's grant in at most 52 entries. Skip the redundant hold and let the native fade run. Leave single requests, three identical loops, indoor playback and unsupported layouts to the game. No additional voice heaps or persistent actor pointers. The original cartridge's candidate HoldSound offset still requires executable verification.

Run `python tools/compare_loop_pressure.py AUDIO A B C D W X` with private traces and stereo PCM. Use the [switch test](#switch-recordings-and-startup-power) profiles. The R1046 room A on cue and subsequent beep are the templates. Across the 16 R1073 matches the minimum channel score was .519 and the highest off control was .091. This identifies the EKG in the mixed output. Fan and cricket continuity use channel IDs. Outdoor sound balance, additional seasonal mixes and physical 3DS playback need separate tests.

- R1068, R1071 and R1074 use 4,600 samples. Clear the same room positions as the switch tests and start with an empty local test layout outdoors. Display a fan at offsets −32, +32 and +64 from the centre, then −64 for B/D only. Use X 240 Z 367 indoors and X 1296 Z 1007 in the village, facing north. Use 800 updates per slot including the skipped fourth slot. Display the EKG in the centre on slot five. Tap at 3840, 4030, 4220 and 4410. Record item, tick, pocket 12, request count, distance volume, priority offset, player ID, priority, player count and limit, furniture grant, switch state, two cue IDs, lowest cue and priority.
- R1069, R1070, R1072 and R1073 use W/X with the saved off device, eight alternating taps and 4,200 samples. Request a native cricket loop with a private handle from tick 280 through 2389 if one is absent. Record item, tick, three player cue IDs in priority order, priority offset, playable limit, heap count, playing count, playable count, grant, switch state, two cue IDs, cricket handle and furniture request count. Sample the list immediately before the cricket request and count immediately afterwards. These test inputs never run in the distributed plugin.
- The trace checker rejects R1069 for the missed start and R1070/R1072 for the lost fan. Use the matched R1073 recording for the final comparison. Captures and game data stay local.

R1075 deliberately requested a second cricket while the first was active, until tick 1850. W started with a natural cricket. X missed the first EKG loop. With two cricket voices and one fan the second EKG had no free channel in either run. Both started at 1852 after the extra request ended. The last two starts on each profile returned to three updates. This is a capacity boundary. The native player reports three for the current count limit, hard limit and heap count. Do not force another voice past those limits. This diagnostic did not establish how often two wild crickets compete.

### Seasonal EKG checks

R1344–48 used the two isolated 31-piece profiles without injected insect requests. The emulator start epochs were 1797590880, 1805366880, 1813232880 and 1821181680. The emulated town reported January, April, July and October 17 of 2027. R1348 repeated October after restoring both snapshots. Back up the entire private save and sidecars before changing dates. Both garden files changed even though the test driver never requested a save. We restored the originals and verified their hashes.

All 40 power-on attempts produced the EKG loop three updates after the switch. At least one fan voice remained in the sampled list. The July X run included natural 10007A9 (a cicada) during the first start. No test observed two simultaneous natural insect loops. Seven or eight fans requested sound at the start of the measured windows. This does not count visible fan actors.

In October W, actions 106 and 107 took priority at the fourth stop in R1347. The EKG remained on. Both R1348 profiles completed all four stops. The checker counts that interrupted input separately. The earlier forced two-insect delay remains possible under channel pressure. No sound priorities, heaps or ambience settings changed for these checks.

Add `--seasons` to the loop pressure checker. Record 4,200 updates using the R1073 fields. Replace the extra voice word at index 5 with the packed town date (16-bit year, month and day) and the cricket handle at index 14 with the player action. Tap A for five updates at 740 and every 420 updates thereafter for eight inputs. The checks compare grants, power, voice occupancy and actual EKG handles independently. The printed PCM scores still refer to the R1073 controls.
