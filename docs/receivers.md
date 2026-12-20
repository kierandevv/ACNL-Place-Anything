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

R1025–1028 used the EUR Welcome amiibo Hardware32 diagnostic with isolated, muted Azahar profiles. Run `python tools/compare_receiver_audio.py AUDIO A B C D` with NumPy. AUDIO contains private files a1025A.pcm through a1028D.pcm (signed little-endian 16-bit stereo at 32,728 Hz). A/B are room trace folders and C/D are town folders. Each folder contains Pa1025.bin through Pa1033.bin and the compass runs listed below. Retain identification excerpts locally. The offsets and thresholds are specific to these captures.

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

## Compass orientation and tabletop turns

The compass counter turns its needle against the model's yaw. R1034–1035 verified the nine local rotation components on both floor compasses (2B4D and 2C11) during four turns each way. In R1036 the upper compass on table 29E4 finished pointing correctly but missed the swing. The needle differed on 46 samples across two turns. R1037 traced the indoor counter to actor +884 hex. The eighth rotation update triggers the impulse. The outdoor counter stayed at zero.

The indoor turn routine at 56FD70 hex notifies the room's child list through virtual methods FC and 100 hex. Outdoor tables have attachment links, but the room list does not supply those callbacks. During a successful floor turn, collect attached compass slots in one 32-bit mask during the existing carry pass. Check the live parent, attachment, turn delay, compass table and both relocated methods. Pass the direction to the native method and allow the model to settle normally. Clearing the movement also clears the mask. No extra hook, save field or scan while idle.

R1038 restored the counter. R1039 on 29F0 completed four turns in both directions. In the R1040 fixture on 29E4, one direction completed two turns before the next two requests were blocked. The opposite direction blocked all four requests in both scenes. The sampled needle, heading and player clip matched throughout the comparison windows. This test covers turning the table with its contents.

For the receiver checker use 2,920 rows per file. Store item, tick, pocket 12, actor yaw, player clip, actor state, compass joint index and the local 3×3 rotation matrix by rows. Start floor grips at 900, then every 400 updates for four holds of 100 updates each. Use stick X +135 in R1034 or −135 in R1035 for nine updates from +25. R1039 and R1040 place the table at 483 and 2C11 at 843. Start at 1080, with positive X in A/C and negative X in B/D. Pick up at 2780. Compare from 100 updates before the first grip until pickup. The receiver checker also tests rejected turns and the settled needle orientation.

R1041 separated inventory timing from the compass. Repeat four pocket openings from 360 every 400 updates, closing at +195. First open and close, then cancel the item menu, use Display on the third attempt and open and close again on the fourth. In both profiles the player left clip 26 at +218 inside and +220 outside for the first three requests. The last plain close took +220 or +221 outside. The outdoor difference was present before any furniture was placed. Keep the native inventory timing instead of forcing an early release on Display. The pickup clip still started at 2062 and returned to idle at 2088 in both scenes.

## Clocks beside a TV

The English item labels in the EUR game identify 2C58 as the alarm clock and 2C51 as the round clock. Both are class 59. The original R394 indoor and outdoor tap sweep and R1031–1032 hand checks include both. In R1042 display a clock at 483 and desktop TV 2F28 two tiles to its right at 843. In A/C switch the TV on at 1040. In B/D tap the alarm clock at 1040 and switch on at 1330. Tap the clock at 1650 and 1890. Turn the TV off at 2070 and tap the clock again at 2460. Pick up the clock at 2700.

Record 2,900 rows with item, tick, pocket 12, buttons, clip and action. Then record the clock countdown, two clock cues, clock gain, second, TV power, two TV cues, TV gain and TV actor readiness. The TV switched six updates after each request. While it was on, both clocks kept requesting ticks at intervals of 29–31 updates. Compare the R1025 regal clock tick with eighteen windows from 139, 139.25, 110.52 and 110.05 seconds for A–D and with the gaps halfway between ticks. Median correlations were .317, .377, .690 and .551 against .087–.103 between ticks. This confirms the ticks remained audible in the recording. The R1042 programme comparison alone was inconclusive.

