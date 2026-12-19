# Moving off Spotify's audio-analysis endpoint

On 27 November 2024 Spotify closed `GET /v1/audio-analysis/{id}` (and Audio
Features) to new apps and to apps without an approved quota extension. Calls
now return **403**. It is not a token problem, and there is no replacement
endpoint.

This API returns the core of the same response, with the same field names and
units, worked out from the audio file itself.

## What changes in your code

Before:

```http
GET https://api.spotify.com/v1/audio-analysis/{id}
Authorization: Bearer <token>
```

Now you upload the audio:

```bash
curl -X POST https://song-structure-analysis.p.rapidapi.com/v1/analyze \
  -H "X-RapidAPI-Key: YOUR_KEY" \
  -H "X-RapidAPI-Host: song-structure-analysis.p.rapidapi.com" \
  -F file=@song.mp3
```

The result has `track`, `bars`, `beats`, `tatums` and `sections` at the top
level, so code that reads Spotify's result usually works unchanged. If the
queue is busy, the API answers `202` with a `job.status_url` to poll; see
[`examples/python/analyze.py`](../examples/python/analyze.py).

## Field by field

| Spotify field | Here | Notes |
|---|---|---|
| `track.duration`, `tempo`, `tempo_confidence` | same | also `tempo_alternative`: the half or double reading |
| `track.key`, `key_confidence`, `mode`, `mode_confidence` | same | also `key_name`, `mode_name`, `camelot` |
| `track.time_signature`, `time_signature_confidence` | same | 4/4 or 3/4 |
| `track.loudness` | same name | estimated from energy, not measured in dB |
| `track.end_of_fade_in`, `start_of_fade_out` | same | |
| `bars[]`, `beats[]`, `tatums[]`: `start`, `duration`, `confidence` | same | bars also carry `section` |
| `sections[]`: `start`, `duration`, `confidence`, `loudness` | same | |
| `sections[]`: `tempo`, `key`, `mode`, `time_signature` and confidences | same names | repeat the whole-track values; key changes inside a song are not detected |
| `segments[]` (pitches, timbre) | always empty | not provided |
| `track.codestring`, `echoprintstring`, `synchstring`, `rhythmstring` | not provided | |
| `track.num_samples`, `sample_md5`, `analysis_sample_rate`, … | not provided | |
| Audio Features: danceability, valence, acousticness, … | not provided | a different, closed Spotify endpoint |

## What you get that Spotify didn't give

- `sections[].label`: intro, groove, buildup, drop, breakdown, outro; and
  `sections[].part`: the same section named for the kind of music (verse,
  chorus, bridge for songs)
- `events[]`: drops, the silence before a drop, build-up and breakdown starts,
  bass and vocals coming in or out
- Vocals per section and as time ranges (beta), energy and trend per section
- Ready-made exports: DaVinci Resolve EDL, Audacity labels, YouTube chapters,
  CSV, light cues, beat colours, MIDI

## A drop-in helper

If your code calls a `get_audio_analysis(track_id)` function, swap it for one
that takes a file path. [`examples/python/analyze.py`](../examples/python/analyze.py)
has `audio_analysis(path)`, which returns the result as a dict like Spotify's.

```python
from analyze import audio_analysis

analysis = audio_analysis("song.mp3")
for section in analysis["sections"]:
    print(section["start"], section["label"], section["loudness"])
```

*Not affiliated with or endorsed by Spotify. Spotify is a trademark of Spotify AB.*
