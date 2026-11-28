"""Download, clean and reshape the CDC BRFSS Nutrition, Physical Activity &
Obesity dataset into the small tidy tables that the charts read.

Pipeline
--------
raw CSV (~100k rows, one row = question x location x year x subgroup)
  -> clean()          normalise column names, types, keep the questions we use
  -> state_year()     Vis 1 / Vis 4 heat map / hero strip
  -> us_year()        national trend lines (supporting chart, Vis 1)
  -> behavior_scatter() Vis 2
  -> demographics()   Vis 3
  -> report_card()    Vis 4
  -> eda_summary()    numbers for the written report (shape, nulls, coverage)
"""
from __future__ import annotations

import json
import re
import shutil
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

UA = {"User-Agent": "Mozilla/5.0 (SI649 narrative-viz build script)"}


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------
def _fetch(urls: list[str], dest: Path, min_bytes: int) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    for url in urls:
        try:
            print(f"  downloading {url}")
            req = urllib.request.Request(url, headers=UA)
            tmp = dest.with_suffix(dest.suffix + ".part")
            with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            if tmp.stat().st_size < min_bytes:
                raise ValueError(f"file too small ({tmp.stat().st_size} bytes)")
            tmp.replace(dest)
            return dest
        except Exception as exc:  # try the next mirror
            errors.append(f"{url}: {exc}")
    raise RuntimeError("All downloads failed:\n" + "\n".join(errors))


def download_raw(force: bool = False) -> Path:
    if C.RAW_CSV.exists() and not force:
        print(f"  using cached {C.RAW_CSV.relative_to(C.ROOT)}")
        return C.RAW_CSV
    return _fetch(C.RAW_URLS, C.RAW_CSV, min_bytes=1_000_000)


def download_topojson(dest: Path) -> Path:
    cache = C.RAW_DIR / "us-10m.json"
    if not cache.exists():
        _fetch(C.TOPOJSON_URLS, cache, min_bytes=100_000)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(cache, dest)
    return dest


# ---------------------------------------------------------------------------
# Load & clean
# ---------------------------------------------------------------------------
def _norm(col: str) -> str:
    """'Data_Value' / 'data_value' / 'Data Value' -> 'datavalue'."""
    return re.sub(r"[^a-z0-9]", "", col.lower())


RENAME = {
    "yearstart": "year",
    "locationabbr": "abbr",
    "locationdesc": "location",
    "questionid": "qid",
    "question": "question",
    "datavalue": "value",
    "lowconfidencelimit": "lcl",
    "highconfidencelimit": "hcl",
    "samplesize": "n",
    "stratificationcategory1": "strat_cat",
    "stratification1": "group",
    "stratificationcategoryid1": "strat_cat_id",
    "datavaluetype": "value_type",
    "datavaluefootnote": "footnote",
}
REQUIRED = ["year", "abbr", "qid", "value", "strat_cat_id", "group"]


