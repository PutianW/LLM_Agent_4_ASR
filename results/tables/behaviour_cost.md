| Split | System | run_id | Tool calls / seg | Prompt tokens / seg | Completion tokens / seg | Thought tokens | Latency / seg (s) | Wall time (h) | Tool-server GPU (h) | API $ |
|---|---|---|---|---|---|---|---|---|---|---|
| eval10 | B0 | 20261125-0340_b0_eval10_b0 | 0.00 | 0 | 0 | 0 | 0.0 | 0.00 | 0.00 | 0.00 |
| eval10 | B1-Q | 20261125-0343_b1q_eval10_b1q | 0.00 | 2,550 | 69 | 0 | 7.1 | 0.23 | 0.00 | 0.00 |
| eval10 | B1-F | 20261125-0342_b1f_eval10_b1f | 0.00 | 2,504 | 85 | 109,213 | 4.8 | 0.31 | 0.00 | 4.47 |
| eval10 | Agent (ReAct v3, full harness) | 20261125-0341_agent_eval10_agent_v3 | 4.32 | 13,844 | 530 | 0 | 63.4 | 2.05 | 0.88 | 0.00 |
| eval10 | E2 (a) fixed pipeline, CTC check only | 20261125-0357_agent_eval10_agent_fixed | 5.57 | 1,411 | 121 | 0 | 54.8 | 1.76 | 0.64 | 0.00 |
| eval10 | E3 no tools | 20261125-0546_agent_eval10_agent_e3_none | 0.00 | 760 | 60 | 0 | 5.6 | 0.18 | 0.00 | 0.00 |
| eval10 | E3 ASR tools only | 20261125-0543_agent_eval10_agent_e3_asr | 4.23 | 11,862 | 427 | 0 | 27.2 | 0.88 | 0.41 | 0.00 |
| eval10 | E3 knowledge tools only | 20261125-0545_agent_eval10_agent_e3_kb | 3.85 | 9,192 | 446 | 0 | 26.9 | 0.86 | 0.00 | 0.00 |
| eval10 | E4 without the output contract | 20261125-0401_agent_eval10_agent_e4_nocontract | 4.31 | 13,370 | 506 | 0 | 52.8 | 1.71 | 0.46 | 0.00 |
| testB | B0 | 20261125-0637_b0_testB_b0 | 0.00 | 0 | 0 | 0 | 0.0 | 0.00 | 0.00 | 0.00 |
| testB | B1-Q | 20261125-0641_b1q_testB_b1q | 0.00 | 2,666 | 68 | 0 | 7.4 | 0.57 | 0.00 | 0.00 |
| testB | B1-F | 20261125-0639_b1f_testB_b1f | 0.00 | 2,614 | 78 | 281,085 | 5.6 | 0.86 | 0.00 | 11.00 |
| testB | Agent (ReAct v3, full harness) | 20261125-0638_agent_testB_agent_v3 | 4.33 | 13,875 | 518 | 0 | 32.3 | 2.48 | 2.28 | 0.00 |

- Tool calls, tokens and latency are per segment; prompt tokens add up every LLM call of the segment.
- Tool-server GPU counts the GPU time of the agent's own computed tool calls (Whisper, OWSM verify, the embedder); the harness's CTC-check verify calls and vLLM's time are not in it.
- The runs of a split ran 3 at a time on one L40S (g6e.2xlarge, $2.24/h), so wall times overlap: the GPU time of the queues was 2.95 h (Eval-10, 9 runs) and 2.50 h (Test-B, 4 runs).
- API $ is Gemini (gemini-3.8-flash at $0.75 / $3.75 per 1M input / output tokens; thoughts billed as output).
