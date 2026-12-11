"""Construit la liste des mots de passe courants, commune au serveur et à l'application.

    python scripts/build-common-passwords.py EN.txt FR.txt

Sources :
- SecLists, Passwords/Common-Credentials/10k-most-common.txt (Daniel Miessler, licence MIT) ;
- Richelieu, french_passwords_top20000.txt (Clément Tarrasch, licence CC BY 4.0), 10 000 premiers ;
- scripts/data/mots-de-passe-locaux.txt (mots ivoiriens et propres à GestStock).

Chaque entrée est réduite à sa « base » (même règle que password_policy.base_of) : minuscules
sans accents, chiffres et symboles retirés en début et en fin, chiffres de substitution
remplacés (0→o, 1→i, 3→e, 4→a, 5→s, 7→t, @→a, $→s, !→i), puis seules les lettres sont gardées.
Bases de 4 lettres et plus. Fichiers produits :
- backend/app/data/common_passwords.txt
- mobile/src/lib/commonPasswords.ts
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.password_policy import base_of  # noqa: E402


def read(path: Path, limit: int | None = None) -> list[str]:
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    return [l for l in lines if l and not l.startswith("#")][:limit]


def main(en: str, fr: str) -> None:
    words = read(Path(en)) + read(Path(fr), 10_000) + read(ROOT / "scripts/data/mots-de-passe-locaux.txt")
    bases = sorted({b for b in (base_of(w) for w in words) if len(b) >= 4})
    text = "\n".join(bases)
    digest = hashlib.sha256(text.encode()).hexdigest()[:16]
    (ROOT / "backend/app/data").mkdir(exist_ok=True)
    (ROOT / "backend/app/data/common_passwords.txt").write_text(f"# empreinte {digest} — généré par scripts/build-common-passwords.py\n{text}\n", encoding="utf-8")
    (ROOT / "mobile/src/lib/commonPasswords.ts").write_text(
        "// Généré par scripts/build-common-passwords.py : ne pas modifier à la main.\n"
        "// Sources : SecLists (MIT), Richelieu (CC BY 4.0), mots ivoiriens et propres à GestStock.\n"
        f"export const COMMON_PASSWORDS_DIGEST = '{digest}';\n"
        f"export const COMMON_PASSWORDS = `{text}`;\n",
        encoding="utf-8",
    )
    print(f"{len(bases)} bases, empreinte {digest}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
