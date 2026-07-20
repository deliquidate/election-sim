import pandas as pd
import numpy as np
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List

# actual 2025 election results (excluding 542 fringe party votes)
ELECTION_RESULTS = {
    'Conservative': 20234,
    'Green': 19859,
    'Liberal': 17292,
    'NDP': 1157
}

PARTIES = ['Liberal', 'Conservative', 'NDP', 'Green']


@dataclass
class SimulationResult:
    """
    records outcome of one simulation
    
    attributes:
        iteration: which run (1-10000)
        system: 'fptp' or 'irv'
        winner: which party won
        vote_counts: final votes per party
        margin: votes between 1st and 2nd place
        eliminated_order: who got eliminated when (irv only)
        exhausted_ballots: voters whose preferences ran out
        transfer_flows: vote movements for sankey diagram
    """
    iteration: int
    system: str
    winner: str
    vote_counts: Dict[str, int]
    margin: int
    eliminated_order: List[str]
    exhausted_ballots: int
    transfer_flows: Dict[str, Dict[str, int]]


def load_transfer_matrix():
    """
    loads the preprocessed transfer probability matrix
    
    returns: dataframe with transfer probabilities
    raises: error if file missing or invalid
    """
    # get path to processed data
    data_path = Path(__file__).parent.parent / "data" / "processed" / "transfer_matrix.csv"
    
    # validate file exists
    if not data_path.exists():
        raise FileNotFoundError(f"transfer matrix not found at {data_path}")
    
    # load matrix
    matrix = pd.read_csv(data_path, index_col=0)
    
    # validate structure
    if matrix.shape != (4, 4):
        raise ValueError(f"transfer matrix must be 4x4, got {matrix.shape}")
    
    # validate parties present
    for party in PARTIES:
        if party not in matrix.index:
            raise ValueError(f"missing party in matrix index: {party}")
        if party not in matrix.columns:
            raise ValueError(f"missing party in matrix columns: {party}")
    
    # validate rows sum to approximately 1.0 (probabilities)
    row_sums = matrix.sum(axis=1)
    if not all(abs(row_sums - 1.0) < 0.01):
        raise ValueError(f"matrix rows must sum to 1.0, got: {row_sums.to_dict()}")
    
    # validate no negative probabilities
    if (matrix < 0).any().any():
        raise ValueError("matrix contains negative probabilities")
    
    return matrix


def generate_ballot_counts(election_results, transfer_matrix, seed=None, vote_shifts=None):
    if seed is not None:
        np.random.seed(seed)

    ballot_counts = {}

    for party, total_votes in election_results.items():
        shift_out_count = 0
        shifts_from_this = {}
        if vote_shifts and party in vote_shifts:
            for target, count in vote_shifts[party].items():
                effective = min(count, total_votes - shift_out_count)
                shifts_from_this[target] = effective
                shift_out_count += effective

        stay_count = total_votes - shift_out_count
        if stay_count > 0:
            probs = transfer_matrix.loc[party]
            second_choices = np.random.choice(probs.index, size=stay_count, p=probs.values)
            unique, counts = np.unique(second_choices, return_counts=True)
            for second, count in zip(unique, counts):
                ballot = (party, second)
                ballot_counts[ballot] = ballot_counts.get(ballot, 0) + count

        for target, shift_count in shifts_from_this.items():
            if shift_count > 0:
                probs = transfer_matrix.loc[party]
                second_choices = np.random.choice(probs.index, size=shift_count, p=probs.values)
                unique, counts = np.unique(second_choices, return_counts=True)
                for second, count in zip(unique, counts):
                    ballot = (target, second)
                    ballot_counts[ballot] = ballot_counts.get(ballot, 0) + count

    return ballot_counts


def simulate_fptp(ballot_counts):
    """
    simulates first-past-the-post (count first choices only)
    
    args: dict of ballot_counts
    returns: simulationresult with fptp outcome
    """
    # count first choice votes
    vote_counts = {}
    for (first, second), count in ballot_counts.items():
        vote_counts[first] = vote_counts.get(first, 0) + count
    
    # find winner
    winner = max(vote_counts, key=vote_counts.get)
    
    # calculate margin
    sorted_counts = sorted(vote_counts.values(), reverse=True)
    margin = sorted_counts[0] - sorted_counts[1]
    
    return SimulationResult(
        iteration=0,
        system='fptp',
        winner=winner,
        vote_counts=vote_counts,
        margin=margin,
        eliminated_order=[],
        exhausted_ballots=0,
        transfer_flows={}
    )


