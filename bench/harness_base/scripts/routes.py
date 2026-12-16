"""List every route in the app: python .harness/scripts/routes.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.getcwd())
from expenses_app import create_app  # noqa: E402

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    for rule in create_app({"DATABASE": os.path.join(tmp, "x.db")}).url_map.iter_rules():
        print(",".join(sorted(rule.methods - {"HEAD", "OPTIONS"})), rule.rule)
