"""
ControlPanel — левая панель параметров.
Каждый параметр содержит:
  • QSlider  (целочисленное отображение диапазона)
  • QDoubleSpinBox (реальное значение float)
Оба виджета синхронизированы через blockSignals().
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QSlider, QDoubleSpinBox, QComboBox,
    QPushButton, QGroupBox, QSizePolicy, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from utils.config import PARAM_DEFS


class ParamRow(QWidget):
    """Одна строка: название | слайдер | числовое поле"""
    value_changed = pyqtSignal(str, float)   # (ключ_параметра, новое_значение)

    def __init__(self, key: str, meta: dict, parent=None):
        super().__init__(parent)
        self.key       = key
        self.meta      = meta
        self._blocking = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(2)

        # Строка с названием и единицами измерения
        label_row = QHBoxLayout()
        self.lbl = QLabel(meta["label"])
        self.lbl.setToolTip(meta.get("tooltip", ""))
        self.unit_lbl = QLabel(meta.get("unit", ""))
        self.unit_lbl.setStyleSheet("color: #888; font-size: 10px;")
        label_row.addWidget(self.lbl)
        label_row.addStretch()
        label_row.addWidget(self.unit_lbl)
        layout.addLayout(label_row)

        # Строка со слайдером и числовым полем
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(meta["steps"])
        self.slider.setValue(self._val_to_slider(meta["default"]))

        self.spinbox = QDoubleSpinBox()
        self.spinbox.setMinimum(meta["min"])
        self.spinbox.setMaximum(meta["max"])
        self.spinbox.setSingleStep(meta.get("step", 0.1))
        self.spinbox.setDecimals(meta.get("decimals", 2))
        self.spinbox.setValue(meta["default"])
        self.spinbox.setFixedWidth(82)

        ctrl_row.addWidget(self.slider, stretch=1)
        ctrl_row.addWidget(self.spinbox)
        layout.addLayout(ctrl_row)

        self.slider.valueChanged.connect(self._slider_changed)
        self.spinbox.valueChanged.connect(self._spinbox_changed)

    # ------------------------------------------------------------------ #
    def _val_to_slider(self, val: float) -> int:
        mn, mx, steps = self.meta["min"], self.meta["max"], self.meta["steps"]
        return int((val - mn) / (mx - mn) * steps)

    def _slider_to_val(self, s: int) -> float:
        mn, mx, steps = self.meta["min"], self.meta["max"], self.meta["steps"]
        return mn + s / steps * (mx - mn)

    def _slider_changed(self, s: int):
        if self._blocking:
            return
        val = self._slider_to_val(s)
        self._blocking = True
        self.spinbox.setValue(val)
        self._blocking = False
        self.value_changed.emit(self.key, val)

    def _spinbox_changed(self, val: float):
        if self._blocking:
            return
        self._blocking = True
        self.slider.setValue(self._val_to_slider(val))
        self._blocking = False
        self.value_changed.emit(self.key, val)

    def get_value(self) -> float:
        return self.spinbox.value()

    def set_value(self, val: float):
        self._blocking = True
        self.spinbox.setValue(val)
        self.slider.setValue(self._val_to_slider(val))
        self._blocking = False


# ===================================================================== #

class ControlPanel(QWidget):
    simulate_requested = pyqtSignal(dict)

    def __init__(self, mod_name: str, parent=None):
        super().__init__(parent)
        self.mod_name = mod_name
        self._rows: dict[str, ParamRow] = {}
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(8)

        # Заголовок
        title = QLabel(f"Параметры — {self.mod_name}")
        title.setStyleSheet("font-weight: bold; font-size: 13px;")
        outer.addWidget(title)

        # Прокручиваемая область с параметрами
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 4, 0)
        content_layout.setSpacing(4)

        # Общие параметры
        content_layout.addWidget(
            self._make_group("Общие параметры", PARAM_DEFS["common"])
        )

        # Параметры конкретной модуляции
        mod_key = self.mod_name.lower().replace("-", "_")
        if mod_key in PARAM_DEFS:
            content_layout.addWidget(
                self._make_group(f"Параметры {self.mod_name}", PARAM_DEFS[mod_key])
            )

        # Порядок QAM (только для QAM)
        if self.mod_name == "QAM":
            content_layout.addWidget(self._make_qam_order_group())

        content_layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, stretch=1)

        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        outer.addWidget(line)

        # Кнопки «Сбросить» и «Запустить»
        btn_row = QHBoxLayout()
        self.btn_reset    = QPushButton("Сбросить")
        self.btn_simulate = QPushButton("▶ Запустить")
        self.btn_simulate.setObjectName("btn_simulate")
        btn_row.addWidget(self.btn_reset)
        btn_row.addWidget(self.btn_simulate)
        outer.addLayout(btn_row)

        self.btn_simulate.clicked.connect(self._emit_simulate)
        self.btn_reset.clicked.connect(self._reset_params)

    def _make_group(self, title: str, param_defs: dict) -> QGroupBox:
        group  = QGroupBox(title)
        layout = QVBoxLayout(group)
        layout.setSpacing(2)
        layout.setContentsMargins(4, 8, 4, 4)
        for key, meta in param_defs.items():
            row = ParamRow(key, meta, parent=self)
            layout.addWidget(row)
            self._rows[key] = row
        return group

    def _make_qam_order_group(self) -> QGroupBox:
        group  = QGroupBox("Порядок модуляции")
        layout = QHBoxLayout(group)
        lbl    = QLabel("M-QAM:")
        self.qam_order_combo = QComboBox()
        self.qam_order_combo.addItems(["4", "16", "64", "256"])
        self.qam_order_combo.setCurrentText("16")
        layout.addWidget(lbl)
        layout.addWidget(self.qam_order_combo)
        return group

    # ------------------------------------------------------------------ #
    def get_params(self) -> dict:
        params = {key: row.get_value() for key, row in self._rows.items()}
        params["mod_name"] = self.mod_name
        if self.mod_name == "QAM":
            params["qam_order"] = int(self.qam_order_combo.currentText())
        return params

    def _emit_simulate(self):
        self.simulate_requested.emit(self.get_params())

    def _reset_params(self):
        all_defs = {}
        all_defs.update(PARAM_DEFS.get("common", {}))
        mod_key = self.mod_name.lower().replace("-", "_")
        all_defs.update(PARAM_DEFS.get(mod_key, {}))
        for key, meta in all_defs.items():
            if key in self._rows:
                self._rows[key].set_value(meta["default"])
