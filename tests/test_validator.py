"""Tests for the Kazakh nominal morphophonology validator and dataset audit."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kazforms.validator import stem_harmony, validate_row


def test_stem_harmony_classes():
    assert stem_harmony("қала") == "back"
    assert stem_harmony("мектеп") == "front"
    assert stem_harmony("банк") == "front"       # loanword final -к
    assert stem_harmony("лагерь") == "front"     # loanword final -ь
    assert stem_harmony("спектакль") == "front"  # loanword final -ь
    assert stem_harmony("пункт") == "front"      # loanword -кт
    assert stem_harmony("журналист") == "front"  # loanword -ст
    assert stem_harmony("ми") == "back"          # /mɯj/
    assert stem_harmony("ресурс") == "back"      # stressed back у
    assert stem_harmony("сәби") == "front"       # /sæbij/
    assert stem_harmony("қауіп") == "front"      # final-syllable і


def test_valid_complex_forms():
    cases = [
        # 4-morph back harmony + 3rd-possessive ablative -нан
        ("ауруларынан", "ауру", "pl", "3", "abl", "ауру-лар-ы-нан", "<n><pl><px3sp><abl>"),
        # loanword front -к harmony + invariant instrumental -мен
        ("банктерімен", "банк", "pl", "3", "ins", "банк-тер-і-мен", "<n><pl><px3sp><ins>"),
        # final stop voicing п->б + 1pl possessive + locative
        ("тобымызда", "топ", "sg", "1pl", "loc", "тоб-ымыз-да", "<n><px1pl><loc>"),
        # high-vowel syncope + 2sg possessive dative -а
        ("халқыңа", "халық", "sg", "2sg", "dat", "халқ-ың-а", "<n><px2sg><dat>"),
        # final у as glide /w/ before 3rd possessive + 3rd-poss dative -на
        ("руына", "ру", "sg", "3", "dat", "ру-ы-на", "<n><px3sp><dat>"),
        # 2sg formal possessive + ablative -дан after voiced з
        ("қалтаңыздан", "қалта", "sg", "2sg.formal", "abl", "қалта-ңыз-дан", "<n><px2sg><frm><abl>"),
        # bare stem nominative singular
        ("рух", "рух", "sg", "none", "nom", "рух", "<n><nom>"),
        # soft-sign deletion before vowel possessive
        ("спектаклін", "спектакль", "sg", "3", "acc", "спектакл-і-н", "<n><px3sp><acc>"),
    ]
    for args in cases:
        res = validate_row(*args)
        assert res.status == "ok", f"{args[0]} failed: {res.issues}"


def test_rejects_harmony_and_assimilation_errors():
    # Wrong vowel harmony: back stem + front plural
    bad_harm = validate_row("ақсақалдер", "ақсақал", "pl", "none", "nom", "ақсақал-дер")
    assert bad_harm.status == "error"

    # Wrong consonant assimilation: voiceless с + voiced -дар instead of -тар
    bad_assim = validate_row("айтысдар", "айтыс", "pl", "none", "nom", "айтыс-дар")
    assert bad_assim.status == "error"

    # Wrong 3rd-possessive dative: -ға instead of -на
    bad_3dat = validate_row("дауысыға", "дауыс", "sg", "3", "dat", "дауыс-ы-ға")
    assert bad_3dat.status == "error"

    # Wrong 2sg possessive dative: -ға instead of -а
    bad_2dat = validate_row("халқыңға", "халық", "sg", "2sg", "dat", "халқ-ың-ға")
    assert bad_2dat.status == "error"

    # Wrong Apertium tag string
    bad_tag = validate_row("шалға", "шал", "sg", "none", "dat", "шал-ға", "<n><loc>")
    assert bad_tag.status == "error"

    # Non-Cyrillic character
    bad_char = validate_row("bankтер", "bank", "pl", "none", "nom", "bank-тер")
    assert bad_char.status == "error"


def test_flags_known_loanword_boundary_shifts():
    for args in [
        ("актілер", "акт", "pl", "none", "nom", "акт-ілер"),
        ("фактіні", "факт", "sg", "none", "acc", "факт-іні"),
        ("журналистер", "журналист", "pl", "none", "nom", "журналист-ер"),
        ("процеске", "процесс", "sg", "none", "dat", "процеск-е"),
        ("процестен", "процесс", "sg", "none", "abl", "процест-ен"),
    ]:
        res = validate_row(*args)
        assert res.status == "boundary_shift", f"expected boundary_shift for {args[0]}, got {res.status}"


def test_sample_50_and_full_dataset():
    data_dir = ROOT / "data"
    with open(data_dir / "sample_50_for_check.csv", encoding="utf-8", newline="") as f:
        sample = list(csv.DictReader(f))
    assert len(sample) == 50
    for row in sample:
        res = validate_row(
            row["Word"], row["Lexeme"], row["Number"], row["Possession"], row["Case"], row["Segmentation"]
        )
        assert res.status == "ok", f"sample row {row['Word']} failed: {res.issues}"
        assert row["Check"] == "ok"
        assert row["Notes"]

    with open(data_dir / "kazakh_nouns_10k.txt", encoding="utf-8", newline="") as f:
        full = list(csv.DictReader(f, delimiter="\t"))
    assert len(full) == 9996
    ok = shift = err = 0
    for row in full:
        res = validate_row(
            row["Word"],
            row["Lexeme"],
            row["Number"],
            row["Possession"],
            row["Case"],
            row["Segmentation"],
            row["Apertium"],
        )
        if res.status == "ok":
            ok += 1
        elif res.status == "boundary_shift":
            shift += 1
        else:
            err += 1
    assert ok == 9948
    assert shift == 48
    assert err == 0
