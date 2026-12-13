"""
core/metrics.py
BER, SNR, EVM calculations + theoretical BER curves.
"""

import numpy as np
from scipy.special import erfc
from typing import Callable


# ------------------------------------------------------------------ #
#  Measured metrics
# ------------------------------------------------------------------ #

def compute_ber(tx_bits: np.ndarray, rx_bits: np.ndarray) -> float:
    n      = min(len(tx_bits), len(rx_bits))
    errors = int(np.sum(tx_bits[:n] != rx_bits[:n]))
    return errors / n if n > 0 else float("nan")


def compute_snr_db(tx_symbols: np.ndarray, rx_symbols: np.ndarray) -> float:
    """
    Measured Es/N0 in dB.
    tx_symbols : ideal (decision) symbols aligned with rx_symbols.
    rx_symbols : received symbols after matched filter.
    """
    n         = min(len(tx_symbols), len(rx_symbols))
    es        = float(np.mean(np.abs(tx_symbols[:n]) ** 2))
    noise_pwr = float(np.mean(np.abs(rx_symbols[:n] - tx_symbols[:n]) ** 2))
    if noise_pwr <= 0:
        return float("inf")
    return 10.0 * np.log10(es / noise_pwr)


def compute_evm(tx_symbols: np.ndarray, rx_symbols: np.ndarray) -> float:
    """EVM RMS in percent."""
    n         = min(len(tx_symbols), len(rx_symbols))
    err_pwr   = float(np.mean(np.abs(rx_symbols[:n] - tx_symbols[:n]) ** 2))
    ref_pwr   = float(np.mean(np.abs(tx_symbols[:n]) ** 2))
    return float(np.sqrt(err_pwr / ref_pwr) * 100.0) if ref_pwr > 0 else float("nan")


# ------------------------------------------------------------------ #
#  Theoretical BER curves  (all vs Eb/N0 in dB)
# ------------------------------------------------------------------ #

def ber_theory_qpsk(snr_db: np.ndarray) -> np.ndarray:
    """QPSK (= BPSK per dimension): BER = 0.5 * erfc(sqrt(Eb/N0))."""
    eb_n0 = 10.0 ** (snr_db / 10.0)
    return 0.5 * erfc(np.sqrt(eb_n0))


def ber_theory_qam(snr_db: np.ndarray, M: int) -> np.ndarray:
    """
    Gray-coded M-QAM BER vs Eb/N0.
    BER ≈ (2/log2(M)) * (1 - 1/sqrt(M)) * erfc(sqrt(3*log2(M)*Eb/N0 / (2*(M-1))))
    """
    bps   = np.log2(M)
    eb_n0 = 10.0 ** (snr_db / 10.0)
    arg   = np.sqrt(3.0 * bps * eb_n0 / (2.0 * (M - 1)))
    return (2.0 / bps) * (1.0 - 1.0 / np.sqrt(M)) * erfc(arg)


def ber_theory_dp_qpsk(snr_db: np.ndarray) -> np.ndarray:
    """DP-QPSK: each polarisation carries QPSK → same formula."""
    return ber_theory_qpsk(snr_db)


# ------------------------------------------------------------------ #
#  Simulated BER curve via Monte Carlo sweep
# ------------------------------------------------------------------ #

def simulate_ber_curve(
    snr_db_range: np.ndarray,
    modulate_fn:  Callable,          # (bits) -> (tx_syms, const)
    demodulate_fn: Callable,         # (rx_syms) -> rx_bits
    bps: int,
    n_sym: int = 2000,
) -> np.ndarray:
    """
    Run a lightweight Monte Carlo BER sweep over snr_db_range.
    Uses symbol-level AWGN (no pulse shaping) for speed.
    Returns BER array, NaN where < 1 error was observed.
    """
    from core.channel import add_awgn_symbols   # local import to avoid circularity

    ber_out = np.full(len(snr_db_range), np.nan)
    bits    = np.random.randint(0, 2, n_sym * bps)
    tx_syms, _ = modulate_fn(bits)

    for i, snr in enumerate(snr_db_range):
        rx_syms        = add_awgn_symbols(tx_syms, snr, bps=bps)
        rx_bits        = demodulate_fn(rx_syms)
        nb             = min(len(bits), len(rx_bits))
        errors         = int(np.sum(bits[:nb] != rx_bits[:nb]))
        ber_out[i]     = errors / nb if nb > 0 else np.nan

    return ber_out


# ------------------------------------------------------------------ #
#  PSD (Welch method)
# ------------------------------------------------------------------ #

def compute_psd(signal: np.ndarray, sps: int,
                n_fft: int = 1024) -> tuple:
    """
    Welch-like averaged PSD.
    Returns (freq_normalised, psd_dB).
    """
    hop  = n_fft // 2
    win  = np.hanning(n_fft)
    segs = []
    for start in range(0, len(signal) - n_fft, hop):
        seg = signal[start: start + n_fft]
        segs.append(np.abs(np.fft.fft(seg * win)) ** 2)
    if not segs:
        return np.zeros(n_fft), np.full(n_fft, -120.0)
    psd    = np.fft.fftshift(np.mean(segs, axis=0))
    freq   = np.fft.fftshift(np.fft.fftfreq(n_fft, d=1.0 / sps))
    return freq, 10.0 * np.log10(psd + 1e-20)


# ------------------------------------------------------------------ #
#  Eye diagram extraction
# ------------------------------------------------------------------ #

def extract_eye_data(signal: np.ndarray, sps: int,
                     max_traces: int = 500) -> np.ndarray:
    """
    Slice waveform into 2-symbol windows for overlay eye diagram.
    Returns complex array of shape (n_traces, 2*sps).
    """
    win  = 2 * sps
    n_tr = min(max_traces, len(signal) // win)
    data = np.empty((n_tr, win), dtype=complex)
    for i in range(n_tr):
        data[i] = signal[i * win: i * win + win]
    return data
