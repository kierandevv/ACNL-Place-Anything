# Furniture graphics memory

EUR Welcome amiibo 1.5 on muted, offline Azahar with the Old 3DS setting. Only this profile is enabled. [Raw sample summary](graphics.csv) · [Optimisation plan](optimisation.md)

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

## Stress cases and limits

- **Full layout.** Use the R239 layout from the optimisation log. R245 passed repeated pickup and replacement. One automated pickup immediately following simulated door input missed. Two isolated retries at the same coordinate succeeded. R247 restored all 24 after Save and Continue, then Save and Quit and a cold restart. All dresser reservations and eight player checksums passed. The lamp saved on, then off, and switched on after restart. Two house visits and ten distance cycles restored all 24 signatures. Both graphics areas recovered all 172,032 bytes at every distant checkpoint.
- **Mixed group.** Add another paper tiger to the R239 group. With seven older records elsewhere, all 17 nearby pieces fit. R247 alternated ten times between this group and the six near home, including a tabletop piece. The 17-piece group used 114,540 graphics bytes before and after.
- **Fragmentation.** R243 placed eight Alpine Dressers, removed and replaced the second, and admitted a ninth. The model guard refused the tenth. R246 deliberately reduced both graphics areas to 64 KiB in a disposable build. Five dressers fit. Removing the second left only 13,952 and 26,624 aligned bytes. Replacement was refused and the pocket retained the item. Leaving the group restored both heaps completely. Returning restored four dressers and the fifth then fit again.
- **Beyond 24.** R244 used a temporary 32-slot, memory-only layout with saves disabled and the earlier smaller descriptor budget. All 32 ordinary cushions returned after a distance unload and a house visit. Without the overrides, 21 Zen cushions fit and the 22nd found only 94,880 aligned model bytes. A larger production limit still needs a compatible save format, a fresh stage budget and console measurements.

## Reproduction

Use disposable saves, keep the same building overrides, and follow the [test guide](test.md). Use the [benchmark build](optimisation.md#recording-a-performance-run) to inspect both free and aligned graphics space after each stable interval. Compare these with the empty group, repeat pickup at a middle position, then leave the entire area and return. The CSV also includes isolated instrumentation that counted distinct heap addresses. Count each heap once even when 24 pointers refer to it. Used bytes include alignment. Parent columns report the largest aligned block outside the furniture heaps. A ready actor reached native state 2 and 30 matrix updates. These checks cannot certify physical frame delivery, every graphical effect or audio output.
