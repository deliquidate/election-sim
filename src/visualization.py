import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from pathlib import Path
import plotly.graph_objects as go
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


def plot_threshold_curve(results, source='Liberal', target='Green', save_path=None,
                         structural_lines=True, annotations=True):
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

    if structural_lines:
        ax.axvline(x=33, color=PURPLE, linewidth=1, linestyle='--', alpha=0.4)

        from src.simulation import ELECTION_RESULTS
        fptp_tipping = (ELECTION_RESULTS['Conservative'] - ELECTION_RESULTS['Green'] + 1) \
            / ELECTION_RESULTS['Liberal'] * 100
        ax.axvline(x=fptp_tipping, color=GRAY_DARK, linewidth=1.5,
                   linestyle=':', alpha=0.7)

        tipping = detect_tipping_point(subset)
        if tipping is not None:
            ax.axvline(x=tipping, color='#CC3333', linewidth=1.5, linestyle=':', alpha=0.8)

    if annotations:
        ax.text(subset['pct'].max() * 1.02, 0.5, '50% threshold',
                va='center', fontsize=9, color=GRAY_MID)

        ax.annotate('ces benchmark: 33% of ontario liberal voters\ngreen feeling thermometer ≥70',
                    xy=(33, 0.95), fontsize=9, color=PURPLE, alpha=0.8,
                    ha='center', va='top',
                    arrowprops=dict(arrowstyle='->', color=PURPLE, alpha=0.4, lw=0.8))

        tipping = detect_tipping_point(subset)
        if tipping is not None:
            from src.simulation import ELECTION_RESULTS
            shift_voters = int(tipping * ELECTION_RESULTS['Liberal'] / 100)
            ax.annotate(f'tipping point: {tipping:.1f}%\n(~{shift_voters:,} voters)',
                        xy=(tipping, 0.55), fontsize=10, color='#CC3333',
                        ha='left', va='bottom',
                        arrowprops=dict(arrowstyle='->', color='#CC3333', lw=1))

    ax.set_xlabel('% of liberal voters reassigned to green')
    ax.set_ylabel('probability green wins')
    ax.set_title('threshold analysis: how many liberal voters needed to switch?')
    ax.set_ylim(-0.02, 1.08)
    ax.set_xlim(-1, subset['pct'].max() + 2)
    if annotations:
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


def _hex_to_rgba(hex_color, alpha):
    hex_color = hex_color.lstrip('#')
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    return f'rgba({r},{g},{b},{alpha})'


def plot_irv_sankey(result, save_path=None, show_labels=True):
    """
    draws a three-stage sankey of the irv eliminations

    columns are election rounds: first choice -> after each elimination -> final
    each party's votes flow forward; eliminated parties transfer to their
    remaining second choices, or exhaust.

    args:
        result: simulationresult from a single deterministic run
        save_path: optional png destination (rendered at 2x scale)
        show_labels: if false, omits all text (nodes, title, stage captions)
            for manual labelling
    """
    from src.simulation import ELECTION_RESULTS

    stages = [dict(ELECTION_RESULTS)]
    current = dict(ELECTION_RESULTS)
    for eliminated in result.eliminated_order:
        current = dict(current)
        current.pop(eliminated, None)
        for target, count in result.transfer_flows.get(eliminated, {}).items():
            if target == 'exhausted':
                continue
            current[target] = current.get(target, 0) + count
        stages.append(dict(current))

    n_stages = len(stages)
    node_list, node_index = [], {}

    def add_node(party, stage, votes, color, eliminated=False):
        key = (party, stage)
        if key not in node_index:
            node_index[key] = len(node_list)
            node_list.append({'label': f'{party}\n{votes:,}', 'stage': stage,
                              'color': color, 'eliminated': eliminated})

    for si, stage in enumerate(stages):
        elim_here = (result.eliminated_order[si]
                     if si < len(result.eliminated_order) else None)
        for party, votes in stage.items():
            add_node(party, si, votes, PARTY_COLORS.get(party, GRAY_MID),
                     eliminated=(party == elim_here))

    exhausted_stage = n_stages - 1
    add_node('exhausted', exhausted_stage, result.exhausted_ballots, GRAY_MID)

    link_src, link_tgt, link_val, link_col = [], [], [], []
    for si in range(n_stages - 1):
        for party, votes in stages[si].items():
            if party in stages[si + 1]:
                link_src.append(node_index[(party, si)])
                link_tgt.append(node_index[(party, si + 1)])
                link_val.append(votes)
                link_col.append(_hex_to_rgba(PARTY_COLORS.get(party, GRAY_MID), 0.45))

        if si < len(result.eliminated_order):
            elim = result.eliminated_order[si]
            for target, count in result.transfer_flows.get(elim, {}).items():
                tgt_key = ('exhausted', exhausted_stage) if target == 'exhausted' else (target, si + 1)
                link_src.append(node_index[(elim, si)])
                link_tgt.append(node_index[tgt_key])
                link_val.append(count)
                link_col.append(_hex_to_rgba(PARTY_COLORS.get(elim, GRAY_MID), 0.45))

    x_pos = [si / max(1, n_stages - 1) for si in range(n_stages)]

    fig = go.Figure(go.Sankey(
        node=dict(
            label=[n['label'] if show_labels else '' for n in node_list],
            x=[x_pos[n['stage']] for n in node_list],
            color=[n['color'] for n in node_list],
            line=dict(
                color=['#CC3333' if n['eliminated'] else '#FFFFFF' for n in node_list],
                width=[2 if n['eliminated'] else 0 for n in node_list],
            ),
            pad=20,
            thickness=26,
        ),
        link=dict(source=link_src, target=link_tgt, value=link_val, color=link_col),
    ))

    layout = dict(
        font=dict(family='Ubuntu', size=12),
        margin=dict(t=90, b=60, l=10, r=10),
        paper_bgcolor='white',
        plot_bgcolor='white',
    )
    if show_labels:
        layout['title'] = dict(text='instant-runoff voting: how votes moved through the eliminations',
                               font=dict(size=15))
    fig.update_layout(**layout)

    if show_labels:
        stage_labels = ['round 1\nfirst choice']
        for i, elim in enumerate(result.eliminated_order):
            stage_labels.append(f'round {i + 2}\nafter {elim} eliminated')
        stage_labels[-1] = 'final count'

        for si, label in enumerate(stage_labels):
            fig.add_annotation(
                x=x_pos[si], y=1.02, xref='paper', yref='paper', showarrow=False,
                text=label, font=dict(size=11, color=GRAY_DARK),
                xanchor='center', yanchor='bottom',
            )

        fig.add_annotation(
            x=1.0, y=-0.09, xref='paper', yref='paper', showarrow=False,
            text=SIGNATURE, font=dict(size=9, color=GRAY_MID),
            xanchor='right', yanchor='top',
        )

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.write_image(str(save_path), width=1100, height=620, scale=2)

    return fig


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
