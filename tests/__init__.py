"""Test package.

Final-run CS-03: the suite must never write into a pre-set learner-data directory. history.HISTORY_PATH (and
the other learner paths) are bound from SPE_DATA_DIR at import time, so the variable is removed here, before any test
module imports security_plus_engine. Tests that need a data directory create a temporary one themselves, and
subprocesses inherit this cleaned environment.
"""
import os

os.environ.pop("SPE_DATA_DIR", None)
