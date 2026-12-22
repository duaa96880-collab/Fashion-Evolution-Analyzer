import pandas as pd
from src.data_pipeline import clean_data, _extract_year


def test_extract_year():
    assert _extract_year("1813") == 1813
    assert _extract_year("circa 1902") == 1902
    assert pd.isna(_extract_year(None))
    assert pd.isna(_extract_year("unknown"))


def test_clean_data_preserves_raw_and_removes_duplicate_ids():
    raw = pd.DataFrame([
        {"objectid": "item1", "title": " Dress ", "description": "Example", "date": "1813", "subject": "Fashion"},
        {"objectid": "item1", "title": "Dress duplicate ID", "description": "Example", "date": "1813", "subject": "Fashion"},
        {"objectid": "item2", "title": "Coat", "description": None, "date": "unknown", "subject": "Clothing"},
    ])
    original = raw.copy(deep=True)
    cleaned, details = clean_data(raw)
    assert raw.equals(original)
    assert len(cleaned) == 2
    assert cleaned.loc[0, "title"] == "Dress"
    assert cleaned.loc[0, "year"] == 1813
    assert pd.isna(cleaned.loc[1, "year"])
    assert any(x["operation"] == "Remove repeated object IDs" and x["affected_records"] == 1 for x in details)
