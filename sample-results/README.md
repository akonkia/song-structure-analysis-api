# Sample results

Real API output (analyser version 2026.12.17c) for three tracks, with every
export format. Only analysis results are included, not audio.

| Folder | Tempo | Key |
|---|---|---|
| [`elektronomia-sky-high/`](elektronomia-sky-high/) | 128 BPM | Eb major (5B) |
| [`max-brhon-humanity/`](max-brhon-humanity/) | 110 BPM | F minor (4A) |
| [`nct-rienk-freefall/`](nct-rienk-freefall/) | 174 BPM | F# minor (11A) |

Each folder has `result.json` (the full response) and the exports:
`davinci-resolve-markers.edl`, `markers.csv`, `audacity-labels.txt`,
`youtube-chapters.txt`, `light-cues.json`, `light-cues.csv`,
`beat-colours.csv` and `cues.mid`. Field meanings are in
[`docs/response-format.md`](../docs/response-format.md).

**Drop times in Sky High.** These files show version 2026.12.17c. Since version
[2026.12.24a](https://gryphome.eu/analysis/changelog#analyser-24a) the beats in
this track are corrected by half a beat in places, and the drops are at 46.98,
99.49, 144.49 and 191.36 seconds (in these files: 46.74, 99.47, 144.50 and
190.89). A new analysis of the same song gives the corrected times.
