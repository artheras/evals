# Aria Native — research progress

Aria Native is an early random-initialization language-model research prototype, not a released product or a general-capability benchmark. This report is separate from the public task catalog and scored task runs.

## Controlled continuation: P1g (December 22, 2026)

- 908,032 parameters; six paired runs across three random seeds; 100 to 300 optimizer steps per run.
- 1,200 additional actual optimizer updates. Same training data and architecture within each seed.
- Metric: content bits per UTF-8 byte, excluding EOS (lower is better).
- The lower-BPB configuration in this controlled comparison at fixed step 300: small positional initialization and scaled output logits.
- Regression and holdout evaluations were separate from training; the previously independent English technical-text holdout is now consumed and may only be used for regression.

| Evaluation | Step 100 | Step 300 | Matched unigram | Matched bigram |
|---|---:|---:|---:|---:|
| Prior corpus regression | 4.257 | 3.954 | 4.944 | 4.161 |
| New corpus regression | 4.167 | 3.750 | 4.674 | 3.337 |
| Technical-text regression | 4.457 | 4.058 | 4.897 | 3.729 |
| Independent English technical-text at time of run (160 records) | 3.634 | 3.398 | 4.464 | 2.925 |


All three seeds improved on the independent-at-run English text. The lower-BPB configuration beat the matched unigram baseline; the independent English test remained behind the matched bigram baseline. This is evidence of small-scale language-model learning, not of general intelligence or production readiness. No weights, raw data, private paths, holdout examples, or task scores are published here. No third-party model comparison is included.
