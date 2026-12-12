"""Altair chart definitions for the article.

Relationship to the other modules
---------------------------------
config.py  supplies shared constants: question IDs, state metadata, the color
           palette and binning, and the default selected state.
data.py    produces the five tidy tables these charts visualize:
           state_year, us_year, behavior_scatter, demographics, report_card.
           Each table is saved as data/<name>.json; the U.S. state shapes are
           saved as data/us-10m.json.
stats.py   computes the numbers quoted in the text from the same tables, so
           the text and the charts always agree.

Every chart references its data by relative URL (data/*.json) instead of
embedding it, so each Vega-Lite spec stays small and several charts can share
one data file. All charts share one visual theme (see `themed`).

Charts
------
fig_paradox  supporting line chart: U.S. obesity vs inactivity over time
vis1_map     Vis 1  choropleth + year slider + measure toggle, linked to state trend lines
vis2_scatter Vis 2  behavior vs obesity scatter, behavior dropdown, region legend highlight, live trend line
vis3_demo    Vis 3  demographic gaps (dot + 95% CI), dimension radio + place dropdown, two aligned panels
vis4_card    Vis 4  heat map of every state x year, click a row -> state "report card" vs U.S.
"""
from __future__ import annotations

import altair as alt
import pandas as pd

from . import config as C

# Data files, referenced by relative URL (resolved by the browser when the chart is displayed)
SY = alt.UrlData("data/state_year.json", format=alt.DataFormat(type="json"))
US = alt.UrlData("data/us_year.json", format=alt.DataFormat(type="json"))
SC = alt.UrlData("data/behavior_scatter.json", format=alt.DataFormat(type="json"))
DEMO = alt.UrlData("data/demographics.json", format=alt.DataFormat(type="json"))
CARD = alt.UrlData("data/report_card.json", format=alt.DataFormat(type="json"))
TOPO = alt.topo_feature("data/us-10m.json", "states")

W = 760  # main plot width in pixels, shared by all charts so they line up on the page


# ---------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------
def themed(chart):
    """One cohesive look for every figure (fonts, inks, recessive grid).

    autosize resize=True lets the chart re-measure itself after an interaction,
    e.g. when a filter changes the number of rows or the length of axis labels.
    """
    chart = chart.properties(autosize=alt.AutoSizeParams(type="pad", resize=True))
    return (
        chart.configure(font=C.FONT, background=C.BG,
                        padding={"left": 4, "right": 28, "top": 6, "bottom": 4})
        .configure_view(stroke=None)
        .configure_axis(labelColor=C.INK_2, titleColor=C.INK_2, labelFontSize=11,
                        titleFontSize=11, titleFontWeight=500, gridColor=C.GRID,
                        domainColor="#c9c1b5", tickColor="#c9c1b5", labelPadding=4)
        .configure_legend(labelColor=C.INK_2, titleColor=C.INK_2, labelFontSize=11,
                          titleFontSize=11, titleFontWeight=600)
        .configure_title(font=C.FONT, fontSize=13, fontWeight=600, color=C.INK,
                         subtitleColor=C.INK_2, subtitleFontSize=11, anchor="start")
        .configure_text(font=C.FONT)
    )


def prev_color(field: str = "value", legend: bool = True) -> alt.Color:
    """Binned sequential scale shared by the map, heat map and hero strip."""
    leg = alt.Legend(title="Share of adults (%)", orient="bottom", direction="horizontal",
                     symbolType="square", symbolSize=180, format=".0f",
                     labelFontSize=11, titleFontSize=11) if legend else None
    return alt.Color(f"{field}:Q",
                     scale=alt.Scale(type="threshold", domain=C.PREV_BINS, range=C.PREV_COLORS),
                     legend=leg)


def pct(field: str, title: str) -> alt.Tooltip:
    return alt.Tooltip(f"{field}:Q", title=title, format=".1f")


STATE_TIP = [
    alt.Tooltip("state:N", title="State"),
    alt.Tooltip("year:Q", title="Year", format="d"),
    pct("value", "Estimate (%)"),
    pct("lcl", "95% CI low"),
    pct("hcl", "95% CI high"),
    alt.Tooltip("n:Q", title="Survey respondents", format=","),
]


