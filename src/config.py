import numpy as np
# System parameters
NUM_USERS = 3           # K users (number of NOMA layers)
NUM_SUBCARRIERS = 64    # N subcarriers per OFDM symbol (power of two for FFT)
CP_LEN = 16             # cyclic prefix length
QAM_ORDER = 4           # QPSK, modulation technique
NUM_OFDM_SYMBOLS = 200  # symbols per user (per SNR point)
# Precoding / SC-levels
SC_LEVELS = NUM_USERS
# Power allocation per user (descending SNR users)
POWER_ALLOCATION = [1.0, 0.5, 0.2]  # relative linear powers
# RNG
RNG = np.random.default_rng(2025)

