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

## Learning-rate continuation: P1h (December 22, 2026; corrected December 23)

- Same 908,032-parameter architecture, three paired seeds, nominal checkpoint index 300 to 500, 1,200 additional optimizer updates on CPU.
- Both branches used identical training exposure within each seed. The branch labeled 0.0003 had lower observed mean BPB than the 0.0001 branch. All evaluations were previously consumed regressions, not new blind tests.
- **Correction (December 23, 2026):** A post-run checkpoint audit across all three seeds confirmed that the second branch inherited optimizer state mutated by the first branch, despite reloading identical parent model weights. Each branch performed 200 new updates; the actual optimizer counters at the nominal step 500 endpoints were 500 and 700, respectively. The observed BPB values are retained, but the contrast does not isolate the effect of learning rate. No treatment-effect, scaling, or promotion decision is supported by this comparison.

| Evaluation | Step 300 | Step 500 (0.0001) | Step 500 (0.0003) | Matched bigram |
|---|---:|---:|---:|---:|
| Prior corpus regression | 3.954 | 3.882 | 3.868 | 4.146 |
| Technical corpus regression | 3.750 | 3.628 | 3.555 | 3.320 |
| Infrastructure technical-text regression | 4.058 | 3.941 | 3.876 | 3.713 |
| English technical-text regression | 3.398 | 3.300 | 3.239 | 2.914 |

No architecture expansion or production checkpoint replacement was performed. The improvement does not establish reasoning or task proficiency.

## Frozen-checkpoint generalization: P1i (December 22, 2026)

An independent-at-run bilingual technical-prose set (128 records, paired translations) was evaluated using nine existing checkpoints across three seeds. No optimizer updates were performed. The source material was held apart from training; it is now consumed and will be treated as regression data. Translations are not independent authorship.

| Evaluation | Step 300 | Step 500 (0.0001) | Step 500 (0.0003) | Matched bigram (step 500) |
|---|---:|---:|---:|---:|
| Overall | 3.762 | 3.628 | 3.544 | 3.282 |
| English | 3.587 | 3.486 | 3.426 | 3.120 |
| Chinese | 3.957 | 3.785 | 3.674 | 3.460 |

All three seeds improved relative to step 300; both languages remained behind the matched bigram baseline. These frozen-checkpoint measurements remain descriptive; the step 500 branches inherit the P1h optimizer-state confound described above, so their differences do not isolate the effect of learning rate. This measures predictive text loss, not code execution, translation accuracy, or instruction-following.

## Matched-exposure corpus diversification: P2a (December 22, 2026; corrected December 23)

A continuation from nominal checkpoint index 500 to 700 used three paired seeds and 1,200 additional actual optimizer updates. The diverse arm replaced four of sixteen segments per batch with historical natural prose spanning four domains. Paired arms matched raw UTF-8 byte exposure, not necessarily token count. There were 1,200 added training segments and 300 held-out segments from separate books and authors within the same provider. The held-out set is now consumed.

| Evaluation | Step 500 | Step 700 control | Step 700 diverse | Diverse matched bigram |
|---|---:|---:|---:|---:|
| Prior corpus regression | 3.868 | 3.784 | 3.707 | 3.839 |
| Technical corpus regression | 3.555 | 3.456 | 3.461 | 3.289 |
| Infrastructure technical-text regression | 3.876 | 3.779 | 3.787 | 3.690 |
| English technical-text regression | 3.239 | 3.119 | 3.134 | 2.896 |
| Bilingual technical-text regression | 3.544 | 3.425 | 3.426 | 3.261 |
| Historical prose held out by author (at run time) | 3.911 | 3.834 | 3.615 | 3.802 |
| Historical prose, English | 3.296 | 3.215 | 3.170 | 3.034 |
| Historical prose, Chinese | 4.535 | 4.464 | 4.066 | 4.581 |

The diverse arm had 5.73% lower observed pooled historical-prose BPB than the control, with a lower value in every paired seed. Chinese historical prose beat its matched bigram, but English did not. All technical regressions improved relative to the nominal step 500 parent, while their aggregate BPB was slightly worse than the control at nominal step 700. The corpus is historical prose, not a modern general-language or task-level benchmark.

**Correction (December 23, 2026):** The checkpoint audit confirmed the same optimizer-state sharing defect in P2a across all three seeds. The actual optimizer counters at the nominal step 700 endpoints were 900 (control) and 1100 (diverse); each branch performed 200 new updates. The upstream parent also carries P1h's optimizer-state history. These data therefore do not isolate corpus-composition effects. Both arms and historical measured values are retained; a fresh, optimizer-isolated comparison is required before a causal claim. No scaling or release decision is made from these measurements.

The December 23 correction changes experimental interpretation, not the numeric BPB tables. P1g independently loaded each branch and all inspected terminal optimizer counters matched at 300; the specific cross-branch optimizer-state sharing defect was not detected in that phase. Subsequent affected comparisons will remain descriptive until a controlled rerun is independently reviewed.

These reports contain research-level aggregate measurements only. No experiment here is a formal product benchmark or a general intelligence claim.