# ---------------------------------------------------------------------------
# Supporting figure: the national paradox
# ---------------------------------------------------------------------------
def fig_paradox(y0: int, y1: int):
    base = alt.Chart(US).transform_calculate(
        short=f"datum.measure == '{C.MEASURE_OB}' ? 'Obesity' : 'No leisure-time activity'")
    color = alt.Color("measure:N", scale=alt.Scale(domain=[C.MEASURE_OB, C.MEASURE_PA],
                                                   range=[C.OB_COLOR, C.PA_COLOR]),
                      legend=alt.Legend(orient="top", title=None, symbolType="stroke",
                                        symbolStrokeWidth=3, labelFontSize=12))
    X = alt.X("year:Q", title=None, scale=alt.Scale(domain=[y0, y1]),
              axis=alt.Axis(format="d", values=list(range(y0, y1 + 1, 2)), grid=False))
    Y = alt.Y("value:Q", title="% of U.S. adults", scale=alt.Scale(domain=[15, 40]),
              axis=alt.Axis(values=[15, 20, 25, 30, 35, 40]))

    nearest = alt.selection_point(name="nearest0", nearest=True, on="mouseover", fields=["year"],
                                  empty=False, clear="mouseout")
    band = base.mark_area(opacity=0.18).encode(
        X, alt.Y("lcl:Q", title="% of U.S. adults", scale=alt.Scale(domain=[15, 40])), alt.Y2("hcl:Q"), color)
    lines = base.mark_line(strokeWidth=2.5).encode(X, Y, color)
    dots = base.mark_circle(size=36, opacity=1).encode(X, Y, color)
    hit = base.mark_point(size=500, opacity=0).encode(X, Y).add_params(nearest)
    rule = base.mark_rule(color=C.INK_3, strokeDash=[2, 3]).encode(X).transform_filter(nearest)
    ring = base.mark_circle(size=110, stroke=C.BG, strokeWidth=2).encode(X, Y, color).transform_filter(nearest)
    vals = base.mark_text(align="left", dx=9, dy=-9, fontSize=12, fontWeight=700, color=C.INK).encode(
        X, Y, text=alt.Text("value:Q", format=".1f")).transform_filter(nearest)
    yr = base.mark_text(align="center", dy=-6, fontSize=11, color=C.INK_2).encode(
        X, y=alt.value(0), text=alt.Text("year:Q", format="d")).transform_filter(nearest)
    ends = base.transform_filter(f"datum.year == {y1}").mark_text(
        align="left", dx=10, fontSize=12, fontWeight=600, color=C.INK_2).encode(X, Y, text="short:N")
    odd_years = alt.Chart(pd.DataFrame({"x": [0]})).mark_text(
        align="left", baseline="top", fontSize=11, fontStyle="italic", color=C.INK_2, lineBreak="\n").encode(
        x=alt.value(8), y=alt.value(198),
        text=alt.value("Inactivity runs higher in odd years, when the\nsurvey asks more physical-activity questions"))
    chart = alt.layer(band, lines, dots, hit, rule, ring, vals, yr, ends, odd_years).properties(
        width=W - 60, height=260)
    return themed(chart)


