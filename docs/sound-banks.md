# Washer sounds and instrument notes

## What changed

R396 measured both voice handles while opening and closing furniture. The washer switches worked but their lid sounds stopped after the first update. Bank 1529, including waves 40–48 of archive 2245, belongs to the indoor group. The same bank supplies the closing cue for 303A.

There were 11,668 bytes left in sound heap 4 after the clock update. The two TV heaps each need to accommodate program changes. The largest TV group in the local archive occupies 128,960 bytes before accounting for overhead in a 131,072-byte heap. A reading on a quiet channel is a poor guide to what another channel needs.

The sound worker now reads three shared sequences into a 45,152-byte aligned plugin buffer. These commands run on the CPU. Each sequence registers a small token on the stage sound heap. On teardown its callback submits the CPU range to the game's own audio disposal queue. The compact sample archive stays in device memory, preserving the original wave files and bank indices. Five slices total 66,048 bytes. The four banks and the wave archive share one stage allocation.

R399 measured 2,420 free bytes after setup. This is a tight margin. Do not infer space for another sound bank. The device reservation and both TV heaps stayed unchanged. No files are generated from the player's archive for distribution. A sequence failing identity or allocation checks falls back to the native sequence loader. A failed sample allocation leaves those effects unavailable.

## Paired tests on EUR Welcome amiibo 1.5

- [Appliances and opening furniture](appliances.csv) covers the 50 floor models in classes 8–10. The baseline is R396. R401 replaced 303A, 3082, 2E57, 2E50, 2C40 and 2C41 using a clear room approach at X 272, Z 431. An earlier attempt at Z 271 targeted existing room furniture and was excluded. At the original approach the large 303A could not be placed indoors. The final comparison checks both switch transitions and return to pockets.
- In R399 the first or second handle was live for 200 updates on 2C40 and 199 on 2C41 in both scenes. R401 saw a one-update difference on 2C40. R399 also checked a clock, the metronome and three receivers after moving the command buffers.
- R400 alternated the optional VapeCord move feature in two emulator profiles with 32 records. Each registered the new banks seven times and submitted 18 sequence disposals across six returns. Both restored 32 nearby pieces in each streaming cycle. The last away sample retained 32 backed records. Neither log showed unmapped reads or invalid DSP rates.
- [Instrument tests](instruments.csv) sample the note voice at audio +0xA4. The ordinary furniture handles did not identify these notes in R396. R397 established the separate handle path. R402 repeated all 35 floor instruments after the memory change. A live voice cannot establish correct pitch, loudness or physical speaker output.

Run the [receiver protocol](receivers.md#reproduction) with `--group appliances` or `--group instruments`. For class 8 sample state +0x83C and for 9 and 10 use +0x834. For instruments record +0xA4 in column 5. Require two rising edges at updates 2 and 192. The adjacent word is not a second note. Keep raw pointers local.
