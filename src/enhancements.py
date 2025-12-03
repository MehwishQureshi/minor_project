import numpy as np
from .config import NUM_USERS, NUM_SUBCARRIERS, NUM_OFDM_SYMBOLS, POWER_ALLOCATION, RNG
from .utils import generate_hadamard_matrix, awgn, rayleigh_channel
from .simulation import qpsk_hard_decision, qpsk_demod_symbol


def _adaptive_code_selection(h, hadamard_mat):
    """
    Adaptive code selection (heuristic):
    - Measure average channel power per user.
    - Use Hadamard rows with higher "complexity" (more sign changes) for weaker users.
    - This roughly encourages destructive interference where channel conditions are poor.
    """
    K, N = h.shape
    H = hadamard_mat

    # Complexity of each WH row: number of sign changes along subcarriers
    diff = np.diff(H, axis=1)
    row_complexity = np.sum(np.abs(diff) > 0, axis=1)

    # Choose K rows with highest complexity
    candidate_rows = np.argsort(-row_complexity)[:K]

    # Channel power per user
    user_power = np.mean(np.abs(h) ** 2, axis=1)
    # Weaker users (lower power) get "stronger" codes (higher complexity)
    users_sorted = np.argsort(user_power)  # ascending power

    code_indices = np.zeros(K, dtype=int)
    for u, r in zip(users_sorted, candidate_rows):
        code_indices[u] = r

    return code_indices


def _channel_aware_power_boost(h, boost_factor=0.1):
    """
    Compute per-subcarrier power boost factors based on channel quality.
    - Poorer subcarriers (low average gain across users) get additional power.
    - Returns array of shape (N,) with multiplicative factors (>=1).
    """
    # Average gain across users per subcarrier
    gain = np.mean(np.abs(h) ** 2, axis=0)

    # Threshold: below median gain considered "poor"
    threshold = np.median(gain)
    boost_mask = gain < threshold

    boost = np.ones_like(gain)
    boost[boost_mask] += boost_factor  # e.g., +10% power on poor subcarriers
    return boost


def _hybrid_combine(noisy_prec, noisy_un):
    """
    Hybrid combining of precoded and unprecoded copies:
    - Weight each copy by its relative power (MRC-style).
    - noisy_prec/noisy_un shape: (S, N)
    """
    power_un = np.mean(np.abs(noisy_un) ** 2, axis=0)
    power_prec = np.mean(np.abs(noisy_prec) ** 2, axis=0)

    denom = power_prec + power_un + 1e-12
    w_prec = power_prec / denom
    w_un = 1.0 - w_prec

    combined = noisy_prec * w_prec[None, :] + noisy_un * w_un[None, :]
    return combined, w_prec, w_un, power_prec, power_un


def _sic_with_confidence_decoding(chosen_fd, h, codes, p_alloc, users_bits):
    """
    SIC decoding with error detection & mitigation:
    - For each user (in descending effective gain order), compute a confidence metric.
    - If confidence is low, only partially subtract that user's estimate to limit error propagation.

    chosen_fd: (S, N)
    h: (K, N)
    codes: (K, N)  (Hadamard row per user, 1 for unprecoded)
    p_alloc: (K,)
    users_bits: (K, total_bits)
    """
    K, total_bits = users_bits.shape
    S, N = chosen_fd.shape

    decoded_bits = np.zeros_like(users_bits)
    bits_per_ofdm = N * 2  # QPSK: 2 bits / subcarrier

    # Confidence parameters (tuned heuristically)
    high_conf_th = 0.4  # distance to ideal constellation
    low_conf_alpha = 0.5  # partial subtraction factor when low confidence

    for s in range(S):
        for n in range(N):
            y = chosen_fd[s, n]
            eff = h[:, n] * codes[:, n] * p_alloc

            # SIC order: descending effective channel magnitude
            order = np.argsort(-np.abs(eff))
            residual = y
            est_symbols = np.zeros(K, dtype=complex)

            for idx in order:
                if eff[idx] == 0:
                    continue
                est = residual / eff[idx]
                est_sym = qpsk_hard_decision(est)
                est_symbols[idx] = est_sym

                # Confidence: distance to nearest QPSK point
                conf_metric = np.abs(est - est_sym)
                if conf_metric < high_conf_th:
                    # High confidence: full subtraction
                    residual = residual - eff[idx] * est_sym
                else:
                    # Low confidence: partial subtraction only
                    residual = residual - low_conf_alpha * eff[idx] * est_sym

            start = s * bits_per_ofdm + n * 2
            for k in range(K):
                decoded_bits[k, start:start + 2] = qpsk_demod_symbol(est_symbols[k])

    ber = np.mean(decoded_bits != users_bits, axis=1)
    return ber


