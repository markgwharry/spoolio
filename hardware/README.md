# Spoolio hardware

This directory has two maintained reference Arduino sketches.

The server contract is independent of these boards. Start with
[`docs/HARDWARE_PROTOCOL.md`](../docs/HARDWARE_PROTOCOL.md) when building a new
scale or integration; `generic_client.py` is a dependency-free Python
simulator for heartbeat, identifier lookup, events, and weight updates.

| Target | Maintained sketch | Role |
| --- | --- | --- |
| WeMos D1 Mini / ESP8266 | `SpoolioESP8266/SpoolioESP8266.ino` | NFC and HX711 scale client, with optional OLED and LEDs |
| ESP32 Cheap Yellow Display | `SpoolioCYDDisplay/SpoolioCYDDisplay.ino` | Touchscreen status display client |

## ESP8266 provisioning

1. In Spoolio's Hardware page, register a device and copy the plaintext API
   key when it is shown. Spoolio stores only its digest and cannot show it again.
2. Flash `SpoolioESP8266`. Open the USB serial monitor at 115200 baud.
3. Enter `api_key <key>` and `device_id <device-id>`. Enter `config` to verify
   that both are set; the key is only shown as a short prefix.
4. Join the `Spoolio-Setup` access point and open `http://192.168.4.1`, or enter
   `wifi_ap` over serial, to choose the device's Wi-Fi network. The same page
   has a **Server host** field.
5. Use `status`, `i2cscan`, `tare`, and `weight` for the first bench checks.

### Server host

The scale calls the server named in its setup, always over HTTPS. A new scale
defaults to `filamentarium.app`. For a self-hosted server, fill in **Server
host** on the Wi-Fi setup page or enter `api_host <host>` (or
`api_host <host:port>`) over serial; `config` shows the current value. The host
is stored in EEPROM next to the API key, and the key must be one issued by that
server. The server's certificate must chain to ISRG Root X1 (Let's Encrypt);
plain `http://` hosts are refused.

Upgrading a scale that was set up with earlier firmware changes nothing: it
already holds an API key and no stored host, so it keeps calling
`www.spoolio.co.uk` until you set another host. The rules live in
`SpoolioESP8266/ServerHost.h`, which has no Arduino dependencies;
`tests/test_server_host_firmware.py` compiles it on a desktop.

For timestamped serial output, install `pyserial` and run
`python hardware/serial_monitor.py <port>` from the repository root.

The canonical sketch supports these compile-time options near its configuration
section:

- `HEADLESS_DISPLAY=1` skips the OLED.
- `MIRROR_DISPLAY_TO_SERIAL=1` mirrors display messages to USB serial.
- `USE_SH1106=1` selects SH1106; set it to `0` for SSD1306.
- `DISABLE_NFC=1` permits scale/display development without the PN532.

## Bambu Lab tags

`SpoolioESP8266` decodes Bambu Lab spool tags (MIFARE Classic 1K) with the
PN532 it already uses. It derives each sector key from the tag UID
(HKDF-SHA256, as documented by the Bambu Research Group's RFID-Tag-Guide),
reads sectors 0-3, and then:

- identifies the spool by its **tray UUID**, which both tags on a spool share,
  and sends the chip UID as `fallback_tag_id`;
- shows the decoded filament (e.g. "Bambu PLA Basic") even before the spool is
  registered;
- attaches material, colour, filament weight and temperatures to the upload, so
  an unknown spool appears on the Hardware page ready to create in one step.

Other tags are handled exactly as before. Set `ENABLE_BAMBU_TAGS=0` to turn
decoding off, and use the `bambu` serial command to print the last decoded tag
while bench testing. The decoder lives in `BambuTag.h`/`BambuTag.cpp`, with no
Arduino dependencies; `tests/test_bambu_tag_firmware.py` compiles it on a
desktop and checks the key derivation against an independent HKDF.

## ESP32-CYD provisioning

`SpoolioCYDDisplay` is currently a reference display client, not a zero-touch
installer. Before compiling, replace `YOUR_WIFI_SSID`, `YOUR_WIFI_PASSWORD`,
and `YOUR_DEVICE_API_KEY` in the sketch. Change `API_HOST` if you are using a
self-hosted service. Leave `USE_BSSID_LOCK` disabled unless you deliberately
provide the access point BSSID for a controlled deployment.

## Build verification

The consolidated sketches were compiled with Arduino CLI using ESP8266 core
3.1.2, ESP32 core 3.3.5, and WiFiManager 2.0.17. Typical commands are:

```bash
arduino-cli compile --fqbn esp8266:esp8266:d1_mini hardware/SpoolioESP8266
arduino-cli compile --fqbn esp32:esp32:esp32 hardware/SpoolioCYDDisplay
```

CI compiles `SpoolioESP8266` for the D1 Mini on every pull request, with and
without `ENABLE_BAMBU_TAGS`, using the library versions pinned in
`.github/workflows/ci.yml`. The PN532 driver is the Seeed Studio library
(<https://github.com/Seeed-Studio/PN532>), which
is not in the Arduino library index.

Install the libraries included by each sketch before compiling. The ESP8266
build uses WiFiManager, ArduinoJson, HX711, Adafruit display/NeoPixel, and PN532
libraries. The CYD build uses ArduinoJson, LovyanGFX, and XPT2046_Touchscreen.

A successful compile does not prove pin mapping, boot behavior, NFC reads, load
cell calibration, touchscreen calibration, Wi-Fi reliability, or an end-to-end
TLS session. Flash and bench-test those items on the exact hardware revision.

## TLS trust

Maintained sketches validate the server using the ISRG Root X1 CA stored in
their local `SpoolioTlsTrust.h`. `ALLOW_INSECURE_TLS` defaults to `0`. Never turn
it on in a device carrying a real API key; it exists only for isolated local
diagnostics.

When the service certificate chain changes:

1. Inspect the live chain (for example with `openssl s_client`) and identify the
   issuing trust anchor.
2. Download the PEM only from the certificate authority's official site.
3. Replace the CA in both maintained `SpoolioTlsTrust.h` files.
4. Compile both sketches, then flash-test a real HTTPS heartbeat before release.

## Firmware updates

Neither maintained sketch implements OTA. Firmware is flashed over USB. The
server's release/download endpoints are disabled by default with
`FIRMWARE_OTA_ENABLED=false`; enabling them is only appropriate when developing
and validating a compatible client.

The sketches are starting points for community hardware, not a claim of compatibility
with every board or scale. Contributions should document exact pins, dependencies,
compile results, and separate physical bench validation.
