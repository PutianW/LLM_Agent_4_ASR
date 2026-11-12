# Earnings-21 + ConEC as a financial-domain named-entity ASR benchmark for an LLM-agent correction project (OWSM-CTC v4 + Qwen2.5-7B)

_Research notes collected 2026-11-11. [V] = checked against the cited source; [U] = not verified._

## Key facts

- Earnings-21 has 44 earnings calls from 2020, totalling 39.26 h (sum of audio_length) and 362,351 reference tokens, about 9.2k tokens/h. The calls come from 9 sectors, use sample rates 11,025–44,100 Hz, and have 2–20 speakers each. Eval-10 is a 'representative' subset: 11 files, 10.32 h, 96,681 tokens. [V]  
  Source: https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/earnings21-file-metadata.csv ; https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/eval10-file-metadata.csv
- The .nlp reference format is pipe-separated: token|speaker|ts|endTs|punctuation|case|tags|wer_tags. In Rev's original references the ts and endTs columns are empty for every token (0 of 362,351 have a ts), so the original release has no word timestamps. The `tags` column holds only normalisation classes in ID:CLASS form (CONTRACTION, YEAR, CARDINAL, ABBREVIATION, MONEY, PERCENT, …). PERSON, ORG and the other named-entity labels appear only as IDs in `wer_tags`, which map to types through the sidecar <id>.wer_tag.json. The lists use Python-literal syntax with single quotes, so they need ast.literal_eval. [V]  
  Source: https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/transcripts/nlp_references/4320211.nlp ; https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/transcripts/wer_tags/4320211.wer_tag.json
- Entity mentions computed from Rev's original labels (wer_tags + JSON): PERSON 2,212 (56.3/h, 853 unique strings), ORG 2,871 (73.1/h, 984), GPE 1,287 (32.8/h, 283), LOC 323 (8.2/h, 84), PRODUCT 217 (5.5/h, 112). These five core types total 6,910 mentions (176/h), covering 2.54% of tokens. Across all 26 label types there are 38,376 tagged mentions. [V]  
  Source: https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/transcripts/nlp_references/ (44 files) + /wer_tags/ (computed)
- With ConEC's updated wer_tags the counts rise: PERSON 2,691 mentions (68.5/h, 996 unique), ORG 4,711 (120/h, 1,476), GPE 1,369 (34.9/h), LOC 426, PRODUCT 596 (15.2/h, 302 unique), EVENT 372, NORP 209, FAC 177. The core five total 9,793 mentions (249/h). [V]  
  Source: https://raw.githubusercontent.com/huangruizhe/ConEC/main/earnings21/transcripts/wer_tags/<id>.wer_tag.json (computed over 44 files)
- Rev produced the entity labels with internal normalisation taggers plus SpaCy 2.3.5 NER, then reviewed them manually. The labels are still noisy. In the original labels COVID, EBITDA and GAAP are tagged ORG, 'Q3' is tagged GPE and 'Q4' PRODUCT. In ConEC's labels the stopwords 'and' (67) and 'the' (51) appear as standalone ORG entities. Most PERSON mentions are analyst first names introduced by the operator (e.g. Steve 59, Juan 38, Matt 37). [V]  
  Source: https://arxiv.org/abs/2104.11348 (Sec. 2.3) + computed from nlp/wer_tag files
- The audio is in the GitHub repo as earnings21/media/<id>.mp3. These are real MP3s with an ID3 header (not LFS pointers), 770 MB for all 44 files. The Rev HF org mirrors the data as Revai/earnings21: 44 wav files resampled to 16 kHz (4.52 GB), plus nlp_references, wer_tags, normalizations and metadata.jsonl, CC BY-SA 4.0, not gated. distil-whisper/earnings21 has only long-form rows (44 rows, 773 MB parquet, unsegmented). Rev also publishes RTTMs at earnings21/rttms/<id>.rttm. [V]  
  Source: https://huggingface.co/api/datasets/Revai/earnings21 ; https://huggingface.co/api/datasets/distil-whisper/earnings21 ; https://raw.githubusercontent.com/revdotcom/speech-datasets/main/README.md
- License: earnings21/LICENSE.md puts the transcripts and associated alignment text files under CC BY-SA 4.0, and the README badge also says CC BY-SA 4.0. The ConEC repo has no LICENSE file at the root (LICENSE, LICENSE.md and LICENSE.txt all return 404), and the ConEC paper itself is CC BY-NC 4.0. [V]  
  Source: https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/LICENSE.md ; https://raw.githubusercontent.com/huangruizhe/ConEC/main/README.md
