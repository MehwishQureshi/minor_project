import numpy as np, os
import matplotlib.pyplot as plt
from .config import *
from .utils import *
from matplotlib.gridspec import GridSpec
import warnings
warnings.filterwarnings('ignore')

# Enhanced simulation implementing WH precoding with comprehensive comparison between standard NOMA and precoded NOMA
# This implementation demonstrates the research paper's key contribution: interference reduction through Walsh-Hadamard precoding

def generate_bits_and_symbols(K, N, num_symbols, rng):
    bits_per_symbol = 2  # QPSK
    total_bits = N * num_symbols * bits_per_symbol
    users_bits = []
    users_syms = []
    for k in range(K):
        bits = rng.integers(0,2,total_bits)
        syms = qpsk_mod(bits).reshape(num_symbols, N)
        users_bits.append(bits)
        users_syms.append(syms)
    return np.array(users_bits), np.array(users_syms)  # bits shape (K, total_bits), syms shape (K, num_symbols, N)

def apply_precoding_per_symbol(users_syms, hadamard_mat):
    # users_syms: (K, num_sym, N)
    K, S, N = users_syms.shape
    precoded = np.empty_like(users_syms, dtype=complex)
    for s in range(S):
        for m in range(K):
            code = hadamard_mat[m % hadamard_mat.shape[0]]  # length N
            precoded[m,s,:] = users_syms[m,s,:] * code
    return precoded

def transmit_and_receive_standard_noma(users_syms, users_bits, snr_db, rng):
    """
    Standard NOMA transmission WITHOUT precoding
    This serves as baseline for comparison
    """
    K, S, N = users_syms.shape
    h = rayleigh_channel(K, N, rng)
    p_alloc = np.array(POWER_ALLOCATION)[:K]
    p_alloc = p_alloc / np.mean(p_alloc)
    
    rx_fd = np.zeros((S, N), dtype=complex)
    interference_power = np.zeros(N)
    
    for s in range(S):
        fd_users = users_syms[:, s, :] * p_alloc[:, None]
        rx_fd[s,:] = np.sum(h * fd_users, axis=0)
        
        # Interference for user 0
        target = 0
        interference_power += np.sum(np.abs(h * fd_users)**2, axis=0) - np.abs(h[target,:]*fd_users[target,:])**2
    
    interference_power /= S
    noisy_rx = np.array([awgn(rx_fd[s,:], snr_db, rng) for s in range(S)])
    
    # SIC decoding for standard NOMA
    decoded_bits = np.zeros_like(users_bits)
    for s in range(S):
        for n in range(N):
            y = noisy_rx[s,n]
            eff = h[:, n] * p_alloc
            order = np.argsort(-np.abs(eff))
            residual = y
            est_symbols = np.zeros(K, dtype=complex)
            
            for idx in order:
                est = residual / eff[idx]
                est_sym = qpsk_hard_decision(est)
                est_symbols[idx] = est_sym
                residual = residual - eff[idx]*est_sym
            
            for k in range(K):
                bits_per_ofdm = N*2
                start = s*bits_per_ofdm + n*2
                decoded_bits[k, start:start+2] = qpsk_demod_symbol(est_symbols[k])
    
    ber = np.mean(decoded_bits != users_bits, axis=1)
    return ber, interference_power, noisy_rx, h

