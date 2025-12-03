"""
Detailed Analysis Script for NOMA Precoding Project
This script provides additional visualizations and metrics for viva presentation
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from pathlib import Path
from .config import *
from .utils import *
from .simulation import generate_bits_and_symbols, transmit_and_receive_standard_noma, transmit_and_receive_precoded_noma

def analyze_precoding_effect():
    """
    Detailed analysis showing exactly how precoding affects individual subcarriers
    """
    print("\n" + "="*80)
    print(" DETAILED PRECODING EFFECT ANALYSIS")
    print("="*80)
    
    rng = RNG
    K = NUM_USERS
    N = NUM_SUBCARRIERS
    S = 50  # Fewer symbols for detailed analysis
    
    # Generate data
    users_bits, users_syms = generate_bits_and_symbols(K, N, S, rng)
    H = generate_hadamard_matrix(N)
    
    print(f"\n1. Walsh-Hadamard Code Matrix (First 3 users, first 8 subcarriers):")
    print("   " + "-"*65)
    for k in range(K):
        code_str = " ".join([f"{int(H[k,i]):+2d}" for i in range(min(8, N))])
        print(f"   User {k+1}: [{code_str} ...]")
    
    print(f"\n2. Orthogonality Check:")
    for i in range(K):
        for j in range(i+1, K):
            dot_product = np.dot(H[i], H[j])
            print(f"   User {i+1} · User {j+1} = {dot_product} (should be 0 for orthogonal codes)")
    
    # Analyze single OFDM symbol
    snr_db = 10
    h = rayleigh_channel(K, N, rng)
    p_alloc = np.array(POWER_ALLOCATION)[:K]
    p_alloc = p_alloc / np.mean(p_alloc)
    
    print(f"\n3. Example: Single OFDM Symbol Analysis (SNR = {snr_db} dB)")
    print("   " + "-"*65)
    
    # Pick one symbol
    s = 0
    fd_users = users_syms[:, s, :] * p_alloc[:, None]
    
    # Unprecoded superposition
    rx_unprecoded = np.sum(h * fd_users, axis=0)
    
    # Precoded superposition
    prec = np.empty_like(fd_users)
    for k in range(K):
        code = H[k % H.shape[0]]
        prec[k,:] = fd_users[k,:] * code
    rx_precoded = np.sum(h * prec, axis=0)
    
    # Show effect on first few subcarriers
    print(f"\n   Subcarrier-wise comparison (first 5 subcarriers):")
    print(f"   {'SC':<5} {'|Rx_unprecoded|':<18} {'|Rx_precoded|':<18} {'Gain (dB)':<12}")
    print("   " + "-"*65)
    
    for n in range(min(5, N)):
        mag_un = np.abs(rx_unprecoded[n])
        mag_pr = np.abs(rx_precoded[n])
        gain_db = 20 * np.log10(mag_pr / (mag_un + 1e-12))
        print(f"   {n:<5} {mag_un:<18.4f} {mag_pr:<18.4f} {gain_db:>10.2f}")
    
    print(f"\n4. Interference Analysis:")
    target_user = 0
    int_un = np.sum(np.abs(h * fd_users)**2, axis=0) - np.abs(h[target_user,:]*fd_users[target_user,:])**2
    int_pr = np.sum(np.abs(h * prec)**2, axis=0) - np.abs(h[target_user,:]*prec[target_user,:])**2
    
    avg_int_un = np.mean(int_un)
    avg_int_pr = np.mean(int_pr)
    reduction = (avg_int_un - avg_int_pr) / avg_int_un * 100
    
    print(f"   Average interference to User 1 (unprecoded): {avg_int_un:.6f}")
    print(f"   Average interference to User 1 (precoded):   {avg_int_pr:.6f}")
    print(f"   Reduction: {reduction:.2f}%")
    
    # Visualization
    plots_dir = Path(__file__).resolve().parents[1] / 'plots'
    plots_dir.mkdir(parents=True, exist_ok=True)
    
    fig = plt.figure(figsize=(16, 10))
    gs = GridSpec(3, 2, figure=fig, hspace=0.35, wspace=0.3)
    
    # 1. Code patterns
    ax1 = fig.add_subplot(gs[0, :])
    code_matrix = H[:K, :min(32, N)]
    im = ax1.imshow(code_matrix, cmap='RdBu', aspect='auto', vmin=-1, vmax=1)
    ax1.set_xlabel('Subcarrier Index', fontsize=12)
    ax1.set_ylabel('User Index', fontsize=12)
    ax1.set_title('Walsh-Hadamard Code Patterns (±1 chips)', fontsize=14, fontweight='bold')
    ax1.set_yticks(range(K))
    ax1.set_yticklabels([f'User {i+1}' for i in range(K)])
    plt.colorbar(im, ax=ax1, label='Chip Value')
    
    # 2. Received magnitude comparison
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.plot(np.abs(rx_unprecoded), 'o-', label='Unprecoded', alpha=0.7, markersize=4)
    ax2.plot(np.abs(rx_precoded), 's-', label='Precoded', alpha=0.7, markersize=4)
    ax2.set_xlabel('Subcarrier Index', fontsize=11)
    ax2.set_ylabel('Received Signal Magnitude', fontsize=11)
    ax2.set_title('Received Signal Strength Comparison', fontsize=12, fontweight='bold')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 3. Gain per subcarrier
    ax3 = fig.add_subplot(gs[1, 1])
    gain_db = 20 * np.log10(np.abs(rx_precoded) / (np.abs(rx_unprecoded) + 1e-12))
    ax3.bar(range(N), gain_db, color=['green' if g > 0 else 'red' for g in gain_db], alpha=0.7)
    ax3.axhline(y=0, color='black', linestyle='--', linewidth=1)
    ax3.set_xlabel('Subcarrier Index', fontsize=11)
    ax3.set_ylabel('Gain (dB)', fontsize=11)
    ax3.set_title('Per-Subcarrier Gain from Precoding', fontsize=12, fontweight='bold')
    ax3.grid(True, alpha=0.3, axis='y')
    
    # 4. Interference comparison
    ax4 = fig.add_subplot(gs[2, 0])
    ax4.plot(int_un, label='Unprecoded', linewidth=2, alpha=0.7)
    ax4.plot(int_pr, label='Precoded', linewidth=2, alpha=0.7)
    ax4.set_xlabel('Subcarrier Index', fontsize=11)
    ax4.set_ylabel('Interference Power', fontsize=11)
    ax4.set_title(f'Interference to User 1', fontsize=12, fontweight='bold')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    # 5. Constellation effect
    ax5 = fig.add_subplot(gs[2, 1])
    sc_example = 10
    # Show user symbols before and after precoding
    for k in range(K):
        unpre_sym = fd_users[k, sc_example]
        pre_sym = prec[k, sc_example]
        ax5.scatter(unpre_sym.real, unpre_sym.imag, s=100, marker='o', 
                   label=f'User {k+1} (unprecoded)', alpha=0.6)
        ax5.scatter(pre_sym.real, pre_sym.imag, s=100, marker='s', 
                   label=f'User {k+1} (precoded)', alpha=0.6)
        ax5.arrow(unpre_sym.real, unpre_sym.imag, 
                 pre_sym.real - unpre_sym.real, 
                 pre_sym.imag - unpre_sym.imag, 
                 head_width=0.05, head_length=0.05, fc='gray', ec='gray', alpha=0.3)
    
    ax5.set_xlabel('In-Phase', fontsize=11)
    ax5.set_ylabel('Quadrature', fontsize=11)
    ax5.set_title(f'Symbol Transformation (Subcarrier {sc_example})', fontsize=12, fontweight='bold')
    ax5.legend(fontsize=8, loc='best')
    ax5.grid(True, alpha=0.3)
    ax5.axis('equal')
    
    fig.suptitle('Detailed Precoding Effect Analysis', fontsize=16, fontweight='bold', y=0.995)
    plt.savefig(str(plots_dir / 'detailed_precoding_analysis.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"\n5. Visualization saved: {plots_dir / 'detailed_precoding_analysis.png'}")
    print("="*80 + "\n")

def compare_with_without_opportunistic():
    """
    Compare performance with and without opportunistic selection
    """
    print("\n" + "="*80)
    print(" OPPORTUNISTIC SELECTION IMPACT ANALYSIS")
    print("="*80)
    
    rng = RNG
    K = NUM_USERS
    N = NUM_SUBCARRIERS
    S = NUM_OFDM_SYMBOLS
    
    users_bits, users_syms = generate_bits_and_symbols(K, N, S, rng)
    snr_db = 10
    
    # Run with opportunistic selection (normal)
    ber_with_opp, snr_gain_db, int_b, int_a, noisy_un, noisy_prec, chosen_fd, h, choose_prec = \
        transmit_and_receive_precoded_noma(users_syms, users_bits, snr_db, rng)
    
    # Run WITHOUT opportunistic selection (always use precoded)
    # Manually force all precoded
    rx_fd_always_precoded = noisy_prec
    
    # Decode
    from .simulation import qpsk_hard_decision, qpsk_demod_symbol
    H_matrix = generate_hadamard_matrix(N)
    p_alloc = np.array(POWER_ALLOCATION)[:K]
    p_alloc = p_alloc / np.mean(p_alloc)
    
    decoded_bits_always_prec = np.zeros_like(users_bits)
    for s in range(S):
        for n in range(N):
            y = rx_fd_always_precoded[s,n]
            codes = H_matrix[:K, n]
            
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
                decoded_bits_always_prec[k, start:start+2] = qpsk_demod_symbol(est_symbols[k])
    
    ber_always_prec = np.mean(decoded_bits_always_prec != users_bits, axis=1)
    
    print(f"\nSNR = {snr_db} dB")
    print("   " + "-"*70)
    print(f"   {'Scheme':<35} {'Avg BER':<15} {'User 1 BER':<15}")
    print("   " + "-"*70)
    print(f"   {'Always Precoded (no selection)':<35} {np.mean(ber_always_prec):<15.6f} {ber_always_prec[0]:<15.6f}")
    print(f"   {'With Opportunistic Selection':<35} {np.mean(ber_with_opp):<15.6f} {ber_with_opp[0]:<15.6f}")
    
    improvement = (np.mean(ber_always_prec) - np.mean(ber_with_opp)) / np.mean(ber_always_prec) * 100
    print(f"\n   Improvement from opportunistic selection: {improvement:.2f}%")
    print(f"   Subcarriers using precoded signal: {np.sum(choose_prec)}/{N} ({100*np.mean(choose_prec):.1f}%)")
    print(f"   Subcarriers avoiding precoded signal: {np.sum(~choose_prec)}/{N} ({100*np.mean(~choose_prec):.1f}%)")
    
    print("\n" + "="*80 + "\n")

def generate_viva_presentation_slides():
    """
    Generate slides optimized for viva presentation
    """
    print("\n" + "="*80)
    print(" GENERATING VIVA PRESENTATION MATERIALS")
    print("="*80)
    
    rng = RNG
    snr_list = [0, 4, 8, 12]
    K = NUM_USERS
    N = NUM_SUBCARRIERS
    S = NUM_OFDM_SYMBOLS
    
    users_bits, users_syms = generate_bits_and_symbols(K, N, S, rng)
    
    # Collect data at all SNRs
    results_std = []
    results_prec = []
    
    print("\n   Collecting data at multiple SNR points...")
    for snr in snr_list:
        ber_std, int_std, noisy_std, h = transmit_and_receive_standard_noma(users_syms, users_bits, snr, rng)
        ber_prec, snr_gain_db, int_b, int_a, noisy_un, noisy_prec, chosen_fd, h, choose_prec = \
            transmit_and_receive_precoded_noma(users_syms, users_bits, snr, rng, h_reuse=h)
        
        results_std.append({'ber': ber_std, 'snr': snr})
        results_prec.append({'ber': ber_prec, 'snr': snr, 'gain': snr_gain_db})
    
    plots_dir = Path(__file__).resolve().parents[1] / 'plots'
    plots_dir.mkdir(parents=True, exist_ok=True)
    
    # Slide 1: Problem statement
    fig1 = plt.figure(figsize=(14, 8))
    ax = fig1.add_subplot(111)
    ax.text(0.5, 0.9, 'NOMA System Problem', ha='center', fontsize=24, fontweight='bold')
    
    problem_text = """
