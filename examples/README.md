# Examples

Get a free key on [RapidAPI](https://rapidapi.com/AkonkiaAutomata/api/song-structure-analysis)
and set it as `RAPIDAPI_KEY`. Without a key, the Python and JavaScript examples
use the public website endpoint, which allows one free analysis a day.

| File | Run |
|---|---|
| [`curl.sh`](curl.sh) | `RAPIDAPI_KEY=... ./curl.sh song.mp3` |
| [`python/analyze.py`](python/analyze.py) | `pip install -r python/requirements.txt`, then `python python/analyze.py song.mp3 --formats all` |
| [`javascript/analyze.mjs`](javascript/analyze.mjs) | `node javascript/analyze.mjs song.mp3 youtube,edl` (Node 18+) |

The Python one saves `result.json` and every export (EDL, chapters, labels,
light cues, MIDI) into `results/`. Use only audio you have the right to use.
