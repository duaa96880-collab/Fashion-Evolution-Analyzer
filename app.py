"""Fashion Evolution Analyzer: Streamlit interface (Midnight Fashion Archive)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analysis import (
    compare_keyword_categories, decade_counts, decade_label, filter_by_keyword_categories, filter_by_values, filter_years,
    has_image_mask, image_url, keyword_category_counts, period_summary, record_details, search_records, subject_counts,
    summarize, valid_years, year_bounds, year_counts, _subject_lists,
)
from src.data_pipeline import SOURCE_URL, build_cleaning_report, clean_data, load_or_download_data
from src.ui import (
    GOLD, NAVY, esc, hero, inject_css, note, page_title, record_card, show_chart, show_image, show_table, style_fig,
)

BASE_DIR = Path(__file__).parent
RAW_PATH = BASE_DIR / "data" / "raw" / "metadata.json"
CLEAN_PATH = BASE_DIR / "data" / "processed" / "fashion_cleaned.csv"
REPORT_PATH = BASE_DIR / "reports" / "cleaning_report.csv"
COLLECTION_URL = SOURCE_URL.rsplit("/assets/data/metadata.json", 1)[0]
PAGES = ["Home", "Fashion Timeline", "Data Analysis", "Archive Explorer", "About Project"]
LIMITATION = ("The number of archived records shows what is represented in this digitized archive. "
              "It does not mean a style was more (or less) popular in society.")
# Add the remaining team members and their tasks here.
TEAM = [
    ("Project lead", "Overall planning, data-analysis and data review"),
    ("Sidra", "Streamlit interface, CSS design and integration with the existing pipeline"),
]

st.set_page_config(page_title="Fashion Evolution Analyzer", page_icon="👗", layout="wide")
inject_css()


# ---------- data (loaded and cleaned once, then cached) ----------
@st.cache_data(show_spinner="Loading archive metadata…")
def load_processed(force: bool):
    raw_df = load_or_download_data(RAW_PATH, force=force)
    clean_df, details = clean_data(raw_df)
    report = build_cleaning_report(raw_df, clean_df, details)
    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(CLEAN_PATH, index=False, encoding="utf-8-sig")
    report.to_csv(REPORT_PATH, index=False, encoding="utf-8-sig")
    return len(raw_df), clean_df, report


def go(page: str) -> None:
    st.session_state["nav"] = page


def year_range(df, key):
    """Year slider limited to years that exist in the data; None if there are none."""
    bounds = year_bounds(df)
    if bounds is None:
        st.warning("No records with a valid year were found, so year filters are unavailable.")
        return None
    low, high = bounds
    if low == high:
        st.info(f"All dated records fall in {low}.")
        return low, high
    return st.slider("Year range", low, high, (low, high), key=key)


# ---------- sidebar ----------
st.session_state.setdefault("nav", "Home")
with st.sidebar:
    st.markdown('<div class="fea-brand">Fashion Evolution<small>Analyzer · Archive</small></div>', unsafe_allow_html=True)
    st.write("")
    st.radio("Navigate", PAGES, key="nav", label_visibility="collapsed")
    st.divider()
    st.markdown(f"**Data source**  \nMary A. Barton Fashion Illustration Collection, Iowa State University  \n[Open the collection]({COLLECTION_URL})")
    refresh = st.button("Download / refresh source data")

try:
    if refresh:
        load_processed.clear()
    raw_count, clean_df, report = load_processed(force=bool(refresh))
except Exception as exc:  # network failure, damaged JSON, unexpected structure
    st.error("The archive data could not be loaded.")
    st.markdown(
        "Check your internet connection and try again. If you already have the metadata file, "
        f"place it at `data/raw/metadata.json` and reload.  \nDirect metadata source: {SOURCE_URL}"
    )
    st.code(str(exc))
    st.stop()

if clean_df.empty:
    st.error("The source file was loaded but contains no records.")
    st.stop()

page = st.session_state["nav"]
bounds = year_bounds(clean_df)
range_text = f"{bounds[0]}–{bounds[1]}" if bounds else "no valid years"
n_valid = int(valid_years(clean_df).shape[0])
images_available = bool(has_image_mask(clean_df).any())


# ---------- pages ----------
def home():
    hero("Midnight Fashion Archive", "Fashion Evolution Analyzer",
         "A data-driven look at digitized historical fashion illustrations: when they were made, "
         "what they depict, and what the archive can and cannot tell us.")
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("About the project")
        st.write("We explore the digitized Mary A. Barton Fashion Illustration Collection. The metadata is cleaned "
                 "once in a reproducible pipeline, and every page of this app reads that same cleaned data.")
        st.button("Explore Fashion History", on_click=go, args=("Fashion Timeline",), key="cta")
        st.subheader("The data at a glance")
        c1, c2 = st.columns(2)
        c1.metric("Clean records", f"{len(clean_df):,}")
        c2.metric("Records with a valid year", f"{n_valid:,}")
        c3, c4 = st.columns(2)
        c3.metric("Period covered by the data", range_text)
        c4.metric("Decades with records", f"{len(decade_counts(clean_df))}")
        note(LIMITATION)
    with right:
        dated = clean_df[clean_df["year"].notna()].sort_values("year", kind="stable")
        featured = next((r for _, r in dated.iterrows() if image_url(r)), None)
        if featured is not None:
            show_image(image_url(featured), caption=f"{featured.get('title') or 'Untitled'} ({int(featured['year'])}) · Iowa State University Special Collections")
            if isinstance(featured.get("reference_url"), str):
                st.markdown(f"[View this record in the source collection]({featured['reference_url']})")
        else:
            note("No image links were found in the loaded metadata, so no historical image is shown.")


def timeline():
    page_title("Fashion Timeline", "Fashion through the years")
    st.caption("Records from the archive, ordered by year. Records without a parseable year are not placed on the timeline.")
    tab_records, tab_compare = st.tabs(["Records", "Compare periods"])
    with tab_records:
        rng = year_range(clean_df, "tl_years")
        if rng:
            part = filter_years(clean_df, *rng)
            only_img = st.checkbox("Only records with an image link", key="tl_img") if images_available else False
            if only_img:
                part = part[has_image_mask(part)]
            part = part.sort_values("year", kind="stable")
            st.write(f"**{len(part):,}** records between {rng[0]} and {rng[1]}")
            if part.empty:
                st.warning("No records match these filters. Widen the year range.")
            else:
                size = 12
                pages = max(1, -(-len(part) // size))
                num = st.number_input("Page", 1, pages, 1, key="tl_page") if pages > 1 else 1
                chunk = part.iloc[(int(num) - 1) * size: int(num) * size]
                for start in range(0, len(chunk), 3):
                    cols = st.columns(3)
                    for col, (_, r) in zip(cols, chunk.iloc[start:start + 3].iterrows()):
                        with col:
                            record_card(r.get("title"), f"{int(r['year'])}" + (f" · {r['date']}" if isinstance(r.get("date"), str) and r["date"] != str(int(r["year"])) else ""),
                                        r.get("description"), _subject_lists(chunk.loc[[r.name]]).iloc[0],
                                        image=image_url(r), link=r.get("reference_url"))
                st.caption(f"Page {int(num)} of {pages}")
    with tab_compare:
        decades = decade_counts(clean_df)
        if len(decades) < 2:
            st.info("At least two decades with records are needed to compare periods.")
            return
        labels = {decade_label(d): int(d) for d in decades["decade"]}
        names = list(labels)
        c1, c2 = st.columns(2)
        a_name = c1.selectbox("Period A", names, index=0, key="cmp_a")
        b_name = c2.selectbox("Period B", names, index=len(names) - 1, key="cmp_b")
        a, b = (labels[a_name], labels[a_name] + 9), (labels[b_name], labels[b_name] + 9)
        sa, sb = period_summary(clean_df, *a), period_summary(clean_df, *b)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"Records · {a_name}", f"{sa['records']:,}")
        m2.metric(f"Records · {b_name}", f"{sb['records']:,}")
        m3.metric(f"Years with records · {a_name}", f"{sa['years_with_records']} of 10")
        m4.metric(f"Years with records · {b_name}", f"{sb['years_with_records']} of 10")
        comp = compare_keyword_categories(clean_df, a, b)
        comp = comp[comp["category"].isin(keyword_category_counts(clean_df)["category"])]
        if comp.empty:
            st.info("No matching clothing keywords were found in titles or descriptions for these periods.")
        else:
            comp["Period"] = comp["period"].map({"A": a_name, "B": b_name})
            fig = px.bar(comp, x="share_pct", y="category", color="Period", orientation="h", barmode="group",
                         title="Records mentioning clothing keywords: share of each period",
                         color_discrete_sequence=[NAVY, GOLD])
            show_chart(style_fig(fig, "Share of period records mentioning keywords (%)", "Keyword category", 420))
        note("These categories are detected from words in record titles and descriptions, not official garment labels. "
             "A record is counted once per category even if a word appears repeatedly. Differences describe this archive, not society-wide popularity.")


def analysis():
    page_title("Data Analysis", "What the archive contains")
    rng = year_range(clean_df, "an_years")
    if not rng:
        return
    available_categories = keyword_category_counts(clean_df)["category"].tolist()
    chosen = st.multiselect("Filter by words in titles/descriptions (optional)", available_categories, key="an_keywords") if available_categories else []
    part = filter_by_keyword_categories(filter_years(clean_df, *rng), chosen)
    st.caption("The archive's five subject tags are identical across all 270 source records, so they cannot distinguish records. This page uses transparent text-keyword indicators instead.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Valid records in this selection", f"{int(valid_years(part).shape[0]):,}")
    c2.metric("Records without a valid year (all data)", f"{len(clean_df) - n_valid:,}")
    c3.metric("Distinct subjects in selection", f"{len(subject_counts(part)):,}")
    if part.empty:
        st.warning("No records match these filters.")
        return
    group = st.radio("Group records by", ["Decade", "Year"], horizontal=True, key="an_group")
    if group == "Decade":
        data = decade_counts(part)
        fig = px.bar(data, x="label", y="records", title="Archived records by decade")
        style_fig(fig, "Decade", "Number of archived records")
    else:
        data = year_counts(part)
        fig = px.bar(data, x="year", y="records", title="Archived records by year (years without records are not shown)")
        style_fig(fig, "Year", "Number of archived records")
    show_chart(fig)
    keywords = keyword_category_counts(part)
    if not keywords.empty:
        fig2 = px.bar(keywords.iloc[::-1], x="records", y="category", orientation="h",
                      title="Keyword mentions in titles and descriptions (records, not word frequency)")
        show_chart(style_fig(fig2, "Number of records mentioning keywords", "Keyword category", 420))
    st.caption("Keyword categories are heuristic indicators, not verified archive classifications. A record is counted at most once in each category.")
    st.subheader("What the numbers say")
    for line in summarize(part):
        st.markdown(f"- {line}")
    note(LIMITATION + " Missing years do not mean fashion did not change in those years.")


def explorer():
    page_title("Archive Explorer", "Search the archive")
    c1, c2 = st.columns([2, 3])
    text = c1.text_input("Search titles, descriptions and subjects", key="ex_search")
    with c2:
        rng = year_range(clean_df, "ex_years")
    categories = keyword_category_counts(clean_df)["category"].tolist()
    chosen = st.multiselect("Keyword category in title/description", categories, key="ex_keywords") if categories else []
    types = sorted(clean_df["type"].dropna().unique().tolist()) if "type" in clean_df.columns else []
    chosen_types = st.multiselect("Type", types, key="ex_types") if len(types) > 1 else []
    part = clean_df
    if rng:
        part = filter_years(part, *rng)
        if rng == year_bounds(clean_df):  # default range: keep records without a year visible
            part = clean_df
    part = filter_by_values(filter_by_keyword_categories(search_records(part, text), chosen), "type", chosen_types)
    st.write(f"**{len(part):,}** of {len(clean_df):,} records match")
    if part.empty:
        st.warning("No records match. Clear a filter or try another search word.")
        return
    cols = [c for c in ["year", "decade", "title", "description", "subject", "type", "objectid", "reference_url"] if c in part.columns]
    show_table(part[cols])
    st.download_button("Download filtered results (CSV)", part.to_csv(index=False).encode("utf-8-sig"),
                       file_name="fashion_filtered.csv", mime="text/csv", key="ex_dl")
    st.subheader("Record details")
    options = list(part.index[:500])
    if len(part) > 500:
        st.caption("Showing the first 500 matches in the picker; narrow the filters to reach the rest.")
    def label(i):
        r = part.loc[i]
        yr = f"{int(r['year'])} · " if pd.notna(r.get("year")) else ""
        return f"{yr}{r.get('title') if isinstance(r.get('title'), str) else 'Untitled'} ({r.get('objectid')})"
    pick = st.selectbox("Choose a record", options, format_func=label, key="ex_pick")
    row = part.loc[pick]
    left, right = st.columns([1, 2])
    if image_url(row):
        with left:
            show_image(image_url(row))
    with right:
        for field, value in record_details(row):
            st.markdown(f"**{esc(field)}:** {esc(value)}", unsafe_allow_html=True)


def about():
    page_title("About Project", "Fashion Evolution Analyzer")
    st.subheader("Idea and goals")
    st.write("Explore how a digitized fashion archive is distributed over time, with transparent data cleaning and "
             "honest limits on what the numbers mean.")
    st.subheader("Data source")
    st.markdown(f"Mary A. Barton Fashion Illustration Collection, Iowa State University Special Collections and University Archives. "
                f"[Collection page]({COLLECTION_URL}) · [Metadata JSON]({SOURCE_URL}). The original JSON is kept untouched in `data/raw/`.")
    st.subheader("Cleaning and analysis method")
    st.write("A copy of the raw data is cleaned with Pandas: whitespace trimmed, a year extracted from the date field, "
             "and only repeated object IDs removed. Missing values are never filled in. Keyword categories are derived from titles and descriptions; they are not official archive labels. The live cleaning report:")
    show_table(report)
    st.download_button("Download cleaning report (CSV)", report.to_csv(index=False).encode("utf-8-sig"),
                       file_name="cleaning_report.csv", mime="text/csv", key="ab_dl")
    st.subheader("Team and responsibilities")
    show_table(pd.DataFrame(TEAM, columns=["Member", "Responsibility"]))
    st.subheader("Limits of the data")
    st.markdown(f"- {raw_count:,} raw records, {len(clean_df):,} after cleaning; {n_valid:,} have a valid year.\n"
                f"- The actual years covered by parseable dates: **{range_text}**. Not every year in that range has records.\n"
                f"- {LIMITATION}")


{"Home": home, "Fashion Timeline": timeline, "Data Analysis": analysis,
 "Archive Explorer": explorer, "About Project": about}[page]()
st.caption("Source: Iowa State University Special Collections and University Archives. See README.md for methodology and limitations.")