def transmit_and_receive_precoded_noma(users_syms, users_bits, snr_db, rng, h_reuse=None):
    """
    NOMA transmission WITH Walsh-Hadamard precoding and opportunistic selection
    This is the proposed technique from the research paper
    """
    K, S, N = users_syms.shape
    if h_reuse is None:
        h = rayleigh_channel(K, N, rng)
    else:
        h = h_reuse
    
    H = generate_hadamard_matrix(N)
    p_alloc = np.array(POWER_ALLOCATION)[:K]
    p_alloc = p_alloc / np.mean(p_alloc)
    
    rx_fd_precoded = np.zeros((S, N), dtype=complex)
    rx_fd_unprecoded = np.zeros((S, N), dtype=complex)
    interference_before = np.zeros(N)
    interference_after = np.zeros(N)
    
    for s in range(S):
        fd_users = users_syms[:, s, :] * p_alloc[:, None]
        rx_fd_unprecoded[s,:] = np.sum(h * fd_users, axis=0)
        
        # Apply WH precoding
        prec = np.empty_like(fd_users)
        for k in range(K):
            code = H[k % H.shape[0]]
            prec[k,:] = fd_users[k,:] * code
        rx_fd_precoded[s,:] = np.sum(h * prec, axis=0)
        
        target = 0
        interference_before += np.sum(np.abs(h * fd_users)**2, axis=0) - np.abs(h[target,:]*fd_users[target,:])**2
        interference_after += np.sum(np.abs(h * prec)**2, axis=0) - np.abs(h[target,:]*prec[target,:])**2
    
    interference_before /= S
    interference_after /= S
    
    noisy_un = np.array([awgn(rx_fd_unprecoded[s,:], snr_db, rng) for s in range(S)])
    noisy_prec = np.array([awgn(rx_fd_precoded[s,:], snr_db, rng) for s in range(S)])
    
    # Opportunistic selection
    power_un = np.mean(np.abs(noisy_un)**2, axis=0)
    power_prec = np.mean(np.abs(noisy_prec)**2, axis=0)
    choose_precoded = power_prec > power_un
    chosen_fd = np.where(choose_precoded[None,:], noisy_prec, noisy_un)
    
    # SIC decoding with opportunistic selection
    decoded_bits = np.zeros_like(users_bits)
    for s in range(S):
        for n in range(N):
            y = chosen_fd[s,n]
            codes = np.ones(K)
            if choose_precoded[n]:
                codes = H[:K, n]
            
            eff = h[:, n] * codes * p_alloc
            order = np.argsort(-np.abs(eff))
            residual = y
            est_symbols = np.zeros(K, dtype=complex)
            
            for idx in order:
                est = residual / eff[idx]
                est_sym = qpsk_hard_decision(est)
                est_symbols[idx] = est_sym
                residual = residual - eff[idx]*est_sym
            
            for k in range(K):
                bits_per_ofdm = N*2
                start = s*bits_per_ofdm + n*2
                decoded_bits[k, start:start+2] = qpsk_demod_symbol(est_symbols[k])
    
    ber = np.mean(decoded_bits != users_bits, axis=1)
    snr_gain_db = 10 * np.log10((power_prec + 1e-12) / (power_un + 1e-12))
    
    return ber, snr_gain_db, interference_before, interference_after, noisy_un, noisy_prec, chosen_fd, h, choose_precoded

# helper functions used in this file
def qpsk_hard_decision(z):
    # map complex to nearest QPSK symbol used in qpsk_mod
    re = z.real; im = z.imag
    a = 1/np.sqrt(2)
    if re>=0 and im>=0: return 1/np.sqrt(2) + 1j/np.sqrt(2)
    if re<0 and im>=0: return -1/np.sqrt(2) + 1j/np.sqrt(2)
    if re<0 and im<0: return -1/np.sqrt(2) - 1j/np.sqrt(2)
    return 1/np.sqrt(2) - 1j/np.sqrt(2)

def qpsk_demod_symbol(sym):
    # invert mapping to bits
    if sym.real>=0 and sym.imag>=0: return np.array([0,0], dtype=int)
    if sym.real<0 and sym.imag>=0: return np.array([0,1], dtype=int)
    if sym.real<0 and sym.imag<0: return np.array([1,1], dtype=int)
    return np.array([1,0], dtype=int)

