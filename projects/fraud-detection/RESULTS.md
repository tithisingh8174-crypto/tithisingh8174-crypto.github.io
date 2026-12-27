# Project 4 — Credit-card fraud detection: results

Headline: on 56,962 held-out transactions containing 98 frauds, the model
caught **84 of 98 frauds (85.7% recall)** with **13 false alarms**
(2.3 per 10,000 transactions; 86.6% precision), cutting the modelled cost
of fraud by **80.5%** versus flagging nothing. A "never fraud" rule scores
99.83% accuracy on this data and catches nothing — which is the point of
the project.

## Dataset provenance and verification

- ULB credit-card fraud dataset (European cardholders, two days,
  September 2013; Worldline + MLG, Université Libre de Bruxelles),
  via OpenML dataset 1597 ("creditcard"), public, no credentials.
- Download URL: https://openml.org/data/v1/download/1673544/creditcard.arff
- Downloaded 2026-12-27; 150,829,308 bytes;
  MD5 `178bcf9bb1f31a3dfe12d0e577884add`, matching OpenML's published
  checksum for dataset 1597. The file is not kept in the repo (too
  large); `analysis.py` re-downloads and re-verifies it. See
  `data/README.md`.
- Verified: **284,807 rows; 492 frauds (0.1727%); 284,315 legitimate;
  0 missing values.** Columns: Time, V1–V28 (PCA components), Amount,
  Class. Time spans 0–172,792 s (48.0 hours).
- 1,081 exact duplicate rows; kept, not removed (they may be distinct
  transactions that coincide after PCA anonymisation).
- Fraud amounts: mean 122.21, median 9.25, total 60,127.97.
  Legitimate amounts: mean 88.29, median 22.00. (Frauds skew small —
  median well below legitimate — with a long tail pulling the mean up.)
  The source does not state a currency; amounts are in dataset units.
- "Never fraud" accuracy on the full data: **99.8273%**.

## Method

- Features: V1–V28 plus log(1 + Amount). `Time` dropped: it is seconds
  elapsed since the first transaction over two days, not a clock feature
  a deployed model could use as-is.
- Stratified 80/20 split, random_state=42:
  train 227,845 rows / 394 frauds (0.1729%);
  test 56,962 rows / 98 frauds (0.1720%); test fraud value 10,644.93.
- Models, both class-weighted ("balanced"):
  - Logistic regression, StandardScaler fit on train only (pipeline).
  - HistGradientBoosting (300 iterations, learning rate 0.06,
    max 31 leaves, no early stopping).
- Threshold chosen by cost on 5-fold out-of-fold predictions **within
  the train set only**, then applied once to the test set. Cost model:
  a missed fraud costs its transaction amount; a false alarm costs an
  assumed **10** (review cost, dataset units). No test data was used to
  pick the threshold.
- Environment: Python 3.12.3, scikit-learn 1.10.0, pandas 3.1.2,
  numpy 2.5.5, in `.venv/` under this folder.

## Results (held-out test set)

| Model | PR-AUC (avg. precision) | ROC-AUC |
|---|---|---|
| Random ranking (baseline = fraud rate) | 0.0017 | 0.5000 |
| Logistic regression (class-weighted) | 0.7078 | 0.9705 |
| HistGradientBoosting (class-weighted) | **0.8769** | **0.9804** |

Operating point (HistGradientBoosting, threshold 0.2691, chosen on train):

- Caught 84 of 98 frauds; missed 14. **Recall 85.7%.**
- 13 false alarms; 56,851 legitimate passed. **Precision 86.6%.**
- False alarms: **2.28 per 10,000 transactions.**
- Fraud value caught 8,703.83 of 10,644.93 (**81.8%** — below recall,
  because some missed frauds were larger than average);
  missed value 1,941.10.
- Total modelled cost: 1,941.10 (missed) + 130.00 (13 × 10 review)
  = **2,071.10**, versus 10,644.93 if nothing is flagged:
  **saving 8,573.83 (80.5%)**.

Sensitivity — false-alarm cost assumption (threshold re-chosen on train
out-of-fold predictions each time; test outcomes shown):

| Review cost | Threshold | Precision | Recall | Caught | False alarms | Total cost |
|---|---|---|---|---|---|---|
| 1 | 0.0001 | 0.052 | 0.929 | 91/98 | 1,644 | 1,782.71 |
| 5 | 0.2691 | 0.866 | 0.857 | 84/98 | 13 | 2,006.10 |
| 10 | 0.2691 | 0.866 | 0.857 | 84/98 | 13 | 2,071.10 |
| 25 | 0.2691 | 0.866 | 0.857 | 84/98 | 13 | 2,266.10 |
| 50 | 0.6353 | 0.892 | 0.847 | 83/98 | 10 | 2,466.00 |
| 100 | 0.6353 | 0.892 | 0.847 | 83/98 | 10 | 2,966.00 |

The operating point is stable for review costs of 5–25. At a review cost
of 1 the cost function alone says flag almost everything suspicious
(1,644 reviews to catch 7 more frauds) — a reminder that review capacity,
not just unit cost, binds in practice.

## Assumptions

- False alarm (review) cost = 10 amount units; sensitivity 1–100 above.
- A caught fraud saves its full amount; a missed fraud loses its full
  amount. No chargeback fees, recovery, or customer-friction costs.
- Amounts treated as one currency unit; source does not state currency.
- Random stratified split: test transactions are interleaved in time with
  train. A time-based split would be a stricter test of deployment.

## Limitations

- V1–V28 are PCA-anonymised: the model can rank transactions but cannot
  say *why* in business terms. No feature here maps to merchant, channel
  or behaviour, so nothing in this project explains fraud drivers.
- Two days of data from one European portfolio in 2013. Fraud patterns,
  amounts and base rates will have moved; the 0.17% rate and the chosen
  threshold would not transfer unchanged.
- Only 98 frauds in the test set: each fraud is ~1 point of recall, so
  recall/precision carry wide uncertainty (roughly ±7 points at 95%
  confidence for recall). PR-AUC comparisons are more stable than any
  single threshold's counts.
- Duplicate rows kept; if some are true duplicates split across train
  and test, scores are mildly optimistic.
- Educational project on public research data, not a production system
  and not financial advice.

## Figures quoted in section.html (cross-check list)

284,807 transactions; 492 frauds; 0.17% fraud rate (0.1727%);
99.83% "never fraud" accuracy; train 227,845 / 394 frauds;
test 56,962 / 98 frauds; test fraud value 10,644.93;
logistic regression PR-AUC 0.708, ROC-AUC 0.971;
gradient boosting PR-AUC 0.877, ROC-AUC 0.980;
random PR-AUC baseline 0.0017;
threshold 0.27 (0.2691); caught 84/98; missed 14; false alarms 13;
precision 86.6%; recall 85.7%; 2.3 false alarms per 10,000;
value caught 8,703.83 (81.8%); missed value 1,941.10;
review cost assumption 10; total cost 2,071.10 vs 10,644.93 flagging
nothing; saving 80.5%; fraud median amount 9.25 vs legitimate 22.00;
fraud mean 122.21; sensitivity table as above.
Interactive slider and PR curve are computed from the same test-set
predictions (`threshold_table.json`, `pr_curve.json`, regenerated by
`analysis.py`); the slider is descriptive of held-out performance at
each threshold, while the marked operating threshold was chosen on
train data only.