R1043 repeated the same inputs with the disposable profiles' initial time set to 1797590880. The clock ticks matched the earlier indoor template in all four recordings. Compare 18 one-second programme windows from second 139 with alignment offsets of −28.71 and −28.815 seconds and a 30 ms search radius. The median scores for A/C and B/D were .051 and .087 against .021 and .023 for the clock-only control and .016 and .013 for the other schedule. The shared signal is weaker than in the TV-only comparison. Keep the separate programme test and do not infer exact programme loudness or full schedule coverage from these samples.

## Saved TV volume in town

R5600–01 compared a desktop TV (2F28) already powered at load, unlike the earlier pocket and switch trials. Use four isolated EUR Welcome amiibo 1.5 Azahar copies with the paired light fixture, 2F28 and 2BA3. A and B enter the house. U and V stay outside. A and U start powered, B and V off. Set the emulator start to 2026-12-20 06:56:10 UTC and confirm programme 6 (travel). Stand 31 units in front of the TV. The house floor is at Y=0 and the town ground at Y=112.

The native TV update supplies a zero world origin alongside its listener-relative position. Village height attenuation therefore treated the TV as 112 units below the player. Distance gain remained 1, but the game multiplied the programme by 0.30. The outdoor update now saves and clears the TV height flag and restores it before returning. The game's master fader, other sound sources and indoor path are unchanged.

| Measurement | R5600 before | R5601 corrected |
|---|---:|---:|
| House / town source volume | 0.45 / 0.135 | 0.45 / 0.45 |
| Programme clips at the most frequent sample offset | 8 / 124 | 48 / 124 |
| Matches with either TV off | 0 / 0 | 0 / 0 |
| Median projected level in matching clips, left / right | 0.258 / 0.235 | 0.785 / 0.821 |

Run `python tools/check_saved_tv.py local --ffmpeg PATH_TO_FFMPEG` on the private captures. Each run checks 4,900 consecutive updates per copy from index 200, including six programme wraps, matching position, distance and pan, inactive controls and save recovery. The volume check reads the final source value separately from its scale and distance gain.

The recording check takes the first half second of each second from 100 through 223. It searches around a three-second lead in town, requiring correlation above 0.1 in both channels at the most frequent exact lag. Silent reference clips cannot match. FFmpeg warns about unfinished capture tails after emulator shutdown. All eight decoded recordings extend past the required interval. The projected level includes ambient sound and depends on which clips matched. It supports the audible improvement but cannot establish identical final mixes. Recheck other elevations, programme changes and physical playback separately.

## Scheduled changes on a saved desktop TV

Use the saved TV setup above and run `python tools/check_tv_schedule.py local --ffmpeg PATH_TO_FFMPEG`. Start the emulator on 20 December 2026 UTC. The town clock in this fixture shows Tuesday 19 January. Verify the actual programmes in the trace. Both trials use the corrected height flag.

| Run and start | Town schedule | Aligned updates in order | Matching half-second clips after each change |
|---|---|---|---|
| R5603, 07:16:20 | Travel → laundry at 09:18 → shopping at 09:19 | 1,879 / 1,795 / 1,059 | 20 of 41 / 20 of 27 |
| R5605, 04:57:20 | Exercise → shopping at 06:59 → news at 07:00 | 1,734 / 1,795 / 1,205 | 20 of 41 / 13 of 27 |

Compare updates 200–5099 per profile, aligning the first broadcast by programme frame and later ones by the native reset. The manager replaced the source once per change. Laundry started with three silent updates, shopping and news with one each, indoors and outdoors. A silent source can still hold a different distance or pan before the first cue. Volume matched through that interval and all audible distance and pan readings agreed. Power stayed on and neither off control started a TV source. The post-run save, inventory and recovery checks passed. No new in-game save was requested during the broadcasts.

R5603 used the centre position. R5604 attempted a 24-unit lateral offset but the indoor player settled at 31 beside the paper tiger. Exclude that run from matched comparisons. In R5605 both players stood 40 units to the right and 31 in front. Settled distance gain was 0.96865, source volume 0.43589 and pan −0.09524. The screen check compares the next and copied frame indices, a 32-bit FNV-1a hash of the 2,048-byte TV texture, and the active sound group. The outgoing texture remains for the first update of a change. The new texture appears on the next update. During exercise frames 2091–2092 the town had already queued shopping while the house had not. The displayed textures and audio still matched. These hashes cover the source texture before rendering.

