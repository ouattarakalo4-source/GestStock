"""Régénère shared/password-vectors.json à partir de la règle du serveur.

    cd backend && python ../scripts/build-password-vectors.py

À lancer après toute modification de password_policy.py ; puis vérifier l'app :
    cd mobile && npm run test:password
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.password_policy import evaluate, personal_tokens  # noqa: E402

CTX_A = ["Awa Koné", "awa.kone@example.ci", "0767137515", "Boutique Cocody", "Ets Koné & Fils"]
CTX_B = ["Jean-Marc Yao", "+225 05 44 12 34 56", "Quincaillerie du Plateau"]
CASES = [
    ("", []), ("abc", []), ("Zq9!Lp3#", []), ("motdepasse", []), ("Password123!", []), ("P@ssw0rd2024!", []),
    ("Abidjan2026!!", []), ("azertyuiop1234", []), ("Abcdefgh123!", []), ("aaaaaaaaaaaaaaa", []),
    ("abcabcabcabcabc", []), ("123456789012", []), ("MonChienRex2019", []), ("motdepasseadmin", []),
    ("jeTaime-babi2025", []), ("Gr@ndB@ss@m-Plage", []), ("correct horse battery staple", []),
    ("Lune Verte Pirogue 2", []), ("Kp7#vertMango-92", []), ("Tq8!Lune-Bissap-47", []), ("xR4!mQ9#tL2@", []),
    ("Rv7#Hc2!pL9$wN4k", []), ("ÉléphantBleu!92kX", []), ("çaVaBienMerci2!", []), ("Été-Ivoire-Mangue-Douce", []),
    ("Kone2024!Shop", CTX_A), ("07671375Xy!z", CTX_A), ("Awakone#Secure9", CTX_A), ("Cocody-Rouge-73!", CTX_A),
    ("Tq8!Lune-Bissap-47", CTX_A), ("Plateau#Vente77x", CTX_B), ("44123456Abc!def", CTX_B),
    ("JeanMarc!2Rouge9", CTX_B), ("Rv7#Hc2!pL9$wN4k", CTX_B), ("a" * 129, []), ("Ab1!" * 4, []),
    ("lowercaseonlylongphrase", []), ("UPPERCASE-ONLY-WORDS", []),
]


def main() -> None:
    cases = []
    for password, ctx in CASES:
        tokens = personal_tokens(*ctx)
        e = evaluate(password, tokens)
        cases.append({"password": password, "personal": ctx, "tokens": tokens, "score": e.score,
                      "meetsMinimum": e.meets_minimum, "bits": e.bits, "problem": e.problem, "checks": e.checks})
    out = {"_comment": "Cas de référence communs au serveur et à l'app. Générés par scripts/build-password-vectors.py.",
           "cases": cases}
    (ROOT / "shared/password-vectors.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(cases)} cas écrits")


if __name__ == "__main__":
    main()
