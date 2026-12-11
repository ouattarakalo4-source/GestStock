"""Évaluation de la solidité d'un mot de passe, sans aucun service extérieur.

La même règle existe dans l'application (`mobile/src/lib/passwordStrength.ts`) : l'app affiche le
niveau en direct, le serveur refait la vérification et refuse un mot de passe insuffisant.
Les deux implémentations sont comparées sur les mêmes cas (`shared/password-vectors.json`).

Principe : estimer combien d'essais il faudrait pour deviner le mot de passe (en bits), en
retirant ce qui se devine vite (mots courants, suites, répétitions, années, informations
personnelles), plutôt que d'imposer une liste de règles. Un mot de passe long et imprévisible
n'a pas besoin de majuscules ni de symboles.

Exigences minimales pour un nouveau mot de passe (`meets_minimum`) :
- 12 à 128 caractères ;
- pas un mot de passe courant ;
- aucune information personnelle (nom, e-mail, téléphone, boutique) ;
- au moins 3 types de caractères parmi minuscules, majuscules, chiffres, symboles, OU au moins
  16 caractères (phrase de passe) ;
- niveau « Moyen » au moins.
"""

import math
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

MIN_LENGTH = 12
MAX_LENGTH = 128
PASSPHRASE_LENGTH = 16  # au-delà, les types de caractères ne sont plus exigés
MIN_SCORE = 2  # « Moyen »

LEVELS = ["Très faible", "Faible", "Moyen", "Fort", "Très fort"]
# Seuils en bits (estimation de l'imprévisibilité) pour passer au niveau suivant
THRESHOLDS = [30, 45, 60, 80]

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i"})
SEQUENCES = [
    "abcdefghijklmnopqrstuvwxyz",
    "0123456789",
    "azertyuiop",
    "qsdfghjklm",
    "wxcvbn",
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
]
YEAR = re.compile(r"(19|20)[0-9][0-9]")
COMBINING = re.compile("[\u0300-\u036f]")  # accents détachés par la décomposition NFKD
WORD_MIN = 5  # longueur minimale d'un mot courant recherché à l'intérieur du mot de passe
WORD_MAX = 20


