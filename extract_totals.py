#!/usr/bin/env python3
"""
Extract vote totals from detailed polling data.
"""

import pandas as pd

# Read the detailed format
df = pd.read_csv('data/raw/format-1.csv')

# Get candidate columns (columns 5-11 based on the structure)
candidate_cols = ['Brian Adeba', 'Kelly DeRidder', 'Margaretha Dyck', 
                  'Mike Morrice', 'Ellen Papenburg', 'Wasai Rahimi', 'Heather Zaleski']

# Convert to numeric, coercing errors (like "Combined with..." text) to NaN
for col in candidate_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Sum votes for each candidate (NaN values are ignored)
totals = {}
for col in candidate_cols:
    totals[col] = df[col].sum()

# Create simple totals dataframe
totals_df = pd.DataFrame([
    {'Candidate': candidate, 'Votes': int(votes)} 
    for candidate, votes in totals.items()
])

# Sort by votes descending
totals_df = totals_df.sort_values('Votes', ascending=False).reset_index(drop=True)

# Save to new file
totals_df.to_csv('data/raw/kitchener_centre_2025.csv', index=False)

print("Vote totals extracted:")
print(totals_df)
print(f"\nTotal votes cast: {totals_df['Votes'].sum():,}")
