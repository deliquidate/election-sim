import pandas as pd
from pathlib import Path


def get_data_path():
    return Path(__file__).parent.parent / "data"


def load_ces():
    # loads CES 2021 survey data
    data_path = get_data_path() / "raw" / "2021_CES_v2.dta"
    
    if not data_path.exists():
        raise FileNotFoundError(f"CES data file not found at {data_path}")
    
    # stata file has duplicate category labels, so skip converting them
    df = pd.read_stata(data_path, convert_categoricals=False)
    
    print(f"Loaded CES data: {len(df)} rows, {len(df.columns)} columns")
    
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
