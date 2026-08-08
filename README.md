# Kitchener Centre 2025 Election Simulation

**What if the 2025 Kitchener Centre federal election had used instant-runoff
voting (IRV) instead of first-past-the-post? And how close was the seat really —
could strategic voting have changed the outcome?**

In the actual 2025 election, Green incumbent **Mike Morrice lost his Kitchener
Centre seat to Kelly DeRidder (Conservative) by just 375 votes** — 20,234 to
19,859, ahead of Brian Adeba (Liberal, 17,292) and Heather Zaleski (NDP, 1,157).
This project uses a Monte Carlo simulation built on Canadian Election Study
(CES) 2021 second-preference data to answer two questions.

## Key findings

| Question | Answer |
|---|---|
| Would IRV have changed the winner? | **No.** Under observed 2021 preferences, Conservative wins ~100% of simulated IRV elections. |
| How close was the FPTP race really? | **375 votes.** A shift of ~380 Liberal voters (2.2%) to Green would have flipped the seat. |
| How much harder is that under IRV? | **~5.6× harder** — 12.3% of Liberal voters (~2,120) because Liberal second choices flow to NDP, not Green. |
| Was the required shift plausible? | **Yes.** 33% of Ontario Liberal voters rated Green ≥70 on the CES feeling thermometer — 2.7× the tipping point. |

## Question 1: Would ranked-choice voting have changed the winner?

The 2021 transfer matrix is decisive: **71% of Liberal second choices go to the
NDP** — not to Green (8%). In the simulation the NDP (1,157 votes) is eliminated
first, so when the Liberal is eliminated, most of those ballots' next preference
is already gone, and they exhaust. Green never collects enough of the
progressive transfer to overtake the Conservative.

![IRV vote flow](outputs/irv_flow.png)

This is the counterintuitive finding: **switching the voting system alone would
not have changed the result.** The problem was not the ballot, but which party
progressive voters put first.

## Question 2: How many voters needed to switch to Green?

The simulation reassigns a percentage of Liberal voters to Green (retaining
Liberal second-choice behaviour — they are Liberal leaners whose true first
choice was Green) and re-runs the full simulation at each level.

Under FPTP the seat was razor-thin: Green needed only to *exceed* the
Conservative total, so a shift of roughly **2.2% of Liberal voters (~380
people)** flips the result. The interpolation is sharp — 0% shift loses every
time, 3% wins every time.

Under IRV the same switch is far less effective. The transition is sharp there
too: at 12% Green wins 22% of IRV runs; at 12.5% it wins 77%. The interpolated
IRV tipping point is **12.3%**, or roughly 2,120 voters.

![Threshold analysis](outputs/threshold_liberal_to_green.png)

The NDP ceiling is too low to matter: even if **all** 1,157 NDP voters switched
to Green, the IRV result never flips (though under FPTP it would have).

![NDP vs Liberal threshold comparison](outputs/threshold_comparison.png)

## What this means

Two separate conclusions fall out of the simulation:

1. **The electoral system was not the cause.** Under observed 2021 preferences,
   Conservative wins under IRV just as it did under FPTP.
2. **Persuasion was within reach.** The actual gap was 375 votes. Under FPTP,
   roughly 380 Liberal voters (~2.2%) voting Green as a strategic first choice
   would have flipped the seat — well within what door-knocking and a credible
   strategic-vote pitch could plausibly move, given that a third of Ontario
   Liberal voters already rated Green favourably.

## How it works

1. **Build a transfer matrix** from CES 2021 Ontario respondents: cross-tabulate
   first vs. second choice across the four main parties, normalize to
   probabilities.
2. **Generate synthetic electorates**: aggregate by ballot type (12 unique
   first→second pairs) instead of simulating ~58k individuals — ~244× faster.
3. **Run a 10,000-iteration Monte Carlo** under both FPTP and IRV, with fixed
   seeds for reproducibility.
4. **Sweep the threshold** at coarse (3%) then fine (0.5%) resolution around the
   tipping point, with Wilson confidence intervals on every win rate.

Full detail in [`docs/methodology.md`](docs/methodology.md).

## Repository layout

```
data/raw/          CES 2021 survey (.tab/.dta) + Kitchener Centre 2025 results
data/processed/    transfer matrix, threshold results, metadata
src/               preprocessing, simulation, visualization modules
scripts/           fetch_ces.py (data download), run_all.py (reproduce everything)
notebooks/         01 data + transfer matrix, 02 simulation, 03 threshold analysis
outputs/           rendered figures
```

## Reproduce it

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# one command: baseline simulation + all figures
.venv/bin/python scripts/run_all.py

# or step through the notebooks (requires the CES data, see below)
.venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

The notebooks walk through the full pipeline step by step; `_build_notebooks.py`
regenerates them from source.

## Data sources & limitations

- **2025 Kitchener Centre results** (Elections Canada), via
  `data/raw/kitchener_centre_2025.csv`.
- **Canadian Election Study 2021**, Ontario respondents (n = 5,723).
  The survey is public but not redistributed here; `scripts/fetch_ces.py`
  downloads the v2.0 dataset (Harvard Dataverse,
  [DOI 10.7910/DVN/XBZHKC](https://doi.org/10.7910/DVN/XBZHKC)). If you
  already have `2021_CES_v2.dta`, just drop it in `data/raw/`. Please cite:
  Stephenson, Harell, Rubenson & Loewen (2022), "2021 Canadian Election Study".
- Key limitations: CES 2021 pre-dates Morrice's 2025 Green breakthrough;
  preferences may have shifted. We model sincere, first-and-second-choice
  ballots only, using Ontario-wide (not riding-level) second preferences.

See the full discussion in [`docs/methodology.md`](docs/methodology.md).
