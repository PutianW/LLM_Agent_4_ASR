#!/usr/bin/env bash
# Download Earnings-21 (audio from Hugging Face, text from Rev's GitHub repo) and ConEC, and lay them out
# under data/earnings21/raw/ in the layout that e21_split_counts.py documents, plus the files later steps use.
# Idempotent: a finished download is not repeated. Run from the repo root:
#   set -o pipefail; bash data_prep/earnings21/download.sh 2>&1 | tee -a exp/worklogs/<YYYYMMDD>_A_e21-data.log
# ConEC has no license file: never commit or share anything under data/.
set -euo pipefail
cd "$(dirname "$0")/../.."
D=data/earnings21/downloads   # each source in its own folder, kept as downloaded
R=data/earnings21/raw
HF=${HF:-/opt/p10/venvs/audio/bin/hf}
mkdir -p "$D"

if [ ! -d "$D/ConEC" ]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/huangruizhe/ConEC.git "$D/ConEC"
  git -C "$D/ConEC" sparse-checkout set earnings21
fi
if [ ! -d "$D/speech-datasets" ]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/revdotcom/speech-datasets.git "$D/speech-datasets"
  # the metadata and text only: media/ (mp3) comes from Hugging Face as 16 kHz wav, output/ is other systems' output
  git -C "$D/speech-datasets" sparse-checkout set --no-cone '/earnings21/*' '!/earnings21/media/' '!/earnings21/output/'
fi
"$HF" download Revai/earnings21 --repo-type dataset --local-dir "$D/hf_earnings21"   # skips files already there
echo "[source] ConEC $(git -C "$D/ConEC" rev-parse HEAD)"
echo "[source] speech-datasets $(git -C "$D/speech-datasets" rev-parse HEAD)"

C=$D/ConEC/earnings21
S=$D/speech-datasets/earnings21
mkdir -p "$R"/meta "$R"/probe "$R"/audio "$R"/rev/nlp_references "$R"/rev/wer_tags \
         "$R"/conec_e21/ts "$R"/conec_e21/wt "$R"/conec_e21/contexts "$R"/conec_e21/names "$R"/conec_e21/pdfs
# the layout of e21_split_counts.py
cp "$S/earnings21-file-metadata.csv" "$S/speaker-metadata.csv" "$R/meta/"
cp "$S/eval10-file-metadata.csv" "$R/probe/"
cp "$C"/transcripts/timestamps/*.nlp "$R/conec_e21/ts/"
cp "$C"/transcripts/wer_tags/*.wer_tag.json "$R/conec_e21/wt/"
# for later steps: ConEC context word lists, participant names and PDFs; Rev's own references; the audio
cp "$C"/contexts/*.txt "$R/conec_e21/contexts/"
cp "$C"/contexts/participant_names/*.names.txt "$R/conec_e21/names/"
cp "$C"/contexts/pdfs/*.pdf "$R/conec_e21/pdfs/"
cp "$S"/transcripts/nlp_references/*.nlp "$R/rev/nlp_references/"
cp "$S"/transcripts/wer_tags/*.json "$R/rev/wer_tags/"
cp -fl "$D"/hf_earnings21/wav/*.wav "$R/audio/"   # hard links: no second copy of 4.5 GB
cp "$D/hf_earnings21/metadata.jsonl" "$R/audio/"

for sub in meta probe audio conec_e21/ts conec_e21/wt conec_e21/contexts conec_e21/names conec_e21/pdfs rev/nlp_references rev/wer_tags; do
  echo "[layout] $R/$sub: $(find "$R/$sub" -maxdepth 1 -type f | wc -l) files, $(du -sh "$R/$sub" | cut -f1)"
done
