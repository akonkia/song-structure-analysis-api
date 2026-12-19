"""
Analyse a song with the Song Structure Analysis API and save the result and
exports.

    pip install requests
    export RAPIDAPI_KEY=your-key        # free plan: 30 analyses a month
    python analyze.py song.mp3 --formats youtube,edl,audacity --out results/

Without RAPIDAPI_KEY it uses the public website endpoint, which allows one
free analysis a day.

Use it as a library too:

    from analyze import audio_analysis
    result = audio_analysis("song.mp3", formats=["youtube"])
    print(result["exports"]["youtube"])

MIT licence, see LICENSE at the top of this repository.
"""
import argparse
import base64
import json
import os
import pathlib
import time

import requests

RAPIDAPI_HOST = "song-structure-analysis.p.rapidapi.com"
FILE_NAMES = {
    "edl": "davinci-resolve-markers.edl",
    "csv": "markers.csv",
    "audacity": "audacity-labels.txt",
    "youtube": "youtube-chapters.txt",
    "lights": "light-cues.json",
    "lights_csv": "light-cues.csv",
    "colours": "beat-colours.csv",
    "midi": "cues.mid",
}


def _endpoint():
    if os.environ.get("MUSIC_API_URL"):          # e.g. a self-hosted or test endpoint
        return os.environ["MUSIC_API_URL"].rstrip("/"), {}
    key = os.environ.get("RAPIDAPI_KEY")
    if key:
        return f"https://{RAPIDAPI_HOST}", {"X-RapidAPI-Key": key, "X-RapidAPI-Host": RAPIDAPI_HOST}
    return "https://gryphome.eu/analysis", {}


def audio_analysis(path, formats=(), fps=25, timeout=600):
    """Upload an audio file and return the analysis as a dict.

    The dict has Spotify-style `track`, `bars`, `beats`, `tatums` and
    `sections`, plus `events`, `vocals` and the requested `exports`.
    """
    base, headers = _endpoint()
    params = {"fps": fps}
    if formats:
        params["formats"] = ",".join(formats)
    with open(path, "rb") as f:
        r = requests.post(f"{base}/v1/analyze", params=params, headers=headers,
                          files={"file": (os.path.basename(path), f)}, timeout=120)
    deadline = time.time() + timeout
    # A busy queue answers 202 with a job to poll until the result is ready.
    while r.status_code == 202:
        if time.time() > deadline:
            raise TimeoutError("analysis still queued after %d s" % timeout)
        time.sleep(int(r.headers.get("Retry-After", 10)))
        r = requests.get(f"{base}/{r.json()['job']['status_url']}", params=params,
                         headers=headers, timeout=60)
    if r.status_code >= 400:
        try:
            err = r.json()["error"]
            raise RuntimeError(f"{r.status_code} {err['code']}: {err['message']}")
        except (ValueError, KeyError):
            r.raise_for_status()
    return r.json()


def save(result, out_dir):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    exports = result.pop("exports", {}) or {}
    encodings = result.pop("exports_encoding", {}) or {}
    (out / "result.json").write_text(json.dumps(result, indent=1))
    for fmt, text in exports.items():
        target = out / FILE_NAMES.get(fmt, fmt + ".txt")
        if encodings.get(fmt) == "base64":
            target.write_bytes(base64.b64decode(text))
        else:
            target.write_text(text)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("audio", help="MP3, WAV, FLAC, OGG, M4A, AAC or AIFF, up to 40 MB")
    ap.add_argument("--formats", default="youtube",
                    help="comma-separated: " + ",".join(FILE_NAMES) + " or all")
    ap.add_argument("--fps", type=float, default=25, help="frame rate for EDL and CSV")
    ap.add_argument("--out", default="results", help="folder for result.json and exports")
    args = ap.parse_args()

    result = audio_analysis(args.audio, formats=args.formats.split(","), fps=args.fps)
    t = result["track"]
    print(f'{t["tempo"]:.1f} BPM, {t["key_name"]} {t["mode_name"]} ({t["camelot"]}), '
          f'{t["time_signature"]}/4, {t["num_drops"]} drops')
    for s in result["sections"]:
        m, sec = divmod(s["start"], 60)
        print(f'  {int(m)}:{sec:04.1f}  {s["label"]:<10} energy {s["energy"]:.2f}')
    print("saved to", save(result, args.out))


if __name__ == "__main__":
    main()
