# Progress and acceptance criteria

Scope agreed 15 December 2026. Target the latest official updates on original and Welcome amiibo titles in Europe, North America, Japan and Korea. Pre-update executables are out of scope. Verify the actual version and executable for each title. [Title IDs and VapeCord considerations](vapecord.md)

| Target | Azahar | Physical 3DS |
|---|---|---|
| EUR Welcome amiibo 1.5 | 17 mixed pieces and a separate 24-piece cluster restored, both save paths, multi-cell movement, wardrobe transfers, seats, beds, scheduled TV picture, fan state and native stereo and instrument handles tested. Native motion clips, lamp illumination on the player and stereo selection tested. Green lamp shade compared with indoor reference. Music identified in Azahar output for all 26 music players | Pending |
| EUR original 1.5 | Provisional map, actual update needed | Player confirmed startup after [both profile corrections](hardware.md). Gameplay and load tests pending. |
| USA, JPN, KOR, both editions | Pending executable comparisons | Pending |

See the [optimisation plan and measurements](optimisation.md) for memory, frame time and active furniture limits.

## How close is outdoor furniture to indoor behavior?

On EUR Welcome amiibo 1.5 in Azahar, we have indoor comparisons for Display and pickup on [1,654 floor models](floor-sweep.md#complete-floor-display-and-pickup-comparison) and reach and pickup on [119 wall models](wall.md#indoor-interaction-baseline). New wall placement requires the optional setting. [442 tabletop items](tabletop-audit.md) passed growth and pickup on a ranch table. They overlap the floor catalogue. The tests span multiple builds.

These counts describe the actions tested. The floor sweep found the player returned to idle two or three updates later outdoors, also seen when closing ordinary pockets. Check [the behavior checklist](parity.md) for separate requirements such as precise contact during movement, audio mixing and light spill, combined supports, customizations, service dialogue and persistent rewards. Keep physical tests and other executable profiles separate from the European emulator results.

## Release readiness

A release remains blocked while any required edition lacks a verified executable profile, a supported item can lose data, or hardware and interaction checks remain open. Keep private dumps, saves, recordings and diagnostic builds out of Git. Keep multiplayer off and test both with and without the optional VapeCord Move Furniture feature.

| Work | Evidence needed before promotion |
|---|---|
| Interaction parity | Per-model Display, pickup and state comparisons. Check manual entry and return on a system with the reader installed and compare randomized wishes and tips by response. Follow through on differences in [storage and services](variants.md), audio, movement, seating, tabletop use and rewards. |
| Save safety | Both save paths, rollback, changed and full pockets, multiple residents, streaming, room transitions and cold reloads on each supported profile. |
| Performance | Repeat the same dense routes before and after changes. Compare delivered frames, allocation failures, peak usage and recovery. Preserve model detail and effects. |
| Compatibility | Validate the eight current title revisions, localized interfaces and coexistence with VapeCord. Reject mismatched builds before patching. |
| Hardware | Record physical Old and New 3DS results separately. Emulation cannot demonstrate hardware headroom. |
| Packaging | Rebuild from a clean checkout, verify plugin paths, hashes, defaults, rollback instructions and third-party distribution terms. Publishing requires separate approval. |

The [clean build and installer checks](hardware.md#reproducing-the-installer-tests) cover two plugin binaries and four disposable SD scenarios. Physical installation and distribution review remain open.

## Floor catalogue

- [x] Compare [556 floor models](floor-sweep.md) and correct false A presses on 12 decorations.
- [x] Prevent [digging through passive decorations](floor-sweep.md#equipped-tools) and measure sound endings for 2D7C, 2D7D and 2E7B over 480 activations.
- [x] Compare [167 additional seats and 62 beds](floor-sweep.md#sitting-and-lying-down) against the house. Restore model-specific bed sounds.
- [x] Check [Display, actor phases, growth and pickup cues and inventory transfer](floor-sweep.md#complete-floor-display-and-pickup-comparison) on all 1,654 floor models. Compare pocket close timing.
- [x] Check [digging beside furniture and across corners](field-actions.md#digging-near-a-live-display). Protect the resolved shovel target on one-, two- and four-cell pieces.
- [x] Compare [rolls on all 25 double beds and blocked exits on all 65 beds](floor-sweep.md#rolling-and-leaving-the-bed).
- [x] Check [blocked exits on all four bed approaches](floor-sweep.md#rotated-bed-exits) and the [native village hammock](floor-sweep.md#public-works-hammock) on Azahar.
- [x] Check [bed approaches and occupied exits](floor-sweep.md#villagers-and-bed-exits) with villagers and investigate 2AE7 displacement.
- [x] Test [villagers crossing during bed stand-up and after release](navigation.md#getting-out-of-bed).
- [ ] Repeat the public works hammock on physical hardware.

## Receiver and timepiece tests

- [x] Compare [54 different floor models](receivers.md) after Display, two taps and pickup. Restore the missing clock and metronome banks. Check repeated teardown with 32 placements.
- [x] [Compare recorded ticks, simulated and natural hour changes and TV programmes](receivers.md#recorded-ticks-chimes-and-television-programmes). Check all 28 clock hand models against game time.
- [x] Compare simultaneous clock ticks and TV playback in two schedules.
- [x] Verify [two forecast music changes](receivers.md#extended-forecast-music) per recording on three saved TVs without resetting the presenter cycle.
- [x] Compare [news and weather on all 20 saved floor TVs](receivers.md#news-and-weather-on-saved-floor-tvs), including both widths, channel 13, voice samples and the three backing songs.
- [x] Verify [four scheduled TV changes](receivers.md#scheduled-changes-on-a-saved-desktop-tv) through a saved power state, including an off-centre screen and sound comparison.
- [x] Correct [saved TV volume in town](receivers.md#saved-tv-volume-in-town) on level ground and verify travel programme playback against two off controls.
- [x] Match [TV source distance, gain, pan and volume](receivers.md#the-programme-and-the-switch-have-separate-sound-sources) through the idle camera transition on 20 TVs across two schedules.
- [x] Compare [walking past all 20 TVs](receivers.md#walking-past-a-tv) on programmes 7 and 9, including a depth pass on 7.
- [x] Identify [football in the recorded mix](receivers.md#football-in-the-recorded-mix) on all 20 TVs in Azahar, with talk and power-off controls.
- [x] Resolve [eight inconclusive football plays](receivers.md#fractional-pitch-in-the-football-recordings) using fractional pitch and recheck all 80 control windows.
- [x] Compare [two uninterrupted turns](receivers.md#two-uninterrupted-turns) on 20 TV models across two routes and measure listener recovery after scripted jumps.
- [x] Check [moving powered TVs](receivers.md#moving-a-powered-tv) through alignment and 200 paired slides. Reproduce blocked moves, check pickup at the actual location and record action 42 during an indoor clip 28 interruption.
- [ ] Check receiver loudness and listener recovery on hardware. Recheck the small distance difference at the start of a push for effects near the attenuation boundary.
- [x] Restore washer and closing sounds within the current device reservation. [Compare 50 appliance and opening models](sound-banks.md) plus all 35 floor instruments. Check sequence release across repeated house returns.
- [x] Restore hand warming and compare [136 switch models](switches.csv). Verify the switch release boundary on the tiki torch and fireplace and check [sound resources on repeated entry](sound-banks.md#switch-effects-and-the-village-sound-budget).
- [x] Compare [84 one-shot models](triggers.csv) with two taps. Restore [2B22 player reaction and approach](engine.md#one-shot-reaction-and-off-centre-reach).
- [x] Measure all four sides and wider offsets for [61 single-cell models](reach.md). Check front-only use, note starts and off-centre pushes, pulls and turns on the movement sample.
- [x] Compare 320 paired distance trials and fix [consecutive bell presses](reach.md#consecutive-bell-presses) at the idle transition.
- [x] Reproduce the [fractional steps](reach.md#fractional-steps) with the native angle conversion and check the result against the local game tables. The strict failure count fell from 60 to 14.
- [x] Compare [96 walking approaches](reach.md#walking-to-the-collision-face) to distinguish ordinary collision from forced overlaps.
- [x] Compare [wide furniture](wide.md) including the bonfire, both ends of four movable models and transient decoration state on 29E5.
- [x] Compare [208 large movements](wide.md#six-and-nine-cell-movements) from both ends of all 26 six- and nine-cell candidates. Identify the house announcement interrupting the test.
- [x] Compare [four successive turns](wide.md#consecutive-turns) from both ends of all large candidates. Restore the six-cell pivot change during a continuous grab.
- [x] Restore [near Y pickup](wide.md#near-pickup-search) on rotated furniture. Compare 40 approaches and competing furniture targets.
- [x] Compare [near and far tabletop pickup](table-pickup.md) in six layouts. Restore clip 167, the first shrink step and the player turn toward the model centre.
- [x] Verify [ground pickup priority and blocked corners](pickup-priority.md) and native full-pocket refusal on the floor and across a table.
- [x] Compare [loaded table turns and pickup after streaming](pickup-priority.md#turning-a-loaded-table) and synchronize the attached actors when the parent settles.
- [x] Verify [two cold starts with 32 pieces](cold-table.md), independent TV slides and turns after rotating the table, and near pickup after reload.
- [x] Compare [near and far pickup sound](table-pickup.md#near-and-far-pickup-sound) with 16 paired-scene pickups and earlier control windows.
- [x] Reproduce the two forced pickup overlaps and [check the same coordinates indoors](wide.md#corner-pickup-controls).
- [x] Allow [walking and pickup during the bell reaction](reach.md#interrupting-the-judges-bell) while preserving the repeat boundary. Verify 96 paired inputs.
- [x] Check [600 angled approaches](reach.md#diagonal-approaches) to the cradle and judge's bell across four faces. Restore the final turning step.
- [x] Check [96 loaded furniture approaches](reach.md#finishing-the-lateral-step) from centre and 6, 10 and 14 units to either side. Correct the short drawer rebound and the stereo turn.
- [x] Explain [14 strict differences](reach-distance.csv) with [contact controls and coordinate replays](reach.md#replaying-the-14-distance-differences).
- [x] Match [competing diagonal A targets](reach.md#competing-diagonal-a-targets) for both placement orders and pickup followed by replacement.
- [x] Match [120 pairs after saving and restarting](reach.md#save-quit-and-restart-at-the-same-corner) across three placement sequences.
- [x] Check [all 20 two-cell upper items](rect-turn.md#independent-rotation-through-streaming) through four independent turns, two returns, use and pickup.
- [x] Check [one-cell tabletop turns after streaming](rect-turn.md#one-cell-turns-after-streaming) on eight upper items and fix [motor power on return](rect-turn.md#motor-power-on-return) across 14 floor models.
- [x] Verify [four native saves per motor](rect-turn.md#motor-power-across-cold-saves) for 2C2A, 2C3F, 309C and 2B3C on the floor in Azahar.
- [x] Verify [rotated tabletop motors](rect-turn.md#rotated-motors-on-a-table) through cold saves, front and side taps and independent pickup.
- [ ] Repeat floor and tabletop motor power, heading and pickup checks on physical hardware.
- [x] Check [competing targets across block boundaries](reach.md#competing-targets-across-block-boundaries) after unloading and after Save and Quit.
- [x] Compare [switch activation after displacement during a reach](reach.md#contact-changes-during-a-reach) on the bell and cradle.
- [x] Compare [576 displaced approaches on four more switches](reach.md#displaced-reaches-on-four-more-switches), including a full replay of one interrupted sequence. Check furniture input against controlled villager dialogue.
- [ ] Identify the spontaneous movement in R1773 or the R2000 interruption if either recurs with input and position tracing active.
- [x] Identify the twelve recovered switch effects, 2D66 and 2FF5 in [output captures](sound-banks.md#switch-recordings-and-startup-power).
- [x] Check [in-game photographs with both player animation banks](engine.md#in-game-lr-photographs-and-player-animation-banks) and 32 occupied slots over 12 room returns on Azahar.
- [ ] Check physical camera timing, stereoscopic captures and the photo booth.
- [x] Compare [all 26 player sound types, 11 record loops, cake and fluorescent light cues](stereo-mix.md#model-specific-music-and-record-noise). Verify sample dependencies, stage disposal and 32 ready actors over six returns on each profile.
- [x] Verify [short effect levels](stereo-mix.md#short-switch-levels-after-idle) on two lights and two cakes, including all four large cake off variants.
- [x] Compare [overhead motion on four music players](stereo-mix.md#looking-for-floating-notes) during direct playback and stop.
- [x] Compare [normal selector playback on all 26 floor players](selector.md#normal-playback-on-26-floor-players) and check the overhead area in 52 recordings.
- [x] Match [X and touchscreen Stop](selector.md#x-and-touchscreen-stop) on two paired players per input in EUR WA Azahar.
- [x] Compare [eight music list buttons and four touch actions](selector.md#song-list-controls) on EUR WA Azahar. Remove outdoor-only shortcuts and verify scrolling preserves playback.
- [x] Match [held navigation](selector.md#direction-changes-and-held-input), direct reversals, offscreen selections and B during navigation in twelve paired EUR WA Azahar routes.
- [x] Verify [both channels in 36 rapid-switch song excerpts](selector.md#audible-track-changes) from twelve paired Azahar routes.
- [x] Restore [selector cues and compare 70 isolated attacks](selector.md#selector-sound-effects) in eight paired EUR WA Azahar routes. Correct menu pan and tutorial onset.
- [x] Identify [76 selector attacks in full mixes](selector.md#full-mix-and-registration-checks) and compare full pockets, duplicate and successful registration and initial D-pad selection in paired Azahar sessions.
- [x] Separate [all eleven overlapping selector bursts](selector.md#selector-drawing-and-overlapping-sounds) and reduce repeated drawing during removal and list navigation.
- [ ] Check [selector sound effects](selector.md#selector-sound-effects) on console speakers and headphones. Compare full mixes and long tails separately from attacks. Measure the remaining selector spacing differences (up to 39.11 ms in the revised Azahar captures).
- [x] Compare [rapid song replacements](selector.md#rapid-song-replacement) at twelve gaps across fade, cancellation, load and playback in EUR WA Azahar.
- [ ] Match the upper-screen selector presentation safely. Review close-up moving parts and check the additional CPU buffer and switch playback on hardware.

## Capacity and performance

- [x] Reproduce the Alpine Dresser warning with the town graphics overrides. Compare the stage, model and audio budgets with the same profile.
- [x] Share unused model space, retain separate graphics allocations and check ownership at teardown. Check lookup after slot reuse and crowded placement across separated groups.
- [x] Test 7, 8, 10 and 12 slots in isolation. Compare mixed and heavy furniture, pressure refusals, streaming and repeated room transitions. See the [measurement log](optimisation.md).
- [x] Save and continue, switch a lamp, save and quit and cold boot with 19 records. Verify twelve nearby actors and all dresser reservations.
- [x] Move CPU work blocks out of the stage allocation, index active records and test 16, 20 and 24 slots. Recheck middle dresser replacement, refusal and distance restoration.
- [x] Save 24 nearby pieces, change lamp power, save again and verify all records on a cold start. Shorten the wait between successful streaming operations and retest both clusters.
- [x] Profile duplicate buffers, reduce unused graphics reservations, test fragmentation, pressure and recovery, and probe 32 slots in isolation. [Graphics results](graphics.md) include the decision to keep mutable resources separate.
- [ ] Verify physical frame delivery, GPU memory, audio output and longer sessions on a verified hardware profile. Confirm visual and saved outcomes for additional custom models and overlapping services.

## CPU and frame pacing

- [x] Buffer callback timings on a fixed route without synchronous diagnostic writes during the sample. Record [before and after windows](optimisation.md#route-results).
- [x] Compare every reused curve frame against a fresh game calculation. Test camera changes, row collisions, motion and invalid coordinates. Keep all native model updates.
- [x] Reduce repeated region lookup, lighting and admission work. Compare streaming masks against a full scan. Confirm identical restoration milestones with 0, 8 and 24 actors.
- [ ] Repeat on physical hardware at the current limits. Measure actual presentation and test extended dense routes before changing defaults.

## Memory and fragmentation

- [x] Check duplicate resource ownership. Preserve separate actor, graphics and audio lifetimes. Compare native first fit and smallest fit after mixed replacements.
- [x] [Separate CPU bookkeeping from graphics storage](graphics.md#memory-and-fragmentation-follow-up). Scale the descriptor budget with the active ceiling and retain the original model admission and stage guards.
- [x] Check the [fallback boundary and both hardware configurations in Azahar](graphics.md#azahar-verification). Verify room returns, pickup, replacement, backing reservations and complete unload.
- [ ] Measure sustained physical 3DS headroom and additional customised items before raising any active ceiling.

## Active density trials

- [x] Audit every mask through slot 31. Compile host tests for both work pool sizes and exercise the top bit, legacy layout reading and borrowed heap teardown.
- [x] Keep the 32-slot benchmark separate from the normal build and hardware packages. Preserve the stage and offline parent budgets.
- [x] Compare [16, 20, 24 and 32 live actors](density.md). Check a middle withdrawal and replacement, an over-cap request and repeated streaming. Record update intervals and memory recovery.
- [x] Repeat with mixed furniture, a high-slot replacement and a building transition. Keep physical 3DS verification separate.

## Extended stability on Azahar

- [x] Reproduce and address delayed restores on temporarily occupied tiles. Run the [door and distance checks](endurance.md) with an injected delay on alternating entries.
- [x] Add a read-only trace audit covering missing samples, clock wrap, backing, movement, power and heap recovery.
- [x] Complete 200 interaction rounds, 250 house returns, 250 distance returns and six save/reload cycles. [Measured results](endurance.csv) exclude the interrupted pilot and pre-fix runs.

## Physical 32-piece candidate

- [x] Build [Hardware32](hardware32.md) separately with full descriptor capacity and intact stage, model and graphics checks. Test both sides of the split threshold.
- [x] Repeat the full cluster, last-slot replacement, lamp switches and building returns across ten cycles.
- [x] Exercise heavier actors, capacity refusal and subsequent restoration. Verify both package variants.
- [ ] Measure physical Old and New 3DS responsiveness and audio, both save paths and longer sessions before promoting the limits.

## Model fragmentation

- [x] Compare native first fit and smallest fit under identical fan withdrawals. Separate contiguous capacity from total free space.
- [x] Repeat the pressure route across room changes with multiple item mixes. Verify dresser backing, high slots, lamp switches and heap recovery.
- [x] Reproduce sequential withdrawals, compare initial load order and verify 32 ready actors in place with [three replacement mixes](hardware32.md#loading-order).
- [x] Validate the guarded allocator choice and rebuild both hardware test packages.

## Heavy furniture capacity

- [x] Measure the loaded furniture sound extension and town heaps. Retain the sound allocation and both TV banks.
- [x] Trial a larger model pool only when the first request finds a completely empty pool and sufficient spare town structure memory.
- [x] Verify heap ownership, fallback, [heavy clusters](heavy.md), room transitions and repeated unloads on Azahar. Record actual limits and package the hardware test.
- [x] Test [three developed layouts](developed.md) with custom building models, both save options and cold reloads. Reserve space for the observed native town actor.
- [x] Verify [optional Hardware32 model memory](panel-density.md#hardware32-with-regular-graphics-sizes) on Azahar without increasing graphics heaps. Validate all bank owners before allocation, compare flag off and on, test failed method checks, low caps, streaming, 12 house returns and four cold saves.
- [x] Test [extra model memory and custom buildings](developed.md#extra-model-pool-with-custom-buildings) across three layouts and both emulated console types. Check 18 house returns, six cold saves, 24 distance returns and the remaining stage margin.
- [x] [Balance model and graphics space](panel-density.md#balancing-stage-and-graphics-memory) after mixed lamps ran out of graphics space. Verify 192 replacements and four saved layouts at cap 32 on Azahar.
- [x] Check [temporary panel obstruction](panel-density.md#temporary-panel-obstruction) with 32 forced waits and 32 free approaches on Azahar. All recovered without a room change.
- [x] [Check natural villager waits](panel-density.md#villager-scans-during-restoration) and skip duplicate scans on supported items. One sustained obstruction reproduced the missing pair, which recovered on return.
- [x] [Save with a blocked panel and lamp](panel-density.md#saving-with-an-occupied-panel-tile) after a separate lamp pickup. Check four unsaved controls, four Save and Quit snapshots, cold starts and distance returns.
- [x] Check [Save and Continue with a controlled villager obstruction](panel-density.md#save-and-continue-with-a-villager-on-the-panel-tile) on Azahar. Verify the hidden pair after the villager moves and after restarting.
- [x] Repeat [eight instrumented panel cold starts and 40 distance returns](panel-density.md#per-piece-cold-starts-after-the-selector-audio-changes) with the revised audio banks and 318 building files per profile.
- [ ] Trace any clear-tile recurrence of the [intermittent missing panel and lamp](panel-density.md#intermittent-incomplete-opening) at initial load. All 18 house exits and six subsequent cold starts loaded all 32.
- [ ] Confirm the optional model bitmap method and stage headroom on physical European cartridges, both device types and custom building layouts. Keep this option off by default.
- [ ] Check physical timing, unrelated towns, other model sets and live building changes before changing standard limits.

## Phase 2 • streaming and storage

- [x] Separate 180 saved records from 24 active actors. Read revisions 1–4 and check version 5 after each write.
- [x] Prioritise the player and camera, preload along movement, protect active interactions and keep tables together.
- [x] [Restore during the door fade](streaming.md#furniture-during-the-door-fade) and compare cold entries and house exits on Azahar.
- [x] Cache nearby candidates and audit remote dresser ownership in slices.
- [x] Test cold starts, both save paths, repeated building visits, high record indices, pressure and walking in isolated Azahar copies. See [test results](streaming.md).

## Seamless restoration

- [x] Restore saved lighting, power and tabletop links during the door fade. Retain the normal interaction and pocket throw checks.
- [x] Verify [mixed layouts, repeated transitions and cold saves](restoration.md) on Azahar, including a two-cell tabletop TV, active stereo, dark lamps and appliances.
- [ ] Compare the opening circle and lighting on physical hardware and check additional model sets.

## Phase 3 • hardware trials

- [x] Build and package separate combined plugins for both European title folders, with an optional benchmark. Verify install and rollback in temporary SD folders.
- [x] Test the provisional original-edition translation against synthetic fixtures, including ambiguous and mismatched addresses. Verify the pinned Welcome amiibo executable.
- [x] Boot the console build in Old and New 3DS emulation. Exercise both initial limits and two overrides in isolated EUR Welcome amiibo profiles.
- [x] Confirm that the combined hardware plugin passes startup on the European original cartridge after the two mapping fixes (player report).
- [ ] Capture the passing hardware log and build hash. Confirm the CRO import, room returns, interactions, save and cold reload on the original cartridge.
- [ ] Measure actual Old and New 3DS frame delivery, memory, audio and sustained play to set device limits. Follow the [hardware tests](hardware.md).

The first player report on 3DS was positive overall. Later logs identified a New 3DS with the original European title. The player confirmed the corrected build works. The exact installed revision and sustained performance remain unconfirmed. Two issues also affect emulator play.

## Villager movement and furniture sounds

- [x] [Route ordinary walks around furniture](engine.md#villager-navigation). Compare the same blocked path with steering disabled and enabled. Verify blocked destinations, clear lanes, large pieces and streaming on Azahar. Host tests cover footprint changes and rotation.
- [x] [Dense navigation on Azahar](navigation.md). Test push, pull, both turns, pickup, walking through the reopened tile, nearby villagers and a long wall with 32 active actors. Cover a 32-cell wall and a winding route separately on the host.
- [ ] Repeat [villager walks](test.md#villagers-and-furniture) during live pickup and movement on console. Check spontaneous schedules, special events and performance at the active limit.
- [x] Check [lawn mower and wheeled furniture](engine.md#r171016--wheeled-furniture) motor, wheel direction, side slides and turns in paired EUR WA Azahar trials. Include the [sticker tape liner](engine.md#r171719--sticker-tape-liner) and its forward-only cue.
- [x] Check [special movement sounds](engine.md#r172022--special-movement-sounds) on 44 floor models, covering 88 pushes and pulls, grip clips, travel and pickup.
- [x] Compare [release through pickup and simultaneous sound cues](engine.md#release-pickup-and-sound-duration) in the same 44 pairs. Record movement handle durations separately.
- [x] Verify [80 roller, floating, tape and motor recordings](sound-banks.md#rollers-and-floating-furniture) against indoor references. Cross-check the compiled bank tables against all 575 references in the three shared sequences.
- [x] Compare [84 successful floor turns and four rejected turns](sound-banks.md#quarter-turns) across 39 models. Check rotation sound, player clips and reversing the input order.
- [x] Compare [loaded tables and independent TV turns](sound-banks.md#loaded-tables-and-independent-turns) with the indoor camera facing forward. Identify 64 floor and eight tabletop turns in the outdoor mix.
- [x] Test [an oil lamp at all 20 support heights](sound-banks.md#rotation-across-support-heights) in Azahar. Check 40 loaded and 40 independent turns, distance gain and four grip entries aligned to the start of idle.
- [x] Compare [simultaneous fireplace and toy audio](sound-banks.md#two-sources-during-turns) through 16 turns against isolated recordings.
- [x] Correct [tabletop motor pickup timing](sound-banks.md#tabletop-motor-pickup) and verify continued playback when pockets fill during the reach.
- [x] Compare [three tabletop motors on 20 support heights](sound-banks.md#motors-on-different-supports), storage priority, pocket returns and uninterrupted fireplace audio during upper pickup.
- [x] Check the [pocket closing fade and mixer tail](sound-banks.md#repeated-motor-timing) against elapsed game time, repeated playback and delayed controls.
- [ ] Listen to rotating furniture in the full mix on console speakers.
- [x] Record the 3037 push with elapsed time and check the seven other non-mower [handle differences](special-movement.csv). Restore the [missing large slide bank](sound-banks.md#large-furniture-slides) and compare isolated audio on all 13 affected models and a cabinet control.
- [x] Test [large slides under memory pressure](sound-banks.md#slide-recovery-under-memory-pressure) with all seven instrument loads. Recover audio when memory returns during a grip. Verify 32 isolated sounds and 32 in the full mix over 24 house returns on EUR WA Azahar.
- [ ] Listen for large slides on hardware with music playing. Check delayed loads on a physical SD card and moves made under sustained memory pressure.
- [x] Compare [26 outdoor mower recordings](engine.md#r172324--mower-motor-decay) against indoor playback through the late sound windows.
- [x] Reproduce [28-update motor handles with recorded output](engine.md#r172527--elapsed-motor-time) under controlled delays and isolate the background at R1724 D update 1104.
- [x] Recheck the six ambiguous indoor motor tails with [isolated controls](engine.md#r173233--isolated-mower-decay).
- [x] Fix the [listener position during pushes and pulls](engine.md#r174148--listener-motion-while-moving-furniture) and compare all four directions with isolated audio.
- [ ] Check any natural recurrence of the short handle with timestamps and repeat lateral movement under load on hardware.
- [ ] Confirm the motor and reversed wheel motion on the original European cartridge. Check short sound tails on the console speakers.
- [x] Compare grab, release, turn, push, pull and blocked movement with the indoor fan. Use [the native audio events](engine.md#r260-paired-results) for floor and independent tabletop actions. The indoor grab and release had no separate sound request.
- [x] Detect [shrink and pocket rustle in the full mix](sound-banks.md#pickup-in-the-full-mix) and compare against native ground pickup at both approach positions.
- [x] Match the player pocket rustle to the shrink sound on floor and tabletop pickups. Check full pockets in Azahar and cancellation, changed clips and duplicate dispatch in host tests.
- [ ] [Listen on hardware](test.md#handling-sounds) with music playing. Check balance and attenuation. The reference for slides is the ordinary indoor floor.

## Required placement workflow

The mod enables native pocket placement automatically. Open inventory outdoors, choose a piece and select Display to place it in front of the player. Keep ordinary drops separate. A VapeCord menu, hotkey or item spawner must never be required to place furniture. The next test must begin in pockets.

## From preview to normal placement

The R6 TV appeared instantly, stayed in pockets and could not be picked up or turned. Every subsequent Display stopped, even for another item. The one-request flag caused that lockout independently of inventory handling.

| Order | Work | Acceptance check |
|---|---|---|
| 1 | Native placement animation, facing and two simultaneous previews | Compare the throw, landing, growth, sound and player movement with indoor Display. Face north, east, south and west. Verify that the first candidate is the adjacent tile in front. Place the TV and chair on distinct tiles without restarting. Both stay visible. |
| 2 | Pickup and reuse | Use the ordinary pickup button near a preview. Remove its model, shadow and collision together. Reuse the freed slot immediately. Never give a second copy of a borrowed item. |
| 3 | Inventory transfer and recovery | After a confirmed spawn, remove exactly the selected copy and refresh its icon. Preserve customization. Failed placement keeps the original. Pickup returns it exactly once. Full pockets leave the piece outside. Verify save, reload, transitions and interruption recovery before enabling permanent removal. |
| 4 | Interaction | Toggle the TV and lamp, sit and stand from the chair. Check that interaction and pickup target the intended object. |
| 5 | Grab and move | Grab from each side, push or pull one tile and release. Reject blocked moves. Check model, shadow and collision together. |
| 6 | Rotation, later | Match the indoor turn gesture through all four orientations. Check the rotated footprint and access before committing. |
| 7 | More than two objects | Measure heap and frame time before raising the active limit. Verify repeated placement and pickup across a town visit without restarting. |

## Milestones

- [x] Locate manager, allocation path, factory and native slot count in the EUR update by static analysis.
- [x] Test an allocation-free rectangular placement registry on Windows and compile for ARM.
- [x] Build a single VapeCord plugin with a manager inspector and one-shot native chair request.
- [x] Replace the diagnostic menu with an automatic pocket Display action. Host tests cover action mapping and direction. The tester confirmed Display appeared and could be selected.
- [x] Trace the empty pool to missing village setup. Add the campground furniture module and process to the experimental village load path. Verify the command sequence on the host.
- [x] Reconstruct the TV crash and reject the unlinked furniture reference. Add a bounded stage heap experiment for the module file.
- [x] Confirm that the stage buffer did not resolve the TV import. Restore native file allocation and test the fixed total memory budget on the host.
- [x] Confirm native village module loading and TV actor creation. The tester reported collision and shadow with no visible model.
- [x] Trace the missing TV to flat model coordinates in a curved village scene. Apply the native camera-relative transform only to the tracked model.
- [x] Confirm the desktop TV casing and stand render outside and remain visible after player movement in Azahar 2127.1.
- [x] Verify the throw height correction, two visible models, north and east placement and refusal at 2/2 without enlarging the pool.
- [x] Remove the desktop TV using Y. Reuse the same tile and actor block for the pine chair.
- [x] R16 only. Move the exact item into a free dresser slot during temporary placement. Confirm the pocket empties, Y restores the TV, another Display works and house entry returns it to pockets.
- [x] Verify south and west placement, three simultaneous pieces, refusal at capacity and reuse of the third slot. Test fan stop and restart and log TV and lamp state changes.
- [x] Play a scheduled desktop TV broadcast outdoors, toggle off, enter and leave the house, verify heap recovery and pick up a playing TV.
- [x] Watch the outdoor TV change programs without another tap at 00:57 on Friday.
- [x] Compare two desktop TV pictures, separate switch states through a house visit and pickup while the other screen stays on.
- [x] Compare [22 receiver switch sequences](receivers.md#results) and confirm [recorded TV sound](receivers.md#saved-tv-volume-in-town) on the desktop TV.
- [ ] Compare lighting on nearby scenery against indoor captures and extend recorded programme comparisons to the remaining receivers.
- [x] Sit on the pine chair from the front with A and by walking. Stand, pick up, check the pocket name and verify Put on Ground still drops a leaf.
- [x] Turn the pine chair through four orientations, sit, stand, push one tile at a time and verify refusal at a cliff. Recover the chair with Y from the new location.
- [x] Push and pull a desktop TV back to its original position, switch again and pick it up.
- [x] Compare TV taps, left and right turns, both travel phases and pickup against indoor clips. Remove the idle gap between the initial reach and sustained hold.
- [x] Replay the 37 switch and trigger groups in [the animation pass](motion.csv). Compare the first reach frame and return to idle.
- [x] Check the native shrink on a floor TV and two tabletop TVs. Reuse the same table and verify that a second pickup removes only the upper item.
- [x] Reproduce and fix double player displacement. Compare map and model positions at the final step across four headings and test stationary tabletop slides.
- [x] [Measure hand and foot spacing](movement.csv) throughout two desktop TV turns, a push and a pull. Reverse the reach during recovery and use the indoor movement blend durations.
- [x] Compare the exotic table at both pivots, including a blocked turn, an off-centre push and pull, and streaming after a far-end turn.
- [x] Test blocked moves on a giant teddy bear and exotic bed. Retain the grip on refusal and check the held-direction retry rule.
- [x] Verify the second sandbox pivot, reverse turn after streaming and a pull from an adjacent cell.
- [x] Reproduce early walking on a restored table and verify five held grabs at different restore timings.
- [x] Save and quit after turning a powered two-cell TV independently, cold boot and reverse the turn. See [R206](engine.md#powered-tabletop-cold-reload-r206).
- [x] Align independent tabletop rotation with the actor yaw and compare the TV centre at mid-turn.
- [x] Match [all 32 release points](engine.md#releasing-a-during-movement) for pushes, pulls and both turn directions on the bell and washer.
- [x] Match [blocked push and pull timing](engine.md#bracing-against-an-obstruction) over short and held inputs.
- [x] Match [step and grip frames](engine.md#grip-cycle-and-foot-timing) across 28 tool sequences and compare [rectangular turns](wide.md#continuous-turn-joint-checks) from both ends.
- [ ] Compare exact hand and foot contact across the remaining approaches and large footprints. Check additional tabletop footprints and input during cold restoration. Check interrupted pulls, NPC access, doorways, room transitions and sustained moves on hardware.
- [x] Record outdoor tap clips for [all 97 groups](animation-audit.csv), using new house measurements for 82 and earlier service references for 15. Check seven dresser cycles with empty hands.
- [x] Match the five seat A taps, verify walking entry on the space captain’s seat and match the desktop TV floor shrink on updates 1–7.
- [x] [Measure walk-up controls](seat-approaches.csv) on the exotic bench, captain’s seat, green chair, box corner sofa and cushion. Match bench offset and entry timing to the house.
- [x] Compare the captain’s seat with a successful indoor side entry and exit. Repeat outdoors after a quarter turn.
- [x] Compare the lab chair and both massage seats against the indoor entry and exit clips. See the [measurements](engine.md#special-seating-comparison).
- [x] Isolate the captain’s seat entry difference with matched approach timing. Compare massage recliner sound starts during early exit and a full cycle. See [seat sound timing](engine.md#seat-sound-timing).
- [x] Compare lab and massage chair cue timing, early and full recliner cycles and six successive captain’s seat loop triggers.
- [x] Compare seated motion, controller phase and handle lifetimes on the emulated clock across five matched approaches. See [buffered seat results](engine.md#buffered-seat-comparison).
- [x] Compare [the captain’s seat panel](engine.md#captains-seat-panel) in both scenes. Track [overlapping sounds](engine.md#overlapping-seat-sounds) for the recliner ending and captain’s seat loop.
- [ ] Verify the output mix and spatial audio with a separate recording. Repeat blocked exits and test the remaining models with the new timing. Compare particles, placement timing and nonstandard pickup heights.
- [x] Enter and leave the house, verify TV resource recovery and test indoor paper tiger Display in the copied town.
- [x] Check [VapeCord Move Furniture](vapecord.md#optional-move-furniture-on-azahar) against the original 49 outdoor hooks. Test live toggles, loading, movement, pickup, Display, a cushion, a lamp, normal drops and indoor placement on Azahar.
- [x] R16 only. Save and continue, then display again, save and quit and reload a disposable town. Verify desktop TV recovery and compare all four player inventories.
- [ ] **Current gate** — [Test on Azahar](test.md). Check indoor animation timing and compare power effects outdoors. Test side entry, repeated room changes, optional VapeCord conflicts and physical save recovery. Full pockets and interrupted writes passed on Azahar.
- [x] Verify the green lamp and the two-tile exotic table. Test table rotation, push, pull, doorway refusal and return from the house.
- [ ] Measure model banks, heap, and frame time in a fixed camera path with no furniture, one object, mixed objects and repeated unloads.
- [x] Verify full pockets and fallback pickup with an occupied original slot in Azahar. Check three-piece room exit across all 65,536 pocket occupancy patterns on the host.
- [x] Verify full dresser refusal and two simultaneous returns on room exit in Azahar.
- [x] Trigger two paper tiger animations on the same actor, confirm both resets and recover the piece with Y.
- [x] Classify all 1,773 IDs in the local furniture range by placement eligibility. Track observed items separately in the [catalog checklist](test.md#catalog-checklist).
- [x] Reject the common bed before spawning. Test front sitting, standing and pickup with green and ranch chairs.
- [x] Match all 20 footprint layouts and centers to the EUR tables on the host. Test blocked second tiles, turns into the player and rejected moves without changing the old reservation.
- [x] Enable the common bed as a two-cell trial. Verify the pivot, lie down, get up, pick up from either half and reject overlaps in both placement orders.
- [x] Compare ranch bed entry and exit in four orientations, a blocked exit and both exotic bed rolls. See [R218–R223](engine.md#furniture-coverage-r218r223).
- [x] Check giant teddy placement against a tree, a building and a cliff edge.
- [x] Test all four exotic bed headings and blocked exits from each half. Roll back and leave through the clear side.
- [x] Test [all 26 six- and nine-cell models](wide.md#returning-to-large-furniture-after-a-move) across 52 house visits and compare indoor walls with outdoor obstructions.
- [x] Guard the chair idle animation channels. Repeat the lab chair placement that crashed and verify seating, standing and pickup on the lab and massage chairs.
- [x] Test the massage recliner and both side approaches on a green chair. Verify rear rejection, stand and pickup. R49 temporarily denied A on the captain's seat.
- [x] Reproduce the space captain's seat lockup and confirm the regular front exit returns control.
- [x] Test both open faces and both backrests on the box corner sofa. Verify centering and the forward exit.
- [x] Compare the seat lookup against registered outdoor footprints. Verify a clear sideways exit, a blocked direction beside the zodiac rat and forward escape. Retest the captain’s seat while another piece occupies the first slot.
- [x] Compare rendered massage motion and the rotated recliner footrest in the house and town. See [R216](engine.md#r216-verification).
- [x] Verify [all four recliner headings](engine.md#r217-rotated-recliner), forward exits and pickup after the fourth turn.
- [x] Repeat [occupied seat and blocked exit comparisons](floor-sweep.md#occupied-seats-and-blocked-exits) and verify clear retries after a villager moves away.
- [x] Check [villagers walking across the landing during stand-up](navigation.md#walking-across-a-seat-exit) and release after last pickup.
- [x] [Protect occupied stools during turns](navigation.md#turning-between-adjacent-seats). Check adjacent seating in both orders with a villager on the landing, refusals, clear retries and pickup.
- [x] Isolate the [R2004 west approach difference](navigation.md#west-approach-and-a-blocked-placement) without the seats. Compare 14 relocated visits and recover a blocked placement by picking up a flower.
- [x] [Test a second resident](recovery.md#switching-residents) on a synthetic two-resident town. Compare eight seat visits, save two seats and verify per-resident isolation and pending recovery across 16 restarts.
- [x] Verify [same-session resident switches](recovery.md#switching-without-restarting-azahar) in four repeated mayor controls, four ordinary round trips and four interrupted writes followed by a mayor save and recovery.
- [x] Fix [missed recovery on immediate resident reload](recovery.md#reopening-the-same-resident-after-a-write-failure). Verify direct recovery, normal publication, an intervening mayor save and a second save after two simulated write failures.
- [x] [Retry a failed journal before switching residents](recovery.md#switching-residents-after-both-writes-fail). Verify refusal on changed player checksums and altered layouts, cold starts, full pockets and recovery of the remaining seat with room in pockets.
- [x] [Save the last pickup](recovery.md#saving-the-last-pickup) and verify empty layouts on cold boot with intact, missing and truncated files or only the journal.
- [x] Distinguish [villager and ground refusals](navigation.md#placement-refusals) during Display. Verify the alternate footprint, failed placement ownership and retry in isolated Azahar profiles.
- [x] Compare [forced villager crossings](navigation.md#forced-crossings-during-stand-up) during stand-up and idle. Check landing release and pickup in both seat orders.
- [ ] Check natural event scripts during stand-up and repeat on naturally created residents and physical hardware. Forced overlap displaced the idle player in Azahar.
- [x] Reject structure-marked ground and reserve player-house approaches. Compare live NPC tile results with the native check.
- [x] Test recovery with a copied placement over a doorway and a simulated temporary obstruction on a nine-cell piece. Verify the other actors load and inventory stays backed. Reuse the same lamp pocket after two refusals.
- [x] Protect [observed entrances](engine.md#r169193--protected-entrances) and verify Re-Tail, town hall, station and home round trips.
- [x] Measure [villager, station, police, café and town hall returns](engine.md#r169598--villagers-and-public-buildings) and verify protected police and café entrances.
- [x] Retest the third row at all three renovated halls and confirm it stays usable at the classic hall (R1700).
- [x] Verify [Katrina and Redd](engine.md#r1701-and-r1705--visiting-merchants) on the current plaza. Recheck [entrance changes](ground-restore.md#changing-entrances) under single pieces and linked tabletops.
- [x] Protect [visiting camper entrances](engine.md#visiting-camper-entrances) at four winter sites and restore furniture when the site becomes vacant.
- [x] Check [summer camper entrances](engine.md#summer-camper-visits-and-tabletop-recovery) with and without nearby furniture and verify linked tables after departure.
- [ ] Validate new construction, campsites and temporary entrances in additional towns and on hardware.
- [x] Check [moving villagers during throws and northward pushes](navigation.md#throw-and-push) and verify passage after moving the player clear.
- [x] R17 persistence on EUR WA Azahar. Check the full item in each reserved slot, restore after a house visit and cold boot and write the layout after both save options. Confirm a pickup removes its record.
- [x] Verify [all 26 large models after pushing and turning](wide.md#large-furniture-across-cold-restarts), including cold restarts, a player occupying the footprint, full pockets, a successful retry and a second cold boot. Verify open and closed 303A separately.
- [x] Verify version 1 layout import, fan off after save and continue, and a moved desktop TV.
- [x] In an isolated town, open and dismiss regular storage with a kiddie wardrobe. Verify input resumes with Y.
- [x] Move a chair into an empty pocket from native storage, swap with an occupied slot and reverse both operations.
- [x] Move and turn a ranch bed, reject a turn into the player and a push into the TV, turn a four-cell bed four times and recover both with Y.
- [x] Withdraw a displayed wardrobe from itself and verify the saved copy, cleared slot and removed actor.
- [x] Compare [wardrobe basket splitting, bundling and overflow](baskets.md#apple-baskets) inside and outside. Check a swap with a playing stereo.
- [x] Verify playback handles on two registered tracks, track change, explicit stop, pickup and restored selection after saving.
- [x] Verify two native conga note starts with the stereo playing. Check that the same registered song resumes after a house visit.
- [x] Register two songs through the native pocket picker. Cancel and test a duplicate, then compare the saved library and pockets.
- [x] Test two robo stereos, a full English playlist, empty last-page rows, source changes, pickup during shuffle, a natural track change after pickup and the last stereo leaving the scene.
- [x] Compare [source position, distance gain and stereo balance](stereo-mix.md) with one and two players. Check withdrawal, transfer and stop.
- [x] Verify [recorded playback for all 26 music players](stereo-mix.md#recorded-music-player-output) against indoor audio and wrong-song controls.
- [x] Reduce [town theme overlap](stereo-mix.md#town-theme-overlap) during nearby playback. Test distance thresholds, stop and a simulated native fade.
- [ ] Check speakers on hardware, elevation, low-volume passages and model-specific sound effects.
- [x] Check [blocked table and stereo restoration](ground-restore.md) after ground pickup and stepping away.
- [x] Prevent [player displacement during restoration](ground-restore.md#player-clearance-on-return) at edges and corners. Verify the first eligible update and two dense routes.
- [x] Restore after [weed pulling, hole filling, design removal and special pickups](field-actions.md). Check full-pocket cancellations and repeat with a free slot.
- [x] Check [full-pocket swaps](baskets.md#full-pockets-on-a-blocked-display) and collect the exchanged TV from a blocked table.
- [x] Check [ground changes without a pickup action](ground-restore.md#changes-without-a-pickup-action), several blocked records and full-pocket cancellation.
- [x] Check [ground edits underneath active furniture](ground-restore.md#ground-items-beneath-a-visible-display), early Y, transient conflicts and restored child links.
- [x] Check [project conflicts and cold recovery](recovery.md#street-lamp-projects-and-stored-furniture) with a street lamp over single items and tables across eight disposable towns.
- [x] Reproduce [live street lamp overlap](ground-restore.md#live-project-anchors) with temporary town records. Protect matched anchors and verify recovery of single pieces and tabletop groups.
- [x] Check a project before furniture admission, mismatched IDs, a stale project after building removal and linked tabletop recovery in R1852–53.
- [x] Handle [locked spots](ground-restore.md#locked-spots) during initial restoration and live play, including brief changes and linked tables.
- [x] Check [Save and Quit with a temporary lock](ground-restore.md#save-and-quit-with-a-temporary-lock) across a cold boot and verify [Disable Item Locks](ground-restore.md#disable-item-locks) in Azahar.
- [x] Fix [stale item lock lookups](ground-restore.md#starting-with-disable-item-locks-enabled) after starting with Disable Item Locks enabled. Compare both initial states and the actual menu callback in Azahar.
- [ ] Repeat the Disable Item Locks menu test on physical hardware.
- [x] Check [wall changes](ground-restore.md#wall-changes-beyond-the-anchor) before and after restoration and the native fountain footprint.
- [x] Restore furniture around [all eight public benches](developed.md#public-benches-and-fountains). Verify 32 displays alongside four public seats on Hardware32 in Azahar.
- [x] Repeat with compact custom buildings and two distance returns. Check block ownership, table links, inventories and logs.
- [x] Compare [32 public bench approaches and exits](developed.md#sitting-on-public-benches) with and without restored displays. Track the one-update metal bench handle difference.
- [x] Check [side approaches, blocked landings and alternate exits](developed.md#public-bench-side-entry-and-blocked-exits) on all eight public bench styles.
- [x] Compare [64 recorded public bench cues](developed.md#public-bench-audio) and correct their level with displays loaded.
- [x] Compare [48 public hammock cues](developed.md#public-hammock-audio) against controls with no displays, including a clear approach after a cushion overlap.
- [x] Compare [16 opposite-side hammock exits and 32 cue pairs](developed.md#crossing-the-hammock-with-outdoor-audio) in the full outdoor mix with dense displays.
- [ ] Repeat bench coexistence, seating, memory and both save paths on hardware.
- [ ] Verify a player-directed project over active and dormant displays, including collision beyond the anchor.
- [x] Transfer playback between different stereo models during [wardrobe withdrawals](wardrobe.md#stereo-transfer-on-removal) and verify the saved source after restarting.
- [x] [Save integrity on Azahar](recovery.md). Verify interrupted and truncated publication, checksum mismatch, recovery after a day change, refused writes, full pockets, changed dresser ownership, finished building footprints, ground conflicts and disabled-mod inventory.
- [ ] Verify physical SD removal and reinstall with the console powered off, and follow a complete public works construction sequence. Keep native backups for console trials.
- [x] Store up to 24 placements in the new file format. Exercise four actual placements across two locations with a three-actor cap.
- [x] Verify three distance round trips, four saved pieces, a six-cell turn through a house visit and a second save after two pickups.
- [x] Raise the emulator trial to six active actors (historical R33). Check the 96,000-byte model bank per actor, back up the town separately and verify six distinct dresser reservations after a cold boot and house visit.
- [x] Simulate every short write to a layout slot. Verify the other generation survives, including when the slots are read in reverse order.
- [x] Check both possible anchor positions for a two-cell piece in each direction on the host. Verify south-facing alternate placement, seating and Save and Continue with six active models in Azahar.
- [ ] Stress audio and model reuse over long sessions. Measure peak memory on hardware, test occupied seats, NPC paths and terrain edits during streaming, and measure VRAM separately before any further increase.
- [ ] Compare the updated original EUR executable, then test on real hardware with conservative limits and recovery backups. Repeat on Old and New 3DS, with and without optional VapeCord features.
- [x] Compare the native eligibility result for all 1,773 IDs with the catalog. Test four orientations of all floor footprints and all 442 tabletop candidates on the host.
- [x] Find the [invisible wall shelf](wall.md) below terrain and test a visible mount on the simple panel from all four directions in isolation.
- [x] Check [119 mounted models](wall.md), both panel sizes, four orientations and four placement, switch, pickup and cold restart sequences in an isolated Azahar build.
- [x] Compare [wall reach and pickup clips](wall.md#indoor-interaction-baseline) for all 119 models. Verify the four dual-use items across restarts, test long grabs and check four refusal cases.
- [x] Verify [rotated restores and streaming](wall.md#rotation-and-streaming) with the four dual-use items. Recover eight interrupted publications and restart again.
- [x] Compare [32 wall cue sequences](wall.md#wall-sounds-and-light-fades), 16 light fades and two repeating effects. Match the high pickup rustle and first visual toggle.
- [x] Check [2F26 endings](wall.md#does-2f26-cut-off-early) in the Azahar mix with eight plays per scene and two no-tap controls.
- [x] Compare [hand positions and yaw](table-pickup.md#turning-before-the-player-model-update) through off-centre approaches, all four panel directions, floor, near and far pickups. Test menu idle timing separately.
- [x] Match [moving light positions](wall.md#moving-lights) through pushes and verify handoff on all 16 wall lights plus eight house exits.
- [x] Test [32 active panels and lights](panel-density.md) through streaming and 12 house exits on Azahar.
- [x] Check [cold saves and distance deferrals](panel-density.md#saves-and-distance-deferrals). Repeat the cushion control over 80 returns with the NPC guard traced.
- [x] Check [192 light replacements](panel-density.md#repeated-pickup) in three orders, save, restart and verify 12 house exits.
- [x] Measure [dense panel navigation](panel-density.md#walking-through-the-panel-rows) with active goals, single requests and both pickup stages on Azahar.
- [x] Observe [ordinary walks and compare the floor index](navigation.md#floor-index-and-ordinary-walking) with the original collision checks.
- [x] Check [additional schedules and walking after conversations](panel-density.md#ordinary-schedules-and-conversations-beside-panels) around 16 lit panels.
- [x] Fix [saved wall mount recovery](wall.md#recovering-saved-wall-items) in standard and Hardware32 configurations on Azahar. Verify eight dense cold saves and both support widths, including all four dual-use models.
- [x] Make new wall placement optional at startup. Verify [eight saves and eight cold pickups](wall.md#startup-flag-and-saved-inventory) after removing the flag, including all four dual-use models. Check both European installers preserve the choice.
- [x] Compare [floor and tabletop controls](wall.md#floor-and-tabletop-controls) with the wall flag off and on for the four dual-use models and a desktop TV. Verify model IDs, pocket timing, pickup and player clips.
- [x] Give specific guidance for wrong panel widths, rear approaches and occupied supports. Verify [12 corrected refusals and 24 retries](wall.md#refused-mounts-and-retries) with both mount heights and original pocket IDs.
- [x] Check [full-pocket recovery](wall.md#full-pockets-after-a-restart) on both mount heights after disabling new placement. Verify the alternate pocket, original IDs, both dresser reservations, Save and Quit and a second cold start for eight items.
- [x] Check [wardrobe withdrawal from mounted displays](wardrobe.md#panels-and-mounted-items) on both panel widths. Repeat with reversed drags, verify original pocket IDs and check eight saves across fresh Azahar starts and distance travel.
- [x] Compare [player contact beside panels](navigation.md#player-contact-beside-panels) on both axes. Include loaded approaches with no ordinary walking callback and exclude discontinuous motion from continuous counts.
- [ ] Verify scripted routes outside the ordinary walking callback and physical memory before enabling wall items by default.
- [ ] Audit every furniture ID against its indoor behavior. Track chairs, beds, audio, clocks, lights, storage, tables and supported objects, wall-mounted pieces and special interactions separately. Verify layered placements. Require per-item evidence before claiming full coverage.
- [ ] Port by matched functions, data and revision guards across all eight titles. Test both environments and document known conflicts for each. Keep multiplayer disabled until synchronization and unmodified clients are addressed.

- [x] Compare green lamp shade on and off, turn both ways, push and pull. Restore the off state on leaving the house and toggle on again.
- [x] Load the extra player animation bank on the copied town and verify release on entry to the house. Exercise the camera while the bank is loaded.
- [x] Open the stereo from the world, select songs by touch and D-pad, cancel registration, register K.K. March, observe a natural shuffle transition, stop and pick up.
- [x] Check all 91 titles, guides and removal prompts in [all five European game languages](selector.md#european-language-checks). Compare playback and last-disc removal on two models.
- [x] Verify [two distant stereo groups, interrupted track changes and house visits during theme fades](selector.md#streaming-and-interrupted-changes). Check playback, shuffle, saved ownership, explicit Stop and the theme volume ramp.
- [x] Compare the [close window and first visible row](selector.md#rapid-track-changes-and-close-timing) on both tested stereo models.
- [x] Compare [127 unobstructed A presses](selector.md#dispatching-a-near-a-villager) with the room action timeline and trace entry to the outdoor handler.
- [x] Reproduce direct standing with native dialogue and verify playback after the path clears on both stereo models.
- [x] Replay [the three contested stereo presses](selector.md#reopening-beside-a-villager) with handler, selector and screen evidence. Check both clear and villager approaches. Suppress stale audio notices over dialogue.
- [ ] Keep R846–848 visible as unexplained historical failures. Capture the input owner on any unforced recurrence. The controlled dialogue trials establish a possible cause only.

## Priority 5 • Furniture interactions and animation parity

- [x] Collect [fresh Display comparisons](display.md) for all 97 groups, including the 15 earlier house service references. Compare actions, player clips, sampled cue changes and menu IDs separately.
- [x] Fix rear and side storage access, release timing and actor cue timing. Retest seven dressers from four sides and repeat large-model approaches away from the door.
- [x] Verify long grabs, both slides and turns, pickup and re-Display with 32 actors and optional Move Furniture toggles.
- [x] Match the theremin state changes on two taps. Compare seven switch models using both live audio handles.
- [x] Align menu onset for four drawer classes, restore launcher travel and compare furniture distance gain and stereo pan. See [R359–372](timing.md).
- [x] Match [384 storage approaches](timing.md#angled-storage-access) including side and rear releases, off-centre door facing and small lateral steps.
- [x] Check [storage taps and equipped hand poses](timing.md#equipped-storage-and-tap-length) at 1–19 updates across seven models. Preserve the standing handoff for the selector.
- [x] Match [drawer settling and cue gain](timing.md#matching-the-drawer-and-its-sound) on all seven dressers, including repeated opens. Track handle release separately.
- [x] Compare [the longest tap](variants.md#longest-storage-tap) with equipped tools on all 107 storage IDs.
- [x] Sweep all 107 dresser IDs and compare the distinct class 26 door lengths. See [variant checks](variants.md).
- [x] Dismiss all eight handheld variants, the Wii U, both banking machines, the manual, the stone, bamboo grass and the phone, then recover each from the ground.
- [x] Compare [short taps, long taps and grabs](variants.md#short-taps-and-holds-on-dialogue-furniture) on 14 service models. Recheck manual cancellation with simulated reader availability and actual fallback.
- [ ] Verify manual reader entry with the system applet present. Check remaining choices, physical audio output and other families separately.

## Automated comparisons

- [x] Freeze the 97 unobserved combinations and collect paired, single-item Azahar samples, including the follow-up inputs for the 38 initial idle checks. See the [comparison report](comparison.md).
- [x] Reproduce the lab bench crash, limit its idle request to bound model channels and retest. Check the three missing one-shot cues after fixing dispatch and reset.
- [x] Retest the six flagged dressers through Display from the front. All six opened storage, closed and returned to pockets in both scenes. See [storage results](comparison.md#storage-through-display).
- [x] Align the 16 differing initial states and compare both switch directions. [All 32 pairs](retest.csv) matched the measured fields.
- [x] Request native drawer motion when storage opens and closes. Verify cue IDs, menu identity and return to closed for all six plus 29E1.
- [x] Compare dresser player actions 149/150 with the standing outdoor action and test side and rear access through Display. See [drawer timings](display.md).
- [x] Record the player clip, cue IDs and instrument onset for the [remaining 54 groups](review.csv). In the five-poll tap trial 46 groups matched the sampled grip and return to idle. Two contact effects had no grip in either scene.
- [x] Retest instrument timing, the urinal flush and the piggy bank with the native counters on disposable profiles.
- [x] Fix low seat height resolution. Verify [seven low seats and four controls](seats.csv) against the room parameters and outdoor actor trials. Check the cushion through Display in the house and town.
- [x] Complete Display, sit, stand and pickup for all eleven seat samples.
- [x] Repeat the dresser control with a fresh indoor placement.
- [x] Confirm cancellation on all eight trash containers in the EUR WA lab. Discard one item with the trash can and two with the trash bin. Check cancellation after confirmation.
- [x] Check two Lovely Phone calls, bamboo grass and the instruction manual outdoors. Confirm dialogue closes and furniture can be picked up.
- [x] Confirm disposal on [all eight trash models](variants.md#disposal), including full pockets, interrupted compaction and pickup.
- [x] Match [bin taps, lid cues and picker timing](variants.md#bin-reach-and-map-timing) on both disposal classes. Test a greyed-out pocket and both full and partial inventories on all eight models.
- [x] Match [release after slides and turns](variants.md#results-and-grab-release) on the two bins and four other models. Check that the map returns.
- [x] Reject a [stale disposal selection](variants.md#changed-pockets-after-confirmation) if an item or its appearance changes between confirmation and removal on each bin.
- [x] Confirm [disposal, cancellation and pickup across cold starts](variants.md#saving-and-reloading-bins) in both disposal classes with 31 other placements.
- [ ] Check other restricted items, different residents and the observed short audio handle differences. Repeat saved disposal on additional models and physical hardware.
- [x] Dismiss both Bellpoint variants and verify the Gossip Stone gives a tip and can be picked up.
- [x] Deposit and withdraw 123 Bells with the town Bellpoint using touch controls. Compare both balances after each transfer and recover the machine.
- [x] Test a one-Bell deposit and withdrawal, cancellation after amount entry and an empty-account withdrawal on the in-store model.
- [x] Verify [Bellpoint deposits and withdrawals after a cold boot](variants.md#bellpoint-save-cycle) with 31 other pieces and pickup on both machines.
- [x] Match [Bellpoint reaches and greeting input](variants.md#bellpoint-dialogue-timing) with both machines.
- [x] Compare the [account limit](variants.md#bellpoint-comparisons-and-limits), a partial deposit, coupon exchange, withdrawal and no-transfer outcomes indoors and outdoors.
- [x] [Save the coupon exchange](variants.md#bellpoint-persistence-after-the-timing-fix), withdraw the proceeds after restarting, pick up the Bellpoint and verify the final wallet, coupons and layout after a cold boot.
- [x] Measure [Bellpoint and handheld output after idle](timing.md#first-sound-after-standing-still), correct attenuation and compare late Bellpoint samples against the room.
- [x] Check [walking, dense restoration and instrument voices](timing.md#restored-actors-and-walking). Correct the stationary audio setup order.
- [x] Restore [music box playback](music-boxes.md), start all 91 sequences and compare pause, resume and natural completion on paired examples.
- [x] Test playing and paused music boxes on the floor and on a table through save, cold boot, pickup and another save in two isolated Azahar towns.
- [x] Match [note clocks, clips and gains](timing.md#repeated-instrument-presses) across 35 instruments and 244 indoor/outdoor pairs including the final retest.
- [x] Match switching between two playing or paused boxes. Test pickup during opening, rapid taps and completion after resume.
- [x] Compare room changes and streaming during active and paused playback.
- [x] Compare stereo coexistence, eight approach directions, walking gain and music box capacity in the 32-piece trial.
- [x] Identify recorded notes for 35 floor instruments, [restore seven missing banks](sound-banks.md#seven-silent-instruments) and check memory through 36 house returns.
- [x] Fix [late instrument requests](sound-banks.md#leaving-while-a-bank-loads) and repeat 24 delayed room exits at 16 and 32 active pieces on EUR WA Azahar.
- [x] Match [rapid floor instrument taps](sound-banks.md#rapid-floor-instrument-taps) across all 35 models in 2,564 paired notes on EUR WA Azahar, including controls and double taps. Verify pickup clip timing.
- [ ] Repeat the seven instruments on physical speakers and compare loudness, overlapping notes and additional pitches.
- [ ] Check further resident and loan states for payments. Neither tested furniture menu offered a payment choice with 98,000 Bells of debt.
- [x] Launch Desert Island Escape and Puzzle League from the house and town. End each game, return to town, decline a second launch and pick up the console.
- [x] Open and cancel all eight handheld models outdoors. Verify the player returns to idle.
- [x] Escape Beginner 1, save and quit, then cold boot the same town. Check the leaderboard and all seven dresser reservations.
- [x] Clear Puzzle League Story stages 1 and 2. Confirm Score Attack and Time Attack appear at the title screen.
- [x] Validate the Puzzle League checkpoint, Score Attack leaderboard and unlocked modes after a full restart.
- [x] Exceed the Beginner 1 target, save with a pending CAT bonus, collect the two coupons after restarting, then save and restart again. Verify the balance and reject a duplicate claim.
- [x] Continue Story through stages 3–5. Check retry and advancement against the existing Easy leaderboard score.
- [x] Verify fruit-panel wall and floor delivery, a full letter inventory, both opened gifts and the saved pocket counts.
- [x] Confirm the Nintendo Story completion letter and attached fruit-panel cushion in a later town save.
- [ ] Isolate each prize trigger from mail delivery timing.
- [x] Confirm Continue opens stage 6 after a cold start with stage 5 complete. Check both Story markers and the Easy entry again after a loss.
- [x] Clear normal Story stages 6 and 7. Check the final checkpoint, all five modes, Easy score and harder replay option after restarting.
- [x] Verify [harder replay checkpoints](engine.md#r1848-story-replay) through Queenie. Resume Kiki with extra panels from the restored outdoor handheld.
- [x] Clear Kiki after restarting. Verify the unchanged replay payload and one pending CAT Machine coupon after Save and quit.
- [x] Collect the replay coupon, verify the saved balance and reject a second claim before and after a cold boot.
- [x] Resume and clear Cyrus after coupon collection. Verify each minigame's CAT Machine bonus source separately.
- [x] Reach [stage five and decline another attempt](engine.md#r1849-stage-five-and-declining-a-retry) against Isabelle. Verify the next bonus, town save and seven placements.
- [ ] Clear Isabelle and Cornimer on the harder replay. Verify the fruit-panel umbrella.
- [x] Verify [Score Attack and dress delivery](engine.md#r1848-score-attack) after a cold restart with seven outdoor placements.
- [ ] Test the remaining islands, island map reward, dialogue branches and handheld variants.
- [x] Compare [selector timing, playback and record loop release](stereo-mix.md#selector-timing-and-stopping-a-song) for 2C46 and 2CFE through both menus.
- [x] Compare [live track changes, replay, last-player pickup sound and handoffs](stereo-mix.md#live-changes-and-pickup) between different source types.
- [x] Match [record ejection](eject.md) with active and stopped music. Check full pockets, cancellation, held confirmation, changed inventory, save and quit, cold boot and registering the disc again.
- [x] Match [registration and autoplay](selector.md) with and without music. Test duplicates, changed pockets, rapid paging, shuffle during removal and two 32-piece cold starts.
- [x] [Save after registering the returned disc](selector.md#save-the-returned-disc-and-restart). Verify the selection on a second restart, then unload and reload all 32 actors.
- [x] Match [first-use guide and input timing](selector.md#first-use-and-early-taps) on two models. Verify the resident flag after saving and restarting with 32 pieces.
- [x] Resolve the [standing pose delay](selector.md#releasing-a-on-music-players) and compare short taps, held presses and release into a grab on 2C46 and 2CFE.
- [x] Compare [all 26 floor music players](selector.md#all-26-music-players-on-the-floor) for one- and 17-update presses, track selection, playback and pickup.
- [x] Compare [near and far interactions on all 13 tabletop players](selector.md#tabletop-music-players). Match repeated selection and pickup with two players in both scenes.
- [x] Measure [indoor stop differences in PCM](stereo-mix.md#record-sound-after-closing-the-selector) and match mechanical loop gain when closing the selector.
- [x] Compare [held touches and canceled drags](selector.md#touch-duration-and-drag-cancellation) for songs, Stop, Play and Back.
- [x] Match [stopped-row taps, Play, Stop and pickup](selector.md#tapping-a-stopped-song) on 26 players, including 44 timing checks on the phonograph.
- [x] Compare [Shuffle eligibility and manual selection](selector.md#shuffle-with-a-small-library) across eight library sizes.
- [x] Check [full-scale samples during repeated starts](stereo-mix.md#repeated-stops-and-full-scale-samples) and compare a sustained lower theme level with ordinary fades.
- [x] Measure the [position-dependent record release on Stop](stereo-mix.md#isolated-phonograph-release) at two projections with isolated audio.
- [x] Isolate [pickup and song changes](stereo-mix.md#isolated-handoff-and-pickup) with two active source choices.
- [x] Repeat the 32.5 ms pickup difference with matched loop phase and correct [song and mechanical mixer order](stereo-mix.md#pickup-mixer-order) across the player tests.
- [ ] Check masking in the full outdoor mix and compare pickup at other listening positions on hardware.
- [x] Compare [active and silent player pickup during shuffle](selector.md#shuffle-pickup-and-a-second-player), saving, cold boot and repeat streaming in two 32-piece towns.
- [x] Verify [Add, Eject, Remove and Cancel](eject.md#stylus-release-and-cancellation) for short taps, long holds, drag cancellation and re-entry.
- [x] Compare [D-pad release, Shuffle, scrolling and drag selection](selector.md#scrolling-and-shuffle) on two players. Include libraries of 5, 8, 18, 32 and 91 songs and all arrow holds from 1 to 32 updates.
- [x] Verify [Eject with a hidden selection](selector.md#ejecting-a-song-outside-the-visible-rows) while playing and after Stop.
- [x] Check [no-disc and full-pocket warnings](selector.md#warning-buttons) with OK, drag cancellation, re-entry, A and B.
- [x] Compare [duplicate registration](selector.md#duplicate-record) on both players, including one-update taps, A, B, cancellation and sliding back.
- [x] Measure [warning entry and dismissal](selector.md#warning-input-timing) and [Eject confirmation timing](selector.md#eject-confirmation-timing). Check Cancel, held early taps and B during a confirmed transfer.
- [x] Compare [duplicate prompt entry](selector.md#duplicate-record) at 12 consecutive updates and [controller presses during a held touch](selector.md#controller-and-touch-overlap).
- [x] Match [rendered selector entry and exit](selector.md#rendered-list-transitions) before and after streaming, including canceling Add and testing the next B press.
- [x] Match [successful registration](selector.md#returning-after-successful-registration) from silence and live playback, including list motion and the B delay.
- [x] Restore [native playing and idle phases](selector.md#stereo-playback-animation) on 26 floor models and six tabletop trials.
- [x] Match [stereo preparation](selector.md#preparing-a-stereo-before-a-load) across 32 pairs and registration during silence and playback.
- [x] Check [Shuffle after Stop](selector.md#shuffle-after-stop), replay, changing rows and reopening across eight tabletop comparisons.
- [x] Check the [stereo actor on saved playback and natural track changes](selector.md#saved-stereo-state-and-natural-endings). Match Shuffle loading, playback and Stop animations.
- [x] Match [Stop during a Shuffle change](selector.md#interrupting-shuffle), rapid reselection and pickup. Check all four streaming offsets in the queued load interval.
- [ ] Compare prompt transitions, selector artwork, physical fonts and message tables outside Europe. Verify short notes in the mix and on hardware.
- [ ] Repeat with the normal build using placement, pickup, audio capture and persistence checks.

## Interaction families

- [x] Share class definitions between the plugin and the catalog. Generate representative tests for 146 combinations from 1,654 floor candidates.
- [x] Restore missing table links for stationary children during startup. Retest four replacements, individual taps and table turns.
- [x] Check the garden gnome for a false activation and retain the table guard.
- [x] Test both resting states of the automatic washer, washer dryer, amazing machine, hologram machine, shop sign and monitor with the same handler.
- [x] Confirm native time progression, clock tick requests and the space console loop. Keep passive clock taps out of switch dispatch.
- [x] Check lamp selection during saved-off startup for a green lamp, desk light and outdoor sign.
- [x] Fix the open washer's stale motor handle and test both poses after an in-memory layout round trip.
- [x] Compare the indoor compass and round clock responses to centered taps.
- [x] Compare compass orientation and needle swing through floor and tabletop turns. Check clock hands and chimes.
- [x] Identify the alarm clock 2C58 and round clock 2C51. Compare tapping, ticking and hand positions with the indoor models.
- [x] Save an open automatic washer, verify player checksums, cold boot and return through a house. Confirm both motor handles are clear after settling and retest with empty hands.
- [x] Compare all 13 electronic switches with a candle control. Restore untouched, on and off devices and verify [switch recordings and cold saves](sound-banks.md#switch-recordings-and-startup-power).
- [x] Reproduce the missing EKG under [fan and mole cricket contention](sound-banks.md#shared-loop-channels-in-town). Preserve a continuous fan and verify EKG audio in the mixed output.
- [x] Measure two concurrent insect voices and the extra update when an insect wins a channel on the same tick.
- [x] Check [four seasons with natural ambience](sound-banks.md#seasonal-ekg-checks). Compare EKG onset, shared voice occupancy and fan continuity.
- [ ] Investigate the R1075 delay with two simultaneous ambient loops on hardware. Preserve environmental audio and the native channel limit.
- [x] Fix [axe and shovel priority](engine.md#equipped-tools-and-furniture-priority) with the washer and bell. Verify the axe and shovel variants, pickup and free tool controls.
- [x] Correct the [turn hand timing](engine.md#continuous-movement-with-tools) and test 112 moves under a continuous grip with tools equipped.
- [x] Match [equipped hand poses](engine.md#hand-poses-with-equipped-tools) for washer and bell contact, reaction and pickup. Verify subsequent free tool actions.
- [x] Preserve [untouched and selected TV power](rect-turn.md#television-power-replay) across streaming on all floor and tabletop broadcasts (class 41).
- [x] Fix [appliance startup](sound-banks.md#restoring-appliance-poses-without-an-extra-switch-sound) and compare both poses on all nine class 10 floor models after room changes. Verify four through 12 saves and four pickup reloads.
- [x] Verify [all nine floor appliances across cold boots](sound-banks.md#cold-saves). Check 36 saves and 12 final reloads, including three repeats.
- [x] Compare [crew's monitor beep lengths](sound-banks.md#crews-monitor-beep-length) and recurring requests in 448 isolated windows.
- [ ] Test appliance startup and recurring effects on physical hardware.

## Tabletop progress

- [x] Place single-cell items on an eligible support through pockets. Test the desktop TV and paper tiger separately and together.
- [x] Target the top item with a tap or Y. Move the support with a hold. Block removal under an occupied surface.
- [x] Check the exotic lamp shade, ukulele note requests, phonograph playback, a track change and pickup on the table.
- [x] Restore a powered tabletop TV after visiting the house. Check the layout codec and interrupted writes on the host.
- [x] Rotate a ranch table with four upper items through every orientation. Simulate withdrawal of its dresser item and check removal of all five actors.
- [x] Save and quit, exit Azahar and restart with a powered two-cell TV. Repeat with a separately rotated four-cell item on a moved table.
- [x] Check independent tabletop turns and pickup of the flat-screen TV from the opposite end.
- [x] Compare [two-cell TV turns](rect-turn.md) at both ends, including full loaded-table circles and independent pivots.
- [x] Rotate the two-cell hi-fi stereo during playback and pick it up.
- [x] Verify [wardrobe withdrawal](wardrobe.md), undo, distance streaming and cold starts with 32 pieces and a loaded table in Azahar.
- [x] Push and pull a powered flat-screen TV independently, refuse an occupied move and restore it on the far edge after a restart.
- [x] Open and close the pop-up book and bread box and restore their selected poses after visiting a house. Activate the globe after turning the table.
- [x] Trigger the judge's bell twice and move a hamster cage before switching it.
- [x] Switch the laptop screen off and back on without switching the nearby TV.
- [x] Switch the TV with VCR beside a running laptop. Stop and restart the metronome after turning the table.
- [x] Verify [eight paired tabletop interactions](cold-table.md#paired-tabletop-interactions) across two game saves per town. Compare the metronome accents and ordinary beats in recorded output.
- [ ] Listen on physical hardware and check remaining tabletop variants. Retain the R1088 bread box handle observation.
- [x] Resolve the candle flame that remained visible after the native off request. Check festive candle and birthday cake flames and the snow machine spray.
- [x] Save four tabletop effects on one table alongside a faucet, verify all six records after cold boot and relight just the candle.
- [x] Compare the campfire, fireplace and candle indoors. Keep the two fires on the shared class 2 switch.
- [x] Compare [moved lamp and spray effects](timing.md#moving-effects-in-daylight-and-at-night) and loop timing indoors and outside by day and night. Track the one-sample snow stop difference.
- [x] Compare [Ayers Rock on all 35 four-cell supports](tabletop-audit.md#ayers-rock-on-every-four-cell-support) through both pickups at 11 heights.
- [x] Compare [independent and whole-table turns](tabletop-audit.md#turning-the-rock-and-turning-the-table) in both directions with Ayers Rock on all 35 four-cell supports.
- [x] Fix [equipped slide transitions](tabletop-audit.md#sliding-a-loaded-table-with-a-tool-equipped) and verify both approaches, 84 moves, pickups and stowing. Recheck foot positions at equal idle duration.
- [x] Verify [neighbouring floor lights](recovery.md#neighbouring-floor-lights-across-restarts) across 216 taps and 24 clean saves. Preserve the interrupted R2109 A sequence separately.
- [x] Verify [16 mounted lights and effects](wall.md#mixed-wall-and-floor-lights-after-restart) with a floor lamp through 48 switches, 40 pickups and 24 saves.
- [x] Correct [startup switch flags](recovery.md#saved-switch-flags-on-the-first-update) and exercise 136 models through 432 switches and 48 saves.
- [x] Verify [61 powered tabletop models](tabletop-audit.md#powered-items-on-adjacent-tables) across 48 saves, including front-only controls, native parent links and 128 pickups.
- [x] Compare [a two-cell TV on all 115 eligible supports](tabletop-audit.md#a-two-cell-tv-across-different-supports) and match indoor Y pickup order across 40 pocket patterns.
- [x] Verify [pickup interruptions and recovery after an unchanged layout](recovery.md#pickup-interruptions-and-recovery-after-an-unchanged-layout). Keep the current checksum pair across both save paths and repair 16 damaged copies.
- [x] Verify [eight missing or mismatched recovery files](recovery.md#recovery-files-that-must-stay-untouched) through both save options, successful pickup retries and cold reloads on EUR Welcome amiibo in Azahar.
- [x] Fix recovery after [repeated saves inside a house](recovery.md#repeated-saves-inside-a-house). Compare 24 native saves and 16 cold starts with simulated damage on EUR Welcome amiibo.
- [x] Fix [startup recovery after Quit](recovery.md#restarting-without-an-explicit-save). Check two consecutive restarts without manual saving, slot repair and refusal to update mismatched journals.
- [x] Reproduce the R2186 A timing with [player clearance controls](ground-restore.md#loaded-tables-waiting-for-clearance) and shorten villager release delays from 1–15 to 1–3 updates in eight paired trials.
- [x] Compare [four blocked tables](ground-restore.md#four-blocked-tables) across 88 Azahar boots. Reduce simultaneous release delay and compare 32-piece layouts with and without extra model memory.
- [x] Trace the 28 single-pool removals to a 3,128-byte model shortfall. Verify [one additional page at 32 pieces](heavy.md#single-pool-clearance-at-32-pieces) prevents the removals in all eight Azahar layouts.
- [x] Repeat [single-pool distance returns with custom buildings](developed.md#returning-to-a-full-cluster). Preserve the last successful allocation for a matching full group. Record 381 full returns in 384 attempts and three clearance investigations.
- [x] Compare [cold starts, stick approaches and house visits](developed.md#cold-approach-and-house-visits) with no remembered order. Reach 32 ready pieces in all 32 final approaches on EUR Welcome amiibo in Azahar.
- [x] Compare [walking through 48 saved pieces](streaming.md#walking-through-48-saved-pieces) at cap 32. Enable earlier directional swaps only with allocated secondary memory. Check actor coverage and saved inventory.
- [x] Compare [single-pool walking policies](streaming.md#single-pool-swap-experiments) and reduce adjacent model-update gaps by 14.2% while retaining endpoint coverage at cap 32.
- [x] Compare [reusing an idle cushion](streaming.md#reusing-an-idle-cushion) under registry and model pressure. Check destination collision, pickup and cold restart on eight copies.
- [x] Compare [collision at both locations](streaming.md#collision-at-both-locations) with a removed-actor control. Count [consecutive removals](streaming.md#consecutive-removals-under-model-pressure) and reject three matching-first variants that lost endpoint coverage.
- [x] Check [record identity, sibling links and power at walking stops](streaming.md#checking-which-pieces-return). Compare seven ordering and distance changes and catch a full registry with a missing tabletop item.
- [x] Add a [256 KiB fallback for the optional pool](streaming.md#smaller-secondary-pool) under measured stage pressure. Verify all 80 walking stops and 32 town approaches including 24 house returns on EUR WA Azahar.
- [x] Verify [pickup, both save paths and checksum recovery under stage pressure](streaming.md#saving-with-the-fallback-active). Compare all 47 remaining pieces, eight tabletop devices and all residents' inventory bytes on cold restart.
- [x] Prevent pressure removals during [stage shortages](streaming.md#stage-pressure-after-loading). Check full and partial registries, return to normal walking, Save and Continue and cold reloads on EUR WA Azahar.
- [x] Compare [pool selection during recovery](streaming.md#reuse-during-recovery) with the R2614 route. R2634 reduced post-Continue model removals from 15 to 11 on D, with 48/48 matched stops overall.
- [x] [Preserve the smaller opening](streaming.md#preserving-the-smaller-opening-after-continue) on the Hardware32 recovery route. Z fell from nine model refusals to zero, with all 24 stops matched across four layouts.
- [x] [Resolve D model refusals after Continue](streaming.md#different-item-replacements-at-the-active-limit). R2719 matched all 24 stops with zero model refusals or pressure removals. Check near-player recovery on each update across four layouts.
- [x] [Admit crowded rows earlier](streaming.md#approaching-a-crowded-row). Cushion 28 was ready before update 984 on both visits to D and Z. All 48 turn targets held 32 actors without extra removals.
- [x] [Check for more furniture beyond the fifth row](streaming.md#looking-beyond-the-fifth-row). R2727 reduced four-tile gaps on turns from 2,462 to 1,348 without extra removals or gaps behind the player.
- [x] [Check short end rows](streaming.md#short-final-rows-with-a-trailing-camera). R2731 reduced the four-tile waits from 1,348 to 1,156 across 48 turn targets. Five-tile rear coverage held.
- [x] [Verify the fan entering the screen on the 376 KiB pool](streaming.md#screen-checks-on-the-376-kib-pool) in A and U. Check all eight towns and compare 96 turn targets.
- [x] Check [eastbound cushion entry and rapid reversals](streaming.md#eastbound-cushion-entry-and-rapid-reversals). Compare two cushions over 30 recorded passes. Count replacements through deceleration and reject the one-update delay.
- [x] Check nearby tables and their two devices over 26,448 updates per build, including power and parent links between turn targets.
- [x] [Compare northbound visibility and blocked rows](streaming.md#northbound-visibility-and-blocked-rows) across seven clear layouts and one blocked table. Check stacked dresser notices and the bottom edge of the screen.
- [x] [Check tall furniture and tabletop visibility](streaming.md#tall-furniture-and-tabletop-visibility) over 60 crossings and use empty tables to compare 40 screen crops.
- [x] Compare [four saved combinations of a green lamp and an outdoor sign](streaming.md#independent-lamp-and-sign-states). The two device crops brightened independently on all 40 comparisons per device.
- [x] Compare [two independent sources in a house and town](streaming.md#paired-room-and-town-lighting) at eight stops. R2768 confirmed a daytime spill discrepancy.
- [x] Repeat [at night and during continuous movement](streaming.md#night-and-moving-light-comparisons). Nearest-source selection passed both crossings. The combined tint still differs.
- [x] Resolve [native lamp colours](streaming.md#native-furniture-colours) and combine nearby sources. Compare the room accumulator and outdoor light during both crossings.
- [x] Compare [two white lights and daytime highlights](streaming.md#daylight-exposure) during movement and at rest. Bound daylight exposure and verify dusk and night.
- [x] Compare [four green lamp remake words and 32 lanterns](streaming.md#customised-lamps-and-32-lanterns). Check native colour selection, simultaneous power states and day and night handoffs.
- [x] Match [lamp startup and switch-off timing](streaming.md#lamp-switch-timing) on the lantern, desk light and outdoor sign. Check the mounted round sign against the floor sign sequence.
- [x] Compare the [round sign directly on all four walls](wall.md#round-electric-sign-on-all-four-walls) and measure off-centre alignment.
- [x] Compare all 16 wall lights and all 13 [light-emitting class 61 effects](wall.md#light-emitting-effects). Correct the missing first material step on a manual switch.
- [x] Compare [visible flame timing](wall.md#visible-flame-timing) across 13 models and 39 recordings including a room-light control.
- [x] [Repeat 2E5F and 2DD9 after terrain lighting changes](wall.md#repeated-candle-fades-after-terrain-lighting-changes). Highlight timing matched across three stable cycles per pair. The full crop still faded one update sooner outdoors.
- [x] Match [the five-step ground light fade](wall.md#manual-switch-lighting-on-the-ground) on manual single-source switches. Verify both directions in six outdoor cycles.
- [x] Repeat [the candle measurements in lossless RGB](wall.md#lossless-candle-comparison) and verify the R6116 Z highlight across three cycles.
- [x] Match [fluorescent cast light](streaming.md#fluorescent-light-on-the-ground) to indoor delay and flicker on a desk light and outdoor sign with a lantern control.
- [x] Blend [switches beside a lit snowman lamp](streaming.md#switching-beside-a-lit-snowman-lamp) across three adjacent pairs and nine lossless on/off comparisons.
- [x] Fix the [jump when walking through a fluorescent startup](streaming.md#walking-during-fluorescent-startup) and check 12 crossings on the desk light and outdoor sign.
- [x] Test [two wider floor layouts and two wall-to-floor pairs](streaming.md#switching-across-wider-gaps-and-wall-panels). Reduce the bright patch between separated lamps and preserve the native shade timing.
- [x] Check [walking during wider switches](streaming.md#walking-through-a-wide-light-transition) with matched indoor routes and a dark control. Correct two abrupt brightness changes during the desk light startup.
- [x] Check [independent light switches](streaming.md#independent-light-switches) across two to four tiles. Correct early illumination in the two-point Azahar trial and compare with the single point.
- [x] Smooth [distant single-point switches](streaming.md#distant-single-point-switches) in the standard build. Check four-tile ground brightness, fluorescent timing and two nearby controls on Azahar.
- [x] Check [walking and reversing across four tiles](streaming.md#walking-between-distant-lamps) with indoor routes and a dark control. Fade the standard point from its visible brightness.
- [x] Smooth [distant wall and floor transitions](streaming.md#distant-wall-panels) for a 12-unit height difference. Check two panels against indoor and dark controls.
- [x] Compare [near-wall speed with Place Anything disabled](streaming.md#speed-beside-a-continuous-panel-row). Continuous panels match the indoor wall. A single panel returns to open-town speed after its edge.
- [x] Check [rapid fluorescent restarts](streaming.md#rapid-fluorescent-restarts) with both point assignments and two dense layouts. Match interrupted material state and prevent premature trial light movement.
- [x] Check alternating taps during startup in isolated pairs and occupied light groups on EUR Welcome amiibo in Azahar. See [alternating lamps](streaming.md#alternating-lamps-during-startup) for the R6171–R6174 results.
- [x] Correct [short light radius after overlapping taps](streaming.md#alternating-lamps-during-startup). R6176 removed all 105 recorded short-radius updates.
- [x] Isolate the [rococo candlestick midpoint difference](wall.md#rococo-candlestick-and-wall-lighting) using the same room camera with and without cast light, 3× lossless capture and an outdoor panel sweep.
- [ ] Verify lighting on hardware. Compare individual flame coverage with matching projection and ambient exposure. The side views have different backgrounds.
- [x] Compare [point height and range](streaming.md#point-light-height-and-range) while holding furniture switches steady. Neither produced useful snow spill in R2813.
- [x] Identify the missing terrain light set and [verify snow illumination](streaming.md#terrain-lighting) with an orange lamp and red sign by day and night on EUR WA Azahar.
- [x] Smooth [nearby light transitions](streaming.md#walking-between-lights) and measure both crossings against an unlit walk on Azahar.
- [x] Prevent [unwanted lateral light changes](streaming.md#turning-between-lantern-rows) during turns in a 32-lantern aisle. Verify 12 cold starts, 216 crossings and 15,120 marked updates on EUR WA Azahar. Repeat the two-source test.
- [x] Add an [Azahar-only two-point trial](streaming.md#two-independent-points-on-azahar). Compare independent pools for a separated pair and two remakes of the same lamp. Check prototype returns against a single-point control.
- [x] Verify [36 house visits and simulated creation failures](streaming.md#two-point-recovery-through-house-visits). Compare [dense two-point routes](streaming.md#dense-two-point-lighting) and adjust overlap in the Azahar trial.
- [x] Keep [moving pairs lit independently](streaming.md#moving-and-collecting-two-lamps) and check both pickup directions in the Azahar trial.
- [x] Follow [animation root movement](streaming.md#following-the-visible-slide) through floor slides. Verify intensity, both cancelled pushes and pickup in EUR WA Azahar.
- [x] Compare [north and south slides](streaming.md#north-and-south-floor-slides) with both east–west directions on Azahar. Check two dialogue interruptions separately.
- [x] Verify [lantern height, motion and light during table slides, turns and pickup](streaming.md#carrying-a-lit-lantern-on-a-table) in both lighting paths on EUR WA Azahar.
- [x] Verify [two lights on one moving table](streaming.md#two-lights-on-one-moving-table) across four power combinations, both turn directions and individual switch and pickup in the Azahar trial.
- [x] Fix the [third tabletop lamp collapsing two lights into one](streaming.md#three-lamps-on-a-moving-table) in the private trial. Repeat all four desk light routes and verify the recovered saves.
- [x] Prevent a [distant switched-off floor lamp](streaming.md#a-dark-lamp-beyond-the-table) from taking a point from three lit tabletop items. Compare active positions, tints and ranges with the table alone.
- [x] Preserve [rapid lamp reversals](streaming.md#rapid-lamp-switching) through native fades. Verify the two-point trial across 320 switch inputs and four pickups.
- [x] Keep a [yellow tabletop light separate from two white lamps](streaming.md#three-lamps-during-rapid-switches) through rapid switches. Remove stacked switch confirmations and check the notification area in Azahar.
- [x] [Smooth nearby shared light changes](streaming.md#smoothing-a-shared-light) and check rendered brightness, moving supports and pickup in the Azahar trial.
- [x] [Match tabletop lamp reach timing](streaming.md#indoor-tabletop-lamp-comparison) in all builds. Compare 320 rapid taps, four pickups and 144 paired presses on EUR WA Azahar.
- [x] Measure the [unlit lantern with each neighbour separately](streaming.md#unlit-lantern-glass), both cameras at night and a morning control. Compare the switch material fades in all 12 pairs.
- [x] [Exchange both lamp positions and check four cedar sites](streaming.md#exchanging-the-lamps-and-testing-cedars). The night response followed position outdoors. The cedars did not darken the glass.
- [x] [Reduce repeated live actor checks and palette lookups](streaming.md#lighting-registry-cost) on the 32-lantern route. Compare movement, output and free blocks against the single-point baseline.
- [x] Compare [registry fallback during 80 streaming crossings](streaming.md#registry-replacement-test) against a full search with two blocked sites and with all 48 sites clear.
- [x] [Repeat mixed registry replacement under memory pressure](streaming.md#mixed-furniture-under-stage-pressure), preserve local light transitions and refill 32 slots at all tested stops.
- [x] Verify [TV power, inventory and layout recovery](streaming.md#mixed-tv-save-under-pressure) through Save and Continue and cold boot on four mixed layouts with the 240 KiB pool.
- [x] Check the 240 KiB pool through the [08:30 TV transition, Save and Quit and cold playback](streaming.md#mixed-tv-save-under-pressure) in all four mixed layouts.
- [x] Test [additional allocations after the TV change](streaming.md#streaming-after-a-tv-programme-change) at 130,208 bytes. Compare 236 and 240 KiB pools and reduce the continuous walk dip from 21 to 31 after startup.
- [x] Check [equal-distance swaps and abrupt camera changes](streaming.md#equal-distance-replacements-after-a-camera-jump) on the 240 KiB route. Retest both save paths, inventory, lamp states and recorded TV playback through eight cold starts with the change enabled.
- [x] Verify [mixed ranch tables, desk lights and two lamp remakes](streaming.md#ranch-tables-and-customized-lamps-in-a-dense-layout) against the earlier policy and after Save and Quit. Check native attachment slots and heights on cold restart.
- [x] Compare [model pool sizes and switching thresholds](streaming.md#model-space-for-streamed-tables-and-tvs) on the R2926 approach, jump and ten walks. Verify the conditional allocation under pressure, with the normal stage opening and after Save and Quit.
- [x] Compare [smaller model pools and TV memory pressure](streaming.md#memory-limits-with-tables-and-tvs) with 48 saved records. Verify [restoration around a blocked TV](streaming.md#restoring-around-a-snowball) on four matched routes.
- [x] Test [736 and 740 KiB primaries with a 248 KiB secondary](streaming.md#two-extra-pages-for-the-secondary-pool) on the 48-record walk in Azahar.
- [x] Repeat the 48-record route with [736 / 240 KiB](streaming.md#last-replacement-at-736-kib) at both measured openings below 384 KiB. Check the 760 KiB controls and [784 KiB intermediate step](streaming.md#intermediate-building-space-for-tables-and-tvs).
- [x] Identify the missing support in R3136 D and [reproduce three snowball obstructions](streaming.md#restoring-around-tables-blocked-by-snowballs). Check for overlap, duplicate registration, orphan lamps, TV power and recovery after clearance.
- [x] Fix the [208 KiB desk lamp pop-in after clearance](streaming.md#desk-lamp-on-the-return-walk). Verify the 204 KiB control separately.
- [x] Keep the [northbound TV ready](streaming.md#northbound-tv-continuity-with-a-blocked-tile) across blocked 208 KiB swaps. Compare the 204 KiB fallback.
- [x] Compare [equal-priority loads](streaming.md#equal-priorities-during-blocked-walks) under the 208 KiB southbound obstruction with four power patterns.
- [x] Compare [late table obstructions](streaming.md#a-table-obstructed-after-the-second-heap-opens) with tables already blocked at startup. Recheck single-tile recovery and the TV picture at the far edge.
- [x] Fix the [tabletop lamp gaps during blocked entry](streaming.md#tables-blocked-during-town-entry) on B and C. Check the original missing frames and both single-tile and late obstructions.
- [x] Remove the [11 southbound model refusals](streaming.md#walking-south-past-a-blocked-table) in A. Check the initial approach, camera jump and all eight 208 KiB routes.
- [x] Resolve the [single-tile gaps in R3186 V and Z](streaming.md#single-tile-obstruction-with-a-204-kib-tv-pool) with a 784 / 204 KiB pair. Check the initial approach and camera jump as well as the walks.
- [x] Fix the [R3184 A drop to 21 active pieces](streaming.md#wide-obstructions-with-a-240-kib-secondary) and compare all four routes with a 784 / 240 KiB pair.
- [x] Resolve the [760 KiB drops with a 204 or 208 KiB secondary](streaming.md#when-only-760-kib-fits-beside-the-buildings) on the unobstructed mixed routes.
- [x] Compare [32 winter launches](streaming.md#winter-launch-timing-and-collision-records) with individual logging across the R3774 batch boundary and no forced NPC or snowball movement.
- [ ] Identify the failing collision object if R3774 U or V recurs. The first scripted position change could fall within the unflushed batch.
- [x] Reproduce [blocked tables at 760 KiB](streaming.md#blocked-tables-and-wandering-villagers-at-760-kib) with roaming villagers and controlled routes. Check native deferrals, dialogue interruptions and the TV bezel.
- [x] Eliminate the 760 KiB pressure removals on the controlled R3820 and R3822 routes in [SpareTrial](streaming.md#sparetrial-on-azahar) and verify the TV picture.
- [x] Audit [spare heap teardown and saves](streaming.md#sparetrial-after-saving) across 16 house entries, 24 saves, 17 cold starts and eight allocation rollbacks.
- [x] Fix the third-leg drop to 13 active pieces on the [north-first Save and Continue route](streaming.md#north-first-return-experiments). Check both directions on all eight cases.
- [x] Verify [ten legs after saving](streaming.md#ten-legs-after-saving) in both directions and record the blocked TV case separately. Compare [two blocked tables](streaming.md#two-blocked-tables) with simultaneous and staggered clearance.
- [x] Reduce the initial loss after forced vertical jumps from eight actors to at most two in 16 clear SpareTrial crossings.
- [x] Retest the northbound [forced jump](streaming.md#northbound-memory-after-a-jump) route with east-first selection on distant ties. Check 16 clear crossings across both observed preload layouts and both secondary sizes.
- [x] Compare [four two-table experiments](streaming.md#reserving-space-for-two-blocked-tables) across 32 isolated launches. Preserve interrupted traces and separate the three additional snowballs.
- [x] Compare delayed eviction and [an additional primary page](streaming.md#an-extra-primary-page-for-blocked-tables) with a spare fallback. Record active counts, nearby gaps and TV continuity. Reject delayed eviction and the 16-piece threshold.
- [x] Trace [powered TV eviction](streaming.md#powered-tv-eviction-on-staggered-clearance) to individual model refusals and reject blanket protection and the 765 KiB allocation.
- [x] Trace [bank lifetimes](streaming.md#bank-lifetime-during-the-staggered-walk) and aligned openings around TV removals. Reject reserving the spare exclusively for overflow.
- [x] Measure [free regions during TV removal](streaming.md#free-blocks-around-the-tv) and compare aligned sizes with the game's own measurements across both observed return paths. Compare floor-first loading and an earlier secondary switch through both clearances.
- [x] Keep TV 21 drawn and ready across [both clearance schedules](streaming.md#keeping-the-tv-drawn-during-clearance) in the eight-profile 764 KiB trial and check the final 32-piece stop. Record interruptions and nearby gaps separately.
- [x] Remove the extra seven tabletop gaps each on C and Y in the [staggered clearance test](streaming.md#keeping-the-same-request-after-retirement). Require zero TV misses and check the final stop on both schedules.
- [x] Eliminate lamp 39's 26 missing samples during [staggered clearance](streaming.md#gaps-before-the-return) without losing the TV or increasing simultaneous nearby gaps. Compare the new pair admission order and both delay intervals.
- [x] Compare [visitor checks](streaming.md#visitor-check-cost) on seven matched pairs. Reject the more expensive policy. Preserve the [two snowball interruptions](streaming.md#southbound-ordering-under-primary-pressure) as explicit regressions.
- [x] [Replay the U and V snowball footprints](streaming.md#replaying-the-winter-interruptions) with controlled timing. Compare both orders against the original interruptions.
- [x] Keep TV 21 drawn and ready on both controlled winter routes in the R5214 experiment.
- [x] [Validate R5214](streaming.md#wider-winter-controls) against both schedules and a fourth obstruction. Separate the four interrupted walks and repeat with scripted Start only.
- [x] [Compare native TV audio calls](streaming.md#tv-sound-during-winter-returns) across the two interrupted routes. Keep the same source after turns and remove the five added model refusals on Y.
- [x] Retest the integrated TV changes on 16 clean walks with both secondary sizes and both clearance schedules. Keep the experimental changes out of Hardware32.
- [x] [Compare a northbound camera cutoff](streaming.md#northbound-camera-and-the-returning-lamp) on C and Y. Record the 12-update reload on C and repeat all four walks that saw raw input.
- [x] [Remove the 15 northbound lamp misses and the extra refusals on B and V](streaming.md#avoiding-a-second-load-on-the-northbound-turn) in SpareTrial. Verify ten marked incoming-edge captures and both full schedules.
- [x] [Separate TV audio channel from shown programme](streaming.md#distinguishing-a-tv-handoff-from-a-lost-source). Check weather and exercise, including both animation wraps and source changes.
- [x] [Check outgoing screen samples and short reloads](streaming.md#short-reloads-while-crossing-the-rows) across both clearance schedules. Verify fewer distant reloads, restored Y capacity and both winter routes.
- [x] [Compare immediate reversals and six-turn sequences](streaming.md#reversing-toward-the-skipped-row) with and without the distant-row exclusion. Check the full return corridor and 876 lower-edge samples.
- [x] [Check contact at a returning table](streaming.md#side-contact-after-a-reversal) against two controls without the table. Retain the incidental snowball and a clean repeat.
- [ ] Check other edge angles and the remaining short returns on A, U and Y. Compare the last commercial frame with indoor playback. Measure the three updates between visitor clearance and the table drawing on C and Y. Check the cause of the unscheduled R5312–14 saves and the R5384–86 source swaps. Verify the audible TV mix and repeat on other placements before promoting the 764 KiB trial. Retain the 384 KiB building reserve and page allowance. Repeat with moving visitors and measure on hardware.
- [ ] Repeat the northbound test with an occupied seat and a moving villager. Resolve the R4072 C TV obstruction and the R4104–22 drops to 15–16 active pieces. Investigate the second snowball on R3854 Y. Check a single blocked tile and multiple simultaneous deferrals. Check the four-update shift on A with multiple powered TVs. Repeat with rolling snowballs, multiple visitors and hardware.
- [ ] Test wider lighting gaps, occupied seats, different supports and multiple attachments. Verify active counts and frame delivery on physical hardware.
- [ ] Verify shade on the model itself and repeat the reach test on physical hardware.
- [ ] Investigate the R2849 C rejected moves if repeated and test later allocation failures, changing group boundaries, multiple heights, additional moving supports, fades across larger groups and indoor handoff comparisons, grass, paths, water, daylight highlights and actual GPU cost before considering a hardware trial. Check daylight lantern contrast in shade, weather and more remakes. Investigate the absent R2772 lamp and R2787 V displacement if repeated. Measure real 3DS stage query time and frame delivery.
- [x] Add a [216 KiB optional fallback](streaming.md#tight-stage-at-32-active-pieces) for cap 32 with a 744 KiB primary pool. Check 96 turn stops, 80 straight stops, 48 Save and Continue crossings and 24 cold crossings on EUR WA Azahar. Physical tests remain open.
- [x] Reproduce [model pressure on the Continue walk](streaming.md#walking-after-save-and-continue). Verify earlier fallback allocation for crowded views and a 240 KiB option under increased pressure across 96 stops.
- [x] Compare [adjacent crossings, reversals and artificial jumps](streaming.md#repeated-turns) at cap 32 with extra memory. Verify all 96 stops on the final turn route and check for continuing removals at rest.
- [x] Verify [Save and Continue at both pool sizes](streaming.md#direction-changes-in-crowded-views) after the crossing change. R2458 and R2459 matched 96 of 96 stops combined.
- [x] Reproduce a [20,480-byte stage reduction at TV programme changes](streaming.md#tv-programme-changes-in-a-tight-stage), verify the allocator and check the conditional 204 KiB pool on 80 straight and 24 cold stops. Earlier runs did not capture allocator identity.
- [x] [Switch on two tabletop TVs after the pool is live](streaming.md#turning-on-a-tv-after-allocation), verify both programme changes and repeat the eight-town straight and cold routes.
- [x] Account for the extra samples in R2654 Y and [test the trailing camera](streaming.md#when-the-camera-trails-the-player) with both TV pool sizes, straight walks, turns, rapid reversals and cold starts.
- [x] [Isolate the two cushion contacts](streaming.md#rapid-turns-at-cushion-corners) with independent actor removal in two towns. Verify the R2661 B outlier retained clearance throughout rapid reversals.
- [x] Test [Display of the first TV from pockets](streaming.md#first-tv-placement-from-pockets), programme change, pickup and return walks in four private towns. Record the occupied footprint in R2681 separately.
- [x] [Introduce the first desktop TV after pool creation](streaming.md#tv-acquired-after-pool-creation) with a 748 KiB primary. Test recovery under a matched shortage, a TV already in pockets and the eight-town walk without forced pressure. Keep R2705 U separate from the successful repeat.
- [ ] Test acquisition after allocation when the primary cannot grow beyond 744 KiB. Check heavier powered layouts, live acquisitions through storage, repeated saves and openings near the 352 KiB minimum. Compare corner speed indoors and outdoors and capture native movement before contact if the R2661 B angular difference recurs. Repeat the constrained route on physical hardware.
- [x] Compare [single-pool turns](streaming.md#single-pool-turns) with full-registry and two pressure thresholds. Keep all three experimental because full stops regressed.
- [x] Trace [aligned opening growth and total free bytes](streaming.md#free-space-after-removal) around pressure removals. Compare delayed retry and coverage at rest.
- [x] Trace [the occupied ranges during the seven-actor dip](streaming.md#which-allocations-split-the-heap) and compare reversed sibling order without reducing the reserve.
- [x] Compare [split releases across 22 dips](streaming.md#split-releases-across-the-turn-route) and test two heap policies and three victim selection rules. Keep the control because device coverage regressed.
- [x] Compare [predicted aligned openings](streaming.md#predicting-the-next-aligned-opening) on turns and straight crossings. Equal-distance selection matched all targets but lost two full stops.
- [x] Test [bounded, synchronized observations](streaming.md#synchronized-equal-distance-trial) and forced fallback in Azahar. Measure the choice and recording cost separately.
- [x] Reproduce the full R2527 D and R2400 V paths with [winter corridor controls](streaming.md#winter-corridor-controls). Compare the same snowball positions with and without furniture.
- [x] [Defer restoration over loose snowballs](streaming.md#waiting-for-snowballs-during-restoration). Check independent return, slot counts and recovery in single and paired trials.
- [x] Compare [winter town entry and crossing counts](streaming.md#winter-entry-and-collision-counts) with and without restoration. Check first matrices and retirements across padded, compact and stock buildings.
- [x] [Compare periodic logging with buffered captures](streaming.md#buffered-first-matrix-comparison). Keep the first matrix, slot wait and visible rendering separate in performance reports.
- [ ] Test rolling, placement and slides beside snowballs on hardware. Investigate the smaller R2529 V offset and the R2532 C and R2535 C read errors before movement. Check other layouts, occupied seats, moving villagers, contention and physical frame delivery before enabling the forecast. Keep expensive scans out of the frame loop. Repeat the full-registry candidate with occupied seats and a mixed heavy route before enabling it. Verify that handoffs preserve seated player and villager behavior.
- [x] [Separate selection, pool requests and first matrices](streaming.md#waiting-for-a-slot-on-turns) for nearby records during repeated turns.
- [x] [Compare predicted retirement and immediate and delayed reuse](streaming.md#long-waits-at-three-tiles) against the R2554 Y waits, close gaps and full stops.
- [x] [Replay the R2556 V approach](streaming.md#cushion-40-on-the-return-walk) with and without reuse. Compare seat ownership, animation, exit and retry after snowball clearance.
- [x] [Observe both loose snowballs without relocation](streaming.md#passive-winter-observations) with scripted and free villagers.
- [x] [Recheck the R2239 Y returns](developed.md#delayed-table-and-model-pressure) and replay delayed player clearance with the single and optional pools.
- [x] Resolve the D and Z late table removals on the forced [single-pool return route](developed.md#single-pool-recovery-after-a-late-table). R2578 reached 32 on all 96 returns in EUR WA Azahar.
- [x] Reproduce the seven-piece dip and compare [three estimates of contiguous space](streaming.md#repeated-removals-without-enough-contiguous-memory) on 48-record turns. Keep the existing policy pending improvements to three-tile coverage and the long wait for record 45 on Y.
- [x] Check repeated three-tile requests and [uninterrupted gaps](streaming.md#how-long-nearby-pieces-stay-missing), including unfinished waits. R2589 reached 96/96 tracked readiness checks but dipped to six active pieces. Keep the forecast experimental. Trace D at 3047–3053 and C on westward approaches.
- [x] Replay [all 25 valid subsets of the two tables](streaming.md#two-tables-and-the-six-removals-on-d). Confirmed that all six observed removals were necessary for this allocation. Compare earlier attachment loading on turns and straight crossings. Keep it experimental because straight coverage regressed.
- [ ] Isolate the A and C collision failures if they recur. Address the single-pool dip to seven live pieces during continuous swaps. Check turns and actual screen visibility of the final attachment. Measure simultaneous villager waits and CPU cost on physical hardware.
- [x] Compare [30 tabletop appliances and two wide TVs](cold-table.md#appliance-poses-and-sound-timing-after-cold-loads) with fresh indoor traces across 80 taps, 40 pickups and 24 outdoor saves. Record one-update cue differences separately.
- [x] Reproduce [pre-tap movement](navigation.md#sideways-movement-before-a-tabletop-tap) with and without the tables. Check the target against player position at the press.
- [x] Verify [wall appliance 2CD6](wall.md#wall-appliance-power-after-a-cold-start) against a fresh indoor reference, six cold loads and three pickup saves.
- [x] Check [53 floor models across both resting poses](recovery.md#cold-starts-for-floor-appliances-and-opening-poses) through three launches and 24 native saves.
- [x] Verify [adjacent table recovery](recovery.md#adjacent-tables-and-interrupted-saves) across 24 saves and eight damaged layout copies. Repeat the native slot and flower clearance cases.
- [x] Fix the [independent slide grip](tabletop-audit.md#sliding-the-tv-independently-with-tools) and verify 28 equipped trials from both ends on Azahar.
- [ ] Trace any repeat of D's R2085 shovel interruption. Check tool visibility on hardware.
- [x] Compare [loaded-table grips at the same idle duration](tabletop-audit.md#grabbing-after-pockets-close) against plain pockets across 108 moves including 64 early releases.
- [x] Correct [tabletop reach and sustained release](tabletop-audit.md#hand-height-and-release-during-slides). Verify 60 releases each for loaded tables and independent slides.
- [x] Verify [cold pickups after an independent slide](cold-table.md#cold-pickups-after-an-independent-slide) for all 20 two-cell models. Check both pickup reaches, the reverse slide, dresser reservations and recovery files.
- [x] Check [two-cell slides](tabletop-audit.md#sliding-two-cell-furniture) for all 20 models on the ranch table. Compare actor arrival, model paths, table cells, near and far pickup, and repeat interrupted moves.
- [x] Compare [all 20 two-cell items from either end](tabletop-audit.md#two-cell-turns-from-either-end) on the ranch table. Check independent and whole-table turns, model paths, player clips and both pickups.
- [x] Test all 20 two-cell items and Ayers Rock on one table. Fix the stale count after pickup and verify five repeated placements beside a TV.
- [x] Match [tabletop slide timing](cold-table.md#push-and-pull-timing) to indoor TV travel. Repeat on two rotated 32-piece saves, reload, switch and pick up.
- [x] [Exercise all 442 upper items](tabletop-audit.md) on a ranch table in the room and town. Fix the contact reach and motor start frame. Recheck menu items and music players separately.
- [x] Check [every support](tabletop-audit.md#support-coverage) with an oil lamp for placement, height, scale and pickup order.
- [x] Correct [A targeting on supports](tabletop-audit.md#which-object-gets-a) and check front and rear taps with an oil lamp over all 20 menu supports.
- [x] Compare [stacked service, instrument and switch behaviour](tabletop-audit.md#mixed-interactions-and-instruments) in 219 paired trials. Check rear taps, sustained grabs and contact items.
- [x] Reproduce the [R1124 stereo reach](tabletop-audit.md#a-reach-that-lasts-through-the-music-menu), restore the held pose after a silent note and test intervening services, button duration and hand trajectories.
- [x] Compare [rapid tabletop taps](tabletop-audit.md#rapid-taps-on-a-tabletop) on eight supports. Fix repeated notes, drawer timing and motor restart during shutdown.
- [x] Identify [288 tabletop attacks in the full mix](tabletop-audit.md#notes-in-the-full-mix), including 96 with a nearby stereo playing.
- [x] Check [120 overlapping pairs](tabletop-audit.md#overlapping-instrument-notes) in isolated ukulele and toy piano recordings.
- [x] Compare [pickup while a tabletop note is audible](tabletop-audit.md#pickup-during-a-note). R1820–22 retained the one-count difference without truncating the measured notes.
- [x] Fix the [stereo menu hand transition](tabletop-audit.md#continuing-the-reach-into-the-selector). Compare one through eight updates, 26 models and two cold saves.
- [ ] Investigate the direct standing interruption in R1439 if it recurs. Check remaining support combinations, special paths and cold saves. Test the motor and contact changes on physical hardware.

No release has been requested. Maintain the table as observations arrive.

The [indoor behavior checklist](parity.md) tracks the full acceptance scope.
