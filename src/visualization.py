import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

PURPLE = '#5B2C8C'
PURPLE_LIGHT = '#9B6FC0'
PURPLE_PALE = '#E8DCF5'

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.size': 11,
    'axes.facecolor': 'white',
    'figure.facecolor': 'white',
    'axes.edgecolor': '#333333',
    'axes.grid': False,
    'xtick.color': '#333333',
    'ytick.color': '#333333',
    'legend.frameon': False,
})


def plot_threshold_curve(results, source='Liberal', target='Green',
                         save_path=None):
    subset = results[results['source'] == source].copy()
    if subset.empty:
        print(f"no results for {source} -> {target}")
        return

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.plot(subset['pct'], subset['irv_green_win'],
            color=PURPLE, linewidth=2, label='irv')
    ax.fill_between(subset['pct'], subset['irv_ci_low'], subset['irv_ci_high'],
                     color=PURPLE, alpha=0.15)

    ax.plot(subset['pct'], subset['fptp_green_win'],
            color='#666666', linewidth=1.5, linestyle='--', label='fptp')
    ax.fill_between(subset['pct'], subset['fptp_ci_low'], subset['fptp_ci_high'],
                     color='#666666', alpha=0.1)

    ax.axhline(y=0.5, color='#333333', linewidth=0.8, linestyle=':',
               alpha=0.6, label='50% threshold')

    ax.axvline(x=33, color=PURPLE, linewidth=0.8, linestyle='--',
               alpha=0.5, label='ces benchmark (33%)')

    ylim = ax.get_ylim()
    ax.annotate('ces benchmark\n33%', xy=(33, ylim[1]),
                xytext=(33, ylim[1]), fontsize=9, color=PURPLE, alpha=0.7,
                ha='center', va='bottom')

    ax.set_xlabel(f'% of {source} voters reassigned to {target}')
    ax.set_ylabel('green win probability')
    ax.set_title(f'threshold analysis: {source} → {target}')
    ax.set_ylim(-0.02, 1.02)
    ax.legend(loc='upper left')

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"saved to {save_path}")

    return fig, ax


def plot_threshold_comparison(results, save_path=None):
    fig, ax = plt.subplots(figsize=(9, 5.5))

    shift_configs = [
        ('Liberal', 'Green', PURPLE, 'lib → grn'),
        ('NDP', 'Green', '#2E7D32', 'ndp → grn'),
    ]

    for source, target, color, label in shift_configs:
        subset = results[results['source'] == source]
        if subset.empty:
            continue
        ax.plot(subset['pct'], subset['irv_green_win'],
                color=color, linewidth=2, label=f'irv ({label})')
        ax.fill_between(subset['pct'], subset['irv_ci_low'], subset['irv_ci_high'],
                         color=color, alpha=0.12)

    ax.axhline(y=0.5, color='#333333', linewidth=0.8, linestyle=':',
               alpha=0.6, label='50% threshold')

    ax.set_xlabel('% of source party voters reassigned')
    ax.set_ylabel('green win probability under irv')
    ax.set_title('threshold comparison: liberal vs ndp to green')
    ax.set_ylim(-0.02, 1.02)
    ax.legend(loc='upper left')

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"saved to {save_path}")

    return fig, ax


def save_plot(fig, filename):
    output_dir = Path(__file__).parent.parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / filename
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    return path


PARTY_COLORS = {
    'Liberal': '#D71920',
    'Conservative': '#1A4782',
    'NDP': '#F58220',
    'Green': '#2E7D32',
}


