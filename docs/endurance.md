# 32-piece endurance tests

European Welcome amiibo 1.5, offline Hardware32 with an explicit 32 limit and muted portable Azahar profiles. These use the [developed town fixtures](developed.md), including their building overlays. The runs use a 1000% speed limit. The game tick clock measures simulated time, independent of emulator speed. The test copies do not share save directories. No changes to the regular emulator or player saves are required.

## Results

[Measurements by route](endurance.csv) cover the corrected build. The two door and two audio runs include four initial town entries plus **250 house returns and 250 distance returns**. The counts exclude the first pass and interrupted pilot. No growing loss of free model or graphics space was observed at the repeated unload checkpoints. These tests do not establish a universal 32-piece guarantee.

- **House exits.** Both R313 profiles passed 101 entries apiece. Each included a cold start and 100 actual house returns. Across all 100 deliberately delayed entries the lamp first appeared on update 17 and all 32 actors met the longer readiness check by update 47. Every other entry reached that check by update 42.
- **Distance recovery.** All 200 R313 unloads returned 761,688 free model bytes and 172,032 aligned bytes in each graphics area. Every return restored 32 actors. The smallest measured stage opening was 524,448 bytes. The structure opening reached 402,908 bytes, only 9,692 above the reserve. These results support retaining the current ceilings.
- **Interactions.** All 200 R312 rounds completed, including the lamp change and the cushion turn, push, pull, pickup and Display. The TV and eight fans stayed powered and the stereo reported playback on all 120,000 sampled updates. The model heap returned to 166,448 free bytes after pickup and 154,148 after Display in every round. The largest aligned opening after Display remained 150,748 bytes. The longest within-round interval was 35.770 ms.
- **Audio transitions.** R315 added 25 house returns and 25 distance returns on each profile. All 52 entries passed the actor checks. The stereo was still starting at update 80 and reached playback before the source unloaded on each visit. The source cleared at every distance unload and resumed by update 400. All 50 unloads recovered the same model and graphics space as R313. The last entries stayed at the cluster.
- **Saving.** R314 verified seven fresh processes, including the initial load. Three Save and Continue operations followed by clean quits and three direct dirty quits advanced generation 14 to 20. The six cold reloads alternated on and off correctly. Each had 32 ready actors with matching IDs and reservations. All eight player CRCs and the building CRC passed. The final off-state layout payload, normal building records and pocket item bytes matched the original test copy.
- **Frame intervals.** R313 recorded 67,468 post-entry intervals. None exceeded 50 ms. The longest was 45.978 ms. During entry the longest interval reached 324.947 ms on Old emulation. That cost is still present during the transition. Concurrent accelerated testing cannot establish wall-clock latency or frame delivery on a physical device.

## What failed in the first pass

R310 ran 100 house visits on each of A (New) and B (Old). Each visit included a trip out of range and back. The final house exit provided a 101st entry per profile. On entry 52 in B, 31 actors had accumulated 30 model updates by sample 80. The missing actor was requested at update 66, when control returned. All 32 reservations were intact. All 32 passed the readiness check again after the distance trip.

The restore pass clears its temporary deferrals when it runs out of candidates. The previous code also ended the door pass at that point. A tile occupied during the initial scan or a tabletop waiting for its base could miss the rest of the fade. The capture did not identify the specific blocker on entry 52. The fix remembers whether there were deferrals before the scan clears them. During the door animation it polls again after three updates, retaining the same collision, backing and memory checks. An empty pass with no deferrals still stops. Normal input takes over when the door animation ends.

R311 used fixed controller input to exercise an ordinary cushion and tap the lamp. Action 15 interrupted the sequence in round 18. Later a skipped push was followed by a pull that moved the cushion to a different tile. Only 23 of 42 rounds sent Display. Discard this run as a reliability measurement. The revised driver calls the lamp switch handler directly, checks rotation before the push and checks the destination before the pull. No in-game NPC behavior was disabled.

## Test routes

