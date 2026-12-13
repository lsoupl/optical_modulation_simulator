"""
core/modulations/dp_qpsk.py
Dual-Polarization QPSK modulation / demodulation.
Models two orthogonal polarizations X and Y, each carrying independent QPSK.
Impairments: PMD (DGD), chromatic dispersion (frequency-domain), pol. crosstalk.
"""

import numpy as np
from typing import Tuple, Dict
from core.modulations import qpsk


def modulate(bits: np.ndarray) -> Dict[str, np.ndarray]:
    """
    Split bits equally between X and Y polarizations, each QPSK-modulated.
    Returns dict with 'x_symbols', 'y_symbols', 'ideal_constellation'.
    """
    n_total = (len(bits) // 4) * 4     # ensure divisible by 4
    half    = n_total // 2

    x_syms, const = qpsk.modulate(bits[:half])
    y_syms, _     = qpsk.modulate(bits[half:n_total])

    return {
        "x_symbols":         x_syms,
        "y_symbols":         y_syms,
        "ideal_constellation": const,
        "tx_bits_x":         bits[:half],
        "tx_bits_y":         bits[half:n_total],
    }


def apply_pmd(x: np.ndarray, y: np.ndarray, dgd_samples: float) -> Tuple[np.ndarray, np.ndarray]:
    """
    Simple first-order PMD: delay Y polarization relative to X by dgd_samples.
    Implemented via fractional delay in frequency domain.
    """
    if dgd_samples == 0:
        return x, y
    N   = len(x)
    f   = np.fft.fftfreq(N)
    H   = np.exp(-1j * 2 * np.pi * f * dgd_samples)
    y_d = np.fft.ifft(np.fft.fft(y) * H)
    return x, y_d


def apply_chromatic_dispersion(signal: np.ndarray, cd_coeff: float) -> np.ndarray:
    """
    Apply CD in frequency domain.
    cd_coeff: β₂ L / 2  in units of samples² (pre-computed by caller).
    H(f) = exp(j * cd_coeff * (2πf)²)
    """
    if cd_coeff == 0:
        return signal
    N = len(signal)
    f = np.fft.fftfreq(N)
    H = np.exp(1j * cd_coeff * (2 * np.pi * f) ** 2)
    return np.fft.ifft(np.fft.fft(signal) * H)


def apply_crosstalk(x: np.ndarray, y: np.ndarray, xt_linear: float
                    ) -> Tuple[np.ndarray, np.ndarray]:
    """
    Linear polarization crosstalk: X += xt * Y,  Y += xt * X.
    xt_linear = 10^(crosstalk_dB / 20).
    """
    if xt_linear == 0:
        return x, y
    x_out = x + xt_linear * y
    y_out = y + xt_linear * x
    return x_out, y_out


def demodulate(rx_x: np.ndarray, rx_y: np.ndarray
               ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Independent QPSK demodulation on both polarizations.
    Returns (rx_bits_x, rx_idx_x, rx_bits_y, rx_idx_y).
    """
    rx_bits_x, rx_idx_x = qpsk.demodulate(rx_x)
    rx_bits_y, rx_idx_y = qpsk.demodulate(rx_y)
    return rx_bits_x, rx_idx_x, rx_bits_y, rx_idx_y
