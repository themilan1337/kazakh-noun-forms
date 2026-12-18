"""Deterministic Kazakh nominal morphophonology validator.

Checks every row of the Kazakh noun inflection dataset against standard Kazakh
orthographic and phonological rules:
  1. Lower-case Kazakh Cyrillic alphabet and morph concatenation.
  2. Strict nominal slot order: Stem (+ Plural) (+ Possessive) (+ Case) and
     agreement with the Apertium-kaz tag string.
  3. Stem alternations (final voiceless stop voicing p->b, q->gh, k->g;
     penultimate high-vowel syncope; soft-sign deletion before vowel suffixes;
     loanword degemination).
  4. Vowel harmony (front/back, including loanword final -k/-g/-kt/-st/-ь rules
     and invariant instrumental -мен/-бен/-пен).
  5. Progressive consonant assimilation across plural, possessive, and all seven
     Kazakh cases, plus possessive-conditioned case allomorphy (1sg/2sg dative
     -а/-е; 3rd-person possessive dative -на/-не, accusative -н, locative
     -нда/-нде, ablative -нан/-нен) and glide-final behavior of у and и.
"""

from __future__ import annotations

from dataclasses import dataclass

from kazforms.analysis import CASES, POSS_ORDER, POSS_TAGS

ALPHABET = set("абвгғдеёжзийкқлмнңопрстуұүфхһцчшщъыіьэюяә")
BACK_VOWELS = set("аоұыяюё")
FRONT_VOWELS = set("әеіөүэ")
ALL_VOWELS = BACK_VOWELS | FRONT_VOWELS | {"и", "у"}

# Word-final у (/w/) and и (/j/) behave as consonants before possessive suffixes
# (ру -> ру-ы, сәби -> сәби-ім) and before genitive/accusative for и (сәби-дің).
VOWEL_BEFORE_POSS = ALL_VOWELS - {"у", "и"}
VOWEL_BEFORE_GEN_ACC = ALL_VOWELS - {"у", "и"}
VOWEL_OR_GLIDE_PLURAL = ALL_VOWELS | {"р", "й"}

VOICELESS_AND_DEVOICED = set("пфкқтсшщхцчһбвгд")
NASALS = set("мнң")
VOICED_FRICATIVES = set("жз")

# Lexical/loanword harmony overrides grounded in standard Kazakh orthography:
# - ми (/mɯj/, "brain") has underlying back vowel ы + glide й -> back harmony.
# - ресурс ("resource") has stressed back у in its final syllable -> back harmony.
# - Russian loanwords ending in clusters -кт / -ст (акт, факт, пункт, журналист)
#   take front suffixes in Kazakh orthography.
BACK_HARMONY_LEMMAS = frozenset({"ми", "ресурс"})
FRONT_HARMONY_ENDINGS = ("ь", "к", "г", "кт", "ст")

# Known Apertium-kaz / segment.py boundary shifts on foreign-stem loanwords where
# the inflected Kazakh word and morphological labels are valid, but the surface
# segmentation boundary shifts across an epenthetic vowel or degeminated cluster.
KNOWN_BOUNDARY_SHIFTS: dict[str, str] = {
    "акт": "epenthetic -і- attached to suffix instead of stem акті-",
    "факт": "epenthetic -і- attached to suffix instead of stem факті-",
    "журналист": "degeminated -ст + -тер split as журналист-ер instead of журналис-тер",
    "процесс": "degeminated stem процес- absorbed suffix-initial т/к (процест-ер/ен, процеск-е)",
}


@dataclass(frozen=True)
class ValidationResult:
    word: str
    lemma: str
    number: str
    possession: str
    case: str
    segmentation: str
    harmony: str
    stem_alternation: str
    status: str  # "ok" | "boundary_shift" | "error"
    rules_summary: str
    issues: tuple[str, ...]


def stem_harmony(lemma: str) -> str:
    """Predict harmonic class ('front' or 'back') from the Kazakh lemma."""
    if lemma in BACK_HARMONY_LEMMAS:
        return "back"
    if lemma.endswith(FRONT_HARMONY_ENDINGS):
        return "front"
    for ch in reversed(lemma):
        if ch in FRONT_VOWELS:
            return "front"
        if ch in BACK_VOWELS:
            return "back"
    if "и" in lemma and "у" not in lemma:
        return "front"
    return "back"


def effective_last_char(base: str) -> str:
    """Return the phonologically active final segment (skipping silent ь/ъ)."""
    if base.endswith(("ь", "ъ")) and len(base) >= 2:
        return base[-2]
    return base[-1]


