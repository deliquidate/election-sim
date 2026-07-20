import pandas as pd
from pathlib import Path

# constants
ONTARIO_CODE = 9

PARTIES = {
    1: "Liberal",
    2: "Conservative", 
    3: "NDP",
    5: "Green"
}


def filter_ontario(df):
    # validate column exists
    if 'cps21_province' not in df.columns:
        raise KeyError("Column 'cps21_province' not found in dataframe")
    
    # filter for ontario
    ontario = df[df['cps21_province'] == ONTARIO_CODE].copy()
    
    # validate we got results
    if len(ontario) == 0:
        raise ValueError(f"No rows found for Ontario (province code {ONTARIO_CODE})")
    
    return ontario


def build_transfer_matrix(df):
    # validate columns exist
    required_cols = ['cps21_votechoice', 'cps21_2nd_choice']
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise KeyError(f"Missing required columns: {missing}")
    
    # extract and clean
    transfer_data = df[required_cols].dropna()
    
    # validate we have data
    if len(transfer_data) == 0:
        raise ValueError("No complete vote choice data found after dropping NaN values")
    
    # build crosstab with row normalization
    matrix = pd.crosstab(
        transfer_data['cps21_votechoice'],
        transfer_data['cps21_2nd_choice'],
        normalize='index'
    )
    
    return matrix


def clean_transfer_matrix(matrix):
    # validate input is a dataframe
    if not isinstance(matrix, pd.DataFrame):
        raise TypeError(f"Expected pandas DataFrame, got {type(matrix)}")
    
    # rename indices and columns using PARTIES mapping
    matrix = matrix.rename(index=PARTIES, columns=PARTIES)
    
    # define parties to keep
    parties_to_keep = ["Liberal", "Conservative", "NDP", "Green"]
    
    # validate that all parties exist in the matrix
    missing_index = [p for p in parties_to_keep if p not in matrix.index]
    missing_cols = [p for p in parties_to_keep if p not in matrix.columns]
    
    if missing_index:
        raise ValueError(f"Missing parties in matrix index: {missing_index}")
    if missing_cols:
        raise ValueError(f"Missing parties in matrix columns: {missing_cols}")
    
    # filter to keep only main parties
    matrix = matrix.loc[parties_to_keep, parties_to_keep]
    
    # renormalize rows to sum to 1
    matrix = matrix.div(matrix.sum(axis=1), axis=0)
    
    # reorder to canonical party order
    party_order = ["Liberal", "Conservative", "NDP", "Green"]
    matrix = matrix.reindex(index=party_order, columns=party_order)
    
    return matrix


def save_transfer_matrix(matrix, filename='transfer_matrix.csv'):
    # validate input
    if not isinstance(matrix, pd.DataFrame):
        raise TypeError(f"Expected pandas DataFrame, got {type(matrix)}")
    
    # validate matrix rows sum to approximately 1.0
    row_sums = matrix.sum(axis=1)
    if not all(abs(row_sums - 1.0) < 0.01):
        raise ValueError(f"Matrix rows do not sum to 1.0: {row_sums.to_dict()}")
    
    # construct output path
    output_dir = Path(__file__).parent.parent / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / filename
    
    # save to csv
    matrix.to_csv(output_path)
    
    # validate file was created
    if not output_path.exists():
        raise IOError(f"Failed to create file at {output_path}")
    
    return output_path
