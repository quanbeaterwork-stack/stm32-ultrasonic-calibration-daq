# STM32F103 Ultrasonic Measurement & Two-Point Calibration DAQ

Embedded industrial instrumentation system built on **STM32F103C8T6** (ARM Cortex-M3, 72 MHz) and **HC-SR04** ultrasonic sensor with non-volatile EEPROM calibration, hardware 7-segment display, and a **Python (Kivy)** real-time monitoring app.

## Hardware & Firmware Features
- **High-Resolution Timing:** `TIM2` Input Capture at `1 MHz` (`1 µs` tick resolution) using rising/falling edge hardware interrupts (non-blocking FSM architecture).
- **Hardware Protection:** `5V-to-3.3V` resistor divider (`1 kΩ / 2 kΩ`) level shifting on the `Echo` pin.
- **Peripherals:** `SPI` driver for **MAX7219** 8-digit 7-segment display; `I2C` driver for **AT24C256** EEPROM (`512 pages × 64 bytes`) for paged time-series logging and calibration persistence.
- **Two-Point Zero/Span Calibration:** 100-sample average filtering at `5 cm` (Zero) and `100 cm` (Span) with interlock flags to compensate for acoustic velocity drift across temperatures.
- **PC Monitoring:** STX/ETX framed communication over USB CDC / Wi-Fi TCP to a **Python Kivy** real-time graphing and threshold alert GUI.
