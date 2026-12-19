# Furniture graphics memory

EUR Welcome amiibo 1.5 on muted, offline Azahar with the Old 3DS setting. The original measurements used this profile. The hardware build also offers a provisional original European game profile. [Raw sample summary](graphics.csv) · [Optimisation plan](optimisation.md)

The [opt-in Hardware32 replacement trials](panel-density.md#balancing-stage-and-graphics-memory) now allow 192 KiB per area above cap 24 on verified profiles with sufficient parent space. The default build and the measurements below retain 168 KiB per area.

## Decision

Pool the available space by physical memory area. Keep individual graphics allocations, materials, model instances and cleanup independent. Native animation, texture quality, lighting and audio settings are unchanged. Leave the resident file and the 24 active slots unchanged.

| Reservation in bytes | R241 baseline | R247 |
|---|---:|---:|
| Furniture graphics | 624,000 | 344,064 |
| Stage metadata for graphics heaps | 48,000 | 35,888 |
| Model heap | 507,904 | 532,480 |
| CPU work blocks in plugin | 70,656 | 70,656 |

The graphics reservation fell by 279,936 bytes (44.9%). The extra 24 KiB for models comes from the stage budget. The graphics savings stay in the two graphics parents. Neither parent can be added to stage free space. The root transfer did not change. In the town with 318 building overrides, the largest stage sample dropped from 116,020 to 103,732 bytes. That leaves 5,428 bytes above the 98,304 guard. Other towns, services and custom models may still reach a limit earlier.

## Evidence and ownership

The local [decompilation](https://github.com/RedShyGuy/acnl-decomp) provides the bank layout in `include/Bs/dBsFtrMgr.h`, `include/Bank/dBank.h` and the allocator in `src/ssys/ma/dVramExpHeap.cpp`. Addresses here come from the verified EUR executable. R241 measured 48 distinct heaps even in an empty area. Each bank requests 20,500 and 5,500 bytes. Only 111,952 of the 624,000 reserved bytes were in use with 24 pieces.

R242 attempted one heap per call site. Its parent check refused setup. The instructions at 0x690310 and 0x6904D0 alternate the physical parents on odd banks. R243 maps each bank and channel to its original parent using parity. At 0x69043C and 0x6905DC the first bank creates two native VramExpHeaps. Subsequent banks borrow the heap belonging to their physical parent. Calls outside the town creation loop use native arguments. Before the native destruction loop at 0x690F40, clear only matching borrowed pointers for the owning manager. The first bank destroys each heap once. The host tests cover all partial lengths, foreign pointers, swapped order and exact admission boundaries.

R245 increased metadata to allow a hole before every live allocation and a final tail. A native 1,000-byte heap descriptor budget allows 15 blocks after the 640-byte header. Each shared heap reserves 721 descriptors at 24 bytes each plus the header. On placement or restore, require 22,420 aligned bytes in **each** area per new or pending actor, including 15 alignment allowances of 128 bytes on top of the larger native request. Preserve the separate 96,000-byte model check. No live block moves. The optional recorder samples graphics space at the end of a window. Normal play pays for the admission check only when requesting a model.

## Duplicate resource investigation

R245 sampled block addresses, sizes and 32-bit fingerprints in the two native used lists. The 20 ordinary cushions produced 20 matching 3,120-byte blocks and 20 matching 768-byte blocks at distinct addresses. Picking up one cushion removed just its two blocks. The remaining 54 fingerprints were unchanged and replacement restored the count to 56. Matching samples do not prove immutability or identify texture data. The loader modifies graphics-file state during setup, and ResourceSet cleanup runs per owner. The game also has its own common furniture resource loader. Assigning two actors the same raw pointers would let one owner's cleanup invalidate the other. A future content cache would need a verified immutable resource boundary, ownership through the last draw, and separate tests for customisation, power, animation and destruction order. This build deliberately shares only allocator capacity.

## Memory and fragmentation follow-up

The R266 baseline in the 128-record disposable town used the original 532,480-byte model heap. The fixture replaced the in-memory records and their dresser reservations with a controlled group. Nine identical Alpine Dressers left 75,008 bytes free. Removing the second record freed 50,800 more bytes, but only 72,864 bytes were contiguous at 4 KiB alignment. Recreating the ninth stalled at eight live actors. The missing piece stayed backed in storage.

A separate comparison used first fit and smallest fit on the same native heap. Start with eight dressers, remove records 2 and 7, fill one opening with a cushion, replace the other dresser, then add a ninth piece. Both policies left 76,960 aligned model bytes. The standard build keeps its original search order. A later [Hardware32 comparison](hardware32.md#fragmentation-follow-up) found an improvement with mixed fan and cushion replacements.

R267 tried moving the two CPU descriptor heaps into spare space in the existing offline NetHeap. The [native graphics allocator](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/ssys/ma/dVramExpHeap.cpp) accepts separate parents for graphics and bookkeeping. Only the latter changes. A 32 KiB increase in the stage model heap fits inside the previous 35,888-byte metadata budget. The test restored the ninth dresser and admitted a tenth. Both graphics areas stayed at 168 KiB. No change to the startup heap split, audio allocations, model content, per-request allowance or saved layout.

### Selection and lifetime

Choose the descriptor parent before building the first game bank. Only the offline town can use the split. Require the expected startup allocation, a normal-memory address, the expected expandable heap type and size, a 96 KiB aligned opening in NetHeap and a contiguous stage block of at least 552 KiB plus 4 KiB. The 96 KiB threshold budgets 36 KiB for the two children including overhead and 60 KiB for headroom. This is an engineering margin, not a guarantee about future service allocations. If the checks fail, keep descriptors on the stage and the model heap at 520 KiB. Check that the selected parent is still installed before each graphics heap is created.

Each native graphics heap owns and destroys its own descriptor heap. The GPU storage parent, alternating bank order and borrowed-pointer cleanup are unchanged. Never free NetHeap itself. Repeat selection on each return to town. The game retains its original private allocations indoors.

| Active ceiling | Slots budgeted for metadata | Both descriptor heaps | Reduction from 35,888 B |
|---|---:|---:|---:|
| 12 | 14 | 21,488 B | 14,400 B |
| 16 | 18 | 27,248 B | 8,640 B |
| 24 | 24 | 35,888 B | 0 B |

Reserve metadata for at least 14 slots, including two additional slots above the configured limit when possible, capped at 24. Keep the original 15 descriptors per slot, a possible gap before each live allocation and one tail. The extra model capacity consumes available memory inside the existing root allocation. It is not a reduction in total live memory.

### Azahar verification

[101 settled samples](memory.csv) from separate muted EUR Welcome amiibo 1.5 sessions. The driver seeded dresser-backed records in a disposable town and sampled native heaps. Cross-check each live count against actors in state 2 with at least 30 matrix updates. Exclude samples while the scene is loading. Aligned values are largest 4 KiB-aligned openings, in bytes. The initial network samples in R266 are blank because that probe only accepted device-memory addresses. These are emulator tests. No fixture or instrumentation ships with the regular plugin.

| Run and checkpoints | Result |
|---|---|
| R266, 1–5 | Original heap. Nine dressers initially, eight after middle removal, still eight on replacement. All ten requested records remained backed. |
| R266, 10–16 and 20–26 | First fit and smallest fit mixed replacement comparison. Both recovered 532,312 free model bytes after unload. |
| R267, 1–5 and 10–16 | Split trial. Nine, eight, nine, then ten dressers. Two middle replacements restored all twelve pieces of the mixed group. |
| R267, 20–27 | At 23 Zen cushions the aligned opening fell to 87,056. Removing two left the same opening, so replacement remained blocked. The ordinary cushion group returned to 24 after removing and replacing every other record. |
| R268, 1–5 and 10–41 | Old 3DS emulation, cap 12. Ten dressers. Four house returns restored twelve mixed pieces each time. Twelve of 24 ordinary cushions active at the cap. |
| R269, 1–12 | Forced the availability input to 98,303 bytes on the first town load. The 520 KiB fallback retained all ten reservations. A house return with the real reading selected the 552 KiB heap and all ten rendered. |
| R269, 20–27 | At the 24-piece emulator ceiling, 24 ordinary cushions and 23 of 24 Zen cushions rendered in separate trials. One Zen cushion remained backed without an actor. |
| R270, 1–28 | New 3DS emulation, cap 16. Ten dressers. Three house returns restored 16 of 24 ordinary cushions on each approach. |
| R270, 50–57 | Cleared one test pocket, used Y on a middle dresser and selected Display to replace it. The pocket went from 7FFE to 2DE7 and back to 7FFE. Display on a tenth succeeded. The eleventh stayed in pockets with only 53,408 aligned model bytes available. |

Each of the seven hardware-profile house returns started with 100,536 aligned bytes available in NetHeap before the new child allocations. After setup the Old profile retained 80,056 aligned bytes and the New profile retained 71,864. The full 24-slot allocation left 63,672. Unloading the groups recovered 565,080 free model bytes in the expanded configuration. Different heap addresses changed the aligned opening. Neither a fixed actor count nor total free bytes alone predicts success. Verify on physical systems before raising the defaults. [Manual checks](test.md#memory-pressure-and-replacement)

## Stress cases and limits

- **Full layout.** Use the R239 layout from the optimisation log. R245 passed repeated pickup and replacement. One automated pickup immediately following simulated door input missed. Two isolated retries at the same coordinate succeeded. R247 restored all 24 after Save and Continue, then Save and Quit and a cold restart. All dresser reservations and eight player checksums passed. The lamp saved on, then off, and switched on after restart. Two house visits and ten distance cycles restored all 24 signatures. Both graphics areas recovered all 172,032 bytes at every distant checkpoint.
- **Mixed group.** Add another paper tiger to the R239 group. With seven older records elsewhere, all 17 nearby pieces fit. R247 alternated ten times between this group and the six near home, including a tabletop piece. The 17-piece group used 114,540 graphics bytes before and after.
- **Fragmentation.** R243 placed eight Alpine Dressers, removed and replaced the second, and admitted a ninth. The model guard refused the tenth. R246 deliberately reduced both graphics areas to 64 KiB in a disposable build. Five dressers fit. Removing the second left only 13,952 and 26,624 aligned bytes. Replacement was refused and the pocket retained the item. Leaving the group restored both heaps completely. Returning restored four dressers and the fifth then fit again.
- **Beyond 24.** R244 used a temporary 32-slot, memory-only layout with saves disabled and the earlier smaller descriptor budget. All 32 ordinary cushions returned after a distance unload and a house visit. Without the overrides, 21 Zen cushions fit and the 22nd found only 94,880 aligned model bytes. A larger production limit still needs a compatible save format, a fresh stage budget and console measurements.

## Reproduction

Use disposable saves, keep the same building overrides, and follow the [test guide](test.md). Use the [benchmark build](optimisation.md#recording-a-performance-run) to inspect both free and aligned graphics space after each stable interval. Compare these with the empty group, repeat pickup at a middle position, then leave the entire area and return. The CSV also includes isolated instrumentation that counted distinct heap addresses. Count each heap once even when 24 pointers refer to it. Used bytes include alignment. Parent columns report the largest aligned block outside the furniture heaps. A ready actor reached native state 2 and 30 matrix updates. These checks cannot certify physical frame delivery, every graphical effect or audio output.
