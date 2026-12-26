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

## Independent native initialization and capacity study: P6a–P6e (December 23, 2026)

Two new randomly initialized research architectures (891,648 and 4,935,680 parameters) used a shared self-trained tokenizer and rotary position encoding. Three independent seeds per size used matched within-seed training sequences; each continuation restored its own optimizer state. The models are not the earlier 908,032-parameter line. These model sizes are experimental prototypes, not released weights.

P6a–P6d total 6,600 actual optimizer updates across all seeds and sizes. P6d ends at step 1,100 per branch, with approximately 570,000 cumulative prediction targets per branch (including end-of-sequence targets, not unique tokens). P6e is a separate 1,800-update diagnostic fork, not an addition to the promoted lineage. The study used existing CPU resources.

Mean text-prediction bits per UTF-8 byte (content only; lower is better) on separate public-source natural-prose research evaluations, compared within each stage:

| Stage | Small: parent to endpoint, A / B | Large: parent to endpoint, A / B | Matched bigram at endpoint, A / B |
|---|---|---|---|
| P6a (step 100) | 3.912 / 3.910 | 3.884 / 3.874 | 3.920 / 3.924 |
| P6b (100 to 300) | 3.870 to 3.679 / 4.127 to 3.941 | 3.845 to 3.515 / 4.126 to 3.717 | 3.389 / 3.511 |
| P6c (300 to 600) | 3.921 to 3.492 / 3.606 to 3.287 | 3.730 to 3.411 / 3.467 to 3.173 | 3.486 / 3.200 |
| P6d (600 to 1,100) | 3.354 to 3.095 / 3.317 to 3.007 | 3.240 to 2.999 / 3.191 to 2.883 | 3.172 / 3.128 |

P6a reports the endpoint only. Different held-out source documents were used in each stage; the rows are not a single longitudinal benchmark. Sources were segregated from training and screened for exact and near duplicates; semantic isolation is not guaranteed. Text segments from the same documents are correlated. In P6d, both sizes beat the matched bigram overall, but the larger model's advantage over the smaller one was only about 3.1% and 4.1% on the two sets, below the internal 5% paired threshold. More training data and steps were introduced together; the experiment does not isolate corpus composition or extrapolate to larger models.

