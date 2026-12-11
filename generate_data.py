"""Generate SYNTHETIC data for a children's reading-app subscription business.

Nothing here is Ello's real data. Prices, costs and behaviour are assumptions
chosen to look plausible, so the models and analysis can be shown end to end.

Writes CSV files to ./data:
  families.csv, children.csv, subscription_events.csv, reading_sessions.csv,
  cost_assumptions.csv
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 20261211
random.seed(SEED)

OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
END = datetime(2026, 11, 30, 23, 59, tzinfo=timezone.utc)
N_FAMILIES = 6000
N_TEST_FAMILIES = 40

CHANNELS = [("paid_social", 0.40), ("organic", 0.30), ("referral", 0.15), ("school_partner", 0.15)]
# chance the child reads within 2 days of signup, by channel (assumption)
FAST_START = {"paid_social": 0.45, "organic": 0.60, "referral": 0.70, "school_partner": 0.80}
PLANS = {"monthly": 14.99, "annual": 119.99}  # hypothetical prices
TRIAL_DAYS = 7


def pick(weighted):
    r, acc = random.random(), 0.0
    for value, w in weighted:
        acc += w
        if r <= acc:
            return value
    return weighted[-1][0]


def signup_time() -> datetime:
    # more signups later in the year (growth): sample with a rising weight
    span = (END - START).total_seconds()
    while True:
        x = random.random()
        if random.random() < 0.35 + 0.65 * x:
            return START + timedelta(seconds=x * span)


families, children, events, sessions = [], [], [], []
child_seq = 0
session_seq = 0


def add_sessions(child_id, family_active_from, family_active_to, weekly_rate, first_session_at):
    """Sessions while the family has access. Times are UTC."""
    global session_seq
    t = first_session_at
    while t and t < family_active_to and t <= END:
        minutes = max(0, round(random.gauss(13, 5)))
        if random.random() < 0.04:
            minutes = 0  # opened the app but did not read
        session_seq += 1
        sid = f"S{session_seq:07d}"
        row = {
            "session_id": sid,
            "child_id": child_id,
            "started_at_utc": t.strftime("%Y-%m-%d %H:%M:%S"),
            "minutes_read": minutes,
            "pages_read": max(0, round(minutes * random.uniform(0.8, 1.6))),
        }
        sessions.append(row)
        if random.random() < 0.015:  # app retry wrote the same session twice
            sessions.append(dict(row))
        gap_days = random.expovariate(weekly_rate / 7.0)
        # evening reading in the US: 6-9 pm Pacific = 01:00-05:00 UTC next day
        t = (t + timedelta(days=max(0.4, gap_days))).replace(
            hour=random.choice([1, 2, 3, 4, 2, 3]), minute=random.randint(0, 59))


for i in range(N_FAMILIES + N_TEST_FAMILIES):
    is_test = i >= N_FAMILIES
    fid = f"F{i + 1:05d}"
    signed_up = signup_time()
    channel = pick(CHANNELS)
    families.append({
        "family_id": fid,
        "signed_up_at_utc": signed_up.strftime("%Y-%m-%d %H:%M:%S"),
        "acquisition_channel": "internal" if is_test else channel,
        "is_test_account": "true" if is_test else "false",
    })
    n_kids = 1 if is_test else pick([(1, 0.75), (2, 0.22), (3, 0.03)])
    kid_ids = []
    for _ in range(n_kids):
        child_seq += 1
        cid = f"C{child_seq:05d}"
        kid_ids.append(cid)
        children.append({"child_id": cid, "family_id": fid, "age_years": random.randint(4, 8)})

    events.append({"family_id": fid, "event_type": "trial_started",
                   "event_at_utc": signed_up.strftime("%Y-%m-%d %H:%M:%S"), "plan": "", "amount_usd": "0"})

    fast = random.random() < (0.95 if is_test else FAST_START[channel])
    first = signed_up + (timedelta(hours=random.uniform(1, 40)) if fast
                         else timedelta(days=random.uniform(2.2, 6.5)))
    if not fast and random.random() < 0.35:
        first = None  # never read during the trial
    weekly = random.uniform(1.0, 4.5) if fast else random.uniform(0.5, 2.5)

    p_convert = 0.22 + (0.38 if fast else 0.0) + (0.10 if weekly > 3 else 0.0)
    if first is None:
        p_convert = 0.06
    trial_end = signed_up + timedelta(days=TRIAL_DAYS)
    access_to = trial_end
    if is_test or random.random() < p_convert:
        if trial_end <= END:
            plan = "annual" if random.random() < 0.28 else "monthly"
            events.append({"family_id": fid, "event_type": "paid_started",
                           "event_at_utc": trial_end.strftime("%Y-%m-%d %H:%M:%S"),
                           "plan": plan, "amount_usd": f"{PLANS[plan]:.2f}"})
            # churn: monthly plans can cancel at each renewal; engaged readers churn less
            access_to = END + timedelta(days=1)
            if plan == "monthly" and not is_test:
                hazard = 0.05 if weekly > 3 else 0.11
                renew = trial_end
                while True:
                    renew = renew + timedelta(days=30)
                    if renew > END:
                        break
                    if random.random() < hazard:
                        events.append({"family_id": fid, "event_type": "cancelled",
                                       "event_at_utc": renew.strftime("%Y-%m-%d %H:%M:%S"),
                                       "plan": plan, "amount_usd": "0"})
                        access_to = renew
                        break
                    events.append({"family_id": fid, "event_type": "renewed",
                                   "event_at_utc": renew.strftime("%Y-%m-%d %H:%M:%S"),
                                   "plan": plan, "amount_usd": f"{PLANS[plan]:.2f}"})
        else:
            access_to = END + timedelta(days=1)  # still in trial at the end of the data
    elif trial_end <= END:
        events.append({"family_id": fid, "event_type": "trial_ended_no_purchase",
                       "event_at_utc": trial_end.strftime("%Y-%m-%d %H:%M:%S"), "plan": "", "amount_usd": "0"})

    for k, cid in enumerate(kid_ids):
        start = first if k == 0 else (first + timedelta(days=random.uniform(0, 5)) if first else None)
        add_sessions(cid, signed_up, access_to, weekly * (12 if is_test else 1), start)


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows):,} rows")


random.shuffle(sessions)
write("families.csv", families)
write("children.csv", children)
write("subscription_events.csv", sorted(events, key=lambda r: r["event_at_utc"]))
write("reading_sessions.csv", sessions)
write("cost_assumptions.csv", [
    {"cost_item": "ai_tutor_inference", "unit": "per_minute_read", "usd": "0.012"},
    {"cost_item": "payment_processing_pct", "unit": "share_of_charge", "usd": "0.029"},
    {"cost_item": "payment_processing_fixed", "unit": "per_charge", "usd": "0.30"},
    {"cost_item": "customer_support", "unit": "per_paying_family_month", "usd": "0.80"},
    {"cost_item": "hosting_and_storage", "unit": "per_active_child_month", "usd": "0.25"},
])
