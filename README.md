# The Unofficial Test Drive

An interactive prototype of the campaign idea *"The ride to Taraweeh became the test drive."*
Mosques across Dubai act as pick-up and drop-off points for MG cars:

1. **Book**: tap a mosque on the map to see which MG models are parked there, then pick one.
2. **Drive**: tap the mosque where you'll pray Taraweeh. You get an unlock code and a route.
3. **Leave it**: park at the destination mosque. The car then shows up there for the next driver.

The fleet covers seven models from MG Motor UAE's current range (MG RX9, HS, ZS, MG 7, GT, MG 4 EV, Cyberster) at 18 mosques, and you can filter the map by model.
It runs as a one-screen dashboard in MG red: tonight's fleet figures and availability by model on the left (tap a model to filter the map), the map in the middle, and the booking panel on the right. On narrower screens the fleet and booking panels share one column as tabs. The campaign idea and credits open from "The idea" in the top bar.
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
| `index.html` | The whole app: layout, styles, mosque list, car models, starting fleet and booking flow. It also holds simple car drawings, used only if a photo is missing. |
| `assets/cars/*.webp` | Product photos of the seven models, with transparent backgrounds. |
| `data/dubai-map.json` | Coastline, water, major roads and district labels, stored as encoded polylines. |
| `data/dubai-streets.json` | Residential streets. They load after the main map and appear from zoom 13.5. |
| `tools/build_dubai_map.py` | Rebuilds both data files from Overture Maps open data. |

To change mosques, models or the starting fleet, edit `MOSQUES`, `MODELS` and `PLAN` near the top of the script in `index.html`. Each model's `img` points to its photo.

## Car photos

The car photos and headline specs come from MG Motor UAE's model range at [mg-uae.com](https://www.mg-uae.com/) and are © MG Motor. They were cropped to one shared frame, so every car keeps the same scale and ground line, and saved as WebP. Use them for this pitch only; a public campaign needs MG's approval and official assets.

## Map data

Roads, coastline and water come from © OpenStreetMap contributors (ODbL), by way of the [Overture Maps](https://overturemaps.org) release `2026-12-16.0`.
Mosque positions come from Overture Maps places. The map is drawn as vector data with [Leaflet](https://leafletjs.com) 1.9.4, with no tile server.

To rebuild the data:

```bash
pip install pyarrow shapely
python tools/build_dubai_map.py
```