def plot_transfer_matrix_heatmap(matrix, save_path=None):
    fig, ax = plt.subplots(figsize=(7, 6))
    parties = list(matrix.index)
    n = len(parties)

    data = matrix.values * 100
    im = ax.imshow(data, cmap='Purples', vmin=0, vmax=100, aspect='equal')

    for i in range(n):
        for j in range(n):
            val = data[i, j]
            color = 'white' if val > 50 else '#333333'
            ax.text(j, i, f'{val:.0f}%', ha='center', va='center',
                    fontsize=12, color=color, fontweight='bold')

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(parties, fontsize=11)
    ax.set_yticklabels(parties, fontsize=11)

    ax.set_xlabel('second choice')
    ax.set_ylabel('first choice')
    ax.set_title('transfer probabilities (ces 2021, ontario)', fontsize=12)

    for i in range(n):
        ax.add_patch(plt.Rectangle((i - 0.5, i - 0.5), 1, 1,
                                    fill=False, edgecolor='#CCCCCC', linewidth=1.5))

    plt.setp(ax.get_xticklabels(), rotation=0)
    plt.setp(ax.get_yticklabels(), rotation=90, va='center')

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('transfer %', fontsize=10)

    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

    return fig, ax


def plot_irv_flow(result, save_path=None):
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-0.5, 5.5)
    ax.axis('off')

    rounds_data = _build_flow_data(result)

    y_base = 5.0
    for r_idx, rd in enumerate(rounds_data):
        y = y_base - r_idx * 1.5

        votes_text = '\n'.join([f'{p}: {v:,}' for p, v in rd['votes'].items()])
        ax.text(0, y + 0.3, f"round {r_idx + 1}: {votes_text}",
                ha='center', va='bottom', fontsize=10,
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white',
                          edgecolor='#CCCCCC'))

        if rd['eliminated']:
            loser = rd['eliminated']
            ax.text(0, y - 0.4, f"← {loser} eliminated",
                    ha='center', va='top', fontsize=10, color='#CC3333',
                    fontweight='bold')

            transfers = rd['transfers']
            if transfers:
                transfer_text = 'transfers:\n' + '\n'.join(
                    [f"  {t['to']}: +{t['count']:,} ({t['pct']:.0f}%)"
                     for t in transfers]
                )
                ax.text(0, y - 0.7, transfer_text,
                        ha='center', va='top', fontsize=9, color=PURPLE)

    if result.winner:
        ax.text(0, 0.5, f'winner: {result.winner}',
                ha='center', va='bottom', fontsize=14, fontweight='bold',
                color=PARTY_COLORS.get(result.winner, '#333333'))

    ax.set_title('irv elimination and vote flow', fontsize=13)
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

    return fig, ax


def _build_flow_data(result):
    rounds_data = []
    current_votes = dict(result.vote_counts)

    for elim_idx, eliminated in enumerate(result.eliminated_order):
        transfers = []
        if eliminated in result.transfer_flows:
            total_transferred = sum(
                v for k, v in result.transfer_flows[eliminated].items()
                if k != 'exhausted'
            )
            exhausted = result.transfer_flows[eliminated].get('exhausted', 0)
            total = total_transferred + exhausted

            for to_party, count in result.transfer_flows[eliminated].items():
                if to_party == 'exhausted':
                    continue
                transfers.append({
                    'to': to_party,
                    'count': count,
                    'pct': count / total * 100 if total > 0 else 0,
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

    rounds_data.append({
        'votes': dict(current_votes),
        'eliminated': None,
        'transfers': [],
    })

    return rounds_data


def plot_margin_distribution(results_df, save_path=None):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)

    for ax, system in zip(axes, ['fptp', 'irv']):
        subset = results_df[results_df['system'] == system]
        margins = subset['margin'].values / 1000

        ax.hist(margins, bins=40, color=PURPLE, alpha=0.7, edgecolor='white',
                linewidth=0.5)
        ax.axvline(x=margins.mean(), color='#CC3333', linewidth=1.5,
                   linestyle='--', label=f'mean = {margins.mean():.1f}k')

        ax.set_xlabel('margin (thousands of votes)')
        ax.set_ylabel('frequency')
        ax.set_title(f'{system.upper()} margin distribution')
        ax.legend(fontsize=9)

    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

    return fig, axes
