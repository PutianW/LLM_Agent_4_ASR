# Planning-time research notes (read-only snapshot, 2026-11-11)

These notes were written while planning P10. Each fact carries [V] (verified against the cited source) or [U] (unverified).

- **PLAN.md wins.** When a note and PLAN.md disagree, follow PLAN.md.
- **Known contradictions, already resolved:**
  - Note 02 originally said the Voice Memory code is public. It is gated (gated: auto, CC-BY-NC-SA-4.0); see note 01. Note 02 now carries a correction.
  - HyPoradise licence: note 01 says CC-BY-NC-4.0, note 05 says MIT (the HF data card). Treat it as non-commercial.
  - Note 02's RECOVER line ("precision drops 7-9 pp") paraphrases the paper's prose about Earnings-21 and Common Voice. PLAN.md Appendix D quotes Table 2 instead (1-Best + GPT-4o: precision 93.25 -> 88.74, recall 70.07 -> 80.71).
  - `ami_deep.py`'s ROLE list misses about 8 capitalised role phrases in AMI eval (e.g. 'User Interface person', 'Industrial Expert'), so its 71 eval targets include them. W2-A4 removes them (PLAN.md §10.2).
- **Scripts:** the `scripts/` folder mentioned in the notes was moved: `edit_eval.py` to `eval/`; `e21_stats.py`, `conec_stats.py`, `e21_split_counts.py` to `data_prep/earnings21/`; `ami_ne_stats.py`, `ami_deep.py`, `ami_series.py` to `data_prep/ami/`; `check_plan.py` to `scripts/`.
- The LibriSpeech/HyPoradise helper scripts mentioned in note 05 were not kept; W1-B6 re-implements what it needs.
- Raw downloads from the planning session are not in the repo.
