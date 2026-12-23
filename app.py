# app.py - Interactive dashboard for the smartwatch study
# Run: streamlit run app.py
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Smart vs Traditional Watches", page_icon="⌚", layout="wide")

# One fixed colour per watch type, with a version for light and dark screens
DARK = st.context.theme.type == "dark"
BLUE, ORANGE, GREEN, VIOLET = (
    ("#338ced", "#e76624", "#00a888", "#9887ef") if DARK else ("#257de0", "#f47230", "#00b894", "#6a4ce2"))
UNITS, VALUE = ("#9dc8f7", "#2370cd") if DARK else ("#84b9f3", "#1757ac")
GREY = "#9c9c9c" if DARK else "#666666"

watches = pd.read_csv("watches.csv")
market = pd.read_csv("summary_market.csv").set_index("segment")
tiers = pd.read_csv("summary_price_tiers.csv").set_index("segment")
whatif = pd.read_csv("whatif.csv")


# ---------- Charts ----------

def pick(dataset, segment):
    """Rows for one line on a chart, in year order."""
    rows = watches[(watches.dataset == dataset) & (watches.segment == segment)]
    return rows.sort_values("year")


def style(fig, unit=""):
    """The same clean look for every chart."""
    fig.update_layout(height=430, margin=dict(l=10, r=10, t=25, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=-0.12, yanchor="top", x=0), bargap=0.45, bargroupgap=0.06)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(ticksuffix=unit, rangemode="tozero")
    return fig


def substitution_chart(column):
    """Quartz, mechanical and digital watches, plus smartwatches when showing units."""
    fig = go.Figure()
    lines = [("Quartz", "world_trade", "quartz", BLUE), ("Mechanical", "world_trade", "mechanical", ORANGE),
             ("Digital", "world_trade", "digital display", GREEN)]
    if column == "units_million":
        lines += [("Smartwatch (Strategy Analytics)", "smartwatch", "Strategy Analytics", VIOLET),
                  ("Smartwatch (IDC, wider count)", "smartwatch", "IDC", VIOLET)]
        fig.add_vrect(x0=2014.5, x1=2020.5, fillcolor=GREY, opacity=0.1, line_width=0,
                      annotation_text="No reliable quartz count", annotation_position="top")
    for name, dataset, segment, colour in lines:
        rows = pick(dataset, segment)
        numbers = rows[column] if column == "units_million" else rows[column] / 1000
        fig.add_scatter(x=rows.year, y=numbers, name=name, mode="lines+markers",
                        line=dict(color=colour, width=2, dash="dot" if "Strategy" in name else "solid"),
                        marker_size=8, hovertemplate="%{y:,.1f}")
    return style(fig)


def change_chart(table, labels):
    """Percentage change in units beside percentage change in value."""
    fig = go.Figure()
    for name, column, colour in [("Units", "units_change_pct", UNITS), ("Value", "value_change_pct", VALUE)]:
        numbers = table.loc[list(labels), column]
        fig.add_bar(x=list(labels.values()), y=numbers, name=name, marker_color=colour,
                    text=[f"{n:+.0f}%" for n in numbers], textposition="outside", cliponaxis=False,
                    hovertemplate="%{text}")
    return style(fig, "%")


def whatif_chart():
    """Swiss quartz exports against the range of pre-2015 trends."""
    quartz = pick("swiss_trade", "electronic")
    fig = go.Figure()
    fig.add_scatter(x=whatif.year, y=whatif.trend_high, name="Highest trend", mode="lines", line_width=0,
                    showlegend=False, hovertemplate="%{y:.1f}")
    fig.add_scatter(x=whatif.year, y=whatif.trend_low, name="Lowest trend", mode="lines", line_width=0, fill="tonexty",
                    fillcolor="rgba(150,150,150,0.3)", showlegend=False, hovertemplate="%{y:.1f}")
    fig.add_scatter(x=quartz.year, y=quartz.units_million, name="Actual exports", mode="lines",
                    line=dict(color=BLUE, width=2.5), showlegend=False, hovertemplate="%{y:.1f}")
    fig.add_vline(x=2015, line_dash="dash", line_color=GREY, annotation_text="Smartwatches take off, 2015",
                  annotation_position="bottom left")
    fig.add_annotation(x=2020, y=20.8, text="If the old trend had continued", showarrow=False)
    fig.add_annotation(x=2019, y=whatif.set_index("year").actual[2019], text="2019, before COVID-19", ax=85, ay=-12)
    return style(fig)