def load_raw(path: Path = C.RAW_CSV) -> pd.DataFrame:
    raw = pd.read_csv(path, low_memory=False)
    raw.columns = [_norm(c) for c in raw.columns]
    return raw


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.rename(columns={k: v for k, v in RENAME.items() if k in raw.columns})
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise KeyError(f"Expected columns not found: {missing}. Got: {list(raw.columns)}")

    for col in ["year", "value", "lcl", "hcl", "n"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["abbr", "qid", "strat_cat_id", "group", "strat_cat"]:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()

    # Only plain prevalence values (the dataset has one value type, but be safe)
    if "value_type" in df.columns:
        df = df[df["value_type"].fillna("Value").str.contains("Value", case=False)]

    df = df[df["qid"].isin(C.QUESTIONS.keys())].copy()
    df["year"] = df["year"].astype("Int64")
    df["measure"] = df["qid"].map(lambda q: C.QUESTIONS[q]["short"])
    df["is_total"] = df["strat_cat_id"].str.upper().eq("OVR")
    keep = ["year", "abbr", "qid", "measure", "strat_cat_id", "group", "is_total",
            "value", "lcl", "hcl", "n"]
    return df[[c for c in keep if c in df.columns]].reset_index(drop=True)


def _add_state_meta(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df["abbr"].isin(C.STATES.keys())].copy()
    df["id"] = df["abbr"].map(lambda a: C.STATES[a][0])
    df["state"] = df["abbr"].map(lambda a: C.STATES[a][1])
    df["region"] = df["abbr"].map(lambda a: C.STATES[a][2])
    return df


def _totals(df: pd.DataFrame, qids) -> pd.DataFrame:
    return df[df["is_total"] & df["qid"].isin(qids) & df["value"].notna()].copy()


# ---------------------------------------------------------------------------
# Tables for the charts
# ---------------------------------------------------------------------------
def state_year(df: pd.DataFrame) -> pd.DataFrame:
    """Obesity + inactivity, every state x year (overall population)."""
    t = _add_state_meta(_totals(df, [C.Q_OBESITY, C.Q_INACTIVE]))
    # sort key for the heat map: each state's most recent obesity value
    ob = t[t["qid"] == C.Q_OBESITY].sort_values("year")
    latest = ob.groupby("abbr")["value"].last()
    t["sort_key"] = t["abbr"].map(latest)
    cols = ["abbr", "id", "state", "region", "year", "measure", "value", "lcl", "hcl", "n", "sort_key"]
    return t[cols].sort_values(["measure", "abbr", "year"]).reset_index(drop=True)


def us_year(df: pd.DataFrame) -> pd.DataFrame:
    t = _totals(df, [C.Q_OBESITY, C.Q_INACTIVE])
    t = t[t["abbr"] == C.US]
    return t[["year", "measure", "value", "lcl", "hcl", "n"]].sort_values(["measure", "year"]).reset_index(drop=True)


def latest_full_year(t: pd.DataFrame, min_states: int = 45):
    """Most recent year in which at least `min_states` states report a value."""
    counts = t.groupby("year")["abbr"].nunique()
    ok = counts[counts >= min_states]
    return int(ok.index.max()) if len(ok) else int(counts.index.max())


def behavior_scatter(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """One row per state x behavior: behavior % vs obesity % in the same year.

    Behaviors are not asked every year (the physical-activity module rotates),
    so for each behavior we use the most recent year that also has obesity data
    for most states.
    """
    ob = _add_state_meta(_totals(df, [C.Q_OBESITY]))[["abbr", "year", "value"]]
    ob = ob.rename(columns={"value": "obesity"})
    frames, years = [], {}
    for qid in C.SCATTER_QIDS:
        b = _add_state_meta(_totals(df, [qid]))
        pair = b.merge(ob, on=["abbr", "year"], how="inner")
        if pair.empty:
            continue
        yr = latest_full_year(pair)
        pair = pair[pair["year"] == yr].copy()
        pair["behavior"] = C.QUESTIONS[qid]["short"]
        pair = pair.rename(columns={"value": "behavior_value"})
        frames.append(pair[["behavior", "qid", "year", "abbr", "state", "region", "behavior_value", "obesity"]])
        years[qid] = yr
    out = pd.concat(frames, ignore_index=True)
    return out, years


def _group_order(group: str) -> int:
    try:
        return C.GROUP_ORDER.index(group)
    except ValueError:
        return 999


def demographics(df: pd.DataFrame) -> pd.DataFrame:
    """Obesity and inactivity by income/education/age/race/sex, for the U.S.
    and every state, using each place's most recent year with data."""
    d = df[(~df["is_total"]) & df["qid"].isin([C.Q_OBESITY, C.Q_INACTIVE]) & df["value"].notna()].copy()
    d["dim"] = d["strat_cat_id"].str.upper().map(C.DIMENSIONS)
    d = d[d["dim"].notna() & ~d["group"].isin(C.DROP_GROUPS)]
    d = d[d["abbr"].isin(list(C.STATES) + [C.US])]
    latest = d.groupby(["abbr", "qid"])["year"].transform("max")
    d = d[d["year"] == latest].copy()
    d["state"] = d["abbr"].map(lambda a: C.US_NAME if a == C.US else C.STATES[a][1])
    d["order"] = d["group"].map(_group_order)
    cols = ["abbr", "state", "year", "measure", "dim", "group", "order", "value", "lcl", "hcl", "n"]
    return d[cols].sort_values(["abbr", "measure", "dim", "order"]).reset_index(drop=True)


def report_card(df: pd.DataFrame) -> pd.DataFrame:
    """Each state's latest value for six indicators vs the U.S. in the same year.

    Healthy-behavior questions are flipped (100 - value) so every row reads as
    an unhealthy outcome: a positive difference always means 'worse than U.S.'.
    Status uses the state's 95% confidence interval: if the U.S. value lies
    outside it, the difference is flagged as clear.
    """
    rows = []
    qids = [q for q, _ in C.CARD_ROWS]
    t = _totals(df, qids)
    us = t[t["abbr"] == C.US].set_index(["qid", "year"])["value"]
    us = us[~us.index.duplicated()]
    st = _add_state_meta(t)
    st = st[st["year"] == st.groupby(["abbr", "qid"])["year"].transform("max")]
    label = dict(C.CARD_ROWS)
    for r in st.itertuples(index=False):
        if (r.qid, r.year) not in us.index:
            continue
        u = float(us.loc[(r.qid, r.year)])
        v, lo, hi = float(r.value), r.lcl, r.hcl
        if C.QUESTIONS[r.qid]["invert"]:
            v, u = 100 - v, 100 - u
            lo, hi = (100 - hi if pd.notna(hi) else np.nan), (100 - lo if pd.notna(lo) else np.nan)
        diff = v - u
        if pd.notna(lo) and lo > u:
            status = C.STATUS[0]
        elif pd.notna(hi) and hi < u:
            status = C.STATUS[2]
        else:
            status = C.STATUS[1]
        rows.append(dict(
            abbr=r.abbr, state=r.state, qid=r.qid, indicator=label[r.qid],
            order=qids.index(r.qid), year=int(r.year),
            value=round(v, 1), lcl=None if pd.isna(lo) else round(lo, 1),
            hcl=None if pd.isna(hi) else round(hi, 1),
            us_value=round(u, 1), diff=round(diff, 1), status=status,
            label_text=f"{v:.1f}% vs {u:.1f}% U.S. ({int(r.year)})",
        ))
    return pd.DataFrame(rows).sort_values(["abbr", "order"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# EDA summary (feeds the written report)
# ---------------------------------------------------------------------------
def eda_summary(raw: pd.DataFrame, df: pd.DataFrame) -> dict:
    def years_for(q):
        return sorted(int(y) for y in df.loc[(df["qid"] == q) & df["value"].notna(), "year"].dropna().unique())

    raw_value_col = "datavalue" if "datavalue" in raw.columns else None
    tot = df[df["is_total"]]
    summary = {
        "raw_shape": list(raw.shape),
        "raw_columns": list(raw.columns),
        "raw_null_counts": {c: int(raw[c].isna().sum()) for c in raw.columns},
        "raw_rows_missing_value": int(raw[raw_value_col].isna().sum()) if raw_value_col else None,
        "n_questions_total": int(raw["questionid"].nunique()) if "questionid" in raw.columns else None,
        "n_locations": int(raw["locationabbr"].nunique()) if "locationabbr" in raw.columns else None,
        "year_range": [int(df["year"].min()), int(df["year"].max())],
        "rows_used": int(len(df)),
        "rows_by_question": {q: int((df["qid"] == q).sum()) for q in C.QUESTIONS},
        "years_by_question": {q: years_for(q) for q in C.QUESTIONS},
        "rows_by_stratification": df["strat_cat_id"].value_counts().to_dict(),
        "missing_value_share_by_stratification": (
            df.groupby("strat_cat_id")["value"].apply(lambda s: round(float(s.isna().mean()), 3)).to_dict()),
        "states_missing_obesity_by_year": {
            int(y): sorted(set(C.STATES) - set(g.loc[g["value"].notna(), "abbr"]))
            for y, g in tot[tot["qid"] == C.Q_OBESITY].groupby("year")
        },
        "value_describe_overall_by_question": {
            q: {k: round(float(v), 2) for k, v in g["value"].describe().items()}
            for q, g in tot[tot["abbr"].isin(C.STATES)].groupby("qid")
        },
    }
    if "footnote" in df.columns:
        summary["footnotes"] = df["footnote"].value_counts().head(5).to_dict()
    return summary


def write_eda_markdown(summary: dict, path: Path) -> None:
    lines = ["# EDA summary (auto-generated by build.py)", ""]
    lines += [f"- Raw shape: **{summary['raw_shape'][0]:,} rows x {summary['raw_shape'][1]} columns**",
              f"- Distinct questions in raw file: {summary['n_questions_total']}",
              f"- Distinct locations: {summary['n_locations']}",
              f"- Years: {summary['year_range'][0]}–{summary['year_range'][1]}",
              f"- Raw rows with no Data_Value: {summary['raw_rows_missing_value']}", ""]
    lines += ["## Questions used and the years they were asked", "",
              "| QID | Question | Rows | Years |", "|---|---|---|---|"]
    for q, meta in C.QUESTIONS.items():
        yrs = summary["years_by_question"].get(q, [])
        lines.append(f"| {q} | {meta['long']} | {summary['rows_by_question'].get(q, 0):,} | {', '.join(map(str, yrs))} |")
    lines += ["", "## Rows by stratification category", ""]
    for k, v in summary["rows_by_stratification"].items():
        miss = summary["missing_value_share_by_stratification"].get(k)
        lines.append(f"- {k}: {v:,} rows ({miss:.1%} missing value)")
    lines += ["", "## States (incl. DC) without an obesity estimate, by year", ""]
    for y, s in summary["states_missing_obesity_by_year"].items():
        lines.append(f"- {y}: {', '.join(s) if s else 'none'}")
    lines += ["", "## Distribution of state-level values (overall population)", "",
              "| QID | count | mean | std | min | 25% | 50% | 75% | max |", "|---|---|---|---|---|---|---|---|---|"]
    for q, d in summary["value_describe_overall_by_question"].items():
        lines.append(f"| {q} | " + " | ".join(str(d.get(k)) for k in
                     ["count", "mean", "std", "min", "25%", "50%", "75%", "max"]) + " |")
    lines += ["", "## Null counts per raw column", ""]
    for c, n in summary["raw_null_counts"].items():
        lines.append(f"- {c}: {n:,}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_json(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    records = json.loads(df.to_json(orient="records", double_precision=3))
    path.write_text(json.dumps(records, separators=(",", ":")), encoding="utf-8")
