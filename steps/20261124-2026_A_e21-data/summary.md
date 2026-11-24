# Earnings-21 and ConEC download, layout and split counts

| Field | Value |
|---|---|
| Step | `20261124-2026_A_e21-data` |
| Track | A |
| Status | done |
| Saved | 2026-11-24 20:26 UTC |
| Code | `2e29357` |
| Runs | none |

## What was done

Downloaded the Earnings-21 audio (Hugging Face `Revai/earnings21`, 44 calls as 16 kHz mono wav), Rev's metadata CSVs and
references (GitHub `revdotcom/speech-datasets`, sparse checkout without `media/` and `output/`) and ConEC's earnings21 folder
(GitHub `huangruizhe/ConEC` at `8844071`), each into its own folder under `data/earnings21/downloads/`. `data_prep/earnings21/download.sh`
then lays them out under `data/earnings21/raw/` in the layout of the `e21_split_counts.py` docstring, plus the ConEC context word
lists, participant names and PDFs, Rev's references and the audio (hard links). `e21_split_counts.py` reproduces the planning counts exactly.

## How to reproduce

```bash
set -a; . ./.env; set +a
bash data_prep/earnings21/download.sh      # downloads (idempotent) and the raw/ layout
/opt/p10/venvs/audio/bin/python -I data_prep/earnings21/e21_split_counts.py data/earnings21/raw
```

## Results

Counts only (no scores), identical to the CLAUDE.md table and the script's planning-time docstring:

| Split | Calls | Segments (30 s merge, no split) | Core entities raw / filtered | Segments over 30 s |
|---|---|---|---|---|
| dev | 4 | 688 | 1,129 / 1,089 | 7 |
| Eval-10 (`testA` in the script) | 11 | 1,820 | 2,577 / 2,466 | 15 |
| Test-B | 29 | 4,314 | 6,087 / 5,734 | 84 |
| total | 44 | 6,822 | 9,793 / 9,289 | 106 |

`raw/` holds 44 wav files (4.3 GB), 44 ConEC `.nlp` timestamp files, 44 wer_tag files, 44 context word lists, 44 name lists and 66 PDFs.

## Cost

About 3 minutes wall time (downloads 2 min); no GPU; no API cost. Disk: 4.5 GB downloads (the raw audio is hard-linked, not copied).

## Problems and fixes

None for the counts. A finding for the manifests: in the ConEC `.nlp` files every token that carries punctuation has no
timestamps (63.7k tokens), and 48k other tokens are also untimed (32% of all tokens). 43% of sentences start with an untimed
token, so the planning rule "start = first timestamped token" would cut off sentence-initial words such as "Thanks," or a name
followed by a comma. `build_manifests.py` (next step) estimates times for untimed tokens between timed anchors.

## Logs

| File | Copied from | Size | Note |
|---|---|---|---|
| `logs/20261124_A_e21-data.log` | `exp/worklogs/20261124_A_e21-data.log` | 2 KB | - |

Full logs and per-segment outputs stay on the instance, under `exp/`.

## Next

`data_prep/earnings21/build_manifests.py` for dev, Eval-10 and Test-B. ConEC files (`raw/conec_e21/`) have no license:
never commit them or copy their words into logs.
