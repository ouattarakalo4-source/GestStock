"""Effacement automatique des données arrivées au bout de leur durée de conservation.

Lancé par le serveur toutes les `PURGE_INTERVAL_HOURS` heures. Peut aussi être lancé à la main
ou par une tâche planifiée (cron) :  python -m app.jobs.purge
"""

import asyncio
import logging

from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import SessionLocal, engine
from app.services import platform_stats, privacy

log = logging.getLogger("geststock.privacy")
FIRST_RUN_DELAY_SECONDS = 60
# Verrou PostgreSQL partagé par tous les processus de l'API (WEB_CONCURRENCY > 1) :
# un seul lance l'effacement, les autres passent leur tour.
LOCK_KEY = 4_720_261_224


def run_once() -> dict[str, int]:
    if engine.dialect.name != "postgresql":
        return _run()
    with engine.connect() as lock:
        if not lock.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": LOCK_KEY}).scalar():
            log.info("privacy.purge_skipped (déjà lancé par un autre processus)")
            return {"skipped": 1}
        try:
            return _run()
        finally:
            lock.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": LOCK_KEY})
            lock.commit()


def _run() -> dict[str, int]:
    with SessionLocal() as db:
        # Les totaux anonymes des mois écoulés sont figés AVANT les effacements du jour.
        try:
            frozen = platform_stats.snapshot_closed_months(db)
        except Exception:
            db.rollback()
            log.exception("platform_stats.snapshot_failed")
            frozen = 0
        return {"platform_months_frozen": frozen, **privacy.purge(db)}


async def run_forever() -> None:
    """Boucle de fond démarrée avec l'API (désactivée si PURGE_INTERVAL_HOURS=0)."""
    hours = get_settings().purge_interval_hours
    if hours <= 0:
        return
    await asyncio.sleep(FIRST_RUN_DELAY_SECONDS)
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception:
            log.exception("privacy.purge_loop_failed")
        await asyncio.sleep(hours * 3600)


if __name__ == "__main__":
    from app.core.logging import setup_logging

    s = get_settings()
    setup_logging(s.log_level, s.log_format)
    print(run_once())
