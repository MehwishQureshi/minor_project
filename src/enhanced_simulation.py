import numpy as np
from .config import NUM_USERS, NUM_SUBCARRIERS, NUM_OFDM_SYMBOLS, POWER_ALLOCATION, CP_LEN, RNG
from .utils import generate_hadamard_matrix
from .simulation import (
    generate_bits_and_symbols,
    transmit_and_receive_standard_noma,
    transmit_and_receive_precoded_noma,
    display_summary_statistics,
)
from .enhancements import transmit_and_receive_enhanced_noma
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import warnings

warnings.filterwarnings("ignore")


def run_enhanced_sims(snr_list_db):
    """
    Run 3-way comparison:
      1) Standard NOMA (no precoding)
      2) Original Precoded NOMA (paper's method)
      3) Enhanced Precoded NOMA (our contributions)
    """
    print("\n" + "=" * 80)
    print(" ENHANCED NOMA PRECODING SIMULATION - 3-WAY COMPARISON")
    print("=" * 80)
    print(f"\nSystem Configuration:")
    print(f"  - Number of Users (K): {NUM_USERS}")
    print(f"  - Number of Subcarriers (N): {NUM_SUBCARRIERS}")
    print(f"  - OFDM Symbols per run: {NUM_OFDM_SYMBOLS}")
    print(f"  - Modulation: QPSK")
    print(f"  - Power Allocation: {POWER_ALLOCATION}")
    print(f"  - Cyclic Prefix Length: {CP_LEN}")
    print(f"\nComparison Modes:")
    print(f"  1) Standard NOMA (baseline)")
    print(f"  2) Original Precoded NOMA (Walsh-Hadamard + opportunistic selection)")
    print(f"  3) Enhanced Precoded NOMA (adaptive codes + hybrid combining + SIC mitigation)")
    print("\n" + "-" * 80)

    rng = RNG
    K = NUM_USERS
    N = NUM_SUBCARRIERS
    S = NUM_OFDM_SYMBOLS

    print("\n[STEP 1/5] Generating random data bits for all users...")
    users_bits, users_syms = generate_bits_and_symbols(K, N, S, rng)
    print(
        f"  OK Generated {users_bits.shape[1]} bits per user "
        f"({S} OFDM symbols x {N} subcarriers x 2 bits/QPSK)"
    )
    print(f"  OK Modulated to QPSK symbols: shape {users_syms.shape}")

    H = generate_hadamard_matrix(N)
    print(f"\n[STEP 2/5] Walsh-Hadamard matrix ready for precoding (size {N}x{N})")

    results_standard = {}
    results_precoded = {}
    results_enhanced = {}

    print("\n[STEP 3/5] Running simulations at different SNR levels...\n")

    for snr in snr_list_db:
        print(f"  SNR = {snr} dB:")

        # Standard NOMA
        print(f"    -> Standard NOMA (baseline)...", end=" ")
        ber_std, int_std, noisy_std, h = transmit_and_receive_standard_noma(
            users_syms, users_bits, snr, rng
        )
        print(f"BER = {np.mean(ber_std):.4f}")

        # Original Precoded NOMA
        print(f"    -> Original Precoded NOMA...", end=" ")
        (
            ber_prec,
            snr_gain_db_orig,
            int_b_orig,
            int_a_orig,
            noisy_un_orig,
            noisy_prec_orig,
            chosen_fd_orig,
            h_orig,
            choose_prec_orig,
        ) = transmit_and_receive_precoded_noma(
            users_syms, users_bits, snr, rng, h_reuse=h
        )
        print(f"BER = {np.mean(ber_prec):.4f}")

        # Enhanced Precoded NOMA
        print(f"    -> Enhanced Precoded NOMA...", end=" ")
        metrics_enh = transmit_and_receive_enhanced_noma(
            users_syms, users_bits, snr, rng, h_reuse=h
        )
        ber_enh = metrics_enh["ber"]
        print(f"BER = {np.mean(ber_enh):.4f}")

        imp_orig = (np.mean(ber_std) - np.mean(ber_prec)) / np.mean(ber_std) * 100
        imp_enh = (np.mean(ber_std) - np.mean(ber_enh)) / np.mean(ber_std) * 100

        print(f"    Improvement vs Standard (Original): {imp_orig:.2f}%")
        print(f"    Improvement vs Standard (Enhanced): {imp_enh:.2f}%")

        results_standard[snr] = {
            "ber": ber_std,
            "interference": int_std,
            "noisy_rx": noisy_std,
            "h": h,
        }

        results_precoded[snr] = {
            "ber": ber_prec,
            "ber_per_user": ber_prec,
            "snr_gain_db": snr_gain_db_orig,
            "int_before": int_b_orig,
            "int_after": int_a_orig,
            "noisy_un": noisy_un_orig,
            "noisy_prec": noisy_prec_orig,
            "chosen_fd": chosen_fd_orig,
            "h": h_orig,
            "choose_precoded": choose_prec_orig,
        }

        results_enhanced[snr] = metrics_enh

    print("\n[STEP 4/5] Computing performance metrics and comparisons...")

    print("\n[STEP 5/5] Generating enhanced comparison plots...")
    generate_enhanced_plots(results_standard, results_precoded, results_enhanced, snr_list_db)

    print("\n" + "=" * 80)
    print(" ENHANCED SIMULATION COMPLETE")
    print("=" * 80)
    print("\nKey Findings (Standard vs Original vs Enhanced):")
    display_enhanced_summary(results_standard, results_precoded, results_enhanced, snr_list_db)

    return results_standard, results_precoded, results_enhanced