# ---------------------------------------------------------------------------
# Vis 1: the map that kept getting darker
# ---------------------------------------------------------------------------
def vis1_map(y0: int, y1: int):
    year = alt.param(name="yr", value=y1,
                     bind=alt.binding_range(min=y0, max=y1, step=1, name="Year "))
    measure = alt.param(name="measure", value=C.MEASURE_OB,
                        bind=alt.binding_radio(options=[C.MEASURE_OB, C.MEASURE_PA],
                                               labels=["Obesity", "No leisure-time physical activity"],
                                               name="Measure "))
    pick = alt.selection_point(name="pick", fields=["abbr"], value=[{"abbr": C.DEFAULT_STATE}],
                               on="click", clear=False, toggle=False, empty=False)
    hover = alt.selection_point(name="hover1", fields=["abbr"], on="mouseover",
                                clear="mouseout", empty=False)
    now = "datum.year == yr && datum.measure == measure"

    # --- headline banner (updates with slider + toggle) ---
    us_txt = alt.Chart(US).transform_filter(now).transform_calculate(
        lbl=f'datum.year + "  ·  {C.US_LABEL} " + format(datum.value, ".1f") + "%"'
    ).mark_text(align="left", baseline="middle", fontSize=22, fontWeight=700, color=C.INK).encode(
        x=alt.value(0), y=alt.value(16), text="lbl:N")
    count = alt.Chart(SY).transform_filter(now).transform_calculate(
        hi="datum.value >= 35 ? 1 : 0"
    ).transform_aggregate(n35="sum(hi)", n="count()").transform_calculate(
        lbl='datum.n35 + " of " + datum.n + " reporting states (incl. DC) at or above 35%"'
    ).mark_text(align="left", baseline="middle", fontSize=13, color=C.INK_2).encode(
        x=alt.value(0), y=alt.value(42), text="lbl:N")
    banner = alt.layer(us_txt, count).properties(width=W, height=54)

    # --- choropleth ---
    background = alt.Chart(TOPO).mark_geoshape(fill=C.NODATA, stroke=C.BG, strokeWidth=0.8).project("albersUsa")
    states = alt.Chart(SY).transform_filter(now).transform_lookup(
        lookup="id", from_=alt.LookupData(data=TOPO, key="id"), as_="geo"
    ).mark_geoshape(strokeWidth=0.8, cursor="pointer").encode(
        shape="geo:G",
        color=prev_color(),
        stroke=alt.when(hover).then(alt.value(C.INK_2)).otherwise(alt.value(C.BG)),
        tooltip=STATE_TIP,
    ).add_params(pick, hover).project("albersUsa")
    outline = alt.Chart(SY).transform_filter(now).transform_filter(pick).transform_lookup(
        lookup="id", from_=alt.LookupData(data=TOPO, key="id"), as_="geo"
    ).mark_geoshape(filled=False, stroke=C.INK, strokeWidth=2.4).encode(shape="geo:G").project("albersUsa")
    the_map = alt.layer(background, states, outline).properties(width=W, height=450)

    # --- linked trend lines ---
    X = alt.X("year:Q", title=None, scale=alt.Scale(domain=[y0, y1]),
              axis=alt.Axis(format="d", values=list(range(y0, y1 + 1, 2)), grid=False))
    Y = alt.Y("value:Q", title="% of adults", scale=alt.Scale(domain=[10, 45]),
              axis=alt.Axis(values=[10, 20, 30, 40]))
    m_only = "datum.measure == measure"
    others = alt.Chart(SY).transform_filter(m_only).mark_line(
        strokeWidth=0.9, color=C.CONTEXT, opacity=0.9).encode(X, Y, detail="abbr:N")
    # (gray lines are context only: no hover, so the pointer never lands on another state)
    rule = alt.Chart(US).transform_filter(now).mark_rule(color=C.INK_3, strokeDash=[3, 3]).encode(X)
    # U.S. line with a dot for every year, styled like the selected state's line
    us = alt.Chart(US).transform_filter(m_only).transform_calculate(state=f"'{C.US_TIP}'")
    us_line = us.mark_line(strokeWidth=2.6, color=C.INK,
                           point=alt.OverlayMarkDef(size=26, color=C.INK, filled=True)).encode(X, Y)
    sel = alt.Chart(SY).transform_filter(m_only).transform_filter(pick)
    sel_line = sel.mark_line(strokeWidth=2.6, color=C.ACCENT,
                             point=alt.OverlayMarkDef(size=26, color=C.ACCENT, filled=True)).encode(X, Y)
    # Only the black (U.S.) and blue (selected state) lines show values on hover.
    # Invisible, larger circles on their yearly points make them easy to hit.
    line_tip = [alt.Tooltip("state:N", title="Place")] + STATE_TIP[1:]
    us_hit = us.mark_circle(size=220, opacity=0).encode(X, Y, tooltip=line_tip)
    sel_hit = sel.mark_circle(size=220, opacity=0).encode(X, Y, tooltip=line_tip)
    sel_lbl = sel.transform_joinaggregate(maxyr="max(year)").transform_filter(
        "datum.year == datum.maxyr").mark_text(align="left", dx=7, dy=0, fontSize=11, fontWeight=700,
                                               color=C.ACCENT).encode(X, Y, text="state:N")
    # (The 35% reference line was removed: it looked like one more gray state line.
    #  The 35% level is still shown by the map's color bins and the banner count.)
    lines = alt.layer(rule, others, us_line, sel_line, us_hit, sel_hit, sel_lbl).properties(
        width=W, height=220,
        title=alt.TitleParams(f"Every state, {y0}–{y1}",
                              subtitle=f"Black = {C.US_LABEL} (CDC national estimate, not a state average)"
                                       "  ·  blue = selected state  ·  gray = other states"))

    chart = alt.vconcat(banner, the_map, lines, spacing=10).add_params(year, measure)
    return themed(chart)