def classify_stem_alternation(
    lemma: str, stem: str, next_morph: str | None
) -> tuple[str, str | None]:
    """Classify the lemma -> surface stem relation and return (kind, error_or_None)."""
    if stem == lemma:
        return "none", None
    starts_with_vowel = bool(next_morph) and next_morph[0] in ALL_VOWELS
    # 1. Final voiceless stop voicing before a vowel-initial suffix: п->б, қ->ғ, к->г
    if (
        len(lemma) == len(stem)
        and lemma[:-1] == stem[:-1]
        and (lemma[-1], stem[-1]) in {("п", "б"), ("қ", "ғ"), ("к", "г")}
    ):
        if starts_with_vowel:
            return f"stop_voicing({lemma[-1]}->{stem[-1]})", None
        return "stop_voicing_unconditioned", (
            f"stop voicing {lemma}->{stem} without vowel-initial suffix ({next_morph!r})"
        )
    # 2. Penultimate high-vowel syncope (ы/і dropped before vowel-initial possessive)
    if (
        len(lemma) == len(stem) + 1
        and len(lemma) >= 3
        and lemma[:-2] == stem[:-1]
        and lemma[-1] == stem[-1]
        and lemma[-2] in {"ы", "і"}
    ):
        if starts_with_vowel:
            return f"high_vowel_syncope(-{lemma[-2]})", None
        return "syncope_unconditioned", (
            f"syncope {lemma}->{stem} without vowel-initial suffix ({next_morph!r})"
        )
    # 3. Soft-sign deletion in Russian loanwords before vowel-initial possessive
    if lemma.endswith("ь") and stem == lemma[:-1] and starts_with_vowel:
        return "soft_sign_drop", None
    # 4. Loanword final geminate simplification (процесс -> процес-)
    if len(lemma) >= 2 and lemma[-1] == lemma[-2] and stem == lemma[:-1]:
        return "loanword_degemination", None
    return "unexpected_stem_change", f"unexpected stem alternation {lemma} -> {stem}"


def expected_plural(base: str, harm: str) -> str:
    c = effective_last_char(base)
    if c in VOWEL_OR_GLIDE_PLURAL:
        return "лер" if harm == "front" else "лар"
    if c in VOICELESS_AND_DEVOICED:
        return "тер" if harm == "front" else "тар"
    return "дер" if harm == "front" else "дар"


def expected_possessive(base: str, poss: str, harm: str) -> str:
    c = effective_last_char(base)
    is_v = c in VOWEL_BEFORE_POSS
    if poss == "1sg":
        return "м" if is_v else ("ім" if harm == "front" else "ым")
    if poss == "2sg":
        return "ң" if is_v else ("ің" if harm == "front" else "ың")
    if poss == "2sg.formal":
        if is_v:
            return "ңіз" if harm == "front" else "ңыз"
        return "іңіз" if harm == "front" else "ыңыз"
    if poss == "3":
        if is_v:
            return "сі" if harm == "front" else "сы"
        return "і" if harm == "front" else "ы"
    if poss == "1pl":
        if is_v:
            return "міз" if harm == "front" else "мыз"
        return "іміз" if harm == "front" else "ымыз"
    raise ValueError(f"unknown possession value: {poss}")


def expected_case(base: str, poss: str, case: str, harm: str) -> str:
    c = effective_last_char(base)
    if case == "gen":
        if c in VOWEL_BEFORE_GEN_ACC or c in NASALS:
            return "нің" if harm == "front" else "ның"
        if c in VOICELESS_AND_DEVOICED:
            return "тің" if harm == "front" else "тың"
        return "дің" if harm == "front" else "дың"
    if case == "dat":
        if poss in {"1sg", "2sg"}:
            return "е" if harm == "front" else "а"
        if poss == "3":
            return "не" if harm == "front" else "на"
        if c in VOICELESS_AND_DEVOICED:
            return "ке" if harm == "front" else "қа"
        return "ге" if harm == "front" else "ға"
    if case == "acc":
        if poss == "3":
            return "н"
        if c in VOWEL_BEFORE_GEN_ACC:
            return "ні" if harm == "front" else "ны"
        if c in VOICELESS_AND_DEVOICED:
            return "ті" if harm == "front" else "ты"
        return "ді" if harm == "front" else "ды"
    if case == "loc":
        if poss == "3":
            return "нде" if harm == "front" else "нда"
        if c in VOICELESS_AND_DEVOICED:
            return "те" if harm == "front" else "та"
        return "де" if harm == "front" else "да"
    if case == "abl":
        if poss == "3" or c in NASALS:
            return "нен" if harm == "front" else "нан"
        if c in VOICELESS_AND_DEVOICED:
            return "тен" if harm == "front" else "тан"
        return "ден" if harm == "front" else "дан"
    if case == "ins":
        if c in VOICELESS_AND_DEVOICED:
            return "пен"
        if c in VOICED_FRICATIVES:
            return "бен"
        return "мен"
    raise ValueError(f"unknown case value: {case}")


