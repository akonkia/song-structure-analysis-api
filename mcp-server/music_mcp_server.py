# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2,<3", "httpx"]
# ///
# SPDX-License-Identifier: MIT
#
# Copyright (c) 2026 Maya Oakes
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# This licence covers this adapter script only. Using the analysis service it
# calls is governed by the terms at https://gryphome.eu/analysis/terms.
"""
MCP server that gives AI agents "ears": wraps the Song Structure Analysis API
(https://gryphome.eu/analysis/) as seven tools: five that analyse an audio file,
and two that look up released songs in the catalogue without any audio.

Local use (stdio, Claude Desktop / Claude Code / Cursor). Each user runs it on
their own machine with their own API key. With uv it needs no setup:

    uvx song-structure-mcp                                       # from PyPI
    uv run https://gryphome.eu/analysis/mcp/music_mcp_server.py   # this file

or, without uv:

    python3 -m venv .venv-mcp && .venv-mcp/bin/pip install "mcp>=2,<3" httpx
    MUSIC_API_KEY=... .venv-mcp/bin/python music_mcp_server.py

Environment:
    MUSIC_API_URL        default https://gryphome.eu/analysis
    MUSIC_API_KEY        your key (sent as X-API-Key). Without one the API's
                         free tier applies: one analysis per day; when it is used up the
                         tools say how to get a free RapidAPI key.
    MUSIC_API_KEY_FILE   file holding the key on its first line, used when
                         MUSIC_API_KEY is unset (default ~/.config/music-analysis/api-key)
    RAPIDAPI_HOST        set when the key is a RapidAPI key: the key is then
                         sent as X-RapidAPI-Key with X-RapidAPI-Host, and
                         MUSIC_API_URL must be the RapidAPI URL.
    MUSIC_MAX_MB         biggest audio file to send (default 40, the API limit)

Remote (HTTP) mode is deliberately not offered yet: with one shared key every
caller would analyse on your account. It needs per-customer keys first.
"""

import asyncio
import ipaddress
import os
import socket
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import httpx
import logging

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

API_URL = os.environ.get("MUSIC_API_URL", "https://gryphome.eu/analysis").rstrip("/")
KEY_FILE = os.path.expanduser(os.environ.get("MUSIC_API_KEY_FILE", "~/.config/music-analysis/api-key"))


def _load_key() -> str:
    """MUSIC_API_KEY wins; else the first line of KEY_FILE (keeps the key out
    of client config files)."""
    key = os.environ.get("MUSIC_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(KEY_FILE, encoding="utf-8") as handle:
            return handle.readline().strip()
    except OSError:
        return ""


RAPIDAPI_HOST = os.environ.get("RAPIDAPI_HOST", "").strip()
MAX_BYTES = int(float(os.environ.get("MUSIC_MAX_MB", "40")) * 1024 * 1024)
AUDIO_EXT = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".aiff", ".aif"}
MAX_WAIT_S = 15 * 60      # the API queues uploads; a busy queue can take minutes
POLL_S = 5.0

mcp = MCPServer(
    "music-analysis",
    instructions=(
        "Song structure analysis for music the user has the right to use. For a released song's "
        "tempo and key, try lookup_track (no audio needed). For the full structure of a file, call "
        "analyze_track first with a local audio file path (or a public URL); it returns a track_id "
        "for get_beats, find_moments, suggest_cut_points and section_at. Times are seconds from "
        "the start of the file."),
)

# Results by track_id for the follow-up tools. The API deletes the uploaded
# audio after an hour and the result after a day, so they are kept here for
# as long as this server runs.
_tracks: dict[str, dict] = {}
logging.getLogger("httpx").setLevel(logging.WARNING)   # no per-request lines


# ---------------------------------------------------------------- API layer

def _headers() -> dict:
    key = _load_key()   # read per request: a new key file works without a restart
    if not key:
        return {}
    if RAPIDAPI_HOST:
        return {"X-RapidAPI-Key": key, "X-RapidAPI-Host": RAPIDAPI_HOST}
    return {"X-API-Key": key}


PLANS_URL = "https://rapidapi.com/AkonkiaAutomata/api/song-structure-analysis"
SETUP_URL = "https://gryphome.eu/analysis/mcp"
RAPID = "song-structure-analysis.p.rapidapi.com"
GET_KEY = (
    "Free key: subscribe to the Basic plan on RapidAPI ($0, 30 analyses a month) at %s, "
    "then copy your X-RapidAPI-Key. Paid: Pro, $9 a month for 100 analyses, then $0.10 each.\n"
    "Setup: in this MCP server's settings set MUSIC_API_KEY=<your key>, "
    "MUSIC_API_URL=https://%s and RAPIDAPI_HOST=%s, then restart the client. "
    "Step-by-step: %s" % (PLANS_URL, RAPID, RAPID, SETUP_URL))
