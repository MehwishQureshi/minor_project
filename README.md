# NOMA Precoding Implementation

## Project Overview
This project implements the research paper:
**"A Novel Precoding Technique for Non-Orthogonal Multiple Access"**  
by Huseyin Haci (Procedia Computer Science, 2017)

### What Does This Implementation Do?
Compares **Standard NOMA** vs **Precoded NOMA with Opportunistic Selection** to demonstrate:
- ✅ Reduced Bit Error Rate (BER)
- ✅ Interference suppression through Walsh-Hadamard precoding
- ✅ SNR gain on favorable subcarriers
- ✅ Per-subcarrier opportunistic selection for performance improvement

---

## System Requirements
- Python 3.8+
- NumPy
- SciPy
- Matplotlib

### Installation
```bash
# Clone or download this repository
cd NOMA_precoding_implementation

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install numpy scipy matplotlib
```

---

## Project Structure
```
NOMA_precoding_implementation/
├── src/
│   ├── config.py          # System parameters (K users, N subcarriers, etc.)
│   ├── utils.py           # Helper functions (QPSK, channel, WH codes)
│   └── simulation.py      # Main simulation & comparison logic
├── plots/                 # Output plots (auto-generated)
├── DETAILED_EXPLANATION.md  # Comprehensive explanation for viva
├── README.md              # This file
└── requirements.txt       # Python dependencies
```

---

## Quick Start

### Run Simulation
```bash
python -m src.simulation
```

### Expected Output
1. **Terminal Output:**
   - System configuration summary
   - Step-by-step simulation progress
   - BER values at each SNR point
   - Performance improvement statistics
   - Summary tables

2. **Generated Plots:** (saved in `plots/` directory)
   - `comparison_ber.png` - BER vs SNR and per-user BER
   - `snr_gain_analysis.png` - SNR gain distribution
   - `interference_comparison.png` - Interference power reduction
   - `constellation_comparison.png` - Received constellation diagrams
   - `opportunistic_selection.png` - Selection decision visualization
   - `summary_dashboard.png` - Comprehensive 6-panel summary

---

## Configuration

Edit `src/config.py` to modify simulation parameters:

```python
NUM_USERS = 3              # Number of NOMA users (K)
NUM_SUBCARRIERS = 64       # OFDM subcarriers (N) - must be power of 2
CP_LEN = 16                # Cyclic prefix length
QAM_ORDER = 4              # Modulation (4=QPSK)
NUM_OFDM_SYMBOLS = 200     # Symbols per simulation run
POWER_ALLOCATION = [1.0, 0.5, 0.2]  # Power per user (descending)
```

**Important Notes:**
- `NUM_SUBCARRIERS` must be power of 2 (for FFT and WH matrix)
- `POWER_ALLOCATION` should be descending (SIC decoding order)
- Increase `NUM_OFDM_SYMBOLS` for more accurate BER estimation (slower)

---

## Understanding the Output

### Terminal Output Example
```
================================================================================
 NOMA PRECODING SIMULATION - COMPARING STANDARD vs PRECODED NOMA
================================================================================

System Configuration:
  - Number of Users (K): 3
  - Number of Subcarriers (N): 64
  - OFDM Symbols per run: 200
  - Modulation: QPSK
  - Power Allocation: [1.0, 0.5, 0.2]
  ...

[STEP 1/5] Generating random data bits for all users...
  ✓ Generated 25600 bits per user (200 OFDM symbols × 64 subcarriers × 2 bits/QPSK)
  ✓ Modulated to QPSK symbols: shape (3, 200, 64)

[STEP 2/5] Generated 64×64 Walsh-Hadamard matrix for precoding
  ✓ WH codes are orthogonal: H @ H^T = 64·I
  ✓ Each user assigned one row of WH matrix as spreading code

[STEP 3/5] Running simulations at different SNR levels...

  SNR = 0 dB:
    → Standard NOMA (baseline)... BER = 0.3633
    → Precoded NOMA (proposed)... BER = 0.3450
    ✓ BER Improvement: 5.04%
    ✓ Subcarriers using precoded signal: 35/64 (54.7%)
  
  SNR = 4 dB:
    → Standard NOMA (baseline)... BER = 0.3300
    → Precoded NOMA (proposed)... BER = 0.3100
    ✓ BER Improvement: 6.06%
    ✓ Subcarriers using precoded signal: 38/64 (59.4%)
  ...
```