def display_enhanced_summary(results_std, results_prec, results_enh, snr_list):
    print("\n1. Average BER Comparison (3-way):")
    print(
        f"   {'SNR (dB)':<10} {'Standard':<16} {'Original Precoded':<20} "
        f"{'Enhanced Precoded':<20} {'Best Method':<15}"
    )
    print("   " + "-" * 85)

    for snr in snr_list:
        ber_std = np.mean(results_std[snr]["ber"])
        ber_orig = np.mean(results_prec[snr]["ber"])
        ber_enh = np.mean(results_enh[snr]["ber"])
        ber_vals = [("Standard", ber_std), ("Original", ber_orig), ("Enhanced", ber_enh)]
        best_method = min(ber_vals, key=lambda x: x[1])[0]
        print(
            f"   {snr:<10} {ber_std:<16.6f} {ber_orig:<20.6f} "
            f"{ber_enh:<20.6f} {best_method:<15}"
        )

    last_snr = snr_list[-1]
    print(f"\n2. Per-User BER at SNR = {last_snr} dB:")
    print(
        f"   {'User':<10} {'Standard':<16} {'Original Precoded':<20} "
        f"{'Enhanced Precoded':<20}"
    )
    print("   " + "-" * 75)
    for k in range(NUM_USERS):
        ber_std = results_std[last_snr]["ber"][k]
        ber_orig = results_prec[last_snr]["ber"][k]
        ber_enh = results_enh[last_snr]["ber"][k]
        print(
            f"   User {k+1:<5} {ber_std:<16.6f} {ber_orig:<20.6f} "
            f"{ber_enh:<20.6f}"
        )