def simulate_irv(ballot_counts, original_results):
    """
    simulates instant runoff voting using aggregated ballot counts
    
    operates on ~12 unique ballot types instead of 58k voters
    
    args:
        ballot_counts: dict of (first, second) -> count
        original_results: fptp totals for tie-breaking
    
    returns: simulationresult with irv outcome
    """
    # track active ballot counts (not yet exhausted)
    active_counts = ballot_counts.copy()
    exhausted_total = 0
    
    # track who's still in race
    remaining_candidates = set(PARTIES)
    
    # track elimination order
    eliminated_order = []
    
    # track vote transfers for sankey
    transfer_flows = {}
    
    # elimination rounds
    while len(remaining_candidates) > 1:
        # count votes for each remaining candidate
        vote_counts = {party: 0 for party in remaining_candidates}
        
        for (first, second), count in active_counts.items():
            # which candidate does this ballot type currently support?
            if first in remaining_candidates:
                vote_counts[first] += count
            elif second in remaining_candidates:
                vote_counts[second] += count
            # else: both eliminated, ballot exhausted (counted below)
        
        # check for majority winner (>50% of active votes)
        total_active = sum(vote_counts.values())
        
        if total_active == 0:
            # all ballots exhausted, shouldn't happen but handle it
            break
        
        for candidate, votes in vote_counts.items():
            if votes > total_active / 2:
                # winner found!
                margin = _calculate_margin(vote_counts)
                
                return SimulationResult(
                    iteration=0,
                    system='irv',
                    winner=candidate,
                    vote_counts=vote_counts,
                    margin=margin,
                    eliminated_order=eliminated_order,
                    exhausted_ballots=exhausted_total,
                    transfer_flows=transfer_flows
                )
        
        # no majority, eliminate lowest candidate
        loser = _find_candidate_to_eliminate(vote_counts, original_results)
        eliminated_order.append(loser)
        remaining_candidates.remove(loser)
        
        # transfer votes by ballot type
        transfers = {}
        new_active_counts = {}
        
        for (first, second), count in active_counts.items():
            # determine current preference before elimination
            if first in remaining_candidates | {loser}:
                current = first
            elif second in remaining_candidates | {loser}:
                current = second
            else:
                current = None  # already exhausted
            
            if current == loser:
                # this ballot type is affected by elimination
                # try to transfer to next available preference
                next_pref = None
                
                if first == loser:
                    # first choice eliminated, try second
                    if second in remaining_candidates:
                        next_pref = second
                elif second == loser:
                    # second choice eliminated, but first already gone
                    # (first was eliminated earlier)
                    next_pref = None
                
                if next_pref:
                    # successful transfer
                    transfers[next_pref] = transfers.get(next_pref, 0) + count
                    new_active_counts[(first, second)] = count
                else:
                    # can't transfer, ballot exhausted
                    exhausted_total += count
                    transfers['exhausted'] = transfers.get('exhausted', 0) + count
            else:
                # ballot not affected by this elimination, stays active
                new_active_counts[(first, second)] = count
        
        active_counts = new_active_counts
        transfer_flows[loser] = transfers
    
    # only one candidate remains (or all exhausted)
    if remaining_candidates:
        final_winner = list(remaining_candidates)[0]
        # recalculate final vote counts
        vote_counts = {party: 0 for party in remaining_candidates}
        for (first, second), count in active_counts.items():
            if first in remaining_candidates:
                vote_counts[first] += count
            elif second in remaining_candidates:
                vote_counts[second] += count
    else:
        # shouldn't happen, but handle gracefully
        final_winner = eliminated_order[-1] if eliminated_order else 'none'
        vote_counts = {}
    
    return SimulationResult(
        iteration=0,
        system='irv',
        winner=final_winner,
        vote_counts=vote_counts,
        margin=0,
        eliminated_order=eliminated_order,
        exhausted_ballots=exhausted_total,
        transfer_flows=transfer_flows
    )


def _find_candidate_to_eliminate(vote_counts, original_results):
    """
    finds candidate with fewest votes
    tie-breaking: use original fptp vote totals
    """
    min_votes = min(vote_counts.values())
    tied_candidates = [c for c, v in vote_counts.items() if v == min_votes]
    
    if len(tied_candidates) == 1:
        return tied_candidates[0]
    
    # tie-break: eliminate whoever had fewer votes originally
    return min(tied_candidates, key=lambda c: original_results[c])


def _calculate_margin(vote_counts):
    """calculates vote margin between winner and runner-up"""
    if len(vote_counts) < 2:
        return 0
    
    sorted_counts = sorted(vote_counts.values(), reverse=True)
    return sorted_counts[0] - sorted_counts[1]