TELL_USER = "\n(Show this message to the user. Retrying now will fail the same way.)"


def _wait(resp: httpx.Response) -> str:
    try:
        s = int(float(resp.headers.get("Retry-After") or 0))
    except ValueError:
        s = 0
    if s <= 0:
        return "at 00:00 UTC"
    return "at 00:00 UTC, in %d h %02d min" % (s // 3600, s % 3600 // 60)


def _error(resp: httpx.Response) -> ToolError:
    code, msg = "", resp.reason_phrase
    try:
        body = resp.json()
        err = body.get("error") if isinstance(body.get("error"), dict) else {}
        code = err.get("code") or ""
        # Our API answers {"error": {...}}; RapidAPI's gateway answers {"message": "..."}.
        msg = err.get("message") or body.get("message") or msg
    except (ValueError, AttributeError):
        pass
    low = msg.lower()
    if code == "free_limit" and ("lookups" in low or "searches" in low):
        return ToolError("Free lookup limit reached: %s. It resets %s.\n%s%s"
                         % (msg.split(" (")[0], _wait(resp), GET_KEY, TELL_USER))
    if code == "plan_required":
        return ToolError("%s. That needs a paid plan: Pro, $9 a month, at %s.%s" % (msg, PLANS_URL, TELL_USER))
    if code in ("free_limit", "free_exhausted"):
        what = ("The free try without a key (1 analysis a day) is used up."
                if code == "free_limit" else
                "Today's free analyses without a key are all used up.")
        return ToolError("Free analysis limit reached. %s It resets %s.\n%s%s"
                         % (what, _wait(resp), GET_KEY, TELL_USER))
    if RAPIDAPI_HOST and resp.status_code == 429 and "quota" in low:
        return ToolError(
            "Plan limit reached: this RapidAPI key has used its plan's analyses for this month "
            "(Basic: 30 a month). It resets with the monthly quota. For more now, switch to Pro "
            "($9 a month for 100 analyses, then $0.10 each) at %s; the key stays the same, "
            "no setup change needed.\nRapidAPI said: %s%s" % (PLANS_URL, msg, TELL_USER))
    if RAPIDAPI_HOST and resp.status_code == 403 and "not subscribed" in low:
        return ToolError(
            "This RapidAPI key is not subscribed to Song Structure Analysis yet. Subscribe to the "
            "Basic plan ($0, 30 analyses a month) at %s with the same RapidAPI account, then try "
            "again; no setup change needed.%s" % (PLANS_URL, TELL_USER))
    if resp.status_code == 401:
        return ToolError("The API key was refused (%s). Check MUSIC_API_KEY (or %s)%s.\n%s%s"
                         % (msg, KEY_FILE, "" if RAPIDAPI_HOST else
                            "; a RapidAPI key also needs MUSIC_API_URL and RAPIDAPI_HOST",
                            GET_KEY, TELL_USER))
    if resp.status_code == 429:
        return ToolError("analysis API 429: %s. Wait a minute and try again." % msg)
    return ToolError("analysis API %d: %s" % (resp.status_code, msg))


def _public_host(url: str) -> None:
    """Refuse URLs that point at this machine or a private network."""
    host = urlparse(url).hostname or ""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        raise ToolError("cannot resolve %s" % host)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise ToolError("audio_url must be a public address")


async def _read_audio(audio_path: str | None, audio_url: str | None) -> tuple[bytes, str]:
    if bool(audio_path) == bool(audio_url):
        raise ToolError("give exactly one of audio_path or audio_url")
    if audio_path:
        path = Path(audio_path).expanduser()
        if path.suffix.lower() not in AUDIO_EXT:
            raise ToolError("audio_path must be an audio file (%s)" % ", ".join(sorted(AUDIO_EXT)))
        if not path.is_file():
            raise ToolError("no such file: %s" % path)
        if path.stat().st_size > MAX_BYTES:
            raise ToolError("file is over %d MB" % (MAX_BYTES // 1048576))
        return path.read_bytes(), path.name
    if urlparse(audio_url).scheme not in ("http", "https"):
        raise ToolError("audio_url must be http(s)")
    _public_host(audio_url)
    async with httpx.AsyncClient(timeout=60, follow_redirects=False) as client:
        async with client.stream("GET", audio_url) as resp:
            if resp.status_code != 200:
                raise ToolError("could not download audio_url: HTTP %d" % resp.status_code)
            data = bytearray()
            async for chunk in resp.aiter_bytes():
                data += chunk
                if len(data) > MAX_BYTES:
                    raise ToolError("download is over %d MB" % (MAX_BYTES // 1048576))
    name = Path(urlparse(audio_url).path).name or "audio"
    return bytes(data), name


async def run_analysis(data: bytes, filename: str) -> dict:
    """POST /v1/analyze waits up to ~80 s. A longer or queued analysis answers
    202 with job.status_url, polled here until the result arrives."""
    async with httpx.AsyncClient(base_url=API_URL + "/", timeout=150, headers=_headers()) as client:
        resp = await client.post("v1/analyze", params={"curve": "true"},
                                 files={"file": (filename, data, "application/octet-stream")})
        waited = 0.0
        while resp.status_code == 202:
            job = resp.json().get("job") or {}
            if waited >= MAX_WAIT_S:
                raise ToolError("still queued after %d min (job %s); try again later"
                                   % (MAX_WAIT_S // 60, job.get("id")))
            delay = float(resp.headers.get("Retry-After") or POLL_S)
            await asyncio.sleep(delay)
            waited += delay
            resp = await client.get(job["status_url"])
        if resp.status_code != 200:
            raise _error(resp)
        return resp.json()


def normalize_analysis(raw: dict) -> dict:
    """structure.v1 (Spotify audio-analysis shape) -> what the tools use."""
    track = raw["track"]
    curve = raw.get("energy_curve") or {}
    vocals = raw.get("vocals") or {}
    return {
        "duration": track["duration"],
        "bpm": track.get("tempo"),
        "bpm_alternative": track.get("tempo_alternative"),
        "key": ("%s %s" % (track.get("key_name"), track.get("mode_name") or "")).strip()
               if track.get("key_name") else None,
        "camelot": track.get("camelot"),
        "time_signature": track.get("time_signature"),
        "music_type": (track.get("music_type") or {}).get("type"),
        "beats": [b["start"] for b in raw.get("beats", [])],
        "downbeats": [b["start"] for b in raw.get("bars", [])],
        "sections": [{"label": s["label"], "part": s.get("part"), "repeat": s.get("repeat"),
                      "start": s["start"], "end": s["end"], "bars": s.get("num_bars"),
                      "energy": s.get("energy"), "trend": s.get("trend"), "vocals": s.get("vocals")}
                     for s in raw.get("sections", [])],
        "events": raw.get("events", []),
        "vocals": [[v["start"], v["end"]] for v in vocals.get("segments") or []]
                  if vocals.get("available") else None,
        "energy_curve": list(zip(curve.get("t", []), curve.get("energy", []))),
        "analyzer": (raw.get("meta") or {}).get("analyzer_version"),
    }


def get_track(track_id: str) -> dict:
    if track_id not in _tracks:
        raise ToolError("unknown track_id '%s': call analyze_track first" % track_id)
    return _tracks[track_id]


def r3(t):
    return None if t is None else round(t, 3)


# -------------------------------------------------------------------- tools

@mcp.tool()
async def analyze_track(audio_path: str | None = None, audio_url: str | None = None) -> dict:
    """Listen to a music track and return a compact summary: tempo (BPM), key,
    meter, duration, its sections (intro, buildup, drop, breakdown, verse,
    chorus...) with energy and vocals, and the drop times. Call this first; it
    returns a track_id that every other tool needs.

    Give audio_path (a local mp3/wav/flac/m4a/ogg/aiff file) or audio_url (a
    public http(s) link to one). The user must have the right to use the audio.
    Tracks up to 6 minutes; an analysis takes about a minute."""
    try:
        data, filename = await _read_audio(audio_path, audio_url)
        raw = await run_analysis(data, filename)
    except httpx.HTTPError as exc:
        raise ToolError("network error talking to %s: %s" % (API_URL, exc.__class__.__name__))
    t = normalize_analysis(raw)
    track_id = "t%d" % (len(_tracks) + 1)
    _tracks[track_id] = t
    return {
        "track_id": track_id,
        "file": filename,
        "duration_s": r3(t["duration"]),
        "bpm": r3(t["bpm"]),
        "bpm_alternative": r3(t["bpm_alternative"]),
        "key": t["key"], "camelot": t["camelot"],
        "time_signature": t["time_signature"],
        "music_type": t["music_type"],
        "beat_count": len(t["beats"]), "bar_count": len(t["downbeats"]),
        "sections": [dict(s, start=r3(s["start"]), end=r3(s["end"])) for s in t["sections"]],
        "drops_s": [r3(e["start"]) for e in t["events"] if e["type"] == "drop"],
        "vocals_s": [[r3(a), r3(b)] for a, b in t["vocals"]] if t["vocals"] is not None else None,
    }


@mcp.tool()
async def get_beats(track_id: str, kind: Literal["beat", "downbeat"] = "beat",
                    start_s: float = 0.0, end_s: float | None = None, limit: int = 200) -> dict:
    """Beat or downbeat (first beat of each bar) times in seconds, optionally
    only within [start_s, end_s]. Capped at `limit`; ask for a narrower window
    to see more."""
    t = get_track(track_id)
    times = t["beats"] if kind == "beat" else t["downbeats"]
    end = end_s if end_s is not None else float("inf")
    window = [r3(x) for x in times if start_s <= x <= end]
    limit = max(1, min(limit, 1000))
    return {"kind": kind, "count_in_window": len(window), "times_s": window[:limit],
            "truncated": len(window) > limit}


@mcp.tool()
async def find_moments(track_id: str,
                       moment: Literal["drop", "build_up", "pre_drop", "breakdown", "vocals",
                                       "quiet", "peak"],
                       limit: int = 5) -> dict:
    """Musically important moments. 'drop': where the full beat hits after a
    build (strongest first). 'build_up': rising sections leading into a drop.
    'pre_drop': the short silence just before a drop. 'breakdown': calm
    sections between drops. 'vocals': stretches with singing. 'quiet' / 'peak':
    lowest / highest energy spots, at least 8 s apart."""
    t = get_track(track_id)
    ev = t["events"]
    if moment == "drop":
        drops = sorted((e for e in ev if e["type"] == "drop"), key=lambda e: -(e.get("strength") or 0))
        out = [{"time_s": r3(e["start"]), "strength": e.get("strength"), "number": e.get("number")}
               for e in drops]
    elif moment in ("build_up", "breakdown"):
        label = "buildup" if moment == "build_up" else "breakdown"
        out = [{"start_s": r3(s["start"]), "end_s": r3(s["end"]), "bars": s["bars"]}
               for s in t["sections"] if s["label"] == label]
    elif moment == "pre_drop":
        out = [{"start_s": r3(e["start"]), "end_s": r3(e.get("end"))} for e in ev if e["type"] == "pre_drop"]
    elif moment == "vocals":
        if t["vocals"] is None:
            return {"moment": moment, "results": [], "note": "vocal detection unavailable for this track"}
        out = [{"start_s": r3(a), "end_s": r3(b)} for a, b in t["vocals"]]
    else:
        ranked = sorted(t["energy_curve"], key=lambda p: p[1], reverse=(moment == "peak"))
        out = []
        for time_s, energy in ranked:   # spread out: no two picks within 8 s
            if all(abs(time_s - o["time_s"]) >= 8 for o in out):
                out.append({"time_s": r3(time_s), "energy": round(energy, 3)})
            if len(out) >= limit:
                break
    return {"moment": moment, "results": out[:max(1, limit)]}


@mcp.tool()
async def suggest_cut_points(track_id: str, clip_count: int, start_s: float = 0.0,
                             end_s: float | None = None, min_gap_s: float = 1.0,
                             prefer: Literal["downbeat", "beat"] = "downbeat",
                             anchor_clip: int | None = None, anchor_s: float | None = None) -> dict:
    """Plan a video edit to the music: split [start_s, end_s] into clip_count
    clips whose cuts land on downbeats (or beats), never closer than min_gap_s.
    To make a given clip start on a moment (e.g. clip 4 on the first drop), pass
    anchor_clip=4 and anchor_s=<drop time from find_moments>. Returns one
    {clip, start_s, end_s} per clip."""
    t = get_track(track_id)
    if clip_count < 1:
        raise ToolError("clip_count must be at least 1")
    end = end_s if end_s is not None else t["duration"]
    grid = t["downbeats"] if prefer == "downbeat" and t["downbeats"] else t["beats"]
    grid = [x for x in grid if start_s < x < end]

    def even_cuts(a, b, n, last):
        cuts = []
        for i in range(1, n):
            target = a + (b - a) * i / n
            cands = [x for x in grid if x - last >= min_gap_s and b - x >= min_gap_s and a < x < b]
            if not cands:
                break
            last = min(cands, key=lambda x: abs(x - target))
            cuts.append(last)
        return cuts

    if anchor_clip is not None and anchor_s is not None:
        if not 2 <= anchor_clip <= clip_count:
            raise ToolError("anchor_clip must be between 2 and clip_count")
        if not start_s + min_gap_s <= anchor_s <= end - min_gap_s:
            raise ToolError("anchor_s must lie inside the range")
        before = even_cuts(start_s, anchor_s, anchor_clip - 1, start_s)
        after = even_cuts(anchor_s, end, clip_count - anchor_clip + 1, anchor_s)
        cuts = before + [anchor_s] + after
    else:
        cuts = even_cuts(start_s, end, clip_count, start_s)
    bounds = [start_s, *cuts, end]
    out = {"snapped_to": prefer if grid else "none (no grid in range)",
           "clips": [{"clip": i + 1, "start_s": r3(a), "end_s": r3(b)}
                     for i, (a, b) in enumerate(zip(bounds, bounds[1:]))]}
    if len(out["clips"]) < clip_count:
        out["note"] = "only %d clips fit with min_gap_s=%.1f" % (len(out["clips"]), min_gap_s)
    return out


@mcp.tool()
async def section_at(track_id: str, time_s: float) -> dict:
    """What is happening at a given time: the section (label, part, bar number
    within it), whether vocals are present, and the time to the next drop."""
    t = get_track(track_id)
    sec = next((s for s in t["sections"] if s["start"] <= time_s < s["end"]), None)
    if sec is None:
        raise ToolError("time_s is outside the track (0..%.1f s)" % t["duration"])
    bars = [b for b in t["downbeats"] if sec["start"] - 0.05 <= b < sec["end"] - 0.05]
    bar = sum(1 for b in bars if b <= time_s)
    drops = [e["start"] for e in t["events"] if e["type"] == "drop" and e["start"] > time_s]
    return {"section": dict(sec, start=r3(sec["start"]), end=r3(sec["end"])),
            "bar_in_section": max(1, bar), "bars_in_section": len(bars),
            "vocals": None if t["vocals"] is None else any(a <= time_s < b for a, b in t["vocals"]),
            "next_drop_s": r3(drops[0]) if drops else None}


# ------------------------------------------------------ catalogue lookups

async def _get(path: str, params: dict) -> httpx.Response:
    async with httpx.AsyncClient(base_url=API_URL + "/", timeout=30, headers=_headers()) as client:
        return await client.get(path, params=params)


@mcp.tool()
async def lookup_track(artist: str | None = None, title: str | None = None,
                       isrc: str | None = None) -> dict:
    """Tempo (BPM, with half and double time), key, mode, Camelot and duration
    of a released song, instantly and without audio, from the catalogue of
    songs we have analysed. Give artist and title (spelling and accents need
    not be exact), or an ISRC. Paid plans also get confidences, measured LUFS,
    sections, drops, mood and genre; a free plan's answer lists those under
    'locked'. If the song is not in the catalogue, ask the user for the audio
    file and call analyze_track instead."""
    params = {k: v for k, v in (("artist", artist), ("title", title), ("isrc", isrc)) if v}
    if not params.get("isrc") and not (params.get("artist") and params.get("title")):
        raise ToolError("give artist and title, or isrc")
    try:
        resp = await _get("v1/lookup", params)
    except httpx.HTTPError as exc:
        raise ToolError("network error talking to %s: %s" % (API_URL, exc.__class__.__name__))
    if resp.status_code == 404:
        return {"found": False,
                "message": "This song is not in the catalogue yet. With the audio file, analyze_track gives "
                           "the full analysis (sections, drops, beats) in about a minute."}
    if resp.status_code != 200:
        raise _error(resp)
    return dict(resp.json(), found=True)


@mcp.tool()
async def search_tracks(query: str, limit: int = 10) -> dict:
    """Search the catalogue by words from the artist and title (accents
    optional): up to 10 songs with BPM, key and Camelot. Use it to find the
    exact song, or songs to mix with one another, then lookup_track for one
    song's details."""
    if len(query.strip()) < 2:
        raise ToolError("query needs at least 2 characters")
    try:
        resp = await _get("v1/search", {"q": query.strip(), "limit": max(1, min(int(limit), 10))})
    except httpx.HTTPError as exc:
        raise ToolError("network error talking to %s: %s" % (API_URL, exc.__class__.__name__))
    if resp.status_code != 200:
        raise _error(resp)
    return resp.json()


def main():
    """Entry point of the song-structure-mcp command (stdio)."""
    mcp.run()


if __name__ == "__main__":
    main()
