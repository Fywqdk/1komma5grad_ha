# 1KOMMA5° i Home Assistant på den gamle gridX-platform

Gælder hvis du logger ind på **my.1komma5.io** eller **1komma5.gridx.de** og ikke kan bruge den nye Heartbeat-app
eller `auth.1komma5grad.com`.

> Videreudvikling af [derlangemarkus/1komma5grad_ha](https://github.com/derlangemarkus/1komma5grad_ha), som er
> arkiveret. English: [README.md](README.md)

## Hvilken løsning skal jeg bruge?

| Repository | Login | Virker med gammel gridX-konto? |
|---|---|---|
| [BirknerAlex/ha-1komma5grad](https://github.com/BirknerAlex/ha-1komma5grad) | `auth.1komma5grad.com` (ny Heartbeat-API) | Nej. README'en siger selv at man skal bruge derlangemarkus' løsning, hvis man logger ind på my.1komma5.io |
| [mrebbert/1komma5-ha](https://github.com/mrebbert/1komma5-ha) | OAuth2 PKCE mod `auth.1komma5grad.com` | Nej. Deres FAQ siger at konti der kun logger ind via my.1komma5.io ikke understøttes, også selvom anlægget kører på gridX |
| [derlangemarkus/1komma5grad_ha](https://github.com/derlangemarkus/1komma5grad_ha) | `gridx.eu.auth0.com` (gridX' egen Auth0) + `api.gridx.de` | **Ja**, men arkiveret. Dette repository er videreudviklingen |

Løsningen er derfor derlangemarkus' REST-metode. Den logger ind med samme e-mail og adgangskode som på
my.1komma5.io, mod gridX' login-server:

- Token: `POST https://gridx.eu.auth0.com/oauth/token` med `realm: 1komma5grad-authentication-db`,
  `audience: my.gridx`, `client_id: CrqUiQt6VhwOgWHqkX40CgYNlhABF3dB`
- Data: `GET https://api.gridx.de/systems/<system-id>/live` med `Authorization: Bearer <id_token>`
- Liste over dine anlæg: `GET https://api.gridx.de/systems`

Samme gridX-platform bruges af E.ON Home, og biblioteket `gridx-connector` (PyPI) bruger præcis samme
login-metode og endpoints, bare med en anden realm. Det bekræfter at metoden stadig er den platformen bruger.

Pakken her er derlangemarkus' YAML, forbedret:

- E-mail, adgangskode og system-id ligger i `secrets.yaml` i stedet for i selve filen
  (derlangemarkus havde ikke fundet en måde; det gør man ved at lægge hele payload'en i én secret)
- Token-sensoren viser ikke en bid af token som tilstand
- Sensorer bliver *unavailable* når API'et ikke svarer, i stedet for at vise 0 W (som ellers ødelægger statistik)
- kWh-sensorer til Energi-dashboardet: netmålerens tællerværk (hvis anlægget leverer det) og Riemann-integraler
  af produktion, net og batteri
- Engelske sensornavne (fx *1komma5 Production*), så pakken kan bruges af alle

## 1. Test login og find dit system-id

På din egen computer (kræver kun Python 3):

```bash
python3 test_login.py din@email.dk
```

Scriptet spørger om adgangskoden, logger ind, viser dit **system-id** og udskriver et live-svar, så du kan se
hvilke felter dit anlæg leverer. Til sidst udskriver det de to færdige linjer til `secrets.yaml`. Intet gemmes.

- *Login fejlede (HTTP 403, "Wrong email or password")*: forkert login, eller kontoen ligger ikke i 1KOMMA5°'s
  gridX-realm. Prøv at logge ind på my.1komma5.io med samme oplysninger.
- *GET /systems giver 401 med id_token, men 200 med access_token*: skift `id_token` til `access_token` i
  `Authorization`-linjen i `1komma5_gridx.yaml`.

Alternativt kan du finde system-id'et som derlangemarkus beskriver: log ind på my.1komma5.io, åbn
udviklerværktøjet (F12) → Network, genindlæs, og find et kald til `https://api.gridx.de/systems/<id>/live`.

## 2. Installer pakken

1. Tilføj i `configuration.yaml` (hvis du ikke allerede bruger packages):

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

2. Kopiér `1komma5_gridx.yaml` til `<config>/packages/1komma5_gridx.yaml`.
3. Kopiér de to linjer fra `secrets.example.yaml` ind i din `<config>/secrets.yaml` og udfyld e-mail,
   adgangskode og system-id. Indeholder adgangskoden `"` eller `\`, skal de skrives som `\"` og `\\`.
4. (Anbefalet) Hold token ude af databasen. Tilføj i `configuration.yaml`:

   ```yaml
   recorder:
     exclude:
       entities:
         - sensor.1komma5_api_token
   ```

5. Udviklerværktøjer → YAML → *Tjek konfiguration*, og genstart Home Assistant.

## 3. Entiteter

| Entitet | Indhold |
|---|---|
| `sensor.1komma5_api_token` | Intern. Tilstand = sekunder til udløb, token i attributter |
| `sensor.1komma5_production` | Solcelleproduktion, W |
| `sensor.1komma5_house_consumption` | Husets forbrug, W |
| `sensor.1komma5_direct_consumption` | Forbrug direkte fra solceller, W |
| `sensor.1komma5_grid` | Net, W (+ køb / − salg) |
| `sensor.1komma5_grid_import` / `_grid_export` | Køb og salg delt op, W |
| `sensor.1komma5_battery` | Batteri, W (+ opladning / − afladning) |
| `sensor.1komma5_battery_charge` / `_battery_discharge` | Opladning / afladning delt op, W |
| `sensor.1komma5_battery_state_of_charge` | Ladetilstand (SoC), % |
| `sensor.1komma5_self_sufficiency` | Selvforsyningsgrad, % |
| `sensor.1komma5_grid_import_energy_meter` / `_grid_export_energy_meter` | Netmålerens tællerværk, kWh (kun hvis anlægget leverer `gridMeterReadingPositive/Negative`) |
| `sensor.1komma5_production_energy`, `_grid_import_energy`, `_grid_export_energy`, `_battery_charge_energy`, `_battery_discharge_energy` | kWh, beregnet fra W |

### Energi-dashboardet

- **Net**: brug målersensorerne (`..._energy_meter`), hvis de har en værdi; ellers `1komma5 Grid import energy` og
  `1komma5 Grid export energy`.
- **Solceller**: `1komma5 Production energy`.
- **Batteri**: `1komma5 Battery charge energy` (ind) og `1komma5 Battery discharge energy` (ud).

De beregnede kWh-sensorer tæller kun mens Home Assistant kører, og afviger lidt fra 1KOMMA5°'s egne tal.

## Skift fra den oprindelige pakke (behold din statistik)

Home Assistant gemmer langtidsstatistik under entitets-id'et og sletter den ikke, når en entitet forsvinder. Har du
brugt den oprindelige `1komma5grad.yaml`, kan du flytte historikken over på de nye sensorer:

1. Fjern den gamle pakke, tilføj `1komma5_gridx.yaml` og genstart.
2. Slet **ikke** den gamle statistik. Under Udviklerværktøjer → *Statistik* står de gamle sensorer som ikke længere
   leveret; lad dem være (*Fix issue* → slet fjerner dem for altid).
3. Giv hver ny sensor den gamle sensors entitets-id: Indstillinger → Enheder og tjenester → Entiteter → vælg
   sensoren → tandhjulet → *Entitets-ID*. Home Assistant knytter så den gamle statistik til den nye sensor.

| Ny sensor | Gammelt entitets-id den skal have |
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

Enheder og fortegn er de samme som i originalen, så historikken fortsætter uden spring.

Vær opmærksom på:

- **Omdøb ikke `sensor.1komma5_api_token`**: live-kaldet læser token fra netop det entitets-id.
- **Ret `source:` i `1komma5_gridx.yaml`** for de fem energisensorer (afsnit 3 nederst) til de omdøbte id'er, fx
  `source: sensor.1komma5grad_produktion`. Ellers har de ikke noget at beregne ud fra.
- Har du selv lavet integral-hjælpere til Energi-dashboardet, har de stadig deres statistik: peg dem på de
  omdøbte sensorer.

Den detaljerede historik (korttids, 10 dage som standard) kommer ikke tilbage for de dage, sensorerne var væk;
timestatistikken gør.

Opdaterer du pakken senere, ændres de entitets-id'er, du selv har sat, ikke: de hænger på hver sensors `unique_id`.

## Hvis noget ikke virker

- Fortegn: tjek i live-svaret fra `test_login.py`. Hvis `battery.power` er positiv når batteriet *lader*,
  så byt om på fortegnene i de tre batterisensorer. Hvis `grid` er et objekt og ikke et tal, er dit anlæg på en
  nyere API-version; send mig live-svaret (uden system-id), så tilpasser vi skabelonerne.
- **`REST request to https://gridx.eu.auth0.com/oauth/token returned status 400 with text/html`**: login-payload'en
  i `secrets.yaml` er ikke gyldig JSON, så login-serveren kan ikke læse den. Typisk et `"` eller `\` i
  adgangskoden, eller "krøllede" anførselstegn fra kopiering. Kør `test_login.py`: efter et vellykket login
  udskriver den begge linjer til `secrets.yaml` med korrekt escaping. Erstat de gamle linjer og genstart.
  (Forkert e-mail eller adgangskode giver i stedet HTTP 403 med JSON.)
- Hvis `sensor.1komma5_api_token` er *unavailable*: login fejler. Se loggen (Indstillinger → System → Logs, søg
  efter `rest`).
- Det er et uofficielt API. 1KOMMA5° kan lukke det, særligt når din konto bliver flyttet til den nye platform.
  Så skifter du til BirknerAlex' eller mrebbert's integration.

## Licens

Dette repository er udgivet under [MIT-licensen](LICENSE).

Det oprindelige repository, [derlangemarkus/1komma5grad_ha](https://github.com/derlangemarkus/1komma5grad_ha), blev
udgivet uden en licensfil. Dets README opfordrer andre til at bygge videre på det ("Please feel free to improve my
tiny little workaround hack ... or a pull request"). Denne fork er MIT-licenseret under antagelse af, at det
oprindelige arbejde er delt som open source i den ånd. Den oprindelige `1komma5grad.yaml` er stadig
@derlangemarkus' arbejde. Er du den oprindelige forfatter og uenig, så opret et issue.
