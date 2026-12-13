"""Summary statistics for the future online article, computed from the tidy tables in data.py.
"""
from __future__ import annotations

import datetime as dt

import pandas as pd

from . import config as C


def f1(x) -> str:
    return "—" if x is None or pd.isna(x) else f"{float(x):.1f}"


def _join(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f" and {names[-1]}"


def _num_word(n: int) -> str:
    words = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
    return words[n] if 0 <= n < len(words) else str(n)


def compute(sy: pd.DataFrame, us: pd.DataFrame, scatter: pd.DataFrame, scatter_years: dict,
            demo: pd.DataFrame, card: pd.DataFrame) -> dict:
    s: dict[str, str] = {}

    # national trend
    usob = us[us["measure"] == C.MEASURE_OB].set_index("year")["value"]
    uspa = us[us["measure"] == C.MEASURE_PA].set_index("year")["value"]
    y0, y1 = int(usob.index.min()), int(usob.index.max())
    s.update(first_year=str(y0), latest_year=str(y1), n_years=str(y1 - y0 + 1))
    s.update(us_ob_first=f1(usob[y0]), us_ob_latest=f1(usob[y1]),
             us_ob_change=f1(usob[y1] - usob[y0]),
             us_ob_rel=f"{(usob[y1] / usob[y0] - 1) * 100:.0f}")
    s.update(us_pa_first=f1(uspa.get(y0)), us_pa_latest=f1(uspa.get(y1)),
             us_pa_max=f1(uspa.max()), us_pa_max_year=str(int(uspa.idxmax())),
             us_pa_min=f1(uspa.min()), us_pa_min_year=str(int(uspa.idxmin())))
    lowest_now = int(uspa.idxmin()) == y1
    s["pa_trend_sentence"] = (
        f"the share of adults reporting no leisure-time physical activity moved from {f1(uspa.get(y0))}% to "
        f"{f1(uspa.get(y1))}%" + (", the lowest level in the series." if lowest_now else
                                  f". It was lowest in {int(uspa.idxmin())}, at {f1(uspa.min())}%."))
    s["us_ob_peak"] = f1(usob.max())
    s["us_ob_peak_year"] = str(int(usob.idxmax()))

    # states
    ob = sy[sy["measure"] == C.MEASURE_OB]
    first, last = ob[ob["year"] == y0], ob[ob["year"] == y1]
    s["n35_first"] = str(int((first["value"] >= 35).sum()))
    s["n35_latest"] = str(int((last["value"] >= 35).sum()))
    s["n35_first_word"] = _num_word(int((first["value"] >= 35).sum()))
    s["n_reporting_latest"] = str(last["abbr"].nunique())
    missing = sorted(C.STATES[a][1] for a in set(C.STATES) - set(last["abbr"]))
    s["missing_latest_sentence"] = (
        f"{_join(missing)} did not collect enough {y1} survey responses for CDC to publish an estimate, "
        f"so {'it appears' if len(missing) == 1 else 'they appear'} in gray for that year."
        if missing else "")
    top = last.sort_values("value", ascending=False).iloc[0]
    states_only = last[last["abbr"] != "DC"].sort_values("value")
    low = states_only.iloc[0]
    s.update(top_state=top["state"], top_value=f1(top["value"]),
             low_state=low["state"], low_value=f1(low["value"]))
    dc = last.loc[last["abbr"] == "DC", "value"]
    s["dc_value"] = f1(dc.iloc[0]) if len(dc) else "—"
    fmax = first.sort_values("value", ascending=False).iloc[0]
    s.update(max_first_state=fmax["state"], max_first_value=f1(fmax["value"]))
    n0 = int((first["value"] >= 35).sum())
    s["first_35_sentence"] = (
        f"No state had reached 35%. {fmax['state']} came closest, at {f1(fmax['value'])}%." if n0 == 0 else
        f"Only {_num_word(n0)} {'state was' if n0 == 1 else 'states were'} at or above 35%; "
        f"{fmax['state']} was highest, at {f1(fmax['value'])}%.")

    # rise per state: first year vs each state's own latest year
    piv = ob.sort_values("year").groupby("abbr").agg(v0=("value", "first"), y_first=("year", "first"),
                                                     v1=("value", "last"))
    piv = piv[piv["y_first"] == y0]
    s["n_rose"] = str(int((piv["v1"] > piv["v0"]).sum()))
    s["n_compared"] = str(len(piv))
    # Interactive 1 headline: "every state and D.C." when every jurisdiction rose
    n_rose, n_cmp = int((piv["v1"] > piv["v0"]).sum()), len(piv)
    if n_rose == n_cmp == len(C.STATES):
        s["rose_headline"] = f"Obesity rose in every state and D.C. between {y0} and {y1}"
        s["rose_sentence"] = "The rate rose in every state and D.C."
    elif n_rose == n_cmp:
        s["rose_headline"] = f"Obesity rose in all {n_cmp} states with data between {y0} and {y1}"
        s["rose_sentence"] = f"The rate rose in all {n_cmp} states with data in both years."
    else:
        s["rose_headline"] = f"Obesity rose in {n_rose} of {n_cmp} states between {y0} and {y1}"
        s["rose_sentence"] = f"The rate rose in {n_rose} of the {n_cmp} states with data in both years."
    both = ob[ob["year"].isin([y0, y1])].pivot_table(index="abbr", columns="year", values="value").dropna()
    # Spearman rho = Pearson correlation of the ranks (avoids needing scipy)
    rho = both[y0].rank().corr(both[y1].rank()) if len(both) > 2 else float("nan")
    s["rank_corr"] = f"{rho:.2f}"
    if rho >= 0.7:
        s["rank_sentence"] = (f"State rankings have barely moved: most of the states with the highest rates today "
                              f"also had the highest rates in {y0}.")
    else:
        s["rank_sentence"] = (f"State rankings have shifted since {y0}: today's highest-rate states are not all "
                              f"the ones that led then.")
    s["max_rise"] = f1((piv["v1"] - piv["v0"]).max())
    s["max_rise_state"] = C.STATES[(piv["v1"] - piv["v0"]).idxmax()][1]

    # region averages (unweighted mean of states, latest year)
    reg = last.groupby("region")["value"].mean().sort_values(ascending=False)
    parts = [f"{r} {f1(v)}%" for r, v in reg.items()]
    s["region_sentence"] = _join(parts)
    s["top_region"] = reg.index[0]
    s["region_note"] = ("The Midwest, not the South, now has the highest average, a shift visible "
                        "on the map in Interactive 1." if reg.index[0] == "Midwest" else
                        f"The {reg.index[0]} has the highest average.")

    # inactivity extremes
    pa_last = sy[(sy["measure"] == C.MEASURE_PA) & (sy["year"] == y1)].sort_values("value")
    if len(pa_last):
        s.update(pa_top_state=pa_last.iloc[-1]["state"], pa_top_value=f1(pa_last.iloc[-1]["value"]),
                 pa_low_state=pa_last[pa_last["abbr"] != "DC"].iloc[0]["state"],
                 pa_low_value=f1(pa_last[pa_last["abbr"] != "DC"].iloc[0]["value"]))

    # scatter correlations
    for qid in C.SCATTER_QIDS:
        g = scatter[scatter["qid"] == qid]
        if len(g) > 2:
            s[f"r_{qid}"] = f"{g['behavior_value'].corr(g['obesity']):.2f}".replace("-", "−")  # typographic minus
            s[f"n_{qid}"] = str(len(g))
            s[f"yr_{qid}"] = str(scatter_years[qid])
        else:
            s[f"r_{qid}"], s[f"n_{qid}"], s[f"yr_{qid}"] = "—", "0", "—"

    # demographics (United States)
    d = demo[demo["abbr"] == C.US]

    def val(measure, dim, group):
        x = d[(d["measure"] == measure) & (d["dim"] == dim) & (d["group"] == group)]["value"]
        return float(x.iloc[0]) if len(x) else None

    def ends(dim):
        g = d[d["dim"] == dim].sort_values("order")["group"].unique()
        return (g[0], g[-1]) if len(g) else (None, None)

    s["demo_year"] = str(int(d["year"].max())) if len(d) else "—"
    lo, hi = ends("Income")
    # lowercase first letter so the label reads inside a sentence ("earning less than $15,000")
    s.update(inc_low_label=str(lo)[:1].lower() + str(lo)[1:], inc_high_label=str(hi))
    il, ih = val(C.MEASURE_PA, "Income", lo), val(C.MEASURE_PA, "Income", hi)
    s.update(inc_low_pa=f1(il), inc_high_pa=f1(ih), inc_pa_ratio=f1(il / ih) if il and ih else "—")
    s.update(inc_low_ob=f1(val(C.MEASURE_OB, "Income", lo)), inc_high_ob=f1(val(C.MEASURE_OB, "Income", hi)))
    inc_ob = d[(d["dim"] == "Income") & (d["measure"] == C.MEASURE_OB)]
    if len(inc_ob):
        s["inc_ob_spread"] = f1(inc_ob["value"].max() - inc_ob["value"].min())
    inc_pa = d[(d["dim"] == "Income") & (d["measure"] == C.MEASURE_PA)]
    if len(inc_pa):
        s["inc_pa_spread"] = f1(inc_pa["value"].max() - inc_pa["value"].min())

    lhs, col = "Less than high school", "College graduate"
    el, ec = val(C.MEASURE_PA, "Education", lhs), val(C.MEASURE_PA, "Education", col)
    s.update(edu_lhs_pa=f1(el), edu_col_pa=f1(ec), edu_pa_ratio=f1(el / ec) if el and ec else "—",
             edu_lhs_ob=f1(val(C.MEASURE_OB, "Education", lhs)),
             edu_col_ob=f1(val(C.MEASURE_OB, "Education", col)))

    age = d[(d["dim"] == "Age") & (d["measure"] == C.MEASURE_OB)].sort_values("value")
    if len(age):
        s.update(age_peak_group=age.iloc[-1]["group"].replace(" - ", "–"), age_peak_ob=f1(age.iloc[-1]["value"]),
                 age_young_ob=f1(val(C.MEASURE_OB, "Age", "18 - 24")))
    s.update(race_black_ob=f1(val(C.MEASURE_OB, "Race/Ethnicity", "Non-Hispanic Black")),
             race_asian_ob=f1(val(C.MEASURE_OB, "Race/Ethnicity", "Non-Hispanic Asian")),
             race_white_ob=f1(val(C.MEASURE_OB, "Race/Ethnicity", "Non-Hispanic White")),
             race_hisp_pa=f1(val(C.MEASURE_PA, "Race/Ethnicity", "Hispanic")),
             race_white_pa=f1(val(C.MEASURE_PA, "Race/Ethnicity", "Non-Hispanic White")))
    s.update(sex_f_pa=f1(val(C.MEASURE_PA, "Sex", "Female")), sex_m_pa=f1(val(C.MEASURE_PA, "Sex", "Male")))

    # default state (Michigan)
    a = C.DEFAULT_STATE
    s["def_state"] = C.STATES[a][1]
    mi = ob[ob["abbr"] == a].sort_values("year")
    if len(mi):
        yr = int(mi["year"].iloc[-1])
        same = ob[ob["year"] == yr].sort_values("value", ascending=False).reset_index(drop=True)
        rank = int(same.index[same["abbr"] == a][0]) + 1
        s.update(def_ob_latest=f1(mi["value"].iloc[-1]), def_ob_year=str(yr),
                 def_ob_first=f1(mi["value"].iloc[0]), def_rank=str(rank), def_n_ranked=str(len(same)))
    c = card[card["abbr"] == a]
    s["def_worse_n"] = str(int((c["status"] == C.STATUS[0]).sum()))
    s["def_better_n"] = str(int((c["status"] == C.STATUS[2]).sum()))
    worse = c[c["status"] == C.STATUS[0]]["indicator"].str.lower().tolist()
    better = c[c["status"] == C.STATUS[2]]["indicator"].str.lower().tolist()
    s["def_worse_list"] = _join(worse) if worse else "none of the six indicators"
    s["def_card_sentence"] = (
        (f"On the report card it is clearly worse than the U.S. on {_num_word(len(worse))} of six measures "
         f"({_join(worse)})" if worse else "On the report card it is not clearly worse than the U.S. on any measure")
        + (f" and clearly better on {_num_word(len(better))} ({_join(better)})." if better else
           " and not clearly better on any.")
    )

    # report card: how many states are worse on obesity
    oc = card[card["qid"] == C.Q_OBESITY]
    s["card_ob_worse"] = str(int((oc["status"] == C.STATUS[0]).sum()))
    s["card_ob_better"] = str(int((oc["status"] == C.STATUS[2]).sum()))

    s["build_date"] = (lambda d: f"{d:%B} {d.day}, {d.year}")(dt.date.today())
    return s
