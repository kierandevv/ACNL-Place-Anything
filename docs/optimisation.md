# Outdoor furniture optimisation

Target the original 3DS first. Preserve the native models, textures, lighting, animation cadence, collision, audio, pocket workflow and saved items. The limit is the highest density that passes the same checks on the target device. A higher configured slot count alone does not qualify.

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

The final pressure sample leaves 5,428 bytes above the 98,304-byte stage safeguard. Different buildings, events, services or graphics packs can still trigger it. The sound extension's outer heap had only 16 bytes free. The inner sound buffer had about 23 KiB between cursors in the original sample. Leave both untouched. The two graphics parent heaps showed minimum sampled aligned blocks of 1,148,927 and 568,575 bytes on the extended route. These readings describe two emulated graphics heaps. Device-wide free VRAM remains unknown.

### Why pooling works here

With no actors, each original 96,000-byte native model heap reported 95,832 bytes free. Six loaded pieces consumed 176,088 bytes in those heaps together. Empty banks could not lend that unused space to their neighbours or to the stage. The new model pool is a single locked native expandable heap of 458,752 bytes. Compared with the six-slot build this saves 117,248 bytes of model reservation. Twelve work blocks take 35,328 bytes. The combined model and work reservation drops from 593,664 to 494,080 bytes, saving 99,584 bytes before graphics descriptors, alignment and allocator overhead.

Evidence comes from the EUR instruction checks in [verify.py](../tools/verify.py), the local decompilation of `BsFtrMgr`, `BankTable` and `WorkPool`, and the paired Azahar captures. The local REA provider did not support the raw ARM image. The EUR call at `0x690324` creates a heap through the allocator at bank offset 4, with a 20-byte stride. Bind the first allocator to the shared heap and validate the parent, sequence and empty heap fields before lending the pointer. At `0x690EA4`, before the destruction loop at `0x690F30`, clear only echoes of the same pointer for that manager. The first allocator retains sole destruction responsibility. The original finalizer handles both graphics heaps per bank. The host suite checks ownership, mismatched pointers and manager reuse. All 40 hook sites have matching runtime and offline guards.

Admission requires at least 96,000 contiguous aligned model bytes for the new request plus the same allowance for each actor without a first matrix. From the fourth active piece, require the stage reserve as well. Failed manual requests keep the pocket item. Restores keep their backing dresser records. Recheck after moving away or freeing space. A record that cannot currently load may remain invisible.

R232 measured 50,608 aligned bytes after eight dressers. Picking up the last one let the eighth return. Removing an earlier one left 102,912 bytes total and still just 50,608 contiguous. The refusal kept the dresser. Walking more than eleven tiles away from the entire group unloaded all seven. Returning restored seven, with 99,760 contiguous bytes, and the eighth then fitted. Do not move live models to compact memory.

### Work per update

- Resolve a furniture pointer by its 2,944-byte pool block, then check the active trace, setup state and complete item word. A different allocation pattern falls back to scanning. The lookup resets on scene change and rebinds on reuse.
- Skip the 44-byte identity hash on idle ownership comparisons. Verify identity before any resulting mutation. Drop stale light categories on removal and skip atomic event exchanges when the report queue is empty.
- Keep the ordinary placement scan. When the 19-tile count would refuse a placement, intersect per-axis masks to see if a single position can keep the conflicting anchors together. This costs 184 bytes of temporary masks only on the crowded path. Table children follow their support. Compare against 256 brute-force layouts and the exact 22-tile span boundary on the host. The active slot limit still applies.

### Mixed group and extended route

Use three desktop TVs (2F28), two green lamps (2A28), three paper tigers (2BA3), one Alpine Dresser (2DE7), two candles (2C7C) and one fan (2C7B). Start with TV, lamp, tiger and dresser. Use clear level tiles. The test layout occupied parts of columns 38–44 and rows 27–31. Check that the next request leaves the item in pockets. A ready sample requires actor state 2 and at least 30 model updates. Readiness alone cannot certify visuals, collision or sound.

R233 used accelerated playback and temporary position changes between test areas, with short directional walks at the dense area. The repeated section ran for over 55,000 input polls, roughly 30 minutes of game time. It included ten house visits and 35 passes through empty, six-piece, partial and twelve-piece areas. On every pass the empty sample recovered 458,584 free model bytes and the twelve-piece group returned twice, including after movement. The largest aligned stage sample stayed at 103,732 bytes. One early post-door sample had four of six pieces, missing the table and its child. All 35 subsequent six-piece checkpoints passed. The exact cause of the early delay remains open. This route does not substitute for a continuous walk on a console.

[R231](capacity.csv) measured 180 uninterrupted stationary input intervals at each density of 0, 1, 3, 6, 8, 10 and 12. Each median and p95 was 33.426 ms and no sample exceeded 50 ms. R233 recorded 72 complete twelve-piece windows during the queued run (12,960 intervals, windows 9–113 of the capture filtered by count, excluding the command driver's file polling before and after). Median and p95 were 33.426 ms, p99 was 33.543 ms and 37 intervals exceeded 100 ms. The test driver performs synchronous captures at checkpoints. Attribution of the slow intervals requires a clean recording. Including the driver outside the queue raised the twelve-piece p95 to 116.991 ms. Do not use those samples to estimate frame rate in normal play.

### Save and restart, R234

A separate disposable profile started with seven older placements. The mixed group brought that to 19 records. Save and Continue wrote generation 16 and restored the twelve nearby models. Switch the lamp at (39,27) off, then Save and Quit. Generation 17 contained that lamp with power 1 (off). After restarting Azahar and approaching the group, all twelve item IDs, coordinates, orientations and layers matched the pre-save sample. Each reported ready state and at least 30 model updates. The first A press on the lamp switched it from 0 to 1, the reverse of the pre-save action. All 19 dresser reservations and eight player checksums passed both audits.

The isolated driver supplied test items and simulated START through VapeCord's controller check. The regular plugin excludes these controls. The test saves and building models stay outside the repository. Use the normal speed limit while testing. A title-screen failure in one uncapped test occurred before the furniture manager became active.

### Outstanding acceptance checks

Repeat recordings without the automation driver. Check sustained movement, lighting and sound together, other towns, repeatedly customised models, occupied seats, simultaneous services and a full 24-record game save. Measure allocations during streaming and compare rendered frames on hardware. The emulator-only profile remains guarded. No physical capacity or universal frame rate is established.

### Recording a performance run

Use `./build.ps1 -Benchmark` for a separate `local/Benchmark.3gx`. The ordinary build checks that the recorder is absent. In a disposable profile, use the diagnostic as the only active plugin. Do not enable the separate matrix logger. Record the route, revision, camera, frame limit and overrides. The recorder appends completed 180-interval windows to `sdmc/Vapecord/FurnitureBench.bin`. Keep separate captures for different settings. Run `python tools/benchmark.py path/to/FurnitureBench.bin` for CSV. A partial window is rejected. Sampling measures intervals between local game input updates at a stable active count. It excludes menus and does not measure GPU presentation, audio quality or every room transition.

The game thread stores a 752-byte window. The plugin callback writes it after collection. The collector uses no inventory injection. An uncapped disposable clone once failed during title startup at PC zero with LR 004D553C before town setup. A speed-limited retry reached town. This result does not establish a cause. Keep speed-limited cold starts in regression testing.
