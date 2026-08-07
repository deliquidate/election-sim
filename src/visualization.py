import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from pathlib import Path
from matplotlib.patches import FancyBboxPatch
from src.utils import detect_tipping_point

PURPLE = '#5B2C8C'
PURPLE_LIGHT = '#9B6FC0'
PURPLE_PALE = '#E8DCF5'
GRAY_LIGHT = '#EEEEEE'
GRAY_MID = '#999999'
GRAY_DARK = '#555555'

PARTY_COLORS = {
    'Liberal': '#D71920',
    'Conservative': '#1A4782',
    'NDP': '#F58220',
    'Green': '#2E7D32',
}

SIGNATURE = 'election-sim @ deliquidate'


def _register_fonts():
    """register the Ubuntu font family if installed, fall back otherwise"""
    candidates = []
    for base in (Path.home() / '.local/share/fonts',
                 Path('/usr/share/fonts'),
                 Path('/usr/local/share/fonts')):
        if base.exists():
            candidates.extend(base.rglob('Ubuntu-*.ttf'))
            candidates.extend(base.rglob('Ubuntu.ttf'))

    registered = False
    for ttf in candidates:
        try:
            fm.fontManager.addfont(str(ttf))
            registered = True
        except Exception:
            continue

    plt.rcParams['font.family'] = 'Ubuntu' if registered else 'DejaVu Sans'


plt.rcParams.update({
    'font.family': 'Ubuntu',
    'font.size': 11,
    'axes.facecolor': 'white',
    'figure.facecolor': 'white',
    'axes.edgecolor': '#CCCCCC',
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.color': '#CCCCCC',
    'xtick.color': GRAY_DARK,
    'ytick.color': GRAY_DARK,
    'legend.frameon': False,
    'axes.spines.top': False,
    'axes.spines.right': False,
})

_register_fonts()


