# Data provenance

The dataset itself is not stored here (150,829,308 bytes as ARFF,
~69 MB gzipped — too large to keep in the repo). `../analysis.py`
downloads it automatically on first run and verifies its checksum.

- Dataset: ULB credit-card fraud dataset — transactions by European
  cardholders over two days in September 2013, collected with Worldline
  and the Machine Learning Group of Université Libre de Bruxelles.
- Source used: OpenML dataset 1597 ("creditcard"), public, no credentials.
  - Dataset page: https://www.openml.org/d/1597
  - Download URL: https://openml.org/data/v1/download/1673544/creditcard.arff
  - API record: https://www.openml.org/api/v1/json/data/1597
- Downloaded: 2026-12-27
- File: `creditcard.arff`, 150,829,308 bytes
- MD5: `178bcf9bb1f31a3dfe12d0e577884add` — matches the checksum OpenML
  publishes for dataset 1597 (verified on download and on re-download).
- Verified contents: 284,807 rows; 492 frauds (0.1727%); 284,315
  legitimate; 0 missing values; columns Time, V1–V28 (PCA components),
  Amount, Class. Time spans 0–172,792 seconds (48.0 hours).
- Licence as listed on OpenML: Public.
- Citation requested by the dataset authors: Andrea Dal Pozzolo,
  Olivier Caelen, Reid A. Johnson and Gianluca Bontempi, "Calibrating
  Probability with Undersampling for Unbalanced Classification,"
  Symposium on Computational Intelligence and Data Mining (CIDM), IEEE, 2015.

To reproduce: `cd .. && .venv/bin/python analysis.py`
(it fetches the file into this folder, checks the MD5, and runs the
full analysis; delete `creditcard.arff` afterwards if space matters).