P6e tested actual prior-exposure replay at 0%, 15%, and 30% with matched token and byte budgets. Differences in fresh natural-text loss were small (less than 0.5% between the larger model's replay arms); none met the separate 3% improvement threshold over the parent on both new sets. The parent was retained. Results are descriptive paired-seed research measurements, not statistical significance claims.

These verified internal receipts do not constitute a third-party replication. Accurate instruction following, exact copying, multi-step relation understanding, general task performance, and safety have not been established. No weights or holdout contents are released and no formal benchmark score, production readiness, or scale-up claim is made.

## Native language exposure and frozen transfer study: P6f–P6g and P6s (December 23–24, 2026)

The same independently initialized 891,648- and 4,935,680-parameter prototypes continued from step 1,100 to step 1,600 (P6f; 3,000 optimizer updates across six branches) and then to step 2,050 (P6g; 2,700 updates). At the latter checkpoint, each branch had approximately 1.01 million cumulative prediction targets, including EOS; this is exposure, not distinct tokens or the sum across seeds. Each within-seed pair used identical sequences. All runs used existing CPU resources.

Three-seed mean content bits per UTF-8 byte (lower is better) on newly segregated public-source natural-text research evaluations:

| Stage | Small: parent to candidate, A / B | Large: parent to candidate, A / B | Matched bigram at candidate, A / B |
| --- | --- | --- | --- |
| P6f | 3.153 to 3.023 / 3.159 to 2.987 | 3.046 to 2.894 / 3.058 to 2.870 | 3.195 / 3.214 |
| P6g | 2.972 to 2.897 / 2.918 to 2.834 | 2.887 to 2.805 / 2.779 to 2.723 | 3.086 / 3.070 |

The larger candidate improved by 4.98% / 6.15% in P6f but only 2.81% / 2.05% in P6g. Different source batches, data composition, and training exposure preclude a causal comparison or a single continuous benchmark curve. The larger model's matched-exposure advantage was below the internal 5% dual-batch scaling threshold in both stages. P6g did not meet the internal 3% dual-batch continuation threshold.

A separate frozen natural-text transfer check (P6s, zero weight updates) measured the same source batches across previously saved checkpoints. For the larger prototype, P6d to P6g changed mean BPB from 3.179 to 2.954 and 3.125 to 2.930, respectively. This supports natural-text prediction improvement across exposure levels, not an equal-compute causal study or demonstrated reasoning. The P6g size advantage on these two sets was 2.80% / 3.13%, still below the scaling threshold.

These are reviewed internal aggregate measurements, not third-party replication; source segregation and duplicate screening do not establish semantic isolation. Exact reproduction and consistent relational reasoning remain unresolved, no candidate was promoted, and no general task or safety score, weight release, or production claim is made.

## Native foundation frozen-checkpoint audit: P10h (December 25, 2026)

A read-only comparison of 12 saved checkpoints (four research stages, three random seeds each) used the same independently initialized 4,935,680-parameter prototype architecture and tokenizer. P6d is the retained reference; later P8a, P10b, and P10d are research candidates, not promoted versions. No additional optimizer updates, model releases, or new paid compute were made in this audit.

Two source-separated public-source natural-text evaluation batches contained 96 segments each, balanced between English and Chinese. The source and duplicate screening was performed before inference; segments may be correlated and semantic isolation is not established. The batches were new to this evaluation and are now consumed.

| Frozen stage | Step | A: Overall BPB | B: Overall BPB | A / B relative loss reduction vs. P6d |
| --- | ---: | ---: | ---: | --- |
| P6d | 1,100 | 3.542 | 3.557 | Reference |
| P8a | 2,178 | 3.228 | 3.251 | 8.89% / 8.61% |
| P10b | 2,242 | 3.050 | 3.075 | 13.91% / 13.54% |
| P10d | 2,242 | 3.056 | 3.073 | 13.73% / 13.62% |

All three seeds showed lower natural-text BPB for the later candidates relative to the retained reference. P10b and P10d trade off the two evaluation batches; there is no clear winner. These comparisons reflect different pretraining exposures, not an equal-compute causal or scaling experiment. Old-language retention and conditional association remain unresolved; a lower prediction loss does not establish reliable copying, contextual reasoning, instruction following, safety, or general task completion. No formal benchmark score or production claim is made. No weights, private links, test examples, prompts, raw traces, or third-party model comparisons are published.


## Native general foundation and compute-budget study: P12c–P12i (December 26, 2026)

The independently initialized 4,935,680-parameter research prototype underwent controlled natural-text continuation and retention studies. Three paired seeds were used. P12c completed 384 additional updates, reducing natural-text prediction BPB by 6.86% / 7.42% on two source-separated research evaluations; neither result establishes reliable context-conditioned factual association. P12e completed 768 additional updates and reduced prediction BPB by 3.02% / 2.77% on its own held-out natural-text sets; some historical language regressions remained. P12g was a separate 768-update, matched-budget replay-diversity branch from the same parent, not a sequential continuation of P12e. Its incremental prediction improvement over the matched control was below 1%, so the recipe was not promoted. These stages used different research texts and must not be read as a single benchmark curve.

P12h initialized and trained a separate 19,308,544-parameter prototype for a bounded engineering test, alongside the smaller size. P12i continued the two scratch configurations using the original verified checkpoints and optimizer states for one seed, and two new independently initialized seed pairs. P12i performed 484 new optimizer updates, or 516 including the 32-update engineering test; the smaller model used a larger token exposure in the near-equal estimated arithmetic-budget comparison. All runs used existing CPU resources. Neither architecture replaces the historical research candidate.

| P12i comparison | Smaller BPB, A / B | Larger BPB, A / B | Larger relative reduction, A / B |
| --- | --- | --- | --- |
| Matched training-data exposure | 4.741 / 4.638 | 4.716 / 4.588 | 0.52% / 1.08% |
| Near-matched estimated arithmetic budget | 4.452 / 4.354 | 4.716 / 4.588 | −5.94% / −5.37% |

P12i BPB includes end-of-sequence prediction costs in the numerator and uses UTF-8 content bytes as the denominator. The arithmetic budget is an approximate dense-FLOP proxy, not matched measured wall time. The held-out natural-text evaluations were frozen before training and are now consumed. In the matched-data comparison, English improved modestly, but Chinese prediction loss increased slightly across all three seeds; the aggregate scaling gate was not met. The larger model lost on all three seeds under the near-matched arithmetic budget. The experiment used very small training exposures and fixed optimizer settings; this does not establish that a larger model cannot benefit from more data or tuned optimization. It supports retaining the smaller research line for the current budget, not extrapolating to larger-scale capability.

These verified aggregates are text-prediction research, not formal benchmark scores, third-party replication, reasoning or general task performance evidence. No weights, training material, holdout examples, internal source identifiers, private links, or user data are published. The larger prototype is not promoted, and no product or model release is claimed.