- ConEC provides, per Earnings-21 call: (1) contexts/<id>.txt, a biasing list of lowercased unigrams written as 'word count' per line, with 102–2,234 unique words per call (median 691), taken from slides and press releases with participant names and affiliations added; (2) contexts/pdfs with slides and press releases; (3) contexts/participant_names, collected from Seeking Alpha; (4) corrected transcripts/nlp_references, which cut <unk>/<inaudible> from 831 to 248 and change about 3.3% of tokens; (5) transcripts/timestamps/<id>.nlp with word timestamps for 67.6% of tokens, produced with Gentle and WhisperX; (6) updated wer_tags. [V]  
  Source: https://raw.githubusercontent.com/huangruizhe/ConEC/main/README.md ; https://raw.githubusercontent.com/huangruizhe/ConEC/main/earnings21/contexts/4320211.txt ; https://raw.githubusercontent.com/huangruizhe/ConEC/main/earnings21/transcripts/timestamps/4320211.nlp
- ConEC Table 1 gives context-list coverage of entity tokens: PERSON 82% of 3,340, ORG 66% of 6,362, GPE 61%, LOC 48%, PRODUCT 39% of 671, EVENT 39%, NORP 39%, FAC 29%. Without participant names and affiliations, PERSON coverage is only 30% and ORG 56%. My recomputation gives PERSON 82.3%, ORG 65.5% and PRODUCT 40.4%. [V]  
  Source: https://aclanthology.org/2024.lrec-main.328.pdf
- ConEC Table 2 baselines on Earnings-21 (overall WER, then PERSON / ORG / GPE / PRODUCT entity WER). The zipformer transducer (71.5M parameters, trained on SPGISpeech) without biasing: 10.41%, 45.9 / 29.5 / 18.8 / 24.2. The same model with ConEC lists via shallow fusion: 10.29%, 39.8 / 26.1 / 18.4 / 21.9. Oracle replacement from the contexts: 9.69%, 13.0 / 17.7 / 12.9 / 19.2. Whisper large (version unspecified): 7.98%, 28.9 / 19.6 / 17.0 / 18.7. Scoring used fstalign after the Whisper normaliser. [V]  
  Source: https://aclanthology.org/2024.lrec-main.328.pdf
- The original Earnings-21 baselines are scored with fstalign. Rev ESPnet: 12.8% WER on the full set and 12.7% on Eval-10, with entity WER PERSON 50.1, ORG 36.0, PRODUCT 40.3, GPE 22.8. Microsoft: 15.8% WER, PERSON 45.2, ORG 35.6. Mean entity WER ranges from 18.8 to 30.4 across systems. [V]  
  Source: https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/transcripts/README.md
- Splitting the ConEC timestamps into ≤30 s pieces works. I took sentence start times, used the next sentence's start as each sentence's end (the method the ConEC paper uses), and merged consecutive same-speaker sentences up to 30 s. This gives 6,822 segments over 39.1 h (median 22.8 s, p95 29.5 s). 106 single sentences run longer than 30 s and must be split or dropped. 58.7% of segments contain at least one core entity. Eval-10 yields about 1,820 segments with about 2,577 core-entity mentions. [V]  
  Source: computed from https://raw.githubusercontent.com/huangruizhe/ConEC/main/earnings21/transcripts/timestamps/<id>.nlp
- Earnings-22 has no named-entity tags. Its .nlp format is token|speaker|ts|endTs|punctuation|prepunctuation|case|tags, the tags column holds only normalisation classes, and there is no wer_tag JSON (404). In ConEC, Earnings-22 has only participant_names and pdfs. The ConEC paper proposes Earnings-21 as the evaluation set and Earnings-22 (plus any data except Earnings-21, e.g. SPGISpeech) for training and development. [V]  
  Source: https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings22/transcripts/nlp_references/4468679.nlp ; https://aclanthology.org/2024.lrec-main.328.pdf
- A newer alternative with segment-level keywords exists. 'Contextual Earnings-22' (arXiv 2604.07354, March 2026) runs keyword-prompting and keyword-boosting baselines. The HF dataset argmaxinc/contextual-earnings22 has 772 test and 100 dev segments with keywords, dictionary, audio_start and audio_end fields. I did not confirm that the HF dataset is the paper's release. [V]  
  Source: https://arxiv.org/abs/2604.07354 ; https://huggingface.co/api/datasets/argmaxinc/contextual-earnings22
- OWSM training data has included SPGISpeech since v1. OWSM v3 also added AMI, VoxPopuli, LibriSpeech and others. OWSM v4 adds 166k h of cleaned YODAS YouTube audio to the existing OWSM data, and OWSM-CTC v4 is trained on 320k h. OWSM is therefore in-domain for earnings calls. [V]  
  Source: https://arxiv.org/abs/2309.13876 ; https://huggingface.co/espnet/owsm_ctc_v4_1B ; https://huggingface.co/datasets/espnet/yodas_owsmv4
- SPGISpeech is 5,000 h of S&P Global earnings-call slices of 5–15 s. Slices with full names that occur fewer than 10 times were removed (7%), as were slices with currency (8%). Names occurring 10 or more times were kept. The paper does not state the call date range, so overlap with the specific 2020 Earnings-21 calls is unknown. [V]  
  Source: https://arxiv.org/abs/2104.02014
