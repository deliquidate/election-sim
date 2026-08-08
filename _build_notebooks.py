import json
import uuid
from pathlib import Path


def md(text):
    lines = text.strip().split('\n')
    return {'cell_type': 'markdown', 'id': uuid.uuid4().hex, 'metadata': {},
            'source': [l + '\n' if not l.endswith('\n') else l for l in lines]}


def code(text):
    lines = text.strip().split('\n')
    return {'cell_type': 'code', 'execution_count': None, 'id': uuid.uuid4().hex,
            'metadata': {}, 'outputs': [],
            'source': [l + '\n' if not l.endswith('\n') else l for l in lines]}


def nb(cells):
    return {
        'cells': cells,
        'metadata': {
            'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
            'language_info': {'name': 'python', 'version': '3.12.3'},
        },
        'nbformat': 4, 'nbformat_minor': 5
    }


n01 = nb([
    md("""# Data Exploration & Transfer Matrix

This notebook loads the CES 2021 survey data and Kitchener Centre 2025
election results, then constructs the second-preference transfer matrix
used by the simulation."""),
    code("""import sys
sys.path.append('..')
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.loader import load_ces, load_election_results
from src.preprocess import filter_ontario, build_transfer_matrix, clean_transfer_matrix
from src.visualization import plot_transfer_matrix_heatmap, save_plot"""),
    md("""## CES 2021 Survey Data

The Canadian Election Study is a large-scale survey of voter preferences.
We use the `cps21_votechoice` (first preference) and `cps21_2nd_choice`
(second preference) to estimate how voters would rank the parties."""),
    code("""ces = load_ces()
print(f'rows: {len(ces)}, cols: {len(ces.columns)}')"""),
    md("""## Filter for Ontario

The Kitchener Centre riding is in Ontario, so we restrict to Ontario respondents."""),
    code("""ontario = filter_ontario(ces)
print(f'ontario respondents: {len(ontario)}')"""),
    md("""## Build Transfer Matrix

Cross-tabulate first choice vs second choice, then normalize rows to get probabilities."""),
    code("""matrix = build_transfer_matrix(ontario)
matrix"""),
    md("""## Clean Matrix

Rename numeric codes to party names, keep only the 4 main parties, renormalize."""),
    code("""cleaned = clean_transfer_matrix(matrix)
cleaned.index.name = None
cleaned.columns.name = None
cleaned"""),
    md("""## Transfer Matrix Heatmap"""),
    code("""fig, _ = plot_transfer_matrix_heatmap(cleaned)
save_plot(fig, 'transfer_matrix_heatmap_notebook.png')
from IPython.display import Image
display(Image(filename='../outputs/transfer_matrix_heatmap_notebook.png'))"""),
    md("""### Key Transfers

- **Liberal to NDP: 71.3%** -- most Liberal voters prefer NDP as second choice
- **NDP to Liberal: 65.0%** -- reciprocal progressive preference
- **Conservative to NDP: 48.5%** -- Conservative second choices spread evenly
- **Liberal to Conservative: 20.6%** -- some Liberal voters prefer Conservative

Validated by the Three Ontario Votes study (2011), which found 67%
of Liberal voters ranked NDP second (close to our 71.3%)."""),
    md("""## Kitchener Centre 2025 Results"""),
    code("""results = load_election_results()
results"""),
    md("""### Vote Totals Used in Simulation"""),
    code("""from src.simulation import ELECTION_RESULTS
for party, votes in ELECTION_RESULTS.items():
    print(f'{party:15s} {votes:>6,}')"""),
    md("""## Summary

The transfer matrix captures how voters would rank the parties under IRV.
Liberal second preferences flow overwhelmingly to NDP (71%), not to Green
(8%). This shapes the IRV outcome explored in the next notebook."""),
])