# ---------------------------------------------------------------------------
# Vis 2: where people move less (and eat fewer vegetables)
# ---------------------------------------------------------------------------
def vis2_scatter(behaviors: list[str], default: str):
    behavior = alt.param(name="behavior", value=default,
                         bind=alt.binding_select(options=behaviors, name="Compare obesity with "))
    region = alt.selection_point(name="region", fields=["region"], bind="legend")
    base = alt.Chart(SC).transform_filter("datum.behavior == behavior")

    X = alt.X("behavior_value:Q", title="Adults reporting the selected behavior (%)",
              scale=alt.Scale(zero=False, nice=True))
    Y = alt.Y("obesity:Q", title="Adults with obesity (%)", scale=alt.Scale(zero=False, nice=True))
    legend = alt.Legend(title="Census region",
                        orient="top", symbolSize=110, labelFontSize=12)
    faded = alt.when(region).then(alt.value(0.95)).otherwise(alt.value(0.12))
    tip = [alt.Tooltip("state:N", title="State"), alt.Tooltip("region:N", title="Region"),
           pct("behavior_value", "Selected behavior (%)"), pct("obesity", "Obesity (%)"),
           alt.Tooltip("year:Q", title="Survey year", format="d")]

    trend = base.transform_regression("behavior_value", "obesity").mark_line(
        color=C.INK, strokeDash=[6, 4], strokeWidth=1.6, opacity=0.8).encode(X, Y)
    pts = base.mark_point(filled=True, size=100, stroke=C.BG, strokeWidth=0.8).encode(
        X, Y,
        color=alt.Color("region:N", scale=alt.Scale(domain=C.REGIONS, range=C.REGION_COLORS), legend=legend),
        shape=alt.Shape("region:N", scale=alt.Scale(domain=C.REGIONS, range=C.REGION_SHAPES), legend=legend),
        opacity=faded, tooltip=tip,
    ).add_params(region)
    labels = base.mark_text(align="left", dx=7, dy=-1, fontSize=10, color=C.INK_2).encode(
        X, Y, text="abbr:N", opacity=alt.when(region).then(alt.value(1)).otherwise(alt.value(0.15)))
    # annotation (shown for the inactivity view, where "above the line" is the top-left area)
    inactive = C.QUESTIONS[C.Q_INACTIVE]["short"]
    above = base.transform_filter(f"datum.behavior == '{inactive}'").transform_aggregate(n="count()").mark_text(
        align="left", baseline="top", fontSize=12, fontStyle="italic", color=C.INK_2, lineBreak="\n").encode(
        x=alt.value(8), y=alt.value(6),
        text=alt.value("States above the dashed line have more obesity\nthan their inactivity alone would predict"))
    scatter = alt.layer(trend, pts, labels, above).properties(width=W, height=440)

    # header: which behavior/year, plus live correlation from the regression
    head = base.transform_aggregate(yr="max(year)", n="count()", groupby=["behavior"]).transform_calculate(
        lbl='datum.behavior + "  vs.  obesity"',
        sub='"Survey year " + datum.yr + "  ·  " + datum.n + " states incl. DC  ·  one mark = one state"'
    )
    h1 = head.mark_text(align="left", fontSize=18, fontWeight=700, color=C.INK).encode(
        x=alt.value(0), y=alt.value(12), text="lbl:N")
    h2 = head.mark_text(align="left", fontSize=12, color=C.INK_2).encode(
        x=alt.value(0), y=alt.value(34), text="sub:N")
    r = base.transform_regression("behavior_value", "obesity", params=True).transform_calculate(
        r="(datum.coef[1] >= 0 ? 1 : -1) * sqrt(datum.rSquared)",
    ).transform_calculate(
        lbl='"Correlation r = " + format(datum.r, ".2f") + "   (R² = " + format(datum.rSquared, ".2f") + ")"'
    ).mark_text(align="left", fontSize=12, fontWeight=700, color=C.INK).encode(
        x=alt.value(0), y=alt.value(56), text="lbl:N")
    header = alt.layer(h1, h2, r).properties(width=W, height=66)

    chart = alt.vconcat(header, scatter, spacing=4).add_params(behavior)
    return themed(chart)


