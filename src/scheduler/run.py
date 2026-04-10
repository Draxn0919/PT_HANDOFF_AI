"""Arranca el scheduler. Equivale a: python -m src.scheduler.scheduler"""

from src.scheduler.scheduler import ejecutar_scheduler

if __name__ == "__main__":
    import logging
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        stream=sys.stdout,
    )
    ejecutar_scheduler()
