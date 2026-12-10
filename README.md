# Pokémon Card Totals v0.4.0

A lightweight Docker widget displaying English and Japanese Pokémon card totals from [TCGdex](https://tcgdex.dev). Designed for Homarr and other dashboards, with glass themes, a Settings tab, and persistent saved totals.

## Features

- ENG and JAP totals with a manual Refresh button.
- Optional browser auto-refresh: hourly, every 6 hours, or daily.
- Live glass opacity and background blur controls.
- Settings footer showing the running version from `VERSION`.
- Last successful update time for each language.
- Count changes since the previous successful refresh.
- Five glass themes: Pikachu Gold, Gengar Purple, Charizard Ember, Blastoise Blue, and Poké Ball Classic.
- Dedicated Totals and Settings tabs.
- Compact mode with a sliding on/off switch.
- Theme and Compact mode preferences saved in your browser.
- Transparent widget mode for dashboard embeds.
- Saved totals retained across container restarts and failed refreshes.
- Published Docker images for Linux amd64 and arm64.

## Newest set badges

Each language card can show its newest released TCGdex set in the upper right. The official abbreviation is used when available; otherwise the TCGdex set ID is shown. Hover or keyboard-focus the badge to read the full set name, release date, and whether it is a fallback code. Future releases and TCG Pocket sets are excluded. All other listed set types, including decks and promos, are eligible. This reflects TCGdex coverage rather than a separate live release calendar.

Toggle **Show newest set** in Settings (on by default). The preference saves in your browser and also applies in Compact mode. Badges refresh alongside totals; a set lookup failure leaves card totals working and preserves the prior badge with a dashed border and a saved-result tooltip. Press Refresh after upgrading to populate the new badges.

## Screenshots

<table>
  <tr>
    <td width="50%" align="center"><strong>Pikachu Gold</strong><br><img src="Images/pika.webp" alt="Pikachu Gold glass theme showing English and Japanese totals" width="500"></td>
    <td width="50%" align="center"><strong>Gengar Purple</strong><br><img src="Images/gen.webp" alt="Gengar Purple gradient theme with count change indicators" width="500"></td>
  </tr>
  <tr>
    <td width="50%" align="center"><strong>Charizard Ember</strong><br><img src="Images/char.webp" alt="Charizard Ember orange and red glass theme" width="500"></td>
    <td width="50%" align="center"><strong>Poké Ball Classic</strong><br><img src="Images/pokeball.webp" alt="Poké Ball Classic red and white glass theme with a dark divider" width="500"></td>
  </tr>
</table>

### Newest set badges

<p align="center"><img src="Images/newsets.webp" alt="Gengar Purple widget showing newest set abbreviations beside the English and Japanese headings" width="540"></p>

### Settings

<p align="center"><img src="Images/settings-v0.3.0.webp" alt="Settings tab with the theme dropdown and Compact mode switch" width="540"></p>

Screenshots show example totals at the time they were captured. Blastoise Blue is also available in the theme dropdown.

## Install

Save [docker-compose.yml](docker-compose.yml) into its own folder, open a terminal there, and run:

```bash
docker-compose up -d
```

Open `http://localhost:8088`, or `http://YOUR-SERVER-IP:8088` from another device on your network.

The published image is `ghcr.io/atomnft/pokemon-card-totals:latest`. Internet access to `api.tcgdex.net` is required; no API key is needed. Change the host port `8088` in the Compose file if it is already in use.

If your installation uses the newer Compose command, use `docker compose` in place of `docker-compose` throughout these instructions.

## Add to Homarr or another dashboard

Use this URL in an iframe/embed widget:

```text
http://YOUR-SERVER-IP:8088/?widget=1
```

Widget mode uses a transparent page background and hides the expandable source notes. Start with a tile around 400 × 340 pixels and adjust its height to fit your dashboard. Enable Compact mode for a smaller tile. An HTTPS dashboard may require an HTTPS widget URL through your reverse proxy.

## Appearance

Open **Settings** and choose a theme from the dropdown. All five themes use translucent glass surfaces; the color themes blend complementary accents, while Poké Ball Classic uses a red upper surface, dark divider, and white glass lower surface.

The **Compact mode** switch hides timestamps and secondary text. Theme and Compact mode choices are saved in the current browser when browser storage is available. Return to **Totals** to view the counts. Keyboard users can switch tabs with Left/Right arrows or Home/End.

## Auto-refresh and glass controls

In Settings, choose Manual (default), Hourly, Every 6 hours, or Daily. Auto-refresh runs in the open widget browser tab, not as a server background job. Hidden pages pause the timer; returning to an overdue page triggers a refresh. Manual refresh resets the next interval, requests do not overlap within the page, and a failed attempt retries at the next interval. Each open browser has its own settings and schedule.

Glass opacity ranges from 10% to 100% (default 60%), and background blur from 0 to 40px (default 22px). The sliders update the widget immediately and save alongside your existing theme and Compact mode preferences. Background blur depends on browser support and blurs content behind the widget in the same document; an iframe cannot blur the parent dashboard through its boundary.

The centered Settings footer displays the running version. `VERSION` is the source for this display and the API user agent. The repository README and changelog also identify the release.

## Update

From the same installation folder:

```bash
docker-compose pull
docker-compose up -d
```

Hard-refresh your browser after updating. Saved totals remain in the `totals-data` Docker volume. Keep the same folder/project name to retain that volume. Running `docker-compose down -v` deletes saved totals.

If switching from an older locally built installation, replace its Compose file with the repository's published-image [docker-compose.yml](docker-compose.yml), then run the update commands above.

## What is counted?

The widget counts unique card IDs returned by the complete TCGdex English and Japanese card lists, including promos and secret rares when listed. These are database totals, not collection ownership counts or a guaranteed exhaustive count of every physical printing. Finish and edition variants are not counted separately, and language coverage varies.

The first visit fetches totals. Refresh fetches both languages again. Each language keeps its own last successful update time; a failed refresh preserves its previous total.

The change indicator compares each language with its previous successful refresh:

- The first successful fetch establishes a baseline.
- Positive changes display a plus count.
- An unchanged count displays “No change since last refresh.”
- Decreases are labelled database adjustments.
- Failed refreshes hide the change until a successful retry.

These indicators show net database count changes rather than a list of newly released cards.

## Build from source

```bash
git clone https://github.com/ATOMNFT/Pokemon-Card-Totals.git
cd Pokemon-Card-Totals
docker-compose -f docker-compose.build.yml up -d --build
```

## Development

Python 3.10 or newer; no Python dependencies are required.

```bash
DATA_DIR=./data python app.py
python -m unittest discover -s tests -v
```

## Publishing for maintainers

GitHub Actions tests the app and publishes `ghcr.io/atomnft/pokemon-card-totals` on pushes to `main`, version tags matching `v*`, or manual dispatch. Main publishes `latest`; version tags publish matching image tags. Each build also receives a commit SHA tag.

The workflow uses GitHub's built-in `GITHUB_TOKEN`. The container package must be public to allow anonymous pulls. After publishing source changes, users can run the update commands above.

## Credits

Card data is supplied by [TCGdex](https://tcgdex.dev). Pokémon is a trademark of its respective owners. This project is unofficial.