# ---------- Question box ----------
# No AI model and no guessing: each topic below points to exact rows in watches.csv.
# If the question contains any word we do not know (a brand, a country, "why"),
# the answer is "Not in the data".

TOPICS = [  # words in the question, dataset, segment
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
PLAIN_WORDS = set("""a an and are at between by change changed compare compared did do does drop dropped exported exports
    export fall fell for from global globally go grew grow growth has have how in is it market me much of on or percent
    percentage price priced rise rose sales show sold swiss switzerland than the their there they to up down vs versus was watch
    watches were what when which with world worldwide year years since million billion""".split())


def answer(question):
    """Return (sentences, rows used). No rows means the question is not covered."""
    text = question.lower().replace(",", "").replace("–", "-")
    swiss, left, rows = "swiss" in text or "switzerland" in text, text, []

    # 1. Find the topics, and remove each one from the words still to be explained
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

    # 2. Find the years and the measure
    years = sorted({int(y) for y in re.findall(r"\b(?:19|20)\d\d\b", left)})
    left = re.sub(r"\b(?:19|20)\d\d\b", " ", left)
    wants_units, wants_value = re.search(rf"\b({UNIT_WORDS})\b", left), re.search(rf"\b({VALUE_WORDS})\b", left)
    left = re.sub(rf"\b({UNIT_WORDS}|{VALUE_WORDS})\b", " ", left)

    # 3. Any word still unexplained means we cannot answer safely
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
        if len(years) > 1 or "since" in text:      # keep only the first and last year asked for
            used = used[used.year.isin([years[0], years[-1] if len(years) > 1 else used.year.max()])]

    # 4. Write one sentence per watch type and measure
    measures = [m for m, wanted in [("units_million", wants_units), ("value_million", wants_value)]
                if wanted or not (wants_units or wants_value)]
    sentences = []
    for (dataset, segment), group in used.groupby(["dataset", "segment"], sort=False):
        name = {"world_trade": f"World {segment} watches", "smartwatch": f"Smartwatches ({segment})",
                "swiss_price": f"Swiss watches {segment}", "swiss_trade": f"Swiss {segment} watches"}[dataset]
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
                sentences.append(f"**{name}:** {first[measure]:,.1f} {unit} in {first['year']} to "
                                 f"{last[measure]:,.1f} in {last['year']} (**{change:+.0f}%**).")
    return sentences, used


# ---------- Page 1: Dashboard ----------

def dashboard():
    st.title("Did smartwatches hurt all traditional watches?")
    st.markdown("#### The fall was mostly in cheaper watches. Expensive ones grew.")
    st.write("Official export records for the whole market, all brands, compared with estimated smartwatch shipments.")

    year_2019 = whatif.set_index("year").loc[2019]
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
        st.caption("Gaps are years when China or Hong Kong gave no reliable count; they are not filled in. "
                   "In 2018 the smartwatch source changes from a narrow count (45M) to a wider one (75M), so that jump is not growth. "
                   "The 2024 smartwatch figure is a forecast.")
    else:
        st.caption("Billions of US dollars per year. No comparable smartwatch value is available.")
        st.plotly_chart(substitution_chart("value_million"), use_container_width=True)
    st.caption("Hong Kong re-exports count some watches twice. “Digital” (customs code 9102.12) may include some smartwatches.")

    st.header("2. Only the most expensive Swiss watches grew", divider="gray")
    st.caption("Change in Swiss exports by export price, 2015 to 2025")
    st.plotly_chart(change_chart(tiers, {"under 200 CHF": "Under CHF 200", "200-500 CHF": "CHF 200–500",
                                         "500-3000 CHF": "CHF 500–3,000", "over 3000 CHF": "Over CHF 3,000"}),
                    use_container_width=True)
    st.write("The hardest hit were watches at CHF 200–500, not the very cheapest. These are export prices; shop prices are higher.")

    st.header("3. What if smartwatches never arrived?", divider="gray")
    low, high = sorted([-year_2019.gap_small_pct, -year_2019.gap_large_pct])
    st.write(f"By 2019, before COVID-19, Swiss quartz exports were **{low:.0f}–{high:.0f}% below** where the old trend pointed.")
    st.caption("Swiss quartz exports, millions of watches per year")
    st.plotly_chart(whatif_chart(), use_container_width=True)
    st.caption("The grey band runs from the lowest to the highest straight-line trend, using start years 2000 to 2010. "
               "It is not a confidence interval. Mechanical watches are left out because their earlier boom would exaggerate the trend.")

    st.header("4. Ask the data", divider="gray")
    st.write("Answers come only from `watches.csv`, with the rows used shown below. Anything else gets “Not in the data”.")
    examples = ["How did quartz change from 2014 to 2025?", "Swiss watches under 200 CHF in 2020",
                "Smartwatch shipments in 2022", "How many Rolex watches were sold in 2020?"]
    for box, example in zip(st.columns(4), examples):
        if box.button(example, use_container_width=True):
            st.session_state.question = example      # fills the box below
    question = st.text_input("Your question", key="question", placeholder="Swiss mechanical value 2015 to 2025")
    if question:
        sentences, used = answer(question)
        for sentence in sentences:
            (st.info if used is not None else st.warning)(sentence)
        if used is not None:
            st.caption(f"Rows used: {len(used)}")
            st.dataframe(used, hide_index=True, use_container_width=True)

    st.header("5. Charts and tables made in R", divider="gray")
    for tab, name in zip(st.tabs(["Substitution", "Value vs volume", "Price levels", "What if", "Tables"]),
                         ["fig1_substitution", "fig2_value_vs_volume", "fig3_price_tiers", "fig4_what_if", None]):
        with tab:
            if name:
                st.image(f"{name}.png", use_container_width=True)
            else:
                for title, table in [("World market", market), ("Swiss price levels", tiers), ("What if", whatif.set_index("year"))]:
                    st.markdown(f"**{title}**")
                    st.dataframe(table, use_container_width=True)

    st.header("What this does and doesn't prove", divider="gray")
    st.write("The pattern is **consistent with smartwatches displacing cheaper watches**, but it is not proof. "
             "COVID-19, currency changes, US tariffs and the decline in quartz that began before 2015 could explain part of it. "
             "Values are not adjusted for inflation.")


# ---------- Page 2: Inspect code ----------

FILES = {  # file name: (language, two plain-English points)
    "analysis.R": ("r", "- Works out how much each watch type and price level changed.\n"
                        "- Extends the pre-2015 trend to ask “what if smartwatches never arrived?”, then saves the charts and tables."),
    "app.py": ("python", "- Builds this website: the charts, the question box and this code viewer.\n"
                         "- Only reads saved files, so the website does not need R."),
    "watches.csv": ("text", "- Holds every number in the study, one row per watch type and year.\n"
                            "- Each row names its source; missing numbers are left blank, never guessed."),
}


def inspect_code():
    st.title("Inspect the code")
    filename = st.selectbox("Choose a file", list(FILES))
    language, explanation = FILES[filename]
    st.markdown(explanation)
    st.code(open(filename, encoding="utf-8").read(), language=language, line_numbers=True)


page = st.sidebar.radio("Go to", ["Dashboard", "Inspect Code (Presentation)"])
st.sidebar.caption("Sources: UN Comtrade, Federation of the Swiss Watch Industry FH, Strategy Analytics, IDC.")
if page == "Dashboard":
    dashboard()
else:
    inspect_code()
