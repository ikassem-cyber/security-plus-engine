import time
from datetime import datetime, timezone, timedelta
from security_plus_engine import mastery
P = mastery.load_policy()
T0 = datetime(2026, 10, 1, tzinfo=timezone.utc); NOW = datetime(2026, 11, 7, tzinfo=timezone.utc)
for n in (1000, 2000, 4000):
    rows = [{"time": T0 + timedelta(seconds=i), "question_id": f"Q{i%2}", "correct": True, "confidence": "sure", "difficulty": "m"} for i in range(n)]
    t = time.perf_counter(); lv = mastery._level(rows, "application", P, NOW); print(n, "two-q never-spread", lv, f"{time.perf_counter()-t:.2f}s")
    rows = [{"time": T0 + timedelta(seconds=i), "question_id": f"Q{i%50}", "correct": True, "confidence": "sure", "difficulty": "m"} for i in range(n)]
    t = time.perf_counter(); lv = mastery._level(rows, "application", P, NOW); print(n, "50-q never-spread", lv, f"{time.perf_counter()-t:.2f}s")
