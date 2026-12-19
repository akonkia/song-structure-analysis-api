<p align="center"><img src="images/logo.png" width="96" alt=""></p>

# Song Structure Analysis API

**Find the intro, build-ups, drops, breakdowns and outro of any song**, with
tempo, key, time signature, every bar and beat, vocals and energy. Then export
markers straight to DaVinci Resolve, Audacity, YouTube chapters, light cues or MIDI.

<p align="center">
  <a href="https://gryphome.eu/analysis/"><b>Try it free in your browser</b></a> ·
  <a href="https://rapidapi.com/AkonkiaAutomata/api/song-structure-analysis"><b>Get an API key on RapidAPI</b></a> ·
  <a href="https://gryphome.eu/analysis/mcp"><b>Use it from Claude (MCP)</b></a> ·
  <a href="sample-results/"><b>See real results</b></a>
</p>

![Analysis of Elektronomia – Sky High: sections, drops and energy curve](images/result-sky-high.jpg)

| Where | Link |
|---|---|
| 🌐 **Website** | https://gryphome.eu/analysis/ — upload a track, one free analysis a day, no sign-up |
| 🔑 **API** | https://rapidapi.com/AkonkiaAutomata/api/song-structure-analysis — free plan with 30 analyses a month |
| 🤖 **AI agents** | https://gryphome.eu/analysis/mcp — one-line MCP install for Claude, Cursor and others |
| 📄 **Docs** | [Response format](docs/response-format.md) · [Moving from Spotify](docs/spotify-migration.md) · [OpenAPI spec](openapi.json) |
| 📝 **Changelog** | https://gryphome.eu/analysis/changelog — every API and analyser version, with the versioning policy |
| 🎵 **Results** | [Three real analyses with every export](sample-results/) |
| 📚 **Guides** | [Spotify's audio analysis is closed](https://gryphome.eu/analysis/guides/spotify-audio-analysis-closed) · [Alternatives compared](https://gryphome.eu/analysis/guides/spotify-audio-analysis-alternatives) · [Find the drop](https://gryphome.eu/analysis/guides/find-the-drop-in-a-song) · [All guides](https://gryphome.eu/analysis/guides/) |
| 🎬 **Videos** | [NIKAVOX on YouTube](https://www.youtube.com/@NIKAVOX): physics simulations driven by the analysis |

This repository has **usage examples, real results and the MCP adapter**. The
analysis itself runs as a hosted service; its code is not in this repository.

## See it in action

Videos from the [NIKAVOX](https://www.youtube.com/@NIKAVOX) YouTube channel,
where the analysis drives physics simulations:

| [![How a machine learns to listen](https://i.ytimg.com/vi/RzK3Rpt12aE/mqdefault.jpg)](https://www.youtube.com/watch?v=RzK3Rpt12aE) | [![Sky High marble race](https://i.ytimg.com/vi/8JlbqeA9Koo/mqdefault.jpg)](https://www.youtube.com/watch?v=8JlbqeA9Koo) | [![Max Brhon – Humanity marble race](https://i.ytimg.com/vi/8jDtvr-KXmk/mqdefault.jpg)](https://www.youtube.com/watch?v=8jDtvr-KXmk) |
|---|---|---|
| **How a machine learns to listen**: rhythm, energy, brightness, voice and harmony, behind the scenes | **Sky High**: every buildup and drop comes from the [analysis of this track](sample-results/elektronomia-sky-high/) | **Max Brhon – Humanity**: sections and drops steer the race; [its full result](sample-results/max-brhon-humanity/) |

## Contents

| Folder | What's inside |
|---|---|
| [`examples/`](examples/) | `curl`, Python and JavaScript (Node) clients you can copy |
| [`sample-results/`](sample-results/) | Full API results for three tracks, plus every export format |
| [`docs/spotify-migration.md`](docs/spotify-migration.md) | Moving off Spotify's closed audio-analysis endpoint |
| [`docs/response-format.md`](docs/response-format.md) | What every field in the result means |
| [`mcp-server/`](mcp-server/) | MCP server so Claude, Cursor and other agents can analyse songs |
| [`openapi.json`](openapi.json) | OpenAPI 3 description of the API |

## Quick start

```bash
curl -X POST "https://song-structure-analysis.p.rapidapi.com/v1/analyze?formats=youtube" \
  -H "X-RapidAPI-Key: YOUR_KEY" \
  -H "X-RapidAPI-Host: song-structure-analysis.p.rapidapi.com" \
  -F file=@song.mp3
```

Get a key from the free plan on [RapidAPI](https://rapidapi.com/AkonkiaAutomata/api/song-structure-analysis).
An analysis takes about 30–50 seconds. If the queue is busy you get **202** and
a `job.status_url` to poll every 10 seconds; the examples below handle that.

Files up to 40 MB and 6 minutes: MP3, WAV, FLAC, OGG, M4A, AAC, AIFF.

## What you get back

A shortened result for *Elektronomia – Sky High* (the full one is in
[`sample-results/elektronomia-sky-high/result.json`](sample-results/elektronomia-sky-high/result.json)):

```json
{
  "track": {"duration": 236.309, "tempo": 127.994, "tempo_confidence": 0.8, "key": 3, "mode": 1, "key_name": "Eb", "mode_name": "major", "camelot": "5B", "time_signature": 4, "loudness": -11.8, "num_drops": 4},
  "sections": [
    {"start": 0.0, "duration": 14.861, "label": "intro", "energy": 0.465, "vocals": false},
    {"start": 30.348, "duration": 16.393, "label": "buildup", "trend": "rising"},
    {"start": 46.742, "duration": 30.534, "label": "drop", "energy": 0.869}
  ],
  "events": [ {"type": "drop", "start": 46.742, "strength": 0.97} ],
  "bars":  [ {"start": 0.418, "duration": 1.811, "confidence": 0.8} ],
  "beats": [ {"start": 0.418, "duration": 0.441, "confidence": 0.9} ]
}
```

| Track | Tempo | Key | Sections |
|---|---|---|---|
| [Elektronomia – Sky High](sample-results/elektronomia-sky-high/) | 128 BPM | Eb major (5B) | intro, groove, 4 × build-up → drop, breakdown, outro |
| [Max Brhon – Humanity](sample-results/max-brhon-humanity/) | 110 BPM | F minor (4A) | intro, 2 × build-up → drop, breakdown, outro |
| [NCT & Rienk – Freefall](sample-results/nct-rienk-freefall/) | 174 BPM | F# minor (11A) | intro, groove, drop, breakdowns, build-up, drop, outro |

## Export formats

Ask for them with `?formats=edl,youtube,...` (or `formats=all`); they come back
in `exports`. Each sample-results folder has every one:

| `formats=` | File | For |
|---|---|---|
| `edl` | `davinci-resolve-markers.edl` | DaVinci Resolve timeline markers |
| `csv` | `markers.csv` | Spreadsheets, Premiere and other editors |
| `audacity` | `audacity-labels.txt` | Audacity label track |
| `youtube` | `youtube-chapters.txt` | Paste into a YouTube description |
| `lights` / `lights_csv` | `light-cues.json` / `.csv` | Light cues per section and drop |
| `colours` | `beat-colours.csv` | A colour per beat from the mood of the track |
| `midi` | `cues.mid` | MIDI cues for controllers and lighting desks |

## Coming from Spotify's audio analysis?

Background and options: [what changed at Spotify](https://gryphome.eu/analysis/guides/spotify-audio-analysis-closed) and [how the alternatives compare](https://gryphome.eu/analysis/guides/spotify-audio-analysis-alternatives).

Spotify closed its Audio Analysis endpoint to new apps in late 2024. This API
returns the same core fields with the same names (`track`, `bars`, `beats`,
`tatums`, `sections`), worked out from the audio file, so it also works for
unreleased tracks and your own mixes. See
[`docs/spotify-migration.md`](docs/spotify-migration.md) for what matches and
what doesn't.

## Plans

| | Price | Analyses |
|---|---|---|
| Website | free | 1 a day, no sign-up |
| API Basic | $0 / month | 30 a month |
| API Pro | $9 / month | 100 a month, then $0.10 each; first in the queue at busy times |

Uploaded audio is deleted after 1 hour; results are kept for 24 hours.
[Terms of use](https://gryphome.eu/analysis/terms).

## Feedback

Wrong drop, a missing format, an idea? Open an issue here, use the form on
the [website](https://gryphome.eu/analysis/#feedback), or send
`POST /v1/feedback` from your code.

## Licence

The examples and the MCP server in this repository are MIT-licensed (see
[LICENSE](LICENSE)). The sample results are provided as examples of the API's
output. The analysis service is used under its own
[terms](https://gryphome.eu/analysis/terms). The audio analysis uses
[Essentia](https://essentia.upf.edu/) (AGPL-3.0); the source of the build used
is available at https://gryphome.eu/analysis/source.

*Not affiliated with or endorsed by Spotify. The example tracks are by
their respective artists; only analysis results, not audio, are included here.*
