# methodology

## data sources

**2025 kitchener centre election results** (elections canada):
- conservative: 20,234
- green: 19,859
- liberal: 17,292
- ndp: 1,157
- fringe parties: 542 (excluded)

**ces 2021** (canadian election study):
- 5,723 ontario respondents
- questions: `cps21_votechoice` (first preference), `cps21_2nd_choice` (second preference)
- we filter for ontario (province code 9) and take respondents who answered both questions
- resulting transfer matrix uses 12 unique ballot types

## transfer matrix

the transfer matrix is a 4x4 probability table. each row corresponds to a party a voter chose as first preference; each column is the probability their second preference goes to that party.

construction:
1. filter ces 2021 for ontario respondents
2. cross-tabulate first choice vs second choice
3. normalize rows to sum to 1.0
4. keep only the 4 main parties
5. renormalize after dropping fringe parties

key probabilities:
- liberal second choice: ndp 71.3%, conservative 20.6%, green 8.1%
- conservative second choice: ndp 48.5%, liberal 29.9%, green 21.6%
- ndp second choice: liberal 65.0%, green 23.7%, conservative 11.3%
- green second choice: ndp 68.0%, liberal 22.0%, conservative 10.0%

the liberal→ndp rate (71.3%) is consistent with the three ontario votes study (2011) which found 67% of liberal voters ranked ndp second.

## simulation approach

### ballot-count aggregation

instead of simulating 58,542 individual voters (each with a ballot), we aggregate by ballot type. since 4 parties × 4 second choices = 16 possible ballot types, and 4 are self-directed (first = second, impossible), we get 12 unique ballot types.

per iteration:
1. for each party, sample second choices from the transfer matrix using numpy
2. aggregate counts by (first_choice, second_choice) pair
3. this produces ~12 ballot-count pairs instead of 58k voter objects

speed: ~244x faster than individual-voter simulation (~0.03 sec per 10k iterations).

### monte carlo

10,000 iterations per scenario. each iteration:
1. reshuffle second choices (stochastic sampling from transfer matrix)
2. count first-choice votes (fptp)
3. run irv elimination rounds
4. record winner, margins, elimination order, transfer flows

seed: fixed at 42 for reproducibility. each iteration uses seed = base_seed + iteration_number.

### irv simulation

algorithm:
1. count first-choice votes for each remaining candidate
2. if any candidate has >50% of active ballots, they win
3. otherwise, eliminate the candidate with fewest votes
4. transfer their votes to the next available preference on each ballot
5. repeat until one candidate remains

tie-breaking: if two candidates tie for fewest votes, the one with fewer original fptp votes is eliminated.

### fptp simulation

simply counts first-choice votes. the candidate with the most votes wins.

## threshold analysis

purpose: test two counterfactuals behind the 2025 result, in which green
lost the riding by 375 votes:
1. would switching from fptp to irv have changed the outcome?
2. how many progressive voters would have needed to switch their first choice
   to green to flip the seat, under each system?

method:
1. reassign p% of liberal voters to green as first choice
2. shifted voters retain liberal's second-choice distribution (they are liberal leaners whose true first choice is green)
3. remaining liberal voters keep their original preferences
4. run full monte carlo (10k iterations) at each percentage
5. find the tipping point where green wins ≥50% of simulations

the analysis is grounded in ces feeling thermometer data: 33% of ontario liberal voters rated the green party ≥70 out of 100. this provides an empirical upper bound for the plausible shift.

we also test ndp→green shifts (ndp has only 1,157 voters, making the ceiling much lower).

### fptp tipping point

under fptp (the system actually used), the outcome is deterministic: green
only needs to *exceed* the conservative total. the raw gap was 375 votes, so
the analytic tipping point is 376 liberal voters switching to green — about
2.2% of the liberal vote (376 / 17,292). the monte carlo brackets this:
at 0% shift green never wins, at 3% it always wins.

the ndp ceiling is higher under fptp than irv: a switch of roughly 33% of ndp
voters (~376 people) would also have flipped the seat, since green still only
needs to pass the conservative total.

### irv tipping point

under irv the same switch is far less effective. because 71% of liberal second
choices go to the ndp (and only 8% to green), ballots from eliminated liberal
voters mostly exhaust rather than reach green. the interpolated tipping point
is 12.3% of liberal voters (~2,120 people) — about 5.6x the fptp threshold.
even shifting all 1,157 ndp voters never produces a green win under irv.

### parallel execution

scenarios are independent, so we parallelize with multiprocessing.pool. on a 4-core machine, this gives ~4x speedup.

coarse sweep: 0-33% in 3% steps, 1,000 iterations each
fine sweep: 0.5% steps around the tipping point, 5,000 iterations each

## statistical methods

**wilson score interval** for binomial proportions (green win rate):

    centre = (p + z^2 / 2n) / (1 + z^2 / n)
    margin = z * sqrt((p(1-p) + z^2 / 4n) / n) / (1 + z^2 / n)

where p = successes / trials, z = 1.96 (95% confidence).

**tipping point detection**: linear interpolation between the two percentages straddling 50% green win rate.

## limitations

1. **ces 2021 data**: pre-dates morrice's 2025 green breakthrough. liberal/green preferences may have shifted since then.
2. **sincere voting assumption**: we assume voters rank sincerely. real irv voting includes strategic ranking (burying, lifting).
3. **second-choice only**: we model first and second preferences only. full ranked ballots would include third/fourth choices.
4. **ontario-level data**: ces does not have riding-level second preferences. we use ontario-wide averages.
5. **fringe parties**: 542 fringe votes excluded. unlikely to affect results given the margin.
