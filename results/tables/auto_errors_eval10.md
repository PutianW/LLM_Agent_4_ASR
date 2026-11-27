# Automatic error analysis: Agent on eval10 (`20261125-0341_agent_eval10_agent_v3`, code b7394ca)

Counts only; rules in `analysis/auto_errors.py`. Every edit is scored alone on h0. No hand labels.

## Proposed and kept edits

- Proposed 2030, kept 1113, rejected 917 (evidence rule only: 310, CTC check only: 287, both checks: 320).

| Kept edits | Harmful | Helpful | Neutral |
|---|---|---|---|
| edits | 358 | 450 | 305 |
| word errors added (sum of d) | 379 | -512 | 0 |
| word errors added inside core-entity spans | 27 | -139 | 0 |
| raise the errors inside core-entity spans | 25 | 0 | 0 |
| break a core entity | 23 | 0 | 0 |
| fix a core entity | 0 | 117 | 0 |
| exact (every edited region then matches the reference) | 0 | 359 | 0 |
| delete words only, removing a repetition | 3 | 0 | 0 |
| leave a word twice in a row | 53 | 4 | 15 |
| on a marked word (low confidence or 5-best difference) | 319 | 431 | 289 |
| origin: deletes only | 26 | 15 | 6 |
| origin: no new word | 7 | 10 | 37 |
| origin: reuses h0 words | 98 | 53 | 35 |
| origin: new words in Whisper | 35 | 65 | 60 |
| origin: new words in 5-best | 78 | 41 | 66 |
| origin: new words in lookup_terms | 44 | 22 | 27 |
| origin: new words in search_docs | 0 | 0 | 0 |
| origin: new words in redecode | 0 | 0 | 0 |
| origin: new words in several | 70 | 243 | 74 |
| origin: new words in combined | 0 | 1 | 0 |
| origin: new words in none | 0 | 0 | 0 |
| replacement at the edit's position in Whisper | 79 | 290 | 120 |
| replacement at the edit's position in 5-best | 172 | 233 | 138 |
| delete words only, supported only by Whisper | 4 | 1 | 2 |
| delete words only, supported only by 5-best | 16 | 1 | 2 |
| delete words only, supported only by lookup_terms | 0 | 0 | 0 |
| delete words only, supported only by search_docs | 0 | 0 | 0 |
| delete words only, supported only by redecode | 0 | 0 | 0 |

## Rejected edits

| Rejected by | Edits | Harmful | Helpful (exact) | Neutral | Fix an entity | New word in no evidence |
|---|---|---|---|---|---|---|
| evidence rule only | 310 | 187 | 44 (15) | 79 | 20 | 37 |
| CTC check only | 287 | 210 | 15 (7) | 62 | 7 | 0 |
| both checks | 320 | 288 | 8 (1) | 24 | 9 | 32 |

## Missed core entities (wrong in h0 and in the output): 652

- fix kept, undone by another kept edit: 0
- fixing edit rejected: 38
- offered, no fixing edit: 258
- not offered: 356
- fixing edit rejected: clean 14; by check {'evidence rule only': 21, 'CTC check only': 7, 'both checks': 10, 'mixed': 0}; clean by check {'evidence rule only': 6, 'CTC check only': 6, 'both checks': 2, 'mixed': 0}
- offered, no fixing edit: offered by {'Whisper': 179, '5-best': 27, 'lookup_terms': 98, 'search_docs': 5, 'redecode': 0}; the right words proposed in an edit that does not fix it: 31; no proposed edit in the segment: 57
- not offered: present in a 5-best alternative or transcript, but not beyond h0: 11; no proposed edit in the segment: 76
- correct form offered by any evidence: 291; by group: {'Whisper': 207, '5-best': 40, 'lookup_terms': 111, 'search_docs': 5, 'redecode': 0}; only by: {'Whisper': 155, '5-best': 8, 'lookup_terms': 64, 'search_docs': 4, 'redecode': 0}
- in segments without tool calls: 8; without proposed edits: 133

Checks: all passed.