- The Whisper paper used Earnings-21 and Earnings-22 (repo version 202206) as long-form evaluation sets. It de-duplicated training data only against TED-LIUM 3 ('datasets we thought were at higher risk of overlap'). The training data for large-v3 is undisclosed. [V]  
  Source: https://arxiv.org/abs/2212.04356
- Text-LLM contamination is plausible: the Earnings-21 transcripts have been public on GitHub since 2021 and on HF (including text-only mirrors since 2023), and transcripts of earnings calls are widely published online. Whether Qwen2.5-7B has memorised them has not been checked. [U]  
  Source: https://huggingface.co/api/datasets?search=earnings21 (lists anonymoussubmissions/earnings21-gold-transcripts-*)
- Effort estimate (mine): about 5–7 person-days to have Earnings-21 + ConEC ready for evaluation, covering download, segmentation, boundary checks, entity spans and metrics, and context lists. [U]  
  Source: estimate based on the formats verified above

## Implications for the plan

- Use Earnings-21 audio with ConEC's corrected references, ConEC word timestamps and ConEC wer_tags. Ignore the empty ts/endTs in Rev's .nlp files. Segment into ≤30 s same-speaker chunks with the 'next sentence start = end' rule, which gives about 6.8k segments with a median of 23 s.
- Test set: Eval-10 (11 calls, 10.3 h, about 1,820 segments, about 2,577 core-entity mentions). It has published per-system WER from Rev, and its companies are disjoint from the dev calls. If agent compute is tight, run on all Eval-10 segments that contain an entity (about 1,070) plus about 250 entity-free segments to measure over-correction.
- Dev set: carve 4 non-Eval-10 calls from different sectors, e.g. 4364366 Mosaic, 4375653 Illumina, 4385388 Yeti, 4384744 Adtran (about 4.05 h, roughly 700 segments, roughly 1,000 core mentions). Use them for prompt and tool design and for calibrating the abstention threshold. Keep the other 29 calls (about 25 h) as an optional extended test for the final system and 2–3 key baselines.
- Target entities: PERSON, ORG, GPE, LOC, PRODUCT, plus EVENT, NORP and FAC as reported in ConEC. Exclude or report separately finance abbreviations mislabelled as ORG (COVID, EBITDA, GAAP, non-GAAP, SEC) and stopword-only entity spans ('the', 'and'). Report the numeric classes separately or not at all, as ConEC does.
- The bias-list / retrieval tool can use the ConEC per-call lists directly (lowercased unigrams, median 691 words per call). These lists are realistic: they contain distractors and cover about 82% of PERSON, 66% of ORG and 40% of PRODUCT tokens. For a phrase-level retrieval tool, rebuild multi-word, cased names from ConEC's PDFs and participant_names, or at least add the company name from the metadata.
- Abstention matters on this data. About 18% of PERSON mentions and 34% of ORG mentions are not in the list at all, and many PERSON mentions are bare first names from operator introductions (Steve, Larry, Mike). The agent therefore cannot rely on the list alone, and audio verification by CTC forced-alignment scoring or Whisper re-decoding is essential.
- Metrics: normalise references and hypotheses with the Whisper EnglishTextNormalizer, because references are verbatim with fillers and partial words. Compute overall WER, entity WER per type, correction precision/recall, the over-correction rate on non-entity words, and abstention rate with selective accuracy. Optionally cross-check overall WER with fstalign so numbers are comparable to the Rev and ConEC tables.
- Baseline anchors for the report: on Earnings-21 the ConEC zipformer without biasing reaches 10.41% WER with PERSON 45.9 and ORG 29.5; with ConEC shallow fusion PERSON 39.8 and ORG 26.1; the oracle PERSON 13.0 and ORG 17.7; Whisper large 7.98% with PERSON 28.9 and ORG 19.6. Expect OWSM-CTC v4 to sit somewhere in that range, since it is in-domain via SPGISpeech.
- Contamination: say explicitly that OWSM saw SPGISpeech (same domain, possibly overlapping companies and speaker names) and that Whisper's data is unknown. Run a Qwen2.5 memorisation probe: give a reference-sentence prefix and measure verbatim entity recall, compared with a call from after the model's data cutoff. The text-only 'Voice Memory' baseline doubles as a contamination control.
- Earnings-22 is not a source of entity-labelled dev data, because it has no NE tags. If extra financial dev data is needed, use argmaxinc/contextual-earnings22 (100 dev / 772 test keyword-annotated segments), or run spaCy NER over Earnings-22 and accept the noise.

## Risks and caveats

