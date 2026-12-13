"""
PlotPanel — сетка 2×2 с matplotlib-графиками, встроенными в PyQt6.
  [0,0] Сигнальное созвездие
  [0,1] Глаз-диаграмма
  [1,0] BER vs SNR
  [1,1] Спектральная плотность мощности
"""

from PyQt6.QtWidgets import QWidget, QGridLayout, QVBoxLayout, QSizePolicy
from PyQt6.QtCore import Qt

import numpy as np
import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


DARK_BG    = "#1e1e2e"
AXES_BG    = "#181825"
TEXT_COLOR = "#cdd6f4"
GRID_COLOR = "#313244"
ACCENT     = "#89b4fa"
ACCENT2    = "#f38ba8"
ACCENT3    = "#a6e3a1"
ACCENT4    = "#fab387"


class PlotWidget(QWidget):
    """Один matplotlib-график."""
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.title = title

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.fig    = Figure(facecolor=DARK_BG, tight_layout=True)
        self.canvas = FigureCanvas(self.fig)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.canvas)

        self.ax = self.fig.add_subplot(111)
        self._style_axes(self.ax)
        self.ax.set_title(title, color=TEXT_COLOR, fontsize=10, pad=6)

    def _style_axes(self, ax):
        ax.set_facecolor(AXES_BG)
        ax.tick_params(colors=TEXT_COLOR, labelsize=8)
        ax.xaxis.label.set_color(TEXT_COLOR)
        ax.yaxis.label.set_color(TEXT_COLOR)
        for spine in ax.spines.values():
            spine.set_edgecolor(GRID_COLOR)
        ax.grid(True, color=GRID_COLOR, linewidth=0.5, alpha=0.7)

    def clear(self):
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        self._style_axes(self.ax)
        self.ax.set_title(self.title, color=TEXT_COLOR, fontsize=10, pad=6)

    def redraw(self):
        self.canvas.draw_idle()


# ===================================================================== #

