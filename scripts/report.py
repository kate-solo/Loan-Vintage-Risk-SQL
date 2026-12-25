"""Export the results to results/*.json, draw the chart and fill the numbers into README.md. All maths lives in the SQL models."""
import json
import pathlib

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "vintage.duckdb"), read_only=True)


def rows(sql):
    cur = con.execute(sql)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def save(name, data):
    (ROOT / "results" / name).write_text(json.dumps(data, indent=2, default=float) + "\n")


same = rows("from loss_by_year_same_age order by age_months, worst_rank")
wrong = rows("from loss_by_year_wrong order by fiscal_year")
visible = rows("from when_was_it_visible order by fiscal_year")
alarms = rows("from early_alarm_history order by fiscal_year")
signal = rows("from early_signal_by_segment order by early_months")
segments = rows("from segment_loss order by dimension, segment")
mix = rows("from same_mix_comparison")[0]
lenders = rows("from loss_by_lender_activity order by lender_group, loan_size")
benchmark = rows("from benchmark_check")[0]
curve = rows("select * from vintage_curve where is_fully_observed order by fiscal_year, age_months")
totals = rows("""select count(*) as loans_approved, sum(gross_approval)::double as dollars_approved, count(*) filter (is_paid_out) as loans_paid_out,
                 count(*) filter (is_charged_off and charge_off_date is null) as charge_offs_without_date from stg_loans""")[0]
save("loss_by_year.json", {"same_age": same, "wrong": wrong})
save("early_warning.json", {"visible_from": visible, "alarm_history": alarms, "signal_by_segment": signal})
save("segments.json", {"by_segment": segments, "same_mix": mix, "by_lender_activity": lenders, "benchmark": benchmark})
save("totals.json", totals)

at36 = sorted((r for r in same if r["age_months"] == 36), key=lambda r: r["worst_rank"])
at60 = sorted((r for r in same if r["age_months"] == 60), key=lambda r: r["worst_rank"])
no_relief = [r for r in at36 if not r["has_covid_relief"]]
rate36 = {r["fiscal_year"]: r["loss_rate"] for r in at36}
naive = {r["fiscal_year"]: r["loss_rate_so_far"] for r in wrong}
seen = {r["fiscal_year"]: r["visible_from_age"] for r in visible}
checked = [r for r in alarms if r["times_usual_at_60"] is not None and r["alarm_at_18"]]
sizes = [r["times_usual"] for r in segments if r["dimension"] == "loan_size"]
now = {r["fiscal_year"]: r for r in alarms}
p = lambda x, d=2: f"{100 * x:.{d}f}%"
n = lambda x: f"{x:,.0f}"
assert at36[0]["fiscal_year"] == 2023 and at36[-1]["fiscal_year"] == 2020 and at60[0]["fiscal_year"] == 2010
busy = {r["loan_size"]: r for r in lenders if r["lender_group"].startswith("4.")}
small = {r["loan_size"]: r for r in lenders if r["lender_group"].startswith("1.")}
busy_sizes = [r["times_usual_same_size"] for size, r in busy.items() if size != "All sizes"]
values = {
    "busy": p(busy["All sizes"]["loss_rate_2023"]), "busy_usual": p(busy["All sizes"]["loss_rate_2010_2019"]),
    "busy_times": f"{busy['All sizes']['times_usual_same_size']:.1f}", "busy_low": f"{min(busy_sizes):.1f}", "busy_high": f"{max(busy_sizes):.1f}",
    "small": p(small["All sizes"]["loss_rate_2023"]), "small_usual": p(small["All sizes"]["loss_rate_2010_2019"]),
    "small_times": f"{small['All sizes']['times_usual_same_size']:.1f}", "small_losses": str(int(small["All sizes"]["losses_2023"])),
    "bench_all": f"{benchmark['times_usual_2010_2019']:.2f}", "bench_early": f"{benchmark['times_usual_2010_2016']:.2f}",
    "gap": f"{100 * (at36[0]['loss_rate'] - at36[-1]['loss_rate']):.2f}", "times": f"{at36[0]['loss_rate'] / at36[-1]['loss_rate']:.0f}",
    "worst_year": str(at36[0]["fiscal_year"]), "worst": p(at36[0]["loss_rate"]), "best_year": str(at36[-1]["fiscal_year"]), "best": p(at36[-1]["loss_rate"]),
    "fair_best_year": str(no_relief[-1]["fiscal_year"]), "fair_best": p(no_relief[-1]["loss_rate"]),
    "fair_times": f"{at36[0]['loss_rate'] / no_relief[-1]['loss_rate']:.1f}", "years36": str(len(at36)), "years60": str(len(at60)),
    "worst60": p(at60[0]["loss_rate"]), "best60_year": str(at60[-1]["fiscal_year"]), "best60": p(at60[-1]["loss_rate"]),
    "naive_2010": p(naive[2010]), "naive_2016": p(naive[2016]), "naive_2023": p(naive[2023]), "naive_2024": p(naive[2024]),
    "right_2010": p(rate36[2010]), "right_2016": p(rate36[2016]), "right_2023": p(rate36[2023]),
    "seen_2023": str(seen[2023]), "seen_2010": str(seen[2010]),
    "alarms": str(len(checked)), "alarms_right": str(sum(r["really_bad_at_60"] for r in checked)),
    "alarm_2010": f"{now[2010]['times_usual_at_18']:.2f}", "alarm_2023": f"{now[2023]['times_usual_at_18']:.1f}",
    "signal_18": f"{signal[1]['rank_correlation']:.2f}", "signal_18_low": f"{signal[1]['weakest_year']:.2f}",
    "signal_12": f"{signal[0]['rank_correlation']:.2f}", "random_18": f"{signal[1]['random_order']:.2f}",
    "size_low": f"{min(sizes):.1f}", "size_high": f"{max(sizes):.1f}",
    "usual_pooled": p(mix["loss_rate_2010_2019"]), "same_mix": p(mix["loss_rate_2023_same_mix"]),
    "approved": n(totals["loans_approved"]), "paid_out": n(totals["loans_paid_out"]), "dollars": f"{totals['dollars_approved'] / 1e9:,.0f}",
    "undated": str(totals["charge_offs_without_date"]),
}
readme = (ROOT / "docs" / "README.template.md").read_text()
for key, value in values.items():
    readme = readme.replace("{{" + key + "}}", value)
