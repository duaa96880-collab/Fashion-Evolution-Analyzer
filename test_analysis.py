import pandas as pd

from src.analysis import (compare_subjects, decade_counts, filter_by_keyword_categories, filter_by_subjects,
                          filter_years, image_url, keyword_categories_for_record, keyword_category_counts,
                          period_summary, record_details, search_records, subject_counts, summarize,
                          year_bounds, year_counts)
from src.data_pipeline import clean_data


def sample():
    # Small illustrative records for testing only; never shown in the dashboard.
    raw = pd.DataFrame([
        {"objectid": "a", "title": "Dress", "description": "Silk gown", "date": "1813", "subject": "Dresses; Hats", "image_small": "https://x.test/a.jpg"},
        {"objectid": "b", "title": "Coat", "description": "Wool", "date": "1815", "subject": "Coats", "image_small": None},
        {"objectid": "c", "title": "Bonnet", "description": None, "date": "1822", "subject": "Hats", "object_location": "https://x.test/c.png"},
        {"objectid": "d", "title": "Unknown", "description": "No date", "date": "unknown", "subject": None},
    ])
    return clean_data(raw)[0]


def test_bounds_and_counts_ignore_missing_years():
    df = sample()
    assert year_bounds(df) == (1813, 1822)
    assert decade_counts(df)["records"].tolist() == [2, 1]
    assert year_counts(df)["year"].tolist() == [1813, 1815, 1822]


def test_filters():
    df = sample()
    assert len(filter_years(df, 1814, 1822)) == 2
    assert len(filter_by_subjects(df, ["Hats"])) == 2
    assert len(search_records(df, "silk")) == 1
    assert len(search_records(df, "")) == 4


def test_subjects_split_on_semicolon():
    counts = subject_counts(sample()).set_index("subject")["records"]
    assert counts["Hats"] == 2 and counts["Dresses"] == 1


def test_image_url_only_accepts_absolute_image_links():
    df = sample()
    assert image_url(df.iloc[0]) == "https://x.test/a.jpg"
    assert image_url(df.iloc[1]) is None
    assert image_url(df.iloc[2]) == "https://x.test/c.png"


def test_compare_and_summary():
    df = sample()
    s = period_summary(df, 1810, 1819)
    assert s["records"] == 2 and s["years_with_records"] == 2
    comp = compare_subjects(df, (1810, 1819), (1820, 1829))
    assert comp.loc[(comp.period == "B") & (comp.subject == "Hats"), "share_pct"].iloc[0] == 100.0
    assert any("1810s" in line for line in summarize(df))
    assert summarize(df.iloc[[3]]) == []


def test_record_details_skips_empty_fields():
    fields = dict(record_details(sample().iloc[3]))
    assert "description" in fields and "subject" not in fields


def test_keyword_categories_count_each_record_once_per_category():
    df = pd.DataFrame([
        {"title": "Day dresses and evening dresses", "description": "Dresses, dresses, and a bonnet."},
        {"title": "Walking coat", "description": "A coat with long sleeves and a hat."},
        {"title": "Unrelated title", "description": None},
    ])
    counts = keyword_category_counts(df).set_index("category")["records"]
    assert counts["Dresses and gowns"] == 1
    assert counts["Outerwear and jackets"] == 1
    assert counts["Headwear"] == 2
    assert counts["Sleeves and cuffs"] == 1


def test_keyword_matching_uses_title_and_description_and_filter_is_any_selected_category():
    df = pd.DataFrame([
        {"title": "Evening gown", "description": "A bonnet and gloves."},
        {"title": "Walking coat", "description": "Wool fabric."},
        {"title": "Untitled", "description": None},
    ])
    cats = keyword_categories_for_record(df.iloc[0])
    assert "Dresses and gowns" in cats
    assert "Headwear" in cats
    filtered = filter_by_keyword_categories(df, ["Outerwear and jackets"])
    assert filtered["title"].tolist() == ["Walking coat"]
    assert len(filter_by_keyword_categories(df, [])) == 3
