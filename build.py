"""Build the article.

    Run `python build.py` to build the site.
    Run `python build.py --refresh` to fetch fresh CDC data.

Output: _site/.
Preview with `python -m http.server -d _site 8000`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil

import altair as alt

from viz import charts, config as C, data, site, stats


def main(refresh: bool = False) -> None:
    out = C.OUT
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(C.SITE_SRC / "assets", out / "assets")
    (out / "charts").mkdir(parents=True)

    print("1/5  Loading data")
    data.download_raw(force=refresh)
    raw = data.load_raw()
    df = data.clean(raw)
    print(f"     raw {raw.shape[0]:,} x {raw.shape[1]}  ->  {len(df):,} rows for {df['qid'].nunique()} questions")

    print("2/5  Building tidy tables")
    sy = data.state_year(df)
    us = data.us_year(df)
    scatter, scatter_years = data.behavior_scatter(df)
    demo = data.demographics(df)
    card = data.report_card(df)
    tables = {"state_year": sy, "us_year": us, "behavior_scatter": scatter,
              "demographics": demo, "report_card": card}
    C.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        data.write_json(t, out / "data" / f"{name}.json")
        t.to_csv(C.PROCESSED_DIR / f"{name}.csv", index=False)
        print(f"     {name:18s} {len(t):6,} rows")
    data.download_topojson(out / "data" / "us-10m.json")

    print("3/5  EDA summary")
    summary = data.eda_summary(raw, df)
    summary["retrieved"] = dt.date.today().isoformat()
    (out / "data" / "eda_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    data.write_eda_markdown(summary, C.ROOT / "reports" / "eda_summary.md")

    print("4/5  Charts")
    y0, y1 = int(us["year"].min()), int(us["year"].max())
    behaviors = [C.QUESTIONS[q]["short"] for q in C.SCATTER_QIDS if q in scatter_years]
    places = [C.US_NAME] + sorted(demo.loc[demo["abbr"] != C.US, "state"].unique().tolist())
    specs = {
        "fig_paradox": charts.fig_paradox(y0, y1),
        "vis1_map": charts.vis1_map(y0, y1),
        "vis2_scatter": charts.vis2_scatter(behaviors, C.QUESTIONS[C.Q_INACTIVE]["short"]),
        "vis3_demo": charts.vis3_demo(places),
        "vis4_card": charts.vis4_card(y0, y1),
    }
    for name, chart in specs.items():
        (out / "charts" / f"{name}.json").write_text(chart.to_json(indent=None), encoding="utf-8")
        print(f"     charts/{name}.json")

    print("5/5  Article")
    values = stats.compute(sy, us, scatter, scatter_years, demo, card)
    values.update(
        TITLE=C.TITLE, AUTHORS=C.AUTHORS, COURSE=C.COURSE,
        DATASET_CATALOG=C.DATASET_CATALOG, DATASET_PAGE=C.DATASET_PAGE, REPO_URL=site.repo_url(),
        # Match the Vega library versions to Altair.
        VEGA=getattr(alt, "VEGA_VERSION", "5"), VEGALITE=getattr(alt, "VEGALITE_VERSION", "5.20.1"),
        VEGAEMBED=getattr(alt, "VEGAEMBED_VERSION", "6"),
        HERO_SVG=site.hero_strip(sy, y0, y1), LEGEND=site.legend_html(),
        retrieved=(lambda d: f"{d:%B} {d.day}, {d.year}")(dt.date.today()),
    )
    (out / "data" / "stats.json").write_text(json.dumps(values | {"HERO_SVG": "…"}, indent=2))
    site.render(C.SITE_SRC / "template.html", out / "index.html", values)
    (out / ".nojekyll").touch()
    print(f"Done -> {out}/index.html")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true", help="re-download the CDC dataset")
    main(ap.parse_args().refresh)
