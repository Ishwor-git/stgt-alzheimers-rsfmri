import math

import pytest
import torch

from src.training.losses import contrastive_loss, nt_xent_loss


def test_identical_views_score_lower_than_random():
    torch.manual_seed(0)
    z = torch.randn(8, 16)
    assert nt_xent_loss(z, z.clone()) < nt_xent_loss(z, torch.randn(8, 16))


def test_known_value_for_orthogonal_embeddings():
    # 4 orthogonal subjects, identical views, tau=0.5: positive sim = 2,
    # 6 negatives with sim 0 -> loss = log(1 + 6 * e^-2)
    z = torch.eye(4)
    expected = math.log(1 + 6 * math.exp(-2))
    assert nt_xent_loss(z, z.clone(), temperature=0.5).item() == pytest.approx(expected, rel=1e-5)


def test_batch_of_one_raises():
    with pytest.raises(ValueError):
        nt_xent_loss(torch.randn(1, 4), torch.randn(1, 4))


def test_contrastive_loss_backpropagates(tiny_model, make_seq):
    torch.manual_seed(0)
    loss = contrastive_loss(tiny_model, [make_seq(60, 0), make_seq(40, 1)])
    assert torch.isfinite(loss)
    loss.backward()
    assert all(p.grad is not None for p in tiny_model.projector.parameters())
