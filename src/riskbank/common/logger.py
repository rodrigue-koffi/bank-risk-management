"""Journalisation homogène : console + fichier outputs/logs/run.log (piste d'audit de chaque exécution)."""

import logging
from . import config


def getLogger(name):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S")
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(console)
    logDir = config.outDir / "logs"
    logDir.mkdir(parents=True, exist_ok=True)
    fileHandler = logging.FileHandler(logDir / "run.log", encoding="utf-8")
    fileHandler.setFormatter(fmt)
    logger.addHandler(fileHandler)
    logger.propagate = False
    return logger
