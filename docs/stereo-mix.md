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