@lru_cache
def common_bases() -> frozenset[str]:
    path = Path(__file__).resolve().parents[1] / "data" / "common_passwords.txt"
    return frozenset(l for l in path.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#"))


def normalize(text: str) -> str:
    """Minuscules, accents retirés (é → e), autres caractères gardés."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return COMBINING.sub("", decomposed)


def letters_of(text: str) -> str:
    """Lettres a-z seulement, chiffres de substitution remplacés (p4ssw0rd → password)."""
    return re.sub(r"[^a-z]", "", normalize(text).translate(LEET))


def base_of(text: str) -> str:
    """« Base » d'un mot de passe : sans les chiffres et symboles ajoutés au début et à la fin."""
    core = re.sub(r"^[^a-z]+|[^a-z]+$", "", normalize(text))
    return letters_of(core)


def _is_letter(c: str) -> bool:
    return c.lower() != c.upper()


def _sequence_runs(norm: str) -> list[int]:
    """Longueurs des suites (abc, 321, azerty…) de 3 caractères ou plus, sans chevauchement."""
    seqs = SEQUENCES + [s[::-1] for s in SEQUENCES]
    runs, i, n = [], 0, len(norm)
    while i < n - 2:
        found = 0
        for length in range(n - i, 2, -1):
            chunk = norm[i : i + length]
            if any(chunk in s for s in seqs):
                found = length
                break
        if found:
            runs.append(found)
            i += found
        else:
            i += 1
    return runs


def _repeat_runs(norm: str) -> list[int]:
    return [len(m.group(0)) for m in re.finditer(r"(.)\1{2,}", norm)]


def _common_words(letters: str) -> list[str]:
    common, words, i, n = common_bases(), [], 0, len(letters)
    while i <= n - WORD_MIN:
        found = ""
        for length in range(min(WORD_MAX, n - i), WORD_MIN - 1, -1):
            if letters[i : i + length] in common:
                found = letters[i : i + length]
                break
        if found:
            words.append(found)
            i += len(found)
        else:
            i += 1
    return words


def personal_tokens(*values: str | None) -> list[str]:
    """Morceaux d'informations personnelles à ne pas retrouver dans le mot de passe."""
    tokens: list[str] = []
    for value in values:
        if not value:
            continue
        value = value.strip()
        digits = re.sub(r"[^0-9]", "", value)
        if len(digits) >= 8 and len(digits) >= len(re.sub(r"[\s+().-]", "", value)) - 1:
            tokens.append("#" + digits[-8:])  # téléphone : 8 derniers chiffres
            continue
        local = value.split("@", 1)[0] if "@" in value else value
        for part in re.split(r"[^0-9a-zA-ZÀ-ÿ]+", local):
            letters = letters_of(part)
            if len(letters) >= 4:
                tokens.append(letters)
        whole = letters_of(local)
        if "@" in value and len(whole) >= 4:
            tokens.append(whole)
    return sorted(set(tokens))


def _contains_personal(password: str, letters: str, tokens: list[str]) -> bool:
    digits = re.sub(r"[^0-9]", "", password)
    for t in tokens:
        if t.startswith("#"):
            phone = t[1:]
            if any(phone[i : i + 6] in digits for i in range(len(phone) - 5)):
                return True
        elif t in letters:
            return True
    return False


@dataclass
class Evaluation:
    length: int
    score: int  # 0 à 4 ; -1 si vide
    level: str
    bits: float
    checks: dict[str, bool] = field(default_factory=dict)
    meets_minimum: bool = False
    suggestions: list[str] = field(default_factory=list)
    problem: str | None = None  # première raison de refus, pour le serveur


def evaluate(password: str, personal: list[str] | None = None) -> Evaluation:
    tokens = personal or []
    length = len(password)
    if length == 0:
        return Evaluation(0, -1, "", 0.0, {"length": False, "upper": False, "lower": False, "digit": False,
                                           "special": False, "notCommon": True, "notPersonal": True})
    lower = any(_is_letter(c) and c == c.lower() for c in password)
    upper = any(_is_letter(c) and c == c.upper() for c in password)
    digit = any(c in "0123456789" for c in password)
    special = any(not _is_letter(c) and c not in "0123456789" for c in password)
    classes = sum((lower, upper, digit, special))

    norm = normalize(password)
    letters = letters_of(password)
    base = base_of(password)
    is_common = len(base) >= 4 and base in common_bases()
    whole_repeat = re.fullmatch(r"(.{1,}?)\1+", norm)
    personal_hit = _contains_personal(password, letters, tokens)

    seq = _sequence_runs(norm)
    rep = _repeat_runs(norm)
    words = _common_words(letters)
    years = len(YEAR.findall(norm))

    penalty = sum(r - 2 for r in seq) + sum(r - 2 for r in rep) + sum(len(w) - 2 for w in words) + 2 * years
    effective = length - penalty
    if whole_repeat:
        effective = min(effective, len(whole_repeat.group(1)) + 1)
    pool = (26 if lower else 0) + (26 if upper else 0) + (10 if digit else 0) + (33 if special else 0)
    bits = max(0, effective) * math.log2(max(pool, 2))

    raw_score = sum(bits >= t for t in THRESHOLDS)
    score = raw_score
    if is_common or personal_hit:
        score = 0
    elif length < MIN_LENGTH or (classes < 3 and length < PASSPHRASE_LENGTH):
        score = min(score, 1)

    checks = {
        "length": length >= MIN_LENGTH,
        "upper": upper,
        "lower": lower,
        "digit": digit,
        "special": special,
        "notCommon": not is_common,
        "notPersonal": not personal_hit,
    }

    problem = None
    if length < MIN_LENGTH:
        problem = f"Mot de passe trop court : {MIN_LENGTH} caractères minimum."
    elif length > MAX_LENGTH:
        problem = f"Mot de passe trop long : {MAX_LENGTH} caractères maximum."
    elif is_common:
        problem = "Ce mot de passe est trop courant. Choisissez-en un autre."
    elif personal_hit:
        problem = "Le mot de passe ne doit pas contenir votre nom, votre téléphone, votre e-mail ou le nom de votre boutique."
    elif raw_score < MIN_SCORE:
        problem = "Mot de passe trop facile à deviner. Allongez-le ou évitez les suites, répétitions et mots courants."
    elif classes < 3 and length < PASSPHRASE_LENGTH:
        problem = "Ajoutez des majuscules, des chiffres ou des symboles, ou allongez le mot de passe à 16 caractères."

    suggestions: list[str] = []
    if is_common:
        suggestions.append("Ce mot de passe fait partie des plus utilisés : choisissez autre chose.")
    if personal_hit:
        suggestions.append("N’utilisez pas votre nom, votre téléphone, votre e-mail ou le nom de votre boutique.")
    if length < MIN_LENGTH:
        suggestions.append(f"Ajoutez des caractères : {MIN_LENGTH} au minimum, 16 ou plus c’est mieux.")
    if seq:
        suggestions.append("Évitez les suites comme « 1234 », « abcd » ou « azerty ».")
    if rep or whole_repeat:
        suggestions.append("Évitez les répétitions comme « aaa » ou « abcabc ».")
    if years:
        suggestions.append("Évitez les années et les dates : elles se devinent vite.")
    if words and not is_common:
        suggestions.append("Un mot courant se devine vite : associez plusieurs mots sans rapport entre eux.")
    if classes < 3 and length < PASSPHRASE_LENGTH and length >= MIN_LENGTH:
        suggestions.append("Ajoutez majuscules, chiffres ou symboles, ou allongez-le à 16 caractères.")
    if not suggestions and score == 2:
        suggestions.append("Correct. Quelques caractères de plus le rendront plus solide.")

    return Evaluation(
        length=length,
        score=score,
        level=LEVELS[score],
        bits=round(bits, 1),
        checks=checks,
        meets_minimum=problem is None,
        suggestions=suggestions[:3],
        problem=problem,
    )


def check_new_password(password: str, *personal_values: str | None) -> str | None:
    """Raison du refus d'un nouveau mot de passe, ou None s'il convient."""
    return evaluate(password, personal_tokens(*personal_values)).problem


def check_new_password_for_user(db, user, password: str) -> str | None:
    """Comme check_new_password, avec le nom, l'e-mail, le téléphone, l'entreprise et les boutiques du compte."""
    from sqlalchemy import select

    from app.models import Store

    stores = db.scalars(select(Store.name).where(Store.organization_id == user.organization_id)).all()
    org = user.organization.name if user.organization else None
    return check_new_password(password, user.display_name, user.email, user.phone, org, *stores)
