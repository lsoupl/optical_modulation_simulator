"""
core/modulations/qpsk.py
Gray-coded QPSK modulation / demodulation.
"""

import numpy as np
from typing import Tuple

# Gray-coded QPSK: 00→π/4, 01→3π/4, 11→5π/4, 10→7π/4
_QPSK_PHASES = np.array([1, 3, 5, 7]) * np.pi / 4  # indices 0,1,2,3
_QPSK_CONST  = np.exp(1j * _QPSK_PHASES)

# Gray map: dibit → const index
_GRAY_MAP = np.array([0, 1, 3, 2])   # 00→0, 01→1, 10→3, 11→2

# Inverse: const index → dibit int
_INV_GRAY = np.array([0, 1, 3, 2])   # same table, symmetric


def constellation() -> np.ndarray:
    return _QPSK_CONST.copy()


def modulate(bits: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """bits → QPSK symbols.  len(bits) must be even."""
    n_sym = len(bits) // 2
    bits = bits[: n_sym * 2].reshape(n_sym, 2)
    dibits = bits[:, 0] * 2 + bits[:, 1]   # 2-bit integer
    sym_idx = _GRAY_MAP[dibits]
    symbols = _QPSK_CONST[sym_idx]
    return symbols, _QPSK_CONST


def demodulate(rx_symbols: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Nearest-neighbour QPSK decision → bits."""
    dists   = np.abs(rx_symbols[:, None] - _QPSK_CONST[None, :]) ** 2
    rx_idx  = dists.argmin(axis=1)
    dibits  = _INV_GRAY[rx_idx]          # gray decode
    b0 = (dibits >> 1) & 1
    b1 =  dibits       & 1
    rx_bits = np.stack([b0, b1], axis=1).flatten()
    return rx_bits, rx_idx
