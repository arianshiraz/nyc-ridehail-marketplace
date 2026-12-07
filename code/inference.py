"""Two-way fixed-effects regressions with zone-clustered errors and the wild cluster restricted
bootstrap (research design section 5, common inference).

fe_ols(y, X, zone, week, cluster) estimates y = zone FE + week FE + X b + e by OLS. For each
coefficient k it reports the cluster-robust standard error (CR1: G/(G-1) * (N-1)/(N-K)), the
t statistic, a p-value from the t distribution with G-1 degrees of freedom and, if asked,
the wild cluster restricted bootstrap p-value: the model is re-estimated with b_k = 0 imposed,
its residuals are multiplied by Webb weights drawn once per cluster, and the t statistic of
b_k is recomputed on each bootstrap sample; p is the share of |t*| >= |t|.

The bootstrap uses the Frisch-Waugh-Lovell form. With Z the nuisance regressors (fixed
effects and the other X columns), x~ = M_Z x and restricted residuals e_r = M_Z y, every
bootstrap draw needs only cluster-level sums, so 9,999 draws cost little.
"""
import numpy as np
from scipy import sparse
from scipy import stats

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


def _codes(a):
    _, inv = np.unique(np.asarray(a), return_inverse=True)
    return inv


def fe_design(zone, week):
    """Dense dummy matrix: every zone, and every week but the first."""
    z, w = _codes(zone), _codes(week)
    n = len(z)
    Dz = np.zeros((n, z.max() + 1))
    Dz[np.arange(n), z] = 1.0
    Dw = np.zeros((n, w.max() + 1))
    Dw[np.arange(n), w] = 1.0
    return np.hstack([Dz, Dw[:, 1:]])


class _Proj:
    def __init__(self, Z):
        self.Z = Z
        self.inv = np.linalg.pinv(Z.T @ Z)
        self.rank = np.linalg.matrix_rank(Z.T @ Z)

    def resid(self, v):
        return v - self.Z @ (self.inv @ (self.Z.T @ v))


def wcr_pvalue(yt_r, xt, Zp, g, G, tstat, kappa, B, seed):
    """Wild cluster restricted bootstrap p-value for one coefficient (see module docstring)."""
    E = sparse.csr_matrix((np.ones(len(g)), (np.arange(len(g)), g)), shape=(len(g), G))
    a = np.bincount(g, weights=xt * yt_r, minlength=G)
    P = (E.T @ (Zp.Z * yt_r[:, None])).T          # k x G : sum over cluster of Z_i e_r,i
    Q = E.T @ (Zp.Z * xt[:, None])                # G x k : sum over cluster of x~_i Z_i
    R = np.diag(a) - Q @ (Zp.inv @ P)             # cluster scores of M_Z(e_r * w) are R @ w
    c = np.bincount(g, weights=xt * xt, minlength=G)
    xx = c.sum()
    rng = np.random.default_rng(seed)
    exceed, done = 0, 0
    while done < B:
        b = min(2000, B - done)
        W = WEBB[rng.integers(0, 6, size=(G, b))]
        S1 = R @ W
        beta = S1.sum(axis=0) / xx
        scores = S1 - c[:, None] * beta
        se = np.sqrt(kappa * (scores ** 2).sum(axis=0)) / xx
        exceed += int((np.abs(beta / se) >= abs(tstat)).sum())
        done += b
    return exceed / B


def fe_ols(y, X, names, zone, week, cluster, boot=(), B=9999, seed=20261117):
    """y: (n,), X: (n, p). boot: names of coefficients to bootstrap. Returns a list of dicts."""
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    D = fe_design(zone, week)
    g = _codes(cluster)
    G, n = g.max() + 1, len(y)
    full = _Proj(np.hstack([D, X]))
    K = full.rank
    kappa = G / (G - 1) * (n - 1) / (n - K)
    out = []
    for k, name in enumerate(names):
        others = np.delete(X, k, axis=1)
        Zp = _Proj(np.hstack([D, others]))
        xt = Zp.resid(X[:, k])
        yt = Zp.resid(y)
        xx = xt @ xt
        beta = xt @ yt / xx
        u = yt - xt * beta
        s = np.bincount(g, weights=xt * u, minlength=G)
        se = np.sqrt(kappa * (s ** 2).sum()) / xx
        t = beta / se
        row = {"term": name, "coef": beta, "se_cluster": se, "t": t,
               "p_t": 2 * stats.t.sf(abs(t), G - 1), "n": n, "clusters": G}
        if name in boot:
            row["p_wcr_boot"] = wcr_pvalue(yt, xt, Zp, g, G, t, kappa, B, seed)
            row["boot_draws"] = B
        out.append(row)
    return out


def check_against_dummies(y, X, zone, week, cluster):
    """Cross-check: coefficients and CR1 errors from one full dummy regression."""
    D = fe_design(zone, week)
    A = np.hstack([D, X])
    inv = np.linalg.pinv(A.T @ A)
    b = inv @ (A.T @ y)
    u = y - A @ b
    g = _codes(cluster)
    G, n, K = g.max() + 1, len(y), np.linalg.matrix_rank(A.T @ A)
    S = np.zeros((A.shape[1], A.shape[1]))
    for c in range(G):
        sc = A[g == c].T @ u[g == c]
        S += np.outer(sc, sc)
    V = G / (G - 1) * (n - 1) / (n - K) * inv @ S @ inv
    p = X.shape[1]
    return b[-p:], np.sqrt(np.diag(V)[-p:])