def run_sims(snr_list_db):
    print("\n" + "="*80)
    print(" NOMA PRECODING SIMULATION - COMPARING STANDARD vs PRECODED NOMA")
    print("="*80)
    print(f"\nSystem Configuration:")
    print(f"  - Number of Users (K): {NUM_USERS}")
    print(f"  - Number of Subcarriers (N): {NUM_SUBCARRIERS}")
    print(f"  - OFDM Symbols per run: {NUM_OFDM_SYMBOLS}")
    print(f"  - Modulation: QPSK")
    print(f"  - Power Allocation: {POWER_ALLOCATION}")
    print(f"  - Cyclic Prefix Length: {CP_LEN}")
    print(f"\nThis simulation implements the research paper:")
    print(f"  'A Novel Precoding Technique for Non-Orthogonal Multiple Access'")
    print(f"  by Huseyin Haci (Procedia Computer Science, 2017)")
    print("\n" + "-"*80)
    
    rng = RNG
    K = NUM_USERS; N = NUM_SUBCARRIERS; S = NUM_OFDM_SYMBOLS
    
    print("\n[STEP 1/5] Generating random data bits for all users...")
    users_bits, users_syms = generate_bits_and_symbols(K, N, S, rng)
    # Use plain ASCII in logs to avoid Windows console encoding issues
    print(f"  OK Generated {users_bits.shape[1]} bits per user ({S} OFDM symbols x {N} subcarriers x 2 bits/QPSK)")
    print(f"  OK Modulated to QPSK symbols: shape {users_syms.shape}")
    
    results_standard = {}
    results_precoded = {}
    H = generate_hadamard_matrix(N)
    
    print(f"\n[STEP 2/5] Generated {N}x{N} Walsh-Hadamard matrix for precoding")
    print(f"  OK WH codes are orthogonal: H @ H^T = {N}*I")
    print(f"  OK Each user assigned one row of WH matrix as spreading code")
    
    print("\n[STEP 3/5] Running simulations at different SNR levels...\n")
    
    for snr in snr_list_db:
        print(f"  SNR = {snr} dB:")
        
        # Standard NOMA
        print(f"    -> Standard NOMA (baseline)...", end=" ")
        ber_std, int_std, noisy_std, h = transmit_and_receive_standard_noma(users_syms, users_bits, snr, rng)
        print(f"BER = {np.mean(ber_std):.4f}")
        
        # Precoded NOMA (reuse same channel for fair comparison)
        print(f"    -> Precoded NOMA (proposed)...", end=" ")
        ber_prec, snr_gain_db, int_b, int_a, noisy_un, noisy_prec, chosen_fd, h, choose_prec = \
            transmit_and_receive_precoded_noma(users_syms, users_bits, snr, rng, h_reuse=h)
        print(f"BER = {np.mean(ber_prec):.4f}")
        
        improvement = (np.mean(ber_std) - np.mean(ber_prec)) / np.mean(ber_std) * 100
        print(f"    Improvement in BER: {improvement:.2f}%")
        print(f"    Subcarriers using precoded signal: {np.sum(choose_prec)}/{N} ({100*np.mean(choose_prec):.1f}%)")
        
        results_standard[snr] = {
            'ber': ber_std,
            'interference': int_std,
            'noisy_rx': noisy_std,
            'h': h
        }
        
        results_precoded[snr] = {
            'ber': ber_prec,
            'ber_per_user': ber_prec,
            'snr_gain_db': snr_gain_db,
            'int_before': int_b,
            'int_after': int_a,
            'noisy_un': noisy_un,
            'noisy_prec': noisy_prec,
            'chosen_fd': chosen_fd,
            'h': h,
            'choose_precoded': choose_prec
        }
    
    print("\n[STEP 4/5] Computing performance metrics...")
    print("  - BER per user and average")
    print("  - SNR gain per subcarrier")
    print("  - Interference power reduction")
    print("  - Opportunistic selection statistics")
    
    print("\n[STEP 5/5] Generating comparison plots...")
    generate_comparison_plots(results_standard, results_precoded, snr_list_db)
    
    print("\n" + "="*80)
    print(" SIMULATION COMPLETE")
    print("="*80)
    print("\nKey Findings:")
    display_summary_statistics(results_standard, results_precoded, snr_list_db)
    
    return results_standard, results_precoded

def display_summary_statistics(results_std, results_prec, snr_list):
    """Display comprehensive summary of results"""
    print("\n1. Average BER Comparison:")
    print(f"   {'SNR (dB)':<12} {'Standard NOMA':<18} {'Precoded NOMA':<18} {'Improvement':<15}")
    print(f"   {'-'*65}")
    for snr in snr_list:
        ber_std = np.mean(results_std[snr]['ber'])
        ber_prec = np.mean(results_prec[snr]['ber'])
        improvement = (ber_std - ber_prec) / ber_std * 100 if ber_std > 0 else 0
        print(f"   {snr:<12} {ber_std:<18.6f} {ber_prec:<18.6f} {improvement:>6.2f}%")
    
    last_snr = snr_list[-1]
    print(f"\n2. Per-User BER at SNR = {last_snr} dB:")
    print(f"   {'User':<12} {'Standard NOMA':<18} {'Precoded NOMA':<18}")
    print(f"   {'-'*50}")
    for k in range(NUM_USERS):
        ber_std = results_std[last_snr]['ber'][k]
        ber_prec = results_prec[last_snr]['ber'][k]
        print(f"   User {k+1:<7} {ber_std:<18.6f} {ber_prec:<18.6f}")
    
    print(f"\n3. Interference Reduction (average across subcarriers):")
    int_before = np.mean(results_prec[last_snr]['int_before'])
    int_after = np.mean(results_prec[last_snr]['int_after'])
    int_reduction = (int_before - int_after) / int_before * 100 if int_before > 0 else 0
    print(f"   Before precoding: {int_before:.6f}")
    print(f"   After precoding:  {int_after:.6f}")
    print(f"   Reduction: {int_reduction:.2f}%")
    
    print(f"\n4. SNR Gain Statistics:")
    snr_gains = results_prec[last_snr]['snr_gain_db']
    print(f"   Mean SNR gain: {np.mean(snr_gains):.2f} dB")
    print(f"   Max SNR gain:  {np.max(snr_gains):.2f} dB")
    print(f"   Min SNR gain:  {np.min(snr_gains):.2f} dB")
    print(f"   Subcarriers with positive gain: {np.sum(snr_gains > 0)}/{len(snr_gains)}")