def run_simulation(n_iterations=10000, base_seed=42, systems=['fptp', 'irv']):
    """
    runs full monte carlo simulation
    
    generates n_iterations synthetic electorates and simulates under both systems
    
    args:
        n_iterations: number of simulations to run
        base_seed: starting random seed for reproducibility
        systems: electoral systems to simulate (fptp and/or irv)
    
    returns: pandas dataframe with all results
    """
    print(f"loading transfer matrix...")
    transfer_matrix = load_transfer_matrix()
    
    print(f"running {n_iterations:,} iterations...")
    print()
    
    all_results = []
    
    for i in range(1, n_iterations + 1):
        # iteration-specific seed
        seed = base_seed + i if base_seed is not None else None
        
        # generate ballot counts for this iteration
        ballot_counts = generate_ballot_counts(ELECTION_RESULTS, transfer_matrix, seed)
        
        # simulate each electoral system
        if 'fptp' in systems:
            fptp_result = simulate_fptp(ballot_counts)
            fptp_result.iteration = i
            all_results.append(fptp_result)
        
        if 'irv' in systems:
            irv_result = simulate_irv(ballot_counts, ELECTION_RESULTS)
            irv_result.iteration = i
            all_results.append(irv_result)
        
        # progress reporting every 1000 iterations
        if i % 1000 == 0:
            print(f"  completed {i:,}/{n_iterations:,} iterations...")
    
    print()
    print(f"simulation complete! generated {len(all_results):,} results.")
    
    # convert to dataframe for analysis
    df = _results_to_dataframe(all_results)
    
    return df


def _results_to_dataframe(results):
    """converts list of simulationresult objects to dataframe"""
    rows = []
    
    for result in results:
        row = {
            'iteration': result.iteration,
            'system': result.system,
            'winner': result.winner,
            'margin': result.margin,
            'exhausted_ballots': result.exhausted_ballots,
            'eliminated_order': ','.join(result.eliminated_order) if result.eliminated_order else ''
        }
        
        # add vote counts as separate columns
        for party in PARTIES:
            row[f'{party.lower()}_votes'] = result.vote_counts.get(party, 0)
        
        rows.append(row)
    
    return pd.DataFrame(rows)


def save_results(results_df, filename='simulation_results.csv'):
    output_dir = Path(__file__).parent.parent / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename
    results_df.to_csv(output_path, index=False)

    print(f"results saved to {output_path}")

    return output_path


def _pct_to_shift(pct, source, election_results):
    return int(np.ceil(election_results[source] * pct / 100))


def _detect_tipping_point(results, threshold=0.5):
    irv_rates = results['irv_green_win'].values
    pcts = results['pct'].values

    above = irv_rates >= threshold
    if not above.any():
        return None
    if above[0]:
        return 0.0

    for i in range(len(above) - 1):
        if above[i]:
            return float(pcts[i])
        if above[i + 1]:
            lo, hi = pcts[i], pcts[i + 1]
            rlo, rhi = irv_rates[i], irv_rates[i + 1]
            t = (threshold - rlo) / (rhi - rlo)
            return float(lo + t * (hi - lo))

    return None


def _wilson_ci(successes, trials, z=1.96):
    if trials == 0:
        return (0.0, 0.0)
    p = successes / trials
    denom = 1 + z**2 / trials
    centre = (p + z**2 / (2 * trials)) / denom
    margin = z * np.sqrt((p * (1 - p) + z**2 / (4 * trials)) / trials) / denom
    return (centre - margin, centre + margin)


def _run_one_pct(pct, source, target, n_iterations, base_seed):
    transfer_matrix = load_transfer_matrix()
    shift_count = _pct_to_shift(pct, source, ELECTION_RESULTS)
    vote_shifts = {source: {target: shift_count}}

    irv_green_wins = 0
    fptp_green_wins = 0

    for i in range(1, n_iterations + 1):
        seed = base_seed + i if base_seed is not None else None
        ballot_counts = generate_ballot_counts(
            ELECTION_RESULTS, transfer_matrix, seed, vote_shifts
        )

        fptp_result = simulate_fptp(ballot_counts)
        if fptp_result.winner == 'Green':
            fptp_green_wins += 1

        irv_result = simulate_irv(ballot_counts, ELECTION_RESULTS)
        if irv_result.winner == 'Green':
            irv_green_wins += 1

    fptp_rate = fptp_green_wins / n_iterations
    irv_rate = irv_green_wins / n_iterations
    fptp_ci = _wilson_ci(fptp_green_wins, n_iterations)
    irv_ci = _wilson_ci(irv_green_wins, n_iterations)

    return {
        'pct': pct,
        'source': source,
        'target': target,
        'shift_count': shift_count,
        'n_iterations': n_iterations,
        'fptp_green_win': fptp_rate,
        'fptp_ci_low': fptp_ci[0],
        'fptp_ci_high': fptp_ci[1],
        'fptp_green_wins': fptp_green_wins,
        'irv_green_win': irv_rate,
        'irv_ci_low': irv_ci[0],
        'irv_ci_high': irv_ci[1],
        'irv_green_wins': irv_green_wins,
    }


