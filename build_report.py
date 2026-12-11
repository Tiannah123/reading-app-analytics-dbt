"""Build the charts and a short Word report from the dbt marts (synthetic data)."""
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
CHARTS = HERE / "charts"
CHARTS.mkdir(exist_ok=True)
con = duckdb.connect(str(HERE / "reading_app.duckdb"), read_only=True)

INK, MUTED, A, B, C, D = "#1f2933", "#7b8794", "#2f6fdf", "#e8833a", "#3aa76d", "#9b59b6"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})

ue = con.sql("select * from fct_monthly_unit_economics order by month_start").df()
br = con.sql("select * from rpt_active_readers_bridge order by month_start").df()
fc = con.sql("select * from fct_first_48h_conversion").df()
rt = con.sql("""select months_since_start, sum(still_paying)/sum(cohort_size) as rate
                from fct_monthly_plan_retention group by 1 order by 1""").df()
months = ue["month_start"].dt.strftime("%b")

# 1. Cost to serve per active reader, by component
fig, ax = plt.subplots(figsize=(7, 3.2))
parts = [("ai_tutor_cost_usd", "AI tutor", A), ("payment_cost_usd", "Payments", B),
         ("support_cost_usd", "Support", C), ("hosting_cost_usd", "Hosting", D)]
bottom = 0
for col, label, color in parts:
    vals = ue[col] / ue["active_readers"]
    ax.bar(months, vals, bottom=bottom, color=color, label=label, width=0.65)
    bottom = bottom + vals
for x, v in zip(months, ue["cost_per_active_reader_usd"]):
    ax.text(x, v + 0.05, f"${v:.2f}", ha="center", fontsize=8, color=INK)
ax.set_ylabel("USD per active reader")
ax.set_title("Cost to serve one active reader per month", loc="left", fontsize=11, color=INK)
ax.legend(ncol=4, frameon=False, fontsize=8, loc="upper left")
ax.set_ylim(0, 3.8)
fig.tight_layout(); fig.savefig(CHARTS / "1_cost_per_reader.png", dpi=200); plt.close(fig)

# 2. Bridge for November: quick dashboard vs agreed number
nov = br.iloc[-2]  # October: the last month with data on both sides of the month boundary
bridge_month = nov.month_start.strftime('%B')
steps = [("Quick\ndashboard", nov.quick_dashboard_active_readers),
         ("Test\naccounts", nov.less_test_accounts),
         ("Opened app,\ndid not read", nov.less_opened_app_but_did_not_read),
         ("UTC vs Pacific\n(out)", nov.less_utc_vs_pacific_shift_out),
         ("UTC vs Pacific\n(in)", nov.plus_utc_vs_pacific_shift_in),
         ("Agreed\nnumber", nov.agreed_active_readers)]
fig, ax = plt.subplots(figsize=(7, 3.2))
running = 0
for i, (label, v) in enumerate(steps):
    if i in (0, len(steps) - 1):
        ax.bar(i, v, color=A); running = v
        ax.text(i, v + 15, f"{int(v):,}", ha="center", fontsize=9, color=INK)
    else:
        ax.bar(i, abs(v), bottom=running + min(v, 0), color=B if v < 0 else C)
        ax.text(i, running + max(v, 0) + 15, f"{int(v):+d}", ha="center", fontsize=9, color=INK)
        running += v
ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=8)
lo = nov.agreed_active_readers - 120
ax.set_ylim(lo, nov.quick_dashboard_active_readers + 40)
ax.set_ylabel(f"Children (axis starts at {int(lo):,})", fontsize=8)
ax.set_title(f"{bridge_month} active readers: why the two dashboards disagree", loc="left", fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(CHARTS / "2_bridge.png", dpi=200); plt.close(fig)

# 3. Trial-to-paid by first-48h reading, per channel
fig, ax = plt.subplots(figsize=(7, 3.0))
chans = ["organic", "paid_social", "referral", "school_partner"]
names = ["Organic", "Paid social", "Referral", "School partner"]
w = 0.38
for k, (flag, color, lab) in enumerate([(True, C, "Read within 48h"), (False, MUTED, "Did not")]):
    vals = [fc[(fc.acquisition_channel == ch) & (fc.read_within_48h == flag)].trial_to_paid_rate.iloc[0] for ch in chans]
    xs = [i + (k - 0.5) * w for i in range(len(chans))]
    ax.bar(xs, vals, width=w, color=color, label=lab)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.015, f"{v:.0%}", ha="center", fontsize=8, color=INK)
ax.set_xticks(range(len(chans)), names)
ax.set_ylim(0, 0.92); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.set_title("Trial-to-paid rate: did the child read in the first 48 hours?", loc="left", fontsize=11, color=INK)
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center")
fig.tight_layout(); fig.savefig(CHARTS / "3_first_48h.png", dpi=200); plt.close(fig)

# 4. Monthly-plan retention curve
fig, ax = plt.subplots(figsize=(7, 2.8))
ax.plot(rt.months_since_start, rt.rate, marker="o", color=A)
for x, v in zip(rt.months_since_start, rt.rate):
    if x in (1, 3, 6, 9):
        ax.text(x, v + 0.03, f"{v:.0%}", ha="center", fontsize=8, color=INK)
ax.set_ylim(0, 1.05); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.set_xlabel("Months after first payment")
ax.set_title("Monthly-plan families still paying", loc="left", fontsize=11, color=INK)
fig.tight_layout(); fig.savefig(CHARTS / "4_retention.png", dpi=200); plt.close(fig)

