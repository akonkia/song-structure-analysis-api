# Song Structure Analysis MCP server

<!-- mcp-name: io.github.akonkia/song-structure-analysis -->

Gives Claude, Cursor and other MCP clients ears. Your agent can analyse a song
and then ask about it: "where are the drops?", "what's playing at 1:32?", "cut
this video so clip 4 lands on the drop". The server runs on your computer, reads
your local audio files and sends them to the
[Song Structure Analysis API](https://gryphome.eu/analysis/).

## Tools

| Tool | What it returns |
|---|---|
| `analyze_track` | Tempo, key (with Camelot), meter, sections with energy and vocals, drop times. Takes a local file or a public link. Call it first: it returns a `track_id`. |
| `find_moments` | Drops, build-ups, the silence before a drop, breakdowns, vocals, the quietest and loudest spots. |
| `suggest_cut_points` | A cut list for a video edit, snapped to bar lines; can make a chosen clip start exactly on a drop. |
| `section_at` | What is happening at a given second: section, bar within it, vocals, time to the next drop. |
| `get_beats` | Beat or bar times, optionally within a time window. |
| `lookup_track` | A released song's BPM (with half and double time), key, Camelot and duration from the catalogue, instantly and without audio: by artist and title (spelling and accents needn't be exact) or ISRC. Paid plans also get confidences, measured LUFS, sections, drops, mood and genre. |
| `search_tracks` | Up to 10 catalogue songs matching some words, with BPM, key and Camelot: for finding the exact song, or songs that mix together. |

Without a key you get one analysis and 20 lookups a day.

## Install

With [uv](https://docs.astral.sh/uv/):

**Claude Code**

```bash
claude mcp add music-analysis -- uvx song-structure-mcp
```

**Claude Desktop** (Settings → Developer → Edit Config), **Cursor** and other clients:

```json
{
  "mcpServers": {
    "music-analysis": {
      "command": "uvx",
      "args": ["song-structure-mcp"]
    }
  }
}
```

Or with pip: `pip install song-structure-mcp`, then use the command `song-structure-mcp`.

Without installing anything, the same script also runs straight from the website:
`uv run https://gryphome.eu/analysis/mcp/music_mcp_server.py`, or from a clone of this
repository: `uv run mcp-server/music_mcp_server.py`.

## Your key

Without a key it works for one analysis a day, like the website. For more, get a
key on [RapidAPI](https://rapidapi.com/AkonkiaAutomata/api/song-structure-analysis)
(free plan: 30 analyses a month) and set:

| Variable | Value |
|---|---|
| `MUSIC_API_KEY` | your key |
| `MUSIC_API_URL` | `https://song-structure-analysis.p.rapidapi.com` |
| `RAPIDAPI_HOST` | `song-structure-analysis.p.rapidapi.com` |

Claude Code: add `-e MUSIC_API_KEY=... -e MUSIC_API_URL=... -e RAPIDAPI_HOST=...`
after `claude mcp add music-analysis`. Other clients: add an `"env"` object to the
entry above. To keep the key out of settings files, put it on the first line of
`~/.config/music-analysis/api-key` instead.

## Try it

- "Analyse ~/Music/track.mp3 and tell me where the drops are."
- "I have 8 clips for a video to this song. Plan the cuts so clip 5 starts on the first drop."
- "What is playing at 2:10, and how long until the next drop?"

## Notes

- Use only audio you have the right to use. Files up to 40 MB and 6 minutes.
- An analysis takes about a minute; at busy times it waits in the queue, and the
  tool keeps checking for up to 15 minutes.
- Results stay in the server's memory while it runs, so follow-up questions don't
  use another analysis. The service deletes uploaded audio after 1 hour and results
  after 24 hours.
- Full guide: <https://gryphome.eu/analysis/mcp> ·
  [changelog](https://gryphome.eu/analysis/changelog) ·
  [examples and sample results](https://github.com/akonkia/song-structure-analysis-api)

The server is open source under the MIT licence. The licence covers this server
only; the analysis service it calls follows its
[terms of use](https://gryphome.eu/analysis/terms).
