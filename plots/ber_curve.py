"""
plots/ber_curve.py
Вспомогательный модуль для отрисовки кривой BER vs SNR на matplotlib Axes.
"""

import numpy as np
from matplotlib.axes import Axes

DARK_BG    = "#1e1e2e"
AXES_BG    = "#181825"
TEXT_COLOR = "#cdd6f4"
GRID_COLOR = "#313244"
ACCENT2    = "#f38ba8"   # теоретическая кривая
ACCENT3    = "#a6e3a1"   # симулированная кривая
ACCENT4    = "#fab387"   # рабочая точка


def draw(ax: Axes,
         snr_range:   np.ndarray | None,
         ber_theory:  np.ndarray | None,
         ber_sim:     np.ndarray | None,
         snr_op:      float | None = None,
         ber_op:      float | None = None,
         title:       str = "BER vs SNR") -> None:
    """
    Отобразить кривые BER (теория и/или симуляция).

    Параметры
    ----------
    ax         : Оси Matplotlib (будут очищены).
    snr_range  : Массив значений SNR в дБ.
    ber_theory : Теоретический BER.
    ber_sim    : Симулированный BER.
    snr_op     : Текущая рабочая точка SNR (дБ).
    ber_op     : Текущая рабочая точка BER.
    title      : Заголовок графика.
    """
    ax.clear()
    ax.set_facecolor(AXES_BG)
    ax.tick_params(colors=TEXT_COLOR, labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor(GRID_COLOR)
    ax.grid(True, color=GRID_COLOR, linewidth=0.5, alpha=0.7, which="both")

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

    if snr_op is not None and ber_op is not None and np.isfinite(ber_op) and ber_op > 0:
        ax.scatter([snr_op], [ber_op],
                   color=ACCENT4, s=70, zorder=6,
                   label=f"Рабочая точка\n{snr_op:.1f} дБ / {ber_op:.1e}")

    ax.set_xlabel("Eb/N₀ (дБ)", color=TEXT_COLOR, fontsize=8)
    ax.set_ylabel("КБО", color=TEXT_COLOR, fontsize=8)
    ax.set_title(title, color=TEXT_COLOR, fontsize=10, pad=6)
    ax.legend(fontsize=7, facecolor=DARK_BG, labelcolor=TEXT_COLOR, framealpha=0.7)
