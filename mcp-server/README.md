# MCP server

Lets Claude, Cursor and other MCP clients analyse a song and ask about it:
"where are the drops?", "what's playing at 1:32?", "cut this video so clip 4
lands on the drop". It runs on your computer and reads your local audio files.

Setup is one command with [uv](https://docs.astral.sh/uv/):

```bash
claude mcp add music-analysis -- uv run https://gryphome.eu/analysis/mcp/music_mcp_server.py
```

For Claude Desktop, Cursor and API keys, see https://gryphome.eu/analysis/mcp.
The file here is the same script, so you can read it or run it from a clone:
`uv run mcp-server/music_mcp_server.py`.

Tools: `analyze_track`, `find_moments`, `suggest_cut_points`, `section_at`, `get_beats`.
