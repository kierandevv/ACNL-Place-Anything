# Indoor behavior checklist

Scope is the latest original and Welcome amiibo releases in each region, offline first. Use the same resident, item word, time and camera for a house reference and an outdoor test. A menu opening, actor appearing or sound flag changing proves only that step. Record visible, audible and saved outcomes separately. Never count an untested item as passing because it shares a class.

## Player actions

| Area | Acceptance checks |
|---|---|
| Pockets | Localized Display, ordinary drop, cancel, wrapped and invalid items, full pockets, reordered slots, touch and buttons, no plugin menu |
| Placement | Facing and diagonal rounding, alternate free space, boundaries, player clearance, native throw, growth, dust, landing sound, input lock and interruption |
| Layout | All rotations of 1×1, 2×1, 2×2, 3×2 and 3×3, occupied cells, table supports and tabletop layers, rugs, wall pieces with a valid support, no floating placements |
| Manipulation | Grab pose, rotate both ways, push, pull, repeated motion, swept clearance, failed action feedback, sound and release, attached items move together |
| Removal | Y from each valid cell, native pickup motion and sound, full pockets, exact custom item, no stray shadow, sound, collision or duplicate |
| World | Terrain, slopes, cliff edges, beach, water, trees, paths, doors, bridges, construction, events, visitors, NPC routes, digging, dropping, watering and camera occlusion |
| Appearance | Outdoor curvature, depth and shadows, time, weather, emissive materials, dynamic light, particles, dyes, patterns, custom textures and rotated models |

## Furniture behavior

| Family | Acceptance checks |
|---|---|
| Chairs, benches, sofas and stools | Allowed entry sides, seat height, multiple seats, occupied seats, sit and stand animations, blocked exits |
| Beds | Both sides, double beds, roll over, wake and exit, occupied halves |
| Dresser, wardrobe and other storage | Same native resident inventory, all tabs, drag, swap, stack, split, cancel, full storage, unlock rules, reserved items reconciled on close |
| Switches and lamps | Initial and saved state, on, off, intermediate states, lights illuminating surroundings, timed reset and simultaneous devices |
| TV | Broadcast schedule, image, tuning and static, sound, multiple receivers, screen-off, day rollover |
| Music players | Native collection, register a record once, select, shuffle, stop, resume, synchronized players, empty library, remove last source, scene change and reload |
| Audio | Placement, pickup, footsteps, movement, switches, doors, loops, instruments, music boxes, clocks and chimes. Compare recorded output, distance, pan, fade, priority, background music and teardown |
| Animated pieces | One-shot and repeating motion, interactions while busy, collision triggers, fans, machines, toys, screens, clocks and timed effects |
| Special actions | Instruments, trash with confirmation, bank, phones, fortune, scripted items, minigames, linked services, unlocks and a clean return to play |
| Display variants | Customization, pattern ownership, tables with supported contents, seasonal changes and items wearing or containing other items. Track non-furniture displays separately |

## Durability and compatibility

1. Check exact inventory ownership before and after each operation, including a changed backing slot, duplicate IDs, full storage and a second resident.
2. Verify unsaved building visits, save and continue, save and quit, cold boot, pickup, power, rotation, position, blocked respawn, edited maps, date changes, interrupted writes and recovery with either file damaged. Verify uninstall and rollback.
3. Compare empty and populated scenes, worst-case resources and repeated transitions. Measure frame time and heap headroom on Old and New 3DS. Bound allocation and stream by distance only after collision, audio and occupied furniture are safe.
4. Verify original indoor behavior, ordinary menus, optional VapeCord functions, unsupported profiles, localizations and graceful refusal during online play. Multiplayer needs a separate synchronization design.
5. Run each item against its applicable checks in the catalog. Repeat on each matched executable and physical hardware. Log build, test inputs, observed result, limitations and regressions. Automated checks cannot certify zero bugs.

## Work order

