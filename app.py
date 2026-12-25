# app.py - WatchMarket Intelligence: Interactive PaaS Analytics Platform
# Run: streamlit run app.py
import io
import re
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
import streamlit as st

st.set_page_config(
    page_title="ChronoPulse | Global Watch Market Intelligence",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Unified PaaS Palette & Styling ----------

COBALT = "#1D4ED8"
AMBER = "#D97706"
TEAL = "#0D9488"
VIOLET = "#6D28D9"
SLATE = "#64748B"
UNITS_BAR = "#93C5FD"
VALUE_BAR = "#1E40AF"

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    .block-container {
        max-width: 1280px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    .top-brand-bar {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        padding-bottom: 0.9rem;
        margin-bottom: 0.9rem;
        border-bottom: 1px solid #E2E8F0;
    }
    .brand-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.02em;
        margin: 0;
    }
    .brand-sub {
        font-size: 0.85rem;
        color: #475569;
        margin: 0.15rem 0 0 0;
    }
    .scope-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
    }
    .scope-pill {
        font-size: 0.74rem;
        font-weight: 600;
        color: #1E3A8A;
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        padding: 0.26rem 0.65rem;
        border-radius: 6px;
        letter-spacing: 0.01em;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid #1D4ED8;
        border-radius: 10px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .kpi-card.amber { border-top-color: #D97706; }
    .kpi-card.teal { border-top-color: #0D9488; }
    .kpi-card.rose { border-top-color: #BE123C; }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.4rem;
    }
    .kpi-row {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 0.5rem;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #0F172A;
        font-variant-numeric: tabular-nums;
        line-height: 1.15;
    }
    .delta-pill {
        font-size: 0.74rem;
        font-weight: 600;
        padding: 0.18rem 0.5rem;
        border-radius: 999px;
        font-variant-numeric: tabular-nums;
    }
    .delta-up { color: #065F46; background: #ECFDF5; border: 1px solid #A7F3D0; }
    .delta-down { color: #9F1239; background: #FFF1F2; border: 1px solid #FECDD3; }
    .kpi-foot {
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 0.45rem;
        font-variant-numeric: tabular-nums;
    }
    .section-head {
        margin-top: 1.4rem;
        margin-bottom: 0.25rem;
    }
    .section-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #1D4ED8;
    }
    .section-title {
        font-size: 1.22rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0.1rem 0 0.25rem 0;
        letter-spacing: -0.015em;
    }
    .console-box {
        font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.8rem;
        line-height: 1.5;
        padding: 0.9rem 1.05rem;
        border-radius: 8px;
        border: 1px solid #CBD5E1;
        background: #F1F5F9;
        color: #0F172A;
        white-space: pre-wrap;
        overflow-x: auto;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Cached Data Loaders ----------

@st.cache_data
def load_csv(path: str) -> pd.DataFrame:
    """Load CSV artifact via pandas.read_csv()."""
    return pd.read_csv(path)


@st.cache_data
def load_text(path: str) -> str:
    """Load UTF-8 source or report file."""
    return Path(path).read_text(encoding="utf-8")


watches = load_csv("watches.csv")
market = load_csv("summary_market.csv").set_index("segment")
tiers = load_csv("summary_price_tiers.csv").set_index("segment")
whatif = load_csv("whatif.csv")
r_stats = load_csv("r_stats_summary.csv")
r_wide = load_csv("r_wide_series.csv")
r_corr_matrix = load_csv("r_correlation_matrix.csv").set_index("variable")
r_corr_analysis = load_csv("r_correlation_analysis.csv")


# ---------- Shared Helpers ----------

def pick(df: pd.DataFrame, dataset: str, segment: str) -> pd.DataFrame:
    """Return sorted rows for one dataset/segment pair."""
    return df[(df.dataset == dataset) & (df.segment == segment)].sort_values("year")


def section_header(eyebrow: str, title: str, subtitle: str = ""):
    """Render a crisp PaaS section heading."""
    st.markdown(
        f"""
        <div class="section-head">
            <div class="section-eyebrow">{eyebrow}</div>
            <div class="section-title">{title}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if subtitle:
        st.caption(subtitle)


def kpi_card(col, label: str, value_str: str, delta_str: str, positive: bool, foot: str, accent: str = ""):
    """Render a styled KPI card with directional pill."""
    pill_cls = "delta-up" if positive else "delta-down"
    col.markdown(
        f"""
        <div class="kpi-card {accent}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-row">
                <span class="kpi-value">{value_str}</span>
                <span class="delta-pill {pill_cls}">{delta_str}</span>
            </div>
            <div class="kpi-foot">{foot}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, unit: str = "") -> go.Figure:
    """Apply consistent PaaS styling to Plotly charts."""
    fig.update_layout(
        height=410,
        margin=dict(l=8, r=8, t=24, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#0F172A", size=12),
        hovermode="x unified",
        legend=dict(orientation="h", y=-0.16, yanchor="top", x=0),
        bargap=0.42,
        bargroupgap=0.08,
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0", tickfont=dict(color="#475569"))
    fig.update_yaxes(
        ticksuffix=unit,
        rangemode="tozero",
        gridcolor="#E2E8F0",
        gridwidth=1,
        zerolinecolor="#CBD5E1",
        tickfont=dict(color="#475569"),
    )
    return fig


def render_matplotlib_with_download(fig: plt.Figure, filename: str, label: str = "Export High-Res PNG"):
    """Display Matplotlib/Seaborn figure cleanly with PNG download."""
    st.pyplot(fig, use_container_width=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=220, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    st.download_button(label, data=buf.getvalue(), file_name=filename, mime="image/png")


def build_wide_df(df: pd.DataFrame) -> pd.DataFrame:
    """Align key watch series by year (2010-2025) for correlation and scatter analysis."""
    years = list(range(2010, 2026))
    series_map = {
        "World_Quartz_Units": ("world_trade", "quartz", "units_million"),
        "World_Digital_Units": ("world_trade", "digital display", "units_million"),
        "World_Mech_Units": ("world_trade", "mechanical", "units_million"),
        "World_Mech_Value": ("world_trade", "mechanical", "value_million"),
        "Swiss_Quartz_Units": ("swiss_trade", "electronic", "units_million"),
        "Swiss_Mech_Units": ("swiss_trade", "mechanical", "units_million"),
        "Swiss_Under200_Units": ("swiss_price", "under 200 CHF", "units_million"),
        "Swiss_Over3000_Units": ("swiss_price", "over 3000 CHF", "units_million"),
        "Smartwatch_IDC_Units": ("smartwatch", "IDC", "units_million"),
    }
    data = {"year": years}
    for col_name, (ds, seg, metric) in series_map.items():
        sub = df[(df["dataset"] == ds) & (df["segment"] == seg)].set_index("year")
        data[col_name] = [sub[metric].get(y, float("nan")) for y in years]
    return pd.DataFrame(data)


# ---------- Executive Charts ----------

def substitution_chart(df_source: pd.DataFrame, column: str, year_range: tuple[int, int], selected_segments: list[str]) -> go.Figure:
    """Time-series chart of global traditional exports vs smartwatch shipments."""
    fig = go.Figure()
    catalog = [
        ("Quartz", "world_trade", "quartz", COBALT),
        ("Mechanical", "world_trade", "mechanical", AMBER),
        ("Digital", "world_trade", "digital display", TEAL),
    ]
    if column == "units_million":
        catalog += [
            ("Smartwatch (Strategy Analytics)", "smartwatch", "Strategy Analytics", VIOLET),
            ("Smartwatch (IDC)", "smartwatch", "IDC", VIOLET),
        ]
        if year_range[0] <= 2015 and year_range[1] >= 2020:
            fig.add_vrect(
                x0=2014.5, x1=2020.5, fillcolor=SLATE, opacity=0.08, line_width=0,
                annotation_text="China reporting gap", annotation_position="top",
            )
    for name, dataset, segment, colour in catalog:
        if not any(s in name for s in selected_segments):
            continue
        rows = pick(df_source, dataset, segment)
        rows = rows[rows["year"].between(year_range[0], year_range[1])]
        numbers = rows[column] if column == "units_million" else rows[column] / 1000.0
        fig.add_scatter(
            x=rows.year, y=numbers, name=name, mode="lines+markers",
            line=dict(color=colour, width=2.4, dash="dot" if "Strategy" in name else "solid"),
            marker=dict(size=7), hovertemplate="%{y:,.1f}",
        )
    return style_plotly(fig)


def change_chart(table: pd.DataFrame, labels: dict[str, str]) -> go.Figure:
    """Grouped bar chart of percentage change in units vs value."""
    fig = go.Figure()
    for name, column, colour in [("Volume (Units)", "units_change_pct", UNITS_BAR), ("Export Value", "value_change_pct", VALUE_BAR)]:
        numbers = table.loc[list(labels), column]
        fig.add_bar(
            x=list(labels.values()), y=numbers, name=name, marker_color=colour,
            text=[f"{n:+.0f}%" for n in numbers], textposition="outside", cliponaxis=False,
            hovertemplate="%{text}",
        )
    return style_plotly(fig, "%")


def whatif_chart(focus_year: int = 2019) -> go.Figure:
    """Swiss quartz actual exports vs pre-2015 counterfactual trend band."""
    quartz = pick(watches, "swiss_trade", "electronic")
    actual_focus = float(whatif.set_index("year").actual[focus_year])
    fig = go.Figure()
    fig.add_scatter(
        x=whatif.year, y=whatif.trend_high, name="Upper Pre-2015 Trend", mode="lines",
        line_width=0, showlegend=False, hovertemplate="%{y:.1f}M",
    )
    fig.add_scatter(
        x=whatif.year, y=whatif.trend_low, name="Lower Pre-2015 Trend", mode="lines",
        line_width=0, fill="tonexty", fillcolor="rgba(100, 116, 139, 0.22)",
        showlegend=False, hovertemplate="%{y:.1f}M",
    )
    fig.add_scatter(
        x=quartz.year, y=quartz.units_million, name="Actual Swiss Quartz Exports", mode="lines+markers",
        line=dict(color=COBALT, width=2.5), marker=dict(size=5), showlegend=False, hovertemplate="%{y:.1f}M",
    )
    fig.add_vline(
        x=2015, line_dash="dash", line_color=SLATE,
        annotation_text="Smartwatch inflection (2015)", annotation_position="bottom left",
    )
    fig.add_annotation(x=2020.2, y=21.2, text="Projected pre-2015 trend band", showarrow=False, font=dict(color="#475569"))
    fig.add_annotation(
        x=focus_year, y=actual_focus,
        text=f"{focus_year}: {actual_focus:.1f}M" + (" (Pre-COVID)" if focus_year == 2019 else ""),
        ax=72, ay=-20, font=dict(color="#0F172A", size=12),
    )
    return style_plotly(fig)


# ---------- Deterministic Query Engine ----------

TOPICS = [
    (r"smart ?watch(es)?", "smartwatch", None),
    (r"(under|below) 200( chf)?|cheapest", "swiss_price", "under 200 CHF"),
    (r"200 ?(-|to) ?500( chf)?", "swiss_price", "200-500 CHF"),
    (r"500 ?(-|to) ?3000( chf)?", "swiss_price", "500-3000 CHF"),
    (r"(over|above) 3000( chf)?|luxury|most expensive", "swiss_price", "over 3000 CHF"),
    (r"price (tiers?|levels?|brackets?|bands?)", "swiss_price", None),
    (r"quartz|electronic", "world_trade", "quartz"),
    (r"mechanical", "world_trade", "mechanical"),
    (r"digital", "world_trade", "digital display"),
    (r"traditional|non-smart", "world_trade", None),
]
UNIT_WORDS = r"units?|volumes?|how many|number|shipments?|shipped"
VALUE_WORDS = r"values?|worth|money|dollars|usd|francs|chf"
PLAIN_WORDS = set(
    """a an and are at between by change changed compare compared did do does drop dropped exported exports
    export fall fell for from global globally go grew grow growth has have how in is it market me much of on or percent
    percentage price priced rise rose sales show sold swiss switzerland than the their there they to up down vs versus was watch
    watches were what when which with world worldwide year years since million billion""".split()
)


def answer(question: str):
    """Return (sentences, matched_rows) strictly grounded in watches.csv."""
    text = question.lower().replace(",", "").replace("–", "-")
    swiss, left, rows = "swiss" in text or "switzerland" in text, text, []

    for words, dataset, segment in TOPICS:
        pattern = rf"(?<![\w-])({words})(?![\w-])"
        if re.search(pattern, left):
            left = re.sub(pattern, " ", left)
            if swiss and dataset == "world_trade" and segment != "digital display":
                dataset, segment = "swiss_trade", {"quartz": "electronic"}.get(segment, segment)
            elif swiss and dataset in ("smartwatch", "world_trade"):
                return ["Not in the data: there is no Swiss-only figure for that watch type."], None
            match = watches.dataset == dataset
            rows.append(watches[match & (watches.segment == segment)] if segment else watches[match])
    if swiss and not rows:
        rows.append(watches[watches.dataset == "swiss_trade"])

    years = sorted({int(y) for y in re.findall(r"\b(?:19|20)\d\d\b", left)})
    left = re.sub(r"\b(?:19|20)\d\d\b", " ", left)
    wants_units = re.search(rf"\b({UNIT_WORDS})\b", left)
    wants_value = re.search(rf"\b({VALUE_WORDS})\b", left)
    left = re.sub(rf"\b({UNIT_WORDS}|{VALUE_WORDS})\b", " ", left)

    unknown = [w for w in re.findall(r"[^\W_]+", left) if w not in PLAIN_WORDS]
    if unknown:
        return [f"Not in the data: this dataset has nothing on “{' '.join(unknown)}”."], None
    if not rows:
        return ["Not in the data. Try naming a watch type, a Swiss price level or smartwatches."], None

    used = pd.concat(rows).drop_duplicates()
    if years:
        used = used[used.year.between(years[0], years[-1]) if "since" not in text else used.year >= years[0]]
        absent = [str(y) for y in years if y not in set(used.year)]
        if absent:
            return [f"Not in the data: no row for {', '.join(absent)}."], None
        if len(years) > 1 or "since" in text:
            used = used[used.year.isin([years[0], years[-1] if len(years) > 1 else used.year.max()])]

    measures = [
        m for m, wanted in [("units_million", wants_units), ("value_million", wants_value)]
        if wanted or not (wants_units or wants_value)
    ]
    sentences = []
    for (dataset, segment), group in used.groupby(["dataset", "segment"], sort=False):
        name = {
            "world_trade": f"World {segment} watches",
            "smartwatch": f"Smartwatches ({segment})",
            "swiss_price": f"Swiss watches {segment}",
            "swiss_trade": f"Swiss {segment} watches",
        }[dataset]
        for measure in measures:
            if dataset == "smartwatch" and measure == "value_million":
                if wants_value:
                    sentences.append(f"**{name}:** Not in the data (no value figures).")
                continue
            unit = "million units" if measure == "units_million" else f"million {group.currency.iloc[0]}"
            first, last = group.sort_values("year").iloc[[0, -1]].to_dict("records")
            blank = [str(r["year"]) for r in (first, last) if pd.isna(r[measure])]
            if blank:
                sentences.append(f"**{name}:** Not in the data ({unit} blank for {' and '.join(dict.fromkeys(blank))}).")
            elif first["year"] == last["year"]:
                sentences.append(f"**{name}, {first['year']}:** {first[measure]:,.1f} {unit}.")
            else:
                change = (last[measure] / first[measure] - 1) * 100
                sentences.append(
                    f"**{name}:** {first[measure]:,.1f} {unit} in {first['year']} to "
                    f"{last[measure]:,.1f} in {last['year']} (**{change:+.0f}%**)."
                )
    return sentences, used


# ---------- Workspace 1: Market Overview ----------

def view_market_overview():
    section_header(
        "Executive Intelligence",
        "Did smartwatches hurt all traditional watches?",
        "Official global and Swiss export records compared against estimated worldwide smartwatch shipments.",
    )

    c1, c2, c3, c4 = st.columns(4)
    kpi_card(
        c1,
        "World Quartz Volume",
        f"{market.loc['quartz', 'units_to_m']:.1f}M",
        f"{market.loc['quartz', 'units_change_pct']:+.1f}%",
        False,
        f"From {market.loc['quartz', 'units_from_m']:.1f}M (2014 to 2025)",
        "rose",
    )
    kpi_card(
        c2,
        "World Mechanical Value",
        f"${market.loc['mechanical', 'value_to_m']/1000:.1f}B",
        f"{market.loc['mechanical', 'value_change_pct']:+.1f}%",
        True,
        f"From ${market.loc['mechanical', 'value_from_m']/1000:.1f}B (2014 to 2025)",
        "teal",
    )
    kpi_card(
        c3,
        "Swiss Entry (< CHF 200)",
        f"{tiers.loc['under 200 CHF', 'units_to_m']:.2f}M",
        f"{tiers.loc['under 200 CHF', 'units_change_pct']:+.1f}%",
        False,
        f"From {tiers.loc['under 200 CHF', 'units_from_m']:.2f}M (2015 to 2025)",
        "amber",
    )
    kpi_card(
        c4,
        "Swiss Luxury (> CHF 3,000)",
        f"{tiers.loc['over 3000 CHF', 'units_to_m']:.2f}M",
        f"{tiers.loc['over 3000 CHF', 'units_change_pct']:+.1f}%",
        True,
        f"From {tiers.loc['over 3000 CHF', 'units_from_m']:.2f}M (2015 to 2025)",
        "",
    )

    section_header("1. Global Market Trajectory", "Quartz shipments contracted while smartwatches scaled")
    ctrl_a, ctrl_b, ctrl_c, ctrl_d = st.columns([1.3, 1.8, 1.5, 1.4])
    measure_label = ctrl_a.radio("Metric", ["Volume (Millions)", "Value (USD Billions)"], horizontal=True)
    seg_filter = ctrl_b.multiselect(
        "Active Segments",
        ["Quartz", "Mechanical", "Digital", "Smartwatch"],
        default=["Quartz", "Mechanical", "Digital", "Smartwatch"],
    )
    yr_span = ctrl_c.slider("Year Window", 2010, 2025, (2010, 2025))
    gap_mode = ctrl_d.selectbox("Reporting Gaps", ["Keep Authentic Blanks", "Interpolate (Linear)"])

    df_plot = watches.copy()
    if gap_mode == "Interpolate (Linear)":
        df_plot["units_million"] = df_plot.groupby(["dataset", "segment"])["units_million"].transform(
            lambda s: s.interpolate(method="linear")
        )

    col_key = "units_million" if measure_label == "Volume (Millions)" else "value_million"
    st.plotly_chart(substitution_chart(df_plot, col_key, yr_span, seg_filter), use_container_width=True)
    st.caption(
        "Reporting note: Gaps reflect missing China/Hong Kong unit counts in UN Comtrade. "
        "In 2018 the smartwatch series transitions from Strategy Analytics (45M) to IDC's broader wristwear count (75.3M). 2024 IDC is a forecast."
    )

    left_col, right_col = st.columns([1.35, 1.0], gap="large")
    with left_col:
        section_header("2. Price-Tier Bifurcation", "Only the > CHF 3,000 tier expanded (2015 to 2025)")
        st.plotly_chart(
            change_chart(
                tiers,
                {
                    "under 200 CHF": "Under CHF 200",
                    "200-500 CHF": "CHF 200–500",
                    "500-3000 CHF": "CHF 500–3,000",
                    "over 3000 CHF": "Over CHF 3,000",
                },
            ),
            use_container_width=True,
        )
    with right_col:
        section_header("Unit Economics", "Average Export Price (CHF / Watch)")
        unit_econ = pd.DataFrame({
            "Price Tier": ["Under CHF 200", "CHF 200–500", "CHF 500–3,000", "Over CHF 3,000"],
            "2015 (CHF)": (tiers["value_from_m"] / tiers["units_from_m"]).round(0).astype(int).values,
            "2025 (CHF)": (tiers["value_to_m"] / tiers["units_to_m"]).round(0).astype(int).values,
            "Volume Shift": [f"{v:+.1f}%" for v in tiers["units_change_pct"]],
            "Value Shift": [f"{v:+.1f}%" for v in tiers["value_change_pct"]],
        })
        st.dataframe(unit_econ, use_container_width=True, hide_index=True)
        st.info(
            "Mid-low Swiss watches (CHF 200–500) absorbed the steepest contraction (-60.2% units, -61.1% value), "
            "while average export price per luxury watch (> CHF 3,000) rose from CHF 8,523 to CHF 10,444."
        )

    section_header("3. Counterfactual Simulator", "What if smartwatches had never arrived?")
    sim_ctrl, sim_kpi1, sim_kpi2, sim_kpi3 = st.columns([1.6, 1, 1, 1.3])
    focus_year = sim_ctrl.slider("Benchmark Year", min_value=2015, max_value=2025, value=2019)
    yr_row = whatif.set_index("year").loc[focus_year]
    low_pct, high_pct = sorted([-yr_row.gap_small_pct, -yr_row.gap_large_pct])
    shortfall_low = yr_row.trend_low - yr_row.actual
    shortfall_high = yr_row.trend_high - yr_row.actual

    sim_kpi1.metric(f"{focus_year} Actual", f"{yr_row.actual:.2f}M")
    sim_kpi2.metric("Pre-2015 Trend", f"{yr_row.trend_low:.1f}–{yr_row.trend_high:.1f}M")
    sim_kpi3.metric(
        "Estimated Shortfall",
        f"{shortfall_low:.1f}–{shortfall_high:.1f}M",
        f"{low_pct:.0f}% to {high_pct:.0f}% vs trend" if yr_row.gap_small_pct < 0 else "Within trend band",
    )
    st.plotly_chart(whatif_chart(focus_year), use_container_width=True)

    section_header("4. Instant Fact Query", "Ask the dataset with verified row-level audit trail")
    q_cols = st.columns(4)
    presets = [
        "How did quartz change from 2014 to 2025?",
        "Swiss watches under 200 CHF in 2020",
        "Smartwatch shipments in 2022",
        "How many Rolex watches were sold in 2020?",
    ]
    for box, preset in zip(q_cols, presets):
        if box.button(preset, use_container_width=True):
            st.session_state.question = preset

    question = st.text_input("Query", key="question", placeholder="Try: Swiss mechanical value 2015 to 2025")
    if question:
        sentences, used = answer(question)
        for sentence in sentences:
            (st.info if used is not None else st.warning)(sentence)
        if used is not None:
            with st.expander(f"Source Audit Trail ({len(used)} matching rows from watches.csv)", expanded=False):
                st.dataframe(used, hide_index=True, use_container_width=True)


# ---------- Workspace 2: Segment Explorer ----------

def view_segment_explorer():
    section_header(
        "Interactive Segment Intelligence",
        "Compare trajectories, distributions, peaks, and custom watchlists",
        "Slice across any market scope, detect historical extremes, and render custom charts.",
    )

    tab_bench, tab_charts, tab_basket = st.tabs([
        "Peak, Trough & Segment Benchmarks",
        "Custom Distribution & Scatter Studio",
        "Custom Watchlist & Source Coverage",
    ])

    with tab_bench:
        b1, b2 = st.columns(2)
        ds_scope = b1.selectbox(
            "Market Scope",
            ["swiss_price", "world_trade", "swiss_trade", "smartwatch", "swiss_movement"],
        )
        metric_col = b2.selectbox("Metric", ["units_million", "value_million"])

        sub_df = watches[watches["dataset"] == ds_scope].dropna(subset=[metric_col])
        if sub_df.empty:
            st.warning(f"No `{metric_col}` figures are recorded for `{ds_scope}`.")
        else:
            min_idx = sub_df[metric_col].idxmin()
            max_idx = sub_df[metric_col].idxmax()
            min_rec = watches.loc[min_idx, ["year", "segment", metric_col, "currency"]]
            max_rec = watches.loc[max_idx, ["year", "segment", metric_col, "currency"]]

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Peak Observation", f"{max_rec[metric_col]:,.2f} {max_rec['currency']}", f"{max_rec['segment']} ({int(max_rec['year'])})")
            m2.metric("Trough Observation", f"{min_rec[metric_col]:,.2f} {min_rec['currency']}", f"{min_rec['segment']} ({int(min_rec['year'])})")
            m3.metric("Segment Mean", f"{sub_df[metric_col].mean():,.2f}")
            m4.metric("Volatility (Std Dev)", f"{sub_df[metric_col].std():,.2f}")

            summary_tbl = (
                sub_df.groupby(["segment", "currency"], dropna=False)[metric_col]
                .agg(["count", "mean", "median", "std", "min", "max"])
                .round(3)
                .reset_index()
            )
            st.dataframe(summary_tbl, use_container_width=True, hide_index=True)

    with tab_charts:
        c1, c2, c3 = st.columns(3)
        chart_kind = c1.selectbox("Visualization Type", ["Line Trajectory", "Annual Bar Comparison", "Volume vs Value Scatter", "Distribution Histogram"])
        ds_chart = c2.selectbox("Dataset", ["swiss_price", "world_trade", "swiss_trade", "smartwatch"], key="chart_ds")
        metric_chart = c3.selectbox("Metric", ["units_million", "value_million"], key="chart_metric")

        sub_c = watches[watches["dataset"] == ds_chart].dropna(subset=[metric_chart])
        if sub_c.empty:
            st.warning(f"`{ds_chart}` only contains unit shipment counts (`units_million`).")
        else:
            sns.set_theme(style="whitegrid", palette=[COBALT, AMBER, TEAL, VIOLET])
            fig, ax = plt.subplots(figsize=(9.5, 4.4))
            if chart_kind == "Line Trajectory":
                sns.lineplot(data=sub_c, x="year", y=metric_chart, hue="segment", marker="o", linewidth=2.3, ax=ax)
                ax.set_title(f"{ds_chart.replace('_', ' ').title()}: {metric_chart.replace('_', ' ').title()} Over Time")
            elif chart_kind == "Annual Bar Comparison":
                yr_options = sorted(sub_c["year"].unique().tolist())
                sel_yr = st.select_slider("Snapshot Year", options=yr_options, value=yr_options[-1])
                yr_sub = sub_c[sub_c["year"] == sel_yr]
                sns.barplot(data=yr_sub, x="segment", y=metric_chart, hue="segment", legend=False, ax=ax)
                ax.set_title(f"{ds_chart.replace('_', ' ').title()} ({sel_yr}): {metric_chart.replace('_', ' ').title()}")
                ax.tick_params(axis="x", rotation=15)
            elif chart_kind == "Volume vs Value Scatter":
                both = watches[watches["dataset"] == ds_chart].dropna(subset=["units_million", "value_million"])
                if not both.empty:
                    sns.scatterplot(data=both, x="units_million", y="value_million", hue="segment", s=100, alpha=0.88, ax=ax)
                    ax.set_title(f"{ds_chart.replace('_', ' ').title()}: Units vs Export Value")
                else:
                    sns.scatterplot(data=sub_c, x="year", y=metric_chart, hue="segment", s=100, ax=ax)
                    ax.set_title(f"{ds_chart.replace('_', ' ').title()}: Annual Scatter")
            else:
                bins = st.slider("Histogram Bins", 4, 20, 8)
                kde = st.checkbox("Overlay Density Curve (KDE)", value=True)
                sns.histplot(data=sub_c, x=metric_chart, bins=bins, kde=kde, color=COBALT, ax=ax)
                ax.set_title(f"{ds_chart.replace('_', ' ').title()}: Distribution of {metric_chart.replace('_', ' ').title()}")

            ax.set_xlabel(ax.get_xlabel().replace("_", " ").title())
            ax.set_ylabel(metric_chart.replace("_", " ").title())
            sns.despine(ax=ax)
            render_matplotlib_with_download(fig, f"{ds_chart}_{chart_kind.lower().replace(' ', '_')}.png")

    with tab_basket:
        if "watchlist" not in st.session_state:
            st.session_state.watchlist = ["quartz", "mechanical", "over 3000 CHF"]

        w1, w2 = st.columns(2)
        with w1:
            st.markdown("**Custom Comparison Watchlist**")
            add_seg = st.selectbox("Select segment to track", sorted(watches["segment"].unique().tolist()))
            b_add, b_clear = st.columns(2)
            if b_add.button("Add to Watchlist", use_container_width=True):
                if add_seg not in st.session_state.watchlist:
                    st.session_state.watchlist.append(add_seg)
            if b_clear.button("Reset Watchlist", use_container_width=True):
                st.session_state.watchlist = ["quartz", "mechanical", "over 3000 CHF"]

            st.write(f"Tracking **{len(st.session_state.watchlist)}** segments: `{', '.join(st.session_state.watchlist)}`")

            segment_profiles = {
                "quartz": ("World Quartz (HS 9101/9102)", "USD", "Volume contraction (-34.9%)"),
                "mechanical": ("World Mechanical", "USD", "High-value expansion (+45.4%)"),
                "over 3000 CHF": ("Swiss Luxury (> CHF 3,000)", "CHF", "Growth in units (+18.9%) and value (+45.7%)"),
                "under 200 CHF": ("Swiss Entry (< CHF 200)", "CHF", "Sustained contraction (-55.4% units)"),
                "200-500 CHF": ("Swiss Mid-Low (CHF 200-500)", "CHF", "Steepest segment loss (-60.2% units)"),
                "500-3000 CHF": ("Swiss Mid-Tier (CHF 500-3,000)", "CHF", "Moderate decline (-23.5% units)"),
            }
            prof_key = st.selectbox("Segment Profile Lookup", list(segment_profiles.keys()))
            label_p, curr_p, traj_p = segment_profiles[prof_key]
            st.info(f"**{label_p}** | Currency: `{curr_p}` | Trajectory: {traj_p}")

        with w2:
            st.markdown("**Source Year-Coverage Overlap**")
            ds_a = st.selectbox("Primary Dataset", sorted(watches["dataset"].unique().tolist()), index=4)
            ds_b = st.selectbox("Comparison Dataset", sorted(watches["dataset"].unique().tolist()), index=0)
            yrs_a = set(watches.loc[watches["dataset"] == ds_a, "year"])
            yrs_b = set(watches.loc[watches["dataset"] == ds_b, "year"])
            overlap = sorted(yrs_a & yrs_b)
            only_a = sorted(yrs_a - yrs_b)
            st.metric("Overlapping Years", f"{len(overlap)} years", f"{overlap[0]}–{overlap[-1]}" if overlap else "None")
            st.caption(f"Shared years: {overlap}")
            st.caption(f"Exclusive to {ds_a}: {only_a if only_a else 'None'}")

        basket_rows = watches[watches["segment"].isin(st.session_state.watchlist)]
        st.dataframe(
            basket_rows.groupby(["dataset", "segment", "currency"])[["units_million", "value_million"]].mean().round(2).reset_index(),
            use_container_width=True,
            hide_index=True,
        )


# ---------- Workspace 3: Statistical Intelligence ----------

def view_statistical_intelligence():
    section_header(
        "Statistical Intelligence",
        "Cross-segment correlation, hypothesis testing, and R diagnostic outputs",
        "Compare Pearson, Spearman, and Kendall associations alongside R cor.test() confidence intervals.",
    )

    tab_corr, tab_hyp, tab_r_gallery = st.tabs([
        "Correlation Matrix & Heatmap",
        "R Hypothesis Testing (cor.test)",
        "R Publication Figures & Diagnostics",
    ])

    wide_py = build_wide_df(watches)

    with tab_corr:
        engine = st.radio("Computation Engine", ["Interactive Python Engine (Seaborn)", "Pre-computed R Engine (ggplot2)"], horizontal=True)
        if engine == "Interactive Python Engine (Seaborn)":
            numeric_cols = [c for c in wide_py.columns if c != "year"]
            selected_cols = st.multiselect(
                "Series Included in Matrix",
                options=numeric_cols,
                default=[
                    "World_Quartz_Units",
                    "World_Mech_Value",
                    "Swiss_Quartz_Units",
                    "Swiss_Under200_Units",
                    "Swiss_Over3000_Units",
                    "Smartwatch_IDC_Units",
                ],
            )
            p1, p2, p3 = st.columns(3)
            corr_method = p1.selectbox("Correlation Method", ["pearson", "spearman", "kendall"])
            cmap_choice = p2.selectbox("Palette", ["coolwarm", "RdBu_r", "vlag", "YlGnBu"])
            annot_flag = p3.checkbox("Display Coefficients", value=True)

            if len(selected_cols) >= 2:
                corr_mat = wide_py[selected_cols].corr(method=corr_method)
                fig, ax = plt.subplots(figsize=(8.8, 5.2))
                sns.heatmap(
                    corr_mat, annot=annot_flag, fmt=".2f", cmap=cmap_choice,
                    center=0, vmin=-1, vmax=1, linewidths=0.6, ax=ax,
                )
                ax.set_title(f"{corr_method.title()} Correlation Matrix (2010–2025)")
                plt.xticks(rotation=28, ha="right")
                render_matplotlib_with_download(fig, f"correlation_heatmap_{corr_method}.png")

                with st.expander("Numeric Correlation Matrix Table"):
                    st.dataframe(corr_mat.round(4), use_container_width=True)
            else:
                st.warning("Select at least two numeric series to compute correlations.")
        else:
            st.image("fig5_r_correlation_heatmap.png", use_container_width=True)
            with st.expander("R Correlation Matrix (r_correlation_matrix.csv)"):
                st.dataframe(r_corr_matrix, use_container_width=True)

    with tab_hyp:
        pair_label = st.selectbox("Select Tested Pair", r_corr_analysis["pair_label"].tolist())
        row = r_corr_analysis[r_corr_analysis["pair_label"] == pair_label].iloc[0]

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Pearson r", f"{row['pearson_r']:+.4f}")
        k2.metric("p-value", f"{row['p_value']:.4f}")
        k3.metric("t-statistic", f"{row['t_statistic']:.3f}")
        k4.metric("Sample Size (n)", f"{int(row['n_obs'])}")

        summary_msg = f"**Interpretation:** {row['interpretation']} (95% CI: [{row['ci_low']:.3f}, {row['ci_high']:.3f}])."
        (st.success if row["significant_05"] else st.warning)(summary_msg)
        st.caption(
            "Analytical caveat: Pairwise sample sizes vary due to UN Comtrade and IDC reporting gaps. "
            "Short post-2020 recovery windows (n=3–4) can exhibit positive short-term co-movement even when long-run volume (2015–2025) declined."
        )
        st.dataframe(r_corr_analysis, use_container_width=True, hide_index=True)

    with tab_r_gallery:
        fig_tabs = st.tabs(["Substitution", "Value vs Volume", "Price Tiers", "Counterfactual", "Segment Stats", "R Execution Log"])
        for t, img in zip(fig_tabs[:4], ["fig1_substitution", "fig2_value_vs_volume", "fig3_price_tiers", "fig4_what_if"]):
            with t:
                st.image(f"{img}.png", use_container_width=True)
        with fig_tabs[4]:
            st.dataframe(r_stats, use_container_width=True, hide_index=True)
        with fig_tabs[5]:
            r_log = load_text("r_console_report.txt")
            st.markdown(f'<div class="console-box">{r_log}</div>', unsafe_allow_html=True)
            st.download_button("Download R Execution Log", data=r_log, file_name="r_console_report.txt", mime="text/plain")


# ---------- Workspace 4: Data Hygiene & Export ----------

def view_data_hygiene():
    section_header(
        "Data Hygiene & Export Workbench",
        "Inspect schema health, normalize records, handle missing gaps, and export curated datasets",
        "Interactive data quality audit and configurable cleaning pipeline on watches.csv.",
    )

    tab_audit, tab_pipeline = st.tabs(["Schema & Missing-Value Audit", "Configurable Cleaning & Export Pipeline"])

    with tab_audit:
        a1, a2, a3 = st.columns(3)
        ds_slice = a1.selectbox("Filter Dataset", ["All Datasets"] + sorted(watches["dataset"].unique().tolist()))
        preview_n = a2.slider("Preview Row Count", 5, 25, 8)
        dedup_preview = a3.checkbox("Deduplicate Preview", value=True)

        df_sub = watches if ds_slice == "All Datasets" else watches[watches["dataset"] == ds_slice]
        if dedup_preview:
            df_sub = df_sub.drop_duplicates()

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Rows", f"{df_sub.shape[0]}")
        s2.metric("Columns", f"{df_sub.shape[1]}")
        s3.metric("Missing Cells", f"{int(df_sub.isnull().sum().sum())}")
        s4.metric("Duplicate Rows", f"{int(df_sub.duplicated().sum())}")

        view_choice = st.radio("Inspection Mode", ["First Rows", "Last Rows", "Column Health", "Summary Statistics", "Buffer Info"], horizontal=True)
        if view_choice == "First Rows":
            st.dataframe(df_sub.head(preview_n), use_container_width=True, hide_index=True)
        elif view_choice == "Last Rows":
            st.dataframe(df_sub.tail(preview_n), use_container_width=True, hide_index=True)
        elif view_choice == "Column Health":
            health_df = pd.DataFrame({
                "Column": df_sub.columns,
                "Dtype": df_sub.dtypes.astype(str).values,
                "Populated": df_sub.notnull().sum().values,
                "Missing": df_sub.isnull().sum().values,
                "Distinct": [df_sub[c].nunique(dropna=True) for c in df_sub.columns],
            })
            st.dataframe(health_df, use_container_width=True, hide_index=True)
        elif view_choice == "Summary Statistics":
            st.dataframe(df_sub.describe(include="all"), use_container_width=True)
        else:
            buf = io.StringIO()
            df_sub.info(buf=buf)
            st.markdown(f'<div class="console-box">{buf.getvalue()}</div>', unsafe_allow_html=True)

    with tab_pipeline:
        stress_test = st.toggle("Inject synthetic raw anomalies (whitespace, mixed casing, text numbers, negative values, duplicates)", value=False)
        working = watches.copy()
        if stress_test:
            anomalies = pd.DataFrame([
                {
                    "dataset": "  world_trade ",
                    "year": "2025",
                    "segment": "  QUARTZ  ",
                    "units_million": "539.4",
                    "value_million": "12570.1",
                    "currency": " usd ",
                    "status": " official ",
                    "source": "Synthetic whitespace + duplicate",
                    "note": "Test anomaly row",
                },
                {
                    "dataset": "swiss_price",
                    "year": "2025",
                    "segment": "  under 200 chf ",
                    "units_million": "-12.5",
                    "value_million": "unparseable",
                    "currency": "chf",
                    "status": "invalid_entry",
                    "source": "Synthetic corrupted measurement",
                    "note": "Negative unit count + invalid string",
                },
                working.iloc[0].to_dict(),
            ])
            working = pd.concat([anomalies, working], ignore_index=True)
            working["year"] = working["year"].astype(str)
            working["units_million"] = working["units_million"].astype(str)
            working["value_million"] = working["value_million"].astype(str)

        p_left, p_right = st.columns(2)
        with p_left:
            do_strip = st.checkbox("Trim Leading/Trailing Whitespace", value=True)
            case_mode = st.selectbox("Standardize Text Casing", ["Preserve Original", "Title Case", "Lowercase"])
            do_cast = st.checkbox("Enforce Numeric & Integer Types", value=True)
            do_invalid = st.checkbox("Quarantine Negative / Invalid Measurements", value=True)
        with p_right:
            fill_mode = st.selectbox(
                "Missing Value Strategy",
                ["Preserve Authentic NaNs", "Zero Fill (0)", "Segment Median", "Segment Mean", "Forward Fill"],
            )
            do_dedup = st.checkbox("Remove Exact Duplicates", value=True)
            do_reindex = st.checkbox("Reset Contiguous Row Index", value=True)

        cleaned = working.copy()
        if do_strip:
            for col in ["dataset", "segment", "currency", "status", "source", "note"]:
                cleaned[col] = cleaned[col].astype("string").str.strip()
        if case_mode == "Title Case":
            cleaned["segment"] = cleaned["segment"].astype("string").str.title()
            cleaned["status"] = cleaned["status"].astype("string").str.title()
        elif case_mode == "Lowercase":
            cleaned["segment"] = cleaned["segment"].astype("string").str.lower()
            cleaned["status"] = cleaned["status"].astype("string").str.lower()
        if do_cast:
            cleaned["year"] = pd.to_numeric(cleaned["year"], errors="coerce").astype("Int64")
            cleaned["units_million"] = pd.to_numeric(cleaned["units_million"], errors="coerce").astype("float64")
            cleaned["value_million"] = pd.to_numeric(cleaned["value_million"], errors="coerce").astype("float64")

        invalid_count = 0
        if do_invalid and pd.api.types.is_numeric_dtype(cleaned["units_million"]):
            bad = (cleaned["units_million"] < 0) | (cleaned["value_million"] < 0)
            invalid_count = int(bad.sum())
            cleaned = cleaned[~bad]

        if fill_mode != "Preserve Authentic NaNs" and pd.api.types.is_numeric_dtype(cleaned["units_million"]):
            if fill_mode == "Zero Fill (0)":
                cleaned[["units_million", "value_million"]] = cleaned[["units_million", "value_million"]].fillna(0)
            elif fill_mode == "Segment Median":
                for col in ["units_million", "value_million"]:
                    cleaned[col] = cleaned[col].fillna(cleaned.groupby("segment")[col].transform("median")).fillna(0)
            elif fill_mode == "Segment Mean":
                for col in ["units_million", "value_million"]:
                    cleaned[col] = cleaned[col].fillna(cleaned.groupby("segment")[col].transform("mean")).fillna(0)
            elif fill_mode == "Forward Fill":
                cleaned[["units_million", "value_million"]] = cleaned[["units_million", "value_million"]].ffill()

        dup_count = 0
        if do_dedup:
            before = len(cleaned)
            cleaned = cleaned.drop_duplicates()
            dup_count = before - len(cleaned)
        if do_reindex:
            cleaned = cleaned.reset_index(drop=True)

        r1, r2, r3, r4 = st.columns(4)
        r1.metric("Output Rows", f"{len(cleaned)}", f"{len(cleaned) - len(working):+d} vs input")
        r2.metric("Invalid Rows Dropped", invalid_count)
        r3.metric("Duplicates Dropped", dup_count)
        r4.metric("Remaining Numeric NaNs", int(cleaned[["units_million", "value_million"]].isnull().sum().sum()))

        st.dataframe(cleaned.head(15), use_container_width=True)
        st.download_button(
            "Download Curated Dataset (CSV)",
            data=cleaned.to_csv(index=False).encode("utf-8"),
            file_name="watches_curated.csv",
            mime="text/csv",
        )


# ---------- Workspace 5: Methodology & Code ----------

FILES = {
    "app.py": ("python", "Interactive PaaS frontend powered by Streamlit, Plotly, Pandas, Matplotlib, and Seaborn."),
    "analysis.R": ("r", "Statistical modeling script computing summary tables, counterfactual linear trends, cor.test(), and ggplot2 figures."),
    "watches.csv": ("text", "Curated multi-source dataset (173 rows) covering UN Comtrade, FH Swiss Watch Industry, Strategy Analytics, and IDC."),
    "r_console_report.txt": ("text", "Reproducible R console diagnostics including str(), summary(), mean/median/sd, and cor.test() output."),
    "requirements.txt": ("text", "Pinned Python runtime dependencies for cloud deployment."),
}


def view_methodology():
    section_header(
        "Methodology & Source",
        "Data provenance, analytical caveats, and reproducible source code",
        f"Runtime stack: Python + Pandas {pd.__version__}, Plotly, Matplotlib {matplotlib.__version__}, Seaborn {sns.__version__}, and R statistical artifacts.",
    )

    m_col1, m_col2 = st.columns(2)
    with m_col1:
        st.markdown("**Data Provenance**")
        st.markdown(
            "- **UN Comtrade (`world_trade`, `swiss_trade`)**: HS 9101 + 9102 wristwatch exports across 39 consistent reporters (2010–2025) and Switzerland (2000–2025).\n"
            "- **Federation of the Swiss Watch Industry FH (`swiss_price`, `swiss_movement`)**: Official export breakdowns by CHF export-price tier and movement type.\n"
            "- **Strategy Analytics & IDC (`smartwatch`)**: Global smartwatch unit estimates (2014–2018 Strategy Analytics; 2018–2024 IDC)."
        )
    with m_col2:
        st.markdown("**Methodological Caveats**")
        st.markdown(
            "- **Correlation vs. Causation**: Timing aligns with smartwatch displacement of lower-priced quartz watches, but COVID-19, currency shifts, tariffs, and pre-2015 quartz softness also contribute.\n"
            "- **Nominal Values**: USD and CHF export values are not inflation-adjusted.\n"
            "- **Classification Limits**: Hong Kong re-exports introduce some double-counting; HS 9102.12 ('digital') may include some smartwatches."
        )

    st.divider()
    filename = st.selectbox("Inspect Project File", list(FILES))
    lang, desc = FILES[filename]
    st.caption(desc)
    st.code(load_text(filename), language=lang, line_numbers=True)


# ---------- Top PaaS Navigation ----------

st.markdown(
    """
    <div class="top-brand-bar">
        <div>
            <div class="brand-title">ChronoPulse Watch Market Intelligence</div>
            <div class="brand-sub">Global Horology Export Analytics &amp; Smartwatch Impact Workbench (2000–2025)</div>
        </div>
        <div class="scope-pills">
            <span class="scope-pill">39 Global Exporters</span>
            <span class="scope-pill">4 Swiss Price Tiers</span>
            <span class="scope-pill">UN Comtrade + FH + IDC</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

WORKSPACE_OPTIONS = [
    "Market Overview",
    "Segment Explorer",
    "Statistical Intelligence",
    "Data Hygiene & Export",
    "Methodology & Code",
]
if "workspace" not in st.session_state:
    st.session_state.workspace = "Market Overview"

nav_cols = st.columns(len(WORKSPACE_OPTIONS))
for col, option in zip(nav_cols, WORKSPACE_OPTIONS):
    is_active = st.session_state.workspace == option
    if col.button(
        option,
        key=f"nav_{option}",
        type="primary" if is_active else "secondary",
        use_container_width=True,
    ):
        st.session_state.workspace = option
        st.rerun()

active_view = st.session_state.workspace

if active_view == "Market Overview":
    view_market_overview()
elif active_view == "Segment Explorer":
    view_segment_explorer()
elif active_view == "Statistical Intelligence":
    view_statistical_intelligence()
elif active_view == "Data Hygiene & Export":
    view_data_hygiene()
else:
    view_methodology()