# ---------------------------------------------------------------------------
# Vis 3: the gap inside every state
# ---------------------------------------------------------------------------
def _demo_panel(measure: str, title: str, color: str, show_axis: bool, title_color: str | None = None):
    base = alt.Chart(DEMO).transform_filter(f"datum.measure == '{measure}' && datum.dim == dim")
    sel = base.transform_filter("datum.state == place")
    ref = base.transform_filter(f"datum.abbr == '{C.US}' && place != '{C.US_NAME}'")

    Y = alt.Y("group:N", sort=alt.EncodingSortField(field="order", op="min", order="ascending"), title=None,
              # fixed label column (minExtent = maxExtent) so the panel never shifts or clips
              # when the dimension changes from short labels (Sex) to long ones (Race/Ethnicity)
              axis=alt.Axis(labelLimit=230, labelFontSize=12, labelColor=C.INK, ticks=False, domain=False,
                            minExtent=235, maxExtent=235)
              if show_axis else None)
    scale = alt.Scale(domain=[0, 70])
    X = alt.X("value:Q", title="% of adults", scale=scale, axis=alt.Axis(values=[0, 10, 20, 30, 40, 50, 60, 70]))
    tip = [alt.Tooltip("state:N", title="Place"), alt.Tooltip("group:N", title="Group"),
           pct("value", "Estimate (%)"), pct("lcl", "95% CI low"), pct("hcl", "95% CI high"),
           alt.Tooltip("n:Q", title="Respondents", format=","), alt.Tooltip("year:Q", title="Year", format="d")]

    ci = sel.mark_rule(strokeWidth=5, opacity=0.28, color=color, strokeCap="round").encode(
        Y, alt.X("lcl:Q", scale=scale, title="% of adults"), alt.X2("hcl:Q"))
    us_tick = ref.mark_tick(color=C.INK_3, thickness=2.5, size=20).encode(
        Y, X, tooltip=[alt.Tooltip("group:N", title="Group"), pct("value", f"{C.US_LABEL} (%)")])
    dot = sel.mark_circle(size=130, color=color, opacity=1, stroke=C.BG, strokeWidth=1.5).encode(Y, X, tooltip=tip)
    txt = sel.mark_text(dy=-14, fontSize=11, fontWeight=600, color=C.INK_2).encode(
        Y, X, text=alt.Text("value:Q", format=".1f"))
    gap = sel.transform_aggregate(mx="max(value)", mn="min(value)").transform_calculate(
        lbl='"Gap between highest and lowest group: " + format(datum.mx - datum.mn, ".1f") + " points"'
    ).mark_text(align="left", fontSize=11.5, fontStyle="italic", color=C.INK_2).encode(
        x=alt.value(0), y=alt.value(-12), text="lbl:N")
    return alt.layer(ci, us_tick, dot, txt, gap).properties(
        width=300, height=alt.Step(36),
        # frame="group": title starts at the plot's left edge, aligned with the gap note and the dots
        title=alt.TitleParams(title, color=title_color or color, fontSize=15, offset=26, frame="group"))


def vis3_demo(places: list[str]):
    dim = alt.param(name="dim", value="Income",
                    bind=alt.binding_radio(options=C.DIMENSION_ORDER, name="Compare by "))
    place = alt.param(name="place", value=C.US_NAME,
                      bind=alt.binding_select(options=places, name="Place "))
    head = alt.Chart(DEMO).transform_filter("datum.state == place").transform_aggregate(
        yr="max(year)", groupby=["state"]).transform_calculate(
        lbl='datum.state + "  ·  " + datum.yr + " survey"'
    ).mark_text(align="left", fontSize=18, fontWeight=700, color=C.INK).encode(
        x=alt.value(0), y=alt.value(14), text="lbl:N").properties(width=W, height=30)
    panels = alt.hconcat(
        _demo_panel(C.MEASURE_OB, "Adults with obesity", C.OB_COLOR, True, title_color=C.OB_TEXT),
        _demo_panel(C.MEASURE_PA, "No leisure-time physical activity", C.PA_COLOR, False),
        spacing=28,
    ).resolve_scale(y="shared")
    chart = alt.vconcat(head, panels, spacing=8).add_params(dim, place)
    return themed(chart)


