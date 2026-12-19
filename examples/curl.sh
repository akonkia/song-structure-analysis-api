#!/bin/sh
# Analyse a song with curl and print the YouTube chapters.
#   RAPIDAPI_KEY=your-key ./curl.sh song.mp3
# Needs jq for the last step. MIT licence, see LICENSE.
set -e
FILE=${1:?usage: ./curl.sh song.mp3}
HOST=song-structure-analysis.p.rapidapi.com

curl -sS -X POST "https://$HOST/v1/analyze?formats=youtube" \
  -H "X-RapidAPI-Key: ${RAPIDAPI_KEY:?set RAPIDAPI_KEY}" \
  -H "X-RapidAPI-Host: $HOST" \
  -F "file=@$FILE" -o result.json -w "HTTP %{http_code}\n"

# HTTP 202 means the queue is busy: poll the job until it is done, e.g.
#   curl -sS "https://$HOST/$(jq -r .job.status_url result.json)?formats=youtube" \
#     -H "X-RapidAPI-Key: $RAPIDAPI_KEY" -H "X-RapidAPI-Host: $HOST" -o result.json
jq -r '.exports.youtube // "still queued: see the comment above"' result.json
