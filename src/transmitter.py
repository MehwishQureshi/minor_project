import numpy as np
from numpy.fft import ifft
from .utils import generate_hadamard_matrix, qam_mod

def generate_users_symbols(num_users, num_subcarriers, qam_order, rng):
    # Generate random bits per user and map to QAM per-subcarrier (one symbol per subcarrier)
    k = int(np.log2(qam_order))
    bits_per_user = num_subcarriers * k
    users_symbols = []
    users_bits = []
    for u in range(num_users):
        bits = rng.integers(0, 2, bits_per_user)
        sym = qam_mod(bits, M=qam_order)
        users_symbols.append(sym)
        users_bits.append(bits)
    return np.array(users_symbols), users_bits

def apply_precoding(users_symbols, sc_levels, num_subcarriers):
    # users_symbols shape: (K, N)
    # sc_levels (M) equals number of superposition coding levels. We'll use first M rows of hadamard.
    H = generate_hadamard_matrix(num_subcarriers)
    # Precode per SC level across subcarriers: multiply each symbol on subcarrier n by chip C[m,n]
    # We'll create two copies: unprecoded and precoded (opportunistic)
    K = users_symbols.shape[0]
    precoded = np.empty_like(users_symbols, dtype=complex)
    for m in range(K):
        # use row m of a hadamard matrix of length num_subcarriers (wrap if needed)
        code_row = H[m % H.shape[0]]
        precoded[m, :] = users_symbols[m, :] * code_row
    return precoded

def ofdm_modulate(symbols, num_subcarriers, cp_len):
    # symbols shape: (K, N) where each row is frequency-domain symbols (one OFDM symbol)
    # produce time-domain OFDM per user (parallel -> serial). For simplicity return superposition per-subcarrier after IFFT.
    time_signals = []
    for row in symbols:
        td = ifft(row, n=num_subcarriers)
        # append cyclic prefix
        td_cp = np.concatenate([td[-cp_len:], td])
        time_signals.append(td_cp)
    return np.array(time_signals)