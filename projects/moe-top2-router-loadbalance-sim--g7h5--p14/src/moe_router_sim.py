import json
import numpy as np

def softmax(x):
    e = np.exp(x - np.max(x, axis=-1, keepdims=True))
    return e / np.sum(e, axis=-1, keepdims=True)

def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))

def simulate_token_choice(logits, k=2, cap_factor=1.25, seed=0):
    T, E = logits.shape
    if k < 1 or k > E:
        raise ValueError(f"k={k} must be in [1, {E}]")
    rng = np.random.default_rng(seed)
    # Tiny deterministic jitter breaks exact ties uniformly (fixes uniform-logits bias)
    probs = softmax(logits) + rng.uniform(0.0, 1e-9, size=logits.shape)
    cap = max(1, int(np.ceil((T * k / E) * cap_factor)))
    loads = np.zeros(E, dtype=int)
    dropped = 0
    order = rng.permutation(T)  # unbiased token arrival order
    for t in order:
        top_e = np.argsort(probs[t])[::-1][:k]
        for e in top_e:
            if loads[e] < cap:
                loads[e] += 1
            else:
                dropped += 1
    cv = float(np.std(loads) / max(np.mean(loads), 1e-9))
    return {"drop_rate": round(dropped / (T * k), 4), "load_cv": round(cv, 4), "max_load": int(np.max(loads)), "cap": cap}

def simulate_expert_choice(logits, k=2):
    T, E = logits.shape
    probs = softmax(logits)
    cap = min(T, max(1, int(np.ceil(T * k / E))))
    token_hits = np.zeros(T, dtype=int)
    loads = np.zeros(E, dtype=int)
    for e in range(E):
        top_t = np.argsort(probs[:, e])[::-1][:cap]
        token_hits[top_t] += 1
        loads[e] = len(top_t)
    cv = float(np.std(loads) / max(np.mean(loads), 1e-9))
    return {"zero_routed_token_rate": round(float(np.mean(token_hits == 0)), 4), "load_cv": round(cv, 4), "cap": cap}

def simulate_aux_loss_free(logits_batches, k=2, cap_factor=1.25, gamma=0.05, seed=0):
    if not logits_batches:
        raise ValueError("logits_batches must be non-empty")
    rng = np.random.default_rng(seed)
    E = logits_batches[0].shape[1]
    bias = np.zeros(E)
    last_metrics = None
    for logits in logits_batches:
        T = logits.shape[0]
        # DeepSeek-V3 style: sigmoid affinity + dynamic bias for routing selection only
        scores = _sigmoid(logits) + bias[None, :] + rng.uniform(0.0, 1e-9, size=logits.shape)
        cap = max(1, int(np.ceil((T * k / E) * cap_factor)))
        loads = np.zeros(E, dtype=int)
        dropped = 0
        for t in rng.permutation(T):
            top_e = np.argsort(scores[t])[::-1][:k]
            for e in top_e:
                if loads[e] < cap:
                    loads[e] += 1
                else:
                    dropped += 1
        avg_load = (T * k) / E
        bias = np.clip(bias - gamma * np.sign(loads - avg_load), -2.0, 2.0)
        cv = float(np.std(loads) / max(np.mean(loads), 1e-9))
        last_metrics = {"drop_rate": round(dropped / (T * k), 4), "load_cv": round(cv, 4), "max_load": int(np.max(loads)), "cap": cap}
    return last_metrics

def run_demo():
    rng = np.random.default_rng(42)
    E, T = 8, 512
    skew = np.array([2.2, 1.8, 0.5, 0.2, -0.4, -0.8, -1.5, -2.0])
    batches = [rng.normal(0.0, 1.0, size=(T, E)) + skew[None, :] for _ in range(30)]
    out = {
        "top1_skewed": simulate_token_choice(batches[-1], k=1, cap_factor=1.25),
        "top2_skewed": simulate_token_choice(batches[-1], k=2, cap_factor=1.25),
        "expert_choice_skewed": simulate_expert_choice(batches[-1], k=2),
        "aux_loss_free_after_30_steps": simulate_aux_loss_free(batches, k=2, cap_factor=1.25, gamma=0.05),
    }
    print(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    run_demo()
