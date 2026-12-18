import logging,os
from pathlib import Path
from logging.handlers import RotatingFileHandler
from .config import ROOT
directory=Path(os.environ.get('LOG_DIRECTORY',str(ROOT/'.local/logs')))
directory.mkdir(parents=True,exist_ok=True)
events=logging.getLogger('zkp.ecosystem')
events.setLevel(logging.INFO)
events.propagate=False
if not events.handlers:
    handler=RotatingFileHandler(directory/'events.jsonl',maxBytes=2_000_000,backupCount=3,encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(message)s'));events.addHandler(handler)
