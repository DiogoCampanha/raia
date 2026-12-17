"""
eval.scoring.stats
==================

The statistics fixed in the protocol: Wilson intervals, exact McNemar,
Wilcoxon signed-rank with effect size, paired and cluster bootstrap, Holm
correction, Cohen's kappa, Fisher's exact test.
"""

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np


def wilson(k: int, n: int, z: float = 1.959964) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    if n == 0:
        return None, None, None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, centre - half), min(1.0, centre + half)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value; b, c are the discordant counts."""
    from scipy.stats import binomtest

    n = b + c
    if n == 0:
        return 1.0
    return float(binomtest(min(b, c), n, 0.5, alternative="two-sided").pvalue)


def wilcoxon(x: Sequence[float], y: Sequence[float]) -> Dict[str, Optional[float]]:
    """Paired Wilcoxon signed-rank (x vs y), with matched-pairs rank-biserial r."""
    from scipy.stats import wilcoxon as w

    d = np.asarray(x, float) - np.asarray(y, float)
    nz = d[d != 0]
    if len(nz) == 0:
        return {"n": len(d), "n_nonzero": 0, "p": 1.0, "r": 0.0, "median_diff": 0.0}
    res = w(nz, zero_method="wilcox", alternative="two-sided")
    ranks = np.argsort(np.argsort(np.abs(nz))) + 1
    rpos = ranks[nz > 0].sum()
    rneg = ranks[nz < 0].sum()
    r = (rpos - rneg) / (rpos + rneg)
    return {"n": len(d), "n_nonzero": int(len(nz)), "p": float(res.pvalue), "r": float(r),
            "median_diff": float(np.median(d)), "mean_diff": float(np.mean(d))}


def bootstrap_mean(values: Sequence[float], n_boot: int = 10000, seed: int = 1) -> Tuple[float, float, float]:
    v = np.asarray(values, float)
    if len(v) == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), (n_boot, len(v)))
    means = v[idx].mean(1)
    return float(v.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def bootstrap_paired_diff(x: Sequence[float], y: Sequence[float], n_boot: int = 10000, seed: int = 1):
    d = np.asarray(x, float) - np.asarray(y, float)
    return bootstrap_mean(d, n_boot, seed)


def cluster_bootstrap_share(clusters: List[List[int]], n_boot: int = 10000, seed: int = 1):
    """Share of 1s over all items, resampling clusters (records) with replacement."""
    clusters = [c for c in clusters if c]
    if not clusters:
        return float("nan"), float("nan"), float("nan")
    k = np.array([sum(c) for c in clusters], float)
    n = np.array([len(c) for c in clusters], float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(clusters), (n_boot, len(clusters)))
    shares = k[idx].sum(1) / n[idx].sum(1)
    return float(k.sum() / n.sum()), float(np.percentile(shares, 2.5)), float(np.percentile(shares, 97.5))


def micro_f1_bootstrap(per_item: List[Tuple[int, int, int]], n_boot: int = 10000, seed: int = 1):
    """Micro F1 from (tp, fp, fn) per scenario, bootstrap over scenarios."""
    a = np.asarray(per_item, float)
    if len(a) == 0:
        return float("nan"), float("nan"), float("nan")

    def f1(m):
        tp, fp, fn = m.sum(0)
        return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 1.0

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), (n_boot, len(a)))
    boots = [f1(a[i]) for i in idx]
    return float(f1(a)), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def holm(pvalues: Dict[str, float]) -> Dict[str, float]:
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m = len(items)
    out, running = {}, 0.0
    for i, (k, p) in enumerate(items):
        adj = min(1.0, (m - i) * p)
        running = max(running, adj)
        out[k] = running
    return out


def cohen_kappa(a: Sequence, b: Sequence) -> Optional[float]:
    from sklearn.metrics import cohen_kappa_score

    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(pairs) < 2:
        return None
    xs, ys = zip(*pairs)
    if len(set(xs) | set(ys)) == 1:
        return 1.0
    return float(cohen_kappa_score(xs, ys))


def kappa_ci(a: Sequence, b: Sequence, n_boot: int = 2000, seed: int = 1) -> Tuple[Optional[float], float, float]:
    k = cohen_kappa(a, b)
    if k is None:
        return None, float("nan"), float("nan")
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    rnd = random.Random(seed)
    boots = []
    for _ in range(n_boot):
        s = [pairs[rnd.randrange(len(pairs))] for _ in pairs]
        v = cohen_kappa([p[0] for p in s], [p[1] for p in s])
        if v is not None and not math.isnan(v):
            boots.append(v)
    return k, float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def fisher(k1: int, n1: int, k2: int, n2: int) -> float:
    from scipy.stats import fisher_exact

    return float(fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])[1])


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def prf(pred, gold) -> Tuple[int, int, int]:
    p, g = set(pred), set(gold)
    return len(p & g), len(p - g), len(g - p)


def f1_of(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 1.0


def fmt_ci(est, lo, hi, pct: bool = True, nd: int = 1) -> str:
    if est is None or (isinstance(est, float) and math.isnan(est)):
        return "n/a"
    if pct:
        return f"{100 * est:.{nd}f}% [{100 * lo:.{nd}f}, {100 * hi:.{nd}f}]"
    return f"{est:.3f} [{lo:.3f}, {hi:.3f}]"
