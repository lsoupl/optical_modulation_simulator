"""
plots/constellation.py
Вспомогательный модуль для отрисовки сигнального созвездия на matplotlib Axes.
"""

import numpy as np
from matplotlib.axes import Axes

DARK_BG    = "#1e1e2e"
AXES_BG    = "#181825"
TEXT_COLOR = "#cdd6f4"
GRID_COLOR = "#313244"
ACCENT     = "#89b4fa"
ACCENT2    = "#f38ba8"


def draw(ax: Axes,
         rx_symbols: np.ndarray,
         ideal_symbols: np.ndarray | None = None,
         title: str = "Сигнальное созвездие",
         max_points: int = 3000) -> None:
    """
    Отобразить принятые символы и идеальные точки созвездия на *ax*.

    Параметры
    ----------
    ax            : Оси Matplotlib.
    rx_symbols    : Массив принятых (зашумлённых) символов.
    ideal_symbols : Массив идеальных точек созвездия.
    title         : Заголовок графика.
    max_points    : Максимальное число отображаемых точек.
    """
    ax.clear()
    ax.set_facecolor(AXES_BG)
    ax.tick_params(colors=TEXT_COLOR, labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor(GRID_COLOR)
    ax.grid(True, color=GRID_COLOR, linewidth=0.5, alpha=0.7)

    pts = rx_symbols[:max_points]
    ax.scatter(pts.real, pts.imag,
               s=3, alpha=0.35, color=ACCENT,
               linewidths=0, label=f"Приём (n={len(pts)})")

    if ideal_symbols is not None:
        ax.scatter(ideal_symbols.real, ideal_symbols.imag,
                   s=20, color=ACCENT2, marker="+",
                   linewidths=1.8, zorder=5, label="Идеал")

    ax.set_xlabel("Синфазная составляющая (I)", color=TEXT_COLOR, fontsize=8)
    ax.set_ylabel("Квадратурная составляющая (Q)", color=TEXT_COLOR, fontsize=8)
    ax.set_aspect("equal")
    ax.set_title(title, color=TEXT_COLOR, fontsize=10, pad=6)
    ax.legend(fontsize=7, loc="upper right",
              facecolor=DARK_BG, labelcolor=TEXT_COLOR, framealpha=0.7)
