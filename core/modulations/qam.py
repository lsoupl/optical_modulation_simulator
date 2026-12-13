"""
core/modulations/qam.py
M-QAM modulation / demodulation with Gray coding.
"""

import numpy as np
from typing import Tuple


def gray_encode_1d(n: int) -> np.ndarray:
    """Return Gray-coded integer array for 0..n-1."""
    x = np.arange(n)
    return x ^ (x >> 1)


def qam_constellation(M: int) -> np.ndarray:
    """
    Generate normalized Gray-coded M-QAM constellation.
    M must be a power of 4 (4, 16, 64, 256).
    Returns complex array of length M sorted by symbol index.
    """
    assert M in (4, 16, 64, 256), f"Unsupported QAM order: {M}"
    sqrt_m = int(np.sqrt(M))
    levels = np.arange(sqrt_m) * 2 - (sqrt_m - 1)  # e.g. [-3,-1,1,3] for 16-QAM

    gray = gray_encode_1d(sqrt_m)
    # Map gray index → level
    gray_to_level = np.zeros(sqrt_m, dtype=float)
    for i, g in enumerate(gray):
        gray_to_level[g] = levels[i]

    pts = []
    for qi in range(sqrt_m):         # Q (row)
        for ii in range(sqrt_m):     # I (col)
            I_val = gray_to_level[ii]
            Q_val = gray_to_level[qi]
            pts.append(complex(I_val, Q_val))

    # Normalize average power to 1
    pts = np.array(pts)
    pts /= np.sqrt(np.mean(np.abs(pts) ** 2))
    return pts


def modulate(bits: np.ndarray, M: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    Map bits → complex symbols.
    Returns (symbols, ideal_constellation).
    """
    bps = int(np.log2(M))
    n_sym = len(bits) // bps
    bits = bits[: n_sym * bps].reshape(n_sym, bps)

    # Each row of bits → integer index
    powers = 2 ** np.arange(bps - 1, -1, -1)
    indices = (bits * powers).sum(axis=1)

    const = qam_constellation(M)
    symbols = const[indices]
    return symbols, const


def demodulate(rx_symbols: np.ndarray, M: int) -> Tuple[np.ndarray, np.ndarray]:
    """
    Minimum-distance decision + bit de-mapping.
    Returns (rx_bits, rx_indices).
    """
    const = qam_constellation(M)
    bps = int(np.log2(M))

    # Nearest-neighbour decision
    dists = np.abs(rx_symbols[:, None] - const[None, :]) ** 2  # (N, M)
    rx_idx = dists.argmin(axis=1)

    # Index → bits (MSB first)
    rx_bits = np.unpackbits(
        rx_idx.astype(np.uint8)[:, None], axis=1, bitorder="big"
    )[:, -bps:]

    return rx_bits.flatten(), rx_idx