class PlotPanel(QWidget):
    def __init__(self, mod_name: str, parent=None):
        super().__init__(parent)
        self.mod_name = mod_name
        self._build_ui()

    def _build_ui(self):
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(6)

        self.pw_constellation = PlotWidget("Сигнальное созвездие")
        self.pw_eye           = PlotWidget("Глаз-диаграмма")
        self.pw_ber           = PlotWidget("BER vs SNR")
        self.pw_psd           = PlotWidget("Спектральная плотность мощности")

        grid.addWidget(self.pw_constellation, 0, 0)
        grid.addWidget(self.pw_eye,           0, 1)
        grid.addWidget(self.pw_ber,           1, 0)
        grid.addWidget(self.pw_psd,           1, 1)

        for i in range(2):
            grid.setRowStretch(i, 1)
            grid.setColumnStretch(i, 1)

    # ------------------------------------------------------------------ #
    def update_plots(self, results: dict):
        self._draw_constellation(results)
        self._draw_eye(results)
        self._draw_ber(results)
        self._draw_psd(results)

    # ------------------------------------------------------------------ #
    #  Сигнальное созвездие
    # ------------------------------------------------------------------ #
    def _draw_constellation(self, r: dict):
        pw = self.pw_constellation
        pw.clear()
        ax = pw.ax

        rx_syms = r.get("rx_symbols")
        tx_syms = r.get("ideal_symbols")

        if rx_syms is not None:
            ax.scatter(rx_syms.real, rx_syms.imag,
                       s=3, alpha=0.4, color=ACCENT, linewidths=0, label="Приём")
        if tx_syms is not None:
            ax.scatter(tx_syms.real, tx_syms.imag,
                       s=40, color=ACCENT2, marker="+", linewidths=1, label="Идеал")

        ax.set_xlabel("Синфазная составляющая (I)", fontsize=8)
        ax.set_ylabel("Квадратурная составляющая (Q)", fontsize=8)
        ax.set_aspect("equal")
        ax.legend(fontsize=7, loc="upper right",
                  facecolor=DARK_BG, labelcolor=TEXT_COLOR, framealpha=0.8)
        ax.set_title("Сигнальное созвездие", color=TEXT_COLOR, fontsize=10, pad=6)
        pw.redraw()

    # ------------------------------------------------------------------ #
    #  Глаз-диаграмма
    # ------------------------------------------------------------------ #
    def _draw_eye(self, r: dict):
        pw = self.pw_eye
        pw.clear()
        ax = pw.ax

        eye_data = r.get("eye_data")
        if eye_data is not None and len(eye_data) > 0:
            t = np.linspace(0, 2, eye_data.shape[1])
            for trace in eye_data[:300]:
                ax.plot(t, trace.real, color=ACCENT, alpha=0.06, linewidth=0.8)
            # Средняя трасса
            ax.plot(t, eye_data[:300].real.mean(axis=0),
                    color=ACCENT3, linewidth=1.2, alpha=0.9, label="Среднее")
            for xv in [0, 1, 2]:
                ax.axvline(xv, color=GRID_COLOR, linewidth=0.8, linestyle="--")
            ax.legend(fontsize=7, facecolor=DARK_BG, labelcolor=TEXT_COLOR, framealpha=0.8)

        ax.set_xlabel("Время (UI)", fontsize=8)
        ax.set_ylabel("Амплитуда", fontsize=8)
        ax.set_title("Глаз-диаграмма", color=TEXT_COLOR, fontsize=10, pad=6)
        pw.redraw()

    # ------------------------------------------------------------------ #
    #  BER vs SNR
    # ------------------------------------------------------------------ #
    def _draw_ber(self, r: dict):
        pw = self.pw_ber
        pw.clear()
        ax = pw.ax

        snr_range  = r.get("ber_snr_range")
        ber_theory = r.get("ber_theory")
        ber_sim    = r.get("ber_sim")

        if snr_range is not None and ber_theory is not None:
            ax.semilogy(snr_range, ber_theory,
                        color=ACCENT2, linewidth=1.6,
                        linestyle="--", label="Теория")

        if snr_range is not None and ber_sim is not None:
            valid = np.asarray(ber_sim) > 0
            if valid.any():
                ax.semilogy(np.asarray(snr_range)[valid],
                            np.asarray(ber_sim)[valid],
                            color=ACCENT3, linewidth=1.4,
                            marker="o", markersize=3.5, label="Симуляция")

        # Рабочая точка
        snr_op = r.get("snr_measured")
        ber_op = r.get("ber")
        if snr_op is not None and ber_op is not None and np.isfinite(ber_op) and ber_op > 0:
            ax.scatter([snr_op], [ber_op],
                       color=ACCENT4, s=70, zorder=6,
                       label=f"Рабочая точка\n{snr_op:.1f} дБ / {ber_op:.1e}")

        ax.set_xlabel("Eb/N₀ (дБ)", fontsize=8)
        ax.set_ylabel("BER", fontsize=8)
        ax.legend(fontsize=7, facecolor=DARK_BG, labelcolor=TEXT_COLOR, framealpha=0.8)
        ax.set_title("BER vs SNR", color=TEXT_COLOR, fontsize=10, pad=6)
        ax.grid(True, which="both", color=GRID_COLOR, linewidth=0.5, alpha=0.7)
        pw.redraw()

    # ------------------------------------------------------------------ #
    #  Спектральная плотность мощности
    # ------------------------------------------------------------------ #
    def _draw_psd(self, r: dict):
        pw = self.pw_psd
        pw.clear()
        ax = pw.ax

        psd_f = r.get("psd_freq")
        psd_p = r.get("psd_power")

        if psd_f is not None and psd_p is not None:
            ax.plot(psd_f, psd_p, color=ACCENT, linewidth=1.0)
            ax.fill_between(psd_f, psd_p, alpha=0.15, color=ACCENT)

        ax.set_xlabel("Частота (нормированная)", fontsize=8)
        ax.set_ylabel("Мощность (дБ)", fontsize=8)
        ax.set_title("Спектральная плотность мощности", color=TEXT_COLOR, fontsize=10, pad=6)
        pw.redraw()