- Rev's original references have no word timestamps. Segmentation depends on ConEC's automatic Gentle/WhisperX timestamps, which cover only 67.6% of tokens; sentence end times are approximate (the next sentence's start) and include pauses. Plan a boundary check: run OWSM on each segment and flag high insertion/deletion at the edges. About 106 sentence spans are longer than 30 s.
- The entity labels are noisy, coming from SpaCy 2.3.5 with manual review, and ConEC's relabelling adds spans such as 'the' and 'and' tagged ORG. Per-type entity WER will be noisy, especially PRODUCT, EVENT and FAC, which are small classes.
- ConEC's token counts in its Table 1 (PERSON 3,340, ORG 6,362) do not exactly match my recount from the released files (PERSON 3,199, ORG 5,895). There may be version differences or differences in counting rules.
- ConEC context lists are lowercased unigram bags with no casing or phrase structure. I could not find the file names inside participant_names, because the GitHub tree API is blocked and guessed paths returned 404. The PDF count was also not checked.
- There is no official dev split, and the whole of Earnings-21 is a widely used test set. Tuning on Eval-10 would bias the results.
- OWSM is in-domain through SPGISpeech, so there is less error headroom than on a truly unseen domain. Whether the specific 2020 Earnings-21 calls are in SPGISpeech or YODAS has not been verified. Weak counter-evidence: the SPGISpeech-trained ConEC model gets 43.1% EVENT WER (EVENT here is mostly COVID-19) while Whisper large gets 2.78%, which suggests little 2020 content in SPGISpeech. That is only an inference.
- Whisper large-v3 and Qwen2.5 training data are undisclosed, so possible exposure to these public earnings calls cannot be ruled out.
- The ConEC repo has no license file, and its contexts come from company investor-relations sites and Seeking Alpha. Use them for research and do not redistribute.
- The references are verbatim (fillers, partial words tagged FALLBACK) while OWSM and Whisper output is non-verbatim, so normalisation choices can change WER by several points. Fix one normaliser for all systems.
- Compute and effort numbers are rough estimates. I did not benchmark OWLS 9B or Whisper large-v3 throughput.

## Details

## Earnings-21 + ConEC for the OWSM-CTC v4 → Qwen2.5-7B entity-correction agent

**Verdict:** this is a strong fit as the financial-domain test set for named entities and domain terms. It is real, long-tail, entity-dense speech (about 250 core named-entity mentions per hour). It comes with realistic, noisy per-call context lists, so a bias-list tool can be tested honestly, and it has published entity-level baselines to compare against. The main costs are:
- you have to segment the long-form audio yourselves, which works using ConEC's word timestamps;
- the entity labels are noisy;
- there is no official dev split;
- OWSM has seen this domain through SPGISpeech.

Expect about 5–7 person-days of data work.

### 1. Sources fetched (text only)
All downloads are under `(local download cache, not included)`:

| Folder | Contents |
|---|---|
| `readmes/` | Rev READMEs |
| `meta/` | metadata CSV, LICENSE, transcripts README |
| `probe/` | eval10 CSV |
| `refs/` | 44 `.nlp` files + 44 `.wer_tag.json` files |
| `conec_e21/{ctx,ts,wt}/` | ConEC contexts, timestamps and wer_tags for 44 calls |
| `conec_paper/conec.txt` | ConEC paper text |
| `e22/` | Earnings-22 metadata and one `.nlp` file |
| `rttm/` | one Rev RTTM file |
| `hfapi/`, `hfmirrors/`, `revai_hf/` | Hugging Face mirror metadata |
| `owsm/`, `contam/` | OWSM cards and papers, SPGISpeech paper, Whisper paper |
| `related/` | Contextual Earnings-22 |

No audio was downloaded. A 2 KB header probe of one mp3 was taken to confirm it is a real mp3, then deleted; file sizes came from HEAD requests.

Analysis scripts are kept outside the download folders:
- `scripts/e21_stats.py` (output in `e21_stats_out.txt`)
- `scripts/conec_stats.py` (output in `conec_stats_out2.txt`)

Both were run with `python3 -I`.

URL patterns:
- Rev references: `https://raw.githubusercontent.com/revdotcom/speech-datasets/main/earnings21/transcripts/nlp_references/<id>.nlp`
- Rev entity sidecars: `…/transcripts/wer_tags/<id>.wer_tag.json`
- Normalisations: `…/transcripts/normalizations/<id>.norm.json`
- Audio: `…/earnings21/media/<id>.mp3`
- RTTMs: `…/earnings21/rttms/<id>.rttm`
- Eval-10 list: `…/earnings21/eval10-file-metadata.csv`
- ConEC contexts: `https://raw.githubusercontent.com/huangruizhe/ConEC/main/earnings21/contexts/<id>.txt`
- ConEC timestamps: `…/earnings21/transcripts/timestamps/<id>.nlp`
- ConEC references: `…/earnings21/transcripts/nlp_references/<id>.nlp`
- ConEC entity sidecars: `…/earnings21/transcripts/wer_tags/<id>.wer_tag.json`

### 2. Corpus statistics (computed)
| | Value |
|---|---|
| Files | 44 calls (2020, Q1–Q4), 9 sectors |
| Total audio | **39.26 h** (sum of `audio_length`); calls run from 18 to 96 min |
| Reference tokens | **362,351** in Rev's original; 362,747 in ConEC's corrected version |
| Token rate | 9,229 tokens/h (2.56 tokens/s including silence) |
| Sample rates | 11,025 / 16,000 / 22,050 / 24,000 / 44,100 Hz (resample to 16 kHz) |
| Speakers | 2–20 per call; 3,062 speaker turns. Tokens per turn: median 40, p90 263, max 5,120 (prepared remarks) |
| Sentences (split on . ? !) | 19,324; tokens per sentence: median 16, p90 37, max 132 |
| Eval-10 | **11 files, 10.32 h, 96,681 tokens.** IDs: 4320211, 4341191, 4346818, 4359971, 4365024, 4366522, 4366893, 4367535, 4383161, 4384964, 4387332 |

### 3. File format (checked against the files)
Header: `token|speaker|ts|endTs|punctuation|case|tags|wer_tags`. Example lines from Rev's original 4320211:
```
the|0||||LC|[]|['5']
Monro|0||||UC|[]|['5']
2020|0|||.|CA|['0:YEAR']|['0', '1', '6']
```
Points to know:
- `ts` and `endTs` are **empty in all 44 Rev reference files**. One malformed row exists: 4346923 line 1576 has `.` in the endTs column.
- The `tags` column only carries normalisation classes in long form. Counts in the Rev original: CONTRACTION 10,177, FALLBACK 2,549, ABBREVIATION 2,062, CARDINAL 1,994, PERCENT 1,402, YEAR 1,212, ALPHANUMERIC 912, MONEY 847, ORDINAL 85, WEBSITE 50, RANGE 13, TIME 6, TWITTER 2.
- Named-entity types come only from the `wer_tags` IDs plus the JSON sidecar: `{"5": {"entity_type": "ORG"}, …}`.
- 4,027 tokens carry more than one ID (nested entities such as YEAR inside CARDINAL inside DATE).
- Every entity ID covers a contiguous run of tokens. One ID is missing from its JSON.
- The lists are Python literals with single quotes, so parse them with `ast.literal_eval`, not `json`.
- ConEC's timestamp files use the same 8 columns, with `ts`/`endTs` filled for **67.6% of tokens** (245,383 of 362,747). ConEC also fills the `tags` column with entity labels such as `['5:ORG']`.

Parsing sketch:
```python
rows=[l.rstrip('\n').split('|') for l in open(f'{id}.nlp')][1:]
wt=json.load(open(f'{id}.wer_tag.json')); spans=defaultdict(list)
for i,r in enumerate(rows):
    for e in ast.literal_eval(r[7]): spans[e].append(i)
ents=[(wt[e]['entity_type'], ix[0], ix[-1]) for e,ix in spans.items() if e in wt]
```

### 4. Entity counts
**A. Rev's original labels** (mentions = entity IDs; rate per hour = mentions / 39.26 h)

| Type | Mentions | Tokens | Per h | Unique strings |
|---|---|---|---|---|
| PERSON | 2,212 | 2,828 | 56.3 | 853 |
| ORG | 2,871 | 4,120 | 73.1 | 984 |
| GPE | 1,287 | 1,443 | 32.8 | 283 |
| LOC | 323 | 476 | 8.2 | 84 |
| PRODUCT | 217 | 321 | 5.5 | 112 |
| NORP | 212 | 235 | 5.4 | 67 |
| EVENT | 263 | 343 | 6.7 | 52 |
| FAC | 41 | 116 | 1.0 | 40 |
| WORK_OF_ART / LAW / LANGUAGE | 28 / 23 / 2 | | | |
| ABBREVIATION | 2,330 | | 59.3 | 506 |
| DATE / CARDINAL / MONEY / PERCENT / YEAR | 6,533 / 5,292 / 1,982 / 1,724 / 1,198 | | | |
| CONTRACTION | 9,171 | | | |

- Core five (PERSON, ORG, GPE, LOC, PRODUCT): **6,910 mentions (176/h)**, 9,188 tokens (2.54% of all tokens), 2,316 unique strings.
- All eleven name-like classes: 7,479 mentions (190/h).
- All 26 label types: 38,376 mentions.
- Split: Eval-10 has PERSON 528, ORG 768, PRODUCT 41, GPE+LOC 453. The other 33 calls have PERSON 1,684, ORG 2,103, PRODUCT 176, GPE+LOC 1,157.

**B. ConEC's corrected labels** (coverage = share found in that call's ConEC context list)

