"""
plots/eye_diagram.py
Вспомогательный модуль для отрисовки глаз-диаграммы на matplotlib Axes.
"""

import numpy as np
from matplotlib.axes import Axes

DARK_BG    = "#1e1e2e"
AXES_BG    = "#181825"
TEXT_COLOR = "#cdd6f4"
GRID_COLOR = "#313244"
ACCENT     = "#89b4fa"
ACCENT2    = "#a6e3a1"


def draw(ax: Axes,
         eye_data: np.ndarray,
         sps: int,
         title: str = "Глаз-диаграмма",
         max_traces: int = 300,
         component: str = "real") -> None:
    """
    Наложить несколько трасс сигнала для формирования глаз-диаграммы.

    Параметры
    ----------
    ax         : Оси Matplotlib.
    eye_data   : Массив формы (n_трасс, 2*sps) из metrics.extract_eye_data().
    sps        : Отсчётов на символ.
    title      : Заголовок графика.
    max_traces : Максимальное число наложенных трасс.
    component  : 'real' (I-канал) или 'imag' (Q-канал).
    """
    ax.clear()
    ax.set_facecolor(AXES_BG)
    ax.tick_params(colors=TEXT_COLOR, labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor(GRID_COLOR)
    ax.grid(True, color=GRID_COLOR, linewidth=0.5, alpha=0.7)

    if eye_data is None or len(eye_data) == 0:
        ax.set_title(title, color=TEXT_COLOR, fontsize=10, pad=6)
        return

    n_traces = min(max_traces, len(eye_data))
    n_samp   = eye_data.shape[1]
    t        = np.linspace(0, 2, n_samp)

    data = eye_data[:n_traces].real if component == "real" else eye_data[:n_traces].imag

    for trace in data:
        ax.plot(t, trace, color=ACCENT, alpha=0.06, linewidth=0.7)

    mean_trace = data.mean(axis=0)
    ax.plot(t, mean_trace, color=ACCENT2, linewidth=1.2, alpha=0.9, label="Среднее")

    for x in [0, 1, 2]:
        ax.axvline(x, color=GRID_COLOR, linewidth=0.8, linestyle="--")

    ax.set_xlabel("Время (UI)", color=TEXT_COLOR, fontsize=8)
    ax.set_ylabel("Амплитуда", color=TEXT_COLOR, fontsize=8)
    ax.set_title(title, color=TEXT_COLOR, fontsize=10, pad=6)
    ax.legend(fontsize=7, facecolor=DARK_BG, labelcolor=TEXT_COLOR, framealpha=0.7)
