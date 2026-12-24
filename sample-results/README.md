# Sample results

Real API output for three tracks, with every export format. Sky High was
analysed with version 2026.12.24a, the other two with 2026.12.17c. Only analysis results are included, not audio.

| Folder | Tempo | Key |
|---|---|---|
| [`elektronomia-sky-high/`](elektronomia-sky-high/) | 128 BPM | C minor (5A) |
| [`max-brhon-humanity/`](max-brhon-humanity/) | 110 BPM | F minor (4A) |
| [`nct-rienk-freefall/`](nct-rienk-freefall/) | 174 BPM | F# minor (11A) |

Each folder has `result.json` (the full response) and the exports:
`davinci-resolve-markers.edl`, `markers.csv`, `audacity-labels.txt`,
`youtube-chapters.txt`, `light-cues.json`, `light-cues.csv`,
`beat-colours.csv` and `cues.mid`. Field meanings are in
[`docs/response-format.md`](../docs/response-format.md).

**Changed on 24 December 2026.** Sky High was analysed again. Its drops moved by
up to half a second (the first from 46.74 to 46.98) and its key from Eb major to
C minor. The two keys share the same notes; the analysis chose C minor with low
confidence (0.47), and the chord loop, which starts on C minor in every drop,
supports it. `key_confidence` has a new scale since version 2026.12.23a, so don't
compare it between these files. See the
[changelog](https://gryphome.eu/analysis/changelog).
