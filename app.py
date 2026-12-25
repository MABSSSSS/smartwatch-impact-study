# app.py - Interactive PaaS Analytics Platform & Python/R Study Workbench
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
    page_title="Smartwatch Impact Studio | Python & R Analytics",
    page_icon="⌚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Theme & Styling ----------

DARK = st.context.theme.type == "dark"
BLUE, ORANGE, GREEN, VIOLET = (
    ("#338ced", "#e76624", "#00a888", "#9887ef")
    if DARK
    else ("#257de0", "#f47230", "#00b894", "#6a4ce2")
)
UNITS, VALUE = ("#9dc8f7", "#2370cd") if DARK else ("#84b9f3", "#1757ac")
GREY = "#9c9c9c" if DARK else "#666666"

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; }
    .paas-hero {
        padding: 1.25rem 1.5rem;
        border-radius: 14px;
        border: 1px solid rgba(128, 128, 128, 0.22);
        background: linear-gradient(135deg, rgba(37, 125, 224, 0.10), rgba(106, 76, 226, 0.06));
        margin-bottom: 1.1rem;
    }
    .paas-badge {
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        background: rgba(37, 125, 224, 0.16);
        color: #257de0;
        margin-right: 0.4rem;
    }
    .console-box {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.82rem;
        line-height: 1.45;
        padding: 0.9rem 1rem;
        border-radius: 10px;
        border: 1px solid rgba(128, 128, 128, 0.25);
        background: rgba(128, 128, 128, 0.08);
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
    """Read a project CSV cleanly with pandas.read_csv()."""
    return pd.read_csv(path)


@st.cache_data
def load_text(path: str) -> str:
    """Read a UTF-8 text or code file."""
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
    """Rows for one line on a chart, sorted in year order."""
    return df[(df.dataset == dataset) & (df.segment == segment)].sort_values("year")


def style_plotly(fig: go.Figure, unit: str = "") -> go.Figure:
    """Consistent executive styling for every Plotly chart."""
    fig.update_layout(
        height=430,
        margin=dict(l=10, r=10, t=28, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", y=-0.14, yanchor="top", x=0),
        bargap=0.45,
        bargroupgap=0.06,
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(ticksuffix=unit, rangemode="tozero")
    return fig


def render_matplotlib_with_download(fig: plt.Figure, filename: str, label: str = "Download Chart PNG"):
    """Display a Matplotlib/Seaborn figure safely and offer a PNG download."""
    st.pyplot(fig, use_container_width=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=220, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    st.download_button(label, data=buf.getvalue(), file_name=filename, mime="image/png")


def build_wide_python_df(df: pd.DataFrame) -> pd.DataFrame:
    """Build a year-aligned numeric DataFrame (2010-2025) for Python correlation & scatter plots."""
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

def substitution_chart(column: str) -> go.Figure:
    """Quartz, mechanical and digital watches, plus smartwatches when showing units."""
    fig = go.Figure()
    lines = [
        ("Quartz", "world_trade", "quartz", BLUE),
        ("Mechanical", "world_trade", "mechanical", ORANGE),
        ("Digital", "world_trade", "digital display", GREEN),
    ]
    if column == "units_million":
        lines += [
            ("Smartwatch (Strategy Analytics)", "smartwatch", "Strategy Analytics", VIOLET),
            ("Smartwatch (IDC, wider count)", "smartwatch", "IDC", VIOLET),
        ]
        fig.add_vrect(
            x0=2014.5, x1=2020.5, fillcolor=GREY, opacity=0.1, line_width=0,
            annotation_text="No reliable quartz count", annotation_position="top",
        )
    for name, dataset, segment, colour in lines:
        rows = pick(watches, dataset, segment)
        numbers = rows[column] if column == "units_million" else rows[column] / 1000
        fig.add_scatter(
            x=rows.year, y=numbers, name=name, mode="lines+markers",
            line=dict(color=colour, width=2.2, dash="dot" if "Strategy" in name else "solid"),
            marker_size=8, hovertemplate="%{y:,.1f}",
        )
    return style_plotly(fig)


def change_chart(table: pd.DataFrame, labels: dict[str, str]) -> go.Figure:
    """Percentage change in units beside percentage change in value."""
    fig = go.Figure()
    for name, column, colour in [("Units", "units_change_pct", UNITS), ("Value", "value_change_pct", VALUE)]:
        numbers = table.loc[list(labels), column]
        fig.add_bar(
            x=list(labels.values()), y=numbers, name=name, marker_color=colour,
            text=[f"{n:+.0f}%" for n in numbers], textposition="outside", cliponaxis=False,
            hovertemplate="%{text}",
        )
    return style_plotly(fig, "%")


def whatif_chart(focus_year: int = 2019) -> go.Figure:
    """Swiss quartz exports against the range of pre-2015 trends."""
    quartz = pick(watches, "swiss_trade", "electronic")
    actual_focus = float(whatif.set_index("year").actual[focus_year])
    fig = go.Figure()
    fig.add_scatter(
        x=whatif.year, y=whatif.trend_high, name="Highest trend", mode="lines",
        line_width=0, showlegend=False, hovertemplate="%{y:.1f}",
    )
    fig.add_scatter(
        x=whatif.year, y=whatif.trend_low, name="Lowest trend", mode="lines",
        line_width=0, fill="tonexty", fillcolor="rgba(150,150,150,0.28)",
        showlegend=False, hovertemplate="%{y:.1f}",
    )
    fig.add_scatter(
        x=quartz.year, y=quartz.units_million, name="Actual exports", mode="lines+markers",
        line=dict(color=BLUE, width=2.5), marker_size=5, showlegend=False, hovertemplate="%{y:.1f}",
    )
    fig.add_vline(
        x=2015, line_dash="dash", line_color=GREY,
        annotation_text="Smartwatches take off, 2015", annotation_position="bottom left",
    )
    fig.add_annotation(x=2020, y=21.0, text="If the old trend had continued", showarrow=False)
    fig.add_annotation(
        x=focus_year, y=actual_focus,
        text=f"{focus_year}: {actual_focus:.1f}M" + (" (pre-COVID)" if focus_year == 2019 else ""),
        ax=75, ay=-18,
    )
    return style_plotly(fig)


# ---------- Deterministic Question Box ----------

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
    """Return (sentences, rows used). No rows means the question is not covered."""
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


# ---------- Page 1: Executive Study Dashboard ----------

def page_dashboard():
    st.markdown(
        """
        <div class="paas-hero">
            <span class="paas-badge">EXECUTIVE STUDY</span>
            <span class="paas-badge">PYTHON + R PIPELINE</span>
            <h1 style="margin:0.35rem 0 0.25rem 0;">Did smartwatches hurt all traditional watches?</h1>
            <p style="margin:0; opacity:0.85; font-size:1.03rem;">
                The fall was mostly in cheaper watches. High-end mechanical and luxury Swiss watches grew strongly.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("Official export records (UN Comtrade & Federation of the Swiss Watch Industry FH) compared with Strategy Analytics & IDC smartwatch shipments.")

    cards = [
        ("World quartz watches", market.units_change_pct["quartz"], "units, 2014 to 2025"),
        ("World mechanical watches", market.value_change_pct["mechanical"], "value, 2014 to 2025"),
        ("Swiss, under CHF 200", tiers.units_change_pct["under 200 CHF"], "units, 2015 to 2025"),
        ("Swiss, over CHF 3,000", tiers.units_change_pct["over 3000 CHF"], "units, 2015 to 2025"),
    ]
    for box, (label, number, note) in zip(st.columns(4), cards):
        with box.container(border=True):
            st.metric(label, f"{number:+.0f}%")
            st.caption(note)

    st.header("1. Quartz shrank while smartwatches grew", divider="gray")
    measure = st.radio("Show", ["Number of watches", "Export value"], horizontal=True)
    if measure == "Number of watches":
        st.caption("Millions of watches per year")
        st.plotly_chart(substitution_chart("units_million"), use_container_width=True)
        st.caption(
            "Gaps are years when China or Hong Kong gave no reliable count; they are not filled in. "
            "In 2018 the smartwatch source changes from a narrow count (45M) to a wider one (75M), so that jump is not growth. "
            "The 2024 smartwatch figure is a forecast."
        )
    else:
        st.caption("Billions of US dollars per year. No comparable smartwatch value is available.")
        st.plotly_chart(substitution_chart("value_million"), use_container_width=True)
    st.caption("Hong Kong re-exports count some watches twice. “Digital” (customs code 9102.12) may include some smartwatches.")

    st.header("2. Only the most expensive Swiss watches grew", divider="gray")
    st.caption("Change in Swiss exports by export price, 2015 to 2025")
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
    st.write("The hardest hit were watches at CHF 200–500 (-60% units, -61% value), not the very cheapest. These are export prices; shop prices are higher.")

    st.header("3. What if smartwatches never arrived?", divider="gray")
    col_ctrl, col_stat = st.columns([2, 3])
    focus_year = col_ctrl.slider("Inspect counterfactual benchmark year", min_value=2015, max_value=2025, value=2019)
    year_row = whatif.set_index("year").loc[focus_year]
    low, high = sorted([-year_row.gap_small_pct, -year_row.gap_large_pct])
    col_stat.info(
        f"In **{focus_year}**, Swiss quartz exports were **{year_row.actual:.2f}M** vs pre-2015 trend "
        f"**{year_row.trend_low:.2f}M–{year_row.trend_high:.2f}M** "
        f"({'below' if year_row.gap_small_pct < 0 else 'vs'} trend: **{low:.1f}% to {high:.1f}%**)."
    )
    st.caption("Swiss quartz exports, millions of watches per year")
    st.plotly_chart(whatif_chart(focus_year), use_container_width=True)
    st.caption(
        "The grey band runs from the lowest to the highest straight-line trend, using start years 2000 to 2010. "
        "It is not a confidence interval. Mechanical watches are left out because their earlier boom would exaggerate the trend."
    )

    st.header("4. Ask the data", divider="gray")
    st.write("Deterministic lookup directly from `watches.csv` with full row lineage. Unrecognized topics return “Not in the data”.")
    examples = [
        "How did quartz change from 2014 to 2025?",
        "Swiss watches under 200 CHF in 2020",
        "Smartwatch shipments in 2022",
        "How many Rolex watches were sold in 2020?",
    ]
    for box, example in zip(st.columns(4), examples):
        if box.button(example, use_container_width=True):
            st.session_state.question = example
    question = st.text_input("Your question", key="question", placeholder="Swiss mechanical value 2015 to 2025")
    if question:
        sentences, used = answer(question)
        for sentence in sentences:
            (st.info if used is not None else st.warning)(sentence)
        if used is not None:
            st.caption(f"Rows used: {len(used)}")
            st.dataframe(used, hide_index=True, use_container_width=True)

    st.header("5. Publication charts and tables made in R", divider="gray")
    tabs = st.tabs(["Substitution", "Value vs volume", "Price levels", "What if", "R Correlation Heatmap", "Summary Tables"])
    img_names = ["fig1_substitution", "fig2_value_vs_volume", "fig3_price_tiers", "fig4_what_if", "fig5_r_correlation_heatmap"]
    for tab, name in zip(tabs[:-1], img_names):
        with tab:
            st.image(f"{name}.png", use_container_width=True)
    with tabs[-1]:
        for title, table in [
            ("World market (summary_market.csv)", market),
            ("Swiss price levels (summary_price_tiers.csv)", tiers),
            ("Counterfactual projection (whatif.csv)", whatif.set_index("year")),
            ("R segment stats (r_stats_summary.csv)", r_stats),
        ]:
            st.markdown(f"**{title}**")
            st.dataframe(table, use_container_width=True)

    st.header("What this does and doesn't prove", divider="gray")
    st.write(
        "The pattern is **consistent with smartwatches displacing cheaper watches**, but it is not proof. "
        "COVID-19, currency changes, US tariffs and the decline in quartz that began before 2015 could explain part of it. "
        "Values are not adjusted for inflation."
    )


# ---------- Page 2: Python Data & Cleaning Lab ----------

def page_python_lab():
    st.markdown(
        """
        <div class="paas-hero">
            <span class="paas-badge">PYTHON LAB</span>
            <span class="paas-badge">PANDAS • CLEANING • DATA STRUCTURES</span>
            <h1 style="margin:0.35rem 0 0.25rem 0;">Interactive Python Data & Cleaning Workbench</h1>
            <p style="margin:0; opacity:0.85;">
                Execute and inspect Pandas operations, interactive data cleaning transformations, and Python data structures live on <code>watches.csv</code>.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_pandas, tab_clean, tab_structs = st.tabs([
        "1. Pandas Explorer & GroupBy",
        "2. Interactive Data Cleaning Pipeline",
        "3. Python Data Structures & Indexing",
    ])

    # ---- Tab 1: Pandas Explorer ----
    with tab_pandas:
        st.subheader("Importing Libraries & Reading CSV (`read_csv()`)")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("pandas", pd.__version__)
        c2.metric("streamlit", st.__version__)
        c3.metric("matplotlib", matplotlib.__version__)
        c4.metric("seaborn", sns.__version__)

        with st.expander("Construct a Custom Summary DataFrame via `pd.DataFrame(...)`", expanded=False):
            selected_ds = st.multiselect(
                "Filter datasets for custom DataFrame creation",
                options=sorted(watches["dataset"].unique().tolist()),
                default=["world_trade", "swiss_price"],
            )
            sub_custom = watches[watches["dataset"].isin(selected_ds)] if selected_ds else watches
            custom_df = pd.DataFrame({
                "Dataset": sub_custom.groupby("dataset")["units_million"].count().index,
                "Rows": sub_custom.groupby("dataset")["year"].count().values,
                "Mean_Units_M": sub_custom.groupby("dataset")["units_million"].mean().round(2).values,
                "Max_Value_M": sub_custom.groupby("dataset")["value_million"].max().round(2).values,
            })
            st.dataframe(custom_df, use_container_width=True, hide_index=True)

        st.subheader("DataFrame Inspection (`head()`, `tail()`, `shape`, `dtypes`, `info()`, `describe()`, `isnull().sum()`, `drop_duplicates()`)")
        col_a, col_b, col_c = st.columns(3)
        dataset_filter = col_a.selectbox("Dataset slice", ["All datasets"] + sorted(watches["dataset"].unique().tolist()))
        n_rows = col_b.slider("Rows for head() / tail()", 3, 25, 6)
        dedup = col_c.checkbox("Apply drop_duplicates()", value=True)

        df_view = watches if dataset_filter == "All datasets" else watches[watches["dataset"] == dataset_filter]
        if dedup:
            df_view = df_view.drop_duplicates()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("shape (rows)", f"{df_view.shape[0]}")
        m2.metric("shape (columns)", f"{df_view.shape[1]}")
        m3.metric("Total Missing Cells", f"{int(df_view.isnull().sum().sum())}")
        m4.metric("Duplicate Rows", f"{int(df_view.duplicated().sum())}")

        view_mode = st.radio(
            "Inspect output",
            ["head(n)", "tail(n)", "dtypes & isnull().sum()", "info()", "describe()"],
            horizontal=True,
        )
        if view_mode == "head(n)":
            st.dataframe(df_view.head(n_rows), use_container_width=True, hide_index=True)
        elif view_mode == "tail(n)":
            st.dataframe(df_view.tail(n_rows), use_container_width=True, hide_index=True)
        elif view_mode == "dtypes & isnull().sum()":
            audit_df = pd.DataFrame({
                "column": df_view.columns,
                "dtype": df_view.dtypes.astype(str).values,
                "non_null": df_view.notnull().sum().values,
                "isnull().sum()": df_view.isnull().sum().values,
                "unique_values": [df_view[c].nunique(dropna=True) for c in df_view.columns],
            })
            st.dataframe(audit_df, use_container_width=True, hide_index=True)
        elif view_mode == "info()":
            buf = io.StringIO()
            df_view.info(buf=buf)
            st.markdown(f'<div class="console-box">{buf.getvalue()}</div>', unsafe_allow_html=True)
        else:
            inc = st.radio("describe() columns", ["Numeric only", "All columns (include='all')"], horizontal=True)
            desc = df_view.describe() if inc == "Numeric only" else df_view.describe(include="all")
            st.dataframe(desc, use_container_width=True)

        st.subheader("Interactive `groupby()` Aggregation Studio")
        g1, g2, g3 = st.columns(3)
        grp_col = g1.multiselect("Group by column(s)", ["dataset", "segment", "currency", "status"], default=["dataset", "segment"])
        target_col = g2.selectbox("Numeric metric", ["units_million", "value_million"])
        agg_funcs = g3.multiselect("Aggregations", ["count", "mean", "median", "std", "min", "max", "sum"], default=["count", "mean", "median", "std"])
        if grp_col and agg_funcs:
            grouped = df_view.groupby(grp_col, dropna=False)[target_col].agg(agg_funcs).round(3).reset_index()
            st.dataframe(grouped, use_container_width=True, hide_index=True)
            st.code(f"df.groupby({grp_col})['{target_col}'].agg({agg_funcs}).reset_index()", language="python")
        else:
            st.warning("Select at least one grouping column and one aggregation function.")

    # ---- Tab 2: Interactive Data Cleaning Pipeline ----
    with tab_clean:
        st.subheader("Step-by-Step Interactive Data Cleaning Pipeline")
        st.write(
            "Because `watches.csv` is already curated, toggle **Simulate realistic raw/dirty rows** to test how "
            "`strip()`, `title()`, `to_numeric()`, `drop_duplicates()`, invalid-value filtering, `fillna()`, and `reset_index()` clean real defects."
        )

        inject_dirty = st.toggle("Simulate realistic raw/dirty rows (extra spaces, mixed case, text numbers, negative invalid values, duplicates)", value=True)
        raw_df = watches.copy()
        if inject_dirty:
            dirty_rows = pd.DataFrame([
                {
                    "dataset": "  world_trade ",
                    "year": "2025",
                    "segment": "  QUARTZ  ",
                    "units_million": "539.4",
                    "value_million": "12570.1",
                    "currency": " usd ",
                    "status": " official ",
                    "source": "Duplicate with messy spaces",
                    "note": "Simulated dirty duplicate",
                },
                {
                    "dataset": "swiss_price",
                    "year": "2025",
                    "segment": "  under 200 chf ",
                    "units_million": "-12.5",
                    "value_million": "bad_value",
                    "currency": "chf",
                    "status": "invalid_test",
                    "source": "Simulated sensor/entry error",
                    "note": "Negative units + non-numeric value",
                },
                raw_df.iloc[0].to_dict(),
            ])
            raw_df = pd.concat([dirty_rows, raw_df], ignore_index=True)
            raw_df["year"] = raw_df["year"].astype(str)
            raw_df["units_million"] = raw_df["units_million"].astype(str)
            raw_df["value_million"] = raw_df["value_million"].astype(str)

        c_left, c_right = st.columns(2)
        with c_left:
            do_strip = st.checkbox("1. Remove Extra Spaces — .str.strip()", value=True)
            text_case = st.selectbox("2. Text Formatting — segment/status case", ["Keep original", "Apply .str.title()", "Apply .str.lower()"], index=1)
            do_numeric = st.checkbox("3. Data Type Conversion — pd.to_numeric(..., errors='coerce') & astype()", value=True)
            do_invalid = st.checkbox("4. Handling Invalid Values — drop negative units/values (< 0)", value=True)
        with c_right:
            fill_strategy = st.selectbox(
                "5. Handling Missing Values — fillna()",
                ["Keep NaN (authentic gaps)", "fillna(0)", "fillna(segment median)", "fillna(segment mean)", "ffill()"],
            )
            do_dedup = st.checkbox("6. Removing Duplicates — drop_duplicates()", value=True)
            do_reset = st.checkbox("7. Reset Index — reset_index(drop=True)", value=True)

        cleaned = raw_df.copy()
        log_steps = ["df = pd.read_csv('watches.csv')"]

        if do_strip:
            for col in ["dataset", "segment", "currency", "status", "source", "note"]:
                cleaned[col] = cleaned[col].astype("string").str.strip()
            log_steps.append("for col in text_cols: df[col] = df[col].str.strip()")

        if text_case == "Apply .str.title()":
            cleaned["segment"] = cleaned["segment"].astype("string").str.title()
            cleaned["status"] = cleaned["status"].astype("string").str.title()
            log_steps.append("df['segment'] = df['segment'].str.title()")
        elif text_case == "Apply .str.lower()":
            cleaned["segment"] = cleaned["segment"].astype("string").str.lower()
            cleaned["status"] = cleaned["status"].astype("string").str.lower()
            log_steps.append("df['segment'] = df['segment'].str.lower()")

        if do_numeric:
            cleaned["year"] = pd.to_numeric(cleaned["year"], errors="coerce").astype("Int64")
            cleaned["units_million"] = pd.to_numeric(cleaned["units_million"], errors="coerce").astype("float64")
            cleaned["value_million"] = pd.to_numeric(cleaned["value_million"], errors="coerce").astype("float64")
            log_steps.append("df['units_million'] = pd.to_numeric(df['units_million'], errors='coerce').astype('float64')")

        invalid_removed = 0
        if do_invalid and pd.api.types.is_numeric_dtype(cleaned["units_million"]):
            bad_mask = (cleaned["units_million"] < 0) | (cleaned["value_million"] < 0)
            invalid_removed = int(bad_mask.sum())
            cleaned = cleaned[~bad_mask]
            log_steps.append("df = df[~((df['units_million'] < 0) | (df['value_million'] < 0))]")

        if fill_strategy != "Keep NaN (authentic gaps)" and pd.api.types.is_numeric_dtype(cleaned["units_million"]):
            if fill_strategy == "fillna(0)":
                cleaned[["units_million", "value_million"]] = cleaned[["units_million", "value_million"]].fillna(0)
                log_steps.append("df[['units_million', 'value_million']] = df[['units_million', 'value_million']].fillna(0)")
            elif fill_strategy == "fillna(segment median)":
                for col in ["units_million", "value_million"]:
                    cleaned[col] = cleaned[col].fillna(cleaned.groupby("segment")[col].transform("median")).fillna(0)
                log_steps.append("df[col] = df[col].fillna(df.groupby('segment')[col].transform('median'))")
            elif fill_strategy == "fillna(segment mean)":
                for col in ["units_million", "value_million"]:
                    cleaned[col] = cleaned[col].fillna(cleaned.groupby("segment")[col].transform("mean")).fillna(0)
                log_steps.append("df[col] = df[col].fillna(df.groupby('segment')[col].transform('mean'))")
            elif fill_strategy == "ffill()":
                cleaned[["units_million", "value_million"]] = cleaned[["units_million", "value_million"]].ffill()
                log_steps.append("df[['units_million', 'value_million']] = df[['units_million', 'value_million']].ffill()")

        dups_removed = 0
        if do_dedup:
            before_n = len(cleaned)
            cleaned = cleaned.drop_duplicates()
            dups_removed = before_n - len(cleaned)
            log_steps.append("df = df.drop_duplicates()")

        if do_reset:
            cleaned = cleaned.reset_index(drop=True)
            log_steps.append("df = df.reset_index(drop=True)")

        b1, b2, b3, b4 = st.columns(4)
        b1.metric("Raw rows -> Cleaned rows", f"{len(raw_df)} -> {len(cleaned)}")
        b2.metric("Invalid rows removed", invalid_removed)
        b3.metric("Duplicates removed", dups_removed)
        b4.metric("Missing numeric cells", int(cleaned[["units_million", "value_million"]].isnull().sum().sum()))

        st.code("\n".join(log_steps), language="python")
        st.dataframe(cleaned.head(15), use_container_width=True)
        st.download_button(
            "Download Cleaned Dataset (CSV)",
            data=cleaned.to_csv(index=False).encode("utf-8"),
            file_name="watches_cleaned.csv",
            mime="text/csv",
        )

    # ---- Tab 3: Python Data Structures & Indexing ----
    with tab_structs:
        st.subheader("Interactive Python Data Structures (`list`, `tuple`, `dict`, `set`, `len()`, `append()`)")

        if "watchlist" not in st.session_state:
            st.session_state.watchlist = ["quartz", "mechanical", "over 3000 CHF"]

        col_ds1, col_ds2 = st.columns(2)
        with col_ds1:
            st.markdown("**1. Lists + `append()` + `len()`**")
            candidate = st.selectbox("Choose a segment to append()", sorted(watches["segment"].unique().tolist()))
            b_add, b_reset = st.columns(2)
            if b_add.button("watchlist.append(segment)", use_container_width=True):
                st.session_state.watchlist.append(candidate)
            if b_reset.button("Reset list", use_container_width=True):
                st.session_state.watchlist = ["quartz", "mechanical", "over 3000 CHF"]
            st.write(f"`watchlist` (`list`, `len={len(st.session_state.watchlist)}`):", st.session_state.watchlist)

            st.markdown("**2. Tuples (Immutable Study Benchmarks)**")
            benchmark_tuple = ("swiss_price", 2015, 2025)
            ds_name, y_start, y_end = benchmark_tuple
            st.write(f"`benchmark_tuple = {benchmark_tuple}` -> unpacked: dataset=`{ds_name}`, range=`{y_start}..{y_end}` (`len={len(benchmark_tuple)}`)")

        with col_ds2:
            st.markdown("**3. Dictionaries (Metadata Lookup)**")
            segment_dict = {
                "quartz": {"label": "World Quartz (HS 9101/9102)", "currency": "USD", "trend": "Declining (-35% units)"},
                "mechanical": {"label": "World Mechanical", "currency": "USD", "trend": "Premiumizing (+45% value)"},
                "over 3000 CHF": {"label": "Swiss Luxury (> CHF 3,000)", "currency": "CHF", "trend": "Expanding (+19% units, +46% value)"},
                "under 200 CHF": {"label": "Swiss Entry (< CHF 200)", "currency": "CHF", "trend": "Contracting (-55% units)"},
            }
            dict_key = st.selectbox("Lookup key in `segment_dict`", list(segment_dict.keys()))
            st.json(segment_dict[dict_key])

            st.markdown("**4. Sets (Year Coverage Comparison)**")
            ds_a = st.selectbox("Set A dataset", sorted(watches["dataset"].unique().tolist()), index=4)
            ds_b = st.selectbox("Set B dataset", sorted(watches["dataset"].unique().tolist()), index=0)
            set_a = set(watches.loc[watches["dataset"] == ds_a, "year"])
            set_b = set(watches.loc[watches["dataset"] == ds_b, "year"])
            st.write(f"`len(set_a)={len(set_a)}`, `len(set_b)={len(set_b)}` | **Intersection (`&`):** {sorted(set_a & set_b)}")
            st.write(f"**Only in {ds_a} (`-`):** {sorted(set_a - set_b)}")

        st.subheader("Label Indexing (`loc[]`), Extremes (`idxmin()`, `idxmax()`), and `print()` Console")
        lx1, lx2 = st.columns(2)
        sel_ds = lx1.selectbox("Dataset for idxmin/idxmax", sorted(watches["dataset"].unique().tolist()), key="idx_ds")
        sel_metric = lx2.selectbox("Metric", ["units_million", "value_million"], key="idx_metric")
        sub_idx = watches[watches["dataset"] == sel_ds].dropna(subset=[sel_metric])

        if sub_idx.empty:
            st.warning(f"No `{sel_metric}` values exist for `{sel_ds}`.")
        else:
            min_i = sub_idx[sel_metric].idxmin()
            max_i = sub_idx[sel_metric].idxmax()
            min_row = watches.loc[min_i, ["year", "segment", sel_metric, "currency"]]
            max_row = watches.loc[max_i, ["year", "segment", sel_metric, "currency"]]

            p1, p2 = st.columns(2)
            p1.metric("Minimum via loc[idxmin()]", f"{min_row[sel_metric]:,.2f} {min_row['currency']}", f"{min_row['segment']} ({int(min_row['year'])})")
            p2.metric("Maximum via loc[idxmax()]", f"{max_row[sel_metric]:,.2f} {max_row['currency']}", f"{max_row['segment']} ({int(max_row['year'])})")

            console_text = (
                f"print('Dataset:', '{sel_ds}', '| Rows:', len(sub_idx)) -> Dataset: {sel_ds} | Rows: {len(sub_idx)}\n"
                f"print('idxmin() -> index', {min_i}, '|', dict(watches.loc[{min_i}, ['year','segment','{sel_metric}']]))\n"
                f"  -> year={int(min_row['year'])}, segment='{min_row['segment']}', {sel_metric}={min_row[sel_metric]}\n"
                f"print('idxmax() -> index', {max_i}, '|', dict(watches.loc[{max_i}, ['year','segment','{sel_metric}']]))\n"
                f"  -> year={int(max_row['year'])}, segment='{max_row['segment']}', {sel_metric}={max_row[sel_metric]}"
            )
            st.markdown(f'<div class="console-box">{console_text}</div>', unsafe_allow_html=True)


# ---------- Page 3: Visual & Correlation Studio (Python + R) ----------

def page_visual_studio():
    st.markdown(
        """
        <div class="paas-hero">
            <span class="paas-badge">MATPLOTLIB • SEABORN • PLOTLY</span>
            <span class="paas-badge">R CORRELATION & HEATMAP</span>
            <h1 style="margin:0.35rem 0 0.25rem 0;">Visual & Statistical Correlation Studio</h1>
            <p style="margin:0; opacity:0.85;">
                Build publication-ready Python (Matplotlib/Seaborn) charts, compute correlation matrices, and explore R's statistical tests and heatmaps.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_charts, tab_py_corr, tab_r_lab = st.tabs([
        "1. Python Charts (Bar, Histogram, Scatter, Line)",
        "2. Python Correlation Matrix & Seaborn Heatmap",
        "3. R Statistical Lab (R 1–11)",
    ])

    wide_py = build_wide_python_df(watches)

    # ---- Tab 1: Matplotlib + Seaborn Charts ----
    with tab_charts:
        st.subheader("Interactive Matplotlib & Seaborn Chart Builder")
        c1, c2, c3 = st.columns(3)
        chart_type = c1.selectbox("Chart Type", ["Line Graph", "Bar Chart", "Scatter Plot", "Histogram"])
        ds_choice = c2.selectbox("Source Dataset", ["swiss_price", "world_trade", "swiss_trade", "smartwatch"])
        metric_choice = c3.selectbox("Metric", ["units_million", "value_million"])

        sub = watches[watches["dataset"] == ds_choice].dropna(subset=[metric_choice])
        sns.set_theme(style="whitegrid" if not DARK else "darkgrid")

        if sub.empty:
            st.warning(f"`{ds_choice}` has no `{metric_choice}` data (smartwatches only track unit shipments).")
        else:
            fig, ax = plt.subplots(figsize=(9.5, 4.6))
            if chart_type == "Line Graph":
                sns.lineplot(data=sub, x="year", y=metric_choice, hue="segment", marker="o", linewidth=2.2, ax=ax)
                ax.set_title(f"{ds_choice}: {metric_choice} over time (Seaborn Line Graph)")
            elif chart_type == "Bar Chart":
                yr_options = sorted(sub["year"].unique().tolist())
                sel_yr = st.select_slider("Select year for Bar Chart", options=yr_options, value=yr_options[-1])
                yr_sub = sub[sub["year"] == sel_yr]
                sns.barplot(data=yr_sub, x="segment", y=metric_choice, hue="segment", legend=False, ax=ax)
                ax.set_title(f"{ds_choice} in {sel_yr}: {metric_choice} (Seaborn Bar Chart)")
                ax.tick_params(axis="x", rotation=18)
            elif chart_type == "Scatter Plot":
                if "value_million" in watches.columns and sub["value_million"].notna().any() and sub["units_million"].notna().any():
                    sns.scatterplot(data=sub, x="units_million", y="value_million", hue="segment", s=95, alpha=0.85, ax=ax)
                    ax.set_title(f"{ds_choice}: Units vs Value Scatter Plot (Seaborn)")
                else:
                    sns.scatterplot(data=sub, x="year", y=metric_choice, hue="segment", s=95, ax=ax)
                    ax.set_title(f"{ds_choice}: Year vs {metric_choice} Scatter Plot (Seaborn)")
            else:
                bins = st.slider("Histogram bins", 4, 20, 8)
                kde = st.checkbox("Overlay KDE density curve", value=True)
                sns.histplot(data=sub, x=metric_choice, bins=bins, kde=kde, color="#257de0", ax=ax)
                ax.set_title(f"{ds_choice}: Distribution of {metric_choice} (Seaborn Histogram)")

            ax.set_xlabel(ax.get_xlabel().replace("_", " ").title())
            ax.set_ylabel(metric_choice.replace("_", " ").title())
            render_matplotlib_with_download(fig, f"{ds_choice}_{chart_type.lower().replace(' ', '_')}.png")

    # ---- Tab 2: Python Correlation & Seaborn Heatmap ----
    with tab_py_corr:
        st.subheader("Python Correlation Matrix (`corr()`) & Seaborn `heatmap()`")
        numeric_cols = [c for c in wide_py.columns if c != "year"]
        col_sel = st.multiselect(
            "Select watch metrics to correlate",
            options=numeric_cols,
            default=["World_Quartz_Units", "World_Mech_Value", "Swiss_Quartz_Units", "Swiss_Under200_Units", "Swiss_Over3000_Units", "Smartwatch_IDC_Units"],
        )
        p1, p2, p3 = st.columns(3)
        corr_method = p1.selectbox("Correlation method", ["pearson", "spearman", "kendall"])
        cmap_choice = p2.selectbox("Seaborn colormap", ["coolwarm", "RdBu_r", "vlag", "YlGnBu"])
        show_annot = p3.checkbox("Annotate correlation values (annot=True)", value=True)

        if len(col_sel) >= 2:
            corr_df = wide_py[col_sel].corr(method=corr_method)
            fig, ax = plt.subplots(figsize=(8.8, 5.4))
            sns.heatmap(
                corr_df, annot=show_annot, fmt=".2f", cmap=cmap_choice,
                center=0, vmin=-1, vmax=1, linewidths=0.6, ax=ax,
            )
            ax.set_title(f"Python {corr_method.title()} Correlation Heatmap (Seaborn)")
            plt.xticks(rotation=28, ha="right")
            render_matplotlib_with_download(fig, "python_seaborn_heatmap.png")

            with st.expander("View raw Python `corr()` matrix"):
                st.dataframe(corr_df.round(4), use_container_width=True)
        else:
            st.warning("Select at least two numeric series to compute a correlation matrix.")

    # ---- Tab 3: R Statistical Lab ----
    with tab_r_lab:
        st.subheader("R Statistical Pipeline (`analysis.R` Live Artifacts)")
        st.write("All R computations (`data.frame()`, `print()`, `str()`, `summary()`, `mean()`, `median()`, `sd()`, `cor()`, `cor.test()`, and `ggplot2` heatmap) are generated reproducibly by `analysis.R`.")

        r_sub1, r_sub2, r_sub3, r_sub4 = st.tabs([
            "Mean, Median & SD",
            "R Correlation Analysis & Interpretation",
            "R Heatmap Visualization",
            "R Console Output (print / str / summary)",
        ])

        with r_sub1:
            ds_r = st.selectbox("Filter R summary stats by dataset", ["All"] + sorted(r_stats["dataset"].unique().tolist()))
            r_view = r_stats if ds_r == "All" else r_stats[r_stats["dataset"] == ds_r]
            st.dataframe(r_view, use_container_width=True, hide_index=True)

            valid_u = r_view.dropna(subset=["mean_units"])
            if not valid_u.empty:
                fig_r = go.Figure()
                fig_r.add_bar(name="Mean Units (M)", x=valid_u["segment"], y=valid_u["mean_units"], marker_color=BLUE)
                fig_r.add_bar(name="Median Units (M)", x=valid_u["segment"], y=valid_u["median_units"], marker_color=GREEN)
                fig_r.add_bar(name="Std Dev Units (M)", x=valid_u["segment"], y=valid_u["sd_units"], marker_color=ORANGE)
                st.plotly_chart(style_plotly(fig_r), use_container_width=True)

        with r_sub2:
            pair_choice = st.selectbox("Inspect R `cor.test()` hypothesis pair", r_corr_analysis["pair_label"].tolist())
            row = r_corr_analysis[r_corr_analysis["pair_label"] == pair_choice].iloc[0]

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Pearson r", f"{row['pearson_r']:+.4f}")
            k2.metric("p-value", f"{row['p_value']:.4f}")
            k3.metric("t-statistic", f"{row['t_statistic']:.3f}")
            k4.metric("Observations (n)", f"{int(row['n_obs'])}")

            msg = f"**R Interpretation:** {row['interpretation']} (95% CI: [{row['ci_low']:.3f}, {row['ci_high']:.3f}])."
            (st.success if row["significant_05"] else st.warning)(msg)
            st.info(
                "**Methodological caution:** Pairwise sample sizes differ because UN Comtrade and IDC have reporting gaps. "
                "For instance, a short post-2020 recovery window (n=3–4) can look positively correlated even when a segment declined strongly since 2014/2015."
            )
            st.markdown("**All R `cor.test()` Results (`r_correlation_analysis.csv`)**")
            st.dataframe(r_corr_analysis, use_container_width=True, hide_index=True)

            st.markdown("**R Correlation Matrix (`r_correlation_matrix.csv`)**")
            st.dataframe(r_corr_matrix, use_container_width=True)

        with r_sub3:
            st.image("fig5_r_correlation_heatmap.png", use_container_width=True)

        with r_sub4:
            r_report = load_text("r_console_report.txt")
            st.code(r_report, language="text")
            st.download_button("Download R Console Report", data=r_report, file_name="r_console_report.txt", mime="text/plain")


# ---------- Page 4: Syllabus Matrix & Code Inspector ----------

SYLLABUS_ITEMS = [
    # R Programming (1-11)
    ("R", "1. DataFrame Creation", "data.frame(r_stats, r_wide, market, tiers, whatif)", "Visual & Correlation Studio -> R Statistical Lab"),
    ("R", "2. Printing DataFrames", "print(head(watches, 6)); print(r_stats)", "Visual & Correlation Studio -> R Console Output"),
    ("R", "3. str()", "str(watches); str(r_wide)", "Visual & Correlation Studio -> R Console Output"),
    ("R", "4. summary()", "summary(watches); summary(r_wide)", "Visual & Correlation Studio -> R Console Output"),
    ("R", "5. Mean", "mean(u, na.rm = TRUE)", "Visual & Correlation Studio -> Mean, Median & SD"),
    ("R", "6. Median", "median(u, na.rm = TRUE)", "Visual & Correlation Studio -> Mean, Median & SD"),
    ("R", "7. Standard Deviation", "sd(u, na.rm = TRUE)", "Visual & Correlation Studio -> Mean, Median & SD"),
    ("R", "8. Correlation Matrix", "cor(numeric_wide, use = 'pairwise.complete.obs')", "Visual & Correlation Studio -> R Correlation Analysis"),
    ("R", "9. Correlation Analysis", "cor.test(x, y, method = 'pearson')", "Visual & Correlation Studio -> R Correlation Analysis"),
    ("R", "10. Heatmap Visualization", "ggplot2::geom_tile() + geom_text() -> fig5_r_correlation_heatmap.png", "Executive Dashboard & R Statistical Lab"),
    ("R", "11. Correlation Interpretation", "interpret_r(r_val, p_val) + methodological caveats", "Visual & Correlation Studio -> R Correlation Analysis"),
    # Python Programming (1-41)
    ("Python", "1. Introduction to Pandas", "Tabular Series & DataFrame analytics on watches.csv", "Python Lab -> Pandas Explorer"),
    ("Python", "2. Importing Libraries", "import pandas, matplotlib, seaborn, plotly, streamlit", "app.py header & Pandas Explorer version strip"),
    ("Python", "3. DataFrame Creation", "pd.DataFrame({...})", "Python Lab -> Custom Summary DataFrame Builder"),
    ("Python", "4. head()", "df_view.head(n_rows)", "Python Lab -> Pandas Explorer"),
    ("Python", "5. tail()", "df_view.tail(n_rows)", "Python Lab -> Pandas Explorer"),
    ("Python", "6. shape", "df_view.shape", "Python Lab -> Pandas Explorer"),
    ("Python", "7. dtypes", "df_view.dtypes", "Python Lab -> Pandas Explorer"),
    ("Python", "8. info()", "df_view.info(buf=io.StringIO())", "Python Lab -> Pandas Explorer"),
    ("Python", "9. describe()", "df_view.describe(include=...)", "Python Lab -> Pandas Explorer"),
    ("Python", "10. isnull().sum()", "df_view.isnull().sum()", "Python Lab -> Pandas Explorer & Cleaning Lab"),
    ("Python", "11. drop_duplicates()", "df_view.drop_duplicates()", "Python Lab -> Pandas Explorer & Cleaning Lab"),
    ("Python", "12. groupby()", "df_view.groupby(cols)[metric].agg(...)", "Python Lab -> GroupBy Aggregation Studio"),
    ("Python", "13. Data Visualization", "Interactive Plotly & Seaborn/Matplotlib studio", "Executive Dashboard & Visual Studio"),
    ("Python", "14. Bar Chart", "sns.barplot() & go.Figure().add_bar()", "Executive Dashboard & Visual Studio"),
    ("Python", "15. Histogram", "sns.histplot(..., kde=True)", "Visual Studio -> Python Charts"),
    ("Python", "16. Scatter Plot", "sns.scatterplot(x='units_million', y='value_million')", "Visual Studio -> Python Charts"),
    ("Python", "17. Line Graph", "sns.lineplot() & fig.add_scatter()", "Executive Dashboard & Visual Studio"),
    ("Python", "18. Seaborn", "sns.lineplot, barplot, histplot, scatterplot, heatmap", "Visual Studio -> Python Charts & Heatmap"),
    ("Python", "19. Matplotlib", "plt.subplots(), ax styling & PNG export", "Visual Studio -> Python Charts & Heatmap"),
    ("Python", "20. Correlation Matrix (corr())", "wide_py[cols].corr(method=...) ", "Visual Studio -> Python Correlation"),
    ("Python", "21. Heatmap (heatmap())", "sns.heatmap(corr_df, annot=True, cmap=...)", "Visual Studio -> Python Correlation"),
    ("Python", "22. Data Cleaning", "7-step live interactive data cleaning workflow", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "23. Reading CSV (read_csv())", "pd.read_csv('watches.csv')", "Cached loader & Cleaning Pipeline"),
    ("Python", "24. Handling Missing Values (fillna())", "fillna(0), group median/mean, ffill()", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "25. Data Type Conversion (to_numeric(), astype())", "pd.to_numeric(..., errors='coerce').astype(...)", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "26. Removing Extra Spaces (strip())", "df[col].str.strip()", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "27. Text Formatting (title())", "df[col].str.title()", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "28. Removing Duplicates", "cleaned.drop_duplicates()", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "29. Handling Invalid Values", "Filter negative/corrupted values (< 0)", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "30. Reset Index (reset_index())", "cleaned.reset_index(drop=True)", "Python Lab -> Interactive Cleaning Pipeline"),
    ("Python", "31. Python Data Structures", "Interactive structures playground on real data", "Python Lab -> Data Structures"),
    ("Python", "32. Lists", "st.session_state.watchlist", "Python Lab -> Data Structures"),
    ("Python", "33. Tuples", "benchmark_tuple = ('swiss_price', 2015, 2025)", "Python Lab -> Data Structures"),
    ("Python", "34. Dictionaries", "segment_dict metadata mapping", "Python Lab -> Data Structures"),
    ("Python", "35. Sets", "set_a & set_b, set_a - set_b", "Python Lab -> Data Structures"),
    ("Python", "36. len()", "len(watchlist), len(set_a), len(cleaned)", "Python Lab -> Data Structures & Cleaning"),
    ("Python", "37. append()", "st.session_state.watchlist.append(candidate)", "Python Lab -> Data Structures"),
    ("Python", "38. loc[]", "watches.loc[idx, cols]", "Python Lab -> Data Structures & Q&A"),
    ("Python", "39. idxmin()", "sub_idx[metric].idxmin()", "Python Lab -> Data Structures"),
    ("Python", "40. idxmax()", "sub_idx[metric].idxmax()", "Python Lab -> Data Structures"),
    ("Python", "41. print()", "Simulated interactive Python console output", "Python Lab -> Data Structures"),
]

FILES = {
    "app.py": ("python", "- Powers the 4-workspace PaaS UI: Executive Dashboard, Python Lab, Visual & Correlation Studio, and Syllabus/Code Inspector."),
    "analysis.R": ("r", "- Computes market/tier changes, counterfactual linear trends, segment stats (`mean`/`median`/`sd`), `cor()`/`cor.test()`, and saves `fig1`–`fig5`."),
    "watches.csv": ("text", "- Primary curated dataset (173 rows) across UN Comtrade, FH Swiss Watch Industry, Strategy Analytics, and IDC."),
    "r_console_report.txt": ("text", "- Captured R execution log showing `print()`, `str()`, `summary()`, descriptive statistics, `cor()`, and `cor.test()`."),
    "requirements.txt": ("text", "- Pinned deployment dependencies for Streamlit Community Cloud / Docker."),
}


def page_syllabus_and_code():
    st.markdown(
        """
        <div class="paas-hero">
            <span class="paas-badge">ACADEMIC VERIFICATION</span>
            <span class="paas-badge">52 / 52 SYLLABUS ITEMS</span>
            <h1 style="margin:0.35rem 0 0.25rem 0;">Course Syllabus Coverage & Source Inspector</h1>
            <p style="margin:0; opacity:0.85;">
                Auditable mapping of all 11 R Programming and 41 Python Programming topics implemented in this platform, alongside full source code.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_matrix, tab_code = st.tabs(["Syllabus Coverage Matrix (52 Topics)", "Inspect Source Files & R Output"])
    with tab_matrix:
        f_lang = st.radio("Filter track", ["All (52)", "R Programming (11)", "Python Programming (41)"], horizontal=True)
        matrix_df = pd.DataFrame(SYLLABUS_ITEMS, columns=["Track", "Topic", "Implementation", "Where to Try in UI"])
        if f_lang == "R Programming (11)":
            matrix_df = matrix_df[matrix_df["Track"] == "R"]
        elif f_lang == "Python Programming (41)":
            matrix_df = matrix_df[matrix_df["Track"] == "Python"]
        st.dataframe(matrix_df, use_container_width=True, hide_index=True)

    with tab_code:
        filename = st.selectbox("Choose a file to inspect", list(FILES))
        language, explanation = FILES[filename]
        st.markdown(explanation)
        st.code(load_text(filename), language=language, line_numbers=True)


# ---------- Sidebar & Router ----------

st.sidebar.title("⌚ Smartwatch Studio")
page = st.sidebar.radio(
    "Workspace",
    [
        "Executive Dashboard",
        "Python Data & Cleaning Lab",
        "Visual & Correlation Studio",
        "Syllabus Matrix & Code",
    ],
)
st.sidebar.divider()
st.sidebar.caption("Coverage: 11 R topics + 41 Python topics")
st.sidebar.caption("Sources: UN Comtrade, Federation of the Swiss Watch Industry FH, Strategy Analytics, IDC.")

if page == "Executive Dashboard":
    page_dashboard()
elif page == "Python Data & Cleaning Lab":
    page_python_lab()
elif page == "Visual & Correlation Studio":
    page_visual_studio()
else:
    page_syllabus_and_code()