def transmit_and_receive_enhanced_noma(users_syms, users_bits, snr_db, rng, h_reuse=None):
    """
    Enhanced NOMA transmission implementing all three enhancements:
    1) Adaptive code selection
    2) Hybrid combining
    3) Channel-aware power reallocation
    4) SIC with error mitigation
    """
    K, S, N = users_syms.shape
    if h_reuse is None:
        h = rayleigh_channel(K, N, rng)
    else:
        h = h_reuse

    H = generate_hadamard_matrix(N)

    p_alloc = np.array(POWER_ALLOCATION)[:K]
    p_alloc = p_alloc / np.mean(p_alloc)

    # Adaptive code selection (per simulation run; depends on channel)
    code_indices = _adaptive_code_selection(h, H)
    code_matrix = H[code_indices, :]  # shape (K, N)

    # Channel-aware power reallocation (per subcarrier)
    boost = _channel_aware_power_boost(h, boost_factor=0.1)

    rx_fd_precoded = np.zeros((S, N), dtype=complex)
    rx_fd_unprecoded = np.zeros((S, N), dtype=complex)
    interference_before = np.zeros(N)
    interference_after = np.zeros(N)

    target = 0  # measure interference for strongest user (index 0)

    for s in range(S):
        # Base symbols with power allocation
        fd_users = users_syms[:, s, :] * p_alloc[:, None]

        # Unprecoded received signal
        rx_fd_unprecoded[s, :] = np.sum(h * fd_users, axis=0)

        # Apply channel-aware boost for precoded copy
        fd_users_prec = fd_users * boost[None, :]

        # Apply adaptive WH precoding
        prec = fd_users_prec * code_matrix
        rx_fd_precoded[s, :] = np.sum(h * prec, axis=0)

        # Interference measurements
        total_power_un = np.sum(np.abs(h * fd_users) ** 2, axis=0)
        total_power_prec = np.sum(np.abs(h * prec) ** 2, axis=0)

        interference_before += total_power_un - np.abs(h[target, :] * fd_users[target, :]) ** 2
        interference_after += total_power_prec - np.abs(h[target, :] * prec[target, :]) ** 2

    interference_before /= S
    interference_after /= S

    noisy_un = np.array([awgn(rx_fd_unprecoded[s, :], snr_db, rng) for s in range(S)])
    noisy_prec = np.array([awgn(rx_fd_precoded[s, :], snr_db, rng) for s in range(S)])

    # Hybrid combining (uses power-based optimal weights)
    combined_fd, w_prec, w_un, power_prec, power_un = _hybrid_combine(noisy_prec, noisy_un)

    # For visualization: which subcarriers favour precoding
    choose_precoded = power_prec > power_un

    # SIC decoding with error mitigation
    ber = _sic_with_confidence_decoding(combined_fd, h, code_matrix, p_alloc, users_bits)

    # Effective SNR gain (precoded vs unprecoded)
    snr_gain_db = 10 * np.log10((power_prec + 1e-12) / (power_un + 1e-12))

    metrics = {
        "ber": ber,
        "ber_per_user": ber,
        "snr_gain_db": snr_gain_db,
        "int_before": interference_before,
        "int_after": interference_after,
        "noisy_un": noisy_un,
        "noisy_prec": noisy_prec,
        "combined_fd": combined_fd,
        "h": h,
        "choose_precoded": choose_precoded,
        "weights_precoded": w_prec,
        "weights_unprecoded": w_un,
        "code_indices": code_indices,
    }

    return metrics


