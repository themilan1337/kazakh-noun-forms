# A linear discriminative baseline on the 10,000 forms

Our own small implementation, run on `data/kazakh_nouns_10k.txt` and `data/kazakh_noun_embeddings_10k.txt` on 6 December 2026.
It is not JudiLing and not a replication of anyone else's notebook; it is a check of what a plain
linear mapping does with these files and where the splits bite. The 50-row hand check of the data
(`data/sample_50_for_check.csv`) is not done yet, so every number below rests on unchecked analyser labels.

## Method

- **Cues:** binary triphones of `#word#` (2,087 to 2,303 triphones, depending on the split, counted on the training rows).
- **Meanings:** (a) the 300 fastText numbers per form; (b) "simulated features", a vector made from the labels: one
  dimension per lemma (694) plus one per case, number and possessive value (15).
- **Comprehension:** ridge regression from cues to meanings (dual form, weighted rows). A test form counts as recognised
  when the predicted meaning is closest, by correlation, to the true meaning among all 9,996 forms (top 1) or is among the 5 closest.
- **Production:** ridge regression from meanings to triphone support, then a beam search over triphone chains
  (beam 40, 8 successors per step); of the finished chains, the one whose triphones correlate best with the support is the output.
  Exact match with the target spelling counts. Sanity check: with the true triphone vector as support the search returns the
  target for 96.5% of 200 random test forms, so the search is not the bottleneck (the mapping is).
- **Weights:** equal; frequency; log frequency (a frequency-informed fit weights each training row).
- **Tuning:** ridge strength chosen on the `dev` rows of each split from 0.01, 0.1, 1, 3, 10, 30, 100 (production: 0.01 to 100); the test rows are used once.
- **Control:** with the training meanings shuffled, top 1 is 0.1% (random), 0.0% (cell) and 0.0% (lemma).

## Results (test rows, in %)

| Split | Test forms | Meanings | Weights | Top 1 | Top 5 | Production exact |
|---|---|---|---|---|---|---|
| random | 1000 | fastText | equal | 82.1 | 96.0 | 10.3 |
| random | 1000 | fastText | log frequency | 78.5 | 95.3 | n/a |
| random | 1000 | fastText | frequency | 50.5 | 92.6 | 3.6 |
| random | 1000 | simulated features | equal | 99.0 | 99.7 | 26.9 |
| cell | 1530 | fastText | equal | 57.1 | 87.1 | 5.5 |
| cell | 1530 | fastText | log frequency | 53.8 | 84.1 | n/a |
| cell | 1530 | fastText | frequency | 42.7 | 84.9 | 1.6 |
| cell | 1530 | simulated features | equal | 73.8 | 97.7 | 15.9 |
| lemma | 1003 | fastText | equal | 3.4 | 12.7 | 0.1 |
| lemma | 1003 | fastText | log frequency | 2.6 | 10.2 | n/a |
| lemma | 1003 | fastText | frequency | 2.3 | 9.0 | 0.0 |
| lemma | 1003 | simulated features | equal | 0.1 | 0.6 | 0.0 |

What stands out:

1. **Lexeme versus ending.** With fastText meanings on the cell split, the top-1 form has the right lexeme for 99.0% of the test
   forms but the right case, number and possessive combination for only 57.3%. On the random split the figures are 98.8% and 83.1%.
   The vectors identify the word well and the grammatical ending poorly, so the weak point is the meaning space, not the cues.
2. **Unseen lemmas** cannot be recognised from a lemma's cues alone (3.4% top 1, median rank 113 of 9,996): a new lemma has no meaning to learn.
   Only 28% of the lemma-split test forms even consist of triphones seen in training, so production there has a ceiling of 28%.
3. **Frequency weighting.** Frequency weights lower accuracy here (50.5% against 82.1% on the random split) because a few forms carry most of the weight; log frequency is close to equal weights.
   This set was balanced by cell and the frequency median is 11, so it is a weak test of frequency-informed learning. A set sampled in proportion to corpus frequency would test it properly.
4. **Production** from 300 fastText numbers is weak even on training forms (about 17% of 200 training forms, same search), so it is limited by the linear map.
5. **Bare stems** (nominative singular, no possessive, 22 test forms on the random split) are never top 1 (ranks 2 to 17 for most of them): their triphones are contained in every inflected form of the same lemma.

`by_ending.png` shows top-1 comprehension by case, number, possessive and number of morphs for the random and cell splits.

## Limits

One run per split, no repeated draws, so no error bars. In the weighted fits the frequency multiplies each row's squared error; other implementations of frequency-informed learning may scale the rows differently, and that was not compared. Hyperparameters were tuned on a grid on `dev`. Meanings in the fastText space and frequencies come from
different corpora. The labels come from Apertium-kaz and have not been hand-checked yet.

## Files and rerun

- `dlm_baseline.py` writes `results.json` and `by_form.csv` (every test form with its comprehension rank and produced form; takes about 10 minutes):
  `uv run --with numpy python baseline/dlm_baseline.py`
- `charts.py` draws `by_ending.png`: `uv run --with matplotlib python baseline/charts.py`
