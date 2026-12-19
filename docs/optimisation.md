# Outdoor furniture optimisation

Target the original 3DS first. Preserve the native models, textures, lighting, animation cadence, collision, audio, pocket workflow and saved items. The limit is the highest density that passes the same checks on the target device. A higher configured slot count alone does not qualify.

See [active density measurements](density.md) for the 16, 20, 24 and 32 actor trials and the revised descriptor budget above 24.

The [dense panel experiment](panel-density.md) tests reusing the former stage opening for a second model heap. The additional heap is restricted to dedicated Azahar builds.

See [Hardware32](hardware32.md) for the physical test candidate and the repeated building route.

The [allocation comparison](hardware32.md#fragmentation-follow-up) measures in-place recovery after replacing six heavy items. It keeps the native request size and changes the search order for the experimental model pool.

[Heavy layouts](heavy.md) test a larger model allocation under the existing root budget. Check the town structure reserve and fallback before attributing a refusal to fragmentation.

## Baseline and constraints

EUR Welcome amiibo 1.5, commit 0662c0c. Six active slots, 24 saved records per resident. Each slot reserves 96,000 bytes for a model and 2,944 for work at town creation, plus allocator overhead and graphics resources. Six cost 593,664 bytes before overhead. At eight the lower bound is 791,552, at twelve 1,187,328. The 38-entry town table limits indices. It does not tell us how much memory is available.

The Alpine Dresser (2DE7) failed at three active slots. The previous aligned sample was 0x3990 bytes. The fourth through sixth requests require 0x18000 contiguous bytes at 4096 alignment. A menu, restore or music request can encounter different free space. Never count space inside a child heap twice. Keep the offline-only guard, graphics startup reserve, audio capacity and original heap sum until replacements have evidence. Do not move GPU buffers to arbitrary plugin memory.

## Work order and acceptance

1. **Measure.** Record game revision, scene, layout, item order, enabled services and build. Check current guards against the executable. Log total free and largest aligned bytes for the stage, sound and each model bank at empty, one, three, four and six, after pickup, after walking away and returning. Separate an allocation failure from a density refusal. Reproduce the dresser case and include a pressured town. Compare repeated visits for a downward trend.
2. **Remove routine work.** Count the operations performed on ordinary models, idle input, moving actors and restore attempts. Filter unrelated callbacks early. Preserve actor identity, table ownership and teardown checks. Avoid repeating unsuccessful probes every few frames. Keep file writes and timing probes outside normal rendering. Regression tests must cover non-furniture models, recycled addresses, failed requests and room resets.
3. **Recover space.** Identify the owner of each large allocation. Inspect sound allocations after all waves and sequences load, during playback and after teardown. Compare model slack for small, large, animated, customised and tabletop pieces. Prefer reclaiming demonstrated unused space over reducing quality. Keep room for late allocations, VRAM and alignment. Reproduce a fourth dresser placement without disabling checks. Reject any change that trades missing audio or models for capacity.
4. **Increase density in isolated builds.** Try seven then eight, then increments based on the measured margin. Inspect the native bank table, pool buffers, slot masks, density guard, restore order, child indices, effect instances and teardown before each step. Keep the saved format independent of the active cap. If fixed banks cannot fit, investigate smaller banks only with per-item upper bounds and fallback to a full bank before allocation. Sharing requires immutable resource ownership and independent animation, palette, audio and destruction. Never share an actor or mutable model.
5. **Stress and compare.** Repeat a fixed route at zero, one, three, six and each candidate cap. Include lamps, table with four children, TV, stereo, clock, seating, large animated items and duplicate models. Test the next refusal, pickup, replacement, held pushes, camera movement, both streaming boundaries, ten building returns and a 30-minute walk. On disposable saves test both save paths and cold boot. Verify the same records, state, pocket and dresser counts and checksums. Check indoor return, optional VapeCord features, transitions and minigames. Any loss, crash, visible pop, timing or sound regression blocks promotion.
6. **Hardware gate.** Verify the latest original EUR executable separately before enabling hardware. Compare unmodified and modified runs on Old then New 3DS with the same camera route. Collect frame intervals in a bounded buffer, export after the run. Report median, p95, p99, frames over 50 ms and 100 ms, scene load time, heap minima and both graphics pools. Target the native ~33.4 ms cadence during play with no sustained drops or new long stalls. Compare transitions separately. Require three repeated runs, no allocation failures, no monotonic leak and a playable recovery path. Reduce the candidate cap on failure. Retest each region independently.

## Reproduction

Use the local checks in [README](../README.md) and the [indoor checklist](parity.md). Keep diagnostic builds and fake inventory fixtures in isolated profiles. Emulated ticks describe game timing only. They cannot certify console performance. Keep the regular build on the last verified settings until the next candidate passes.

## EUR Welcome amiibo results, R224–R233

All captures used isolated Azahar profiles, muted and offline, with the Old 3DS setting. The candidate ceiling is **12**, conditional on both memory checks. Each object, including every tabletop item, still has its own actor, model instance, animation, materials, graphics allocations and sound state. The indoor path keeps its original allocation sizes. The root memory split, sound banks, textures, load distances, save format and 24-record layout are unchanged.

### What blocked the fourth item

The regular profile logged the error on an Alpine Dresser at three of six. Its last sampled stage block was 14,736 bytes. In the controlled A/B comparison, copying the 318 building model overrides under `romfs/Strc` into the same disposable profile reproduced the refusal. The fourth item remained in pocket 12. That comparison isolates the effect of the override set, without attributing it to one particular model. The 96 KiB check remains in place.

| Trial | Configuration | Largest stage block in bytes | Result |
|---|---|---:|---|
| R225 | Six fixed banks, original town graphics | 99,748 | Six restored |
| R227 | Six fixed banks, overrides | 18,448 | Three restored, fourth dresser refused |
| R226 | Six slots sharing 448 KiB, original graphics | 218,532 | Six restored and a house return |
| R228 | Seven shared, original graphics | 214,436 | Seven, distance unload and return |
| R229 | Eight shared, overrides | 124,212 | Eight, ninth refused, pocket full refusal, successful pickup and replacement |
| R230 | Eight shared, original graphics | 210,340 | Six saved pieces ready after each of ten house returns |
| R231 | Twelve shared, overrides | 103,732 | Twelve ready, two further placements refused, distance return and three house visits |
| R232 | Ten shared, original graphics | 198,052 | Eight Alpine Dressers, model guard refused a ninth |
| R233 | Twelve shared, overrides | 103,732 | Extended route below |

The R233 pressure sample leaves 5,428 bytes above the 98,304-byte stage safeguard. Different buildings, events, services or graphics packs can still trigger it. The sound extension's outer heap had only 16 bytes free. The inner sound buffer had about 23 KiB between cursors in the original sample. Leave both untouched. The two graphics parent heaps showed minimum sampled aligned blocks of 1,148,927 and 568,575 bytes on the extended route. These readings describe two emulated graphics heaps. Device-wide free VRAM remains unknown.

### Why pooling works here

With no actors, each original 96,000-byte native model heap reported 95,832 bytes free. Six loaded pieces consumed 176,088 bytes in those heaps together. Empty banks could not lend that unused space to their neighbours or to the stage. The R231–R233 model pool is a single locked native expandable heap of 458,752 bytes. Compared with the six-slot build this saves 117,248 bytes of model reservation. Twelve work blocks take 35,328 bytes. The combined model and work reservation drops from 593,664 to 494,080 bytes, saving 99,584 bytes before graphics descriptors, alignment and allocator overhead.

Evidence comes from the EUR instruction checks in [verify.py](../tools/verify.py), the local decompilation of `BsFtrMgr`, `BankTable` and `WorkPool`, and the paired Azahar captures. The local REA provider did not support the raw ARM image. The EUR call at `0x690324` creates a heap through the allocator at bank offset 4, with a 20-byte stride. Bind the first allocator to the shared heap and validate the parent, sequence and empty heap fields before lending the pointer. At `0x690EA4`, before the destruction loop at `0x690F30`, clear only echoes of the same pointer for that manager. The first allocator retains sole destruction responsibility. The original finalizer handles both graphics heaps per bank. The host suite checks ownership, mismatched pointers and manager reuse. At this point all 40 hook sites had matching runtime and offline guards.

Admission requires at least 96,000 contiguous aligned model bytes for the new request plus the same allowance for each actor without a first matrix. From the fourth active piece, require the stage reserve as well. Failed manual requests keep the pocket item. Restores keep their backing dresser records. Recheck after moving away or freeing space. A record that cannot currently load may remain invisible.

R232 measured 50,608 aligned bytes after eight dressers. Picking up the last one let the eighth return. Removing an earlier one left 102,912 bytes total and still just 50,608 contiguous. The refusal kept the dresser. Walking more than eleven tiles away from the entire group unloaded all seven. Returning restored seven, with 99,760 contiguous bytes, and the eighth then fitted. Do not move live models to compact memory.

### Work per update

- Resolve a furniture pointer by its 2,944-byte pool block, then check the active trace, setup state and complete item word. A different allocation pattern falls back to scanning. The lookup resets on scene change and rebinds on reuse.
- Skip the 44-byte identity hash on idle ownership comparisons. Verify identity before any resulting mutation. Drop stale light categories on removal and skip atomic event exchanges when the report queue is empty.
- Through R233, keep the ordinary placement scan. When the 19-tile count would refuse a placement, intersect per-axis masks to see if a single position can keep the conflicting anchors together. This costs 184 bytes of temporary masks only on the crowded path. Table children follow their support. Compare against 256 brute-force layouts and the exact 22-tile span boundary on the host. The active slot limit still applies.

### Mixed group and extended route

Use three desktop TVs (2F28), two green lamps (2A28), three paper tigers (2BA3), one Alpine Dresser (2DE7), two candles (2C7C) and one fan (2C7B). Start with TV, lamp, tiger and dresser. Use clear level tiles. The test layout occupied parts of columns 38–44 and rows 27–31. Check that the next request leaves the item in pockets. A ready sample requires actor state 2 and at least 30 model updates. Readiness alone cannot certify visuals, collision or sound.

R233 used accelerated playback and temporary position changes between test areas, with short directional walks at the dense area. The repeated section ran for over 55,000 input polls, roughly 30 minutes of game time. It included ten house visits and 35 passes through empty, six-piece, partial and twelve-piece areas. On every pass the empty sample recovered 458,584 free model bytes and the twelve-piece group returned twice, including after movement. The largest aligned stage sample stayed at 103,732 bytes. One early post-door sample had four of six pieces, missing the table and its child. All 35 subsequent six-piece checkpoints passed. The exact cause of the early delay remains open. This route does not substitute for a continuous walk on a console.

[R231](capacity.csv) measured 180 uninterrupted stationary input intervals at each density of 0, 1, 3, 6, 8, 10 and 12. Each median and p95 was 33.426 ms and no sample exceeded 50 ms. R233 recorded 72 complete twelve-piece windows during the queued run (12,960 intervals, windows 9–113 of the capture filtered by count, excluding the command driver's file polling before and after). Median and p95 were 33.426 ms, p99 was 33.543 ms and 37 intervals exceeded 100 ms. The test driver performs synchronous captures at checkpoints. Attribution of the slow intervals requires a clean recording. Including the driver outside the queue raised the twelve-piece p95 to 116.991 ms. Do not use those samples to estimate frame rate in normal play.

### Save and restart, R234

A separate disposable profile started with seven older placements. The mixed group brought that to 19 records. Save and Continue wrote generation 16 and restored the twelve nearby models. Switch the lamp at (39,27) off, then Save and Quit. Generation 17 contained that lamp with power 1 (off). After restarting Azahar and approaching the group, all twelve item IDs, coordinates, orientations and layers matched the pre-save sample. Each reported ready state and at least 30 model updates. The first A press on the lamp switched it from 0 to 1, the reverse of the pre-save action. All 19 dresser reservations and eight player checksums passed both audits.

The isolated driver supplied test items and simulated START through VapeCord's controller check. The regular plugin excludes these controls. The test saves and building models stay outside the repository. Use the normal speed limit while testing. A title-screen failure in one uncapped test occurred before the furniture manager became active.

### R235–R239 • fitting more nearby models

R239 is an offline EUR Welcome amiibo 1.5 emulator trial. The 24-record resident file and the eight-tile load and eleven-tile retention distances are unchanged. All 24 records can now be active. There is no fixed count per acre. Model and stage limits still apply.

| Trial | Slots | Observed result |
|---|---:|---|
| R235 | 16 | With CPU work moved and a 464 KiB model heap, 14 mixed pieces fit. The next request found 93,344 aligned bytes. |
| R236 | 16 | A 496 KiB heap fit 16 mixed pieces. All returned after leaving the area and two house visits. |
| R237 | 20 | 12 polka-dot stools fit. The slot count alone cannot predict model costs. |
| R238 | 24 | 24 cushions (2D42) with the town overrides returned after three house visits. Without overrides, 20 Zen cushions (3012) fit. These capacity probes started with empty in-memory layouts and skipped saves. |
| R239 | 24 | With overrides, 16 mixed pieces fit and the next paper tiger stayed in pockets. Without overrides, nine Alpine Dressers fit. The tenth stayed in pockets. Both groups returned after distance unloading. |

The R239 mixed case adds three paper tigers and a candle to the twelve above. With eight dressers, remove the second at (40,27) and replace it immediately. The largest aligned block remained 98,976 bytes after pickup, sufficient for the 96,000-byte check. The ninth left 49,824. Fragmentation can still prevent further placements. No live graphics resource is relocated.

**Memory accounting.** R239 adds 48 KiB to the offline device transfer compared with R233. The original root sum is unchanged. R238 left 99,636 aligned stage bytes with the building overrides, only 1,332 above the guard. R239 measured 116,020 at the mixed group. This extra margin costs space in the offline network allocation. Keep network play disabled. The model heap uses 507,904 bytes. The plugin reserves 70,656 bytes for 24 CPU blocks, aligned to 32 bytes. Together they cost 578,560 bytes before other plugin data, graphics descriptors and heap overhead. That is 84,480 more than R233 and 15,104 less than six fixed banks. The sound budget, original model allowance, graphics paths and stage guard stay intact.

**Ownership.** Guard the work initializer call at 0x690278, the stride and empty-pool path in 0x693BAC and the conditional release at 0x690FB8. Only the verified town build can bind the static buffer. Ask the native initializer for zero blocks to compute the stride and reset its bitmap. Require a clean pool and 2,944-byte stride. Check the exact buffer again before placement. Clear the plugin-owned reference before native teardown so the game skips freeing it. Other rooms use the original allocator. The executable verifier and runtime check 41 hooks.

**Per-update work.** Publish and retire a record index with each actor. Iterate set bits in slot order for ownership checks, streaming and light updates. Reset the index on scene changes. The full native occupancy check still runs before admission. Since active slots equal resident records, the previous overlapping-area check could never reject an otherwise valid placement. A compile-time assertion requires review if the two limits diverge. A full resident layout now reports that reason first.

### R239 • full layout and timing

All ten house trips returned to six older pieces near home, including a tabletop item, then to the 16-piece mixed group. Stage space stayed at 116,020 aligned bytes at the group. The two sampled graphics parent heaps had 992,895 and 414,335 aligned bytes there, down from 1,148,927 and 567,423 at twelve in R231. Extra native graphics reservations still have a cost.

The normal-speed disposable profile used a fresh layout with the building overrides. Place TV, green lamp, paper tiger and Alpine Dresser across row 25 at x = 38, 39, 40 and 43. The dresser occupies the adjacent tile at 44, so the cushion there stayed in pockets. Place 20 cushions on the remaining clear tiles across rows 25, 27, 29, 31 and 33. Three further attempts reported **Outdoor layout full** and retained the item. The 24 actors returned after a distance unload. Save and Continue wrote generation 1. An early sample caught only the first actor. All 24 eventually matched their previous IDs, positions, rotations and layers with state 2 and 30 model updates. Switch the lamp at (39,25) off and Save and Quit. Generation 2 recorded power 1. Both generations passed all 24 dresser checks and eight player checksums.

[Interval samples](capacity.csv) include the ten complete stationary mixed-group windows during queued visits (zero-based windows 286 through 313 in steps of three in the cumulative lab file) and five stationary full-layout windows during a queued hold (5 through 9 in the fresh file). Both measured 33.426 ms median and p95 with no interval over 50 ms. The mixed run used accelerated emulation. Full-layout windows 2–4 covering transitions and driver activity also contained 78 intervals over 50 ms, four over 100 ms. After the mixed queue ended, file polling coincided with a 66.852 ms p95. Neither the steady samples nor those spikes establish console frame delivery.

### R240 • faster streaming

Keep the 12-update idle poll and the same memory checks. After a successful unload or restore, check the next piece three eligible input updates later. Delay again for 12 after a blocked or unsuccessful scan. Only one actor changes per scan. A clear 24-piece batch now spaces its first and last requests 69 eligible updates apart instead of 276. This excludes startup, interruptions and the native work after each request.

Cold boot the R239 generation 2 save. All 24 actor signatures matched the pre-save group. Pressing A on the saved lamp produced the reverse switch transition (0 to 1). Five distance cycles showed zero actors at the distant checkpoint and all 24 in state 2 at 85 updates after returning. At that point 16–19 had completed 30 model updates. All 24 passed that stricter check at 145. Three house visits and another 20 distance cycles restored the same full set. The latter used a 122-update return checkpoint. Picking up the last cushion returned it to pockets. Display restored the 24th piece and the matching layout. The mixed test repeated three house visits and eight switches between the 16-piece group and the older six-piece group with its tabletop item. These tests used accelerated, muted Azahar copies with controlled position changes. R240 changed the polling schedule after the R239 saves. The interval measurements above belong to R239.

### R241–R247 • graphics memory

See [graphics allocation and test results](graphics.md) and the [sample data](graphics.csv). The current 24-slot build uses two 168 KiB graphics heaps, a 520 KiB model arena and the existing CPU work pool. The graphics heaps retain the original alternating memory areas. Tests reached 17 mixed pieces and a full 24-piece layout. The larger slot probe did not change the installed limit.

### R248–R252 • streaming and storage

[Phase 2](streaming.md) separates 180 saved records from the native actor and graphics budgets. The 24 active slots, stage reserve, graphics heaps and model allowance remain unchanged.

### CPU and frame pacing

R261 used a separate muted EUR Welcome amiibo 1.5 profile at 100% speed. The driver buffered 1,440 input samples and wrote them after the route. No diagnostic disk polling during the route. It measured the plugin callbacks with the game tick clock, including their native calls. The game clock measures emulated work and cadence. It cannot establish physical GPU frame delivery.

The first stationary 24-piece window averaged 95.3 microseconds per update in model callbacks, 23.2 in ownership checks and 18.0 in lighting. The overlapping offline checks averaged 30.6 microseconds in total. Do not add nested timings. Empty, eight-piece and both 24-piece windows had a 33.426 ms median. The next checks compare identical windows, all camera-relative transforms and restoration counts on the same town.

#### What changed

- The native village curve copies the pivot X directly and bends Y/Z around the camera. Cache 16 curve frames by exact pivot Y and Z. Clear the mask when the camera depth or any of the six curve inputs changes and reset on room changes. The 928-byte cache contains no model or actor pointers. Each actor still applies its current orientation, scale and animation. Other stages retain the native path.
- R263 recomputed every cache hit independently on the game thread. All 19,679 hits out of 20,328 matrix calls matched the native 48-byte frame byte for byte. This run used accelerated emulation for correctness only. It is excluded from timing comparisons.
- The regional address lookup in the player count helper scanned hundreds of entries per offline check. Resolve those two addresses once using VapeCord. Read the live game pointer and online count on every check. No network state or inventory ownership is cached.
- Skip light selection only if the visual set is empty, the light is off and its fade has finished. Keep the native update. Count occupied actors directly from the same 38-entry table used by the existing registration check. Continue checking the pool owner, pending actors and model, stage and graphics budgets before admitting an item.
- [Streaming](streaming.md) uses two record masks (48 bytes) in place of a 180-byte list and a four-byte count. A full registry skips the ordinary pool scan. A potential [replacement checks stage headroom](streaming.md#stage-pressure-after-loading) first. The parent scan visits tabletop slots only.

#### Route results

[Timing windows in CSV](cpu.csv) use the game tick rate of 268,123,480 Hz. The diagnostic timed modelMatrix, reconcile, restoreVillage, walkArrival, lightUpdate, musicUpdate and walkToSeat from entry to return. Per-update values include zero when a callback was skipped. The separate inTown column overlaps those functions and is excluded from the sum. R261 is the baseline at 7628ae6. R262 tried curve reuse, light skips, pool checks and a temporary early exit for villagers. R264 retained the original guard order for villagers, cached the regional addresses and added the streaming masks.

| Mean microseconds per update over the full route | R261 | R264 |
|---|---:|---:|
| Model transforms | 56.11 | 46.81 |
| Active ownership | 18.72 | 8.67 |
| Streaming | 23.43 | 18.74 |
| Villager routes | 4.00 | 2.54 |
| Lighting | 17.53 | 3.94 |
| Music and seat contact | 2.14 | 2.14 |
| Total sampled callbacks | 121.93 | 82.84 |

The measured callbacks saved about 39 microseconds per update (32%). At 24 pieces the first stationary window went from 143.65 to 106.16 microseconds. Villagers were autonomous. Their work varied across runs, including an increase in the first dense window. The aggregate change is specific to this route. It does not imply a 32% frame rate improvement.

One run per build, 1,439 complete intervals each. Median, p95 and p99 were 33.426 ms throughout the full runs. No interval exceeded 50 ms. The longest interval was 33.545 ms before and 33.531 ms after. The baseline already met the game's cadence. R264 maintained it. No claim about wall-clock speed, GPU presentation or console power draw follows from this comparison.

To reproduce the route in a disposable copy, start stationary at (2096,2144) with no nearby actors. At sample 180 move to (1328,974) beside the 24-piece cluster. Apply north and south stick input for 45 updates each starting at sample 480. Move to the eight-piece group at (2736,1744) at 600, return to the first cluster at 960, then go home at 1260. Check active and ready counts separately. All three runs reached 24 ready at 235, eight at 663, 24 again at 1023 and zero at 1332. The diagnostic used position changes to stress streaming. The normal build contains no position driver or callback timers. The optional benchmark below collects stable-count intervals separately.

R265 repeated the byte comparison with player actions in a second diagnostic run. The final checkpoint recorded 41,316 hits with zero differences. Both lamp switch requests succeeded. A conversation interrupted the first movement sequence. Discard the affected inputs. After a house return, two cushion pickups, pocket Display of a ranch table and TV, an independent TV turn, push, denied push, pull and pickup succeeded. The tabletop shrink and pocket handles appeared at player frames 4 and 23. The table turned, pulled one tile and pushed back. All 127 remaining placements were backed at the last checkpoint. This run had diagnostic file traffic and does not contribute timing data.

### R266 onward • model capacity and fragmentation

[Graphics and model allocation results](graphics.md#memory-and-fragmentation-follow-up) cover the descriptor split, hardware ceilings and fallback. The admission checks still require 96,000 aligned model bytes per pending request and retain the stage and graphics margins. Keep individual resources separate. Do not compact live objects. When testing higher actor counts, recompute the descriptor upper bound and measure both the model and offline heap, including teardown.

### Outstanding acceptance checks

Repeat recordings without the automation driver. Check sustained movement, lighting and sound together, other towns, repeatedly customised models, occupied seats and simultaneous services. Measure allocations during streaming and compare rendered frames on hardware. The emulator-only profile remains guarded. No physical capacity or universal frame rate is established.

### Recording a performance run

Use `./build.ps1 -Benchmark` for a separate `local/Benchmark.3gx`. The ordinary build checks that the recorder is absent. In a disposable profile, use the diagnostic as the only active plugin. Do not enable the separate matrix logger. Record the route, revision, camera, frame limit and overrides. The recorder appends completed 180-interval windows to `sdmc/Vapecord/FurnitureBench.bin`. Keep separate captures for different settings. Run `python tools/benchmark.py path/to/FurnitureBench.bin` for CSV. A partial window is rejected. Sampling measures intervals between local game input updates at a stable active count. It excludes menus and does not measure GPU presentation, audio quality or every room transition.

The game thread stores a 768-byte APB2 window. The reader also accepts 752-byte APB1 windows, leaving the new columns blank. The a_free and b_free columns count total bytes free inside each furniture graphics heap. The a_aligned and b_aligned columns give the largest contiguous block available at 128-byte alignment. A large gap between free and aligned bytes suggests fragmentation. The plugin callback writes it after collection. The collector uses no inventory injection. An uncapped disposable clone once failed during title startup at PC zero with LR 004D553C before town setup. A speed-limited retry reached town. This result does not establish a cause. Keep speed-limited cold starts in regression testing.
