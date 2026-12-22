from pathlib import Path
import json
import re
import urllib.request
import pandas as pd

SOURCE_URL = "https://digitalcollections.lib.iastate.edu/fashionplates/assets/data/metadata.json"


def load_or_download_data(path: Path, force: bool = False) -> pd.DataFrame:
    """Load cached source JSON or download it. The original downloaded JSON is preserved."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if force or not path.exists():
        request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "FashionEvolutionAnalyzer/1.0 educational project"})
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read()
        # Validate before replacing/creating the raw file.
        payload = json.loads(content.decode("utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("objects"), list):
            raise ValueError("Unexpected JSON structure: expected an 'objects' list.")
        path.write_bytes(content)
    payload = json.loads(path.read_text(encoding="utf-8"))
    objects = payload.get("objects", [])
    if not isinstance(objects, list):
        raise ValueError("Unexpected JSON structure: 'objects' must be a list.")
    return pd.json_normalize(objects)


def _extract_year(value):
    """Extract a four-digit year from date-like metadata without guessing missing dates."""
    if pd.isna(value):
        return pd.NA
    match = re.search(r"(?<!\d)(1[0-9]{3}|20[0-9]{2})(?!\d)", str(value))
    return int(match.group(1)) if match else pd.NA


def clean_data(raw_df: pd.DataFrame):
    """Clean a copy of raw metadata and return (clean_df, details)."""
    df = raw_df.copy(deep=True)
    details = []
    original_count = len(df)

    # Normalize column labels and keep a stable schema for the dashboard.
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    for col in ["objectid", "title", "description", "date", "subject", "type", "reference_url", "object_location"]:
        if col not in df.columns:
            df[col] = pd.NA

    # Trim whitespace; preserve missing values rather than inventing replacements.
    for col in df.select_dtypes(include=["object"]).columns:
        before = df[col].copy()
        df[col] = df[col].map(lambda x: x.strip() if isinstance(x, str) else x)
        changed = int((before.fillna("__NA__") != df[col].fillna("__NA__")).sum())
        if changed:
            details.append({"operation": "Trim surrounding whitespace", "affected_records": changed, "reason": f"Normalized text in column '{col}'."})

    # Parse year from date field; unknown/invalid values remain missing.
    df["year"] = df["date"].map(_extract_year).astype("Int64")
    missing_years = int(df["year"].isna().sum())
    details.append({"operation": "Extract year", "affected_records": len(df) - missing_years, "reason": f"Extracted a year from date metadata; {missing_years} records have no parseable year and remain missing."})
    df["decade"] = (df["year"] // 10 * 10).astype("Int64")

    # Only remove duplicate object IDs, a clear identifier. Do not deduplicate similar titles.
    ids = df["objectid"].fillna("").astype(str).str.strip()
    duplicate_mask = ids.ne("") & ids.duplicated(keep="first")
    duplicate_count = int(duplicate_mask.sum())
    if duplicate_count:
        df = df.loc[~duplicate_mask].copy()
    details.append({"operation": "Remove repeated object IDs", "affected_records": duplicate_count, "reason": "Only repeated non-empty objectid identifiers are removed; similar titles are retained."})
    details.append({"operation": "Preserve missing values", "affected_records": int(df.isna().sum().sum()), "reason": "Missing source fields are not filled with invented values."})
    df = df.reset_index(drop=True)
    details.append({"operation": "Record-count summary", "affected_records": original_count - len(df), "reason": f"Raw records: {original_count}; cleaned records: {len(df)}."})
    return df, details


def build_cleaning_report(raw_df: pd.DataFrame, clean_df: pd.DataFrame, details):
    """Create a report of missing values before and after cleaning plus operations."""
    raw_missing = int(raw_df.isna().sum().sum())
    clean_missing = int(clean_df.isna().sum().sum())
    rows = [
        {"operation": "Initial dataset", "affected_records": len(raw_df), "reason": f"Raw records before cleaning; missing cells: {raw_missing}."},
        *details,
        {"operation": "Final dataset", "affected_records": len(clean_df), "reason": f"Clean records after processing; missing cells: {clean_missing}."},
    ]
    return pd.DataFrame(rows, columns=["operation", "affected_records", "reason"])
