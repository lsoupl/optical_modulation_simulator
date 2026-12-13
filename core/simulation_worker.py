"""
core/simulation_worker.py
QObject-based worker that runs the full simulation pipeline in a QThread.

BER vs SNR curve: real Monte Carlo sweep (symbol-level, lightweight).
Operating point: full pipeline with pulse-shaping + matched filter.
"""

import traceback
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal

from core import channel, metrics
from core.modulations import qam, qpsk, dp_qpsk


# SNR sweep range for BER curves (Eb/N0, dB)
BER_SNR_RANGE = np.arange(0, 20.5, 0.5)
# Symbols per SNR point in the Monte Carlo sweep
MC_SYMS = 4000


class SimulationWorker(QObject):
    finished = pyqtSignal(dict)
    error    = pyqtSignal(str)

    def __init__(self, mod_name: str, params: dict):
        super().__init__()
        self.mod_name = mod_name
        self.params   = params

    def run(self):
        try:
            self.finished.emit(self._simulate())
        except Exception as e:
            self.error.emit(f"{type(e).__name__}: {e}\n{traceback.format_exc()}")

    # ------------------------------------------------------------------ #
    def _simulate(self) -> dict:
        p       = self.params
        snr_db  = float(p.get("snr_db",          20.0))
        n_sym   = int(  p.get("n_symbols",        4096))
        sps     = int(  p.get("sps",              8))
        rolloff = float(p.get("rolloff",          0.35))
        pn_hz   = float(p.get("phase_noise_hz",   0.0)) * 1e3   # kHz → Hz

        if self.mod_name == "QAM":
            return self._sim_qam(n_sym, snr_db, sps, rolloff, pn_hz, p)
        elif self.mod_name == "QPSK":
            return self._sim_qpsk(n_sym, snr_db, sps, rolloff, pn_hz, p)
        elif self.mod_name == "DP-QPSK":
            return self._sim_dp_qpsk(n_sym, snr_db, sps, rolloff, pn_hz, p)
        else:
            raise ValueError(f"Unknown modulation: {self.mod_name}")

    # ================================================================== #
    #  QAM
    # ================================================================== #
    def _sim_qam(self, n_sym, snr_db, sps, rolloff, pn_hz, p) -> dict:
        M   = int(p.get("qam_order", 16))
        bps = int(np.log2(M))

        # ---------- TX ----------
        tx_bits        = np.random.randint(0, 2, n_sym * bps)
        tx_syms, const = qam.modulate(tx_bits, M)

        # Optional IQ impairments
        iq_imb = float(p.get("amplitude_imbalance", 0.0))
        ph_skw = float(p.get("phase_skew_deg",      0.0)) * np.pi / 180
        if iq_imb or ph_skw:
            alpha   = 10.0 ** (iq_imb / 20.0)
            tx_syms = tx_syms.real * alpha + 1j * (tx_syms.imag * np.cos(ph_skw)
                                                    - tx_syms.real * np.sin(ph_skw))

        # ---------- Channel ----------
        waveform = channel.pulse_shape(tx_syms, sps, rolloff)
        rx_wave  = channel.add_awgn_waveform(waveform, snr_db, bps=bps, sps=sps)
        if pn_hz > 0:
            rx_wave = channel.add_phase_noise(rx_wave, pn_hz)

        # ---------- RX ----------
        rx_syms = channel.match_filter(rx_wave, sps, rolloff)
        n       = min(len(tx_syms), len(rx_syms))
        rx_bits, _ = qam.demodulate(rx_syms[:n], M)

        # Ideal reference symbols (nearest constellation point to each TX symbol)
        ideal_rx = const[qam.demodulate(tx_syms[:n], M)[1]]

        # ---------- BER curve ----------
        def _mod(b):  return qam.modulate(b, M)
        def _dem(s):  return qam.demodulate(s, M)[0]

        ber_sim = metrics.simulate_ber_curve(
            BER_SNR_RANGE, _mod, _dem, bps=bps, n_sym=MC_SYMS)
        ber_th  = metrics.ber_theory_qam(BER_SNR_RANGE, M)

        return self._build_result(
            tx_bits[:n * bps], rx_bits,
            ideal_rx, rx_syms[:n],
            const, waveform, rx_wave, sps, snr_db,
            ber_th, ber_sim,
        )

    # ================================================================== #
    #  QPSK
    # ================================================================== #
    def _sim_qpsk(self, n_sym, snr_db, sps, rolloff, pn_hz, p) -> dict:
        tx_bits        = np.random.randint(0, 2, n_sym * 2)
        tx_syms, const = qpsk.modulate(tx_bits)

        freq_off = float(p.get("freq_offset_hz", 0.0)) * 1e6   # MHz → Hz
        waveform = channel.pulse_shape(tx_syms, sps, rolloff)

        if freq_off:
            t        = np.arange(len(waveform)) / (sps * 32e9)
            waveform = waveform * np.exp(1j * 2 * np.pi * freq_off * t)

        rx_wave = channel.add_awgn_waveform(waveform, snr_db, bps=2, sps=sps)
        if pn_hz > 0:
            rx_wave = channel.add_phase_noise(rx_wave, pn_hz)

        rx_syms = channel.match_filter(rx_wave, sps, rolloff)
        n       = min(len(tx_syms), len(rx_syms))
        rx_bits, _ = qpsk.demodulate(rx_syms[:n])

        ber_sim = metrics.simulate_ber_curve(
            BER_SNR_RANGE,
            qpsk.modulate,
            lambda s: qpsk.demodulate(s)[0],
            bps=2, n_sym=MC_SYMS,
        )
        ber_th = metrics.ber_theory_qpsk(BER_SNR_RANGE)

        return self._build_result(
            tx_bits[:n * 2], rx_bits,
            tx_syms[:n], rx_syms[:n],
            const, waveform, rx_wave, sps, snr_db,
            ber_th, ber_sim,
        )

    # ================================================================== #
    #  DP-QPSK
    # ================================================================== #
    def _sim_dp_qpsk(self, n_sym, snr_db, sps, rolloff, pn_hz, p) -> dict:
        bits = np.random.randint(0, 2, n_sym * 4)
        mod  = dp_qpsk.modulate(bits)

        x_wave = channel.pulse_shape(mod["x_symbols"], sps, rolloff)
        y_wave = channel.pulse_shape(mod["y_symbols"], sps, rolloff)

        # Chromatic dispersion
        cd_ps_nm = float(p.get("cd_ps_nm", 0.0))
        if cd_ps_nm:
            # Scale to symbol-rate samples² for the frequency-domain transfer function
            cd_coeff = cd_ps_nm * 1e-3
            x_wave   = dp_qpsk.apply_chromatic_dispersion(x_wave, cd_coeff)
            y_wave   = dp_qpsk.apply_chromatic_dispersion(y_wave, cd_coeff)

        # PMD
        pmd_ps = float(p.get("pmd_ps", 0.0))
        if pmd_ps:
            dgd_samp = pmd_ps * sps / 31.25
            x_wave, y_wave = dp_qpsk.apply_pmd(x_wave, y_wave, dgd_samp)

        # Polarisation crosstalk
        xt_db  = float(p.get("crosstalk_db", -40.0))
        xt_lin = 10.0 ** (xt_db / 20.0)
        x_wave, y_wave = dp_qpsk.apply_crosstalk(x_wave, y_wave, xt_lin)

        # AWGN + phase noise
        x_rx = channel.add_awgn_waveform(x_wave, snr_db, bps=2, sps=sps)
        y_rx = channel.add_awgn_waveform(y_wave, snr_db, bps=2, sps=sps)
        if pn_hz > 0:
            x_rx = channel.add_phase_noise(x_rx, pn_hz)
            y_rx = channel.add_phase_noise(y_rx, pn_hz)

        x_syms_rx = channel.match_filter(x_rx, sps, rolloff)
        y_syms_rx = channel.match_filter(y_rx, sps, rolloff)
        n         = min(len(mod["x_symbols"]), len(x_syms_rx))

        rx_bx, _, rx_by, _ = dp_qpsk.demodulate(x_syms_rx[:n], y_syms_rx[:n])
        tx_bits = np.concatenate([mod["tx_bits_x"][:n * 2], mod["tx_bits_y"][:n * 2]])
        rx_bits = np.concatenate([rx_bx, rx_by])

        rx_syms_all = np.concatenate([x_syms_rx[:n], y_syms_rx[:n]])
        tx_syms_all = np.concatenate([mod["x_symbols"][:n], mod["y_symbols"][:n]])

        ber_sim = metrics.simulate_ber_curve(
            BER_SNR_RANGE,
            qpsk.modulate,
            lambda s: qpsk.demodulate(s)[0],
            bps=2, n_sym=MC_SYMS,
        )
        ber_th = metrics.ber_theory_dp_qpsk(BER_SNR_RANGE)

        return self._build_result(
            tx_bits, rx_bits,
            tx_syms_all, rx_syms_all,
            mod["ideal_constellation"], x_wave, x_rx, sps, snr_db,
            ber_th, ber_sim,
        )

    # ================================================================== #
    #  Assemble results dict
    # ================================================================== #
    def _build_result(
        self,
        tx_bits, rx_bits,
        ideal_syms, rx_syms,
        const, tx_wave, rx_wave,
        sps, snr_db,
        ber_th, ber_sim,
    ) -> dict:

        # ---- Measured metrics ----
        ber_val  = metrics.compute_ber(tx_bits, rx_bits)
        # SNR: compare ideal (decision) symbols vs received
        snr_meas = metrics.compute_snr_db(ideal_syms, rx_syms)
        evm_val  = metrics.compute_evm(ideal_syms, rx_syms)

        # ---- Waveform diagnostics ----
        eye_data         = metrics.extract_eye_data(rx_wave, sps)
        psd_freq, psd_pw = metrics.compute_psd(rx_wave, sps)

        return {
            "mod_name":      self.mod_name,
            "rx_symbols":    rx_syms[:2000],
            "ideal_symbols": const,
            "eye_data":      eye_data,
            "sps":           sps,
            # BER curves
            "ber_snr_range": BER_SNR_RANGE,
            "ber_theory":    ber_th,
            "ber_sim":       ber_sim,
            # Operating point
            "ber":           ber_val,
            "snr_measured":  snr_meas,
            "evm":           evm_val,
            # PSD
            "psd_freq":      psd_freq,
            "psd_power":     psd_pw,
        }