**Door and distance runs (R313).** Use eight fans, a desktop TV, a green lamp saved off and 22 ordinary cushions. The saved cluster is in a clear area away from the house. The local driver positions the player there on town entry, returns to the doorway at update 82, goes back to the cluster at 233, then uses the door after update 410. The game performs the interior transition and exit. On even entries a diagnostic condition reports the lamp tile temporarily occupied for 16 updates. It only adds a refusal to the ordinary placement check. It never forces the tile clear. The last entry holds position instead of taking another trip.

Record 400 local player updates per entry. Check all 32 active actors at updates 80 and 400, including native state 2, at least 30 matrix updates, matching item IDs, lamp state and 32 backed records. At update 230 check for zero actors, all 32 reservations and the full empty heaps on each distance trip. Validate generation throughout and check stage and structure reserves. On even entries require the lamp to appear after the injected block ends and before control returns. A lamp that has not been created is distinct from a lamp that is switched off.

**Interaction run (R312).** Use profile C with a robo stereo in place of one cushion. This change is in memory only. Request registered song 1, power the eight fans, lamp and TV and start sampling after 120 updates. Each 600-update round turns a cushion, pushes it one tile, pulls it back, switches the lamp, picks up the cushion with Y and displays it again. Check the recorded slot, rotation, item, player position, pocket and dresser transfer, live IDs and state. The scripted Display calls the placement handler with pocket slot 12 (zero-based) instead of opening the menu. It skips the menu item lookup and menu refresh. The normal inventory, actor and memory checks still run. The same diagnostic supplies the grip and stick inputs. No interaction automation is installed in ordinary builds.

**Audio transitions (R315).** Repeat the door route with a robo stereo, registered song 1, TV, lamp and eight powered fans. Keep the synthetic layout dirty in memory across scene changes and never invoke save. Each profile takes 25 distance trips and 25 house visits before holding the last entry at the cluster. Check the stereo source after each distance return and verify it clears out of range. The TV, lamp and fans should regain power. After the 18 door fields the diagnostic appends source playback state, TV state and powered fan count. Zero playback at an unload means no active source reported playback. This is not a measurement of physical audio memory.

**Cold saves (R314).** Use a separate clone of A. Alternate the lamp state, select the native Start menu and alternate direct Save and Quit with Save and Continue followed by a clean Save and Quit. Close the emulator process between rounds. Compare the saved generation, lamp state, building checksum, player checksums and dresser items. A fresh process moves to the saved cluster without injecting placements. Count a restore only after 32 live actors, 32 ready, 32 correct IDs and 32 matching dresser slots.

## Auditing captures

The local test drivers and raw traces stay outside the distributed plugin. The [audit tool](../tools/endurance.py) reads little-endian unsigned 32-bit samples from these specific drivers. Ordinary benchmark files have a [different format](optimisation.md). The CSV summary contains no memory addresses, asset data or personal saves.

```powershell
python tools/endurance.py End313.bin --blocked --minimum 101
python tools/endurance.py Mix312.bin --mixed --minimum 200
python tools/endurance.py End315.bin --audio --minimum 26
python tools/check_layout.py garden_plus.dat Vapecord --expect-count 32 --buildings
```

The first nine fields are visit and update (or total update and round offset), low 32 game ticks, input accepted, player action, active count, ready count, matching IDs and backed count. Next come model free bytes, aligned model opening and the two aligned graphics openings. Door samples end with stage opening, structure opening, lamp, generation and layout error. Interaction samples end with music state, TV, lamp, powered fans, target item, tile X and Z, turn, pocket item, Display result, player X and Z, grip actor and motion. Heap and backing fields are sampled only at checkpoints.

Timing uses within-block intervals and accounts for timer wrap. Door updates 1–66 are reported separately. The longest entry interval includes layout I/O. No interval straddles a diagnostic block write. Interaction intervals include ordinary input processing and scripted actions. The stereo playback counter measures native state 7. It cannot establish audible quality. The memory counters are game allocator readings, not total process or GPU usage.
