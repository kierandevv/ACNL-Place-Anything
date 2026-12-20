# Music player distance and balance

Tested offline on EUR Welcome amiibo 1.5 in muted Azahar with one and two robo stereos (2A5E). Both routes used the same registered track. These are measurements of native mixer parameters. Physical speakers, isolated output waveforms and non-level terrain still need verification.

## Why the volume changed in town

R559 showed correct left-right pan with unexpectedly low distance gain in front of the stereo. The [town camera](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Camera/dCameraGame.cpp#L2226-L2237) can request a fade. [SoundObjBase::Calc](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundObjBase.cpp#L209-L227) applies it to positive depth before the distance curve. At depth 28.459 and fade 0.35 the scale is about 0.700, consistent with the observed drop. [Room playback](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundRoomMusicPlayer.cpp#L223-L249) uses this distance gain and its own track fades.

R560 isolated the effect by toggling only the stereo object's camera fade. The production change sets that flag once when starting playback. Both the runtime and offline checks verify the instruction at 0x331430 that binds the audio object. The plugin also checks the room player's object at +0x794 against the furniture manager's embedded object at +0x724. It restores the original enabled flag on stop if it changed it. A source handoff keeps the same playing handle and audio object. The global camera, ambient sound, master volume and native distance calculation are unchanged. There is no new per-frame hook.

| Player offset from one stereo (X,Z) | R559 town | R564 room | R564 town |
|---|---:|---:|---:|
| −48,31 | 0.661894 | 0.945509 | 0.945509 |
| 48,31 | 0.661894 | 0.945509 | 0.945509 |
| 0,63 | 0.392356 | 0.976511 | 0.976511 |
| 0,−63 | 1.000000 | 1.000000 | 1.000000 |
| 64,31 | 0.627521 | 0.896406 | 0.896406 |

## Paired measurements

- R562 exposed a remaining depth discrepancy of 0.001307 units. Calibrating the shared level-floor projection against ±63 units reduced it to 0.000010 or less. R564 compared 2,232 paired samples. Distance gain, final object gain and pan matched exactly in those samples. Peak surround difference was 0.00000012.
- R568 compared 2,284 paired walking samples. Peak differences were 0.000062 in gain, 0.000088 in pan and 0.000037 in surround, rounded up. In each scene the horizontal source position followed the previous update's player position. During the switch to the second stereo, the source index changed at 1180 and the position followed at 1181. No track restart was observed.
- R566 repeated the [wardrobe withdrawals](wardrobe.md#stereo-transfer-on-removal) with 32 pieces. Taking the table or its stereo transferred playback at 837. The fade flag returned to 1 when the group left range and to 0 when playback resumed. After the tests all six profiles retained the original pocket, dresser and layout data.
- Limits of comparison matter. R559 forced one indoor coordinate beyond the usable walking range. R561 at house (304,431) gave depth −58.04 instead of 46.81 despite matching player offsets. R563, R565 and R567 also encountered wall or camera limits. R564 moved the route one tile north and R568 shortened the second eastward walk to stay on open floor. Do not apply an indoor wall constraint throughout town. Instant test warps produce a one-update difference in listener position. Ordinary walking does not reproduce this delay.

## Reproduction

Use Display at tick 0 to place a robo stereo at house (240,336) or town (1296,976). In paired runs place another 64 units east at 260. Start song index 0 at 580, transfer it to the second source at 1180 when present and stop town playback at 1740. The driver selects the track via the native room manager indoors and the plugin's playback function outdoors. It bypasses the song selection screens.

For R564 place the listener at these offsets from the first stereo, starting at 520 in steps of 80 updates.

```
(0,31) (-48,31) (48,31) (0,63) (0,-63) (80,31) (32,31) (0,31)
(64,31) (16,31) (48,31) (64,63) (64,-63) (32,31) (0,31)
```

For R568 face north 40 units south of the first stereo at 520. Repeat at 1080, using the second stereo if present. Hold the stick left at 640–652 and 1250–1262, right at 760–785 and 1370–1395 (1370–1388 in the two-stereo case). The checker compares 596–1739 without a time shift. It skips the forced repositioning update and the next update only.

Use 1,800 rows of 16 little-endian words for each run. Record item ID, update, camera fade flag, player XZ, playback state, native source index, handle, sound object, relative X and depth, volume scale, distance gain, final gain, pan and surround. Store coordinates and gains as floats. For R566 use 1,600 rows of the R527 format with words 7–8 replaced by the fade flag and sound object pointer. Run `python tools/compare_stereo.py HOUSE_ONE TOWN_ONE HOUSE_TWO TOWN_TWO TABLE_TRACE CHILD_TRACE`. Supply directories containing Pa564.bin and Pa568.bin and the two Pa566.bin files. Keep raw traces local.

## Recorded music player output

On EUR Welcome amiibo 1.5, all 26 entries classified as music players in the local Item.bin checklist produced recognizable music in Azahar. We placed each on the floor via Display. The test driver supplied the registered song directly to the indoor manager or outdoor playback function. These checks cover the audio path after selection. The outdoor selector, handheld speakers, elevated terrain and model-specific effects still need separate comparisons.

### Long recordings

R569 used the robo stereo. R570 and R572 used the phonograph. Use the R564 offsets with only one player. Record song 0 in A (town) and B (house), then song 3 in C (town) and D (house). For each song, align the first eight seconds beginning at town second 88 to the house mix. Keep that sample offset for the next twelve two-second windows. The table shows median Pearson correlation for each channel in those held-out windows.

| Run | Song 0 L / R | Song 3 L / R |
|---|---|---|
| R569 | .7385 / .6825 | .8265 / .7751 |
| R570 | .5861 / .4962 | .7663 / .8087 |
| R572 | .7158 / .5930 | .7363 / .6831 |

The long test requires each median to reach .50 and exceed the separately aligned wrong-song control by .40. R570 fell short on one channel. R572 repeated the same route and passed. Every wrong-song median was within .007 of zero. Background sounds remain in both recordings. Correlation identifies common music but cannot establish equal loudness.

### Short cycles

R571 used the two ordered lists in `tools/catalog.py` (STEREO_CYCLES), one list per song, with the same four profile roles. Begin each 680-update cycle facing north 31 units south of the target. Open pockets at 15, touch slot 12 at 65 and press A at 120. The slot emptied at 138. Reposition at 260, start playback at 280, stop at 540, return to the pickup position at 548 and press Y at 560. Slot 12 was empty before the test driver cleared it again at 550. The original item returned at 561. Use the R564 trace format with the slot word in place of the camera flag and a cycle-relative update number.

All 24 pairs matched through these transitions. The seven position and mixer fields matched bit for bit across all 5,856 playing updates (296–539). Before playback, the unpositioned sound object had scene-specific coordinates at 280 and the first cycle had a gain difference at 281.

For each cycle align two seconds starting at town second 74 plus 22.75 per cycle, searching 24–34 seconds later in the house. Score the following three seconds independently per channel. Matching songs scored .2811–.9945 and the other song stayed within .030 of zero. The short check requires a .20 advantage over the control. These thresholds are regression checks for this fixture.

### Running the checks

Use muted, separate portable Azahar profiles with OpenGL and `--dump-video` to a private Matroska file per profile. Select mpeg4 video and pcm_s16le audio. Extract the original 32,728 Hz stereo stream without resampling, for example with `ffmpeg -i A.mkv -map 0:a:0 -c:a copy -f s16le A.pcm`. Keep the recordings local. The PCM checker uses NumPy.

```
python tools/compare_pcm.py A.pcm B.pcm C.pcm D.pcm
python tools/compare_pcm.py --variants A571.pcm B571.pcm C571.pcm D571.pcm
python tools/compare_music_players.py A571.bin B571.bin C571.bin D571.bin
```

## Town theme overlap

Town music and the stereo can play together at full volume. R571 had 59 and 32 full-scale channel samples outdoors and none indoors. R573 repeated the short cycles outdoors with and without music. The playing runs reached full scale 67 and 47 times, the silent controls zero. A single full-scale value does not establish audible distortion. Some original peaks extended across several consecutive samples.

The plugin now lowers only the town theme to 0.1875 over 12 native updates within 96 listener units. It restores the theme over 30 updates at 128 units or when the track stops. The gap avoids repeated fades at a boundary. These are design choices for outdoors. The [native theme manager](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundBgmMgr.cpp#L432-L438) continues to apply the volume. The existing music update checks the target and any delayed return before using the game's fader. A new native target takes priority. This adds one four-byte owner, no new hook, allocation or audio bank. The stereo, ambient sounds and effects keep their own volume.

| Trial | Playing routes | Full-scale samples per route |
|---|---|---|
| R575 same build, original mix | B, D | 64, 57 |
| R575 experimental fade | A, C | 0, 0 |
| R576 integrated fade | A, B, C, D | 1, 0, 0, 0 |

R576 A had one isolated right-channel peak at 289.157 seconds. All 48 placements, playback intervals, theme changes and pickups matched the test schedule. Compared with the same R571 indoor excerpts, median correlations across the 12 models on each route improved from .571/.461 and .520/.419 in the R575 controls to .959/.940, .930/.918, .792/.745 and .770/.730 in R576. Repeat on physical hardware, across an hour change and during actual event music.

To reproduce R576, run the R571 cycles in town for all four profiles, with A and B on song 0 and C and D on song 3. Replace the final seven trace words with theme value, target, remaining frames, return delay, theme state, source X and depth. Use `python tools/compare_music_players.py --fade A576.bin B576.bin C576.bin D576.bin`. For the PCM checker pair A and C with B571 and D571, then repeat using B and D as the town recordings.

R577 used the R569 pairings, Z offset 31 and X offsets 0, 110, 144, 110 and 0 at updates 520, 750, 920, 1100 and 1320. Both town targets lowered at 597, returned at 922 and lowered again at 1322. The test driver requested a native fade to zero at 1430 and a 30-update delayed return at 1500. Both targets stayed at zero until 1530, lowered again at 1531 and returned at 1741 after stop. Both indoor targets stayed at 1. Both song checks passed and no channel reached full scale.

## Model-specific music and record noise

The R569–577 recordings established song identity and mixing. R578 exposed a gap in the direct driver. Both routes retained source kind 249 (robo stereo) for **every** item. The indoor selector sets the kind separately from the track load. Without this step the sequence can sound correct while the [biquad filter](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundObjFurnitureAudio.cpp#L105-L133) and mechanical record loop are wrong.

R581 entered the native indoor menu 62 on four fresh boots, dismissed both tutorial pages and selected two registered tracks. Source kinds were 249 (2A5E), 242 (2C46), 254 (2C47) and 256 (2C4B). Both record models requested 01000867. The plugin now reads the sound kind from Item.bin at +8 and calls the guarded native setter at 32D0DC when starting or transferring the source. This applies to restored tracks too.

R583 repeated the R571 cycles, appending 2A5E to the first list and 2C46 to the second. The indoor driver uses the setter observed through menu 62 before loading the track. A second pair of actual menu comparisons covered 2C46 and 2CFE. All 26 models selected their catalog kind. All 11 record players held the expected live sound for updates 297–539 inclusive in each scene. The other 15 had neither secondary voice.

| Live loop | Models |
|---|---|
| 01000867 | 2C46, 2C47, 2E94 |
| 01000868 | 2ADB, 2B82, 2C49 |
| 01000869 | 2C4C, 2CFE, 2D61, 30A0, 30C5 |

Use the R571 row format, replacing words 9–15 with sound object words at +78, the loop ID at info +8, handles at +44/+48, cached IDs at +4C/+60 and the first live ID at handle +B0. Offsets are hexadecimal. Keep the raw files private.

```
python tools/compare_player_effects.py players A583.bin B583.bin C583.bin D583.bin --catalog Item.bin
```

### Sound heap and switch regression

Group 5 banks 1616–1618 use waves 54–56. The plugin now keeps waves 40–61 contiguous in the original format. Samples and ten banks total 183,520 bytes, an increase of 80,448. Moving 57 additional group 6 command streams to CPU memory frees 81,632 device bytes. The total command buffer for files 673–756 is 123,264 bytes. The audio worker reuses the validated group prefix for the offsets. The new layout saves 1,184 device bytes before alignment and adds 81,632 bytes of plugin memory. No additional TV space or sound heap reservation is needed.

R587 loaded the 32-piece developed town on Old and New Azahar profiles, alternating house entry and exit six times on each. On all 14 entries the loader had ten banks, all 84 external CSEQ addresses within the command buffer, the wave archive and 32 ready actors. Four disposal callbacks ran per return. The wave allocation address stabilized after the first return. Physical memory pressure still needs hardware testing.

R584 used two indoor and two outdoor copies. Follow the 800-update switch protocol at house X 272 Z 400 and town X 1296 Z 976. Use A at 272 and 462 and Y at 698. Sample item, tick, pocket, action, clip, actor, audio wrapper, sound object +78, its two handles, two cached IDs, two live IDs, volume and pad. For each pair the onsets matched at 278 and 468.

| Item | Off / on IDs (low digits) | Live updates |
|---|---|---|
| Desk light 2C7E and outdoor sign 2FAA | 95F / 879 | 7 / 36 |
| Birthday cake 2E61 | 874 / 873 | 7 / 27 |
| Large cake effect 302E | 9D5 / 9D4 | 6–7 / 28 |

Run `python tools/compare_player_effects.py effects A584.bin B584.bin C584.bin D584.bin`. The existing sound data covered all four items. This checks native voices and duration. A mixed recording cannot by itself establish exact short-cue loudness.

## Short switch levels after idle

R5631–32 used isolated European Welcome amiibo 1.5 profiles on Azahar. Each profile loaded one powered item, stood facing it and tapped A at play update 400 and every 300 updates through 4300. That gives seven off/on pairs per profile. Compare house A/B/C/D to town U/V/Y/Z. R5631 uses the normal mix. R5632 passes only the six target cues through the private recording filter. The filter and diagnostic inputs are absent from the playable plugin.

Use the paired light fixture with power bit 1 and just the test item. The actor origin is (272,0,304) in the house and (1360,112,912) in town. Stand 31 units south of the origin for the one-tile items and 63 for the 3×3 cake. Discard R5630 for comparison because the 31-unit test position was inside the large cake's footprint. In town the blocked cake did not restore. In the house the resident moved to the edge.

| Item | Off / on cue | Initial volume off / on | Applied distance gain | Surround pan |
|---|---|---|---:|---:|
| Desk light 2C7E | 95F / 879 | 64/127 / 64/127 | 1 | 0.93493 |
| Outdoor sign 2FAA | 95F / 879 | 64/127 / 64/127 | 1 | 0.93493 |
| Birthday cake 2E61 | 874 / 873 | 34/127 / 64/127 | 1 | 0.93493 |
| Large cake 302E | 9D5 / 9D4 | 34/127 / 74/127 | 0.97651 | 0.79376 |

Read the actor's sound wrapper at +300 and the furniture object at wrapper +8. For every live update verify the first handle's actual ID, initial volume, immediate external target, pan, pitch and surround pan. Compare the target with the final object volume after attenuation. This catches a wrong live voice even if the cached cue matches. These objects use the actor's true world elevation. The TV-specific zero origin correction does not apply.

Run `python tools/check_switch_levels.py local --ffmpeg PATH_TO_FFMPEG` with the private profiles and captures. Without FFmpeg the tool checks the trace, source and live sound levels, power and save recovery. In both runs the 112 sound starts occurred three updates after the corresponding taps. Across all 16 profiles, the item state changed on the sound start and returned to its original setting after the last tap.

The outdoor handles sometimes remained live longer. For example, birthday cake playback on the sixth power-on lasted 25 updates in C and 28 in Y in R5632. Compare the actual recorded samples before changing the sound lifetime. Extract 32,728 Hz stereo signed 16-bit PCM. Allow 0.8 seconds of silence within a burst, require 14 bursts with approximately ten seconds between starts and require at least a second of recording after the last. FFmpeg warns about the unfinished container tails on shutdown. All eight filtered recordings had the required audio.

| Item | Off frames | On frames | Off peak | On peak |
|---|---:|---:|---:|---:|
| 2C7E and 2FAA | 6,836 | 37,747 | 7,374 | 7,374 |
| 2E61 | 6,077 | 27,762 | 6,156 | 9,676 |
| 302E | 6,615 / 6,935 / 7,255 / 7,575 | 27,733 | 6,014 / 4,551 / 4,683 / 5,797 | 12,827 |

The large cake off cue uses a randomized wait between notes in sequence file 629 at command offset 0xE12. Comparing by tap number alone can therefore report a false difference. Require all four lengths on both sides and compare every repeat within each variant. Each isolated waveform matched exactly in both channels from first to last nonzero sample. Keep the native timing. These results cover the four items at the tested level positions. They do not establish equal perceived loudness over town ambience or on physical speakers.

## Looking for floating notes

R5640 A/U used a robo stereo (2A5E). R5641 B/V, C/Y and D/Z used 2C46, 2A95 and 2CFE. In paired private EUR WA 1.5 profiles, restore one idle player at house (272,304) and town (1360,912) in XZ. Stand 52 units west and 31 south. Set the first library bit temporarily. At play index 400 use the native indoor phase 4 initializer with song 0 and the outdoor playback function with selection 1. Stop at 2000. Recheck the post-run save and recovery state.

The house reached playback at 417 and phase 5 at 418. Town reached playback at 416 and phase 5 at 417. For 2A5E and 2A95 the first parameter group at actor +838 began a five-update rise on the following update and fell back over five updates from 2001. The other two models did not enable this group. These values do not establish particle emission. This direct test bypassed both menus and used an immediate outdoor stop. The indoor stop faded for six updates. The normal outdoor selector requests a six-update fade. Do not infer the selector timing from this test.

Run `python tools/check_stereo_visuals.py local --ffmpeg PATH_TO_FFMPEG`. Compare each marked image with the one four game updates later for indices 260–2269. Initial motion peaks over the floor included cockroaches in all four house recordings. For example, see A 1695, B 1302, C 1939 and D 1901. Restrict the repeatable overhead check to a 68×35 patch of clear wall ending at row 86 or sky ending at 128. Centre it horizontally on the stereo. Review changes above 50 in any 8-bit channel and require a change above 50 in the resident control patch.

Across the 16,080 captured images the largest overhead changes were 11, 11, 11 and 14 indoors and 3, 6, 0 and 0 outdoors. The resident control reached 231–239. No floating notes were visible in the inspected frames. These observations give no reason to add a synthetic note animation. The check cannot exclude effects near the speaker, faint effects or other models. Check additional players, other songs and normal menu entry separately.

## Selector timing and stopping a song

R579 stalled on the indoor music tutorial. R580 and R581 confirmed that the first visit requires two touch confirmations. R586 tested repeated song rows, changing songs while playing, Play after Stop and closing via B. The outdoor panel now stays open through selection and Stop, highlights pending touches, retains the cursor and allows Play to restart that row. A close during the wait cancels the pending selection. Outdoor controls retain the D-pad, A, R, X and Y shortcuts. Later comparisons cover [registration and the first-use guide](selector.md). The panel still uses its own layout.

R585 started playback 17 updates early on the first row and 23 early on the second. The panel queues these inputs and validates the actor, resident and reservation while waiting. The normal game update occurs immediately after the plugin callback. For a fresh menu load, the plugin compensates for that update only when the room player reports loading and its native 15-update wait is intact.

R589 identified a second issue. After Stop the manager passes a zero origin. The house kept a faint record loop while the sequence faded. In town, distance and height from that origin reduced gain to zero and cut the loop five updates early. The stereo update now retains the last position through detachment and projects the rest of the short tail using the indoor reference listener (240, 0, 367). Only for that tail, the object ignores the artificial height change. This is a reference-room approximation. Normal spatial tracking resumes on playback. See the pickup follow-up below.

R593 and the R598 regression tested phonograph 2C46 and 2CFE through the actual selectors. Tap A at 280, then dismiss the indoor prompts at 420 and 560. Select the first track at 720, Stop at 920, select the second at 1120, Stop at 1320 and close by touch at 1520. At both positions the music state, remaining load wait, player action and live record cue matched across updates 720–1599. Both loops were live at 754–937 and 1160–1337. Gain during active loop playback matched within .0001 and the height flag returned to its initial value. Action 6 resumed at 1549. The [later press tests](selector.md#releasing-a-on-music-players) matched the standing transition before the comparison window. One spatial update during the quiet stop tail and the unloaded object's idle gain differ.

Run `python tools/compare_player_effects.py selector A593.bin B593.bin C593.bin D593.bin`. A and B use 2C46, C and D use 2CFE, town first. Each 1,900-row capture contains item, update, relative X and depth, volume, playback state, load wait, music handle, shared audio object, flags at +34, loop ID, first handle, distance gain, bound object, player action and first live cue ID. Offsets are hexadecimal.

### Live changes and pickup

R594 found two one-update timing differences during a song change and replay. Picking up the final stereo also silenced it at the inventory transfer, before the indoor shrink finished. R595 narrowed that gap. The listener now stays active until the last stereo completes its fade. A successful pickup follows the shrinking actor for at most eight updates, checking that the native slot still belongs to that actor. A failed shrink or ordinary distance unload still stops immediately.

R597 started the first track at 720, changed to the second without pressing Stop at 920, stopped at 1120, resumed at 1320, closed at 1520 and picked up the active player at 1720. Both pairs matched the pocket item, selected song, music state and live record cue across 720–1799. The item returned at 1721, the sequence began stopping at 1728, state returned to zero at 1734 and the loop released at 1735. The indoor action ID during pickup is 67 and the plugin uses the generic animation action 196. This test compares sound and pocket timing, not the rendered pickup pose. For R597 replace R593 words 2–4 with pocket, menu and song, word 6 with the source index, word 9 with object +78, and words 12–13 with the second handle and first cached cue.

R596 documents the old outdoor pickup behavior. [Paired indoor selector tests](selector.md#which-player-owns-the-song) supersede this result. R596 used two village players 64 units apart. The four routes were 2C46 to 2A5E, 2A5E to 2CFE, 2C46 to 2CFE and 2C46 to 2ADB. Play song 0 at 580 and pick up the original source at 920. The music handle ran continuously, while the new kind and loop followed the remaining model at 921. When replacing one record loop with another, the second voice took over. Check its cached ID while attached. Clear the fixture pocket at 1200 and pick up the second player at 1460. Record 1,800 rows in R583 format, with the second item ID and source actor in words 3–4.

```
python tools/compare_player_effects.py switch A597.bin B597.bin C597.bin D597.bin
python tools/compare_player_effects.py transfer A596.bin B596.bin C596.bin D596.bin
```

## Record sound after closing the selector

R699 compared ten alternating starts and stops of phonograph 2C46 in four isolated EUR Welcome amiibo 1.5 profiles. A and C used the town. B and D used the house, with the player at (304,367) and (240,367) respectively. Tap A at 280 with the first-use guide already dismissed. From 400 alternate songs 0 and 3 every 200 updates. Stop each 120 updates after touching its row. Use four-update touches. Restart song 0 at 2400, close with B at 2520 and pick up at 2670.

### What was in the recording

The native record loop detached earlier at the more distant indoor position. Its calculated gain was zero there, compared with about 0.01253 at the reference position and outdoors. The latter gain is about 38 dB below unity. This is the mechanical loop, separate from the song fade.

Use the [PCM capture procedure](#running-the-checks) and run `python tools/compare_pcm.py --tails A.pcm B.pcm C.pcm D.pcm`. For each of ten song starts in B, align D using a one-second mono excerpt. Subtract the two indoor stereo recordings without gain compensation. Require two seconds of identical PCM before the interval and two after, with differences confined to the left channel for at most a quarter second. The native source pans fully left at detach.

Three stops met these checks. Six windows had other differences outside the interval and one also differed on the right. Each clean difference was identical across 5,711 sample frames at 32,728 Hz, about 175 ms. Left RMS was −79.15 dBFS and the largest absolute sample difference was 38 in signed 16-bit units. The right channel matched exactly. This identifies a small repeatable signal in the two house mixes. It does not measure a hearing threshold or isolate the outdoor cue from town ambience. The town captures contained 10 and 4 full-scale channel samples and the house captures had none. These counts alone cannot identify audible clipping.

### Closing while music plays

R703 exposed a separate difference on closing the selector during playback. Menu 62 restores the mechanical loop from silence to normal level over eight updates. R704 checked the input to the native position update. It uses the previous gain. R705 missed the second zero. The final code applies two zeros then 0.125 through 0.875 in eighths before returning to the regular game calculation. The nine-update adjustment runs only for a live attached source with an active sound handle and a current calculation. Stopping or leaving clears it. It changes the record object's final volume without changing the distance curve used by the song, the town theme or master volume.

[R706 and R707](selector.md#touch-duration-and-drag-cancellation) matched the live record cue, pre-position volume, distance gain and pan at the indoor reference position. There is still a one-update difference in the internal detached position on Stop. Hardware output, off-reference release and audibility in the town mix remain open.

### Repeated stops and full-scale samples

R699 had three groups at full scale, all in the left channel. The eight and two consecutive samples in A were 1.613 and 1.503 seconds before the next matched song excerpt. The four in C were 2.165 seconds before the next excerpt. The timestamps are relative to aligned audio, not the button press. Correlation does not identify which background or interface sound caused the peaks.

R1349 reused an old test coordinate (200,208). It now hits Back. The first song played through pickup, so that run cannot be used to check Stop. R1350 used (160,170) in town. It used the standard capacity with a private input driver. A and C retained normal town theme fades. B and D kept the lower theme target between stops after the first start. This experiment only changed the theme target during the test.

All 40 stops started fading at touch release plus six updates. Each recording contained 11 matched song intros including the last restart. With one-second references at 107.161 and 114.275 in the R699 indoor B recording, the lowest stereo correlation was 0.9340. No channel reached full scale. Between 78 and 148 seconds, A and C reached absolute sample values of 27,875 and 27,890. B and D peaked at 16,531 and 14,074. These are different town mixes. The experiment does not establish a consistent loudness improvement from holding the theme down. Keep the normal fades.

Run `python tools/compare_record_peaks.py local A B C D` with private audio and profile directories. Use the R699 input sequence with the corrected Stop position and only outdoor profiles. R1350's 16 trace words are item, update, pocket, menu, song, music state, source, playback handle, theme value, target, remaining updates, return delay, theme state, mechanical volume, player action and record cue. The checker requires actual Stop transitions before scoring the output.

### Mechanical sound during pickup

R1351 compared an actively playing phonograph in the house at X 240 or 304, Z 336, and in town at X 1296 or 1360, Z 976. The listener was 31 units south. Run the R1350 inputs on one player per boot. Stop began at update 530, and pickup at 2670 began fading at 2678. At the reference X of 240, the house lowered the mechanical source gain and changed its pan at 2678. Town held the previous position and gain through 2679. Stop already matched the room gain change at 532, despite the internal position changing at 531 in the house and 532 outdoors.

R1352 shortened the position hold on both paths. That moved Stop gain one update early. R1353 shortened only the pickup tail and lost the last position at 2684. R1354 retained the full tail but still calculated the first pickup gain one update late. R1355 moved the projection before the music state changed and applied it too early. R1357 set the correct initial position but the game reused the previous gain. R1358 marked the calculation due and R1359 compared a direct recalculation. Both restored pickup timing at the reference position.

Before R1739 the pickup path set the reference position on the attached source and marked a zero update counter dirty. The [mixer tests below](#pickup-mixer-order) supersede that approach. This follows [SoundObj::UpdateChanged](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundObj.cpp#L47-L55). The runtime and executable checks cover the position stores and counter update. This adds no mixer hook or new sound instance. The selector's Stop path retains its original timing.

The [26-model checks](selector.md#tapping-a-stopped-song) compare the pickup window including release. The house X 304 control still reaches zero gain and releases the cue earlier. The outdoor reference is fixed because there is no equivalent room origin in town. A handle timing comparison cannot isolate that low-level sound in the full village recording.

### Isolated phonograph release

R1728 compared ten stops and pickup per town run. The normal outdoor background prevented clean subtraction. R1729 kept only cue `0x01000867` audible in four private EUR WA Azahar captures. The test filter returned zero for other cues at the [external volume read](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/lib/nw/src/nw/snd/internal/snd_BasicSound.cpp#L121-L180). It is absent from the distributed plugin.

Run `python tools/compare_record_release.py local` with private traces and stereo PCM at 32,728 Hz. Each profile played three times. Stop at (160,170) triggered six updates of sequence fade starting at 530, 730 and 930. Measure from the last nonzero right sample to the last nonzero left sample.

| Profile | Detached X magnitude | Left-only frames | Absolute peaks |
| --- | ---: | --- | --- |
| A house | 304 | 0, 0, 0 | none |
| B town, experimental projection | 304 | 0, 0, 0 | none |
| C house | 240 | 5575, 5557, 5557 | 34, 38, 38 |
| D town, normal projection | 240 | 5417, 5914, 5408 | 34, 23, 38 |

The cue ended three updates after fade began at 304 and seven at 240. Town reproduced both outcomes when given the corresponding projection. The shipping projection produces a faint 165–181 ms tail even where a different indoor listener would hear none. Keep the fixed reference because the town origin is unrelated to the room. These measurements cover Stop only. The attempted fourth start did not enter playback, so the later pickup cannot establish its release. Audibility against town ambience and on console speakers remains open.

### Isolated handoff and pickup

R1730 placed 2CFE west of 2C46. Walking to the other player changed the indoor listener position. In C the first handoff used X 192, with gain 0.128 and pan −0.819. Both channels contained the decay. Counting the extra left samples alone would have missed it.

R1731 used two unobstructed listener positions 64 units apart. A started at X 240, moved east to 304 and returned. C started at 304 and visited 240. B and D reproduced those paths outdoors with a private change of detached projection at update 1300. The shipped plugin always uses 240. Only the phonograph loop passed the R1729 filter. The other player's cue was checked in the trace.

Start song 0 on 2C46 at 660, select song 3 on 2CFE at 1100, return to song 0 on 2C46 at 1480 and pick it up at 1760. All four runs entered steady playback at 692, 1138 and 1518 with the expected sources. Fades started at 1115, 1495 and 1768 and lasted six updates. The pocket received 2C46 at 1761 and the remaining stereo stayed silent after fade-out through 2019.

| Event at X 240 | House left-only frames / peak | Town left-only frames / peak |
| --- | ---: | ---: |
| Switch away from phonograph | 5425 / 13 | 5559 / 51 |
| Pick up playing phonograph | 6558 / 11 | 7621 / 11 |

At X 304 neither event produced a left-only tail in either scene. At 240 the measured differences were 4.1 ms on change and 32.5 ms on pickup. The game reported identical gain, pan and release timing at matched coordinates. The recordings differ in phase and length. A fixed shift of the game fade is unsupported. Full-mix masking and console audibility remain open.

The same comparison command now requires R1729 and R1731. The trace has 16 unsigned words per update covering item, index, pocket, menu, song, sequence state, source index, handle, relative X and depth, attenuation, object offset 0x24, gain, pan, player action and mechanical cue. Each R1731 file has 2020 rows. The recorder stopped after the trace and left an unfinished container. The extracted audio includes at least 35 seconds after the last burst in every profile.

### Pickup mixer order

The 32.5 ms difference in R1731 was the **duration of the left-only portion**. Measured from the common attack, the right channel stopped 959 samples earlier outdoors and the whole clip ended 104 samples later. R1734 and R1735 repeated four pickups in each of four profiles. Tap song 0 at 400, B at 520 and Y at 675 in each 900-update cycle. All 32 control clips matched the R1731 A loop exactly at stereo frames 200000–269999 and 274000–276999. Yet the left-only part lasted 6361–6794 frames indoors and 7530–7737 outdoors. R1735 recorded the high and low halves of the game clock in words 0 and 3. Seven updates took 234 ms in both scenes.

R1736 sampled the mixer's actual external volume and pan. During pickup, the indoor mechanical voice first used the detached position at 684. The outdoor voice did so at 683. R1737 left the counter alone and corrected that voice. R1738 isolated the **song** by matching the current sequence handle. Indoors the song used gain 0.01253 and pan −1 from 683. Both outdoor builds still sent 1 and 0. Matching just the cached object fields in R1358 had hidden both errors.

R1739 calls the game's [room player volume update](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Sound/dSoundRoomMusicPlayer.cpp#L223-L251) once before a playing pickup unbinds its source. It preserves the six cached spatial values and update counter for the mechanical voice. No allocation, extra sound or permanent mixer hook is required. The normal Stop command and six-update fade stay unchanged. The fixed reference position still applies.

Run `python tools/compare_record_release.py local` with the earlier controls and these captures. R1739 used two cycles per profile. Words 8–11 hold mixer read count, volume, pan and tick low word. A/B isolate the loop and C/D isolate the song, house then town. All eight pickups sent the expected mixer parameters in order. The left-only loop lasted 6524 frames indoors and 6476 or 6483 outdoors, within 1.5 ms. The final song phrase had 5419 or 5579 left-only frames indoors and 5573 or 5417 outdoors. This compares timing at one listening position, without asserting identical full mixes.

R1740 kept normal playback and observed song parameters on the R684 route for all 26 models. A/C are indoors, B/D outdoors. Replace the three library fields with read count, volume and pan. All 26 pairs passed the selector, source playback, pickup, pocket and final song mixer checks. The first fade update was 638. Physical audio and other positions remain open.
