"""Collect the test-fold probabilities of the four approaches for the ROC curves.

Runs the saved STGT checkpoints on their own test folds (no training) and
refits the static baseline with the regularisation already chosen per fold.
Needs the code of the defence/nc-vs-ci branch on PYTHONPATH; run from the
repository root so that the data paths stored in the checkpoints resolve:

    PYTHONPATH=<defence code> python report/main/scripts/collect_test_scores.py outputs/roc_scores.json

Every AUC is checked against the reported value. The output holds only labels
and probabilities per fold, no participant identifiers.
"""
import json
import sys
from pathlib import Path

import torch
from sklearn.metrics import roc_auc_score

from src.baselines.static_fc import _lr, load_features, prepare_folds
from src.inference.checkpoint import load_checkpoint
from src.training.config import TrainConfig
from src.training.data_sources import load_manifest
from src.training.dataset import ADNISubjectDataset
from src.training.split import records_for

OUTPUTS = Path('outputs')
MANIFEST, DATA_DIR, SCHEME = 'data/manifest_47.csv', 'data/ADNI_47_out', 'nc_vs_ci'
STGT_RUNS = {'B': 'cv5_gpu_b2', 'C': 'cv5_gpu_small_b8', 'D': 'cv5_gpu_small_conn'}
POSITIVE = 1  # index of MCI/AD


def check(name, fold, labels, scores, reported):
    auc = roc_auc_score(labels, scores)
    ok = abs(auc - reported) < 1e-6
    print(f'{name} fold {fold}: AUC {auc:.3f}, reported {reported:.3f} {"ok" if ok else "MISMATCH"}')
    return {'fold': fold, 'labels': [int(y) for y in labels], 'scores': [float(p) for p in scores],
            'matches_report': ok}


def stgt_fold(name, run, fold, records):
    folder = OUTPUTS / run / f'fold_{fold}'
    model, config, _ = load_checkpoint(folder / 'stgt_best_model.pt')
    rids = json.loads((folder / 'split.json').read_text())['test']
    data = ADNISubjectDataset(records_for(records, rids), TrainConfig(**config))
    labels, scores = [], []
    with torch.no_grad():
        for sequences, y in data.iterate_batches(1):
            scores.append(torch.softmax(model(sequences)[0], dim=-1)[0, POSITIVE].item())
            labels.append(int(y))
    reported = json.loads((folder / 'result.json').read_text())['test']['auc_roc']
    return check(name, fold, labels, scores, reported)


def baseline_folds(records):
    summary = json.loads((OUTPUTS / 'baseline_static_fc_perm/static_fc_summary.json').read_text())
    folds = json.loads(Path(summary['folds_file']).read_text())
    prepared = prepare_folds(records, load_features(records, DATA_DIR), folds['folds'])
    labels = [r.label for r in records]
    out = []
    for data, result in zip(prepared, summary['per_fold']):
        y = {part: [labels[i] for i in data['idx'][part]] for part in ('train', 'test')}
        model = _lr(result['C'], folds.get('seed', 0)).fit(data['train'], y['train'])
        scores = model.predict_proba(data['test'])[:, POSITIVE]
        out.append(check('A', result['fold'], y['test'], scores, result['test']['auc_roc']))
    return out


def main(out):
    records = load_manifest(MANIFEST, SCHEME)
    scores = {'A': baseline_folds(records)}
    for name, run in STGT_RUNS.items():
        scores[name] = [stgt_fold(name, run, k, records) for k in range(1, 6)]
    Path(out).write_text(json.dumps(scores, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
