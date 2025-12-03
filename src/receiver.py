import numpy as np
from numpy.fft import fft, ifft
from .utils import qam_demod
from scipy.linalg import hadamard

def ofdm_demodulate(rx_time, num_subcarriers, cp_len):
    # rx_time is the received time-domain superimposed (with CP)
    # remove CP and FFT
    sig = rx_time[cp_len:cp_len+num_subcarriers]
    return fft(sig, n=num_subcarriers)

def opportunistic_choice(rx_matrix_precoded, rx_matrix_unprecoded):
    # For each subcarrier, compare instantaneous SNR estimate (power) and choose the better (returns chosen matrix)
    # rx_matrix_* shape: (N,) complex per-subcarrier combined symbol
    # We'll choose per-subcarrier based on magnitude^2
    chosen = np.where(np.abs(rx_matrix_precoded)**2 > np.abs(rx_matrix_unprecoded)**2, rx_matrix_precoded, rx_matrix_unprecoded)
    return chosen

def sic_decode(chosen_fd, user_order, num_users, qam_order):
    # Simplified SIC: decode users in descending SNR order (user_order is indices sorted by channel gain)
    # chosen_fd is the combined frequency-domain symbols per subcarrier (superposition)
    # For demonstration we'll perform a simple successive subtraction using known power allocation
    N = chosen_fd.shape[0]
    est_bits = [[] for _ in range(num_users)]
    # naive approach: assume equal power per user and perfect knowledge of constellation -> do hard decode iteratively
    residual = chosen_fd.copy()
    for u in user_order:
        # estimate user's symbols by slicing residual (this is highly simplified)
        # Here we assume users' contributions are separable approximately by dividing residual by num_users
        est_symbols = residual / num_users
        # demap
        bits = qam_demod(est_symbols, M=qam_order)
        est_bits[u] = bits
        # subtract estimated contribution (re-encode coarse: map bits back to symbols approx)
        # Instead of mapping back precisely, subtract est_symbols (as if perfect)
        residual = residual - est_symbols
    return est_bits