n02 = nb([
    md("""# Monte Carlo Simulation

This notebook runs the baseline simulation: 10,000 synthetic electorates
drawn from the CES transfer matrix, under both FPTP and IRV."""),
    code("""import sys
sys.path.append('..')
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.simulation import (load_transfer_matrix, generate_ballot_counts,
                            simulate_irv, run_simulation, ELECTION_RESULTS)
from src.visualization import plot_margin_distribution, save_plot"""),
    md("""## Simulation Approach

Ballot-count aggregation: instead of simulating 58,542 individual voters,
we aggregate by ballot type. With 4 parties there are 12 unique ballot
types (first + second choice). This makes Monte Carlo practical:
~244x faster than individual-voter simulation."""),
    code("""transfer_matrix = load_transfer_matrix()
transfer_matrix"""),
    md("""## How Ballot-Count Aggregation Works

For each party, sample second choices from the transfer matrix using
numpy, then aggregate by (first, second) pair."""),
    code("""ballot_counts = generate_ballot_counts(ELECTION_RESULTS, transfer_matrix, seed=42)
print(f'ballot types: {len(ballot_counts)}')
for (first, second), count in sorted(ballot_counts.items(), key=lambda x: -x[1])[:6]:
    print(f'  {first:15s} -> {second:15s}: {count:>6,}')"""),
    md("""## Baseline: 10,000 Iterations

Each iteration reshuffles second choices randomly from the transfer matrix.
Both FPTP and IRV are simulated on the same electorate."""),
    code("""df = run_simulation(n_iterations=10000, base_seed=42)"""),
    md("""### Results"""),
    code("""print('winner frequencies:')
print(df['winner'].value_counts())
print()
print('by system:')
print(df.groupby('system')['winner'].value_counts().unstack(fill_value=0))"""),
    md("""### Key Finding

**Conservative wins 100% under both FPTP and IRV.** Under observed CES
preferences, switching from FPTP to IRV would not have changed the outcome."""),
    md("""## Why Does Conservative Win Under IRV?

1. **NDP eliminated first** (1,157 votes). Their votes transfer mostly
   to Liberal (65%) and Green (24%).
2. **Liberal eliminated second**. Their votes transfer mostly to NDP (71%),
   but NDP is already gone -- those ballots exhaust. Only 21% go to
   Conservative and 8% to Green.
3. **Conservative vs Green**: Conservative receives more of the Liberal
   transfers than Green, securing the win.

The progressive vote is split: Liberal and NDP voters prefer each other,
but neither prefers Green strongly enough to overcome the Conservative advantage."""),
    code("""bc = generate_ballot_counts(ELECTION_RESULTS, transfer_matrix, seed=42)
irv = simulate_irv(bc, ELECTION_RESULTS)
print(f'elimination order: {' -> '.join(irv.eliminated_order)}')
print(f'final: {irv.winner} ({irv.margin:,} vote margin)')
print(f'exhausted ballots: {irv.exhausted_ballots:,}')"""),
    md("""### IRV Vote Flow"""),
    code("""from IPython.display import Image
display(Image(filename='../outputs/irv_flow.png'))"""),
    md("""### Margin Distribution"""),
    code("""fig, _ = plot_margin_distribution(df)
save_plot(fig, 'margin_distribution_notebook.png')
plt.show()"""),
    md("""## Summary

Conservative wins 100% under both systems. The next notebook tests:
what if Liberal voters had voted Green instead?"""),
])

