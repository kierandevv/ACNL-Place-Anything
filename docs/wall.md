# Wall mounting experiments

Standard and Hardware32 builds check for `Vapecord/OutdoorWalls.flag` on the SD card once at startup. [Opt in](hardware.md#optional-wall-placement) to place new mounts. Existing mounts restore with or without the flag. The dedicated wall trial always enables placement. Experimental profiles use a disposable EUR Welcome amiibo 1.5 town in Azahar. Only the dedicated cold-boot profiles save. The player's inventory path remains **Pockets → furniture → Display**. Any support must be a real placed object. A mount needs a free spot, its own dresser reservation and a verified way to remove it before the support.

Build with `./build.ps1 -WallTrial` for a separate `local/WallTrial.3gx`. Use a disposable offline Azahar profile with a copy of both the town and its matching Outdoor files. Keep your normal plugin and save together in their original profile. To stop testing, return to that profile. Avoid older builds that lack mount recovery. Back up the town, both layout slots and pending file together before switching.

See [dense panel layouts](panel-density.md) for the separate 32-actor allocator trial.

## Recovering saved wall items

If you switch from a wall trial to the current standard or Hardware32 build, approach the panel and wait for the mounted item to appear. Press **Y** once to recover the mount, then again to recover the panel. After pickup, placing the wall item back onto a panel requires the flag or the dedicated trial. A dual-use item can still be displayed on the floor where normally supported. Keep a separate backup before testing. Do not transfer an experimental save to a console for these checks.

Previously the panel restored without its lamp. The hidden record still owned the attachment slot, so Y could recover neither piece. The restore path now accepts a saved wall model only with an existing matching support, correct orientation and valid footprint. It keeps the pocket ID, dresser reservation, power, attachment offsets and wall interaction clips. The existing actor and memory limits still apply. A distant panel can appear before its attachment. No save format change or second model pool is required.

### Startup flag and saved inventory

R1923–27 used four isolated EUR Welcome amiibo 1.5 Azahar profiles with Hardware32 diagnostics at cap 16. Four controls without the flag displayed a panel, cancelled the second selection and kept the wall item. With the flag present, four wall-only items and four dual-use items mounted through Display across both support widths. The panel left pocket 12 at update 138 and the item left pocket 13 at 398. Dual-use models displayed the wall variant and stored the original pocket ID.

All eight saves retained the linked dresser reservations. After removing the flag and restarting, Y returned the mounted item first and the panel second. Another Save and Quit restored the original inventory bytes with an empty layout in all eight cases. Run `python tools/compare_mount_recovery.py local --opt-in` with the private traces and snapshots to check both saves. The installer and rollback checks covered both European packages with and without a prior plugin. Console memory and scripted movement remain open.

### Floor and tabletop controls

R1928 and R1929 ran the same Hardware32 diagnostic plugin at cap 16 with the startup flag absent and present respectively. Four isolated EUR Welcome amiibo Azahar profiles used temporary pocket fixtures without saving. In each, face north at (1296, 1007), display the ranch table 29F0 at 120 and its top item at 380, tap A at 650, then use Y at 760 and 930. At 1040 replace the recovered table in the test pocket with the floor fixture. Display at 1160, tap A at 1350 and use Y at 1460.

The three clocks 3057, 305A and 3067 kept their original models on both surfaces. The fourth profile used desktop TV 2F28 on the table and wide TV 3064 on the ground. All four profiles transferred items at 138, 398 and 1178, and returned them at 764, 931 and 1461. The desktop TV changed from 0 to 1 at 656. Across 1,600 updates per pair the sampled player clips, actions, live slots and two upper actor offsets matched. These checks compare the two outdoor settings. They do not measure the clock hands, wide TV picture or audio.

Use `python tools/compare_mount_recovery.py local --ordinary` with the private traces. The checker requires the expected non-wall IDs and transfer times independently in each run so a shared placement failure cannot pass.

### Refused mounts and retries

An incompatible width used to say “Clear the tile ahead” even when a panel was necessary. With wall placement enabled, follow the support hint for a simple panel or glass partition. Approach the front. If the panel already holds a piece, take it down with **Y** before using **Display** again. Dual-use furniture can still use a compatible tabletop or a free floor spot.

Use `python tools/compare_mount_recovery.py local --refusals` on R1930–35. Each trial uses one of 29E9, 2F81, 3057 or 3064 in pocket 13. Start at X 1296 Z 1007 facing north. Enable the startup flag and keep cap 16. These are unsaved Hardware32 diagnostic runs on EUR Welcome amiibo in Azahar. The first run in each pair captures the old feedback.

| Runs | First attempt | Correction |
|---|---|---|
| 1930 / 1933 | Display the other panel width from pocket 12, then the item | Y at 540, Display the matching support from pocket 14 |
| 1931 / 1934 | Display the correct support, then try from Z 945 facing south | Return to the front |
| 1932 / 1935 | Mount the item, then try the other compatible item from pocket 14 | Y at 800 to clear the panel |

Retry Display at 1020 and press Y at 1210 and 1410. The checker tracks the last placement result, all three pocket words, both models, active slots and the player motion sequence. It allows action 22 to end at +235 or +236 after opening pockets. In R1930 and R1933 profile 0 it ended at 496 and 495 respectively during the rejected attempt. Pickup timing stays exact.

All 12 original refusals logged the generic obstruction. The 12 repeats logged the correct support, approach or occupancy hint. All 24 retained the refused item, accepted the corrected attempt and returned the original pocket IDs. Mounts used clips 169 and 170 with transfers at Y+4 and Y+1 respectively. Both supports used clip 37. No live slots remained at the end. The logs verify the notification text sent to the HUD. Physical display readability remains untested.

### Full pockets after a restart

Keep **Y** for pickup even with new wall placement switched off. With full pockets, dismiss the game's warning and free a slot. Pick up the item first. Free another slot if needed before collecting the panel.

R1940–41 start from the R1924–25 save pairs in separate EUR Welcome amiibo Azahar profiles at cap 16 without the wall flag. The player faces the restored support at X 1296 Z 1007. Pocket indices below start at zero. The private driver temporarily fills 12 and 13 with copies of 14 and 15, then empties 14 and 15 one at a time to finish the rearrangement. Only the final state is saved. The plugin handles both transfers.

| Update | Input or check |
|---|---|
| 290, 350 | Fill pockets and attempt Y on the mounted item |
| 450, 530 | B to dismiss and return to play |
| 660, 730 | Free pocket 14 and retry Y |
| 850, 950, 1030 | Try Y on the support with full pockets and dismiss |
| 1150, 1210 | Free pocket 15 and retry Y |
| 1350, 1458 | START and confirm Save and Quit |

R1936 reached both pickups but the scripted START went only to the game pad. VapeCord checks the controller separately and the layout generation stayed unchanged. Exclude that run from save evidence. R1940–41 also supplied START to VapeCord's IsSTARTDown in the private driver. Packaged builds use the original controller check.

All 16 full-pocket attempts entered action 41 with idle clip 12. The dresser slots and displayed models stayed intact. All eight mounted items returned to pocket 14 using clip 169 or 170. The panel returned to pocket 15 using clip 37. R1942–43 restarted each saved town, moved to (2096, 2144) and returned to (1296, 1007). None of the pieces reappeared. All eight saves advanced one layout generation, cleared both records and preserved the expected pockets and dressers for all four residents, including the original IDs for dual-use items.

Run `python tools/compare_full_mount.py local` with the private traces and snapshots. Each row contains 16 little-endian words. Record local piece count plus 256 if the flag is enabled, sample, pocket 12, buttons, ready actors, dresser 158 and 159, panel and mount IDs, state, total record count, player clip, pockets 13 through 15 and player action. The restart driver replaces state and clip with player X and Z. The host loan test exercises each alternate slot and checks that a nonzero appearance prevents a return into that slot. Real console warning text and timing still need confirmation.

### Switching builds in Azahar

Run `python tools/compare_mount_recovery.py local` on the private EUR Welcome amiibo 1.5 trials. Start with 16 simple panels carrying lights, from the four [panel density profiles](panel-density.md). Approach (40,29) or (43,29) from the south. The target lamps in order are 2A0A, 2A0A, 2D77 and 2D0A. The 16 trace words are local record count, sample, pocket 12, input, ready actors, simple panels, lit attachments, support and upper model IDs, upper state, total record count, player clip, pocket 13, player X/Z and player action.

- R1914 reproduced four failures in the old standard configuration. All 16 panels loaded without their lights. Both Y presses left pockets empty and all 32 records intact.
- R1915–16 tapped A at 350 and 510, then Y at 730 and 970. The lamps switched off and on with clip 168. Clip 169 accompanied the lamp pickup and clip 37 the panel. Both items remained in pockets through a distance trip. These eight trials cleared pocket 13 in disposable memory and did not save. At 340 the standard profiles had 17–18 ready actors and Hardware32 had 24 with the limit set to 32. These are counts for this specific model mix.
- R1917–18 repeated the two taps and first pickup without editing pockets. Press Start at 960 and confirm at 1068. R1919–20 restarted each saved town and moved away at 1100 and back at 1320. All eight saves advanced one generation. Exactly one dresser item moved to pocket 12. All 31 other records, 15 remaining links and all other inventory bytes matched after saving and after the cold boot. The vacated panel returned without a duplicate lamp. Each snapshot directory is named `mount` followed by the run and profile, with `pre` and `post` subdirectories.
- R1921 loaded the R1197 snapshots in the standard configuration. The recorded wall models were 3058, 3065, 305B and 3068. Y returned the original pocket IDs 3057, 3064, 305A and 3067. R1922 used Hardware32 with R1182 snapshots for 29E9, 2F81, 2A0A and 2E6B. Both runs approached (40,30) from the south. All eight returned the upper item to pocket 13, then the simple panel or glass partition to pocket 12. Neither actor nor record returned after streaming away and back. These were unsaved pickups.

The 36 isolated boots ran with diagnostic input and tracing in Azahar. Building, town and player checksums passed, with no logged unmapped accesses or exceptions. The checks cover eight individual examples and dense light layouts. They do not establish physical memory headroom or every possible mount and finish.

## Why the shelf disappeared

The [original partition experiment](engine.md#catalog-and-wall-placement) created an exotic wall shelf 29E9 but could not show it outside. R1165 measured its source transform at the model callback before applying the village curve.

| Scene | Actor X, Y, Z | Model X, Y, Z | Ground height |
|---|---|---|---|
| House at the back wall | 240, 0, 208 | 240, 80, 224 | 0 |
| Town | 1296, 0, 976 | 1296, 80, 992 | 112 |

Both actors reached state 2 and continued updating. The shelf model origin was 32 units underground in town. The indoor X/Z tile scan found the back wall at row 6, columns 5–10, with wall code 3. Front was row 13, code 1. The side walls were at columns 4 and 11. There was no corresponding house wall in the outdoor scene.

R1166 compared four outdoor placements with an exhibit partition 2CD4 one row behind the shelf. The unmodified shelf remained invisible. Adding the ground height made the shelf visible above the partition. Moving the origin to the middle of the partition and using heights 48 and 32 above ground put it near the top edge and over the picture respectively. These are rendering probes. They do not supply physical support, move collision, relocate sound sources or make the mount safe to save.

## Coverage and next checks

The 119 wall candidates have two mounting groups in Item.bin byte 25. Group 4 has 84 single-cell and 15 double-cell entries. Group 5 has five single-cell and 15 double-cell entries. The measurements below cover both groups. Check all four rotations, player clearance, interactions, pickup order and ownership through a cold reload. Keep wide items off narrow supports.

## Simple panel

R1167 placed the simple panel 2FE3 and the exotic wall shelf in the same cell. The panel owns the floor reservation. The test links the shelf to the panel record, without invoking the native tabletop parent path. Heights 48, 40, 32 and 28 relative to ground were visible. At 48 the top of the shelf was close to the trim. At 28 it was near the bottom half. R1168 used height 36 and moved the model origin from 16 to three units in front of the panel centre. The shelf faced the player at placement in all four directions. The rear view showed the plain back and the side views showed a thin shelf against the panel. Y returned the shelf first, then the panel, on all four runs. The probe used a floor pickup clip and fixed pose offsets. Movement and save safety are still open.

Use the panel at X 1296 Z 976. Start 31 units away facing the cell. Display the panel at 0 and shelf at 300 using pocket 12, confirming at +120. Step away at 610, inspect at 750, return at 810, press Y at 850, clear pocket 12 at 980 and press Y at 1020. A through D approach from south, east, north and west. Inspect the transforms before correction, then the rendered result. Never allow the diagnostic driver to save.

## Choosing a support and using the native attachment

R1169–70 surveyed all 119 models and repeated one case. A render correction alone was insufficient. Wide models clipped into the tile screen (2FEF). R1172 compared 16 supports with the wall TV and selected the glass partition (2F3C) for the wide group. Use the simple panel (2FE3) for the other 89. Stand facing the panel's front and use Display again with the wall item. Bare ground, a mismatched support or a different orientation should be refused. Only one mount fits. Move the support and mounted piece together. Y takes down the mounted item before it takes the panel.

R1171 and R1173 used an upper-layer actor with a real parent index at +60C and one child on the panel at +62C. The attachment already includes terrain height. Group 4 starts 80 units above the support origin, group 5 starts 48 above. Both are 16 units forward. Adjust the local vertical and forward offsets at +614 and +618 to finish 36 above and 3 forward on the simple panel or 32 above and 6 forward on glass. R1173 verified the shelf in all four directions. The parent count cleared before the second pickup.

R1174–75 checked 120 native placements including one repeat. Start at X 1296 Z 1007 facing north. Select pocket index 12 at update 65, confirm Display at 120, repeat 260 updates later, step aside at 520 and capture at 595. Return at 635. Y at 675 returned the mount at 679. After clearing the test pocket at 758, Y at 795 returned the panel at 796. Each trial lasts 900 updates. The validator checks model updates, pivots, attachment and pickup order. Frame file size checks do not establish visual parity.

R1176–77 pushed and pulled eight pairs with the trial placement code. The shelf and lamp completed all four turns with the simple panel. The wide TV and map followed the glass partition on two right turns in R1177. Other wide attempts did not turn. Check player clearance at both ends before treating these refusals as correct. Both pieces could be picked up in order in all eight runs.

## Cold starts

R1178–80 used four new copies of the private town. First place a panel and mount using pocket indices 12 and 13. Press A, save normally, restart Azahar, press A again and save. Restart again and pick up both pieces. The shelf, wall TV, lamp and world map kept their reservations. The TV and lamp switched saved power states. All four restored models were too high and too far forward. On ground at 112 the shelf returned at Y 192 instead of 148 and the TV at 160 instead of 144. A correct layout and parent link alone miss this regression.

R1182–85 repeated placement and three cold starts per town with the fix. During a pocket throw the actor accepts the offset immediately. On restore, set the two offsets to their target values after validating the parent and child link in the existing startup check. This avoids accumulating corrections on repeated updates. The four pivots matched before and after both loaded restarts. The TV saved power 2 then 1 and the lamp saved 1 then 2. The shelf and map saved 0 both times. After both pickups the last restart showed no actors or placements. All four inventories matched their R1180 baselines. Building and player checksums passed throughout.

R1186–87 varied the approach for the third wide turn. With both a TV and a map, face north at (1296, 1007) for the first two right turns. Move to (1264, 1007) for the other two. All four turns worked, ending two cells west of the original anchor as the pivot changed. Both items returned in order. This verifies a route through all orientations, without establishing indoor parity for every approach.

Run `python tools/compare_wall_mounts.py Item.bin A B C D U V Y Z --cold 0 1 2 3 --saves snapshots` with the actual private trace directories in place of the profile names. Snapshots contain the town and both layout slots under profile/run, including R1180 as the inventory baseline. Omit both optional arguments for the no-save probes alone.

## Round electric sign on all four walls

Run `python tools/check_wall_switches.py local --ffmpeg PATH` with the private EUR Welcome amiibo 1.5 Azahar captures. Select one trial with `--run`. R2794 puts 2FCB on the back, left, front and right walls in main room slots 24, 51, 93 and 58. Use the same four rotations on a simple panel at (42,29) in town. Start facing the sign and tap A for four updates at 220, 340, 460 and 580. The first back and front approaches indoors start one unit nearer the wall. Compare timing separately from the matched offset test.

All four pairs used clip 168 from +2 through +33 and changed switch state at +10. The indoor and outdoor controllers matched for 600 updates per pair, including the delay and flicker. Indoor action 105 and outdoor action 196 remain distinct. For the second back-wall activation, sample the unobstructed top of the sign. Indoor brightness rose from 99 to 121 at +15 and reached 213 before switch-off. Outdoor brightness rose from 78 to 99 and reached 206. Both showed the two dips and returned to their starting levels. The visible timing matches for this view. The scene brightness differs.

R2795 began with the resident 10 units from the panel footprint on the front and right approaches. Floor restoration requires 15 units of clearance. The sign was absent for the first tap. Moving away at update 300 restored the sign by 302 and all three later switches worked. Keep this as a clearance check. R2796 starts clear until both pieces load. Offset the resident at 180, 300, 420 and 540 by (−10,6), (10,−6), (−6,10) and (6,−10), exchanging axes for side walls. Collision can shorten the inward offset. All 16 matched off-centre approaches finished centring by contact. The largest difference in either horizontal coordinate during the 34-update reach was 0.00055 world units.

### Light-emitting effects

The sconce 2D7B and rococo candlestick 2DD9 switched on time in R2799 but their shade animations started one update late. Each differed for five samples on each of four switches. Both are class 61 effects. The outdoor point light already recognised lit effects, while the first material step only ran for ordinary lamps. Use the same emission check in both places. Keep non-light effects, saved-state restoration and automatic changes outside the manual correction. This change adds no hooks, actor scans or allocations.

R2797–2800 repeated R2796's four off-centre approaches on each of the 16 wall lights in `check_wall_lights.LIGHTS` order, one wall direction per model. R2798 V and R2800 Z entered dialogue (action 15). Use the complete indoor/outdoor pairs from R2801 B/V for golden wall torch 2AFC and R2796 D/Z for round sign 2FCB. Use R2801 C/Y and D/Z for the corrected sconce and candlestick. The checker reports both the catalogue run and the actual capture used. R2801 also repeats the round sign on the back wall.

The 16 matched pairs covered 64 switches. All reached clip 168, switched after ten updates and matched the indoor shade controller during the 600-update window. Maximum alignment error was under 0.0006 world units per axis. For each front-facing pair in R2797–2800 the sampled material brightened at update 470 and returned to its unlit level after switch-off. This video check covers the regal wall lamp, sweets lamp, small spotlight and red-tasseled lantern. Other directions use controller traces.

For floor coverage run `python tools/check_lamp_switch.py local --run 2802`, then 2803 and 2804. Face east at (241,336) indoors and (1329,944) outdoors. Tap at the same four times. All 12 pairs matched clip 159, switch contact at +5 and the material animation. The set includes all ten remaining class 61 light emitters, with two repeat controls.

| Run | Models |
|---|---|
| 2802 | 2C7C, 2CA0, 2D06, 2E5F |
| 2803 | 2AF9, 2AFA, 2E61, 3074 |
| 2804 | 2E5E, 30B4, 2C7C, 2CA0 |

These tests check inventory and layout recovery after each isolated run. They do not measure individual flame particles, ground illumination, audio mixing or physical frame delivery.

### Visible flame timing

Run `python tools/check_flame_video.py local --ffmpeg PATH` on the private EUR Welcome amiibo 1.5 recordings. Compare updates 430–629 of the second switch cycle. For every model use a house recording, a town recording and a house control. Verify switch edges, player clip, material controller and recovery before comparing pixels.

- R2802–04 cover floor items. The original camera hid the stone lantern opening under its roof. R2807 B uses the lower room camera and U supplies the outdoor view.
- R2805 showed the player's hat crossing the sconce while reaching up. R2808 faces the right wall to expose the flames from the side.
- R2809–12 repeat the indoor switches in disposable profiles with only the ten furniture palette entries zeroed. The checker requires zero room contribution, unchanged actor positions, player movement, switches and material values. This separates light cast around the room from the visible source. The normal builds use the game's unmodified palette.
- A delayed entry in R2810 D reused marker numbers during the door transition. Begin decoding the room captures at 78 seconds. Use the same crop for each indoor control and original. Centre the birthday table and 2017 cake patches on their wicks to avoid measuring the illuminated cake surface.

The checker measures each camera's change from unlit to lit in a fixed region. It requires a warm source, sustained illumination and a return to the unlit baseline. Times are the first updates crossing half of that region's RGB change after contact. They measure rendered output and include local bloom, material response and video compression. They cannot prove identical individual particle trajectories.

All 13 normal pairs reached the visible midpoint three updates after activation. Every steady source remained visible and every tested source went dark again. The table gives switch-off midpoints in game updates. The birthday cake 2E61 was the only control whose activation midpoint changed, from three to two.

| Models | House | Town | House without cast light |
|---|---:|---:|---:|
| 2C7C, 2AF9, 2E5E | 2 | 2 | 1 |
| 2CA0, 2AFA, 2AFC, 2D7B | 2 | 1 | 1 |
| 2D06, 30B4 | 2 | 2 | 2 |
| 2E5F | 3 | 2 | 1 |
| 2E61 | 3 | 2 | 2 |
| 3074 | 1 | 1 | 1 |
| 2DD9 | 2 | 1 | 2 |

Seven outdoor regions faded through the midpoint one update sooner. Removing the indoor tint reproduced the outdoor midpoint in five of those seven. Birthday candles 2E5F and rococo candlestick 2DD9 still differ from the control. The earlier exploratory comparison used wider cake crops and found nine differences. Crops containing illuminated surfaces can change the measurement. Preserve the matched controller timing while investigating spill and the two residual differences.

### Repeated candle fades after terrain lighting changes

R6110 D/Z (birthday candles) and R6111 C/Y (rococo candlestick) used the R2802 and R2808 saves with the Hardware32 code at cf79d82, input and video markers, and 318 building replacements. All four muted EUR Welcome amiibo 1.5 Azahar profiles reached 22:00–22:59 in game. Run `python tools/check_flame_video.py local --repeats --ffmpeg PATH` against these private captures. The original 39-recording check remains available without `--repeats`.

Each profile tapped A for four updates every 120 updates starting at 220. All eight contacts per profile reached the expected switch state at +5 for the birthday candles and +10 for the wall fixture. The floor reach used clip 159 for five updates and the wall reach used 168 for 32. Each pair matched material values across updates 190–1109. The save and layout recovery checks passed. This was a load and switch test without a new save.

The first outdoor activation coincided with a camera tilt towards the aurora in both towns. Keep its input and material checks, but compare pixels only for cycles 2–4. For each cycle use the previous 200-update crop method and also track when the brightest red pixel in the same patch crosses each level from 240 to 250. Both unlit baselines stayed below that range. This second measure tests bright highlights, which can occupy only a few pixels.

| Model | Whole crop off, house / town | Highlight off, house / town | All activation measures |
|---|---|---|---|
| Birthday candles 2E5F | +3 / +2 | +2 / +2 | +3 |
| Rococo candlestick 2DD9 | +2 / +1 | +1 / +1 | +3 |

All three measured cycles agreed at every highlight threshold. The full region still fades through half strength one update earlier outside. Delaying the whole effect would put the highlight and material timing out of step. Keep the current timing and investigate the surrounding glow with matched camera scale and exposure. The captures cannot separate camera projection, compression and light spill or establish identical particle output.

### Manual switch lighting on the ground

The light cast on the ground has a separate timing problem from the flame itself. Subtracting the unlit control from the indoor floor shows the old brightness on contact and five equal steps to the new brightness. The outdoor point instead grew or shrank by ten units per update over a radius of 100. Distant ground brightened later than nearby ground.

The shared single-point path now keeps the full radius while fading diffuse and specular colour over five updates. The native update adds ten to the requested radius of 90. A successful manual tap arms the change only between darkness and one source. A different source set cancels it. Loading, pickup, transitions between multiple lamps and the experimental two-point build retain their existing paths. The initial state cost 36 bytes on ARM. The fluorescent follow-up adds eight bytes and no heap allocation.

Run `python tools/check_flame_video.py local --ffmpeg PATH --spill` with the private EUR WA 1.5 recordings. Compare the indoor floor at (115,165), 36×25, with outdoor ground at (245,97), 24×20. Subtract each camera's own control before normalising the change. Use R2802 D and R2808 C with their zero-palette controls, then R6110 Z and R6111 Y with R6112 Z and R6113 Y. The latter two disable only the shared outdoor point. R6114–15 started changing brightness on contact, one update early. R6116–17 retain the initial brightness through contact. All six new private profiles restored their original saves after testing.

| Ground patch | Mean absolute error before | After |
|---|---:|---:|
| Birthday candles | 16.1–16.6% | 2.5–3.1% |
| Rococo candlestick | 16.8–17.2% | 1.3–1.6% |

Each value covers contact through +10 for both switch directions, expressed as a fraction of the local brightness change. All six revised cycles crossed half strength at +3 in both directions, matching indoors. Absolute brightness and distant surfaces remain separate questions.

The full flame patches retained the earlier one-update switch-off differences. R6116 Z cycle 4 also has one bright pixel at (245,72) at update 947. Its red value reaches 248 at +2 versus 230 on the first two measured repeats. Thresholds 240–248 therefore register early, while 249–250 cross at +3. The checker reports this open difference separately. Repeat with lossless capture to distinguish rendering variation from compression. Verify additional lamp types, mixed layouts and hardware before generalising the measurements.

### Lossless candle comparison

R6118 D/Z and R6120 C/Y repeated the same paired switches with Matroska, PNG RGB24 at 400×480, the same markers and the revised point fade. Run `python tools/check_lossless_lights.py local --ffmpeg PATH` with the private captures. Keep the historical MPEG-4 results separate. In all three measured cycles for each model, each threshold 240–250 crossed at +2 on ignition and +2 on extinction in both scenes.

The birthday candle pixel at (245,72) was RGB (255,239,214) on all three town updates 467, 707 and 947. The outdoor crop contained 14 pixels at or above red 240 on each of these updates. Re-encoding that same recording with FFmpeg using `-an -t 104 -c:v mpeg4 -b:v 8500000 -pix_fmt yuv420p` reduced those three peak values to 226, 228 and 230. This shows why the earlier encoded highlights are unsuitable for measuring the precise first bright frame. The outlier did not recur in the lossless test. The original uncompressed R6116 frames are unavailable.

The birthday candles also matched across the full crop at +3 on and +2 off. The rococo candlestick still reached its full-crop off midpoint at +2 inside and +1 outside, with activation at +3 in both. This leaves a narrower visual difference to investigate, independent of the confirmed ground fade.

### Rococo candlestick and wall lighting

R6175 used the R2808 C/Y pair in private EUR Welcome amiibo 1.5 Azahar profiles with Hardware32, 318 building replacements and 3× lossless RGB recording (1200×1440). A repeated C with the R2812 zeroed lamp palette in its private Environment folder. The control changes cast light without changing camera or object. Run `python tools/check_candlestick.py local --ffmpeg PATH` to verify the input and shade traces, save recovery, control and marked frames. All three followed the R6120 indoor shade for 920 updates, including eight switches.

For switch-offs at 590, 830 and 1070, project RGB onto the change from unlit to lit within each view. Use the 22 samples from −30 through −9 and the 20 from +10 through +29 for calibration. Scale the original crop coordinates by the render factor. Measure red in the outermost native column on each side for the background. The following ranges cover all three cycles.

| Recording | Signal at +1 | Background red change | First update below half | First update below red 240 |
|---|---:|---:|---:|---:|
| R6120 C room | 67.0% | 81.70 | +2 | +2 |
| R6120 Y panel | 36.2–36.3% | 0 | +1 | +2 |
| R6175 C room | 66.0% | 80.72 | +2 | +2 |
| R6175 A same room without cast light | 44.7% | 0 | +1 | +2 |
| R6175 Y panel | 44.5% | 0–0.02 | +1 | +2 |

Removing the indoor light alone reproduced the earlier midpoint. Keep the native switch and flame timing. At update 492 the indoor camera sees the back wall through the flames. The outdoor camera sees distant snow there. The panel itself is edge-on farther right. The room and town have different projections and ambient exposure even at the same render factor. The fraction of bright pixels remaining at +1 relative to each lit baseline was 15% for C, 2% for A and 26.1–26.5% for Y at 3×. The threshold and midpoint checks do not prove identical flame geometry.

R6177 B checked this distinction at native resolution. Use the Y fixture and start three sweeps at 490, 730 and 970. Hold X offsets 0, −4, −8, −12, −16, −24, −32 and +12 from (1357,148,944) for six updates each. Repeat with mask 15 after mask 11. Average offsets 2–4 per step. The two strips of distant snow at X 211 and 219, Y 43–58 stayed fixed. The panel edge at (236,75), 2×20, varied by 34.17–34.18 red levels and nearby snow at (266,98), 10×14, varied by 27.95. Both masks gave the same result in these patches. The offset and mask changes were private diagnostics only. Moving the light or delaying the flame to match a different background would change lighting on visible surfaces.

## Indoor interaction baseline

R1188–89 opened a dresser directly below the back wall. Discard these runs. For R1192–93 remove the dresser with Y at update 16 from X 240 Z 239 facing north, then place the wall item in the house. Use 900 updates per item, repeating the first model at the end. Display from pocket index 12 at 260 with confirmation at 380. Face the item at 520, hold A from 560 through 563, press Y at 675. For outdoor pairs place the panel first and pick it up at 795.

Of 120 trials, 28 played the wall reach (clip 168 at 562–593) and changed state at 570. The rest stayed idle on A, including clocks and ordinary decorations. The generic tabletop reach in R1190–91 gave these passive pieces a spurious interaction. Use the item's behavior class and light flags to distinguish the two paths. Never send the indoor player action to the village.

| Mount group | Pickup clip at 677–706 | Pocket transfer | Actor gone |
|---|---|---|---|
| 4 | 169 | 679 | 686 |
| 5 | 170 | 676 | 683 |

R1194 caught an extra shrink step on low mounts. The early transfer precedes the parent's update, so let that update run the first step. Only later transfers need the tabletop advance. R1195–96 also exposed four model IDs that the house changes on pickup. The simple panel uses models 3058, 305B and 3068 for pocket items 3057, 305A and 3067. The glass partition uses 3065 for 3064. Convert only the actor request when the appropriate support is present. Keep the original item word in the layout and dresser for pickup, withdrawal and recovery.

R1197–1200 exercised all four dual-use items across placement, restart, second save, restart, pickup, save and final restart. After restoring, the TV alternated from saved power 2 to 1. The three clocks stayed at 0. The original pocket IDs returned, the dresser matched the baseline and the final restart showed no stale actors or records.

R1201–02 compared 120 trials covering all 119 models, including the four original pocket IDs. Between updates 530 and 757 the player clip, pocket contents and presence of a mounted actor matched on each sample. All 28 switches matched the indoor state byte at +834 throughout the window. Clock fields at this offset can be pointers, so the comparison does not use them as switch states. This does not compare individual joints, sound output, lighting or clock hands.

R1203 repeated the two taps with a push, pull and four right turns between them. The lamp and TV changed state only on the taps. The shelf and map stayed passive. R1204 refused a shelf on bare ground, a wide TV on a simple panel, a lamp approached from the rear and a TV on an occupied glass partition. All four attempts kept the selected item. Add `--interactions` to the cold-start command above to include the additional paired, movement, refusal and dual-use checks.

## Rotation and streaming

R1205–08 used the four dual-use items. Rotate each panel right once, move across town at 1100, return at 1600 and start a normal save at 2040. The actors left the live list by 1104. The mounts were back at 1602. Simple panel models returned at (1299, 148, 976) and the TV at (1302, 144, 960). A cold load, second switch attempt, second distance cycle and another save preserved orientation 1 on both records. Two more starts covered pickup and the empty layout. All checksums, pocket transfers and layout checks passed.

## Interrupted layout publication

R1209–12 used disposable copies of the four R1205 saves with rotated mounts and the four R1207 saves after pickup. For each, confirm that both resident checksums match the pending file and that its 1,816-byte payload equals the newest layout. Keep the older layout and pending file intact. In the disposable copy only, shorten the newest layout to 80 bytes before launching. Run two separate cold starts with no placement or save input.

In all eight cases the game restored the damaged slot byte for byte. Both normal slots, pending copy, inventories and building checksum passed again on the second boot. The four rotated mounts returned with the correct panel yaw and pivot, including a powered TV. The four pickup cases kept both items in pockets and had no live actors. This simulates interruption during publication of the layout. It does not simulate damage to the native save or a physical SD card failure. The `--interactions` checks include these snapshots.

## Wall sounds and light fades

R1213–14 found that the high mount played the pocket rustle two updates late. One indoor sequence was interrupted by clip 28 and left an older actor in the room. Exclude that sequence and use the full repeat R1215–16. Sample the two furniture sound handles and four player handles on every update. Compare cue starts irrespective of the allocated handle.

With Y at 675, the first player handle for 01000557 appeared at 696 for all 26 high pickups and 698 for all six low pickups, in both scenes. The pocket transfer occurs earlier for low items even though their rustle comes later. Furniture cue starts matched for 28 active and four passive models. One 2F26 handle ended an update earlier outside. These measurements do not compare mixed audio or physical speakers.

All 16 lights matched the indoor switch flags. The village point light fell from 100 at 569 to zero at 579 in steps of ten. This field belongs to the village lighting path. It cannot establish matching brightness on indoor and outdoor scenery. Use `--sounds` with the trace comparison command to check the handles and fades.

## Repeating effects

R1217 found a missing visual toggle at the start of two one-shot actions. On 2EB1 the flash sequence ran one update out of phase and the flags stayed high after the first reset. On 2F26 the flags stayed off. For mounted classes 3 and 4, flip the two actor flags once on a successful trigger with the existing guarded game function at 576F40. Leave subsequent flashing and reset to the actor.

R1218 tapped A at 560 and 1240 and picked up at 1900. Both scenes started at 570 and 1250. The 2EB1 flags alternated over 161 updates per activation and cleared on reset. On 2F26 the action reset after 99 updates while the flags stayed on until the second tap. The sampled flags, clip, state and inventory matched. The first 2F26 sound handle again ended one update sooner outside. Run with both `--sounds` and `--interactions` to check the two pulses.

## Does 2F26 cut off early?

R1219 played 2F26 eight times per scene and ran two no-tap controls. A and B used the room, C and D the town. Start a four-update tap at 560 and repeat every 170 updates through 1750 in A and C. Press Y at 1900 in all four. With identical commands the handle duration varied within each scene.

| Scene | Live handle duration in updates | Ending similarity |
|---|---|---|
| House | 95, 97, 96, 96, 96, 97, 96, 98 | .985–.999 |
| Town | 95, 98, 96, 97, 97, 97, 96, 97 | .978–.998 |
| House without taps | No starts | .289–.608 |
| Town without taps | No starts | .554–.668 |

Use [muted PCM capture](stereo-mix.md#running-the-checks) and `python tools/compare_wall_audio.py captures A B C D` with the four private trace directories. The 16 words in the effect traces hold model ID, update, pocket 12, visual flags at +7A0, clip, field +784, state at +834, two cue IDs, actor and support pointers, four player cue IDs and point-light strength. Read the low byte of +834 for active switches. The test uses 32,728 Hz stereo PCM in a1219A.pcm through a1219D.pcm. Capture times are specific to this run.

The ending varies in pitch. Compare the high-frequency envelope using 512-sample Hann windows every 80 samples, keeping frequencies from 4,091 Hz to about 15.6 kHz. Use 350 ms at 113.29 s in A as reference, including the first play itself. For each activation find the best normalized match in a one-second window and check its relative amplitude. All eight outdoor endings passed. Neither control had a corresponding peak. There is no evidence of a missing ending in these captures. This does not establish sample-identical audio, matching bass or hardware speaker levels. Keep native voice release.

## Off-centre approaches

Action 105 in the house centres the player on the current tile over nine updates. The trial now uses that same approach for mounted switches. For Y, face the midpoint of the panel's front edge, independent of the model's visual inset. The [hand and facing tests](table-pickup.md#turning-before-the-player-model-update) include 2A0A, 2FCB, 2D6F and 2F81, both heights and widths. The correction to pickup timing in the model update is shared with regular furniture.

## Moving lights

R1235 switched between a green lamp 2A28 and a lit item on a panel or ranch table. The previous nearest-light calculation used the reserved cell. The reservation moves to the destination before the animation starts. At 1740 the tabletop lamp model was at Z 969.98 while the light was already at 944. A wall lamp started at (1296, 148, 979) but its light was at (1296, 136, 976). The third baseline did not place the floor lamp and is excluded.

R1236 uses the existing uncurved X and Z samples from the model callback, at hundredth-unit precision. For a panel the height comes from its mounting plane. A table keeps the 24-unit lift above the attached actor. No extra per-frame search, object pool or second light is needed. Both kinds of support completed the 32-unit push and returned the upper item. The single village light is still an approximation when several lamps are in view.

R1237–40 repeated the handoff with all 16 supported wall lights and a green floor lamp. Both switch directions, pickup and motion passed. The maximum difference between the light and moving pivot along Z was 0.00970 units. R1241 placed the tabletop test lamp on the ground when the table footprint near the door was unavailable. R1242 moved the supports clear, but the second floor position was unavailable. R1245 used (2096, 2256) for each support and (2192, 2192) for the floor lamp. With 2A0A, 2FCB, 2AFC and the tabletop control 2C7E, enter the house with both on and enter again with the upper lamp off. The green lamp remained the source until the upper lamp switched back on. All four pairs passed two house exits, a push and pickup.

Use `--lighting` with the cold-start directories to include the house checks. R1236–40 log 16 words per update. They are the upper item, update number, pocket 12, two actor states, actor matrix XYZ, light XYZ and strength, model pivot XYZ and player clip. R1245 replaces the actor matrix with completed house visits and two actor readiness fields.

## Wall appliance power after a cold start

R2103–05 extend the [floor pose checks](recovery.md#cold-starts-for-floor-appliances-and-opening-poses) to 2CD6 on the wide glass partition (2F3C). The diagnostic build enabled the optional mount path in isolated EUR Welcome amiibo 1.5 Azahar copies. R2102 captured the room but its address filter excluded the plugin's actor pool in town. Discard those outdoor samples and use the repeated run with the plugin's tracked actors.

Run `python tools/check_wall_appliance.py local` with private Pa traces, waseed folders and post-save snapshots. Begin with empty generation 39 and 40 layouts and empty pockets. Record 4,000 rows of 32 little-endian words. The first eight follow the [adjacent-table trace](recovery.md#adjacent-tables-and-interrupted-saves). Then record pocket 12, Display result, panel and appliance pointers, pose at 834 hex, phase and parent, six diagnostic sound fields (live handles in words 17–18), appliance and panel pocket counts, and saved pose. Remaining words are padding.

- R2103 A uses the indoor wall baseline. Clear the dresser at 16, Display the appliance at 260 and face north at X 240 Z 239. Tap A at 560 and 760 for four updates each and press Y at 960. Leave without saving.
- R2103 B/C/D use X 1296 Z 1007 facing north. Display the support and mount from pocket 12 at 0 and 260. B leaves the appliance untouched. C taps once at 560. D taps at 560 and 760. Save and Quit with Start at 1260 and confirmations at 1368 and 1468.
- R2104 starts from those three saves. Tap once at 560 and save again. R2105 starts from the second saves. Pick up the appliance at 960 and the support at 1080. Save the empty layout.

The six outdoor taps matched the indoor timing. Clip 168 began at +2, the state and switch cue changed at +10 and the resting pose arrived at +91. Cue 010008BD stopped the loop and 010008BC started it. Handle 010008BE changed on the following update. Across six cold loads the mounted item returned with the expected pose and loop status. Clip 169 returned the item at +4. Each final save had the appliance in pocket 12 and the partition in pocket 0. All nine outdoor saves passed the layout, recovery and inventory checks. This verifies sound handles, not audible mixing or physical speaker output.

## Mixed wall and floor lights after restart

Run `python tools/check_wall_lights.py local` on private EUR Welcome amiibo 1.5 Azahar captures. R2111–13 use eight separate towns cloned from the same save (beamA/B/C/D/U/V/Y/Z). Seed two simple panels at X 40 and 44, Z 29, with a green lamp between them. Each pair from LIGHTS starts mounted with opposing rotations. Alternate the initial power across the three devices. Start each subsequent run from the preceding Save and Quit.

- R2111 and R2112 each switch both wall devices and then the floor lamp at samples 310, 510 and 710. Across 48 switches the wall devices used clip 168 and changed at +10. The floor lamp used 159 and changed at +5. The nearest enabled source followed the previous player position at height 148 for mounts and 136 for the floor. When all three were off, strength fell to zero over ten updates and rose over ten when switched back on.
- R2113 picks up both mounts, the lamp and both panels in that order, starting at 310 with 200 updates between inputs. Fifteen mounts used clip 169 and transferred at +4. Item 2FCB used 170 and transferred at +1. Floor items used 37 and transferred at +1. All 40 items returned to their original slots. All 24 saves passed resident, inventory, layout, previous generation and recovery journal checks.

Each Pa trace contains 4,000 rows of 64 little-endian words. Words 0–7 record lab, tick, room, gameplay sample, input, clip, player action and generation. Five nine-word groups hold item, pose, flag, saved power, pending restore count, pivot XYZ in hundredths and native parent index. Words 53–62 hold light enable, strength, XYZ, player XZ, light pointer, pocket mask and yaw.

These are outdoor state checks with pre-mounted furniture. Compare rendered light spill separately. They do not test fresh placement or physical hardware.

R2129–31 repeated this sequence after the [startup switch fix](recovery.md#saved-switch-flags-on-the-first-update). The same checker now reads both sets. In R2111–13, 36 saved-off devices across the mixed groups reported an on flag for the first sample. In R2129–31, all 72 device starts matched their saved flags, including the floor lamp. All 48 switches, 40 pickups and 24 saves still passed. The checks read actor flags and point-light parameters. Physical lighting and audible playback remain separate checks.
