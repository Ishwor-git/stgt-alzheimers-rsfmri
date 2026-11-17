import torch
import torch.nn.functional as F

from tests.shared import D_MODEL, N_ROIS


def test_forward_shapes_and_masked_pooling(tiny_model, make_seq):
    seqs = [make_seq(60, 0), make_seq(40, 1)]  # 11 and 7 windows
    logits, z_G, window_weights, roi_weights = tiny_model(seqs)
    assert logits.shape == (2, 3)
    assert z_G.shape == (2, D_MODEL)
    assert window_weights.shape == (2, N_ROIS, 11)
    assert roi_weights.shape == (2, N_ROIS)
    assert torch.all(window_weights[1, :, 7:] == 0)  # padded windows get no weight
    torch.testing.assert_close(window_weights.sum(-1), torch.ones(2, N_ROIS))


def test_single_sequence_input(tiny_model, make_seq):
    logits = tiny_model(make_seq(40, 1))[0]
    assert logits.shape == (1, 3)


def test_padding_invariance(tiny_model, make_seq):
    tiny_model.eval()
    short, long = make_seq(40, 1), make_seq(60, 0)
    with torch.no_grad():
        alone = tiny_model([short])[0][0]
        batched = tiny_model([long, short])[0][1]
    torch.testing.assert_close(alone, batched, atol=1e-5, rtol=1e-4)


def test_gradients_reach_all_parameters(tiny_model, make_seq):
    seqs = [make_seq(60, 0), make_seq(40, 1)]
    logits, z_G, _, _ = tiny_model(seqs)
    loss = F.cross_entropy(logits, torch.tensor([0, 2])) + tiny_model.project(z_G).pow(2).mean()
    loss.backward()
    missing = [n for n, p in tiny_model.named_parameters() if p.requires_grad and p.grad is None]
    assert not missing, f"no gradient for: {missing}"


def test_attention_outputs(tiny_model, make_seq):
    seqs = [make_seq(60, 0), make_seq(40, 1)]
    emb, mask, attn = tiny_model.spatial_encoder(seqs, return_attention=True)
    assert emb.shape == (2, 11, N_ROIS, D_MODEL)
    assert mask.sum(1).tolist() == [11, 7]
    assert len(attn) == 2 and len(attn[0]) == 11 and len(attn[1]) == 7
    ei, w = attn[1][0]
    assert ei.min() >= 0 and ei.max() < N_ROIS  # window-local indices
    out, t_attn = tiny_model.temporal_encoder(emb, mask, return_attention=True)
    assert out.shape == emb.shape
    assert t_attn[0].shape == (2, N_ROIS, 2, 11, 11)