n03 = nb([
    md("""# Threshold Analysis

This notebook tests the counterfactual behind the 2025 result: how many
progressive voters would have needed to switch their first choice to Green
to flip the seat? The analysis is run under both first-past-the-post (the
system actually used) and instant-runoff voting."""),
    code("""import sys
sys.path.append('..')
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.simulation import ELECTION_RESULTS, detect_tipping_point
from src.visualization import plot_threshold_comparison, save_plot"""),
    md("""## The Question

Mike Morrice lost Kitchener Centre by just **375 votes**. His own post-mortem
was about persuasion: if more progressive voters had been convinced that Green
was a strategic choice, the seat could have flipped.

We test this by reassigning X% of Liberal voters to Green as first choice.
Shifted voters retain the Liberal second-choice distribution (they are Liberal
leaners whose true first choice is Green). We measure the green win rate under
both FPTP and IRV as X increases."""),
    code("""results = pd.read_csv('../data/processed/threshold_results.csv')
lib_results = results[results['source'] == 'Liberal'].copy()
ndp_results = results[results['source'] == 'NDP'].copy()"""),
    md("""## Liberal to Green Threshold"""),
    code("""from IPython.display import Image
display(Image(filename='../outputs/threshold_liberal_to_green.png'))"""),
    md("""### Tipping Points: FPTP vs IRV

Two numbers matter. Under **FPTP** (the system actually used), Green only needs
to *exceed* the Conservative total. The raw gap was 375 votes, so the
deterministic tipping point is 376 Liberal voters — about **2.2%** of Liberal
voters. The Monte Carlo brackets this: at 0% shift Green never wins; at 3% it
wins every time.

Under **IRV** the same switch is far less effective, because Liberal second
choices flow to NDP (71%) rather than Green (8%)."""),
    code("""gap = ELECTION_RESULTS['Conservative'] - ELECTION_RESULTS['Green']
shift_needed = gap + 1
fptp_pct = shift_needed / ELECTION_RESULTS['Liberal'] * 100
print(f'fptp: green trails by {gap:,} votes')
print(f'fptp tipping: {shift_needed:,} liberal voters -> {fptp_pct:.1f}% of liberal vote')

tipping_irv = detect_tipping_point(lib_results)
print()
print(f'irv tipping point: {tipping_irv:.1f}%')
print(f'that is about {int(tipping_irv * ELECTION_RESULTS["Liberal"] / 100):,} voters')"""),
    md("""### The Sharp Transition (IRV)

At 12% shift, Green wins IRV only 23% of the time. At 12.5%, Green wins 77%
of the time. The transition is very sharp.

The interpolated IRV tipping point is **12.3%** of Liberal voters — roughly
2,120 people, or about **5.6x** the FPTP tipping point. Switching the system
alone would not have helped Green; the persuasion had to change voters' *first*
choice."""),
    md("""## Comparison to CES Feeling Thermometer

The CES asks respondents to rate each party 0-100. **33% of Ontario
Liberal voters rated Green at 70 or higher.** This provides an empirical
upper bound for the plausible shift."""),
    code("""ces_benchmark = 33
print(f'ces benchmark: {ces_benchmark}%')
print(f'fptp tipping: {fptp_pct:.1f}%')
print(f'irv tipping: {tipping_irv:.1f}%')
print()
print(f'benchmark vs fptp tipping: {ces_benchmark / fptp_pct:.1f}x')
print(f'benchmark vs irv tipping: {ces_benchmark / tipping_irv:.1f}x')"""),
    md("""## NDP to Green Shift"""),
    code("""tipping_ndp = detect_tipping_point(ndp_results)
print(f'ndp to green irv tipping point: {tipping_ndp}')
print()
print('ndp to green results:')
print(ndp_results[['pct', 'shift_count', 'fptp_green_win', 'irv_green_win']].to_string(index=False))"""),
    md("""### NDP Analysis

Under IRV, even if **all** 1,157 NDP voters switched to Green, Green never
wins — the NDP ceiling is too low (6.7% of Green's vote total). Under FPTP it
is a different story: the deterministic tipping point is roughly 33% of NDP
voters (~380 people), since Green still only needs to exceed the Conservative
total."""),
    md("""## Comparison Plot"""),
    code("""fig, _ = plot_threshold_comparison(results)
save_plot(fig, 'threshold_comparison_notebook.png')
plt.show()"""),
    md("""## Conclusion

**1. The electoral system was not the cause.** Under observed 2021 preferences,
Conservative wins under IRV just as it did under FPTP. Vote splitting alone did
not produce a different outcome, and changing the ballot would not have helped.

**2. Persuasion was within reach.** The actual gap was 375 votes. Under FPTP,
roughly **380 Liberal voters (~2.2%)** voting Green as a strategic first choice
would have flipped the seat. The CES feeling thermometer data suggests this was
plausible: 33% of Ontario Liberal voters already rated Green at 70 or higher —
roughly 15x the number the FPTP tipping point requires.

The candidate's argument is **conditionally supported** — not that the system
was at fault, but that with a better strategic-vote pitch, enough progressive
voters could plausibly have switched to change the outcome."""),
    md("""## Limitations

1. **CES 2021 data** predates Morrice's 2025 Green breakthrough.
2. **Sincere voting assumption**: we model honest ranking. Real IRV
   voters may vote strategically.
3. **Second-choice only**: full ranked ballots include third/fourth choices.
4. **Ontario-level data**: no riding-level second preferences.
5. **Transfer matrix uncertainty**: the matrix itself has sampling error."""),
])

outdir = Path('notebooks')
for name, content in [('01_data.ipynb', n01), ('02_simulation.ipynb', n02), ('03_analysis.ipynb', n03)]:
    path = outdir / name
    path.write_text(json.dumps(content, indent=1))
    print(f'{name}: written')