| Type | Mentions | Tokens | Unique (lowercased) | Per h | Token coverage | Mention fully covered |
|---|---|---|---|---|---|---|
| PERSON | 2,691 | 3,199 | 996 | 68.5 | 82.3% | 80.7% |
| ORG | 4,711 | 5,895 | 1,476 | 120.0 | 65.5% | 62.8% |
| GPE | 1,369 | 1,514 | 315 | 34.9 | 65.3% | 64.9% |
| LOC | 426 | 573 | 128 | 10.8 | 61.6% | 57.7% |
| PRODUCT | 596 | 693 | 302 | 15.2 | 40.4% | 38.8% |
| EVENT | 372 | 449 | 83 | 9.5 | 26.1% | 19.6% |
| NORP | 209 | 229 | 65 | 5.3 | 65.5% | 65.1% |
| FAC | 177 | 246 | 115 | 4.5 | 53.3% | 50.8% |

- Core five: **9,793 mentions (249/h)**. All eight types: 10,551.
- The paper's Table 1 reports PERSON 82% of 3,340 tokens, ORG 66% of 6,362, GPE 61% of 1,605, LOC 48% of 532, PRODUCT 39% of 671, EVENT 39% of 575, NORP 39% of 201, FAC 29% of 181. Without participant names, PERSON coverage is 30% and ORG 56%.

