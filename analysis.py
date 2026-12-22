"""Pure-pandas helpers used by every dashboard page.

All numbers shown in the interface come from these functions, applied to the
single cleaned DataFrame produced by src.data_pipeline.clean_data().
No cleaning logic lives here, and nothing here invents or fills values.
"""
from __future__ import annotations

import pandas as pd
import re

IMAGE_COLUMNS = ("image_small", "image_thumb", "object_location")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".webp")
SEARCH_COLUMNS = ("title", "description", "subject")


# ---------- years and decades ----------
def valid_years(df: pd.DataFrame) -> pd.Series:
    return df["year"].dropna() if "year" in df.columns else pd.Series([], dtype="Int64")


def year_bounds(df: pd.DataFrame):
    """Return (min_year, max_year) from records with a parseable year, or None."""
    years = valid_years(df)
    return (int(years.min()), int(years.max())) if not years.empty else None


def filter_years(df: pd.DataFrame, start: int, end: int) -> pd.DataFrame:
    mask = df["year"].between(start, end, inclusive="both").fillna(False).astype(bool)
    return df[mask]


def decade_label(decade) -> str:
    return f"{int(decade)}s"


def decade_counts(df: pd.DataFrame) -> pd.DataFrame:
    years = valid_years(df)
    if years.empty:
        return pd.DataFrame(columns=["decade", "records"])
    decades = (years // 10 * 10).astype(int)
    out = decades.value_counts().sort_index().rename_axis("decade").reset_index(name="records")
    out["label"] = out["decade"].map(decade_label)
    return out


def year_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Counts only for years that actually have records (gaps are not filled)."""
    years = valid_years(df)
    if years.empty:
        return pd.DataFrame(columns=["year", "records"])
    return years.astype(int).value_counts().sort_index().rename_axis("year").reset_index(name="records")


# ---------- subjects, search, filters ----------
def _subject_lists(df: pd.DataFrame) -> pd.Series:
    if "subject" not in df.columns:
        return pd.Series([[]] * len(df), index=df.index)
    return df["subject"].map(
        lambda v: [p.strip() for p in str(v).split(";") if p.strip()] if isinstance(v, str) else []
    )


def subject_counts(df: pd.DataFrame, top: int | None = None) -> pd.DataFrame:
    exploded = _subject_lists(df).explode().dropna()
    if exploded.empty:
        return pd.DataFrame(columns=["subject", "records"])
    out = exploded.value_counts().rename_axis("subject").reset_index(name="records")
    return out.head(top) if top else out


def filter_by_subjects(df: pd.DataFrame, subjects) -> pd.DataFrame:
    if not subjects:
        return df
    wanted = set(subjects)
    return df[_subject_lists(df).map(lambda xs: any(x in wanted for x in xs))]


# These are transparent text-search indicators, not official archive classifications.
# The patterns were chosen after inspecting the actual title/description vocabulary.
KEYWORD_CATEGORIES = {
    "Dresses and gowns": (r"\bdresses?\b", r"\bgowns?\b"),
    "Outerwear and jackets": (r"\bcoats?\b", r"\bjackets?\b", r"\bcapes?\b", r"\bcloaks?\b", r"\bpelisses?\b", r"\bredingotes?\b", r"\bovercoats?\b", r"\bspencers?\b", r"\bmantles?\b"),
    "Headwear": (r"\bhats?\b", r"\bbonnets?\b", r"\bturbans?\b", r"\bheadwear\b", r"\bheaddress\b"),
    "Skirts and petticoats": (r"\bskirts?\b", r"\bpetticoats?\b"),
    "Sleeves and cuffs": (r"\bsleeves?\b", r"\bcuffs?\b"),
    "Men's clothing terms": (r"\bmen's\b", r"\bgentleman's\b", r"\bpantaloons?\b", r"\btrousers\b", r"\bbreeches\b", r"\bfrock coats?\b"),
    "Accessories and wraps": (r"\bgloves?\b", r"\bparasols?\b", r"\bpurses?\b", r"\bmuffs?\b", r"\bstoles?\b", r"\bshawls?\b", r"\bfans?\b", r"\bspats\b", r"\bcanes?\b"),
}


def _record_text(row) -> str:
    """Combine only descriptive text fields used for keyword indicators."""
    parts = []
    for column in ("title", "description"):
        value = row.get(column) if hasattr(row, "get") else None
        if isinstance(value, str):
            parts.append(value.lower())
    return " ".join(parts)


def keyword_categories_for_record(row) -> list[str]:
    """Categories whose keyword patterns occur at least once in a record."""
    text = _record_text(row)
    if not text:
        return []
    return [category for category, patterns in KEYWORD_CATEGORIES.items()
            if any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)]


def keyword_category_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Count records mentioning each category; each record counts at most once per category."""
    columns = ["category", "records"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    matches = df.apply(keyword_categories_for_record, axis=1)
    counts = {category: int(matches.map(lambda categories: category in categories).sum())
              for category in KEYWORD_CATEGORIES}
    return pd.DataFrame([{"category": name, "records": count}
                         for name, count in counts.items() if count > 0], columns=columns)


def filter_by_keyword_categories(df: pd.DataFrame, categories) -> pd.DataFrame:
    """Keep records mentioning any selected keyword category; no selection keeps all."""
    if not categories:
        return df
    wanted = set(categories)
    mask = df.apply(lambda row: bool(wanted.intersection(keyword_categories_for_record(row))), axis=1)
    return df[mask]


def compare_keyword_categories(df: pd.DataFrame, a: tuple[int, int], b: tuple[int, int]) -> pd.DataFrame:
    """Compare text-keyword record shares between two date ranges."""
    rows = []
    for label, (start, end) in (("A", a), ("B", b)):
        part = filter_years(df, start, end)
        counts = keyword_category_counts(part).set_index("category")["records"] if len(part) else pd.Series(dtype=int)
        for category in KEYWORD_CATEGORIES:
            count = int(counts.get(category, 0))
            share = round(100 * count / len(part), 1) if len(part) else 0.0
            rows.append({"period": label, "category": category, "records": count, "share_pct": share})
    return pd.DataFrame(rows, columns=["period", "category", "records", "share_pct"])


def filter_by_values(df: pd.DataFrame, column: str, values) -> pd.DataFrame:
    if not values or column not in df.columns:
        return df
    return df[df[column].isin(values)]


def search_records(df: pd.DataFrame, text: str) -> pd.DataFrame:
    text = (text or "").strip()
    cols = [c for c in SEARCH_COLUMNS if c in df.columns]
    if not text or not cols:
        return df
    blob = df[cols].fillna("").astype(str).agg(" ".join, axis=1)
    return df[blob.str.contains(text, case=False, regex=False)]


# ---------- images and record details ----------
def image_url(row) -> str | None:
    """First usable absolute http(s) image URL for a record, else None."""
    for col in IMAGE_COLUMNS:
        value = row.get(col) if hasattr(row, "get") else None
        if not isinstance(value, str):
            continue
        value = value.strip()
        if not value.lower().startswith(("http://", "https://")):
            continue
        if col == "object_location" and not value.lower().split("?")[0].endswith(IMAGE_EXTENSIONS):
            continue
        return value
    return None


def has_image_mask(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series([], dtype=bool, index=df.index)
    return df.apply(lambda r: image_url(r) is not None, axis=1)


def record_details(row) -> list[tuple[str, str]]:
    """(field, value) for every non-empty field of one record."""
    out = []
    for key, value in row.items():
        if value is None or (not isinstance(value, (list, dict)) and pd.isna(value)):
            continue
        text = str(value).strip()
        if text:
            out.append((str(key), text))
    return out


# ---------- comparison and plain-language summary ----------
def period_summary(df: pd.DataFrame, start: int, end: int, top: int = 6) -> dict:
    part = filter_years(df, start, end)
    return {
        "start": start,
        "end": end,
        "records": len(part),
        "years_with_records": int(valid_years(part).nunique()),
        "calendar_years": end - start + 1,
        "subjects": subject_counts(part, top),
    }


def compare_subjects(df: pd.DataFrame, a: tuple[int, int], b: tuple[int, int], top: int = 6) -> pd.DataFrame:
    """Long table: share (%) of each period's records carrying each subject."""
    rows = []
    summaries = {label: period_summary(df, *rng, top=top) for label, rng in (("A", a), ("B", b))}
    names = pd.unique(pd.concat([s["subjects"]["subject"] for s in summaries.values()]))
    for label, rng in (("A", a), ("B", b)):
        part = filter_years(df, *rng)
        counts = subject_counts(part).set_index("subject")["records"] if len(part) else pd.Series(dtype=int)
        for name in names:
            n = int(counts.get(name, 0))
            share = round(100 * n / len(part), 1) if len(part) else 0.0
            rows.append({"period": label, "subject": name, "records": n, "share_pct": share})
    return pd.DataFrame(rows, columns=["period", "subject", "records", "share_pct"])


def summarize(df: pd.DataFrame) -> list[str]:
    """Short factual sentences describing the (filtered) records."""
    bounds = year_bounds(df)
    if bounds is None:
        return []
    lo, hi = bounds
    decades = decade_counts(df).sort_values(["records", "decade"], ascending=[False, True])
    years = year_counts(df).sort_values(["records", "year"], ascending=[False, True])
    total = int(valid_years(df).shape[0])
    top_dec, top_year = decades.iloc[0], years.iloc[0]
    present, span = len(years), hi - lo + 1
    return [
        f"{total:,} records with a valid year fall between {lo} and {hi}.",
        f"The {decade_label(top_dec['decade'])} hold the most records ({int(top_dec['records']):,}, "
        f"{100 * top_dec['records'] / total:.0f}% of this selection).",
        f"The single year with most records is {int(top_year['year'])} ({int(top_year['records']):,}).",
        f"{present} of the {span} calendar years in this range have at least one record; "
        f"{span - present} have none in the archive.",
    ]
