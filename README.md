# Modulation Simulator

Десктоп-приложение на Python/PyQt6 для симуляции QAM, QPSK и DP-QPSK модуляций.

## Установка

```bash
pip install -r requirements.txt
```

## Запуск

```bash
python main.py
```

## Структура проекта

```
optical_modulation_simulator/
├── main.py                          # Точка входа
│
├── ui/
│   ├── main_window.py               # Главное окно, вкладки, статусбар
│   ├── control_panel.py             # Панель параметров (слайдеры + spinbox)
│   └── plot_panel.py                # 2×2 сетка matplotlib-графиков
│
├── core/
│   ├── simulation_worker.py         # QThread-воркер, полный пайплайн симуляции
│   ├── channel.py                   # AWGN, фазовый шум, RRC-фильтр
│   ├── metrics.py                   # BER, SNR, EVM, PSD, глаз-диаграмма
│   └── modulations/
│       ├── qam.py                   # M-QAM (4/16/64/256) с Gray-кодированием
│       ├── qpsk.py                  # QPSK с Gray-кодированием
│       └── dp_qpsk.py               # DP-QPSK (PMD, CD, crosstalk)
│
├── utils/
│   ├── config.py                    # Все параметры с метаданными (min/max/default)
│   └── style.qss                    # Тёмная тема (Catppuccin Mocha)
│
└── requirements.txt
```

## Графики для каждой модуляции

| График | Описание |
|--------|----------|
| **Сигнальное созвездие** | Принятые символы vs идеальные точки |
| **Глаз-диаграмма** | Оверлей трасс сигнала (2 периода символа) |
| **BER vs SNR** | Теоретическая + симулированная кривая + текущая точка |
| **PSD** | Энергетический спектр принятого сигнала |

## Управляемые параметры

### Общие
- SNR (Eb/N0): 0–40 dB
- Количество символов: 512–65536
- Samples per symbol: 2–32
- Roll-off factor: 0.05–1.0
- Фазовый шум (linewidth): 0–1000 kHz

### QAM
- Порядок M: 4 / 16 / 64 / 256
- IQ amplitude imbalance: 0–3 dB
- IQ phase skew: 0–20°

### QPSK
- Frequency offset: 0–500 MHz

### DP-QPSK
- Chromatic dispersion: 0–2000 ps/nm
- PMD (DGD): 0–100 ps
- Polarization crosstalk: −60–0 dB

## Архитектурные решения

- **QThread** — симуляция не блокирует GUI
- **blockSignals()** — двусторонняя синхронизация слайдер ↔ spinbox без петель
- **Matplotlib + QtAgg backend** — нативная интеграция в PyQt6
- **RRC фильтрация** — реалистичная форма импульса
- **Wiener phase noise** — накопительный случайный фазовый сдвиг
