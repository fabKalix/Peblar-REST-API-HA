# Peblar (Local REST API) for Home Assistant

A Home Assistant custom integration for [Peblar](https://peblar.com) EV chargers. It talks to the charger
directly over your local network using the
[Peblar local REST API](https://developer.peblar.com/local-rest-api/openapi.yaml) (firmware 1.6 or newer).
No cloud account is needed.

The integration domain is `peblar_local`, so it does not clash with Home Assistant's built-in `peblar` integration.

## Requirements

- Home Assistant 2024.12 or newer
- A Peblar charger on firmware 1.6 or newer, reachable from Home Assistant over the local network

## Charger setup

1. Open the charger's web interface and go to the **advanced settings** page.
2. Enable the **local REST API**.
3. Copy the **API token** (64 characters).
4. Set the access mode to **ReadWrite** if you want to control charging from Home Assistant.
   In **ReadOnly** mode all sensors work, but the control entities (current, charging switch,
   single-phase switch) show as unavailable.

## Installation

### Manual
Copy the `custom_components/peblar_local` folder into the `custom_components` folder of your Home Assistant
configuration directory, then restart Home Assistant.

### HACS
Add this repository to HACS as a *custom repository* (category: Integration), install it, and restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration** and choose **Peblar (Local REST API)**.
2. Enter the charger's IP address (or hostname) and the API token.

If the token changes later, Home Assistant asks you to re-authenticate.

### Options

After setup, use **Configure** on the integration to set the **maximum charge current**:

| Charger model | Value |
| --- | --- |
| 11 kW | 16 A (default) |
| 22 kW | 32 A |

This sets the upper end of the *Charge current* slider and the current the *Charging enabled* switch uses
when there is no earlier limit to return to. The lower end is fixed at 6 A, the minimum allowed by the charging standard.

## Entities

### Sensors

| Entity | Notes |
| --- | --- |
| Current / Voltage / Power, phase 1–3 | Phases 2 and 3 are skipped on single-phase chargers |
| Power | Total active power |
| Lifetime energy | kWh, for the Energy dashboard |
| Session energy | kWh of the last or current session |
| Control pilot state | Raw state reported by the charger (for example `State C`) |
| Charge current limit | Limit set through this API |
| Actual charge current limit | Lowest limit from all sources, as sent to the vehicle |
| Charge current limit source | What is currently limiting the current (cable, load balancing, temperature, …) |
| WLAN / Cellular signal strength | Diagnostic, only if the charger reports a value |
| Uptime | Diagnostic, disabled by default |
| Active errors / Active warnings | Diagnostic counts, with the codes as the `codes` attribute |

### Binary sensors

- **Vehicle connected** – control pilot state B, C or D
- **Charging** – control pilot state C or D
- **Socket lock** – only for chargers with a socket lock

### Controls (need ReadWrite mode)

- **Charge current** (number) – 6 A up to the configured maximum
- **Charging enabled** (switch) – off sets the limit to 0 A (pause); on restores the previous limit
- **Force single phase** (switch) – only on three-phase chargers that support it

### Service: `peblar_local.authorize_charge_session`

(De)authorize a charge session using an RFID token from the charger's local list. Provide either `token` or `name`
(the token's alias), plus the `config_entry_id` of the charger.

```yaml
service: peblar_local.authorize_charge_session
data:
  config_entry_id: 0123456789abcdef
  name: "My RFID card"
```

The charger answers `202` and processes the request asynchronously; watch the *Charging* and *Vehicle connected*
entities for the result. Not allowed when the charger is in managed mode.

## Behaviour and limits

- **Polling:** every 10 seconds, using 4 requests per poll. The charger allows 5 requests per second shared by all
  clients, so avoid running other tools against the same charger at a high rate. HTTP 429 responses are retried with
  a short backoff.
- **Pausing:** to protect the relays in the charger and your car, pausing should not happen more than 3 times
  per 10 minutes. Avoid automations that toggle *Charging enabled* more often than that.
- **Values below 6 A** are not supported by the charging standard and also pause charging.
- **Access mode changes:** the control entities follow the charger's access mode and become (un)available on the
  next poll.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| "Cannot connect" during setup | Local REST API not enabled, wrong IP address, or the charger is not reachable from Home Assistant |
| "Invalid API token" | Token copied incorrectly or regenerated on the charger |
| Control entities unavailable | API is in ReadOnly mode; switch it to ReadWrite in the charger's advanced settings |
| Entities flicker to unavailable | Rate limit exceeded by other clients, or poor WLAN signal (check the signal strength sensor) |

Enable debug logging with:

```yaml
logger:
  logs:
    custom_components.peblar_local: debug
```

## Development status

Verified so far:

- All modules import against Home Assistant 2026.2.
- The API client was exercised against a local mock server written from the OpenAPI spec: reads, `PATCH`,
  429 retry, and authentication and connection errors.
- Sensor value conversions (mA → A, Wh → kWh, null handling) and control pilot parsing.

Not yet verified: the setup screens and entity platforms inside a running Home Assistant, and behaviour on real
hardware. The exact text of the control pilot state follows the spec's description (`State A` … `State F`), so
report any difference you see on your charger.