**Label quality examples**
- Most frequent ORG strings (original labels): COVID 97, EBITDA 68, GRAIL 62, GAAP 58, GE 44, YETI 32, Amazon 30, Illumina 26, RFID 26, NextEra Energy Partners 24.
- Most frequent PRODUCT strings: Q4 25, reproxalap 13, Mosaic 12, Drinkware 9, SureSmile 5.
- Most frequent PERSON strings: Steve 59, Juan 38, Matt 37, Tom 33, Mike 32 (mostly first names).
- GPE contains junk such as Q3 (23), AI, Alex and BCMA.
- ConEC labels have ORG 'and' (67) and 'the' (51).
- Mentions **not** in the context list:
  - PERSON (464 mentions): Steve 22, Larry 15, Rainer 12, Mike 11, Jean-Marc 9, Beckman 8.
  - ORG (1,551): COVID 72, non-GAAP 31, SEC 27, Enagas 20, Amazon 18, Textron 16.
  - PRODUCT (344): SureSmile 10, ThrustSense 7, iPhone 6, Primemill 5, Autothrottle 5, Primescan 4.

### 5. Audio access and license
- **GitHub:** `earnings21/media/<id>.mp3`. These are real ID3 mp3s, not LFS pointers (the root README says LFS applies only to earnings22 and longform-reconstitution). Total 770,121,758 bytes; for example, 4320211.mp3 is 13.1 MB. Fetch them with `git clone --depth 1 --filter=blob:none --sparse` followed by `sparse-checkout set earnings21`, or one by one from raw.githubusercontent.
- **Hugging Face mirrors:**
  - **Revai/earnings21** (official Rev org, updated 2025-05-27, CC BY-SA 4.0, not gated): 44 `wav/*.wav` files at 16 kHz (4.52 GB), plus `metadata.jsonl` with the full text, `nlp_references/`, `wer_tags/` and `normalizations/`.
  - distil-whisper/earnings21: 'full' config only, 44 long-form rows, 773 MB parquet, with a `transcription` field and no segmentation.
  - argmaxinc/earnings21: 44 rows, 9.4 GB, with timestamps_start/timestamps_end/speakers/transcript/word_speakers. Their granularity is unverified because the datasets-server preview failed.
  - AudioLLMs/earnings21_test: AudioBench format, 44 rows, 4.5 GB.
  - gjsibk/earnings21: a copy of Revai's.
- **License:** CC BY-SA 4.0. LICENSE.md explicitly covers the transcripts and associated alignment text; the README badge covers the whole set.
- **Rev RTTMs:** `earnings21/rttms/<id>.rttm`. For 4320211 there are 1,009 speech segments, median 2.5 s, max 13.3 s, 10 speakers. They give voice-activity and speaker turns but no word mapping.

### 6. Cutting ≤30 s segments
Rev's own files have no word times, so use ConEC's `transcripts/timestamps/<id>.nlp`. ConEC's method, per the paper: Gentle and WhisperX propose sentence start times; each sentence ends at the next sentence's start; segments are checked with Whisper; and they note that OOV items such as percentages break the aligners.

Recipe I simulated:
```python
# sentences: split at . ? ! and at speaker change
# start = first timestamped token; a sentence with no timestamps is appended to the previous one
# end = start of the next sentence; merge consecutive same-speaker sentences while end - start <= 30 s
```
Result:
- **17,510 sentence units**; 6,651 tokens came from sentences with no timestamps and were merged into the previous unit; 5 tokens were lost.
- **6,822 segments** totalling 39.14 h: median 22.8 s, p5 4.0 s, p95 29.5 s.
- **106 single sentences are longer than 30 s.** Split them at internal timestamped tokens (commas) or drop them.
- 60.9% of segments contain any of the eight ConEC entity types; 58.7% contain a core-five entity (about 1.4 core mentions per segment).
- Eval-10: **1,820 segments / 2,577 core mentions**. The other 33 calls: 5,002 / 7,216.

Then cut the audio with ffmpeg/soundfile, resampling to 16 kHz, starting about 0.1 s before each segment's start.

Fallback if boundaries look bad: CTC-segment the reference against the long audio with ESPnet's CTC segmentation or torchaudio `forced_align`, using OWSM-CTC or MMS.