assert "{{" not in readme, "unfilled placeholder in README"
(ROOT / "README.md").write_text(readme)

INK, SOFT, GREY = "#191919", "#666666", "#cfcfcf"
strong = {2023: "#f47230", 2010: "#6a4ce2", 2020: "#257de0"}
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12})
fig, ax = plt.subplots(figsize=(9.6, 4.6))
for year in sorted({r["fiscal_year"] for r in curve}, key=lambda y: y in strong):
    pts = [(r["age_months"], 100 * r["loss_rate"]) for r in curve if r["fiscal_year"] == year and r["age_months"] <= 72]
    ax.plot(*zip(*pts), color=strong.get(year, GREY), lw=2.4 if year in strong else 1.2, zorder=3 if year in strong else 2)
    if year in strong:
        note = {2023: "2023, worst\nat 36 months", 2010: "2010", 2020: "2020 (COVID relief)"}[year]
        place = {"xytext": (-8, 16), "ha": "right"} if year == 2023 else {"xytext": (6, 4), "ha": "left"}
        ax.annotate(note, pts[-1], textcoords="offset points", color=INK, fontweight="bold", va="center", **place)
ax.axvline(36, color=SOFT, lw=1, ls=(0, (3, 3)), zorder=1)
ax.text(35.4, 2.45, "every year up to 2023\ncan be compared here", color=SOFT, ha="right", va="top", fontsize=10.5)
ax.set_xlim(0, 90)
ax.set_ylim(0, 2.6)
ax.set_xticks(range(0, 73, 12))
ax.set_yticks([0, 0.5, 1, 1.5, 2, 2.5], ["0%", "0.5%", "1.0%", "1.5%", "2.0%", "2.5%"])
ax.set_xlabel("Months since approval", color=SOFT)
ax.set_title("Share of lent dollars written off, by year of approval", loc="left", color=INK, fontsize=13)
ax.grid(axis="y", color="#eeeeee")
ax.set_axisbelow(True)
ax.tick_params(colors=SOFT, length=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color("#d9d9d9")
fig.text(0.012, 0.01, "SBA 7(a) loans as of 30 September 2026. Grey: other approval years. Lines stop where a year is not fully observed.", color=SOFT, fontsize=10)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(ROOT / "docs" / "curves.png", dpi=170, facecolor="white")
print(json.dumps(values, indent=1))