def run_threshold_scenarios(percentages, source='Liberal', target='Green',
                            n_iterations=10000, base_seed=42):
    print(f"threshold analysis: {source} -> {target}")
    print(f"  percentages: {percentages}")
    print(f"  iterations per scenario: {n_iterations:,}")
    print()

    rows = []
    for pct in percentages:
        row = _run_one_pct(pct, source, target, n_iterations, base_seed)
        rows.append(row)
        print(f"  {row['pct']:5.1f}% (shift {row['shift_count']:5d}): "
              f"fptp green = {row['fptp_green_win']:.3f}  "
              f"irv green = {row['irv_green_win']:.3f}")

    print()
    results = pd.DataFrame(rows)
    tipping = _detect_tipping_point(results)
    print(f"tipping point (irv): {'none' if tipping is None else f'{tipping:.1f}%'}")

    return results


def run_threshold_scenarios_parallel(percentages, source='Liberal', target='Green',
                                      n_iterations=10000, base_seed=42):
    from multiprocessing import Pool, cpu_count

    n_procs = cpu_count()
    print(f"threshold analysis: {source} -> {target} (parallel, {n_procs} processes)")
    print(f"  percentages: {percentages}")
    print(f"  iterations per scenario: {n_iterations:,}")
    print()

    args_list = [(pct, source, target, n_iterations, base_seed) for pct in percentages]

    with Pool(processes=n_procs) as pool:
        rows = pool.starmap(_run_one_pct, args_list)

    for row in rows:
        print(f"  {row['pct']:5.1f}% (shift {row['shift_count']:5d}): "
              f"fptp green = {row['fptp_green_win']:.3f}  "
              f"irv green = {row['irv_green_win']:.3f}")

    print()
    results = pd.DataFrame(rows)
    tipping = _detect_tipping_point(results)
    print(f"tipping point (irv): {'none' if tipping is None else f'{tipping:.1f}%'}")

    return results


def save_threshold_metadata(results, parameters, filename='threshold_metadata.json'):
    import json
    from datetime import datetime

    tipping_lib = _detect_tipping_point(results[results['source'] == 'Liberal'])
    tipping_ndp = _detect_tipping_point(results[results['source'] == 'NDP'])

    metadata = {
        'parameters': parameters,
        'tipping_points': {
            'Liberal_to_Green': tipping_lib,
            'NDP_to_Green': tipping_ndp,
        },
        'scenarios': len(results),
        'generated_at': datetime.now().isoformat(),
    }

    output_dir = Path(__file__).parent.parent / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / filename

    with open(path, 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"metadata saved to {path}")
    return path


def run_threshold_sweep(coarse_iterations=1000, fine_iterations=5000,
                        coarse_step=3, fine_step=0.5, fine_window=3,
                        base_seed=42, parallel=False):
    sweep_params = {
        'coarse_iterations': coarse_iterations,
        'fine_iterations': fine_iterations,
        'coarse_step': coarse_step,
        'fine_step': fine_step,
        'fine_window': fine_window,
        'base_seed': base_seed,
        'parallel': parallel,
    }

    all_results = []

    shift_types = [
        ('Liberal', 'Green'),
        ('NDP', 'Green'),
    ]

    runner = run_threshold_scenarios_parallel if parallel else run_threshold_scenarios

    for source, target in shift_types:
        max_pct = {
            'Liberal': 33,
            'NDP': 100,
        }[source]

        coarse_pcts = list(range(0, max_pct + 1, coarse_step))
        if coarse_pcts[-1] != max_pct:
            coarse_pcts.append(max_pct)

        coarse = runner(
            coarse_pcts, source=source, target=target,
            n_iterations=coarse_iterations, base_seed=base_seed
        )
        all_results.append(coarse)

        tipping = _detect_tipping_point(coarse)

        if tipping is not None:
            lo = max(0, tipping - fine_window)
            hi = min(max_pct, tipping + fine_window)
            n_steps = int(round((hi - lo) / fine_step)) + 1
            fine_pcts = [round(lo + i * fine_step, 1) for i in range(n_steps)]
            fine_pcts = [p for p in fine_pcts if p not in coarse_pcts]

            if fine_pcts:
                fine = runner(
                    fine_pcts, source=source, target=target,
                    n_iterations=fine_iterations, base_seed=base_seed
                )
                all_results.append(fine)

    combined = pd.concat(all_results, ignore_index=True)
    combined = combined.sort_values(['source', 'pct']).reset_index(drop=True)

    save_results(combined, 'threshold_results.csv')
    save_threshold_metadata(combined, sweep_params)

    print()
    print("=== summary ===")
    for source, target in shift_types:
        subset = combined[combined['source'] == source]
        tipping = _detect_tipping_point(subset)
        print(f"{source} -> {target}: "
              f"tipping point = {'none' if tipping is None else f'{tipping:.1f}%'}")

    return combined
