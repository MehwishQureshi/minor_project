import numpy as np
from scipy.linalg import hadamard
from numpy.fft import ifft, fft
from scipy.signal import welch

def generate_hadamard_matrix(length):
    if (length & (length - 1)) != 0:
        raise ValueError('Hadamard length must be a power of 2')
    return hadamard(length)

def qpsk_mod(bits):
    # bits: shape (num_bits,), map pairs to QPSK
    b = bits.reshape(-1,2)
    mapping = {(0,0): 1+1j, (0,1): -1+1j, (1,1): -1-1j, (1,0): 1-1j}
    syms = np.array([mapping[tuple(bb)] for bb in b], dtype=complex)
    syms = syms / np.sqrt(2)  # unit power
    return syms

def qpsk_demod(symbols):
    # hard decision QPSK
    sy = symbols * np.sqrt(2)
    bits = []
    for s in sy:
        re = s.real; im = s.imag
        b0 = 0 if re>0 else 1
        b1 = 0 if im>0 else 1
        # mapping inverse to match mod mapping
        if (b0,b1)==(0,0): bits.extend([0,0])
        elif (b0,b1)==(0,1): bits.extend([0,1])
        elif (b0,b1)==(1,1): bits.extend([1,1])
        else: bits.extend([1,0])
    return np.array(bits, dtype=int)

def awgn(signal, snr_db, rng):
    # noise added to complex baseband signal
    sig_power = np.mean(np.abs(signal)**2)
    snr = 10**(snr_db/10.0)
    noise_power = sig_power / snr
    noise = np.sqrt(noise_power/2) * (rng.standard_normal(signal.shape) + 1j*rng.standard_normal(signal.shape))
    return signal + noise

def rayleigh_channel(num_users, num_subcarriers, rng):
    # generate frequency-domain flat per-subcarrier channel gains per user (complex Gaussian)
    # shape (K, N)
    h = (rng.normal(size=(num_users, num_subcarriers)) + 1j*rng.normal(size=(num_users, num_subcarriers))) / np.sqrt(2)
    return h

def ofdm_modulate_fd(fd_symbols, cp_len):
    # fd_symbols: shape (N,) or (K,N) for per-user
    from numpy.fft import ifft
    if fd_symbols.ndim==1:
        td = ifft(fd_symbols)
        tdcp = np.concatenate([td[-cp_len:], td])
        return tdcp
    else:
        tds = []
        for row in fd_symbols:
            td = ifft(row)
            tdcp = np.concatenate([td[-cp_len:], td])
            tds.append(tdcp)
        return np.array(tds)

def ofdm_demodulate_td(td_signal, num_subcarriers, cp_len):
    from numpy.fft import fft
    sig = td_signal[cp_len:cp_len+num_subcarriers]
    return fft(sig)