def generate_enhanced_plots(results_std, results_prec, results_enh, snr_list):
    from pathlib import Path

    plots_dir = Path(__file__).resolve().parents[1] / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    snrs = sorted(snr_list)
    last_snr = snrs[-1]

    # 1. BER vs SNR - 3 curves
    print("  -> Plot A: BER vs SNR (Standard vs Original vs Enhanced)")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    avg_bers_std = [np.mean(results_std[s]["ber"]) for s in snrs]
    avg_bers_orig = [np.mean(results_prec[s]["ber"]) for s in snrs]
    avg_bers_enh = [np.mean(results_enh[s]["ber"]) for s in snrs]

    ax1.semilogy(snrs, avg_bers_std, "o-", label="Standard NOMA", color="red")
    ax1.semilogy(snrs, avg_bers_orig, "s-", label="Original Precoded", color="green")
    ax1.semilogy(snrs, avg_bers_enh, "d-", label="Enhanced Precoded", color="blue")
    ax1.set_xlabel("SNR (dB)")
    ax1.set_ylabel("Average BER")
    ax1.set_title("BER vs SNR (3-way Comparison)")
    ax1.grid(True, alpha=0.3)
    ax1.legend()

    x = np.arange(NUM_USERS)
    width = 0.25

    ber_std = results_std[last_snr]["ber"]
    ber_orig = results_prec[last_snr]["ber"]
    ber_enh = results_enh[last_snr]["ber"]

    ax2.bar(x - width, ber_std, width, label="Standard", color="red", alpha=0.7)
    ax2.bar(x, ber_orig, width, label="Original", color="green", alpha=0.7)
    ax2.bar(x + width, ber_enh, width, label="Enhanced", color="blue", alpha=0.7)
    ax2.set_xlabel("User Index")
    ax2.set_ylabel("BER")
    ax2.set_title(f"Per-User BER at SNR={last_snr} dB")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"User {i+1}" for i in range(NUM_USERS)])
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(str(plots_dir / "comparison_ber_enhanced.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # 2. User-3 focused comparison at last SNR
    print("  -> Plot B: Weakest user BER comparison (User 3 focus)")
    fig, ax = plt.subplots(figsize=(6, 4))
    u = NUM_USERS - 1  # weakest user (typically lowest power)
    vals = [
        results_std[last_snr]["ber"][u],
        results_prec[last_snr]["ber"][u],
        results_enh[last_snr]["ber"][u],
    ]
    labels = ["Standard", "Original", "Enhanced"]
    colors = ["red", "green", "blue"]

    ax.bar(labels, vals, color=colors, alpha=0.7)
    ax.set_ylabel("BER")
    ax.set_title(f"Weakest User (User {NUM_USERS}) BER at SNR={last_snr} dB")
    ax.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        str(plots_dir / "weakest_user_ber_comparison.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()

    # 3. Summary dashboard for viva (compact 3-way view)
    print("  -> Plot C: Enhanced summary dashboard")
    fig = plt.figure(figsize=(16, 9))
    gs = GridSpec(2, 3, figure=fig, hspace=0.35, wspace=0.35)

    # Top-left: BER vs SNR
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.semilogy(snrs, avg_bers_std, "o-", label="Standard", color="red")
    ax1.semilogy(snrs, avg_bers_orig, "s-", label="Original", color="green")
    ax1.semilogy(snrs, avg_bers_enh, "d-", label="Enhanced", color="blue")
    ax1.set_xlabel("SNR (dB)")
    ax1.set_ylabel("Average BER")
    ax1.set_title("BER vs SNR")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=9)

    # Top-middle: Per-user BER
    ax2 = fig.add_subplot(gs[0, 1])
    x = np.arange(NUM_USERS)
    width = 0.25
    ax2.bar(x - width, ber_std, width, label="Standard", color="red", alpha=0.7)
    ax2.bar(x, ber_orig, width, label="Original", color="green", alpha=0.7)
    ax2.bar(x + width, ber_enh, width, label="Enhanced", color="blue", alpha=0.7)
    ax2.set_xlabel("User")
    ax2.set_ylabel("BER")
    ax2.set_title(f"Per-User BER (SNR={last_snr} dB)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{i+1}" for i in range(NUM_USERS)])
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=9)

    # Top-right: SNR gain comparison (original vs enhanced)
    ax3 = fig.add_subplot(gs[0, 2])
    snr_gain_orig = results_prec[last_snr]["snr_gain_db"]
    snr_gain_enh = results_enh[last_snr]["snr_gain_db"]
    ax3.plot(snr_gain_orig, label="Original", color="green")
    ax3.plot(snr_gain_enh, label="Enhanced", color="blue")
    ax3.axhline(0, color="black", linestyle="--", linewidth=1)
    ax3.set_xlabel("Subcarrier")
    ax3.set_ylabel("SNR Gain (dB)")
    ax3.set_title("SNR Gain per Subcarrier")
    ax3.grid(True, alpha=0.3)
    ax3.legend(fontsize=9)

    # Bottom-left: Interference comparison (target user)
    ax4 = fig.add_subplot(gs[1, 0])
    int_std = results_std[last_snr]["interference"]
    int_orig = results_prec[last_snr]["int_after"]
    int_enh = results_enh[last_snr]["int_after"]
    ax4.plot(int_std, label="Standard", color="red")
    ax4.plot(int_orig, label="Original", color="green")
    ax4.plot(int_enh, label="Enhanced", color="blue")
    ax4.set_xlabel("Subcarrier")
    ax4.set_ylabel("Interference Power")
    ax4.set_title("Interference Power Comparison")
    ax4.grid(True, alpha=0.3)
    ax4.legend(fontsize=9)

    # Bottom-middle: Weakest user focus
    ax5 = fig.add_subplot(gs[1, 1])
    ax5.bar(labels, vals, color=colors, alpha=0.7)
    ax5.set_ylabel("BER")
    ax5.set_title(f"Weakest User (User {NUM_USERS}) BER")
    ax5.grid(True, axis="y", alpha=0.3)

    # Bottom-right: Precoding usage (original vs enhanced)
    ax6 = fig.add_subplot(gs[1, 2])
    choose_orig = results_prec[last_snr]["choose_precoded"].astype(int)
    choose_enh = results_enh[last_snr]["choose_precoded"].astype(int)
    ax6.step(range(NUM_SUBCARRIERS), choose_orig, where="mid", label="Original", color="green")
    ax6.step(range(NUM_SUBCARRIERS), choose_enh, where="mid", label="Enhanced", color="blue")
    ax6.set_xlabel("Subcarrier")
    ax6.set_ylabel("Use Precoding (1/0)")
    ax6.set_title("Opportunistic / Hybrid Usage")
    ax6.grid(True, alpha=0.3)
    ax6.legend(fontsize=9)

    fig.suptitle("Enhanced NOMA Precoding - 3-Way Comparison Dashboard", fontsize=16)
    plt.savefig(
        str(plots_dir / "enhanced_summary_dashboard.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()

    print(f"\n  Enhanced plots saved to: {plots_dir}")
    print("     - comparison_ber_enhanced.png")
    print("     - weakest_user_ber_comparison.png")
    print("     - enhanced_summary_dashboard.png")


if __name__ == "__main__":
    snr_db_range = [0, 4, 8, 12]
    run_enhanced_sims(snr_db_range)


