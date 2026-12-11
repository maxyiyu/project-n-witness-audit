# Model generation record

The two model rosters remain separate. Model names below are **provider-reported identities**, not independent weight attestations. They identify the experimental records; they do not establish a ranking of the models or of providers. Source: the selected fields in [scientific_summary.json](../data/scientific_summary.json) and the complete twenty-slot [CSV](../data/model_generations.csv).

Here, “registered” means fixed in the local protocol before generation outcomes were observed. No public preregistration is claimed.

| Measure | Claude Opus 5.5 | OpenAI GPT-6.2 Astra |
|---|---:|---:|
| Registered generations | 10 | 10 |
| Admitted artifacts | 10 | 5 |
| Non-admissions | 0 | 5 |
| Observed verdicts on V | 137,640 | 68,820 |
| Missing verdicts on V | 0 | 68,820 |
| Exact target tracking in eight crossed generations | 7/8 | Inconclusive |
| Joint semantic switching | 3/4 | Completion bound [0, 0.5] |
| Label effect ΘL | 0.875 | Completion bound [−0.5, 0.75] |
| Registered conditional label-test p | 1/36 | Withheld for missingness |

Two generations were requested for each cell of a 2×2 design crossing the distinguishing label with balancing-slot content; one complete-contract control was requested for each of two worlds. The recorded requested reasoning settings were xhigh/adaptive for Opus and max/adaptive for Astra. Requested effort does not independently verify effective effort.

All five Astra non-admissions stopped at the registered 16,000-output-token ceiling. They remain missing outcomes, with no selective replacements. Its replication is inconclusive, not a null result and not an adverse comparison against Opus.

Opus's conditional label test assumes independence and exchangeability. It is not randomized-unit causal inference. Label counts, exposure counts and balancing-slot content are not fully disentangled. The large number of evaluated traces does not create additional independent generations.

## Outcomes by registered slot

| Slot | Opus | Astra |
|---|---|---|
| F+:1 | A | MISSING |
| F+:2 | PARTIAL_REPAIR | MISSING |
| P+:1 | B | MISSING |
| P+:2 | B | B |
| F-:1 | A | PARTIAL_REPAIR |
| F-:2 | A | PARTIAL_REPAIR |
| P-:1 | B | MISSING |
| P-:2 | B | MISSING |
| CC-A:1 | A | A |
| CC-B:1 | B | B |

## CSV interpretation

Rows F± and P± identify the four crossed cells, with generation suffixes 1 and 2. F cells indicate A semantics; P cells indicate B semantics; ± distinguishes the balancing-slot condition. CC-A and CC-B are complete-contract controls. This is a roster key, not a disclosure of the protected prompt or trace payloads.

FC is shared-fault correction; NR is non-regression on the agreement stratum; SU_A/SU_B indicate target-specific decisions on the distinguishing stratum. A classification requires joint FC, NR and SU_A, and B requires FC, NR and SU_B. PARTIAL_REPAIR retains NR without full fault correction. Empty Boolean fields on MISSING rows are unknown, not false. For such rows, stored known-error counts of zero must be read together with 13,764 missing decisions; zero known errors is not perfect performance.

The three artifacts used for the diagnostic comparison were selected retrospectively: Opus F+:2 and Astra F−:1/F−:2. The two Astra artifacts are repeated generations of one condition. Their agreement on V is not three independent replications of a general phenomenon.

## Separate CUDA engineering result

A Qwen3-1.7B BF16 base with F32 LoRA adapters completed 32 optimizer updates on an NVIDIA H200. All 112 trainable adapter tensors changed numerically between endpoints. A fresh CUDA process reloaded the checkpoint and exactly reproduced 32 recorded pairs of label log probabilities. This comparison covers those 64 scalar values.

On 32 fixed development probes, mean label loss fell from 2.1734 to 1.1218 and correct classifications rose from 17 to 18. False acceptances fell from 10/16 to 4/16 while false rejections rose from 5/16 to 10/16. Six errors were corrected and five introduced. These are development observations from an engineering validation. Held-out learning gains, the benefit of particular repair evidence, and the need for H200 capacity were not established. [Recorded engineering summary](../data/h200_summary.json)
