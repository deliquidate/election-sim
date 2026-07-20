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