For audio use seconds 155–195 and 215–241 inclusive. Estimate the lead from the first trace tick of the new broadcast at 30 updates per second, searching within one second. Both off-control comparisons gave zero matches in all four windows. As above, FFmpeg reported incomplete tails outside the checked interval. The recordings establish programme sound in the mix. They do not measure every voice or guarantee identical speaker output. The [weather comparison](#news-and-weather-on-saved-floor-tvs) extends these checks to other floor models. Physical hardware still needs separate checks.

## News and weather on saved floor TVs

R5606 repeats the desktop TV side test at 05:43:20 UTC on 20 December 2026. The fixture changes from news to weather at 07:45 in town. Compare 1,683 aligned news updates and 2,905 forecast updates. The first weather update is silent on each side. The audio check found ten matching half-second clips in seconds 155–241 and zero against either off control.

R5610–14 cover [the floor TV catalogue](tv-weather.csv) with eight isolated EUR Welcome amiibo 1.5 Azahar profiles per run. Use the same time as R5606, with each television saved on. Use the class 41 order in receivers.csv, four models per run. In each pair the first profile enters the house, the second stays in town. Place the player 40 units left and 31 in front of the actor origin. A wide set projects its sound from 16 units to the right of its origin. Check the save, inventory and pending recovery record after each run.

R5614 Y encountered Wisp immediately after the player moved into position. A dialogue box remained open, the player entered action 15 and the source volume fell to 0.12956. Keep the normal dialogue mix intact. Exclude that pair and use the fresh R5619 C/Y run with the same inputs for 304D. The separate 2EA2 comparison uses channel 13 both indoors and outdoors. All other models use channel 12. The checks enforce both the update argument and the sound object's channel.

All 20 models passed across 35,042 aligned news updates and 57,676 weather updates. The four voice checks passed in each of 40 recordings. All 20 outdoor music comparisons picked the song selected by the game. This covers one forecast, the first three report cycles and level ground on the European Welcome amiibo emulator profile. The [extended forecast test](#extended-forecast-music) covers the later song changes on three models.

### How to reproduce the checks

```powershell
python tools/check_tv_schedule.py local --ffmpeg PATH_TO_FFMPEG
python tools/check_tv_weather.py local --ffmpeg PATH_TO_FFMPEG --archive PATH_TO_GARDENSOUND_BCSAR
```

Both commands use the private recordings and traces. Omit the audio arguments for trace checks only. No recording or game sound is included in the repository. Each trace contains 7,000 updates including startup. Check play indices 200–5099 or the remaining play window after delayed house entry. R5610 B had 4,604 play updates. Compare from the first common news frame, then align by the switch to weather. The table counts only overlapping frames. The instrumentation reads the source texture before rendering. Frame hashes exclude the first frame of each aligned segment because the previous picture can still be on screen.

Forecast 3 uses the fine-to-cloudy animation. Schedule entry 255 uses sound group 22 (0x06000028). Check a 601-update loop, advancing the voice report at frame 599. The game randomly chooses the backing song. Track the selected song per recording rather than requiring the random choices to agree.

The two-profile repeat placed the first phrase about two seconds earlier relative to the game ticks than the eight-profile runs. The first search missed it. Use the same window for all recordings. Extract 63 seconds starting six seconds after the switch tick divided by 30. Search within 2.5 seconds of each expected phrase time plus 3.25 seconds in that excerpt. For the voice check, decode the first sample of each of the four phrases from the verified local archive. Look for these at frames 15 and 195 of the first report and 15 and 225 of the second. Compare the same samples against four windows without speech in the third cycle. The table gives the minimum correlation across the four phrases and the maximum control score separately. Require each phrase to reach 0.20 and beat its own control by at least 0.10. Require the four timing offsets to span no more than 0.45 seconds.

For music, use the third cycle with no presenter. Align on the first voice, then compare seven one-second excerpts with the three indoor song references from R5610 A, C and D. The final three columns give median correlations for song IDs 0, 1 and 2 respectively. Require the selected song to score at least 0.20 and beat both alternatives by at least 0.05.

## Extended forecast music

R5624 uses the R5614 fixtures A/U, B/V and D/Z. Start at 05:43:20 UTC on 20 December 2026. Capture 16,000 updates per profile including startup. Use the previous comparison from play index 200 through the last available update, checking continuous ticks, stationary player, power, programme source, volume, projected position and screen texture. Check both recovery files and the pending record against the original fixture. No game save was requested during playback.

The forecast runs from frame 0 through 600 inclusive. It advances the report on frame 599, two updates before returning to zero. The report repeats after three cycles. The song must change after seven cycles and cannot repeat immediately. Require the two changes at indices 4,205 and 8,412 relative to weather frame zero. Starting the two counters together again after a song change would play the wrong report.

Run `python tools/check_tv_forecast_music.py local --ffmpeg PATH_TO_FFMPEG --archive PATH_TO_GARDENSOUND_BCSAR`. Without the audio arguments this checks only the state and recovery traces. Compare each outdoor recording with indoor R5610 A/C/D. Compare each indoor recording with outdoor R5610 V/U and R5611 V. The initial room-to-room comparison incorrectly identified the third D track as song 2. A strong shared sound near seconds 18–21 outweighed earlier matches. Use opposite locations and a consistent offset to reduce false matches.

Align the first two tracks using the first voice of their respective reports. For the third track the presenter is silent, so use the first phrase of the following report. Compare ten one-second excerpts starting at seconds 14–23 of each reference excerpt. For each candidate, sum only correlations within two samples of a common lag and divide by ten. Require a score of at least 0.20 and a lead of at least 0.05 over both alternatives. Require the voice correlation to reach 0.20.

| Model | Aligned news updates | Aligned weather updates | Indoor song IDs | Outdoor song IDs |
|---|---:|---:|---|---|
| 2EA2 | 1,795 | 11,923 | 2 → 1 → 0 | 1 → 2 → 1 |
| 2F28 | 1,752 | 11,947 | 1 → 2 → 1 | 2 → 1 → 0 |
| 3064 | 1,811 | 11,989 | 0 → 2 → 0 | 0 → 1 → 2 |

The selected songs won all 18 comparisons. The lowest winning score was 0.263 and the highest alternative was 0.120. All six recordings kept the expected report phase through both music changes. These checks identify the resulting songs and verify source updates through each change. They cannot rule out a sub-frame interruption at the speaker. Other forecast animations and physical playback remain open.

## The programme and the switch have separate sound sources

R1289–90 used all 20 class-41 floor televisions. Use the order in receivers.csv, alternating A/C and B/D. Record ten 900-update trials per profile. Insert a TV at index 12, use X at 15, touch the item at 65 and choose Display at 120. Tap A at 310 and 680, then Y at 760. The two emulator start times were 1797590880 and 1797617100. The town clock can differ from the emulated system clock. Use the live programme number to identify the broadcast.

All 40 indoor/outdoor pairs showed the correct power transitions and pocket transfer. In R1289, every model had a higher median correlation across nine one-second programme samples than with the other schedule. R1290 was inconclusive. Subsequent traces identified programme 11 (talk) and programme 10 (football) respectively. The [football timeline](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundTv10Soccer.cpp) and the observed cues show why one short excerpt is insufficient. The two scenes can play different crowd and commentary sequences.

R1299 and R1300 found the shared programme source at distance 96.5–96.7 in town instead of 28.46 or 32.65 in the house. At update 500 gain was 0.80454–0.80517 outside and 1 inside. Changing the switch sound could not address this. R1301 compared both TV widths and multiple listener positions. The ordinary furniture projection with a depth offset of 50 matched at the front. Removing that offset produced a distance of 78.46 for the desktop TV.

R1302–03 corrected the projection but found another difference after about 300 stationary updates. The village camera fade reduced gain to 0.718–0.728 even at the correct distance. R1303 town C stopped responding to the scripted inputs partway through model six. Only 15 pairs from that intermediate run are scored.

The EUR WA call at 3439D8 hex updates the nearest TV through SoundTvHandle. The wrapper uses the original call outside an active outdoor listener. In town, it applies the same listener as the other furniture and clears only the programme object's camera fade flag for the duration of SoundTvBase::Update. The native source keeps its programme timeline, fades, filtering, direction and master volume. The original flag is restored before returning. No per-TV scan or new sound allocation is needed.

R1305–06 and the recording repeats R1309–10 passed all 80 paired trials. Each model returned to the pocket after power on and off. From updates 365 through 679 the two scenes matched within 0.001 on source distance, distance gain, pan and volume, including the idle transition. At update 500 all gains were 1. The source used the expected programme and cue range, then stopped after switch-off.

Run `python tools/compare_tv_programmes.py A B C D --audio local` with the four private trace directories in place of the letters. The 16 little-endian words are item, update, pocket, programme, clip, active, actor state, two cues, then source fields B4, B0, 18, 1C, 24, 30 and AC hex. Omit the audio option for trace checks alone. With PCM, the checker prints a comparison against the alternate schedule. In R1309 all 20 talk samples scored higher than their controls, though the correlations were weak (0.0423 to 0.0994). Football remained inconclusive. These mixed samples include environmental sounds. They cannot establish equal loudness at the speakers.

## Football in the recorded mix

R1310 starts all 20 models on cue A53. The sequence can vary pitch and gain before later cues diverge. Comparing one mixed recording directly with another missed the common samples. The new check looks for the game's own football waves in each recording independently.

Run `python tools/compare_football.py local path/to/GardenSound.bcsar` with the private archive, aRUNPROFILE.pcm recordings and azdensePROFILE/user/sdmc/Vapecord/PaRUN.bin traces. Use stereo signed 16-bit PCM at 32,728 Hz. The reader checks the archive hash, decodes the five mono DSP ADPCM waves from group 28 bank 0x220 in memory, and tests wave zero at transpositions −2 through +2. No samples are exported.

Repeat the R1310 inputs on four muted private profiles in town. R1776 A/C used even catalogue indices and B/D used odd indices, starting at zero. Initial clocks were 1797617107, 1797617114, 1797617121 and 1797617128. Discard the first attempt with programme 0. The corrected captures used programme 10 throughout all 40 stable windows. All 40 passed the original switch, source, pocket and indoor level comparisons. Stopping the emulator after the last trial left the video containers without final trailers. PCM extraction covered every measured window. The verifier rejects short windows.

For trial i starting from zero take 11.7 seconds from 105 + 30.1i indoors or 76.2 + 30.1i outside. Compare the mono difference signal to each differenced template after whitening both with the mix spectrum. Multiply peak normalized correlation by the square root of template duration in seconds to reduce chance matches on short sounds. Use 0.10 as an empirical identification threshold. The last two columns use equal windows starting 14 seconds later, after power-off.

| Recordings in verifier order | Detections |
|---|---|
| R1309 talk, house and town | 0/20 and 0/20 |
| R1310 football, house and town | 20/20 and 17/20 |
| R1776 football, town A/B and C/D | 17/20 and 15/20 |
| R1776 after switch-off, town A/B and C/D | 0/20 and 0/20 |

The table gives the original whole-semitone result. Each model had at least one current outdoor match. The lowest per-model best score was 0.1156. The highest talk and post-switch scores were 0.0632 and 0.0579 respectively.

### Fractional pitch in the football recordings

The game sequence in file 0x283 contains randomized pitch bends, including ranges of ±5 and ±30. The original whole-semitone check missed eight R1776 and three R1310 plays. Recheck the **same** samples with 1/64-semitone steps from −30 to +30 for wave zero and −5 to +5 for wave four. The tool reports the original counts before combining the two searches. It applies both searches to every control and requires each football window to pass individually.

At the same 0.10 threshold all 80 football windows passed, including 20 indoor and 60 outdoor plays. The weakest football match was 0.1272. All 40 talk and 40 post-switch windows stayed below threshold, with maxima 0.0804 and 0.0671. No game code or audio files changed. This identifies programme audio in the recorded Azahar mix. It does not measure speaker loudness, prove that every branch played or check uninterrupted playback.

## Walking past a TV

R1373 sent the player past the indoor camera limit and into a wall. In R1374–75 the westward walk still passed the camera limit before hitting the wall. R1376–77 let the player reverse direction twice without resetting the heading. The second turn took the indoor player to the edge of the room. The two paths diverged by up to 2.42 units in Z. These runs also included missed indoor inputs and a later pickup of an earlier TV. Do not use those sequences as evidence of equal sound or a successful inventory transfer.

For R1378 and R1381 use the stationary test above with initial times 1797572880 and 1797623100, profiles U/V indoors and Y/Z in town. Record player X/Z instead of the two cue words. Set X/Z to 256/399 indoors and 1312/1007 outdoors at updates 380 and 500. Face east and then west. Hold the horizontal stick at +100 for updates 385–398 and −100 for 505–518. Compare the first displaced sample through the end of the hold (387–499 and 507–644). Check both signs of stereo pan and both endpoints of the walk.

Run `python tools/compare_tv_programmes.py --walk U V Y Z` with the private trace directories. The resets have their own reported differences. For example, on 2A6C the indoor distance at update 501 was still 73.60 while the outdoor source had reached 64.50. The room reached 64.50 on the next update. Both reached 32.65 by the first westward step. The reset jumps the player instantly and is separate from normal walking.

R1379 started at 1797623280. The indoor walk includes a house entry and preparatory pickups. At 2EA2 and 2F28 the indoor profiles were already on programme 20 while town was still on 9. Moving the start three minutes earlier in R1381 kept all 20 comparisons on 9.

R1380 uses the first schedule with A/B indoors and C/D in town. Stand north of the TV at X 240. Start at Z 336 facing north and reset to Z 288 facing south. Add 1056 to X and 608 to Z in town. Use +100 then −100 on the vertical axis with the same timing. Run `python tools/compare_tv_programmes.py --depth A B C D`.

| Run | Programme | Pairs | Maximum position error | Maximum distance error | Maximum gain error | Maximum pan error |
|---|---|---:|---:|---:|---:|---:|
| R1378 horizontal | 7 | 20 | 0.000504 | 0.000401 | 0.00000138 | 0.00000240 |
| R1380 depth | 7 | 20 | 0.000336 | 0.000203 | 0.00000060 | 0 |
| R1381 horizontal | 9 | 20 | 0.000504 | 0.000401 | 0.00000138 | 0.00000240 |

All 60 pairs passed the switch, source activity and pocket checks. Source volume matched exactly during the walks. The largest distance differences during scripted resets were 9.107 and 10 units on the horizontal and depth routes respectively. These traces measure the source before mixing. They do not measure a physical speaker or cover every schedule.

The verifier checks all 900 samples of every scored trial. The item leaves the pocket at 138 and returns at 761. The actor switches on at 316 and the programme source follows at 318. Both switch off at 686. All 155 stationary and 60 walking pairs met those timing checks, including the older captures with known gain differences. Run `python tools/test_compare_tv_programmes.py` to check single-update regressions and invalid source values without captures.

## Two uninterrupted turns

Use `python tools/compare_tv_programmes.py --turns A B C D` with the four private trace directories. Repeat the programme 7 schedule from R1378, with A/B indoors and C/D outdoors. Use the R1378 fields, horizontal stick magnitude 100, and the ordinary approach for power-off at 645 and pickup at 740. Both turns happen before the return at 645. No heading or position reset occurs between turns.

- R1779 uses the original Display location. At 380 move to X 256 Z 310 facing east indoors, or add (1056, 608) in town. Hold east 385–396, west 397–424 and east 425–452.
- R1783 uses X 240 Z 335 facing north for Display and both switch requests. Add (1024, 608) in town. Walk directly from the switch without repositioning. Hold east 385–400, west 401–430 and east 431–454.

Both routes passed on all 20 models. Compare player X/Z, clip and source volume throughout updates 365–679. Require two stereo reversals and compare gain, pan and distance separately during abrupt position changes. The maximum errors below exclude those short reset intervals.

| Run | Position | Distance | Gain | Pan |
|---|---:|---:|---:|---:|
| R1779 | 0.000489 | 0.000412 | 0.00000144 | 0.00000233 |
| R1783 | 0.000733 | 0.000641 | 0.00000227 | 0.00000349 |

The scripted jump in R1779 produced different listener distances on updates 381–386. Returning to the TV in both routes also produced differences within 646–652. The largest distance difference was 18.079 units, with a maximum pan difference of 0.04762. Changes in this test are immediate writes during input. Check the timing of actual gameplay repositioning before changing the shared listener.

Earlier attempts show why the route matters. R1778 turned into the southern room limit. R1780 tried to switch on from behind and never started the first programme in either scene. R1781 reached X 322.72 where the indoor listener stopped following the player exactly. Two models also had divergent player paths. R1782 reached the opposite camera limit, and the indoor 2C1D trial stayed on clip 28 through pickup. The cause of that interruption is unknown. These attempts are excluded from the 40 paired results.

## Moving a powered TV

Run `python tools/compare_tv_programmes.py --slides A B C D` on the same four private profile directories. Use R1783 placement and programme 7. Replace zero-based trace word 10 with actor Z. Each trial lasts 900 input polls. Leave the TV on during movement. Tap A at 680 to turn it off and Y at 760 to collect it.

- R1784 holds A for 80 updates from 380 and 500. Pull at 407 and push at 527. Each stick pulse lasts nine updates at magnitude 100.
- R1785 holds A continuously from 380 through 619. Alternate pull and push at 407, 459, 511 and 563.
- R1786–88 repeat the continuous grip with X set 12 units west at 370. R1787 and R1788 start at 1797572940. R1787 records player action in the low byte of word 15 and the halfword at player + 0x8CA above it. R1788 allows waiting at 295 if an announcement is in progress and counts skipped polls above the action byte. The recorded R1788 trials did not need that wait.

The 60 paired trials cover 200 one-tile moves. Check the player clip and position from 365 through 679, including six wind-up and 25 travel samples. The actor moves smoothly before the player's collision origin advances. Require monotonic travel, a full 32 units and stable arrival. Maximum actor Z difference was 0.000031. Centred player positions matched exactly. From the west, the player aligned by 392 with peak X error 0.000062.

Source volume and gain matched exactly. Pan differed by at most 0.00000030 during alignment and matched during all slides. The forced X change at 370 produced a separate pan difference up to 0.028572 and distance difference up to 5.89925 on 371–372. During gameplay the first three samples of the push travel clip differed by up to 0.0014 distance units. Other distance differences stayed within 0.0001. These are native source measurements before mixing.

### Interrupted trials

R1786 B entered clip 28 before the first switch press on 2C1C. In town D the second pull stopped during wind-up. The following push succeeded, leaving the TV at Z 880. A and Y aimed at its old location missed. Subsequent trials with that TV still playing are invalid. R1787 A recorded action 42 with clip 28 on 2BC3 at 234–391, covering both the switch and grab requests. This is consistent with the [indoor announcement seen previously](wide.md), but this trace lacks the message ID. The comparison uses 19 R1787 pairs and both sides of R1788 for 2BC3.

R1788 C missed the first push on 2EA2. The original scripted return put the player at Z 943 with the TV at Z 944. The next trial also failed. The checker records all three interruptions separately. Neither original outdoor attempt logged a refusal reason.

### Recovery after a blocked slide

For R1789 and R1790, aim at the **actual** actor Z plus 31 at 645 and 740. The next attempted move can change the final tile when an earlier move failed. Check that Y returned the expected item before setting up another trial. Keep the original timing for power, movement and pickup. Use only town profiles and the R1786 clock. In R1789, repeat the first four D models (2A6C, 2A82, 2ABA and 2C1C) on A–D. Word 15 records the result of the movement clearance checks, cleared after each sample. All 16 controls completed four moves with no refusal.

In R1790, display 2C1C and place a villager observed in the walk hook at X 1264 after wind-up starts. Restore the villager's previous position ten updates later. Record squared distance to the target tile centre, truncated to an integer in the upper 15 bits of word 15. The lower 17 bits record the failed condition and return site.

| Profiles | Villager intervention | Result | Final TV Z |
|---|---|---|---|
| A/C | Retreat tile Z 976 at 517 | Pull refused at 518, code 8198 | 880 |
| B/D | Destination Z 912 at 465 | Push refused at 466, code 1029 | 944 |

Each TV remained stationary during the refused step. The player resumed the hold and completed the remaining inputs. All four TVs stayed powered until the off request and returned to the pocket. These tests reproduce the earlier movement patterns with known obstructions. They do not establish that villagers caused the original failures. Preserve the clearance checks.