Standard NOMA Issues:
    
• Multiple users share same frequency resources
• Signals superimpose at receiver → INTERFERENCE
• Lower-power users suffer more
• Random phase relationships → unpredictable interference patterns

Solution: Walsh-Hadamard Precoding
    
• Apply orthogonal codes to control phase relationships
• Exploit DESTRUCTIVE SUPERPOSITION to reduce interference
• Opportunistic selection: use precoding where beneficial
    """
    
    ax.text(0.5, 0.45, problem_text, ha='center', va='center', fontsize=14, 
           family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    ax.axis('off')
    plt.savefig(str(plots_dir / 'viva_slide1_problem.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # Slide 2: Key results comparison
    fig2, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # BER comparison
    ax1 = axes[0, 0]
    avg_ber_std = [np.mean(r['ber']) for r in results_std]
    avg_ber_prec = [np.mean(r['ber']) for r in results_prec]
    ax1.semilogy(snr_list, avg_ber_std, 'ro-', linewidth=3, markersize=10, label='Standard NOMA')
    ax1.semilogy(snr_list, avg_ber_prec, 'gs-', linewidth=3, markersize=10, label='Precoded NOMA')
    ax1.set_xlabel('SNR (dB)', fontsize=14, fontweight='bold')
    ax1.set_ylabel('Average BER', fontsize=14, fontweight='bold')
    ax1.set_title('BER Performance', fontsize=16, fontweight='bold')
    ax1.legend(fontsize=12)
    ax1.grid(True, alpha=0.3)
    
    # Improvement percentage
    ax2 = axes[0, 1]
    improvements = [(avg_ber_std[i] - avg_ber_prec[i])/avg_ber_std[i]*100 for i in range(len(snr_list))]
    ax2.bar(snr_list, improvements, color='green', alpha=0.7, width=2)
    ax2.set_xlabel('SNR (dB)', fontsize=14, fontweight='bold')
    ax2.set_ylabel('BER Improvement (%)', fontsize=14, fontweight='bold')
    ax2.set_title('Performance Gain', fontsize=16, fontweight='bold')
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Per-user comparison at high SNR
    ax3 = axes[1, 0]
    x = np.arange(K)
    width = 0.35
    ber_std_high = results_std[-1]['ber']
    ber_prec_high = results_prec[-1]['ber']
    ax3.bar(x - width/2, ber_std_high, width, label='Standard', color='red', alpha=0.7)
    ax3.bar(x + width/2, ber_prec_high, width, label='Precoded', color='green', alpha=0.7)
    ax3.set_xlabel('User Index', fontsize=14, fontweight='bold')
    ax3.set_ylabel('BER', fontsize=14, fontweight='bold')
    ax3.set_title(f'Per-User BER (SNR={snr_list[-1]} dB)', fontsize=16, fontweight='bold')
    ax3.set_xticks(x)
    ax3.set_xticklabels([f'User {i+1}' for i in range(K)])
    ax3.legend(fontsize=12)
    ax3.grid(True, alpha=0.3, axis='y')
    
    # Key metrics table
    ax4 = axes[1, 1]
    ax4.axis('off')
    table_data = [
        ['Metric', 'Value'],
        ['Users (K)', f'{K}'],
        ['Subcarriers (N)', f'{N}'],
        ['Modulation', 'QPSK'],
        ['Avg BER Improvement', f'{np.mean(improvements):.2f}%'],
        ['Max Gain', f'{np.max(results_prec[-1]["gain"]):.2f} dB'],
        ['Power Allocation', f'{POWER_ALLOCATION}']
    ]
    table = ax4.table(cellText=table_data, cellLoc='left', loc='center',
                     colWidths=[0.5, 0.5])
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 2.5)
    for i in range(len(table_data)):
        if i == 0:
            table[(i, 0)].set_facecolor('#40466e')
            table[(i, 1)].set_facecolor('#40466e')
            table[(i, 0)].set_text_props(weight='bold', color='white')
            table[(i, 1)].set_text_props(weight='bold', color='white')
        else:
            table[(i, 0)].set_facecolor('#d4d4d4' if i % 2 == 0 else '#efefef')
            table[(i, 1)].set_facecolor('#d4d4d4' if i % 2 == 0 else '#efefef')
    
    ax4.set_title('System Configuration', fontsize=16, fontweight='bold', pad=20)
    
    fig2.suptitle('NOMA Precoding: Key Results', fontsize=20, fontweight='bold')
    plt.tight_layout()
    plt.savefig(str(plots_dir / 'viva_slide2_results.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   Viva presentation slides saved:")
    print(f"      - viva_slide1_problem.png")
    print(f"      - viva_slide2_results.png")
    print("="*80 + "\n")

if __name__ == '__main__':
    print("\n" + "="*80)
    print(" DETAILED ANALYSIS FOR MINOR PROJECT VIVA")
    print("="*80)
    print("\n This script provides additional analysis beyond the main simulation.\n")
    
    analyze_precoding_effect()
    compare_with_without_opportunistic()
    generate_viva_presentation_slides()
    
    print("\n" + "="*80)
    print(" ANALYSIS COMPLETE")
    print("="*80)
    print("\n All visualizations saved to 'plots/' directory.")
    print(" Review DETAILED_EXPLANATION.md for comprehensive viva preparation.\n")
