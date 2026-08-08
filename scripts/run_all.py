#!/usr/bin/env python3
"""
Reproduce the full analysis and regenerate every figure in outputs/.

Steps:
1. build the transfer matrix heatmap from the committed transfer matrix
2. run a deterministic (seed 42) IRV election (reported, sankey is a
   hand-annotated asset and is not regenerated)
3. run the 10,000-iteration Monte Carlo baseline under FPTP and IRV
4. draw the threshold comparison from the committed threshold results
   (threshold_liberal_to_green.png is a hand-annotated asset and is not
   overwritten)

The threshold sweep itself is not re-run here (results are committed);
see run_threshold_sweep() in src.simulation if you want to redo it.
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.simulation import (ELECTION_RESULTS, generate_ballot_counts,
                            load_transfer_matrix, run_simulation, simulate_irv)
from src.visualization import (plot_margin_distribution,
                               plot_threshold_comparison,
                               plot_transfer_matrix_heatmap, save_plot)

OUTPUTS = ROOT / "outputs"
PROCESSED = ROOT / "data" / "processed"


def main():
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    transfer_matrix = load_transfer_matrix()
    save_plot(plot_transfer_matrix_heatmap(transfer_matrix)[0],
              str(OUTPUTS / "transfer_matrix_heatmap.png"))

    ballot_counts = generate_ballot_counts(ELECTION_RESULTS, transfer_matrix, seed=42)
    irv = simulate_irv(ballot_counts, ELECTION_RESULTS)
    print(f"deterministic irv: {irv.winner} wins, "
          f"elimination order: {' -> '.join(irv.eliminated_order)}, "
          f"{irv.exhausted_ballots:,} exhausted")

    results = run_simulation(n_iterations=10000, base_seed=42)
    save_plot(plot_margin_distribution(results)[0],
              str(OUTPUTS / "margin_distribution.png"))

    threshold = pd.read_csv(PROCESSED / "threshold_results.csv")
    save_plot(plot_threshold_comparison(threshold)[0],
              str(OUTPUTS / "threshold_comparison.png"))

    print("figures written to outputs/")
    print("note: irv_flow.png and threshold_liberal_to_green.png are "
          "hand-annotated presentation assets and are not overwritten.")


if __name__ == "__main__":
    main()
