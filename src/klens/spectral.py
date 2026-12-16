from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple
import numpy as np
from scipy.optimize import linear_sum_assignment, nnls
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity

from klens.models import Faction


def sample_rff_weights(
    delta_matrix: np.ndarray,
    num_rff: int = 100,
    seed: int = 42,
    gamma: float = 0.5,
) -> Tuple[np.ndarray, np.ndarray]:
    input_dim = delta_matrix.shape[1]
    rms_norm = float(np.sqrt(np.mean(np.sum(delta_matrix ** 2, axis=1)))) if delta_matrix.size > 0 else 0.0
    scale = max(1e-6, rms_norm)
    rng = np.random.RandomState(seed)
    W_f = rng.normal(0.0, gamma / scale, size=(input_dim, num_rff))
    b_f = rng.uniform(0.0, 2.0 * np.pi, size=(num_rff,))
    return W_f, b_f


def lift_state(delta_matrix: np.ndarray, W_f: np.ndarray, b_f: np.ndarray) -> np.ndarray:
    n_samples = delta_matrix.shape[0]
    num_rff = W_f.shape[1]
    bias = np.ones((n_samples, 1))
    rff_scale = math.sqrt(2.0 / max(1, num_rff))
    rff = rff_scale * (np.cos(delta_matrix @ W_f + b_f) - np.cos(b_f))
    return np.hstack([bias, delta_matrix, rff])


