import torch

from src.graph.augmentation import augment_graph_sequence


def _pairs(edge_index):
    return set(map(tuple, edge_index.t().tolist()))


def test_dropped_edges_stay_symmetric(make_seq):
    torch.manual_seed(0)
    seq = make_seq(60, 0)
    aug = augment_graph_sequence(seq, mask_prob=0.3, edge_drop_prob=0.5)
    for a in aug:
        pairs = _pairs(a.edge_index)
        assert all((d, s) in pairs for s, d in pairs)
    assert sum(a.edge_index.shape[1] for a in aug) < sum(s.edge_index.shape[1] for s in seq)


def test_input_not_modified(make_seq):
    seq = make_seq(60, 0)
    before = [(s.x.clone(), s.edge_index.clone(), s.edge_attr.clone()) for s in seq]
    augment_graph_sequence(seq, mask_prob=0.5, edge_drop_prob=0.5)
    for s, (x, ei, ea) in zip(seq, before):
        assert torch.equal(s.x, x) and torch.equal(s.edge_index, ei) and torch.equal(s.edge_attr, ea)


def test_zero_probabilities_is_identity(make_seq):
    seq = make_seq(40, 1)
    aug = augment_graph_sequence(seq, mask_prob=0.0, edge_drop_prob=0.0)
    for s, a in zip(seq, aug):
        assert torch.equal(s.x, a.x) and torch.equal(s.edge_index, a.edge_index)