def save_plot(fig, filename):
    output_dir = Path(__file__).parent.parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / filename
    fig.savefig(path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    return path


def _add_signature(ax):
    ax.text(0.98, -0.08, SIGNATURE,
            transform=ax.transAxes, fontsize=8, color=GRAY_MID,
            ha='right', va='top', alpha=0.6)


def plot_threshold_curve(results, source='Liberal', target='Green', save_path=None):
    subset = results[results['source'] == source].copy()
    if subset.empty:
        print(f"no results for {source} -> {target}")
        return

    fig, ax = plt.subplots(figsize=(9, 5.5))

    ax.plot(subset['pct'], subset['irv_green_win'],
            color=PURPLE, linewidth=2.5, label='instant runoff (irv)')
    ax.fill_between(subset['pct'], subset['irv_ci_low'], subset['irv_ci_high'],
                    color=PURPLE, alpha=0.12)

    ax.plot(subset['pct'], subset['fptp_green_win'],
            color=GRAY_DARK, linewidth=2, linestyle='--', label='first-past-the-post (fptp)')
    ax.fill_between(subset['pct'], subset['fptp_ci_low'], subset['fptp_ci_high'],
                    color=GRAY_DARK, alpha=0.08)

    ax.axhline(y=0.5, color=GRAY_MID, linewidth=1, linestyle=':', alpha=0.7)
    ax.text(subset['pct'].max() * 1.02, 0.5, '50% threshold',
            va='center', fontsize=9, color=GRAY_MID)

    ax.axvline(x=33, color=PURPLE, linewidth=1, linestyle='--', alpha=0.4)
    ax.annotate('ces benchmark: 33% of ontario liberal voters\ngreen feeling thermometer ≥70',
                xy=(33, 0.95), fontsize=9, color=PURPLE, alpha=0.8,
                ha='center', va='top',
                arrowprops=dict(arrowstyle='->', color=PURPLE, alpha=0.4, lw=0.8))

    tipping = detect_tipping_point(subset)
    if tipping is not None:
        from src.simulation import ELECTION_RESULTS
        shift_voters = int(tipping * ELECTION_RESULTS['Liberal'] / 100)
        ax.axvline(x=tipping, color='#CC3333', linewidth=1.5, linestyle=':', alpha=0.8)
        ax.annotate(f'tipping point: {tipping:.1f}%\n(~{shift_voters:,} voters)',
                    xy=(tipping, 0.55), fontsize=10, color='#CC3333',
                    ha='left', va='bottom',
                    arrowprops=dict(arrowstyle='->', color='#CC3333', lw=1))

    ax.set_xlabel('% of liberal voters reassigned to green')
    ax.set_ylabel('probability green wins')
    ax.set_title('threshold analysis: how many liberal voters needed to switch?')
    ax.set_ylim(-0.02, 1.08)
    ax.set_xlim(-1, subset['pct'].max() + 2)
    ax.legend(loc='lower right', fontsize=10)
    _add_signature(ax)

    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close(fig)

    return fig, ax


def plot_transfer_matrix_heatmap(matrix, save_path=None):
    fig, ax = plt.subplots(figsize=(8, 6.5))
    parties = list(matrix.index)
    n = len(parties)

    data = matrix.values * 100
    im = ax.imshow(data, cmap='Purples', vmin=0, vmax=100, aspect='equal')

    for i in range(n):
        for j in range(n):
            val = data[i, j]
            txt_color = 'white' if val > 50 else GRAY_DARK
            ax.text(j, i, f'{val:.0f}%', ha='center', va='center',
                    fontsize=13, color=txt_color)

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(parties, fontsize=12)
    ax.set_yticklabels(parties, fontsize=12)
    ax.tick_params(axis='both', length=0)

    for i in range(n):
        ax.add_patch(plt.Rectangle((i - 0.5, i - 0.5), 1, 1,
                    fill=False, edgecolor='white', linewidth=2.5))

    ax.set_xlabel('second choice', fontsize=11, labelpad=8)
    ax.set_ylabel('first choice', fontsize=11, labelpad=8)
    ax.set_title('how second preferences flow (ces 2021, ontario)', fontsize=13)

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('% of first-choice voters', fontsize=10)
    cbar.ax.tick_params(labelsize=9)

    _add_signature(ax)
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close(fig)

    return fig, ax


def plot_irv_flow(result, save_path=None):
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.set_xlim(0, 100)
    ax.set_ylim(-1, 6)
    ax.axis('off')

    MAX_BAR = 45

    flow_data = _build_flow_data(result)

    for r_idx, rd in enumerate(flow_data):
        y_round = 5.5 - r_idx * 1.8

        votes = rd['votes']
        total = sum(votes.values())
        sorted_parties = sorted(votes.items(), key=lambda x: -x[1])

        x_starts = []
        bar_widths = []
        x_pos = 3
        for party, count in sorted_parties:
            w = (count / total) * MAX_BAR
            color = PARTY_COLORS.get(party, '#999999')
            rect = FancyBboxPatch((x_pos, y_round - 0.25), w, 0.5,
                                  boxstyle="round,pad=0.02",
                                  facecolor=color, alpha=0.85,
                                  edgecolor='none')
            ax.add_patch(rect)
            label = f'{party}\n{count:,}'
            ax.text(x_pos + w / 2, y_round - 0.25, label,
                    ha='center', va='bottom', fontsize=8.5, color='white',
                    linespacing=1.3)
            x_starts.append(x_pos)
            bar_widths.append(w)
            x_pos += w + 0.5

        ax.text(1, y_round, f'r{r_idx + 1}',
                ha='center', va='center', fontsize=9, color=GRAY_MID)

        eliminated = rd['eliminated']
        if eliminated and r_idx < len(flow_data) - 1:
            elim_idx = next(i for i, (p, _) in enumerate(sorted_parties) if p == eliminated)
            elim_x = x_starts[elim_idx] + bar_widths[elim_idx] / 2
            ax.plot([elim_x, elim_x], [y_round - 0.8, y_round - 1.1],
                    color='#CC3333', linewidth=2, linestyle='-', alpha=0.7)
            ax.annotate(f'{eliminated} eliminated',
                        xy=(elim_x, y_round - 1.1), fontsize=9, color='#CC3333',
                        ha='center', va='top',
                        arrowprops=dict(arrowstyle='->', color='#CC3333', lw=1.5))

            transfers = rd['transfers']
            if transfers:
                transfer_pcts = {t['to']: t['pct'] for t in transfers}
                transfer_labels = []
                for p, _ in sorted_parties:
                    if p == eliminated:
                        continue
                    pct = transfer_pcts.get(p, 0)
                    if pct > 0:
                        tgt_idx = next(i for i, (sp, _) in enumerate(sorted_parties) if sp == p)
                        tgt_x = x_starts[tgt_idx] + bar_widths[tgt_idx] / 2
                        ax.annotate(f'{pct:.0f}%',
                                    xy=(tgt_x, y_round - 1.1),
                                    fontsize=8, color=PURPLE, ha='center', va='bottom')

    ax.set_title('instant-runoff voting: round-by-round elimination', fontsize=13,
                 pad=15)
    _add_signature(ax)

    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close(fig)

    return fig, ax


def _build_flow_data(result):
    from src.simulation import ELECTION_RESULTS

    rounds_data = []
    current_votes = dict(ELECTION_RESULTS)

    for elim_idx, eliminated in enumerate(result.eliminated_order):
        transfers = []
        if eliminated in result.transfer_flows:
            total_non_exhausted = sum(
                v for k, v in result.transfer_flows[eliminated].items()
                if k != 'exhausted'
            )
            exhausted = result.transfer_flows[eliminated].get('exhausted', 0)
            denominator = total_non_exhausted + exhausted

            for to_party, count in result.transfer_flows[eliminated].items():
                if to_party == 'exhausted':
                    continue
                transfers.append({
                    'to': to_party,
                    'count': count,
                    'pct': count / denominator * 100 if denominator > 0 else 0,
                })

        rounds_data.append({
            'votes': dict(current_votes),
            'eliminated': eliminated,
            'transfers': transfers,
        })

        if eliminated in current_votes:
            del current_votes[eliminated]

        for t in transfers:
            current_votes[t['to']] = current_votes.get(t['to'], 0) + t['count']

    if current_votes and result.winner not in ('none', ''):
        rounds_data.append({
            'votes': dict(current_votes),
            'eliminated': None,
            'transfers': [],
        })

    return rounds_data


def plot_margin_distribution(results_df, save_path=None):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

    for idx, (ax, system) in enumerate(zip(axes, ['fptp', 'irv'])):
        subset = results_df[results_df['system'] == system]
        margins = subset['margin'].values

        ax.hist(margins, bins=50, color=PURPLE if system == 'irv' else GRAY_DARK,
                alpha=0.7, edgecolor='white', linewidth=0.5)
        mean_m = margins.mean()
        ax.axvline(x=mean_m, color='#CC3333', linewidth=2, linestyle='--',
                   alpha=0.8)
        ax.text(mean_m, ax.get_ylim()[1] * 0.9,
                f'mean\n{mean_m:,.0f}',
                ha='center', fontsize=9, color='#CC3333')

        if system == 'irv':
            green_wins = subset[subset['winner'] == 'Green']
            con_wins = subset[subset['winner'] == 'Conservative']
            if len(green_wins) > 0:
                ax.hist(green_wins['margin'].values, bins=30,
                        color='#2E7D32', alpha=0.4, label='green wins')
            if len(con_wins) > 0:
                ax.hist(con_wins['margin'].values, bins=30,
                        color=PARTY_COLORS['Conservative'], alpha=0.4,
                        label='conservative wins')
            ax.legend(fontsize=8, loc='upper right')

        ax.set_xlabel('margin (votes)')
        ax.set_ylabel('simulations')
        ax.set_title(f'{system.upper()} margin of victory')
        ax.set_yticklabels([])

    _add_signature(axes[0])
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close(fig)

    return fig, axes


def plot_threshold_comparison(results, save_path=None):
    fig, ax = plt.subplots(figsize=(9, 5.5))

    shift_configs = [
        ('Liberal', 'Green', PURPLE, 'liberal -> green'),
        ('NDP', 'Green', '#2E7D32', 'ndp -> green'),
    ]

    for source, target, color, label in shift_configs:
        subset = results[results['source'] == source]
        if subset.empty:
            continue
        ax.plot(subset['pct'], subset['irv_green_win'],
                color=color, linewidth=2.5, label=label)
        ax.fill_between(subset['pct'], subset['irv_ci_low'], subset['irv_ci_high'],
                        color=color, alpha=0.12)

    ax.axhline(y=0.5, color=GRAY_MID, linewidth=1, linestyle=':', alpha=0.7)
    ax.text(ax.get_xlim()[1] * 1.02, 0.5, '50%', va='center', fontsize=9, color=GRAY_MID)

    ax.set_xlabel('% of source party voters reassigned')
    ax.set_ylabel('green win probability under irv')
    ax.set_title('threshold comparison: liberal vs ndp to green')
    ax.set_ylim(-0.02, 1.08)
    ax.legend(loc='lower right', fontsize=10)
    _add_signature(ax)
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close(fig)

    return fig, ax
