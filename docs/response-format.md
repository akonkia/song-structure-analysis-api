# Response format (`structure.v1`)

All times are **seconds from the start of the file**. Values marked 0–1 are
relative to the track itself, not absolute. A full example is
[`sample-results/elektronomia-sky-high/result.json`](../sample-results/elektronomia-sky-high/result.json).

## Top level

| Field | What it is |
|---|---|
| `meta` | Schema and analyser version, notes |
| `track` | Whole-track values: tempo, key, meter, loudness, mood, genre |
| `sections` | The song's parts, in order |
| `events` | Moments: drops, build-up starts, bass or vocals coming in |
| `bars`, `beats`, `tatums` | The timing grid |
| `segments` | Always empty (kept for compatibility with Spotify's shape) |
| `vocals` | Where singing is heard (beta) |
| `colours` | A colour palette and a colour per beat, for lighting |
| `energy_curve` | Energy, bass, novelty and vocals, one value per beat |
| `exports` | The formats you asked for with `?formats=` (MIDI is base64, see `exports_encoding`) |

Leave out `colours` and `energy_curve` with `?curve=false` for a smaller response.

## `track`

| Field | Example | Notes |
|---|---|---|
| `duration` | `236.309` | |
| `tempo`, `tempo_confidence` | `127.998`, `0.8` | BPM |
| `tempo_alternative` | `63.999` | the half or double reading, when a track could be heard either way |
| `key`, `mode` | `0`, `0` | pitch class 0 = C … 11 = B; mode 1 = major, 0 = minor |
| `key_name`, `mode_name`, `camelot` | `"C"`, `"minor"`, `"5A"` | Camelot wheel code for harmonic mixing |
| `time_signature`, `time_signature_confidence` | `4`, `0.83` | 4 or 3 |
| `loudness` | `-11.6` | estimated from energy, not measured in dB |
| `end_of_fade_in`, `start_of_fade_out` | `0.578`, `221.362` | |
| `num_drops` | `4` | |
| `vocal_share` | `0.069` | share of the track with singing (beta) |
| `music_type` | `{"type": "electronic", "confidence": 0.93}` | electronic, song, instrumental or spoken; picks the section names in `part` |
| `mood` | `{"label": "exciting", "second": "happy"}` | guess, beta |
| `genre` | `{"label": "electronic", "confidence": 0.87, "top": [{"label": "electronic", "share": 0.562}, …]}` | guess, beta |

## `sections[]`

| Field | Example | Notes |
|---|---|---|
| `start`, `end`, `duration` | `46.984`, `76.985`, `30.0` | |
| `label` | `"drop"` | intro, groove, buildup, drop, breakdown, outro, pause |
| `part` | `"drop"` | the same section named for the music type: verse, chorus, bridge… for songs |
| `repeat` | `"D"` | sections with the same letter sound alike |
| `energy`, `relative_energy` | `0.877`, `0.992` | 0–1 |
| `bass`, `high`, `onset` | `0.757`, `0.786`, `0.498` | 0–1: low end, brightness, how busy the rhythm is |
| `trend`, `trend_slope` | `"steady"`, `0.072` | rising, falling or steady |
| `vocals`, `vocal_share`, `vocal_confidence` | `false`, `0.0`, `0.223` | beta |
| `first_bar`, `num_bars`, `start_beat`, `num_beats` | `25`, `16`, `99`, `64` | indexes into `bars` and `beats` |
| `confidence`, `loudness`, `tempo`, `key`, `mode`, `time_signature` (+ confidences) | | Spotify-compatible fields; tempo, key and meter repeat the track values |

## `events[]`

`{"type": "drop", "start": 46.984, "section": 3, "strength": 0.97}`

Types: `drop`, `pre_drop` (the silence or dip right before a drop),
`buildup_start`, `breakdown_start`, `outro_start`, `bass_in`, `vocals_in`,
`vocals_out`. Some carry an `end`.

## `bars[]`, `beats[]`, `tatums[]`

`{"start": 0.578, "duration": 0.469, "confidence": 0.9}`. Bars also have
`section`, the index of the section they belong to.

## `vocals`

`{"available": true, "status": "beta", "segments": [{"start": 99.954, "end": 105.579, "confidence": 0.132}]}`

## `colours`

A palette chosen from the track's mood, and for every beat `t`, a list of
colours (one per light, `lanes` of them), a brightness `level` (0–1) and a
`white` amount. `?palette=` picks another palette; `?level=baked` multiplies
brightness into the colours for fixtures without a dimmer.

## `energy_curve`

Parallel lists, one value per beat: `t`, `energy`, `bass`, `novelty`
(how much the sound is changing) and `vocals`.
