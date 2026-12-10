"""Statistiques anonymes de GestStock dans le terminal (exploitant).

    python -m app.jobs.platform_stats                    # mois en cours
    python -m app.jobs.platform_stats --period week      # semaine en cours
    python -m app.jobs.platform_stats --period month --date 2026-11-01
    python -m app.jobs.platform_stats --tri montant      # produits classés par montant
    python -m app.jobs.platform_stats --json

Sur le serveur : docker compose exec api python -m app.jobs.platform_stats
"""

import argparse
import json
from datetime import date, datetime, timezone

from app.core.database import SessionLocal
from app.services import platform_stats


def main() -> None:
    p = argparse.ArgumentParser(description="Statistiques anonymes de GestStock (toutes boutiques confondues).")
    p.add_argument("--period", choices=["day", "week", "month"], default="month")
    p.add_argument("--date", type=date.fromisoformat, default=None, help="un jour de la période (AAAA-MM-JJ)")
    p.add_argument("--tri", choices=["quantite", "montant"], default="quantite", help="classement des produits")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    with SessionLocal() as db:
        platform_stats.snapshot_closed_months(db)
        report = platform_stats.build(db, a.period, a.date or datetime.now(timezone.utc).date(), a.tri)
    print(json.dumps(report, ensure_ascii=False, indent=2) if a.json else platform_stats.as_text(report))


if __name__ == "__main__":
    main()