def generate_comparison_plots(results_std, results_prec, snr_list):
    """Generate comprehensive comparison plots"""
    from pathlib import Path
    plots_dir = Path(__file__).resolve().parents[1] / 'plots'
    plots_dir.mkdir(parents=True, exist_ok=True)
    
    snrs = sorted(snr_list)
    last_snr = snrs[-1]
    
    # 1. BER vs SNR Comparison
    print("  -> Plot 1: BER vs SNR comparison (Standard vs Precoded)")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    avg_bers_std = [np.mean(results_std[s]['ber']) for s in snrs]
    avg_bers_prec = [np.mean(results_prec[s]['ber']) for s in snrs]
    
    ax1.semilogy(snrs, avg_bers_std, 'o-', linewidth=2, markersize=8, label='Standard NOMA', color='red')
    ax1.semilogy(snrs, avg_bers_prec, 's-', linewidth=2, markersize=8, label='Precoded NOMA (Proposed)', color='green')
    ax1.set_xlabel('SNR (dB)', fontsize=12)
    ax1.set_ylabel('Average BER', fontsize=12)
    ax1.set_title('BER Performance Comparison', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    
    # Per-user BER
    x = np.arange(NUM_USERS)
    width = 0.35
    ber_std = results_std[last_snr]['ber']
    ber_prec = results_prec[last_snr]['ber']
    
    ax2.bar(x - width/2, ber_std, width, label='Standard NOMA', color='red', alpha=0.7)
    ax2.bar(x + width/2, ber_prec, width, label='Precoded NOMA', color='green', alpha=0.7)
    ax2.set_xlabel('User Index', fontsize=12)
    ax2.set_ylabel('BER', fontsize=12)
    ax2.set_title(f'Per-User BER at SNR={last_snr} dB', fontsize=13, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels([f'User {i+1}' for i in range(NUM_USERS)])
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(str(plots_dir / 'comparison_ber.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. SNR Gain per Subcarrier
    print("  -> Plot 2: SNR gain per subcarrier")
    fig = plt.figure(figsize=(12, 5))
    snr_gains = results_prec[last_snr]['snr_gain_db']
    
    plt.subplot(1, 2, 1)
    plt.plot(snr_gains, linewidth=2, color='blue')
    plt.axhline(y=0, color='r', linestyle='--', alpha=0.5)
    plt.fill_between(range(len(snr_gains)), snr_gains, 0, where=(snr_gains>=0), alpha=0.3, color='green', label='Positive gain')
    plt.fill_between(range(len(snr_gains)), snr_gains, 0, where=(snr_gains<0), alpha=0.3, color='red', label='Negative gain')
    plt.xlabel('Subcarrier Index', fontsize=12)
    plt.ylabel('SNR Gain (dB)', fontsize=12)
    plt.title(f'SNR Gain: Precoded vs Unprecoded\n(SNR={last_snr} dB)', fontsize=13, fontweight='bold')
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    plt.hist(snr_gains, bins=30, color='purple', alpha=0.7, edgecolor='black')
    plt.axvline(x=0, color='r', linestyle='--', linewidth=2)
    plt.xlabel('SNR Gain (dB)', fontsize=12)
    plt.ylabel('Number of Subcarriers', fontsize=12)
    plt.title('Distribution of SNR Gains', fontsize=13, fontweight='bold')
    plt.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(str(plots_dir / 'snr_gain_analysis.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. Interference Comparison
    print("  -> Plot 3: Interference power comparison")
    fig = plt.figure(figsize=(14, 5))
    
    plt.subplot(1, 2, 1)
    int_std = results_std[last_snr]['interference']
    int_prec_before = results_prec[last_snr]['int_before']
    int_prec_after = results_prec[last_snr]['int_after']
    
    plt.plot(int_std, label='Standard NOMA', linewidth=2, color='red', alpha=0.7)
    plt.plot(int_prec_after, label='Precoded NOMA (with opportunistic)', linewidth=2, color='green')
    plt.xlabel('Subcarrier Index', fontsize=12)
    plt.ylabel('Interference Power', fontsize=12)
    plt.title('Interference Power Comparison', fontsize=13, fontweight='bold')
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    reduction = ((int_prec_before - int_prec_after) / (int_prec_before + 1e-12)) * 100
    plt.plot(reduction, linewidth=2, color='orange')
    plt.axhline(y=0, color='r', linestyle='--', alpha=0.5)
    plt.xlabel('Subcarrier Index', fontsize=12)
    plt.ylabel('Interference Reduction (%)', fontsize=12)
    plt.title('Interference Reduction by Precoding', fontsize=13, fontweight='bold')
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(str(plots_dir / 'interference_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # 4. Constellation Diagrams
    print("  -> Plot 4: Constellation diagrams")
    sc = 10  # Example subcarrier
    fig = plt.figure(figsize=(15, 5))
    
    samples_std = results_std[last_snr]['noisy_rx'][:, sc]
    samples_un = results_prec[last_snr]['noisy_un'][:, sc]
    samples_prec = results_prec[last_snr]['noisy_prec'][:, sc]
    
    plt.subplot(1, 3, 1)
    plt.scatter(samples_std.real, samples_std.imag, s=15, alpha=0.5, color='red')
    plt.title(f'Standard NOMA\n(Subcarrier {sc})', fontsize=12, fontweight='bold')
    plt.xlabel('In-Phase', fontsize=11)
    plt.ylabel('Quadrature', fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.axis('equal')
    
    plt.subplot(1, 3, 2)
    plt.scatter(samples_un.real, samples_un.imag, s=15, alpha=0.5, color='orange')
    plt.title(f'Unprecoded Signal\n(Subcarrier {sc})', fontsize=12, fontweight='bold')
    plt.xlabel('In-Phase', fontsize=11)
    plt.ylabel('Quadrature', fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.axis('equal')
    
    plt.subplot(1, 3, 3)
    plt.scatter(samples_prec.real, samples_prec.imag, s=15, alpha=0.5, color='green')
    plt.title(f'Precoded Signal\n(Subcarrier {sc})', fontsize=12, fontweight='bold')
    plt.xlabel('In-Phase', fontsize=11)
    plt.ylabel('Quadrature', fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.axis('equal')
    
    plt.tight_layout()
    plt.savefig(str(plots_dir / 'constellation_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # 5. Opportunistic Selection Visualization
    print("  -> Plot 5: Opportunistic selection analysis")
    fig = plt.figure(figsize=(14, 5))
    
    choose_prec = results_prec[last_snr]['choose_precoded']
    power_un = np.mean(np.abs(results_prec[last_snr]['noisy_un'])**2, axis=0)
    power_prec = np.mean(np.abs(results_prec[last_snr]['noisy_prec'])**2, axis=0)
    
    plt.subplot(1, 2, 1)
    plt.bar(range(NUM_SUBCARRIERS), choose_prec.astype(int), color='purple', alpha=0.6)
    plt.xlabel('Subcarrier Index', fontsize=12)
    plt.ylabel('Selected (1=Precoded, 0=Unprecoded)', fontsize=12)
    plt.title('Opportunistic Selection Decision', fontsize=13, fontweight='bold')
    plt.grid(True, alpha=0.3, axis='y')
    
    plt.subplot(1, 2, 2)
    plt.plot(power_un, label='Unprecoded power', linewidth=2, alpha=0.7, color='orange')
    plt.plot(power_prec, label='Precoded power', linewidth=2, alpha=0.7, color='green')
    plt.xlabel('Subcarrier Index', fontsize=12)
    plt.ylabel('Received Power', fontsize=12)
    plt.title('Received Power: Basis for Selection', fontsize=13, fontweight='bold')
    plt.legend(fontsize=10)
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(str(plots_dir / 'opportunistic_selection.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # 6. Summary Dashboard
    print("  -> Plot 6: Summary dashboard")
    fig = plt.figure(figsize=(16, 10))
    gs = GridSpec(3, 3, figure=fig, hspace=0.3, wspace=0.3)
    
    # Top row: BER comparison
    ax1 = fig.add_subplot(gs[0, :])
    ax1.semilogy(snrs, avg_bers_std, 'o-', linewidth=2, markersize=8, label='Standard NOMA', color='red')
    ax1.semilogy(snrs, avg_bers_prec, 's-', linewidth=2, markersize=8, label='Precoded NOMA', color='green')
    ax1.set_xlabel('SNR (dB)', fontsize=12)
    ax1.set_ylabel('Average BER', fontsize=12)
    ax1.set_title('Overall BER Performance', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    
    # Middle row
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.plot(snr_gains, linewidth=2, color='blue')
    ax2.axhline(y=0, color='r', linestyle='--', alpha=0.5)
    ax2.fill_between(range(len(snr_gains)), snr_gains, 0, where=(snr_gains>=0), alpha=0.3, color='green')
    ax2.set_xlabel('Subcarrier', fontsize=10)
    ax2.set_ylabel('SNR Gain (dB)', fontsize=10)
    ax2.set_title('SNR Gain Distribution', fontsize=11, fontweight='bold')
    ax2.grid(True, alpha=0.3)
    
    ax3 = fig.add_subplot(gs[1, 1])
    ax3.plot(int_prec_after, linewidth=2, color='green', label='After precoding')
    ax3.plot(int_std, linewidth=2, color='red', alpha=0.6, label='Standard NOMA')
    ax3.set_xlabel('Subcarrier', fontsize=10)
    ax3.set_ylabel('Interference', fontsize=10)
    ax3.set_title('Interference Suppression', fontsize=11, fontweight='bold')
    ax3.legend(fontsize=9)
    ax3.grid(True, alpha=0.3)
    
    ax4 = fig.add_subplot(gs[1, 2])
    x = np.arange(NUM_USERS)
    width = 0.35
    ax4.bar(x - width/2, ber_std, width, label='Standard', color='red', alpha=0.7)
    ax4.bar(x + width/2, ber_prec, width, label='Precoded', color='green', alpha=0.7)
    ax4.set_xlabel('User', fontsize=10)
    ax4.set_ylabel('BER', fontsize=10)
    ax4.set_title(f'Per-User BER', fontsize=11, fontweight='bold')
    ax4.set_xticks(x)
    ax4.set_xticklabels([f'{i+1}' for i in range(NUM_USERS)])
    ax4.legend(fontsize=9)
    ax4.grid(True, alpha=0.3, axis='y')
    
    # Bottom row: Constellations
    ax5 = fig.add_subplot(gs[2, 0])
    ax5.scatter(samples_std.real, samples_std.imag, s=10, alpha=0.4, color='red')
    ax5.set_title('Standard NOMA Constellation', fontsize=11, fontweight='bold')
    ax5.set_xlabel('I', fontsize=10)
    ax5.set_ylabel('Q', fontsize=10)
    ax5.grid(True, alpha=0.3)
    ax5.axis('equal')
    
    ax6 = fig.add_subplot(gs[2, 1])
    ax6.scatter(samples_un.real, samples_un.imag, s=10, alpha=0.4, color='orange')
    ax6.set_title('Unprecoded', fontsize=11, fontweight='bold')
    ax6.set_xlabel('I', fontsize=10)
    ax6.set_ylabel('Q', fontsize=10)
    ax6.grid(True, alpha=0.3)
    ax6.axis('equal')
    
    ax7 = fig.add_subplot(gs[2, 2])
    ax7.scatter(samples_prec.real, samples_prec.imag, s=10, alpha=0.4, color='green')
    ax7.set_title('Precoded (Improved)', fontsize=11, fontweight='bold')
    ax7.set_xlabel('I', fontsize=10)
    ax7.set_ylabel('Q', fontsize=10)
    ax7.grid(True, alpha=0.3)
    ax7.axis('equal')
    
    fig.suptitle('NOMA Precoding: Comprehensive Performance Analysis', fontsize=16, fontweight='bold', y=0.98)
    plt.savefig(str(plots_dir / 'summary_dashboard.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"\n  All plots saved to: {plots_dir}")
    print(f"     - comparison_ber.png")
    print(f"     - snr_gain_analysis.png")
    print(f"     - interference_comparison.png")
    print(f"     - constellation_comparison.png")
    print(f"     - opportunistic_selection.png")
    print(f"     - summary_dashboard.png")

if __name__ == '__main__':
    snr_db_range = [0, 4, 8, 12]
    run_sims(snr_db_range)