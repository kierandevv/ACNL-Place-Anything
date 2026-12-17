# Power and tabletop restoration

The game now attaches saved tabletop items and applies saved switch states during the opening circle. No new setting is required. A chair, lamp or tabletop item still needs a valid placement and matching dresser reservation. Display from pockets retains the normal throw.

## What changed

The original restore code waited for the support to receive 30 model updates and waited for player control to reconcile saved power. A dark lamp could show its lit shade and a table could appear empty. Even when the last item was requested early, the loading flag could clear before its first transform arrived.

- After the first transform a stationary support can accept its saved children. The existing actor identity, native state, footprint, eligibility and attachment checks still apply. Repair a missing reciprocal link only if the child already identifies the correct parent.
- Continue processing saved states through the door action even after the spawn queue empties. Check the resident and item reservation before acting. Inventory changes and actor retirement stay on the regular input path.
- Start the village light scan during this same guarded window. A pending saved-off lamp stays excluded from light selection. Other lit items can still win the nearest-light search. Preserve authored lighting, the existing single point light, native material updates and fade.
- Restore a stationary actor's power on its first initialized update. The fan still spins down and the washer still uses its native transition. Wait for the room loading flag to clear before requesting a saved song. Keep the 30-update requirement for interactive actions and pocket throws. An early reach may start as before.
- The work uses the existing live slots. There are no additional furniture models, lights, save fields or per-frame heap allocations.

## Azahar results

[Per-visit measurements](restoration.csv) use EUR Welcome amiibo 1.5, offline, muted, with the Hardware32 limit set to 32. Each profile used a separate save copy with version 5 placements and matching dresser entries. A and B had furniture by the house. C and D used a diagnostic move to a clear cluster on entry. B used Old 3DS emulation, the others used New. The speed limit was 1000%. All update numbers below start at the first local outdoor player update. Player input resumed at update 66 in the baseline.

| Milestone | Before, R320 | Same saves, R321 |
|---|---:|---:|
| Last tabletop link, A | 36 | 8 |
| Last tabletop link, B | 33 | 8 |
| Last tabletop link, C and D | 36 | 4 |
| All models drawing, C and D | 36 | 12–13 |
| All requested power states correct, all profiles | 66 | 8–13 |
| Point light first enabled, B and D | 24 | 5 |

A and C had a ranch table with a candle, festive candle, oil lamp and birthday cake. B and D had a rotated two-cell flat-screen TV plus two candles. Each featured a floor lamp, a fan and a desktop TV. C and D also had a stereo and cushions. R322 reversed the fan and TV settings and kept the floor lamp off. In B and D a lit candle still activated the light. Captures at updates 11, 20, 50 and 115 showed the dark shade during the opening circle and the candle lit when exposed. The capture process wrote screenshots synchronously, so exclude R322 from performance comparisons.

### Repeated transitions

R324 repeated the R323 route after code cleanup. In A and B, replace the four tabletop objects with a metronome, bread box, laptop and candle. Use a washer and TV with VCR on the ground. A requests the first saved state and B the second. C and D retain the 32-piece R322 setups. Each profile made one cold entry, ten house returns and ten distance trips. Move out at update 82, check unload at 230, move back at 233 and check the cluster at 400. The last entry stays in place.

All **44 entries** and **40 distance returns** passed. All tabletop links were present by update 8. The last native power or pose settled by update 16. Both dark profiles had zero enabled point-light samples and zero light strength throughout the run. The lit profiles enabled the light at update 5. The two stereos reached native playback state 7 by update 39. Every distance unload cleared the source, actors and light. Every distance return restored links within eight updates of repositioning. Full actor readiness after a distance return took up to 64 updates. A sudden long-distance jump can still reveal streamed models.

The CSV reports the first update with the expected count of drawing models, reciprocal tabletop links, correct power or pose states, and actors with 30 matrix updates in native state 2. Blank entries denote an absent light, an unmeasured or absent stereo, or a route without that distance trip. The longest post-input interval in R324 was under 46 ms in simulated time. These are game-thread observations. They cannot prove perfect presentation on every rendered frame, physical 3DS timing or audible quality.

### Saved changes

R325 used the native A interaction on the two laptops, oil lamp and two-cell TV, then Save and Quit in each profile. Cold boots restored the laptops in opposite states on the standard 24-slot build (R326) and the oil lamp and TV on Hardware32. In each save only the intended placement record changed. Every item ID, shelf, coordinate, support and rotation matched the previous layout. All player and building checksums passed. The lit oil lamp retained its flame state without becoming a point-light source.
