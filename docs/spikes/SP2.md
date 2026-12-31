# SP2 findings: music (2026-12-31)

**Outcome: use Beat This! for beats and downbeats, plus our own section finder. Do not use All-In-One or madmom.** The owner agreed with the chosen song parts by ear, but has not confirmed the individual beats.

## Licences
| Tool | Licence | Usable in the product? |
|---|---|---|
| [Beat This!](https://github.com/CPJKU/beat_this) code | MIT | Yes. The repository doesn't state separate terms for the weights |
| [All-In-One](https://github.com/mir-aidj/all-in-one) code | MIT, but it needs madmom | No, because of madmom |
| [madmom](https://github.com/CPJKU/madmom/blob/main/LICENSE) models | CC BY-NC-SA 4.0, non-commercial | No, unless reelmaker stays non-commercial or the authors agree |

Beat This! was run without its optional madmom post-processing (`dbn=False`).

## Results
3 songs were supplied, not the 5 planned, so the pass marks (counts out of 5) can't be fully judged.

| Song | Length | BPM | Beats per bar | Irregular beat gaps | Large vs small model agree | CPU, large / small model |
|---|---|---|---|---|---|---|
| House remix | 178s | 125.0 | 4 throughout | 0 | 99.7% | 8.1s / 4.7s |
| Mid-tempo song | 150s | 90.9 | 4, two bars of 3 | 2 | 100% | 8.3s / 4.7s |
| Instrumental | 141s | 93.7 | mixed 4 and 2 | 16 | 95.4% | 6.0s / 3.4s |

- Speed passes easily: under 10s a song on 4 CPUs against a 2 minute limit. Peak memory was 540 MB.
- The instrumental is the weak case. A third of its bars come out as 2 beats, so its downbeats may be wrong.
- The section finder compares timbre and loudness bar by bar and always lands on a downbeat. It found 3 to 5 changes a song in under 0.1s. It gives no names such as "chorus".

## Consequences
- Accepted by the owner as [ADR-0026](../adr/0026-own-section-finder.md): the section finder replaces All-In-One, and sections have no names.
- The engine should tolerate songs whose bars are unreliable, by falling back to beats.

## Extra: skipping a slow intro
The owner asked how a reel avoids a slow song start. A first automatic picker scores every downbeat by loudness over the next 60s, a strong opening, and starting on a section change.

| Song | First 10s vs the loud parts | Automatic pick |
|---|---|---|
| House remix | 10 dB quieter | 1:27 to 2:27 |
| Mid-tempo song | 20 dB quieter | 0:25 to 1:25 |
| Instrumental | 13 dB quieter | 0:52 to 1:52 |

All three picks start on a detected section change. The owner listened and would have chosen the same parts, plus some other sections, which led to [ADR-0024](../adr/0024-choose-song-section-first.md).
