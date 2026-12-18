# Morphological Audit: 50-Row Sample and Full 9,996-Row Dataset

Automated rule check (`src/kazforms/validator.py`, run via `scripts/audit_morphology.py`) covering Kazakh Cyrillic spelling, nominal slot order (`stem + plural + possessive + case`), Apertium-kaz tag agreement, stem alternations, front/back vowel harmony, progressive consonant assimilation, possessive-conditioned case allomorphy, corpus frequency (`>= 3`), and 300-dimensional fastText embedding alignment.

## Summary

- **50-row random sample (`data/sample_50_for_check.csv`):** **50 / 50 ok**, 0 boundary shifts, 0 errors. Every form is a grammatical Kazakh noun form with matching lemma, tags, segmentation, frequency, and finite 300-d embedding.
- **Full dataset (`data/kazakh_nouns_10k.txt`):** **9,948 / 9,996 (99.52%)** pass every rule with zero exceptions; **48 rows (0.48%)** across 4 Russian/international loanword lemmas (`акт`, `факт`, `журналист`, `процесс`) are valid inflected Kazakh words with exact labels where `segment.py` shifts the surface morph boundary across an epenthetic vowel or degeminated cluster; **0** uncategorised errors.

## Itemized 50-Row Audit Table

| # | Word | Freq | Lemma | Num | Poss | Case | Segmentation | Emb L2 | Status | Verified Kazakh Rules |
|---:|---|---:|---|---|---|---|---|---:|---|---|
| 1 | `айтыстардың` | 12 | `айтыс` | pl | none | gen | `айтыс-тар-дың` | 0.484 | **ok** | back harmony; pl:-тар; case(gen):-дың |
| 2 | `аралының` | 21 | `арал` | sg | 3 | gen | `арал-ы-ның` | 0.668 | **ok** | back harmony; poss(3):-ы; case(gen):-ның |
| 3 | `ауруларды` | 65 | `ауру` | pl | none | acc | `ауру-лар-ды` | 0.604 | **ok** | back harmony; pl:-лар; case(acc):-ды |
| 4 | `ауруларынан` | 15 | `ауру` | pl | 3 | abl | `ауру-лар-ы-нан` | 0.472 | **ok** | back harmony; pl:-лар; poss(3):-ы; case(abl):-нан [3rd-poss n-form] |
| 5 | `ағымдарының` | 9 | `ағым` | pl | 3 | gen | `ағым-дар-ы-ның` | 0.417 | **ok** | back harmony; pl:-дар; poss(3):-ы; case(gen):-ның |
| 6 | `ақсақалдар` | 234 | `ақсақал` | pl | none | nom | `ақсақал-дар` | 0.521 | **ok** | back harmony; pl:-дар |
| 7 | `базарларда` | 46 | `базар` | pl | none | loc | `базар-лар-да` | 0.441 | **ok** | back harmony; pl:-лар; case(loc):-да |
| 8 | `банктерімен` | 4 | `банк` | pl | 3 | ins | `банк-тер-і-мен` | 0.418 | **ok** | front harmony; loanword final -к/-г front rule; pl:-тер; poss(3):-і; case(ins):-мен [invariant] |
| 9 | `билеттерімізді` | 3 | `билет` | pl | 1pl | acc | `билет-тер-іміз-ді` | 0.335 | **ok** | front harmony; pl:-тер; poss(1pl):-іміз; case(acc):-ді |
| 10 | `болашақтың` | 63 | `болашақ` | sg | none | gen | `болашақ-тың` | 0.469 | **ok** | back harmony; case(gen):-тың |
| 11 | `буынының` | 11 | `буын` | sg | 3 | gen | `буын-ы-ның` | 0.658 | **ok** | back harmony; poss(3):-ы; case(gen):-ның |
| 12 | `дауысына` | 45 | `дауыс` | sg | 3 | dat | `дауыс-ы-на` | 0.627 | **ok** | back harmony; poss(3):-ы; case(dat):-на [3rd-poss n-form] |
| 13 | `жарықпен` | 13 | `жарық` | sg | none | ins | `жарық-пен` | 0.545 | **ok** | back harmony; case(ins):-пен [invariant] |
| 14 | `жетекшім` | 4 | `жетекші` | sg | 1sg | nom | `жетекші-м` | 0.360 | **ok** | front harmony; poss(1sg):-м |
| 15 | `жоспары` | 665 | `жоспар` | sg | 3 | nom | `жоспар-ы` | 0.621 | **ok** | back harmony; poss(3):-ы |
| 16 | `заңгерлерін` | 3 | `заңгер` | pl | 3 | acc | `заңгер-лер-і-н` | 0.388 | **ok** | front harmony; pl:-лер; poss(3):-і; case(acc):-н [3rd-poss n-form] |
| 17 | `кеудеге` | 11 | `кеуде` | sg | none | dat | `кеуде-ге` | 0.660 | **ok** | front harmony; case(dat):-ге |
| 18 | `кодекстерде` | 3 | `кодекс` | pl | none | loc | `кодекс-тер-де` | 0.442 | **ok** | front harmony; pl:-тер; case(loc):-де |
| 19 | `командаларда` | 4 | `команда` | pl | none | loc | `команда-лар-да` | 0.369 | **ok** | back harmony; pl:-лар; case(loc):-да |
| 20 | `машинам` | 6 | `машина` | sg | 1sg | nom | `машина-м` | 0.373 | **ok** | back harmony; poss(1sg):-м |
| 21 | `мейрамханаларға` | 12 | `мейрамхана` | pl | none | dat | `мейрамхана-лар-ға` | 0.339 | **ok** | back harmony; pl:-лар; case(dat):-ға |
| 22 | `мәлімдемеге` | 70 | `мәлімдеме` | sg | none | dat | `мәлімдеме-ге` | 0.388 | **ok** | front harmony; case(dat):-ге |
| 23 | `мәселемізді` | 23 | `мәселе` | sg | 1pl | acc | `мәселе-міз-ді` | 0.363 | **ok** | front harmony; poss(1pl):-міз; case(acc):-ді |
| 24 | `назарын` | 604 | `назар` | sg | 3 | acc | `назар-ы-н` | 0.813 | **ok** | back harmony; poss(3):-ы; case(acc):-н [3rd-poss n-form] |
| 25 | `нүктелер` | 8 | `нүкте` | pl | none | nom | `нүкте-лер` | 0.703 | **ok** | front harmony; pl:-лер |
| 26 | `ойындармен` | 4 | `ойын` | pl | none | ins | `ойын-дар-мен` | 0.463 | **ok** | back harmony; pl:-дар; case(ins):-мен [invariant] |
| 27 | `отырысынан` | 70 | `отырыс` | sg | 3 | abl | `отырыс-ы-нан` | 0.507 | **ok** | back harmony; poss(3):-ы; case(abl):-нан [3rd-poss n-form] |
| 28 | `партиямыздың` | 21 | `партия` | sg | 1pl | gen | `партия-мыз-дың` | 0.366 | **ok** | back harmony; poss(1pl):-мыз; case(gen):-дың |
| 29 | `республикаларымен` | 7 | `республика` | pl | 3 | ins | `республика-лар-ы-мен` | 0.265 | **ok** | back harmony; pl:-лар; poss(3):-ы; case(ins):-мен [invariant] |
| 30 | `руына` | 8 | `ру` | sg | 3 | dat | `ру-ы-на` | 1.053 | **ok** | back harmony; final у as glide /w/ before poss; poss(3):-ы; case(dat):-на [3rd-poss n-form] |
| 31 | `рух` | 271 | `рух` | sg | none | nom | `рух` | 1.829 | **ok** | back harmony; bare stem (nom.sg) |
| 32 | `сағатқа` | 434 | `сағат` | sg | none | dat | `сағат-қа` | 0.710 | **ok** | back harmony; case(dat):-қа |
| 33 | `судьяларына` | 5 | `судья` | pl | 3 | dat | `судья-лар-ы-на` | 0.455 | **ok** | back harmony; pl:-лар; poss(3):-ы; case(dat):-на [3rd-poss n-form] |
| 34 | `тапсырмам` | 12 | `тапсырма` | sg | 1sg | nom | `тапсырма-м` | 0.394 | **ok** | back harmony; poss(1sg):-м |
| 35 | `тобымызда` | 4 | `топ` | sg | 1pl | loc | `тоб-ымыз-да` | 0.359 | **ok** | back harmony; stop_voicing(п->б); poss(1pl):-ымыз; case(loc):-да |
| 36 | `формасына` | 21 | `форма` | sg | 3 | dat | `форма-сы-на` | 0.533 | **ok** | back harmony; poss(3):-сы; case(dat):-на [3rd-poss n-form] |
| 37 | `форумдар` | 43 | `форум` | pl | none | nom | `форум-дар` | 0.658 | **ok** | back harmony; pl:-дар |
| 38 | `фотосуреттеріне` | 3 | `фотосурет` | pl | 3 | dat | `фотосурет-тер-і-не` | 0.293 | **ok** | front harmony; pl:-тер; poss(3):-і; case(dat):-не [3rd-poss n-form] |
| 39 | `футболшыларымен` | 60 | `футболшы` | pl | 3 | ins | `футболшы-лар-ы-мен` | 0.358 | **ok** | back harmony; pl:-лар; poss(3):-ы; case(ins):-мен [invariant] |
| 40 | `халқыңа` | 33 | `халық` | sg | 2sg | dat | `халқ-ың-а` | 0.467 | **ok** | back harmony; high_vowel_syncope(-ы); poss(2sg):-ың; case(dat):-а [1sg/2sg dat] |
| 41 | `шалға` | 36 | `шал` | sg | none | dat | `шал-ға` | 0.776 | **ok** | back harmony; case(dat):-ға |
| 42 | `шахталар` | 16 | `шахта` | pl | none | nom | `шахта-лар` | 0.676 | **ok** | back harmony; pl:-лар |
| 43 | `ыдыстан` | 6 | `ыдыс` | sg | none | abl | `ыдыс-тан` | 0.715 | **ok** | back harmony; case(abl):-тан |
| 44 | `қалтаңыздан` | 4 | `қалта` | sg | 2sg.formal | abl | `қалта-ңыз-дан` | 0.377 | **ok** | back harmony; poss(2sg.formal):-ңыз; case(abl):-дан |
| 45 | `қателікпен` | 5 | `қателік` | sg | none | ins | `қателік-пен` | 0.455 | **ok** | front harmony; loanword final -к/-г front rule; case(ins):-пен [invariant] |
| 46 | `қағидам` | 3 | `қағида` | sg | 1sg | nom | `қағида-м` | 0.380 | **ok** | back harmony; poss(1sg):-м |
| 47 | `қызметтермен` | 3 | `қызмет` | pl | none | ins | `қызмет-тер-мен` | 0.388 | **ok** | front harmony; pl:-тер; case(ins):-мен [invariant] |
| 48 | `үйлеріңе` | 7 | `үй` | pl | 2sg | dat | `үй-лер-ің-е` | 0.488 | **ok** | front harmony; pl:-лер; poss(2sg):-ің; case(dat):-е [1sg/2sg dat] |
| 49 | `ұлдарым` | 17 | `ұл` | pl | 1sg | nom | `ұл-дар-ым` | 0.553 | **ok** | back harmony; pl:-дар; poss(1sg):-ым |
| 50 | `ұстанымдарында` | 3 | `ұстаным` | pl | 3 | loc | `ұстаным-дар-ы-нда` | 0.317 | **ok** | back harmony; pl:-дар; poss(3):-ы; case(loc):-нда [3rd-poss n-form] |