- [x] R17 baseline for offline EUR WA save, pickup and rebuilding actors.
- [x] Test initial storage transfers, wider seat recognition and a saved fan switch.
- [x] Withdraw the displayed wardrobe through its own menu and verify exactly one saved copy.
- [x] Test both side approaches and rear refusal on a green chair. Test three additional front seats.
- [x] Restore the captain’s seat front exit and exercise both entrances on the box corner sofa. Test one occupied neighboring tile.
- [x] Check the player-house approach with a two-tile table and compare two TV screens with independent power states.
- [x] Exercise both ends of an exotic table with separate upper items, switch the TV and activate the tiger.
- [x] Exercise independent rotation and cold boot on the flat-screen TV and Ayers Rock.
- [x] Slide a two-cell TV, verify a blocked destination and cold boot after the slide.
- [x] Compare [two-cell slide timing and paths](tabletop-audit.md#sliding-two-cell-furniture) on the ranch table for all 20 models.
- [x] Measure [hand height and release](tabletop-audit.md#hand-height-and-release-during-slides) with all 20 two-cell items on the ranch table.
- [x] Separate [native pocket timing from the grip](tabletop-audit.md#grabbing-after-pockets-close). Check hands, feet and early releases without tools.
- [x] Repeat [loaded-table early releases with tools](tabletop-audit.md#sliding-a-loaded-table-with-a-tool-equipped) from both ends of the ranch table. Fix the right-hand twitch.
- [x] Match [equipped independent slides](tabletop-audit.md#sliding-the-tv-independently-with-tools) with both empty-handed grips and the indoor TV travel path.
- [x] Check [adjacent table recovery](recovery.md#adjacent-tables-and-interrupted-saves) with rotated supports, both pickup distances, a blocked group and a damaged layout checksum.
- [x] Check both [saved poses on 53 floor models](recovery.md#cold-starts-for-floor-appliances-and-opening-poses) and compare transition duration for 50.
- [x] Compare [2CD6 wall appliance timing](wall.md#wall-appliance-power-after-a-cold-start) with the room. Check both resting poses, the loop handle and pickup saves.
- [x] Test [66 floor light candidates](recovery.md#neighbouring-floor-lights-across-restarts) in mixed on/off groups. Verify nearest-source selection and persistence.
- [x] Check [16 mounted lights and effects](wall.md#mixed-wall-and-floor-lights-after-restart) with a floor lamp through two switch cycles, cold reloads and pickup.
- [x] Correct [startup switch flags](recovery.md#saved-switch-flags-on-the-first-update) and exercise 136 models through 432 switches and 48 saves.
- [x] Verify [61 powered tabletop models](tabletop-audit.md#powered-items-on-adjacent-tables) across 48 saves, including front-only controls, native parent links and 128 pickups.
- [x] Compare [a two-cell TV on all 115 eligible supports](tabletop-audit.md#a-two-cell-tv-across-different-supports) and match indoor Y pickup order across 40 pocket patterns.
- [x] Verify [pickup interruptions and recovery after an unchanged layout](recovery.md#pickup-interruptions-and-recovery-after-an-unchanged-layout). Keep the current checksum pair across both save paths and repair 16 damaged copies.
- [x] Compare [30 tabletop appliances and two wide TVs](cold-table.md#appliance-poses-and-sound-timing-after-cold-loads) with fresh indoor traces across 80 taps, 40 pickups and 24 outdoor saves. Record one-update cue differences separately.
- [ ] Validate every seat approach and remaining power states. Compare rendered light spill and mixed device effects.
- [x] Trace music initialization, registration, track changes and teardown.
- [x] Observe pickup, hold, switch, both turns, push and pull clip IDs in the EUR WA village.
- [x] Compare the green lamp shade with indoor photos and observe light on the character.
- [x] Select registered songs by touch and buttons, add a record and observe a shuffle transition.
- [x] Check that [shuffle continues after picking up the silent player](selector.md#shuffle-pickup-and-a-second-player) and stops after picking up the active one.
- [x] Keep one playing sequence when a [wardrobe withdrawal](wardrobe.md) removes a tabletop player or its support.
- [ ] Compare gesture timing, hand placement, pickup effects, simultaneous lights and player synchronization against a house.
- [ ] Verify actual audio output independently of emulator speaker volume.
- [ ] Expand shape support, collision and handling. Test each class and its special interactions.
- [ ] Validate recovery, streaming, memory, every title profile and physical devices.

See [progress](plan.md), [test procedure](test.md) and [engine observations](engine.md).
