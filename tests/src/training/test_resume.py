"""Pause/resume of the training loop (src/training/train.py + resume_state.py)."""

import os
import random
import signal

import numpy as np
import pytest
import torch

import src.training.train as train_module
from src.training.config import TrainConfig
from src.training.interrupts import sigterm_as_interrupt
from src.training.resume_state import (
    load_resume_state,
    rng_state,
    save_resume_state,
    set_rng_state,
)
from src.training.train import main


def tiny_cfg(tmp_path, **overrides):
    values = dict(
        synthetic=True, n_synthetic_subjects=12, synthetic_visits=1, n_rois=60,
        window_seconds=30.0, stride_seconds=15.0, top_k_edges=4,
        d_model=8, gat_hidden=8, gat_heads=2, transformer_heads=2, transformer_layers=1,
        transformer_ff=16, classifier_hidden=8, proj_dim=8,
        epochs=3, batch_size=4, device="cpu",
        split_path=str(tmp_path / "split.json"),
        checkpoint_path=str(tmp_path / "model.pt"),
        resume_path=str(tmp_path / "resume.pt"),
        cache_dir=str(tmp_path / "cache"),
    )
    values.update(overrides)
    return TrainConfig(**values)


def stop_at_call(monkeypatch, n, exc):
    """Make the n-th run_epoch call (1-based; 2 per epoch: train, val) raise `exc`."""
    real, calls = train_module.run_epoch, {"n": 0}

    def flaky(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == n:
            raise exc
        return real(*args, **kwargs)

    monkeypatch.setattr(train_module, "run_epoch", flaky)


def test_paused_and_resumed_run_equals_uninterrupted_run(tmp_path, monkeypatch):
    model_ref, results_ref = main(tiny_cfg(tmp_path / "ref"))

    cfg = tiny_cfg(tmp_path / "paused")
    with monkeypatch.context() as m:
        stop_at_call(m, 3, KeyboardInterrupt())       # during epoch 2's training pass
        with pytest.raises(KeyboardInterrupt):
            main(cfg)
    assert load_resume_state(cfg.resume_path)["epoch"] == 1
    assert not os.path.exists(cfg.checkpoint_path)

    model, results = main(cfg)

    ref_state, state = model_ref.state_dict(), model.state_dict()
    assert all(torch.equal(ref_state[k], state[k]) for k in ref_state)
    assert results["test"]["confusion_matrix"] == results_ref["test"]["confusion_matrix"]
    assert results["test"]["loss"] == pytest.approx(results_ref["test"]["loss"])
    assert torch.load(cfg.checkpoint_path, weights_only=False)["best_epoch"] == \
        torch.load(tiny_cfg(tmp_path / "ref").checkpoint_path, weights_only=False)["best_epoch"]
    assert not os.path.exists(cfg.resume_path)        # finished runs leave no resume state


def test_crash_saves_state_and_reraises(tmp_path, monkeypatch):
    cfg = tiny_cfg(tmp_path)
    stop_at_call(monkeypatch, 5, RuntimeError("CUDA out of memory (simulated)"))  # epoch 3
    with pytest.raises(RuntimeError, match="simulated"):
        main(cfg)
    state = load_resume_state(cfg.resume_path)
    assert state["epoch"] == 2
    assert 1 <= state["best_epoch"] <= 2 and state["best_state"] is not None
    assert not os.path.exists(cfg.resume_path + ".tmp")


def test_stop_before_first_epoch_saves_nothing(tmp_path, monkeypatch, capsys):
    cfg = tiny_cfg(tmp_path)
    stop_at_call(monkeypatch, 1, KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        main(cfg)
    assert not os.path.exists(cfg.resume_path)
    assert "nothing to save" in capsys.readouterr().out


def test_failure_after_last_epoch_resumes_at_test_step(tmp_path, monkeypatch):
    cfg = tiny_cfg(tmp_path, epochs=2)
    with monkeypatch.context() as m:
        stop_at_call(m, 5, RuntimeError("disk full (simulated)"))   # the test-set pass
        with pytest.raises(RuntimeError):
            main(cfg)
    assert load_resume_state(cfg.resume_path)["epoch"] == 2

    calls = {"n": 0}
    real = train_module.run_epoch

    def counting(*args, **kwargs):
        calls["n"] += 1
        return real(*args, **kwargs)

    monkeypatch.setattr(train_module, "run_epoch", counting)
    main(cfg)
    assert calls["n"] == 1                            # only the test pass, no retraining
    assert os.path.exists(cfg.checkpoint_path)


def test_changed_settings_are_refused_but_more_epochs_allowed(tmp_path, monkeypatch):
    cfg = tiny_cfg(tmp_path)
    with monkeypatch.context() as m:
        stop_at_call(m, 3, KeyboardInterrupt())
        with pytest.raises(KeyboardInterrupt):
            main(cfg)

    with pytest.raises(ValueError, match=r"lr: 0\.001 -> 0\.01[\s\S]*--fresh"):
        main(tiny_cfg(tmp_path, lr=0.01))
    assert os.path.exists(cfg.resume_path)            # refusing keeps the saved state

    _, results = main(tiny_cfg(tmp_path, epochs=4))   # raising epochs is fine
    assert results["test"]["confusion_matrix"]


def test_fresh_discards_saved_state(tmp_path, monkeypatch, capsys):
    cfg = tiny_cfg(tmp_path, epochs=2)
    with monkeypatch.context() as m:
        stop_at_call(m, 3, KeyboardInterrupt())
        with pytest.raises(KeyboardInterrupt):
            main(cfg)
    main(tiny_cfg(tmp_path, epochs=2, lr=0.01), fresh=True)   # would be refused without --fresh
    out = capsys.readouterr().out
    assert "--fresh: discarded" in out and "Resuming" not in out
    assert not os.path.exists(cfg.resume_path)


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def test_rng_state_round_trips_through_a_weights_only_file(tmp_path):
    seed_all(1)
    save_resume_state(tmp_path / "s.pt", {"format": 1, "rng": rng_state()})
    expected = (random.random(), np.random.rand(), torch.rand(1).item())

    seed_all(2)
    set_rng_state(load_resume_state(tmp_path / "s.pt")["rng"])
    assert (random.random(), np.random.rand(), torch.rand(1).item()) == expected


def test_unknown_format_is_refused(tmp_path):
    save_resume_state(tmp_path / "s.pt", {"format": 999})
    with pytest.raises(ValueError, match="--fresh"):
        load_resume_state(tmp_path / "s.pt")


def test_sigterm_becomes_keyboard_interrupt_only_inside_the_context():
    before = signal.getsignal(signal.SIGTERM)
    with pytest.raises(KeyboardInterrupt):
        with sigterm_as_interrupt():
            os.kill(os.getpid(), signal.SIGTERM)   # handled as soon as the call returns
    assert signal.getsignal(signal.SIGTERM) is before
