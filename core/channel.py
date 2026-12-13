"""
core/channel.py
Signal impairment models:
  - AWGN noise (applied at symbol level before pulse-shaping, correct Eb/N0)
  - Wiener phase noise (laser linewidth)
  - RRC pulse shaping / matched filter
"""

import numpy as np
from scipy.signal import fftconvolve


def add_awgn_symbols(symbols: np.ndarray, snr_db: float, bps: int = 2) -> np.ndarray:
    """
    Add complex AWGN directly to a SYMBOL stream (after downsampling / before decisions).
    snr_db : Eb/N0 in dB.
    bps    : bits per symbol, used for Eb→Es conversion: Es/N0 = Eb/N0 * bps.

    The constellation is assumed to be normalised to unit average power (E[|s|²] = 1).
    If not, we measure the actual symbol power and scale accordingly.
    """
    snr_lin = 10.0 ** (snr_db / 10.0)
    es_n0   = snr_lin * bps                            # Es/N0 (linear)
    es      = np.mean(np.abs(symbols) ** 2)            # actual average symbol energy
    n0      = es / es_n0                               # one-sided noise PSD per dimension
    std     = np.sqrt(n0 / 2.0)                        # std per I or Q component
    noise   = std * (np.random.randn(*symbols.shape)
                     + 1j * np.random.randn(*symbols.shape))
    return symbols + noise


def add_awgn_waveform(waveform: np.ndarray, snr_db: float,
                      bps: int = 2, sps: int = 1) -> np.ndarray:
    """
    Add AWGN to a pulse-shaped WAVEFORM with correct Eb/N0 scaling.
    The oversampled signal has sps samples per symbol, so the noise
    power per sample must be scaled by 1/sps relative to the symbol-level case.

    snr_db : Eb/N0 in dB (same axis as theory curves).
    bps    : bits per symbol.
    sps    : samples per symbol (oversampling factor).
    """
    snr_lin  = 10.0 ** (snr_db / 10.0)
    es_n0    = snr_lin * bps
    # Average symbol energy estimated from waveform (sum over sps samples ~ sps * Es)
    sig_pwr  = np.mean(np.abs(waveform) ** 2)          # power per sample
    es       = sig_pwr * sps                            # approximate Es
    n0       = es / es_n0
    # Noise power per sample = N0 / (2 * sps) per dimension (two-sided)
    std      = np.sqrt(n0 / 2.0)   # MF processing gain already in Es estimate
    noise    = std * (np.random.randn(*waveform.shape)
                      + 1j * np.random.randn(*waveform.shape))
    return waveform + noise


# Keep old name as alias for backward compatibility
def add_awgn(symbols: np.ndarray, snr_db: float, bps: int = 2) -> np.ndarray:
    """Alias: add AWGN to symbol-rate data."""
    return add_awgn_symbols(symbols, snr_db, bps)


def add_phase_noise(signal: np.ndarray, linewidth_hz: float,
                    symbol_rate_hz: float = 32e9) -> np.ndarray:
    """
    Wiener (random-walk) phase noise model.
    linewidth_hz   : combined laser linewidth (Tx + Rx) in Hz.
    symbol_rate_hz : symbol rate in Hz (default 32 GBaud).
    """
    if linewidth_hz == 0:
        return signal
    sigma2     = 2 * np.pi * linewidth_hz / symbol_rate_hz
    increments = np.random.randn(len(signal)) * np.sqrt(sigma2)
    phase      = np.cumsum(increments)
    return signal * np.exp(1j * phase)


def rrc_filter(sps: int, rolloff: float, span: int = 10) -> np.ndarray:
    """
    Root-Raised Cosine FIR impulse response (energy-normalised).
    sps     : samples per symbol
    rolloff : roll-off factor α  (0, 1]
    span    : filter half-length in symbols
    """
    N = span * sps * 2 + 1
    t = (np.arange(N) - (N - 1) / 2) / sps    # normalised time in symbols
    h = np.zeros(N)
    for i, ti in enumerate(t):
        if ti == 0.0:
            h[i] = 1.0 + rolloff * (4.0 / np.pi - 1.0)
        elif abs(abs(ti) - 1.0 / (4.0 * rolloff)) < 1e-6:
            a = rolloff / np.sqrt(2.0)
            h[i] = a * ((1.0 + 2.0 / np.pi) * np.sin(np.pi / (4.0 * rolloff))
                        + (1.0 - 2.0 / np.pi) * np.cos(np.pi / (4.0 * rolloff)))
        else:
            num = (np.sin(np.pi * ti * (1.0 - rolloff))
                   + 4.0 * rolloff * ti * np.cos(np.pi * ti * (1.0 + rolloff)))
            den = np.pi * ti * (1.0 - (4.0 * rolloff * ti) ** 2)
            h[i] = num / den
    h /= np.sqrt(np.sum(h ** 2))
    return h


def pulse_shape(symbols: np.ndarray, sps: int, rolloff: float) -> np.ndarray:
    """Upsample symbols + TX RRC filter."""
    up       = np.zeros(len(symbols) * sps, dtype=complex)
    up[::sps] = symbols
    h        = rrc_filter(sps, rolloff)
    return fftconvolve(up, h, mode="same")


def match_filter(signal: np.ndarray, sps: int, rolloff: float) -> np.ndarray:
    """RRC matched filter + downsample to symbol rate."""
    h        = rrc_filter(sps, rolloff)
    filtered = fftconvolve(signal, h, mode="same")
    return filtered[::sps]
