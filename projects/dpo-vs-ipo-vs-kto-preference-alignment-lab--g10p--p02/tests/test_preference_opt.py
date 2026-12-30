import pathlib
import sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from preference_opt import PrefDataset, generate_dataset, train_preference_model, evaluate_policy


def test_clean_alignment_improves_over_ref():
    full_ds, _ = generate_dataset(600, 8, 10, noise_rate=0.0, length_confound=0.0, seed=7)
    train_ds = PrefDataset(full_ds.phi[:300], full_ds.lengths[:300], full_ds.true_rewards[:300], full_ds.w_idx[:300], full_ds.l_idx[:300])
    test_ds = PrefDataset(full_ds.phi[300:], full_ds.lengths[300:], full_ds.true_rewards[300:], full_ds.w_idx[300:], full_ds.l_idx[300:])
    ref = np.zeros(10)
    for m in ["DPO", "IPO", "KTO", "SimPO"]:
        th = train_preference_model(m, train_ds, ref, beta=0.5, lr=0.25, steps=150)
        ev = evaluate_policy(th, ref, test_ds)
        assert ev["win_rate"] > 0.70, f"{m} win_rate too low: {ev}"
        assert ev["kl"] > 0.0


def test_ipo_bounds_kl_under_noise():
    full_ds, _ = generate_dataset(600, 8, 10, noise_rate=0.25, length_confound=0.0, seed=11)
    train_ds = PrefDataset(full_ds.phi[:300], full_ds.lengths[:300], full_ds.true_rewards[:300], full_ds.w_idx[:300], full_ds.l_idx[:300])
    test_ds = PrefDataset(full_ds.phi[300:], full_ds.lengths[300:], full_ds.true_rewards[300:], full_ds.w_idx[300:], full_ds.l_idx[300:])
    ref = np.zeros(10)
    th_dpo = train_preference_model("DPO", train_ds, ref, beta=0.5, lr=0.25, steps=200)
    th_ipo = train_preference_model("IPO", train_ds, ref, beta=0.5, lr=0.25, steps=200)
    ev_dpo = evaluate_policy(th_dpo, ref, test_ds)
    ev_ipo = evaluate_policy(th_ipo, ref, test_ds)
    assert ev_ipo["kl"] < ev_dpo["kl"], f"Expected IPO KL < DPO KL, got {ev_ipo['kl']} vs {ev_dpo['kl']}"


if __name__ == "__main__":
    test_clean_alignment_improves_over_ref()
    test_ipo_bounds_kl_under_noise()
    print("P02 tests passed!")
