"""Allowlisted operational events: never accepts arbitrary payloads or tokens."""
import logging
from pathlib import Path

EVENTS = {"offline_status_checked", "report_built", "validation_failed", "wordpress_pilot_completed"}

def log_event(event: str, log_dir: Path = Path("logs")):
    if event not in EVENTS:
        raise ValueError("Unapproved log event")
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("trade_marketing_agent.offline")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = logging.FileHandler(log_dir / "agent.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    try:
        logger.info(event)
    finally:
        logger.removeHandler(handler)
        handler.close()
