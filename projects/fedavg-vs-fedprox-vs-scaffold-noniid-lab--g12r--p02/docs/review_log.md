# Review & Remediation Log — P02 (fedavg-vs-fedprox-vs-scaffold-noniid-lab--g12r--p02)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Eliminated degenerate full-participation convex regime by introducing 40% partial client participation, minibatch SGD, harder noisy quadratic-interaction features, and tuned FedProx mu=0.05.
- Fixed SCAFFOLD partial-participation control-variate weighting (n_k/N_total), disjoint Dirichlet shard reassignment, fixed total step budget in E-sweep, and 2x communication payload tracking.
- Upgraded to 2x2 figure with data-driven zoomed y-axes, reversed log alpha-axis, and dedicated Client Drift panel; visually verified V2 fl_benchmark.png via view_file.

## Post-Remediation Verification

8 seeds (10 clients, 40% participation, minibatch SGD, chance=20%): at alpha=0.05 (40 rounds, E=12) Centralized=79.8%, SCAFFOLD=79.7%, FedProx(mu=0.05)=77.7%, FedAvg=77.6%; under fixed total budget (Rounds x E = 360) at E=36 FedAvg collapses to 65.6% while SCAFFOLD maintains 79.0% with markedly lower parameter drift ||W_k - W_global||_2.
