import time, random
from datetime import datetime, timezone, timedelta
from security_plus_engine import mastery
P = mastery.load_policy()
T0 = datetime(2026, 10, 1, tzinfo=timezone.utc); NOW = datetime(2026, 11, 7, tzinfo=timezone.utc)
def r(q, c, conf, mins): return {"time": T0 + timedelta(minutes=mins), "question_id": q, "correct": c, "confidence": conf, "difficulty": "medium"}
H = 60
cases = {
 "required_emerging": [r("Q1",1,"sure",0), r("Q2",1,"sure",1), r("Q2",0,"sure",12*H), r("Q1",1,"sure",12*H+1)],
 "required_unsorted": [r("Q1",1,"sure",12*H+1), r("Q2",0,"sure",12*H), r("Q2",1,"sure",1), r("Q1",1,"sure",0)],
 "single_sitting": [r("Q1",1,"sure",0), r("Q2",1,"sure",1), r("Q3",1,"sure",2), r("Q1",1,"sure",3)],
 "guess_spread": [r("Q1",1,"sure",0), r("Q2",1,"guess",12*H)],
 "unsure_spread": [r("Q1",1,"sure",0), r("Q2",1,"sure",1), r("Q2",1,"unsure",12*H)],
 "guess_after_miss": [r("Q1",1,"sure",0), r("Q2",1,"sure",1), r("Q2",0,"sure",12*H), r("Q2",1,"guess",12*H+1)],
 "legit_spaced": [r("Q1",1,"sure",0), r("Q2",1,"sure",12*H)],
 "same_q_repeat_spread": [r("Q1",1,"sure",0), r("Q1",1,"sure",12*H)],
 "miss_own_then_redo": [r("Q1",1,"sure",0), r("Q2",1,"sure",1), r("Q1",0,"sure",2), r("Q1",1,"sure",12*H)],
 "established_then_miss": [r("Q1",1,"sure",0), r("Q2",1,"sure",12*H), r("Q1",0,"sure",13*H)],
 "established_miss_clear": [r("Q1",1,"sure",0), r("Q2",1,"sure",12*H), r("Q1",0,"sure",13*H), r("Q2",1,"sure",13*H+1)],
 "miss_same_ts_as_strong": [r("Q1",1,"sure",0), r("Q2",1,"sure",12*H), r("Q1",0,"sure",12*H)],
}
for k, rows in cases.items():
    print(f"{k:26s}", mastery._level(rows, "application", P, NOW))
for n in (500, 2000, 4000):
    random.seed(1)
    rows = [r(f"Q{random.randint(1,8)}", random.random() < .6, random.choice(["sure","unsure","guess"]), i*7) for i in range(n)]
    # worst-ish case: threshold never met => all sure-correct prefixes checked
    worst = [r("Q1", 1, "sure", i) for i in range(n)]
    for name, rr in (("random", rows), ("never_met", worst)):
        t = time.perf_counter(); lv = mastery._level(rr, "application", P, NOW); dt = time.perf_counter() - t
        print(f"n={n} {name}: {lv} {dt:.3f}s")