Shorter units are also possible: about 17.5k sentence-level segments. Note, though, that end times include trailing pauses.

### 7. ConEC (Huang et al., LREC-COLING 2024)
**Repository layout (README):**
- `earnings21/contexts/`: `*.txt`, `participant_names/`, `pdfs/`
- `earnings21/transcripts/`: `nlp_references`, `timestamps`, `wer_tags`, `fixed_potential_errors_log`
- `earnings22/contexts/`: `participant_names`, `pdfs` (no `*.txt` lists)

**Contents:**
- **Context lists** (`contexts/<id>.txt`): one `word count` pair per line, lowercased unigrams. Example from 4320211: "monro 1", "kim 1", "rudd 1". Unique words per call: min 102, median 691, max 2,234; 34,129 in total across 44 calls. They are built from slides and earnings releases (via pdftotext), with stopwords, numbers and disclaimer pages removed, and participant names and affiliations from Seeking Alpha added. The paper describes contexts as "about 100 to 2000 words".
- **Corrected transcripts:** <unk>/<inaudible> replaced using S&P transcripts through Levenshtein alignment. In the files: 831 → 248 such tokens, and 11,879 token edit operations (3.28%).
- **Recommended protocol:** Earnings-21 is the evaluation set; Earnings-22 plus other data except Earnings-21 (e.g. SPGISpeech) is for training and dev.
- **Their model:** a zipformer transducer (71.5M parameters) trained on normalised SPGISpeech, with icefall shallow fusion as the biasing baseline. Scoring is fstalign after the Whisper normaliser. "Rare" words are those outside the top-3k SPGISpeech words, which is about 10% of tokens; about 70% of entities are rare.

**Table 2, Earnings-21 WER (%).** Significance markers are omitted because the text extraction scrambled them.

| System | WER (common/rare) | Non-entity | PERSON | ORG | GPE | LOC | PROD | EVENT | NORP | FAC |
|---|---|---|---|---|---|---|---|---|---|---|
| No biasing | 10.41 (8.71/26.02) | 9.40 | 45.9 | 29.5 | 18.8 | 5.85 | 24.2 | 43.1 | 9.55 | 28.7 |
| Le et al. 2021, synthetic list | 10.08 (8.62/23.43) | 9.18 | 40.7 | 25.6 | 17.8 | 5.26 | 20.2 | 42.3 | 8.04 | 25.4 |
| Fox & Delworth 2022, synthetic list | 10.22 (8.62/24.80) | 9.35 | 38.9 | 25.3 | 19.2 | 5.65 | 23.5 | 41.9 | 10.1 | 29.8 |
| **ConEC lists** | 10.29 (8.70/24.84) | 9.39 | 39.8 | 26.1 | 18.4 | 5.65 | 21.9 | 43.1 | 9.55 | 28.7 |
| ConEC oracle | 9.69 (8.71/18.72) | 9.25 | 13.0 | 17.7 | 12.9 | 5.46 | 19.2 | 35.6 | 5.53 | 16.6 |
| Whisper tiny | 19.16 | 18.4 | 61.1 | 47.8 | 31.1 | 18.9 | 46.1 | 8.00 | 25.1 | 54.1 |
| Whisper base | 14.67 | 13.9 | 51.5 | 40.1 | 25.9 | 14.8 | 35.5 | 7.30 | 18.1 | 48.1 |
| Whisper large | 7.98 (6.94/17.43) | 7.50 | 28.9 | 19.6 | 17.0 | 5.85 | 18.7 | 2.78 | 8.54 | 21.6 |

The oracle row takes the no-biasing output and replaces entity words with the correct ones whenever they appear in the contexts. It is effectively an upper bound for a list-based corrector, so it is a good reference point for the agent. On LibriSpeech (Table 3), shallow fusion takes test-other rare-word WER from 21.83 to 11.05.

ConEC has 11 citations on Semantic Scholar, including Huang et al. 2024 (arXiv 2407.10303, neural biasing evaluated on ConEC) and Contextual Earnings-22 (arXiv 2604.07354).

### 8. Published Earnings-21 baselines (Rev transcripts README, fstalign)
| System | Earnings-21 WER | Eval-10 WER | Mean entity WER | PERSON | ORG | PRODUCT | GPE |
|---|---|---|---|---|---|---|---|
| Google | 17.8 | 18.5 | 30.4 | 48.2 | 35.9 | 40.5 | 22.5 |
| Amazon | 17.0 | 18.0 | 28.8 | 46.6 | 39.9 | 42.8 | 21.1 |
| Microsoft | 15.8 | 16.2 | 20.7 | 45.2 | 35.6 | 32.7 | 25.6 |
| Speechmatics | 16.0 | 16.7 | 28.8 | 51.7 | 44.3 | 53.0 | 26.8 |
| Rev Kaldi | 13.2 | 12.2 | 19.6 | 46.8 | 32.5 | 34.9 | 26.1 |
| Rev ESPnet | 12.8 | 12.7 | 18.8 | 50.1 | 36.0 | 40.3 | 22.8 |

