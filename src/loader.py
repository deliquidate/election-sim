import pandas as pd
from pathlib import Path


def get_data_path():
    return Path(__file__).parent.parent / "data"


def load_ces():
    # loads CES 2021 survey data (.dta or .tab from scripts/fetch_ces.py)
    raw_dir = get_data_path() / "raw"
    dta_path = raw_dir / "2021_CES_v2.dta"
    tab_path = raw_dir / "2021_CES_v2.tab"

    if dta_path.exists():
        # stata file has duplicate category labels, so skip converting them
        df = pd.read_stata(dta_path, convert_categoricals=False)
        source = dta_path.name
    elif tab_path.exists():
        df = pd.read_csv(tab_path, sep="\t", low_memory=False)
        source = tab_path.name
    else:
        raise FileNotFoundError(
            f"CES data not found. Expected {dta_path} or {tab_path}. "
            "Run scripts/fetch_ces.py to download it."
        )

    print(f"Loaded CES data from {source}: {len(df)} rows, {len(df.columns)} columns")

    return df


def load_election_results():
    # loads kitchener centre 2025 results
    data_path = get_data_path() / "raw" / "kitchener_centre_2025.csv"
    
    if not data_path.exists():
        raise FileNotFoundError(f"Election results not found at {data_path}")
    
    df = pd.read_csv(data_path)
    
    print(f"Loaded election results: {len(df)} candidates")
    print(f"Total votes: {df['Votes'].sum():,}")
    
    return df


def load_all_data():
    # loads everything we need
    ces = load_ces()
    results = load_election_results()
    
    return ces, results