## Full-Dataset Loanword Boundary Shifts (48 / 9,996 rows)

None of these 48 rows appears in the 50-row random sample. In every case the surface word form, lemma, case, number, possession, and Apertium tags are valid Kazakh; only the hyphen boundary produced by `src/kazforms/segment.py` differs from textbook morpheme boundaries.

| Lemma | Rows | Current Segmentation Pattern | Textbook Boundary | Phonological Cause |
|---|---:|---|---|---|
| `акт` | 13 | `акт-ілер`, `акт-ісі-н`, `акт-іде` | `акті-лер`, `акті-сі-н`, `акті-де` | Epenthetic `-і-` after `-кт` cluster attached to suffix |
| `факт` | 13 | `факт-ілер`, `факт-ісі`, `факт-іні` | `факті-лер`, `факті-сі`, `факті-ні` | Epenthetic `-і-` after `-кт` cluster attached to suffix |
| `журналист` | 11 | `журналист-ер`, `журналист-ер-ді` | `журналис-тер`, `журналис-тер-ді` | Degeminated `-ст + -тер` split after `т` |
| `процесс` | 11 | `процест-ер-ге`, `процест-ен`, `процеск-е` | `процес-тер-ге`, `процес-тен`, `процес-ке` | Degeminated stem `процес-` absorbed suffix-initial `т`/`к` |

All 48 rows stay unchanged in `data/kazakh_nouns_10k.txt` so the file remains byte-identical to the version used in Harald Baayen's 28 November / 7 December JudiLing runs and our 6 December baseline. Character n-gram cues (3-grams and 4-grams) depend only on `Word`, not on `Segmentation`, so none of the model accuracies are affected.
