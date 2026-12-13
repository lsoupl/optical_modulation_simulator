from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QTabWidget, QStatusBar, QLabel, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from ui.control_panel import ControlPanel
from ui.plot_panel import PlotPanel
from core.simulation_worker import SimulationWorker
from utils.config import DEFAULT_PARAMS


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Симулятор модуляций — QAM / QPSK / DP-QPSK")
        self.setMinimumSize(1280, 800)
        self.resize(1400, 900)

        self._worker = None
        self._thread = None

        self._build_ui()
        self._connect_signals()

    # ------------------------------------------------------------------ #
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- Вкладки модуляций ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.TabPosition.North)
        self.tab_widget.setDocumentMode(True)

        for name in ["QAM", "QPSK", "DP-QPSK"]:
            tab_content = self._build_modulation_tab(name)
            self.tab_widget.addTab(tab_content, name)

        root_layout.addWidget(self.tab_widget)

        # --- Строка состояния ---
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self._lbl_ber   = QLabel("КБО: —")
        self._lbl_snr   = QLabel("ОСШ: —")
        self._lbl_evm   = QLabel("EVM: —")
        self._lbl_state = QLabel("Готово")

        for lbl in (self._lbl_ber, self._lbl_snr, self._lbl_evm):
            lbl.setFixedWidth(170)
            self.status_bar.addPermanentWidget(lbl)
        self.status_bar.addWidget(self._lbl_state)

    def _build_modulation_tab(self, mod_name: str) -> QWidget:
        """Строит левую панель параметров + правую панель графиков."""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)

        control = ControlPanel(mod_name, parent=self)
        control.setFixedWidth(290)
        layout.addWidget(control)

        plots = PlotPanel(mod_name, parent=self)
        plots.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(plots)

        if not hasattr(self, "_panels"):
            self._panels = {}
        self._panels[mod_name] = {"control": control, "plots": plots}

        return container

    # ------------------------------------------------------------------ #
    def _connect_signals(self):
        for mod_name, p in self._panels.items():
            p["control"].simulate_requested.connect(
                lambda params, m=mod_name: self._run_simulation(m, params)
            )
        self.tab_widget.currentChanged.connect(self._on_tab_changed)

    # ------------------------------------------------------------------ #
    def _run_simulation(self, mod_name: str, params: dict):
        if self._thread and self._thread.isRunning():
            self._thread.quit()
            self._thread.wait()

        self._lbl_state.setText(f"Симуляция {mod_name}…")
        self._lbl_ber.setText("КБО: вычисление…")

        self._thread = QThread()
        self._worker = SimulationWorker(mod_name, params)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_simulation_done)
        self._worker.error.connect(self._on_simulation_error)
        self._worker.finished.connect(self._thread.quit)

        self._thread.start()

    def _on_simulation_done(self, results: dict):
        mod_name = results["mod_name"]
        panel = self._panels.get(mod_name)
        if panel:
            panel["plots"].update_plots(results)

        ber = results.get("ber", float("nan"))
        snr = results.get("snr_measured", float("nan"))
        evm = results.get("evm", float("nan"))

        self._lbl_ber.setText(f"КБО: {ber:.3e}")
        self._lbl_snr.setText(f"ОСШ: {snr:.2f} дБ")
        self._lbl_evm.setText(f"EVM: {evm:.2f} %")
        self._lbl_state.setText("Готово")

    def _on_simulation_error(self, msg: str):
        self._lbl_state.setText(f"Ошибка: {msg}")

    def _on_tab_changed(self, idx: int):
        mod_name = self.tab_widget.tabText(idx)
        self._lbl_state.setText(f"Модуляция: {mod_name}")
