# 1KOMMA5° (legacy gridX platform) in Home Assistant

> **Continuation of [derlangemarkus/1komma5grad_ha](https://github.com/derlangemarkus/1komma5grad_ha)**, which has
> been archived. The original idea, login method and sensor templates are by
> [@derlangemarkus](https://github.com/derlangemarkus). This fork keeps the project going and extends it.
>
> 🇩🇰 Dansk vejledning: [README.da.md](README.da.md)

Get live data from a 1KOMMA5° system into Home Assistant when your account is still on the **old gridX platform**:
the one you sign in to at **my.1komma5.io** or **1komma5.gridx.de**.

This is not a custom integration but a Home Assistant *package* of RESTful sensors. No HACS needed.

## Which solution do I need?

| You sign in at / with | Use |
|---|---|
| my.1komma5.io, 1komma5.gridx.de or the old app | **this repository** |
| The new *1KOMMA5° Heartbeat* app (`auth.1komma5grad.com`) | [BirknerAlex/ha-1komma5grad](https://github.com/BirknerAlex/ha-1komma5grad) or [mrebbert/1komma5-ha](https://github.com/mrebbert/1komma5-ha) |

Both of those integrations sign in only through `auth.1komma5grad.com` and state that accounts still on
my.1komma5.io are not supported. This package signs in to gridX's own Auth0 tenant instead.

## What changed compared to the original

- Username, password and system ID live in `secrets.yaml`, not in the package file
- The token sensor no longer shows part of the token as its state
- Sensors become *unavailable* when the API does not answer, instead of reporting 0 W and spoiling statistics
- Energy (kWh) sensors for the Energy dashboard: the grid meter readings (if your system reports them) plus
  integrals of production, grid import/export and battery charge/discharge
- Self-sufficiency sensor
- `test_login.py` checks your login and prints your system ID and a live response, no browser developer tools needed
- Token refreshed every 30 minutes instead of every hour
- English sensor names

## How it works

1. `POST https://gridx.eu.auth0.com/oauth/token` with the password-realm grant, realm
   `1komma5grad-authentication-db` and audience `my.gridx`, using your my.1komma5.io e-mail and password
2. `GET https://api.gridx.de/systems/<system-id>/live` with `Authorization: Bearer <id_token>`

The same gridX platform and login method are used by E.ON Home (see the `gridx-connector` package on PyPI),
with a different realm.

## Installation

### 1. Test your login and find your system ID

On your own computer (Python 3.8+, no extra packages):

```bash
python3 test_login.py you@example.com
```

It asks for your password (not echoed, not stored), signs in, lists your **system ID(s)** and prints a live
response so you can see which fields your system reports. Finally it prints the two ready-made `secrets.yaml`
lines.

If `/systems` returns 401 with `id_token` but 200 with `access_token`, change `id_token` to `access_token` in the
`Authorization` header in `1komma5_gridx.yaml`.

You can also find the system ID in the browser: sign in at my.1komma5.io, open the developer tools (F12) →
Network, reload, and look for a request to `https://api.gridx.de/systems/<system-id>/live`.

### 2. Add the package

1. Enable packages in `configuration.yaml` (skip if you already have this):

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

2. Copy [`1komma5_gridx.yaml`](1komma5_gridx.yaml) to `<config>/packages/1komma5_gridx.yaml`.
3. Copy the two entries from [`secrets.example.yaml`](secrets.example.yaml) into your `<config>/secrets.yaml` and
   fill in e-mail, password and system ID, or paste the two lines printed by `test_login.py`. The login payload is
   one JSON string: if your password contains `"` or `\`, write them as `\"` and `\\`.
4. Recommended: keep the token out of the database by adding this to `configuration.yaml`:

   ```yaml
   recorder:
     exclude:
       entities:
         - sensor.1komma5_api_token
   ```

5. Developer tools → YAML → *Check configuration*, then restart Home Assistant.

## Entities

| Entity | Content |
|---|---|
| `sensor.1komma5_api_token` | Internal. State = seconds until expiry, token in attributes |
| `sensor.1komma5_production` | PV production, W |
| `sensor.1komma5_house_consumption` | House consumption, W |
| `sensor.1komma5_direct_consumption` | Direct consumption from PV, W |
| `sensor.1komma5_grid` | Grid, W (+ import / − export) |
| `sensor.1komma5_grid_import` / `sensor.1komma5_grid_export` | Grid import / export, W |
| `sensor.1komma5_battery` | Battery, W (+ charging / − discharging) |
| `sensor.1komma5_battery_charge` / `sensor.1komma5_battery_discharge` | Battery charge / discharge, W |
| `sensor.1komma5_battery_state_of_charge` | Battery state of charge, % |
| `sensor.1komma5_self_sufficiency` | Self-sufficiency, % |
| `sensor.1komma5_grid_import_energy_meter` / `sensor.1komma5_grid_export_energy_meter` | Grid meter readings, kWh (only if your system reports `gridMeterReadingPositive/Negative`) |
| `sensor.1komma5_production_energy`, `..._grid_import_energy`, `..._grid_export_energy`, `..._battery_charge_energy`, `..._battery_discharge_energy` | Energy, kWh, integrated from power |

### Energy dashboard

- **Grid**: the meter sensors (`..._energy_meter`) if they have a value, otherwise *1komma5 Grid import energy* and
  *1komma5 Grid export energy*
- **Solar**: *1komma5 Production energy*
- **Battery**: *1komma5 Battery charge energy* (in) and *1komma5 Battery discharge energy* (out)

The integrated kWh sensors only count while Home Assistant is running and will differ slightly from 1KOMMA5°'s own
figures.

## Migrating from the original package (keep your statistics)

Home Assistant keeps long-term statistics under the entity ID, and does not delete them when an entity disappears.
If you used the original `1komma5grad.yaml`, you can carry its history over to the new sensors:

1. Remove the old package, add `1komma5_gridx.yaml` and restart.
2. Do **not** delete the old statistics. Under Developer tools → *Statistics* they show up as no longer provided;
   leave them alone (*Fix issue* → delete removes them for good).
3. Give each new sensor the entity ID of the old one: Settings → Devices & services → Entities → select the sensor
   → cog → *Entity ID*. Home Assistant then links the old statistics to the new sensor.

| New sensor | Old entity ID to give it |
|---|---|
| `sensor.1komma5_production` | `sensor.1komma5grad_produktion` |
| `sensor.1komma5_house_consumption` | `sensor.1komma5grad_haushaltsverbauch` |
| `sensor.1komma5_direct_consumption` | `sensor.1komma5grad_direktverbauch` |
| `sensor.1komma5_grid` | `sensor.1komma5grad_netz` |
| `sensor.1komma5_grid_import` | `sensor.1komma5grad_netzbezug` |
| `sensor.1komma5_grid_export` | `sensor.1komma5grad_netzeinspeisung` |
| `sensor.1komma5_battery` | `sensor.1komma5grad_batterie` |
| `sensor.1komma5_battery_discharge` | `sensor.1komma5grad_batterie_entladung` |
| `sensor.1komma5_battery_charge` | `sensor.1komma5grad_batterie_ladung` |
| `sensor.1komma5_battery_state_of_charge` | `sensor.1komma5grad_batterie_ladezustand` |

Units and signs are the same as in the original, so the history continues seamlessly.

Things to watch:

- **Do not rename `sensor.1komma5_api_token`**: the live request reads the token from that entity ID.
- **Update `source:` in `1komma5_gridx.yaml`** for the five energy sensors (section 3 at the bottom) to the
  renamed entity IDs, e.g. `source: sensor.1komma5grad_produktion`. Otherwise they have nothing to integrate.
- If you made your own integral helpers for the Energy dashboard, they still have their statistics: point them at
  the renamed sensors.

The detailed state history (short-term, 10 days by default) is not recovered for the days without the sensors;
the hourly long-term statistics are.

Updating this package later does not change entity IDs you have set: they are tied to each sensor's `unique_id`.

## Troubleshooting

- **`REST request to https://gridx.eu.auth0.com/oauth/token returned status 400 with text/html`**: the login
  payload in `secrets.yaml` is not valid JSON, so the login server cannot read it. Usually a `"` or `\` in the
  password, or curly quotes from copy/paste. Run `test_login.py`: after a successful login it prints both
  `secrets.yaml` lines with the escaping done; paste them in place of the old ones and restart.
  (Wrong e-mail or password gives HTTP 403 with a JSON body instead.)
- **`sensor.1komma5_api_token` is *unavailable***: login fails. Run `test_login.py`, and check Settings → System →
  Logs for `rest`.
- **Signs look wrong**: compare with the live response from `test_login.py`. If `battery.power` is positive while
  the battery is *charging*, swap the signs in the three battery sensors.
- **`grid` is an object, not a number**: your system is on a newer API version. Please open an issue with the live
  response (remove your system ID).
- **Heat pump or wallbox missing**: not covered yet, as not every system reports them. Pull requests welcome.

## Legacy file

[`1komma5grad.yaml`](1komma5grad.yaml) is the original package by @derlangemarkus, with credentials inline and German
sensor names. It is kept for reference; new installs should use `1komma5_gridx.yaml`.

## Disclaimer

Not affiliated with or endorsed by 1KOMMA5° or gridX. It uses an undocumented API that may change or be shut down
without notice, especially once your account is moved to the new platform (then switch to one of the integrations
above). No warranty, no liability: use at your own risk.

## License

This repository is released under the [MIT License](LICENSE).

The original repository, [derlangemarkus/1komma5grad_ha](https://github.com/derlangemarkus/1komma5grad_ha), was
published without a license file. Its README invites others to build on it:

> Please feel free to improve my tiny little workaround hack. Maybe by writing a HACS integration (I would be happy
> if I can assist) or a pull request.

This fork is licensed as MIT on the assumption that the original work was shared as open source in that spirit.
The original `1komma5grad.yaml` remains the work of @derlangemarkus. If you are the original author and disagree
with this, please open an issue and it will be sorted out.
