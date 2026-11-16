"""
Subject dataset
----------------
Maps scan records to (graph_sequence, label) pairs.

Graph sequences are built once per scan and cached in memory, plus
optionally on disk (one .pt per scan). The disk cache lives in a folder
named after a hash of the graph-construction settings, so changing e.g.
`window_seconds` never reuses stale graphs.
"""

import hashlib
import random
from pathlib import Path

import torch

from ..graph.graph_construction import build_graph_sequence_from_scan
from .data_sources import load_roi_timeseries


class ADNISubjectDataset:

    def __init__(self, records, cfg):
        self.records = list(records)
        self.cfg = cfg
        self._memory = {}
        self._disk = None
        if cfg.cache_dir:
            key = (f"{cfg.window_seconds}-{cfg.stride_seconds}-{cfg.target_tr}-"
                   f"{cfg.top_k_edges}-{cfg.n_rois}-{cfg.synthetic}")
            tag = hashlib.md5(key.encode()).hexdigest()[:10]
            self._disk = Path(cfg.cache_dir) / tag  # new folder whenever graph settings change
            self._disk.mkdir(parents=True, exist_ok=True)

    def __len__(self):
        return len(self.records)

    def _build(self, record):
        cfg = self.cfg
        ts = load_roi_timeseries(record, cfg)
        return build_graph_sequence_from_scan(
            ts,
            record.tr,
            window_seconds=cfg.window_seconds,
            stride_seconds=cfg.stride_seconds,
            target_tr=cfg.target_tr,
            top_k=cfg.top_k_edges,
        )

    def graph_sequence(self, record):
        if record.scan_id in self._memory:
            return self._memory[record.scan_id]
        path = self._disk / f"{record.scan_id}.pt" if self._disk else None
        if path is not None and path.exists():
            seq = torch.load(path, weights_only=False)  # our own cache files only
        else:
            seq = self._build(record)
            if path is not None:
                torch.save(seq, path)
        self._memory[record.scan_id] = seq
        return seq

    def __getitem__(self, i):
        record = self.records[i]
        return self.graph_sequence(record), record.label

    def iterate_batches(self, batch_size, shuffle=False, epoch=0):
        """Yields (list of graph sequences, label tensor). Never drops subjects."""
        order = list(range(len(self)))
        if shuffle:
            random.Random(self.cfg.seed + epoch).shuffle(order)
        for start in range(0, len(order), batch_size):
            items = [self[i] for i in order[start:start + batch_size]]
            yield (
                [seq for seq, _ in items],
                torch.tensor([label for _, label in items], dtype=torch.long),
            )