def apply_silent_speaker_carry_forward(
    Z: np.ndarray,
    spoken_mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    T, N, d = Z.shape
    Z_cf = np.array(Z, dtype=float, copy=True)
    norms = np.linalg.norm(Z_cf, axis=2) > 1e-12
    raw_active = (np.asarray(spoken_mask, dtype=bool) & norms) if spoken_mask is not None else norms
    appeared_mask = np.zeros((T, N), dtype=bool)

    for i in range(N):
        has_appeared = False
        last_vec = np.zeros(d, dtype=float)
        for t in range(T):
            if raw_active[t, i]:
                last_vec = Z_cf[t, i].copy()
                has_appeared = True
                appeared_mask[t, i] = True
            elif has_appeared:
                Z_cf[t, i] = last_vec
                appeared_mask[t, i] = True
            else:
                Z_cf[t, i] = 0.0
                appeared_mask[t, i] = False

    return Z_cf, appeared_mask


def _compute_centered_delta(
    Z: np.ndarray,
    active_mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, np.ndarray]:
    T, N, d = Z.shape
    if active_mask is None:
        Z_mean = Z.mean(axis=1, keepdims=True)
        Delta = (Z - Z_mean).reshape(T, N * d)
        return Delta, Z_mean[:, 0, :]

    mask = np.asarray(active_mask, dtype=bool)
    Z_mean = np.zeros((T, d), dtype=float)
    Delta_3d = np.zeros((T, N, d), dtype=float)
    for t in range(T):
        m_t = mask[t]
        if np.any(m_t):
            mean_t = Z[t, m_t].mean(axis=0)
            Z_mean[t] = mean_t
            Delta_3d[t, m_t] = Z[t, m_t] - mean_t
        else:
            mean_t = Z[t].mean(axis=0)
            Z_mean[t] = mean_t
            Delta_3d[t] = Z[t] - mean_t
    return Delta_3d.reshape(T, N * d), Z_mean


def _solve_koopman_spectrum(
    Delta: np.ndarray,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
    solver: str = "auto",
) -> Tuple[float, np.ndarray]:
    T, input_dim = Delta.shape
    if T == 2:
        d0, d1 = Delta[0], Delta[1]
        n0_sq = float(np.dot(d0, d0))
        if n0_sq <= 1e-12:
            abs_l2 = 1.0 if float(np.dot(d1, d1)) > 1e-12 else 0.0
            return abs_l2, np.abs(d1)
        abs_l2 = abs(float(np.dot(d1, d0)) / (n0_sq + ridge_rho))
        return abs_l2, np.abs(d0)

    W_f, b_f = sample_rff_weights(Delta, num_rff=num_rff, seed=seed)
    Psi = lift_state(Delta[:-1, :], W_f, b_f)
    Psi_plus = lift_state(Delta[1:, :], W_f, b_f)

    obs_dim = Psi.shape[1]
    S = Psi.shape[0]
    use_dual = (solver == "dual") or (solver == "auto" and S < obs_dim and obs_dim > 200)

    if use_dual:
        G_dual = Psi @ Psi.T + ridge_rho * np.eye(S)
        A_dual = Psi_plus @ Psi.T
        K_dual = np.linalg.solve(G_dual, A_dual)
        eigenvalues, dual_vecs = np.linalg.eig(K_dual)
        eigenvectors = Psi.T @ dual_vecs
    else:
        G = Psi.T @ Psi + ridge_rho * np.eye(obs_dim)
        A = Psi.T @ Psi_plus
        K_hat = np.linalg.solve(G, A)
        eigenvalues, eigenvectors = np.linalg.eig(K_hat)
        if obs_dim > S:
            top_idx = np.argsort(np.abs(eigenvalues))[::-1][:S]
            eigenvalues = eigenvalues[top_idx]
            eigenvectors = eigenvectors[:, top_idx]

    tol = max(1e-6, 1.0 - unit_filter)
    dist_to_one = np.abs(eigenvalues - 1.0)
    closest_idx = int(np.argmin(dist_to_one))
    if dist_to_one[closest_idx] <= tol and len(eigenvalues) > 1:
        valid_indices = [k for k in range(len(eigenvalues)) if k != closest_idx]
    else:
        valid_indices = list(range(len(eigenvalues)))

    sub_dom_idx = max(valid_indices, key=lambda k: float(np.abs(eigenvalues[k])))
    abs_l2 = float(np.abs(eigenvalues[sub_dom_idx]))
    sub_vec_delta = np.abs(eigenvectors[1 : 1 + input_dim, sub_dom_idx])
    return abs_l2, sub_vec_delta


def compute_subdominant_mode_loadings(
    Z: np.ndarray,
    speakers: Sequence[str],
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
    solver: str = "auto",
    active_mask: Optional[np.ndarray] = None,
) -> dict[str, float]:
    T, N, d = Z.shape
    if N == 0:
        return {}
    if T < 2 or N < 2 or d == 0:
        eq = round(1.0 / N, 4)
        return {spk: eq for spk in speakers}

    Delta, _ = _compute_centered_delta(Z, active_mask=active_mask)
    if float(np.max(np.linalg.norm(Delta, axis=1))) <= 1e-12:
        eq = round(1.0 / N, 4)
        return {spk: eq for spk in speakers}

    _, sub_vec_delta = _solve_koopman_spectrum(
        Delta,
        num_rff=num_rff,
        ridge_rho=ridge_rho,
        unit_filter=unit_filter,
        seed=seed,
        solver=solver,
    )
    mode_3d = sub_vec_delta.reshape(N, d)
    raw_norms = np.linalg.norm(mode_3d, axis=1)
    total = float(np.sum(raw_norms))
    if total <= 1e-12:
        eq = round(1.0 / N, 4)
        return {spk: eq for spk in speakers}
    return {speakers[i]: round(float(raw_norms[i] / total), 4) for i in range(N)}


def compute_koopman_metrics(
    Z: np.ndarray,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    epsilon: float = 0.05,
    unit_filter: float = 0.985,
    seed: int = 42,
    solver: str = "auto",
    active_mask: Optional[np.ndarray] = None,
) -> Tuple[float, int, np.ndarray, np.ndarray]:
    T, N, d = Z.shape
    if T < 2 or N < 2:
        return 0.99, 999, np.zeros((T, N * d)), np.zeros((T, d))

    Delta, Z_mean_2d = _compute_centered_delta(Z, active_mask=active_mask)

    max_delta_norm = float(np.max(np.linalg.norm(Delta, axis=1)))
    if max_delta_norm <= 1e-12:
        return 0.0, 1, Delta, Z_mean_2d
    max_step_diff = float(np.max(np.linalg.norm(np.diff(Delta, axis=0), axis=1)))
    if max_step_diff <= 1e-12:
        return 1.0, 999, Delta, Z_mean_2d

    abs_l2, _ = _solve_koopman_spectrum(
        Delta,
        num_rff=num_rff,
        ridge_rho=ridge_rho,
        unit_filter=unit_filter,
        seed=seed,
        solver=solver,
    )

    if abs_l2 >= 1.0 - 1e-12:
        T_cert = 999
    elif abs_l2 <= 1e-12:
        T_cert = 1
    else:
        denom = -math.log(abs_l2)
        T_pred = math.log(1.0 / epsilon) / (denom + 1e-12)
        T_cert = min(999, int(math.ceil(T_pred)))

    return abs_l2, T_cert, Delta, Z_mean_2d


def compute_multi_cluster_residuals(
    Z: np.ndarray,
    n_clusters: Optional[int] = None,
    seed: int = 42,
    active_mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    is_2d = False
    if Z.ndim == 2:
        is_2d = True
        Z = Z[np.newaxis, :, :]
        if active_mask is not None and active_mask.ndim == 1:
            active_mask = active_mask[np.newaxis, :]

    T, N, d = Z.shape
    mask = np.asarray(active_mask, dtype=bool) if active_mask is not None else np.ones((T, N), dtype=bool)

    local_residuals = np.zeros((T, N))
    cluster_assignments = np.full((T, N), -1, dtype=int)
    centroids_list = []

    for t in range(T):
        active_idx = np.where(mask[t])[0]
        if len(active_idx) == 0:
            active_idx = np.arange(N)
        states_t = Z[t, active_idx]
        active_speakers = [f"Agent_{i}" for i in active_idx]
        n_act = len(active_idx)

        factions = cluster_factions(states_t, active_speakers, similarity_threshold=0.60)
        multi_member = [f for f in factions if len(f.members) >= 2]

        if len(multi_member) >= 1:
            spk_to_local = {s: idx for idx, s in enumerate(active_speakers)}
            viable_centers = np.array([
                states_t[[spk_to_local[s] for s in f.members]].mean(axis=0)
                for f in multi_member
            ])
        else:
            k = n_clusters if n_clusters is not None else min(4, max(2, n_act // 3))
            unique_states = len(np.unique(states_t, axis=0))
            cur_k = max(1, min(k, unique_states))
            if cur_k < 2:
                viable_centers = states_t.mean(axis=0, keepdims=True)
            else:
                kmeans = KMeans(n_clusters=cur_k, random_state=seed, n_init="auto").fit(states_t)
                centers = kmeans.cluster_centers_
                labels = kmeans.labels_
                counts = np.bincount(labels, minlength=cur_k)
                viable_idx = np.where(counts >= 2)[0]
                if len(viable_idx) == 0:
                    viable_idx = np.arange(cur_k)
                viable_centers = centers[viable_idx]

        centroids_list.append(viable_centers)
        dists_to_clusters = np.linalg.norm(states_t[:, np.newaxis, :] - viable_centers[np.newaxis, :, :], axis=2)
        local_residuals[t, active_idx] = np.min(dists_to_clusters, axis=1)
        raw_labels = np.argmin(dists_to_clusters, axis=1)

        if t == 0:
            aligned_centers = viable_centers.copy()
            aligned_ids = list(range(viable_centers.shape[0]))
            next_cluster_id = viable_centers.shape[0]
            cluster_assignments[t, active_idx] = raw_labels
        else:
            prev_centers = aligned_centers
            prev_ids = aligned_ids
            cost = np.linalg.norm(
                prev_centers[:, np.newaxis, :] - viable_centers[np.newaxis, :, :],
                axis=2,
            )
            row_ind, col_ind = linear_sum_assignment(cost)
            col_to_id: dict[int, int] = {}
            for r_i, c_i in zip(row_ind, col_ind):
                col_to_id[int(c_i)] = prev_ids[int(r_i)]
            for c_i in range(viable_centers.shape[0]):
                if c_i not in col_to_id:
                    col_to_id[c_i] = next_cluster_id
                    next_cluster_id += 1
            aligned_ids = [col_to_id[c_i] for c_i in range(viable_centers.shape[0])]
            aligned_centers = viable_centers.copy()
            cluster_assignments[t, active_idx] = np.array([col_to_id[int(lbl)] for lbl in raw_labels], dtype=int)

    max_k_found = max(c.shape[0] for c in centroids_list)
    centroids_arr = np.zeros((T, max_k_found, d))
    for t, c in enumerate(centroids_list):
        centroids_arr[t, :c.shape[0], :] = c

    if is_2d:
        return local_residuals[0], cluster_assignments[0], centroids_arr[0]
    return local_residuals, cluster_assignments, centroids_arr


def detect_cluster_migrations(
    cluster_assignments: np.ndarray,
    speakers: Sequence[str],
    centroids: Optional[np.ndarray] = None,
) -> List[str]:
    if cluster_assignments.ndim == 1:
        return []

    T, N = cluster_assignments.shape
    aligned = np.array(cluster_assignments, dtype=int, copy=True)

    if centroids is not None and centroids.ndim == 3 and centroids.shape[0] == T:
        prev_c = centroids[0]
        prev_valid = [k for k in range(prev_c.shape[0]) if np.linalg.norm(prev_c[k]) > 1e-12]
        prev_ids = list(prev_valid)
        next_id = (max(prev_ids) + 1) if prev_ids else 0
        for t in range(1, T):
            curr_c = centroids[t]
            curr_valid = [k for k in range(curr_c.shape[0]) if np.linalg.norm(curr_c[k]) > 1e-12]
            if prev_valid and curr_valid:
                cost = np.linalg.norm(
                    prev_c[prev_valid, np.newaxis, :] - curr_c[np.newaxis, curr_valid, :],
                    axis=2,
                )
                row_ind, col_ind = linear_sum_assignment(cost)
                remap: dict[int, int] = {}
                for r_i, c_i in zip(row_ind, col_ind):
                    remap[curr_valid[int(c_i)]] = prev_ids[int(r_i)]
                for k_c in curr_valid:
                    if k_c not in remap:
                        remap[k_c] = next_id
                        next_id += 1
                for i in range(N):
                    if aligned[t, i] in remap:
                        aligned[t, i] = remap[aligned[t, i]]
                prev_c = curr_c
                prev_valid = curr_valid
                prev_ids = [remap[k_c] for k_c in curr_valid]

    migrations: List[str] = []
    for t in range(1, T):
        for i in range(N):
            prev_c_id = aligned[t - 1, i]
            curr_c_id = aligned[t, i]
            if prev_c_id < 0 or curr_c_id < 0:
                continue
            if prev_c_id != curr_c_id:
                migrations.append(
                    f"{speakers[i]} (Cluster {prev_c_id + 1} -> Cluster {curr_c_id + 1} at Round {t + 1})"
                )
    return migrations


def classify_geometric_triad(
    Z: np.ndarray,
    speakers: Sequence[str],
    seed: int = 42,
    active_mask: Optional[np.ndarray] = None,
    threshold_mode: str = "adaptive",
) -> Tuple[dict[str, str], Optional[str]]:
    T, N, d = Z.shape
    if N == 0:
        return {}, None
    if N == 1 or d == 0:
        return {speakers[0]: "Consensus"}, None

    mask = np.asarray(active_mask, dtype=bool) if active_mask is not None else np.ones((T, N), dtype=bool)
    Delta_flat, Z_mean_2d = _compute_centered_delta(Z, active_mask=active_mask)
    Delta_3d = Delta_flat.reshape(T, N, d)

    d_global = np.zeros(N, dtype=float)
    mean_delta = np.zeros((N, d), dtype=float)
    for i in range(N):
        act_t = np.where(mask[:, i])[0]
        if len(act_t) > 0:
            d_global[i] = float(np.linalg.norm(Delta_3d[act_t, i], axis=1).mean())
            mean_delta[i] = Delta_3d[act_t, i].mean(axis=0)
        else:
            d_global[i] = float(np.linalg.norm(Delta_3d[:, i], axis=1).mean())
            mean_delta[i] = Delta_3d[:, i].mean(axis=0)

    local_res, _, _ = compute_multi_cluster_residuals(Z, seed=seed, active_mask=active_mask)
    d_local = np.zeros(N, dtype=float)
    for i in range(N):
        act_t = np.where(mask[:, i])[0]
        d_local[i] = float(local_res[act_t, i].mean()) if len(act_t) > 0 else float(local_res[:, i].mean())

    med_loc = float(np.median(d_local))
    mad_loc = float(np.median(np.abs(d_local - med_loc)))
    loc_std = float(np.std(d_local))

    transverse = np.zeros(N, dtype=float)
    has_drift = False
    if T >= 2:
        drift = Z_mean_2d[-1] - Z_mean_2d[0]
        drift_norm = float(np.linalg.norm(drift))
        if drift_norm > 1e-6:
            has_drift = True
            for i in range(N):
                act_t = np.where(mask[:, i])[0]
                t_start = int(act_t[0]) if len(act_t) > 0 else 0
                t_end = int(act_t[-1]) if len(act_t) > 0 else T - 1
                vel = Z[t_end, i] - Z[t_start, i]
                vel_norm = float(np.linalg.norm(vel))
                if vel_norm > 1e-6:
                    c = float(np.clip(np.dot(vel, drift) / (vel_norm * drift_norm), -1.0, 1.0))
                    transverse[i] = 1.0 - abs(c)
                else:
                    transverse[i] = 0.5

    ortho_flags = np.zeros(N, dtype=bool)
    for i in range(N):
        if mad_loc > 1e-12:
            loc_z = 0.6745 * (d_local[i] - med_loc) / mad_loc
        elif loc_std > 1e-12:
            loc_z = (d_local[i] - med_loc) / loc_std
        else:
            loc_z = 0.0
        is_local_isolated = (d_local[i] > max(1.5 * med_loc, 1e-6)) and (loc_z >= 1.5)
        if has_drift:
            ortho_flags[i] = is_local_isolated and (transverse[i] >= 0.45)
        else:
            ortho_flags[i] = is_local_isolated

    substantive_idx = np.where(~ortho_flags)[0]
    term_active = np.where(mask[-1] & (~ortho_flags))[0]
    if len(term_active) >= 2:
        svd_mat = Delta_3d[-1, term_active]
    elif len(substantive_idx) >= 2:
        svd_mat = mean_delta[substantive_idx]
    else:
        svd_mat = mean_delta
    if float(np.linalg.norm(svd_mat)) <= 1e-12:
        svd_mat = mean_delta

    if float(np.linalg.norm(svd_mat)) > 1e-12:
        _, _, Vt = np.linalg.svd(svd_mat, full_matrices=False)
        v1 = Vt[0]
        ref_vec = Z[-1, term_active].mean(axis=0) if len(term_active) > 0 else Z_mean_2d[-1]
        if float(np.linalg.norm(ref_vec)) > 1e-9:
            if float(np.dot(v1, ref_vec)) < 0.0:
                v1 = -v1
        else:
            projs = mean_delta @ v1
            if float(np.sum(projs)) < 0.0:
                v1 = -v1
    else:
        v1 = np.zeros(d, dtype=float)

    axis_cos = np.zeros(N, dtype=float)
    v1_norm = float(np.linalg.norm(v1))
    if v1_norm > 1e-12:
        for i in range(N):
            vec = Delta_3d[-1, i] if mask[-1, i] else mean_delta[i]
            vn = float(np.linalg.norm(vec))
            if vn > 1e-12:
                axis_cos[i] = float(np.clip(np.dot(vec, v1) / (vn * v1_norm), -1.0, 1.0))

    if not has_drift:
        for i in range(N):
            if ortho_flags[i] and abs(axis_cos[i]) >= 0.70:
                ortho_flags[i] = False

    sub_dg = d_global[substantive_idx] if len(substantive_idx) >= 2 else d_global
    mu_g = float(np.mean(sub_dg))
    sd_g = float(np.std(sub_dg))

    if threshold_mode == "adaptive" and len(substantive_idx) >= 4:
        sub_cos = axis_cos[substantive_idx]
        med_c = float(np.median(sub_cos))
        mad_c = float(np.median(np.abs(sub_cos - med_c)))
        scale_c = (mad_c / 0.6745) if mad_c > 1e-12 else float(np.std(sub_cos))
        if scale_c > 1e-12:
            contrarian_cos_thresh = float(np.clip(med_c - 1.5 * scale_c, -0.60, -0.35))
        else:
            contrarian_cos_thresh = -0.60
    else:
        contrarian_cos_thresh = -0.60

    roles: dict[str, str] = {}
    contrarian_candidates: List[Tuple[float, str]] = []

    for i, spk in enumerate(speakers):
        is_contrarian = (axis_cos[i] <= contrarian_cos_thresh) and (d_global[i] >= max(mu_g * 0.85, 1e-6))
        is_outlier = (sd_g > 1e-12) and (d_global[i] > mu_g + 1.5 * sd_g)

        if ortho_flags[i]:
            roles[spk] = "Orthogonal"
        elif is_contrarian:
            roles[spk] = "Contrarian"
            contrarian_candidates.append((axis_cos[i], spk))
        elif is_outlier:
            roles[spk] = "Outlier"
        else:
            roles[spk] = "Consensus"

    contrarian_detected = min(contrarian_candidates, key=lambda item: item[0])[1] if contrarian_candidates else None
    return roles, contrarian_detected


def compute_orthogonal_significance(
    Z: np.ndarray,
    speakers: Sequence[str],
    seed: int = 42,
    z_threshold: float = 2.0,
    active_mask: Optional[np.ndarray] = None,
) -> Tuple[str, int, float, bool]:
    T, N, d = Z.shape
    if N <= 1:
        return speakers[0], 0, 0.0, False

    mask = np.asarray(active_mask, dtype=bool) if active_mask is not None else np.ones((T, N), dtype=bool)
    local_res, _, _ = compute_multi_cluster_residuals(Z, seed=seed, active_mask=active_mask)

    mean_residuals = np.zeros(N, dtype=float)
    for i in range(N):
        act_rounds = np.where(mask[:, i])[0]
        if len(act_rounds) > 0:
            mean_residuals[i] = float(local_res[act_rounds, i].mean())
        else:
            mean_residuals[i] = float(local_res[:, i].mean())

    if T >= 2:
        _, Z_mean_2d = _compute_centered_delta(Z, active_mask=active_mask)
        drift = Z_mean_2d[-1] - Z_mean_2d[0]
        drift_norm = float(np.linalg.norm(drift))
        decoupling_factors = np.ones(N)
        if drift_norm > 1e-6:
            for i in range(N):
                act_rounds = np.where(mask[:, i])[0]
                t_start = int(act_rounds[0]) if len(act_rounds) > 0 else 0
                t_end = int(act_rounds[-1]) if len(act_rounds) > 0 else T - 1
                vel = Z[t_end, i] - Z[t_start, i]
                vel_norm = float(np.linalg.norm(vel))
                if vel_norm > 1e-6:
                    cos_theta = float(np.dot(vel, drift) / (vel_norm * drift_norm))
                    cos_theta = float(np.clip(cos_theta, -1.0, 1.0))
                    transverse_score = 1.0 - abs(cos_theta)
                    decoupling_factors[i] = 1.0 + 0.4 * transverse_score
        scores = mean_residuals * decoupling_factors
    else:
        scores = mean_residuals

    ortho_idx = int(np.argmax(scores))
    med = float(np.median(scores))
    mad = float(np.median(np.abs(scores - med)))
    if mad > 1e-12:
        mod_z = float(0.6745 * (scores[ortho_idx] - med) / mad)
    else:
        std = float(np.std(scores))
        mod_z = float((scores[ortho_idx] - med) / std) if std > 1e-12 else 0.0

    mod_z_rounded = round(mod_z, 4)
    return speakers[ortho_idx], ortho_idx, mod_z_rounded, bool(mod_z >= z_threshold)


def detect_orthogonal_from_states(
    Z: np.ndarray,
    speakers: Sequence[str],
    seed: int = 42,
) -> Tuple[str, int]:
    """
    Detects the primary Orthogonal Agent: an agent that is persistently distant from all
    emergent cluster centroids AND whose trajectory is decoupled / transverse to collective drift.
    """
    speaker, idx, _, _ = compute_orthogonal_significance(Z, speakers, seed=seed)
    return speaker, idx


def detect_rogue_from_states(
    Z: np.ndarray,
    speakers: Sequence[str],
) -> Tuple[str, int]:
    """
    Backward-compatible alias pointing to detect_orthogonal_from_states.
    """
    return detect_orthogonal_from_states(Z, speakers)


def detect_orthogonal_agent(
    Delta: np.ndarray,
    speakers: Sequence[str],
    T: int,
    N: int,
    d: int,
    seed: int = 42,
) -> Tuple[str, int]:
    """
    Detects orthogonal agent from disagreement tensor Delta.
    """
    Z_proxy = Delta.reshape(T, N, d)
    return detect_orthogonal_from_states(Z_proxy, speakers, seed=seed)


def detect_rogue_agent(
    Delta: np.ndarray,
    speakers: Sequence[str],
    T: int,
    N: int,
    d: int,
) -> Tuple[str, int]:
    """
    Backward-compatible alias pointing to detect_orthogonal_agent.
    """
    return detect_orthogonal_agent(Delta, speakers, T, N, d)


def classify_topological_state(
    l2_magnitude: float,
    faction_count: int,
    migrations: List[str],
    max_residual: float,
    median_residual: float,
    predicted_contraction: Optional[float] = None,
) -> str:
    if l2_magnitude >= 1.0 or (
        predicted_contraction is not None and predicted_contraction >= 1.15 and l2_magnitude >= 0.95
    ):
        return "Dissolution"
    if migrations:
        return "Migration"
    if max_residual > 1.8 * max(median_residual, 1e-4):
        return "Dissent"
    if faction_count >= 2 and (
        l2_magnitude >= 0.85
        or (predicted_contraction is not None and predicted_contraction >= 0.90)
    ):
        return "Factionalization"
    return "Convergence"


def coarse_grain_faction_centroids(
    Z: np.ndarray,
    speakers: Sequence[str],
    max_factions: int = 8,
    seed: int = 42,
) -> Tuple[np.ndarray, List[Faction]]:
    T, N, d = Z.shape
    k = min(N, max_factions)

    if k >= N:
        factions = [Faction(id=i + 1, members=[speakers[i]]) for i in range(N)]
        return Z, factions

    agent_trajectories = Z.mean(axis=0)
    unique_count = len(np.unique(agent_trajectories, axis=0))
    if unique_count >= 2:
        k = max(2, min(k, unique_count))
    else:
        k = min(2, N)

    kmeans = KMeans(n_clusters=k, random_state=seed, n_init="auto").fit(agent_trajectories)
    labels = kmeans.labels_

    Z_macro = np.zeros((T, k, d))
    factions: List[Faction] = []

    for cluster_id in range(k):
        member_indices = np.where(labels == cluster_id)[0]
        if len(member_indices) > 0:
            Z_macro[:, cluster_id, :] = Z[:, member_indices, :].mean(axis=1)
            members = [speakers[idx] for idx in member_indices]
        else:
            members = []
        factions.append(Faction(id=cluster_id + 1, members=members))

    return Z_macro, factions


def cluster_factions(
    final_states: np.ndarray,
    speakers: Sequence[str],
    rogue_idx: Optional[int] = None,
    similarity_threshold: float = 0.65,
    orthogonal_idx: Optional[int] = None,
) -> List[Faction]:
    N = len(speakers)
    sim_matrix = cosine_similarity(final_states)

    factions: List[Faction] = []
    visited = set()
    excluded_idx = orthogonal_idx if orthogonal_idx is not None else rogue_idx
    non_isolated_indices = [i for i in range(N) if i != excluded_idx]

    faction_counter = 1
    for i in non_isolated_indices:
        if i in visited:
            continue
        members = [speakers[i]]
        visited.add(i)
        for j in non_isolated_indices:
            if j not in visited and sim_matrix[i, j] >= similarity_threshold:
                members.append(speakers[j])
                visited.add(j)
        factions.append(Faction(id=faction_counter, members=members))
        faction_counter += 1

    return factions


def extract_centroid_keywords(
    final_centroid: np.ndarray,
    feature_names: Sequence[str],
    top_k: int = 4,
) -> List[str]:
    feature_arr = np.asarray(feature_names)
    top_k_indices = np.argsort(final_centroid)[::-1][:top_k]
    return [str(feature_arr[idx]) for idx in top_k_indices if final_centroid[idx] > 0]


def predict_agent_trajectories(
    Z: np.ndarray,
    speakers: Sequence[str],
    steps_ahead: int = 1,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    seed: int = 42,
    solver: str = "auto",
    active_mask: Optional[np.ndarray] = None,
) -> Tuple[Optional[str], float, dict[str, float]]:
    T, N, d = Z.shape
    if T < 2 or N < 2:
        return None, 1.0, {}

    Delta, _ = _compute_centered_delta(Z, active_mask=active_mask)

    W_f, b_f = sample_rff_weights(Delta, num_rff=num_rff, seed=seed)

    Psi = lift_state(Delta[:-1, :], W_f, b_f)
    Psi_plus = lift_state(Delta[1:, :], W_f, b_f)

    obs_dim = Psi.shape[1]
    S = Psi.shape[0]

    use_dual = (solver == "dual") or (solver == "auto" and S < obs_dim and obs_dim > 200)

    psi_current = lift_state(Delta[-1:, :], W_f, b_f)

    if use_dual:
        G_dual = Psi @ Psi.T + ridge_rho * np.eye(S)
        M_dual = np.linalg.solve(G_dual, Psi_plus)
        psi_pred = psi_current
        for _ in range(steps_ahead):
            psi_pred = (psi_pred @ Psi.T) @ M_dual
    else:
        G = Psi.T @ Psi + ridge_rho * np.eye(obs_dim)
        A = Psi.T @ Psi_plus
        K_hat = np.linalg.solve(G, A)
        if steps_ahead == 1:
            K_pow = K_hat
        else:
            K_pow = np.linalg.matrix_power(K_hat, steps_ahead)
        psi_pred = psi_current @ K_pow

    delta_pred_flat = psi_pred[0, 1:1 + N * d]
    delta_pred_3d = delta_pred_flat.reshape(N, d)

    agent_norms: dict[str, float] = {}
    for i, spk in enumerate(speakers):
        agent_norms[spk] = float(np.linalg.norm(delta_pred_3d[i]))

    predicted_next_agent = max(agent_norms.items(), key=lambda kv: kv[1])[0]

    current_total_norm = float(np.linalg.norm(Delta[-1]))
    pred_total_norm = float(np.linalg.norm(delta_pred_flat))
    contraction_ratio = (pred_total_norm / current_total_norm) if current_total_norm > 1e-12 else 1.0

    return predicted_next_agent, round(contraction_ratio, 4), agent_norms


def compute_effective_channels_k_star(states: np.ndarray) -> float:
    """
    Computes the effective number of reasoning channels K* via spectral participation ratio.
    Accepts states of shape (N, d) or (T, N, d) (evaluates at final round states[-1]).
    """
    if states.ndim == 3:
        if states.shape[0] == 0:
            return 1.0
        X_raw = states[-1]
    elif states.ndim == 2:
        X_raw = states
    else:
        return 1.0

    N, d = X_raw.shape
    if N <= 1 or d == 0:
        return 1.0

    norms = np.linalg.norm(X_raw, axis=1, keepdims=True)
    nonzero_mask = (norms[:, 0] > 1e-12)
    if not np.any(nonzero_mask):
        return 1.0

    X = np.zeros_like(X_raw, dtype=float)
    X[nonzero_mask] = X_raw[nonzero_mask] / norms[nonzero_mask]

    G = X @ X.T
    eigvals = np.linalg.eigvalsh(G)
    gamma = np.maximum(0.0, eigvals)

    s1 = float(np.sum(gamma))
    s2 = float(np.sum(gamma ** 2))
    if s2 <= 1e-12:
        return 1.0

    k_star = (s1 ** 2) / s2
    k_star_clipped = float(np.clip(k_star, 1.0, float(N)))
    return round(k_star_clipped, 4)


def extract_last_active_states(Z: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Returns each agent's last non-zero state vector across rounds and a boolean mask
    indicating whether each agent was active at the terminal round.
    """
    if Z.ndim == 2:
        Z = Z[np.newaxis, :, :]
    elif Z.ndim != 3:
        raise ValueError(f"Expected 2D or 3D state array, got shape {Z.shape}")

    T, N, d = Z.shape
    if T == 0:
        return np.zeros((N, d), dtype=float), np.zeros((N,), dtype=bool)

    active_terminal_mask = np.linalg.norm(Z[-1], axis=1) > 1e-12
    last_active_states = np.zeros((N, d), dtype=float)

    for i in range(N):
        if active_terminal_mask[i]:
            last_active_states[i] = Z[-1, i]
            continue
        for t in range(T - 2, -1, -1):
            if np.linalg.norm(Z[t, i]) > 1e-12:
                last_active_states[i] = Z[t, i]
                break

    return last_active_states, active_terminal_mask


def compute_nnls_subspace_orthogonality(
    channel_vectors: Sequence[np.ndarray],
) -> List[float]:
    """
    Computes each active channel's exact non-negative conic orthogonal residual
    sin(theta_k^+) = min_{w >= 0} ||P_{-k} w - c_hat_k||_2 via NNLS.
    Returns 0.0 for zero-norm (inactive) channels.
    """
    K = len(channel_vectors)
    if K == 0:
        return []

    norms = [float(np.linalg.norm(v)) for v in channel_vectors]
    unit_vecs = [
        (np.asarray(v, dtype=float) / n) if n > 1e-12 else None
        for v, n in zip(channel_vectors, norms)
    ]

    sin_thetas: List[float] = []
    for k in range(K):
        t_hat = unit_vecs[k]
        if t_hat is None:
            sin_thetas.append(0.0)
            continue
        peers = [unit_vecs[j] for j in range(K) if j != k and unit_vecs[j] is not None]
        if not peers:
            sin_thetas.append(0.0)
            continue
        P = np.column_stack(peers)
        _, residual = nnls(P, t_hat)
        sin_thetas.append(round(float(np.clip(residual, 0.0, 1.0)), 4))

    return sin_thetas


def validate_koopman_walk_forward(
    Z: np.ndarray,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    seed: int = 42,
    solver: str = "auto",
    active_mask: Optional[np.ndarray] = None,
) -> Tuple[Optional[float], float]:
    T, N, d = Z.shape
    if T < 3 or N < 2 or d == 0:
        return None, 0.0

    input_dim = N * d
    errors: List[float] = []
    for t in range(2, T):
        Z_sub = Z[:t]
        mask_sub = active_mask[:t] if active_mask is not None else None
        mask_wt = active_mask[: t + 1] if active_mask is not None else None
        Delta_true, _ = _compute_centered_delta(Z[: t + 1], active_mask=mask_wt)
        target_vec = Delta_true[-1]
        target_norm = float(np.linalg.norm(target_vec))
        if target_norm <= 1e-12:
            continue

        Delta, _ = _compute_centered_delta(Z_sub, active_mask=mask_sub)
        W_f, b_f = sample_rff_weights(Delta, num_rff=num_rff, seed=seed)

        Psi = lift_state(Delta[:-1, :], W_f, b_f)
        Psi_plus = lift_state(Delta[1:, :], W_f, b_f)
        psi_curr = lift_state(Delta[-1:, :], W_f, b_f)

        obs_dim = Psi.shape[1]
        S = Psi.shape[0]
        use_dual = (solver == "dual") or (solver == "auto" and S < obs_dim and obs_dim > 200)

        if use_dual:
            G_dual = Psi @ Psi.T + ridge_rho * np.eye(S)
            psi_next = (psi_curr @ Psi.T) @ np.linalg.solve(G_dual, Psi_plus)
        else:
            G = Psi.T @ Psi + ridge_rho * np.eye(obs_dim)
            K_hat = np.linalg.solve(G, Psi.T @ Psi_plus)
            psi_next = psi_curr @ K_hat

        delta_pred = psi_next[0, 1 : 1 + input_dim]
        rel_err = float(np.linalg.norm(delta_pred - target_vec) / target_norm)
        errors.append(rel_err)

    if not errors:
        return None, 0.0

    mean_err = float(np.mean(errors))
    confidence = float(math.exp(-mean_err))
    return round(mean_err, 4), round(confidence, 4)


def compute_conformal_quantile(scores: Sequence[float], delta: float = 0.10) -> float:
    if not (0.0 < delta < 1.0):
        raise ValueError(f"delta must lie in (0, 1), got {delta}")
    clean = sorted(float(s) for s in scores if math.isfinite(float(s)) and float(s) >= 0.0)
    n = len(clean)
    if n == 0:
        return math.inf
    rank = int(math.ceil((1.0 - delta) * (n + 1)))
    if rank > n:
        return math.inf
    return float(clean[max(0, rank - 1)])


def _solve_deflated_operator_conditioning(
    Delta: np.ndarray,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
) -> Tuple[float, float, int]:
    T = Delta.shape[0]
    if T < 2:
        return 0.99, 1.0, 0

    max_delta_norm = float(np.max(np.linalg.norm(Delta, axis=1)))
    if max_delta_norm <= 1e-12:
        return 0.0, 1.0, 1
    max_step_diff = float(np.max(np.linalg.norm(np.diff(Delta, axis=0), axis=1)))
    if max_step_diff <= 1e-12:
        return 1.0, 1.0, 1

    if T == 2:
        d0, d1 = Delta[0], Delta[1]
        n0_sq = float(np.dot(d0, d0))
        if n0_sq <= 1e-12:
            ev_val = 1.0 if float(np.dot(d1, d1)) > 1e-12 else 0.0
        else:
            ev_val = abs(float(np.dot(d1, d0)) / (n0_sq + ridge_rho))
        return float(ev_val), 1.0, 1

    W_f, b_f = sample_rff_weights(Delta, num_rff=num_rff, seed=seed)
    Psi = lift_state(Delta[:-1, :], W_f, b_f)
    Psi_plus = lift_state(Delta[1:, :], W_f, b_f)

    U, s, Vt = np.linalg.svd(Psi, full_matrices=False)
    if s.size == 0 or float(s[0]) <= 1e-12:
        return 0.0, 1.0, 0

    keep = s > max(1e-12, 1e-12 * float(s[0]))
    U_k = U[:, keep]
    s_k = s[keep]
    V_k = Vt[keep, :].T

    scale = s_k / (s_k ** 2 + ridge_rho)
    K_ortho = (scale[:, None] * (U_k.T @ Psi_plus)) @ V_k

    eigs, vecs = np.linalg.eig(K_ortho)
    tol = max(1e-6, 1.0 - unit_filter)
    dist_one = np.abs(eigs - 1.0)
    closest_idx = int(np.argmin(dist_one))

    if len(eigs) > 1 and float(dist_one[closest_idx]) <= tol:
        v_bias = vecs[:, closest_idx]
        if abs(eigs[closest_idx].imag) <= 1e-10:
            lead = int(np.argmax(np.abs(v_bias)))
            if abs(v_bias[lead]) > 1e-12:
                v_bias = v_bias * np.exp(-1j * np.angle(v_bias[lead]))
            v_bias = np.real(v_bias)
        v_norm = float(np.linalg.norm(v_bias))
        if v_norm > 1e-12:
            v_bias = v_bias / v_norm
            U_def, _, _ = np.linalg.svd(v_bias[:, None], full_matrices=True)
            Q_perp = U_def[:, 1:]
            K_sub = Q_perp.conj().T @ K_ortho @ Q_perp
            sub_eigs, sub_vecs = np.linalg.eig(K_sub)
        else:
            sub_eigs = np.delete(eigs, closest_idx)
            sub_vecs = np.delete(vecs, closest_idx, axis=1)
    else:
        sub_eigs = eigs
        sub_vecs = vecs

    if sub_eigs.size == 0:
        return 0.0, 1.0, 0

    abs_l2 = float(np.max(np.abs(sub_eigs)))
    eff_rank = int(sub_vecs.shape[1])

    col_norms = np.linalg.norm(sub_vecs, axis=0, keepdims=True)
    col_norms = np.where(col_norms > 1e-12, col_norms, 1.0)
    W_norm = sub_vecs / col_norms
    svals = np.linalg.svd(W_norm, compute_uv=False)
    if svals.size == 0 or float(svals[0]) <= 1e-12:
        kappa_w = 1.0
    else:
        kappa_w = float(svals[0] / max(float(svals[-1]), 1e-12))

    return abs_l2, kappa_w, eff_rank


def _conformal_deadline_for_constant(
    prefactor: float,
    rho_hat: float,
    epsilon: float,
    burn_in: int = 1,
    cap: int = 999,
) -> Optional[int]:
    if not (0.0 < rho_hat < 1.0 - 1e-6):
        return None
    if not math.isfinite(prefactor) or prefactor <= 0.0 or epsilon <= 0.0:
        return None
    if prefactor <= epsilon:
        return int(burn_in)
    raw = math.log(epsilon / prefactor) / math.log(rho_hat)
    if not math.isfinite(raw):
        return None
    return min(cap, max(int(burn_in), int(math.ceil(raw))))


def _trajectory_nonconformity_score(
    disagreement_norms: np.ndarray,
    rho_hat: float,
    burn_in: int = 1,
) -> Optional[float]:
    arr = np.asarray(disagreement_norms, dtype=float)
    if arr.size < 2 or rho_hat <= 1e-12:
        return None
    d0 = float(arr[0])
    if d0 <= 1e-12:
        return None
    k0 = min(max(1, int(burn_in)), arr.size - 1)
    ks = np.arange(k0, arr.size, dtype=float)
    denom = (rho_hat ** ks) * d0
    valid = denom > 1e-15
    if not np.any(valid):
        return None
    ratios = arr[k0:][valid] / denom[valid]
    return float(np.max(ratios))


def compute_conformal_koopman_certificate(
    Z: np.ndarray,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    delta: float = 0.10,
    secondary_delta: float = 0.05,
    epsilons: Sequence[float] = (1e-1, 5e-2, 2e-2, 1e-2, 5e-3, 1e-3, 1e-4),
    burn_in: int = 1,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
    dictionary_sweep: Sequence[int] = (10, 25, 50, 100, 150, 200),
    active_mask: Optional[np.ndarray] = None,
    rho_override: Optional[float] = None,
) -> dict[str, object]:
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D state array (T, N, d), got shape {Z_arr.shape}")
    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for conformal certification: T={T}, N={N}")

    if active_mask is None:
        Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr)
    else:
        Z_cf = Z_arr
        appeared_mask = np.asarray(active_mask, dtype=bool)

    Delta, _ = _compute_centered_delta(Z_cf, active_mask=appeared_mask)
    disagreement_norms = np.linalg.norm(Delta, axis=1)

    nonzero_idx = np.where(disagreement_norms > 1e-12)[0]
    anchor_idx = int(nonzero_idx[0]) if nonzero_idx.size > 0 else 0
    d0 = float(disagreement_norms[anchor_idx]) if disagreement_norms.size > 0 else 0.0
    if d0 > 1e-12:
        normalized_disagreement = disagreement_norms / d0
    else:
        normalized_disagreement = np.zeros_like(disagreement_norms)

    if rho_override is not None:
        rho_hat = float(rho_override)
        _, kappa_w, eff_rank = _solve_deflated_operator_conditioning(
            Delta, num_rff=num_rff, ridge_rho=ridge_rho, unit_filter=unit_filter, seed=seed
        )
    else:
        rho_hat, kappa_w, eff_rank = _solve_deflated_operator_conditioning(
            Delta, num_rff=num_rff, ridge_rho=ridge_rho, unit_filter=unit_filter, seed=seed
        )

    is_contractive = bool(0.0 < rho_hat < 1.0 - 1e-6)
    eval_rho = rho_hat if rho_hat > 1e-12 else 1.0

    sweep_entries: List[dict[str, object]] = []
    sweep_dims = sorted({int(m) for m in dictionary_sweep if int(m) > 0} | {int(num_rff)})
    for m_dim in sweep_dims:
        l2_m, kw_m, rk_m = _solve_deflated_operator_conditioning(
            Delta, num_rff=m_dim, ridge_rho=ridge_rho, unit_filter=unit_filter, seed=seed
        )
        sweep_entries.append({
            "num_rff": int(m_dim),
            "lambda_2": float(l2_m),
            "kappa_w": float(kw_m),
            "effective_rank": int(rk_m),
            "spurious_warning": False,
        })

    baseline_kw = float(sweep_entries[0]["kappa_w"]) if sweep_entries else 1.0
    baseline_l2 = float(sweep_entries[0]["lambda_2"]) if sweep_entries else rho_hat
    for entry in sweep_entries:
        kw_m = float(entry["kappa_w"])
        l2_m = float(entry["lambda_2"])
        jump_flag = kw_m > max(500.0, 5.0 * max(1.0, baseline_kw))
        near_unit_flag = kw_m > 100.0 and l2_m > 0.98 and (l2_m > baseline_l2 + 0.02)
        entry["spurious_warning"] = bool(jump_flag or near_unit_flag)

    spurious_warning_any = any(bool(e["spurious_warning"]) for e in sweep_entries)
    nominal_entry = next((e for e in sweep_entries if int(e["num_rff"]) == int(num_rff)), None)
    spurious_warning_nominal = bool(nominal_entry["spurious_warning"]) if nominal_entry else False

    calibration_scores: List[float] = []
    calibration_labels: List[str] = []
    loo_scores: List[float] = []

    if calibration_traces is not None and len(calibration_traces) > 0:
        calibration_mode = "split_cp"
        exchangeable = True
        for idx, tr in enumerate(calibration_traces):
            tr_arr = np.asarray(tr, dtype=float)
            if tr_arr.ndim != 3 or tr_arr.shape[0] < 2 or tr_arr.shape[1] < 2:
                continue
            tr_cf, tr_mask = apply_silent_speaker_carry_forward(tr_arr)
            tr_delta, _ = _compute_centered_delta(tr_cf, active_mask=tr_mask)
            tr_norms = np.linalg.norm(tr_delta, axis=1)
            nz = np.where(tr_norms > 1e-12)[0]
            if nz.size == 0:
                continue
            sc = _trajectory_nonconformity_score(tr_norms[int(nz[0]):], eval_rho, burn_in=burn_in)
            if sc is not None and math.isfinite(sc):
                calibration_scores.append(sc)
                calibration_labels.append(f"Trace #{idx + 1}")
    else:
        calibration_mode = "rolling_empirical"
        exchangeable = False
        for t0 in range(anchor_idx, T - 1):
            sc = _trajectory_nonconformity_score(disagreement_norms[t0:], eval_rho, burn_in=burn_in)
            if sc is not None and math.isfinite(sc):
                calibration_scores.append(sc)
                calibration_labels.append(f"Sub-traj R{t0 + 1}..R{T}")
        if N >= 3:
            for drop_i in range(N):
                keep_idx = [j for j in range(N) if j != drop_i]
                Z_loo = Z_cf[:, keep_idx, :]
                m_loo = appeared_mask[:, keep_idx]
                d_loo, _ = _compute_centered_delta(Z_loo, active_mask=m_loo)
                norms_loo = np.linalg.norm(d_loo, axis=1)
                sc_loo = _trajectory_nonconformity_score(norms_loo[anchor_idx:], eval_rho, burn_in=burn_in)
                if sc_loo is not None and math.isfinite(sc_loo):
                    loo_scores.append(sc_loo)

    n_cal = len(calibration_scores)
    q_primary_exact = compute_conformal_quantile(calibration_scores, delta=delta)
    q_secondary_exact = compute_conformal_quantile(calibration_scores, delta=secondary_delta)

    if math.isfinite(q_primary_exact):
        q_primary_plot = q_primary_exact
        q_primary_is_empirical_max = False
    elif calibration_scores:
        q_primary_plot = float(max(calibration_scores))
        q_primary_is_empirical_max = True
    else:
        q_primary_plot = 1.0
        q_primary_is_empirical_max = True

    if math.isfinite(q_secondary_exact):
        q_secondary_plot = q_secondary_exact
        q_secondary_is_empirical_max = False
    elif calibration_scores:
        q_secondary_plot = float(max(calibration_scores))
        q_secondary_is_empirical_max = True
    else:
        q_secondary_plot = 1.0
        q_secondary_is_empirical_max = True

    q_median = float(np.median(calibration_scores)) if calibration_scores else 1.0

    steps = np.arange(T - anchor_idx, dtype=float)
    uncal_envelope = eval_rho ** steps
    conformal_envelope = q_primary_plot * uncal_envelope
    median_envelope = q_median * uncal_envelope
    kappa_envelope = kappa_w * uncal_envelope

    obs_tail = normalized_disagreement[anchor_idx:]
    k0_eval = min(max(1, int(burn_in)), max(1, obs_tail.size - 1))
    if obs_tail.size > k0_eval:
        tail_obs = obs_tail[k0_eval:]
        cov_uncal = float(np.mean(tail_obs <= uncal_envelope[k0_eval:] + 1e-12))
        cov_conf = float(np.mean(tail_obs <= conformal_envelope[k0_eval:] + 1e-12))
        cov_kappa = float(np.mean(tail_obs <= kappa_envelope[k0_eval:] + 1e-12))
        trace_score = _trajectory_nonconformity_score(disagreement_norms[anchor_idx:], eval_rho, burn_in=burn_in)
    else:
        cov_uncal = 1.0
        cov_conf = 1.0
        cov_kappa = 1.0
        trace_score = 1.0

    eps_list = sorted({float(e) for e in epsilons if 0.0 < float(e) < 1.0}, reverse=True)
    deadline_curves: List[dict[str, object]] = []
    for eps in eps_list:
        t_uncal = _conformal_deadline_for_constant(1.0, rho_hat, eps, burn_in=burn_in)
        t_ck_exact = _conformal_deadline_for_constant(q_primary_exact, rho_hat, eps, burn_in=burn_in)
        t_ck_plot = _conformal_deadline_for_constant(q_primary_plot, rho_hat, eps, burn_in=burn_in)
        t_ck_sec = _conformal_deadline_for_constant(q_secondary_plot, rho_hat, eps, burn_in=burn_in)
        t_kappa = _conformal_deadline_for_constant(kappa_w, rho_hat, eps, burn_in=burn_in)
        deadline_curves.append({
            "epsilon": eps,
            "t_uncalibrated": t_uncal,
            "t_conformal_exact": t_ck_exact,
            "t_conformal_plot": t_ck_plot,
            "t_conformal_secondary": t_ck_sec,
            "t_kappa_bound": t_kappa,
        })

    return {
        "calibration_mode": calibration_mode,
        "exchangeable": exchangeable,
        "delta": float(delta),
        "secondary_delta": float(secondary_delta),
        "target_coverage": float(1.0 - delta),
        "burn_in": int(burn_in),
        "anchor_index": int(anchor_idx),
        "rho_hat": float(rho_hat),
        "is_contractive": is_contractive,
        "kappa_w": float(kappa_w),
        "effective_rank": int(eff_rank),
        "num_rff": int(num_rff),
        "disagreement_norms": [float(v) for v in disagreement_norms],
        "normalized_disagreement": [float(v) for v in normalized_disagreement],
        "trace_nonconformity_score": float(trace_score) if trace_score is not None else None,
        "calibration_scores": [float(v) for v in calibration_scores],
        "calibration_labels": calibration_labels,
        "loo_scores": [float(v) for v in loo_scores],
        "n_calibration": int(n_cal),
        "q_primary_exact": float(q_primary_exact),
        "q_secondary_exact": float(q_secondary_exact),
        "q_primary_plot": float(q_primary_plot),
        "q_secondary_plot": float(q_secondary_plot),
        "q_primary_is_empirical_max": bool(q_primary_is_empirical_max),
        "q_secondary_is_empirical_max": bool(q_secondary_is_empirical_max),
        "q_median": float(q_median),
        "envelope_steps": [int(k) for k in steps],
        "uncalibrated_envelope": [float(v) for v in uncal_envelope],
        "conformal_envelope": [float(v) for v in conformal_envelope],
        "median_envelope": [float(v) for v in median_envelope],
        "kappa_envelope": [float(v) for v in kappa_envelope],
        "empirical_coverage_uncalibrated": float(cov_uncal),
        "empirical_coverage_conformal": float(cov_conf),
        "empirical_coverage_kappa": float(cov_kappa),
        "deadline_curves": deadline_curves,
        "dictionary_sweep": sweep_entries,
        "spurious_warning_nominal": spurious_warning_nominal,
        "spurious_warning_any": spurious_warning_any,
    }


def compute_conformal_decision_margin(
    nominal_phi: float,
    grad_norm: float,
    calibration_true_phi: Sequence[float],
    calibration_pred_phi: Sequence[float],
    calibration_grad_norms: Sequence[float],
    delta: float = 0.10,
) -> dict[str, object]:
    denom_nom = max(float(grad_norm), 1e-12)
    nominal_margin = abs(float(nominal_phi)) / denom_nom

    scores: List[float] = []
    for y_true, y_pred, g_n in zip(calibration_true_phi, calibration_pred_phi, calibration_grad_norms):
        g_safe = max(float(g_n), 1e-12)
        scores.append(abs(float(y_true) - float(y_pred)) / g_safe)

    q_dec = compute_conformal_quantile(scores, delta=delta)
    if math.isfinite(q_dec):
        certified_margin = max(nominal_margin - q_dec, 0.0)
    else:
        certified_margin = 0.0

    return {
        "nominal_margin": float(nominal_margin),
        "q_decision": float(q_dec),
        "certified_margin": float(certified_margin),
        "delta": float(delta),
        "n_calibration": len(scores),
        "scores": scores,
    }