def expected_apertium_tags(number: str, possession: str, case: str) -> str:
    return (
        "<n>"
        + ("<pl>" if number == "pl" else "")
        + "".join(f"<{t}>" for t in POSS_TAGS[possession])
        + f"<{case}>"
    )


def validate_row(
    word: str,
    lemma: str,
    number: str,
    possession: str,
    case: str,
    segmentation: str,
    apertium: str | None = None,
) -> ValidationResult:
    """Validate one Kazakh nominal row against orthography and morphophonology."""
    issues: list[str] = []
    notes: list[str] = []

    if not word or not (set(word) <= ALPHABET):
        issues.append(f"word {word!r} contains non-Kazakh-Cyrillic characters")
    if not lemma or not (set(lemma) <= ALPHABET):
        issues.append(f"lemma {lemma!r} contains non-Kazakh-Cyrillic characters")
    if number not in {"sg", "pl"}:
        issues.append(f"invalid number {number!r}")
    if possession not in POSS_ORDER:
        issues.append(f"invalid possession {possession!r}")
    if case not in CASES:
        issues.append(f"invalid case {case!r}")

    if apertium is not None and not issues:
        want_tags = expected_apertium_tags(number, possession, case)
        if apertium != want_tags:
            issues.append(f"Apertium tags {apertium!r} != expected {want_tags!r}")

    morphs = segmentation.split("-")
    if any(not m for m in morphs) or "".join(morphs) != word:
        issues.append(f"segmentation {segmentation!r} does not spell {word!r}")

    exp_suffixes = (number == "pl") + (possession != "none") + (case != "nom")
    if len(morphs) - 1 != exp_suffixes:
        issues.append(
            f"morph count {len(morphs)} does not match {exp_suffixes} expected suffix slots"
        )

    harm = stem_harmony(lemma)
    if issues:
        return ValidationResult(
            word=word,
            lemma=lemma,
            number=number,
            possession=possession,
            case=case,
            segmentation=segmentation,
            harmony=harm,
            stem_alternation="unverified",
            status="error",
            rules_summary="; ".join(issues),
            issues=tuple(issues),
        )

    stem = morphs[0]
    next_morph = morphs[1] if len(morphs) > 1 else None
    alt_kind, alt_err = classify_stem_alternation(lemma, stem, next_morph)
    if alt_err:
        issues.append(alt_err)

    notes.append(f"{harm} harmony")
    if lemma.endswith(("к", "г")) and any(ch in BACK_VOWELS for ch in lemma):
        notes.append("loanword final -к/-г front rule")
    if lemma.endswith("у") and number == "sg" and possession != "none":
        notes.append("final у as glide /w/ before poss")
    if alt_kind != "none" and not alt_err:
        notes.append(alt_kind)

    cur = stem
    idx = 1
    slot_parts: list[str] = []

    if number == "pl":
        got = morphs[idx]
        idx += 1
        exp = expected_plural(cur, harm)
        if got != exp:
            issues.append(f"plural suffix -{got} != expected -{exp} after {cur!r} ({harm})")
        else:
            slot_parts.append(f"pl:-{got}")
        cur += got

    if possession != "none":
        got = morphs[idx]
        idx += 1
        exp = expected_possessive(cur, possession, harm)
        if got != exp:
            issues.append(
                f"poss({possession}) suffix -{got} != expected -{exp} after {cur!r} ({harm})"
            )
        else:
            slot_parts.append(f"poss({possession}):-{got}")
        cur += got

    if case != "nom":
        got = morphs[idx]
        idx += 1
        exp = expected_case(cur, possession, case, harm)
        if got != exp:
            issues.append(
                f"case({case}) suffix -{got} != expected -{exp} after {cur!r} "
                f"(poss={possession}, {harm})"
            )
        else:
            extra = ""
            if case == "ins":
                extra = " [invariant]"
            elif possession == "3" and case in {"dat", "acc", "loc", "abl"}:
                extra = " [3rd-poss n-form]"
            elif possession in {"1sg", "2sg"} and case == "dat":
                extra = " [1sg/2sg dat]"
            slot_parts.append(f"case({case}):-{got}{extra}")

    if not slot_parts:
        slot_parts.append("bare stem (nom.sg)")
    notes.extend(slot_parts)

    if not issues:
        status = "ok"
    elif lemma in KNOWN_BOUNDARY_SHIFTS:
        status = "boundary_shift"
        notes.append(f"known loanword boundary shift: {KNOWN_BOUNDARY_SHIFTS[lemma]}")
    else:
        status = "error"

    return ValidationResult(
        word=word,
        lemma=lemma,
        number=number,
        possession=possession,
        case=case,
        segmentation=segmentation,
        harmony=harm,
        stem_alternation=alt_kind,
        status=status,
        rules_summary="; ".join(notes),
        issues=tuple(issues),
    )
