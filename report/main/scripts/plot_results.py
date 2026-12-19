"""Draw the model evaluation figures of Chapter 6 from the saved results.

Usage: python plot_results.py <outputs_dir> <figures_dir>
Reads only the summary and history JSON files written by the baseline and the
cross-validation runs (no participant identifiers) and writes
results_folds.pdf, results_confusion.pdf, results_roc.pdf and
results_training.pdf. roc_scores.json comes from collect_test_scores.py.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

APPROACHES = [('A. Static\nbaseline', 'baseline_static_fc_perm/static_fc_summary.json'),
              ('B. Full\nSTGT', 'cv5_gpu_b2/cv_summary.json'),
              ('C. Small\nSTGT', 'cv5_gpu_small_b8/cv_summary.json'),
              ('D. Connectivity\nfeatures', 'cv5_gpu_small_conn/cv_summary.json')]
TRAINED = [('B. Full STGT', 'cv5_gpu_b2'), ('C. Small STGT', 'cv5_gpu_small_b8'),
           ('D. Connectivity features', 'cv5_gpu_small_conn')]
CLASSES = ['NC', 'MCI/AD']
N_FOLDS = 5
BLUE, ORANGE, INK, MUTED, GRID = '#257de0', '#f47230', '#191919', '#666666', '#e4e4e4'
BLUES = LinearSegmentedColormap.from_list('blues', ['#ffffff', BLUE])

plt.rcParams.update({'font.family': 'STIXGeneral', 'mathtext.fontset': 'stix', 'font.size': 10,
                     'axes.edgecolor': MUTED, 'axes.labelcolor': INK, 'xtick.color': INK,
                     'ytick.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titlesize': 10, 'axes.titleweight': 'bold', 'pdf.fonttype': 42})


def load(path):
    return json.loads(Path(path).read_text())


def plot_folds(summaries, out):
    """One dot per test fold, a bar at the mean, and the level of random guessing."""
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.9), sharey=True)
    for ax, key, title in zip(axes, ('balanced_accuracy', 'auc_roc'), ('Balanced accuracy', 'AUC-ROC')):
        ax.axhline(0.5, color=MUTED, lw=1, ls='--', zorder=1)
        for i, s in enumerate(summaries):
            values = s[key]['per_fold']
            # equal values are placed side by side so that every fold stays visible
            xs = []
            for k, v in enumerate(values):
                same = [j for j, u in enumerate(values) if abs(u - v) < 0.02]
                xs.append(i + 0.13 * (same.index(k) - (len(same) - 1) / 2))
            ax.scatter(xs, values, s=34, color=BLUE, edgecolor='white', lw=0.8, zorder=3)
            mean = s[key]['mean']
            ax.hlines(mean, i - 0.3, i + 0.3, color=INK, lw=2, zorder=2)
            near_line = abs(mean - 0.5) < 0.04   # keep the label off the guessing line
            ax.text(i + 0.33, mean - 0.035 * near_line, f'{mean:.3f}', va='center', fontsize=8, color=INK)
        ax.set_xticks(range(len(summaries)), [n for n, _ in APPROACHES], fontsize=8)
        ax.set_xlim(-0.5, len(summaries) - 0.2)
        ax.set_ylim(0, 1)
        ax.set_title(title)
        ax.grid(axis='y', color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel('Test score')
    axes[0].text(-0.45, 0.46, 'guessing', fontsize=8, color=MUTED, va='top')
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_confusion(summaries, out):
    """Confusion matrices summed over the folds, shaded by the share of the true class."""
    fig, axes = plt.subplots(1, 4, figsize=(6.3, 2.1), sharey=True)
    for ax, (name, _), s in zip(axes, APPROACHES, summaries):
        cm = np.array(s['confusion_matrix_total'])
        share = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(share, cmap=BLUES, vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f'{cm[i, j]}\n({share[i, j]:.0%})', ha='center', va='center', fontsize=10,
                        color='white' if share[i, j] > 0.65 else INK)
        ax.set_xticks(range(2), CLASSES, fontsize=9)
        ax.set_yticks(range(2), CLASSES, fontsize=9)
        ax.set_title(name, fontsize=9)
        ax.set_xlabel('Predicted', fontsize=9)
        ax.tick_params(length=0)
        ax.set_xticks([0.5], minor=True)
        ax.set_yticks([0.5], minor=True)
        ax.grid(which='minor', color='white', lw=2)
        ax.tick_params(which='minor', length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    axes[0].set_ylabel('True class', fontsize=9)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def roc_points(labels, scores):
    """False and true positive rates over all thresholds; tied scores move together."""
    labels, scores = np.array(labels), np.array(scores)
    fpr, tpr = [0.0], [0.0]
    for t in np.unique(scores)[::-1]:
        fpr.append(float(np.mean(scores[labels == 0] >= t)))
        tpr.append(float(np.mean(scores[labels == 1] >= t)))
    return np.array(fpr), np.array(tpr)


def plot_roc(scores, summaries, out):
    """ROC curve of every test fold (thin) and their vertical average (thick)."""
    fig, axes = plt.subplots(1, 4, figsize=(6.3, 2.25), sharey=True)
    grid = np.linspace(0, 1, 201)
    for ax, (name, _), key, s in zip(axes, APPROACHES, 'ABCD', summaries):
        ax.plot([0, 1], [0, 1], color=MUTED, lw=1, ls='--')
        curves = []
        for fold in scores[key]:
            fpr, tpr = roc_points(fold['labels'], fold['scores'])
            ax.plot(fpr, tpr, color=BLUE, lw=0.7, alpha=0.35)
            # highest true positive rate reached at each false positive rate
            curves.append([tpr[fpr <= x + 1e-9].max() for x in grid])
        ax.plot(np.r_[0, grid], np.r_[0, np.mean(curves, axis=0)], color=BLUE, lw=2)
        ax.text(0.97, 0.05, f"AUC {s['auc_roc']['mean']:.3f}", ha='right', fontsize=9, color=INK,
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 1})
        ax.set_title(name, fontsize=9)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.02)
        ax.set_aspect('equal')
        ax.set_xticks([0, 0.5, 1], ['0', '0.5', '1'])
        ax.set_yticks([0, 0.5, 1], ['0', '0.5', '1'])
    axes[0].set_ylabel('True positive rate', fontsize=9)
    fig.supxlabel('False positive rate', fontsize=9, y=0.04)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_training(outputs, out):
    """Classification loss and macro F1 per epoch: thin lines are folds, thick lines their mean."""
    fig, axes = plt.subplots(2, 3, figsize=(6.3, 4.1), sharey='row', sharex='col')
    for col, (name, run) in enumerate(TRAINED):
        histories = [load(outputs / run / f'fold_{k}' / 'history.json') for k in range(1, N_FOLDS + 1)]
        for row, key in enumerate(('ce_loss', 'f1')):
            ax = axes[row, col]
            for part, colour, label in (('train', BLUE, 'Training'), ('val', ORANGE, 'Validation')):
                curves = np.array([[e[part][key] for e in h] for h in histories])
                epochs = np.arange(1, curves.shape[1] + 1)
                ax.plot(epochs, curves.T, color=colour, lw=0.6, alpha=0.3)
                ax.plot(epochs, curves.mean(axis=0), color=colour, lw=2, label=label)
            ax.grid(axis='y', color=GRID, lw=0.6)
            ax.set_axisbelow(True)
        axes[0, col].set_title(name)
        axes[1, col].set_xlabel('Epoch')
        axes[1, col].set_ylim(0, 1.02)
    axes[0, 0].set_ylim(bottom=0)
    axes[0, 0].set_ylabel('Classification loss')
    axes[1, 0].set_ylabel('Macro F1-score')
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc='upper center', ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out)
    plt.close(fig)


def main(outputs, figures):
    outputs, figures = Path(outputs), Path(figures)
    summaries = [load(outputs / path) for _, path in APPROACHES]
    plot_folds(summaries, figures / 'results_folds.pdf')
    plot_confusion(summaries, figures / 'results_confusion.pdf')
    plot_roc(load(outputs / 'roc_scores.json'), summaries, figures / 'results_roc.pdf')
    plot_training(outputs, figures / 'results_training.pdf')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