# ---------------------------------------------------------------------------
# Vis 4: every state, every year -> your state's report card
# ---------------------------------------------------------------------------
def vis4_card(y0: int, y1: int):
    pick4 = alt.selection_point(name="pick4", fields=["abbr"], value=[{"abbr": C.DEFAULT_STATE}],
                                on="click", clear=False, toggle=False, empty=False)
    step_x, step_y = 22, 12
    heat_w = (y1 - y0 + 1) * step_x

    heat_base = alt.Chart(SY).transform_filter(f"datum.measure == '{C.MEASURE_OB}'")
    Yh = alt.Y("state:N", title=None, sort=alt.EncodingSortField(field="sort_key", op="max", order="descending"),
               axis=alt.Axis(labelFontSize=10, ticks=False, domain=False, labelPadding=6))
    heat = heat_base.mark_rect(stroke=C.BG, strokeWidth=0.6, cursor="pointer").encode(
        x=alt.X("year:O", title=None,
                axis=alt.Axis(orient="top", labelAngle=0, ticks=False, domain=False, labelFontSize=10,
                              labelExpr=f"(datum.value - {y0}) % 2 == 0 ? datum.label : ''")),
        y=Yh,
        color=prev_color(),
        opacity=alt.when(pick4).then(alt.value(1)).otherwise(alt.value(0.5)),
        tooltip=STATE_TIP,
    ).add_params(pick4)
    marker = heat_base.transform_filter(pick4).transform_aggregate(
        sort_key="max(sort_key)", groupby=["state"]).mark_text(
        text="◀", align="left", fontSize=11, color=C.INK).encode(y=Yh, x=alt.value(heat_w + 4))
    heat_layer = alt.layer(heat, marker).properties(
        width=alt.Step(step_x), height=alt.Step(step_y),
        title=alt.TitleParams("Adult obesity by state and year",
                              subtitle="Sorted by each state's latest rate"))

    cb = alt.Chart(CARD).transform_filter(pick4)
    CW = 250
    name = cb.transform_aggregate(groupby=["state"]).mark_text(
        align="left", fontSize=24, fontWeight=700, color=C.INK).encode(
        x=alt.value(0), y=alt.value(16), text="state:N")
    sub = cb.transform_aggregate(groupby=["state"]).mark_text(
        align="left", fontSize=12, color=C.INK_2,
        text=f"compared with the {C.US_LABEL} rate, latest survey year").encode(x=alt.value(0), y=alt.value(42))
    title_block = alt.layer(name, sub).properties(width=CW, height=56)

    Yc = alt.Y("indicator:N", title=None, sort=alt.EncodingSortField(field="order", op="min"),
               axis=alt.Axis(labelFontSize=12, labelColor=C.INK, labelLimit=190, ticks=False, domain=False))
    Xc = alt.X("diff:Q", title="Points vs. U.S.  (← healthier · less healthy →)",
               scale=alt.Scale(domain=[-15, 15], clamp=True),
               axis=alt.Axis(values=[-15, -10, -5, 0, 5, 10, 15]))
    zero = alt.Chart(pd.DataFrame({"zero": [0]})).mark_rule(color=C.INK_2, strokeWidth=1).encode(
        x=alt.X("zero:Q", scale=alt.Scale(domain=[-15, 15])))
    bars = cb.mark_bar(height=18, cornerRadiusEnd=3).encode(
        Yc, Xc,
        color=alt.Color("status:N", scale=alt.Scale(domain=C.STATUS, range=C.STATUS_COLORS),
                        legend=alt.Legend(title="Compared with the U.S.", orient="bottom",
                                          direction="vertical", symbolType="square", labelLimit=360,
                                          labelExpr="datum.label == 'Not clearly different'"
                                                    " ? 'Not clearly different (within the margin of error)'"
                                                    " : datum.label")),
        tooltip=[alt.Tooltip("indicator:N", title="Indicator"), pct("value", "State (%)"),
                 pct("lcl", "95% CI low"), pct("hcl", "95% CI high"), pct("us_value", f"{C.US_LABEL} (%)"),
                 alt.Tooltip("diff:Q", title="Difference (pts)", format="+.1f"),
                 alt.Tooltip("status:N", title="Verdict"), alt.Tooltip("year:Q", title="Year", format="d")],
    )
    vals = cb.mark_text(align="left", fontSize=11, color=C.INK_2).encode(
        Yc, x=alt.value(CW + 10), text="label_text:N")
    card = alt.layer(zero, bars, vals).properties(width=CW, height=alt.Step(40))

    chart = alt.hconcat(heat_layer, alt.vconcat(title_block, card, spacing=6), spacing=56).resolve_scale(
        color="independent")
    return themed(chart)
