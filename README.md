# The Unofficial Test Drive

An interactive prototype of the campaign idea *"The ride to Taraweeh became the test drive."*
Mosques across Dubai act as pick-up and drop-off points for MG cars:

1. **Book**: tap a mosque on the map to see which MG models are parked there, then pick one.
2. **Drive**: tap the mosque where you'll pray Taraweeh. You get an unlock code and a route.
3. **Leave it**: park at the destination mosque. The car then shows up there for the next driver.

The fleet covers seven models (MG RX9, HS, ZS, MG7, GT, MG4 EV, Cyberster) at 18 mosques, and you can filter the map by model.
The fleet, availability, codes and bookings are simulated sample data. Progress is kept in the browser's `localStorage`.

## Run it

It's a static site with no build step. Serve the folder over HTTP, because the map data is loaded with `fetch`:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Files

| Path | What it is |
| --- | --- |
| `index.html` | The whole app: layout, styles, mosque list, car models, starting fleet, booking flow and car drawings. |
| `data/dubai-map.json` | Coastline, water, major roads and district labels, stored as encoded polylines. |
| `data/dubai-streets.json` | Residential streets. They load after the main map and appear from zoom 13.5. |
| `tools/build_dubai_map.py` | Rebuilds both data files from Overture Maps open data. |

To change mosques, models or the starting fleet, edit `MOSQUES`, `MODELS` and `PLAN` near the top of the script in `index.html`.

## Map data

Roads, coastline and water come from © OpenStreetMap contributors (ODbL), by way of the [Overture Maps](https://overturemaps.org) release `2026-12-16.0`.
Mosque positions come from Overture Maps places. The map is drawn as vector data with [Leaflet](https://leafletjs.com) 1.9.4, with no tile server.

To rebuild the data:

```bash
pip install pyarrow shapely
python tools/build_dubai_map.py
```