# ---- numbers used in the text
first, last = ue.iloc[0], ue.iloc[-1]
ai_share = last.ai_tutor_cost_usd / last.cost_to_serve_usd
mins_per_reader_first = first.minutes_read / first.active_readers
mins_per_reader_last = last.minutes_read / last.active_readers
gap = nov.quick_dashboard_active_readers - nov.agreed_active_readers
fast = fc[fc.read_within_48h]; slow = fc[~fc.read_within_48h]
fast_rate = fast.converted.sum() / fast.trials.sum()
slow_rate = slow.converted.sum() / slow.trials.sum()
slow_share = slow.trials.sum() / fc.trials.sum()
ret3 = rt[rt.months_since_start == 3].rate.iloc[0]
ret6 = rt[rt.months_since_start == 6].rate.iloc[0]

# ---- Word report
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.8); s.top_margin = s.bottom_margin = Inches(0.7)


def h(text, size=13):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = True; r.font.size = Pt(size)
    r.font.color.rgb = RGBColor(0x1F, 0x29, 0x33); return p


def para(text, italic=False):
    p = doc.add_paragraph(); r = p.add_run(text); r.italic = italic; return p


def bullet(text):
    doc.add_paragraph(text, style="List Bullet")


h("Reading-app analytics: a sample of how I would work as Ello's first analyst", 15)
para("Jesutofunmi Ajobo  |  github.com/Tiannah123  |  linkedin.com/in/jesutofunmi-ajobo")
para("All data here is synthetic. I generated it to look like a children's reading-app subscription "
     "business (trials, monthly and annual plans, reading sessions, AI tutor costs). Prices, costs and "
     "behaviour are my assumptions, not Ello's numbers. The point is the method: dbt models with tests, "
     "agreed metric definitions, and numbers that reconcile.", italic=True)

h("What I built")
bullet("A dbt project (runs on DuckDB here; the same SQL pattern runs on BigQuery): 5 staging models, "
       "3 intermediate models, 4 marts and 1 reconciliation report, with 16 data tests. All 29 build steps pass.")
bullet("Staging fixes the problems real app data has: duplicate session rows from app retries, test accounts, "
       "sessions where the app was opened but nothing was read, and UTC timestamps that must be reported in Pacific time.")
bullet("Every metric has one written definition in the dbt docs, so a quick dashboard and Metabase can be checked against the same rule.")

h("1. Two dashboards disagree: here is exactly why")
para(f"In {bridge_month}, a quick dashboard built on the raw session table shows {int(nov.quick_dashboard_active_readers):,} "
     f"active readers; the agreed definition gives {int(nov.agreed_active_readers):,}. The bridge below explains all "
     f"{int(gap)} children of the gap: test accounts ({int(-nov.less_test_accounts)}), children who opened the app but "
     f"did not read ({int(-nov.less_opened_app_but_did_not_read)}), and evening reading that falls in a different month "
     f"in UTC than in Pacific time. A dbt test fails the build if the bridge ever stops adding up.")
doc.add_picture(str(CHARTS / "2_bridge.png"), width=Inches(6.3))

h("2. Cost per child")
para(f"Cost to serve one active reader went from ${first.cost_per_active_reader_usd:.2f} in January to "
     f"${last.cost_per_active_reader_usd:.2f} in November, while gross margin stayed around "
     f"{ue.gross_margin_pct.mean():.0%}. The AI tutor is {ai_share:.0%} of the cost, and minutes read per reader rose "
     f"from {mins_per_reader_first:.0f} to {mins_per_reader_last:.0f} a month. That is good news for engagement, "
     f"but it means cost per child grows with engagement unless the cost per AI minute falls. This is the line I would watch most closely.")
doc.add_picture(str(CHARTS / "1_cost_per_reader.png"), width=Inches(6.3))

h("3. Onboarding: the first 48 hours")
para(f"Families whose child read within 48 hours of signing up converted to paid at {fast_rate:.0%}, against "
     f"{slow_rate:.0%} for the rest, in every channel. {slow_share:.0%} of trials do not get a first reading session "
     f"in 48 hours. In real data I would test whether a nudge to read on day one moves conversion, rather than "
     f"assume the link is causal.")
doc.add_picture(str(CHARTS / "3_first_48h.png"), width=Inches(6.3))

h("4. Retention")
para(f"{ret3:.0%} of monthly-plan families are still paying after 3 months and {ret6:.0%} after 6. Paired with cost "
     f"per child, this gives lifetime value per family and how much Ello can afford to spend to acquire one.")
doc.add_picture(str(CHARTS / "4_retention.png"), width=Inches(6.3))

h("What I would do in my first weeks at Ello")
bullet("Write down one definition for each KPI with finance, product and marketing, and put it in dbt so every dashboard uses it.")
bullet("Add reconciliation tests between dbt models and the billing system, so a wrong number fails the build instead of reaching a board deck.")
bullet("Build cost per child from real AI, support and payment costs, and track it monthly next to retention.")
bullet("Map the onboarding funnel from signup to first reading session to paid, and find the biggest drop.")

out = HERE / "Ello_Work_Sample_Jesutofunmi_Ajobo.docx"
doc.save(out)
print("saved", out)
print(f"gap={gap} fast={fast_rate:.3f} slow={slow_rate:.3f} slow_share={slow_share:.3f} ai_share={ai_share:.3f} "
      f"mins {mins_per_reader_first:.1f}->{mins_per_reader_last:.1f} ret3={ret3:.3f} ret6={ret6:.3f} gm={ue.gross_margin_pct.mean():.3f}")
