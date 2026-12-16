# BFT Mitto 2 + HCS101 RF Remote (ESPHome)

An ESPHome firmware for an ESP32-C3 SuperMini with a CC1101 433.92 MHz transceiver. It works as a remote for two openers:

- **Main gate:** BFT Mitto 2 (KeeLoq rolling code). The ESP pairs with the receiver as its own virtual remote, so it never desyncs your physical remotes.
- **Garage door:** Microchip HCS101 (plaintext rolling counter). It uses a serial cloned from the existing remote.

Both appear in Home Assistant as buttons, and the garage also appears as a cover backed by a door sensor. You can also trigger the gate offline with a physical button, for example when the board runs from a power bank in the car.

> Use this only with gates and doors you own or are authorised to operate.

## Setup

1. Copy the secrets template and fill it in:

   ```sh
   cp esphome/secrets.yaml.example esphome/secrets.yaml
   ```

   `esphome/secrets.yaml` is gitignored. It holds Wi-Fi credentials, the API key, the OTA password, the static IP, the KeeLoq manufacturer key, and the remote serials/seed. The firmware reads these through `!secret`, and the Python tools read the same file.

   If you use the ESPHome dashboard, put these keys in the dashboard's `secrets.yaml` instead (it sits next to your device configs).

2. Flash:

   ```sh
   esphome run esphome/bft-mitto-remote.yaml
   ```

   You need a recent ESPHome release that includes the `cc1101` component and KeeLoq support in `remote_transmitter`.

3. **Pair the gate.** Put the BFT receiver into remote learning mode (see your control board's manual), then press `BFT Pair Trigger` in Home Assistant, or hold the physical button for 1.5 s. Afterwards, `Main Gate Trigger` should open the gate.

## Hardware

| Part | Notes |
|---|---|
| ESP32-C3 SuperMini | `esp32-c3-devkitm-1`, ESP-IDF framework |
| CC1101M-LA module | 433.92 MHz, ASK/OOK |
| Reed switch (optional) | Garage open/closed sensor |

### Wiring

| ESP32-C3 | Connects to |
|---|---|
| GPIO4 | CC1101 SCK |
| GPIO6 | CC1101 MOSI |
| GPIO5 | CC1101 MISO |
| GPIO7 | CC1101 CSN |
| GPIO3 | CC1101 GDO0 (TX data) |
| GPIO8 | Onboard blue LED (active-low, lights during TX) |
| GPIO9 | Onboard BOOT button / jumper to GND (offline gate trigger) |
| GPIO10 | Garage door reed switch to GND (internal pull-up) |

Wi-Fi TX power is capped at 9 dB. With Wi-Fi and the CC1101 transmitting at the same time, the 3.3 V rail on the SuperMini droops.

**Physical button (GPIO9)**

- Tap (< 1 s): gate press
- Hold 1.5 s: pairing seed burst (the LED stays on while it transmits)

**Rolling counters** for both openers are stored in NVS flash and synced to flash *before* every transmission. A power cut can't make the board reuse a counter value.

## How it works

### BFT KeeLoq (main gate)

Each press:

1. Derives the device key with BFT Secure Learning: `key = decrypt(serial, mfg_key) << 32 | decrypt(seed, mfg_key)`
2. Increments the 16-bit counter and writes it to flash
3. Builds the 32-bit plaintext: `[31:28] button | [25:16] discriminator (serial & 0x3FF) | [15:0] counter`
4. Encrypts it with 528-round KeeLoq and sends the 66-bit frame 30 times with a 16 ms gap

The pairing burst sends the plaintext seed with command `0x0F`.

### HCS101

The HCS101 doesn't encrypt anything. The 32-bit "hopping" word is `counter << 16 | 0x2000`, sent in the same 66-bit PWM frame as KeeLoq, 10 times.

The motor shares its serial with your physical remote, so the receiver may reject presses from one after the other has been used a lot. If that happens, use the cloned remote a couple of times or adjust the counter.

### Press duration

One repeat is about 109 ms. Duration ≈ `repeats × 109 − 16` ms. If a Home Assistant script fires several RF triggers in a row, add about 500 ms on top of that between them (≈ 3.8 s after a gate press, ≈ 1.6 s after a garage press).

## Python tools

Plain Python 3, no dependencies. Both read their inputs from `esphome/secrets.yaml`.

| Script | Purpose |
|---|---|
| `keeloq.py` | Derives the device key for an original remote from `orig_remote_serial` / `orig_remote_seed`, decrypts the hop codes in `orig_remote_captures`, and checks the button code, discriminator, counter progression, and encrypt round-trip. |
| `recalibrate.py` | Decrypts one captured hop code (`recal_capture`) with `recal_device_key` and prints the current counter, so you can resync after a flash erase. |

```sh
python tools/keeloq.py
python tools/recalibrate.py
```

## Project layout

```
.
├── esphome/
│   ├── bft-mitto-remote.yaml   ESPHome device config
│   ├── secrets.yaml.example    Template; copy to secrets.yaml and fill in
│   └── secrets.yaml            Your secrets (gitignored)
├── tools/
│   ├── keeloq.py               Capture verification / key derivation
│   ├── recalibrate.py          Counter recovery from a captured code
│   └── secrets_loader.py       Tiny secrets.yaml reader for the tools
├── .gitignore
└── README.md
```

`secrets.yaml` lives in `esphome/` because ESPHome looks for it next to the device config.

## Configuration notes

- `bft_init_counter3` and `garage_init_counter` only apply when NVS is empty. After that the board uses the values stored in flash.
- Don't rename the `bft_counter_v3` / `garage_counter_v1` globals. ESPHome keys stored preferences by ID, so a rename resets the counter.
- `reboot_timeout: 0s` on both `api` and `wifi` keeps the board from rebooting in a loop when it runs offline from a power bank.