### Summary Statistics
```
Key Findings:

1. Average BER Comparison:
   SNR (dB)    Standard NOMA    Precoded NOMA    Improvement
   ----------------------------------------------------------------
   0           0.363333         0.345000         5.04%
   4           0.330000         0.310000         6.06%
   8           0.279167         0.255000         8.65%
   12          0.234792         0.203125         13.49%

2. Per-User BER at SNR = 12 dB:
   User        Standard NOMA    Precoded NOMA
   --------------------------------------------------
   User 1      0.122           0.098
   User 2      0.206           0.178
   User 3      0.378           0.333

3. Interference Reduction (average across subcarriers):
   Before precoding: 1.234567
   After precoding:  1.012345
   Reduction: 18.00%

4. SNR Gain Statistics:
   Mean SNR gain: 1.25 dB
   Max SNR gain:  5.67 dB
   Min SNR gain:  -2.34 dB
   Subcarriers with positive gain: 42/64 (65.6%)
```

---

## Key Concepts (Viva Prep)

### 1. Standard NOMA
- Multiple users share same time-frequency resources
- Differentiated by **power domain** (different transmit powers)
- Receiver uses **SIC** to decode users sequentially
- **Problem:** Unpredictable interference from signal superposition

### 2. Walsh-Hadamard Precoding
- Apply orthogonal codes (±1 chips) to each user's symbols
- Changes phase relationships between users' signals
- **Goal:** Exploit destructive superposition to reduce interference

### 3. Opportunistic Selection (Key Innovation)
- Receiver compares precoded vs unprecoded signal on **each subcarrier**
- Chooses whichever has higher received power (proxy for SNR)
- **Result:** "Best of both worlds" - benefits where precoding helps, avoids where it hurts

### 4. Successive Interference Cancellation (SIC)
1. Decode strongest user first
2. Subtract their signal from composite
3. Decode next strongest user (now with less interference)
4. Repeat until all users decoded

---

## Plot Interpretation Guide

### Plot 1: BER vs SNR Comparison
- **Left panel:** Average BER curves (standard vs precoded)
  - Green line consistently below red → precoding works!
  - Gap increases with SNR → more benefit at high SNR
- **Right panel:** Per-user BER at highest SNR
  - User 1 (high power) has best BER
  - User 3 (low power) has worst BER
  - All users benefit from precoding

### Plot 2: SNR Gain Analysis
- **Left panel:** SNR gain per subcarrier
  - Green areas: Precoding helps (positive gain)
  - Red areas: Precoding hurts (negative gain)
  - Opportunistic selection uses precoding only in green areas
- **Right panel:** Histogram of SNR gains
  - Shifted right of 0 → overall benefit
  - Wide spread → frequency-selective behavior

### Plot 3: Interference Comparison
- **Left panel:** Interference power per subcarrier
  - Green (precoded) generally below red (standard)
- **Right panel:** Percentage reduction
  - Most subcarriers show 10-40% reduction

### Plot 4: Constellation Diagrams
- **Standard NOMA:** Scattered, noisy
- **Unprecoded:** Similar to standard
- **Precoded:** Tighter clusters → cleaner signal → easier demodulation

### Plot 5: Opportunistic Selection
- **Left panel:** Which subcarriers use precoded signal (1) vs unprecoded (0)
- **Right panel:** Received power comparison
  - Green > orange → precoded chosen (makes sense!)

### Plot 6: Summary Dashboard
- Single-page comprehensive view for presentations
- Combines all key metrics

---

## Customizing the Simulation

### Change SNR Range
Edit `simulation.py` line 552:
```python
snr_db_range = [0, 4, 8, 12, 16, 20]  # Add more points
```

### Change Number of Users
Edit `config.py`:
```python
NUM_USERS = 4
POWER_ALLOCATION = [1.0, 0.7, 0.4, 0.2]  # Must match NUM_USERS
```

### Use Higher-Order Modulation
(Requires code modification in `utils.py` - contact for guidance)

---

## Troubleshooting

### Issue: "Hadamard length must be power of 2"
**Solution:** Set `NUM_SUBCARRIERS` to power of 2 (16, 32, 64, 128, etc.)

### Issue: "Module not found"
**Solution:** Run from project root: `python -m src.simulation` (not `python src/simulation.py`)

### Issue: Plots not appearing
**Solution:** Check `plots/` directory - files are saved there (not displayed interactively)

### Issue: BER not improving
**Solution:** 
- Increase `NUM_OFDM_SYMBOLS` for more stable statistics
- Check `POWER_ALLOCATION` is descending
- Try different SNR values (higher SNR shows more improvement)

---

## Citation

If you use this code for academic work, please cite the original paper:

```bibtex
@article{haci2017novel,
  title={A novel precoding technique for non-orthogonal multiple access},
  author={Haci, Huseyin},
  journal={Procedia Computer Science},
  volume={120},
  pages={676--683},
  year={2017},
  publisher={Elsevier}
}
```

---

## Additional Resources

📖 **For detailed explanations:** Read `DETAILED_EXPLANATION.md` for:
- Step-by-step signal flow
- Precoding mechanism explained
- SIC decoding process
- Output interpretation
- Viva questions & answers

---

## License
Educational use for academic projects.

---

**Good luck with your minor project presentation! 🚀**