### 9. Earnings-22 has no entity tags
- Format: `token|speaker|ts|endTs|punctuation|prepunctuation|case|tags`. There is no `wer_tags` column, and `wer_tags/<id>.wer_tag.json` returns 404.
- For file 4468679, the tags column holds only CONTRACTION 194, MONEY 65, FALLBACK 63, CARDINAL 51, ABBREVIATION 40, PERCENT 36, YEAR 20 and ALPHANUMERIC 13.
- The README has no Entity Labels section. The set is 125 files and about 119 h; its metadata is in `earnings22/metadata.csv`.
- ConEC's Earnings-22 references keep the same format with no entity labels.
- The HF mirror distil-whisper/earnings22 has a 'chunked' config with 57,391 segments carrying start_ts/end_ts (useful for extra dev audio, but unlabelled).
- **New in 2026:** arXiv 2604.07354, "Contextual Earnings-22" (custom-vocabulary contexts, keyword prompting and boosting baselines). HF `argmaxinc/contextual-earnings22` (updated 2026-07-07) has 772 test and 100 dev segments (a train parquet file also exists) with `keywords`, `dictionary`, `audio_start`, `audio_end`, `norm_text` and `is_flagged`; its license follows Earnings-22.

### 10. Contamination
- **OWSM:** the training data includes SPGISpeech (5,000 h of earnings calls) from v1 onward. OWSM v4 adds 166k h of cleaned YODAS (YouTube). OWSM-CTC v4 1B is trained on 320k h. So OWSM is **in-domain**, which means a lower baseline WER and less headroom. Executive and analyst names that occur 10 or more times in SPGISpeech were kept, so frequent names in these calls may already be familiar to the model. The SPGISpeech paper gives no date range, so whether the exact 2020 calls overlap is unknown. Weak signal against overlap: the SPGISpeech-only zipformer scores 43.1% EVENT WER (EVENT is about 73% COVID-19/COVID mentions) while Whisper large scores 2.78%. YODAS may contain posted earnings calls (unverified).
- **Whisper:** Earnings-21/22 were evaluation sets in the Whisper paper. De-duplication was done only against TED-LIUM 3. large-v3 training data is undisclosed, and earnings-call audio and transcripts are widespread online, so treat the risk as unknown to moderate.
- **Qwen2.5-7B (text):** the transcripts have been on GitHub since 2021 and on HF (including text-only gold-transcript mirrors from 2023), and transcripts of these calls are widely published online. A text-only corrector could look better than it is because it remembers the transcript. Mitigation: a memorisation probe (prefix → continuation entity recall), comparison against a recent call outside the model's data window, and reporting the text-only baseline alongside.
- **Project-wide note:** OWSM v3+ also trained on AMI, VoxPopuli and LibriSpeech training splits, so the other candidate datasets are in-domain for OWSM too.

### 11. Effort (my estimate; 2 students)
| Task | Person-days |
|---|---|
| Fetch audio (git sparse checkout or Revai wav) and ConEC; resample to 16 kHz | 0.5 |
| Segmenter from ConEC timestamps (≤30 s, split units over 30 s) + manifests (Kaldi/ESPnet or Lhotse/HF) | 1–1.5 |
| Boundary check (OWSM per-segment WER, fix outliers, optional CTC-segmentation fallback) | 1 |
| Entity spans per segment + label filtering + metrics (normaliser, entity WER, over-correction, abstention); +0.5 if fstalign is built | 1.5–2 |
| Context and retrieval resources (load lists; optionally rebuild phrase/cased lists from PDFs and participant names) | 0.5–1 |
| **Total** | **about 5–7 person-days** (roughly 3 calendar days for two people) |

Running cost is small: the test set is 10 h of audio.
- OWSM-CTC is non-autoregressive and fast.
- Whisper large-v3 and OWLS 9B should take a few GPU-hours at most.
- The Qwen2.5-7B agent over about 1,800 segments with 3–5 tool calls each should be a few GPU-hours with vLLM.

These compute figures are rough and were not benchmarked.

### 12. Recommended subsets
- **Test:** Eval-10 (11 calls, 10.32 h, about 1,820 segments, about 2,577 core-entity mentions under ConEC labels). If agent compute is limited, use about 1,070 entity-bearing segments plus about 250 entity-free segments.
- **Dev:** 4 non-Eval-10 calls from different sectors (e.g. 4364366 Mosaic, 4375653 Illumina, 4385388 Yeti, 4384744 Adtran; about 4.05 h, roughly 700 segments, roughly 1,000 core mentions). Use them for prompts and tools, few-shot examples and abstention thresholds.
- **Reserve:** the remaining 29 calls (about 25 h) as an extended test for the final system and key baselines if time allows.
- **Statistics:** report a paired bootstrap over segments and a cluster bootstrap over calls; the call-level one has wide confidence intervals with only 11 calls.
