# Raspberry Pi Pico 2 W Hardware Constraints

This project targets the Raspberry Pi Pico 2 W running MicroPython. The board
is a microcontroller rather than a Linux single-board computer: it has no
separate disk, eMMC, or microSD storage, and its firmware and user filesystem
share the on-board QSPI flash.

## Hardware summary

| Component | Specification |
| --- | --- |
| Microcontroller | Raspberry Pi RP2350A |
| CPU | Either two Arm Cortex-M33 cores or two Hazard3 RISC-V cores, selected at boot |
| Maximum rated clock | 150 MHz |
| Arm features | Armv8-M, single-precision FPU, DSP extensions, and TrustZone |
| RISC-V features | Hazard3 RV32IMAC+ |
| SRAM | 520 KiB (532,480 bytes) in ten banks |
| Flash | 4 MiB (4,194,304 bytes) external QSPI flash with execute-in-place support |
| Wireless | Infineon CYW43439: single-band 2.4 GHz 802.11n Wi-Fi, WPA3, and Bluetooth 5.2 |
| GPIO | 26 exposed multifunction GPIO at 3.3 V logic levels |
| Analogue input | Three external 12-bit ADC inputs at up to 500 ksps, plus an internal temperature sensor |
| Serial interfaces | Two UART, two SPI, and two I2C controllers |
| Other peripherals | 16 PWM channels, 16 DMA channels, three PIO blocks with 12 state machines, and HSTX |
| USB | USB 1.1 host/device through Micro-USB B |
| Power | 5 V through USB or 1.8-5.5 V through VSYS |
| Board size | 51 mm x 21 mm x 1 mm, with 40 castellated/DIP-style edge pins |
| Recommended temperature | -20 degrees C to +70 degrees C, including self-heating |

The RP2350 contains both CPU architectures, but it runs only one two-core pair
at a time; it is not a four-core processor. MicroPython publishes separate Arm
and RISC-V firmware images for the board.

## MicroPython memory and storage

The headline capacities are not the resources available to Python code:

- The 520 KiB SRAM also holds the MicroPython runtime, stacks, static data, and
  networking buffers. The remaining Python garbage-collected heap varies with
  the firmware and enabled Wi-Fi or Bluetooth features.
- In the standard MicroPython 1.28 Pico 2 W build, 1.5 MiB of flash is reserved
  for firmware/code and 2.5 MiB (2,621,440 bytes) is assigned to the writable
  filesystem block device.
- Filesystem metadata consumes part of that 2.5 MiB, so actual file capacity is
  slightly lower. Custom or future firmware may use a different partition.
- The BOOTSEL USB mass-storage volume is a UF2 programming interface, not the
  MicroPython user filesystem.

Measure the resources of the actual firmware and board instead of assuming the
raw capacities:

```python
import gc
import machine
import os

gc.collect()

print("CPU frequency:", machine.freq(), "Hz")
print("Python heap free:", gc.mem_free(), "bytes")
print("Python heap used:", gc.mem_alloc(), "bytes")

filesystem = os.statvfs("/")
print("Filesystem total:", filesystem[1] * filesystem[2], "bytes")
print("Filesystem available:", filesystem[1] * filesystem[4], "bytes")
```

## Documentation discrepancies

The current Pico 2 W board datasheet contains stale text later in the document
that mentions a 2 MB W25Q16 flash device. Its specification summary, current
Raspberry Pi documentation, product brief, Pico SDK board definition, and
official schematic identify a 32-Mbit W25Q32 device. Use **4 MiB** as the board
flash capacity.

The generic Pico 2 series product brief lists an operating range up to +85
degrees C. The more specific Pico 2 W datasheet recommends a maximum ambient
temperature of +70 degrees C including self-heating; use that board-specific
limit for designs based on Pico 2 W.

## Project implications

- Prefer lazy and streaming algorithms and avoid loading complete datasets
  when an iterator or bounded buffer is sufficient.
- Avoid unnecessary temporary objects and large import-time allocations.
- Do not treat all SRAM as Python heap or all flash as writable file storage.
- Do not assume Linux facilities, removable storage, 5 GHz Wi-Fi, or desktop
  CPython modules.
- Verify memory-sensitive behavior on the target board with the production
  firmware and the wireless features that the application enables.

## Primary sources

- [Raspberry Pi Pico 2 W datasheet](https://datasheets.raspberrypi.com/picow/pico-2-w-datasheet.pdf)
- [Raspberry Pi Pico 2 product brief](https://datasheets.raspberrypi.com/pico/pico-2-product-brief.pdf)
- [RP2350 datasheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf)
- [Raspberry Pi Pico 2 W schematic](https://pip.raspberrypi.com/documents/RP-008306-DS)
- [Raspberry Pi Pico-series documentation](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html)
- [MicroPython Pico 2 W firmware downloads](https://micropython.org/download/RPI_PICO2_W/)
- [MicroPython 1.28 Pico 2 W board configuration](https://github.com/micropython/micropython/blob/v1.28.0/ports/rp2/boards/RPI_PICO2_W/mpconfigboard.h)
- [MicroPython `os.statvfs()` documentation](https://docs.micropython.org/en/v1.28.0/library/os.html#os.statvfs)
