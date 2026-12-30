# Cecotec & Youngdo Humidifier for Home Assistant

Unofficial custom integration for controlling compatible Cecotec and Youngdo aroma humidifiers over **Bluetooth Low Energy (BLE)**.

> **Status:** Under active development. Tested with a **Cecotec PureAroma 550**, advertised as `Aroma`. Other models and firmware versions are not guaranteed to work.

## Features

- Humidifier power on/off and three fan presets.
- Continuous/intermittent operation and timer selection.
- Light power, RGB colors, brightness, fixed-color presets and color-changing effect.
- Bluetooth availability and connection status, remaining timer information.
- Rhythm/music-reactive mode is device-dependent and has not been validated on every model.

This integration does **not** currently offer humidity setpoint control.

## Requirements

- Home Assistant with the **Bluetooth** integration enabled.
- A working, connectable Bluetooth adapter or Bluetooth proxy with access to the humidifier.
- A compatible device advertising one of the supported Bluetooth names.

## Installation via HACS / Home Assistant Community Store

1. Open HACS (or the integrations Marketplace, where supported).
2. Add `https://github.com/diegogarciadev/cecotec_humidifier` as a **custom integration repository** if it is not yet listed.
3. Install **Cecotec & Youngdo Humidifier** and restart Home Assistant.
4. Power the humidifier and ensure Home Assistant can discover its BLE advertisements.
5. Open **Settings → Devices & services**, find the discovered device and confirm its setup.

The current configuration flow is **Bluetooth-discovery only**. Manual entry of a MAC address is not yet supported. A device that is already configured is not added twice.

## Manual installation

Copy `custom_components/cecotec_humidifier/` from this repository into your Home Assistant configuration directory as `config/custom_components/cecotec_humidifier/`. Restart Home Assistant, then confirm the discovered device in **Settings → Devices & services**.

## Bluetooth behavior and limitations

- The integration can load while the humidifier is unreachable; entities may remain unavailable until a BLE connection is established.
- Availability (Bluetooth discovery) and connection are separate states.
- A device known from Home Assistant's Bluetooth history is not necessarily reachable at that instant.
- The timer's `off` option currently powers off the humidifier; it is **not** a verified timer-only cancellation command.
- Custom RGB and fixed presets may not be distinguishable from BLE state alone after a restart.
- Only one active BLE connection may be possible: close the official app if it is holding the connection.

## Development and tests

Run the isolated regression tests from the repository root:

```bash
python3 -m unittest discover -s tests -v
```

Tests use simulated BLE clients and extracted coordinator methods; they do not replace real-device validation. A known cancellation cleanup scenario remains marked as an expected failure.

## Support

Report issues at [GitHub Issues](https://github.com/diegogarciadev/cecotec_humidifier/issues), including Home Assistant version, device model, relevant logs and reproduction steps. Redact private addresses and tokens before posting.

## Disclaimer

This project is not affiliated with, endorsed by, or officially connected to Cecotec or Youngdo. All trademarks belong to their respective owners.

### Asset attribution

Visual in this file was generated with Microsoft Copilot.
