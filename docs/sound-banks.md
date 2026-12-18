# Furniture sounds and instrument notes

## Washer and clock allocation history

R396 measured both voice handles while opening and closing furniture. The washer switches worked but their lid sounds stopped after the first update. Bank 1529, including waves 40–48 of archive 2245, belongs to the indoor group. The same bank supplies the closing cue for 303A.

There were 11,668 bytes left in sound heap 4 after the clock update. The two TV heaps each need to accommodate program changes. The largest TV group in the local archive occupies 128,960 bytes before accounting for overhead in a 131,072-byte heap. A reading on a quiet channel is a poor guide to what another channel needs.

In R399 the sound worker read three shared sequences into a 45,152-byte aligned plugin buffer. These commands run on the CPU. Each sequence registers a small token on the stage sound heap. On teardown its callback submits the CPU range to the game's own audio disposal queue. The compact sample archive stays in device memory, preserving the original wave files and bank indices. Five slices total 66,048 bytes. The four banks and the wave archive share one stage allocation.

R399 measured 2,420 free bytes after setup. This is a tight margin. Do not infer space for another sound bank. The device reservation and both TV heaps stayed unchanged. No files are generated from the player's archive for distribution. A sequence failing identity or allocation checks falls back to the native sequence loader. A failed sample allocation leaves those effects unavailable.

## Paired tests on EUR Welcome amiibo 1.5

- [Appliances and opening furniture](appliances.csv) covers the 50 floor models in classes 8–10. The baseline is R396. R401 replaced 303A, 3082, 2E57, 2E50, 2C40 and 2C41 using a clear room approach at X 272, Z 431. An earlier attempt at Z 271 targeted existing room furniture and was excluded. At the original approach the large 303A could not be placed indoors. The final comparison checks both switch transitions and return to pockets.
- In R399 the first or second handle was live for 200 updates on 2C40 and 199 on 2C41 in both scenes. R401 saw a one-update difference on 2C40. R399 also checked a clock, the metronome and three receivers after moving the command buffers.
- R400 alternated the optional VapeCord move feature in two emulator profiles with 32 records. Each registered the new banks seven times and submitted 18 sequence disposals across six returns. Both restored 32 nearby pieces in each streaming cycle. The last away sample retained 32 backed records. Neither log showed unmapped reads or invalid DSP rates.
- [Instrument tests](instruments.csv) sample the note voice at audio +0xA4. The ordinary furniture handles did not identify these notes in R396. R397 established the separate handle path. R402 repeated all 35 floor instruments after the memory change. A live voice cannot establish correct pitch, loudness or physical speaker output.

Run the [receiver protocol](receivers.md#reproduction) with `--group appliances` or `--group instruments`. For class 8 sample state +0x83C and for 9 and 10 use +0x834. For instruments record +0xA4 in column 5. Require two rising edges at updates 2 and 192. The adjacent word is not a second note. Keep raw pointers local.

## Switch effects and the village sound budget

R403 found three mismatched player sequences and twelve short-lived effects among the 136 floor switches in classes 2, 6, 7, 61 and 63. A handle can appear briefly even when the sample bank is missing. For example, candle 2C7C went quiet after two active samples outdoors compared with 34 in the house. The [warming action](engine.md#warming-hands-and-releasing-a-switch) has a separate cause.

R411 tried banks 1536, 1628 and 1629 alongside the existing four. The R411 wave set preserved indices 40–53 and 57–61. The worker reads 103,072 bytes for the seven banks and original waves together. There is no resampling. To fit them, group 6 keeps its first embedded sequence and moves the next 27 command streams (files 673–699) to 41,632 bytes of additional aligned plugin memory. This costs CPU-addressable memory even when no furniture is playing. Both TV heap reservations stay unchanged. R411 measured 6,964 bytes free in outdoor sound heap 4 on the test route.

The worker borrows the first shared command buffer as scratch before the three shared loads. Check the group prefix and sequence bytes against the supported archive before allocating. Publish the 27 CPU addresses first, then let the original group loader register the remaining entries. A fourth token submits this range for disposal on scene change. Keep the standard group path when validation fails. Extra samples can then be unavailable. The host archive test checks the full directory, retained file contents, command boundaries, moved dependency list and rejection of altered data.

R413 repeated [all 136 switches](switches.csv) using the [two-tap protocol](receivers.md#reproduction) with `--group switches`. Place at X 272, Z 400 in the house and stand at Z 431. All 136 returned to pockets and matched player clip and switch transitions. In each scene 107 models had active handles. On the twelve previously short cases, the new activity counts differed by at most one update. Across the full set there were 12 cached cue discrepancies and 15 activity duration differences. The largest gaps were six updates each on 2D66 and 2FF5. These remain audible comparison targets. The reader now flags loss of more than half the reference activity for review even if the handle briefly existed.

R414 alternated VapeCord Move Furniture during six house returns on each of two isolated profiles (Old and New 3DS emulation). All seven entries per profile registered the wave archive, seven bank addresses and 27 command streams with sequence headers in the expected CPU range. Each profile recorded 24 disposal callbacks. On the six nearby samples all 32 records had matching IDs and ready actors. The final distant sample kept 32 backed records and no resident actors. Neither log showed unmapped accesses or invalid audio rates. These muted tests do not establish audible mix or console stability.

See the [record player bank expansion and switch regression](stereo-mix.md#sound-heap-and-switch-regression) for the current wave set, command storage and repeated house returns.
