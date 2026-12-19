// Analyse a song with the Song Structure Analysis API (Node 18 or newer, no packages).
//
//   export RAPIDAPI_KEY=your-key       # free plan: 30 analyses a month
//   node analyze.mjs song.mp3 youtube,edl
//
// Without RAPIDAPI_KEY it uses the public website endpoint (one free analysis a day).
// MIT licence, see LICENSE at the top of this repository.

import { readFile, writeFile } from "node:fs/promises";
import { basename } from "node:path";

const HOST = "song-structure-analysis.p.rapidapi.com";
const key = process.env.RAPIDAPI_KEY;
const base = process.env.MUSIC_API_URL?.replace(/\/$/, "") || (key ? `https://${HOST}` : "https://gryphome.eu/analysis");
const headers = key ? { "X-RapidAPI-Key": key, "X-RapidAPI-Host": HOST } : {};

export async function audioAnalysis(path, formats = []) {
  const form = new FormData();
  form.append("file", new Blob([await readFile(path)]), basename(path));
  const query = formats.length ? `?formats=${formats.join(",")}` : "";
  let res = await fetch(`${base}/v1/analyze${query}`, { method: "POST", headers, body: form });
  // A busy queue answers 202 with a job to poll until the result is ready.
  while (res.status === 202) {
    const { job } = await res.json();
    const wait = Number(res.headers.get("Retry-After") || 10);
    await new Promise((r) => setTimeout(r, wait * 1000));
    res = await fetch(`${base}/${job.status_url}${query}`, { headers });
  }
  const body = await res.json();
  if (!res.ok) throw new Error(`${res.status} ${body.error?.code}: ${body.error?.message}`);
  return body;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [path, formats = "youtube"] = process.argv.slice(2);
  if (!path) {
    console.error("usage: node analyze.mjs song.mp3 [youtube,edl,...]");
    process.exit(1);
  }
  const result = await audioAnalysis(path, formats.split(","));
  const t = result.track;
  console.log(`${t.tempo.toFixed(1)} BPM, ${t.key_name} ${t.mode_name} (${t.camelot}), ${t.num_drops} drops`);
  for (const s of result.sections) console.log(`  ${s.start.toFixed(1).padStart(6)}s  ${s.label}`);
  if (result.exports?.youtube) console.log("\nYouTube chapters:\n" + result.exports.youtube);
  await writeFile("result.json", JSON.stringify(result, null, 1));
  console.log("saved result.json");
}
