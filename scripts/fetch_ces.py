#!/usr/bin/env python3
"""
Download the Canadian Election Study 2021 v2.0 dataset into data/raw/.

Source: Harvard Dataverse, "2021 Canadian Election Study (CES)"
DOI 10.7910/DVN/XBZHKC (file "2021 Canadian Election Study v2.0.tab").

The dataset is public but redistributing it is discouraged, so it is not
committed to the repository. Run this once before executing the notebooks
if you do not already have a local copy.
"""

import urllib.request
from pathlib import Path

FILE_ID = 7517836
URL = f"https://dataverse.harvard.edu/api/access/datafile/{FILE_ID}"
DOI = "10.7910/DVN/XBZHKC"
DEST = Path(__file__).resolve().parent.parent / "data" / "raw" / "2021_CES_v2.tab"

REQUIRED_COLUMNS = ["cps21_province", "cps21_votechoice", "cps21_2nd_choice"]


def main():
    print(f"downloading ces 2021 v2.0 (harvard dataverse, doi:{DOI})...")
    print(f"  {URL}")
    DEST.parent.mkdir(parents=True, exist_ok=True)

    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
    )
    with urllib.request.urlopen(request) as response, open(DEST, "wb") as out:
        out.write(response.read())

    print(f"  saved to {DEST} ({DEST.stat().st_size:,} bytes)")

    import pandas as pd

    df = pd.read_csv(DEST, sep="\t", nrows=5, low_memory=False)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        print(f"ERROR: downloaded file is missing required columns: {missing}")
        raise SystemExit(1)

    print(f"ok: required columns present ({', '.join(REQUIRED_COLUMNS)})")
    print("the loader accepts either this .tab file or a 2021_CES_v2.dta "
          "placed in data/raw/")


if __name__ == "__main__":
    main()
