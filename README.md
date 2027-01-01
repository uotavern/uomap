# UO Map

Ultima Online interactive map viewer with vendor locations, POIs, and isometric view.

**Live:** https://uomap.hulryung.workers.dev

## Features

- **Interactive Map** - Leaflet-based pan/zoom with UO coordinate display
- **5 Facets** - Trammel, Felucca, Ilshenar, Malas, Tokuno
- **Region Switching** - All / Britannia / T2A (Lost Lands)
- **295 NPC Vendors** - Extracted from ServUO spawn data (Blacksmith, Banker, Tailor, Mage, Healer, etc.)
- **Player Vendors** - Add/edit/delete custom vendor locations, stored in localStorage
- **POI Markers** - Cities (18), Dungeons (16), Moongates (9), Shrines (9), Points of Interest (10)
- **Layer Controls** - Toggle each category on/off
- **Search** - Find locations by name, fly to coordinates
- **Isometric View** - 45-degree rotation matching UO in-game perspective
- **Import/Export** - Vendor data as JSON
- **Right-click** - Add vendor at coordinates, copy coordinates

## Setup

```bash
# Run locally
python3 -m http.server 8080
# Open http://localhost:8080
```

### Map Images

The map images are not in the repository. Render all five facets into `images/`
from an Ultima Online client folder:

```bash
pip install numpy Pillow
python3 tools/render_maps.py /path/to/uo-client
```

The client folder needs `map0`-`map4` (`LegacyMUL.uop` or `.mul`),
`staidx0`-`4.mul`, `statics0`-`4.mul` and `radarcol.mul`.

### Tile Generation (optional)

For large map images, generate tiles for better performance:
```bash
pip install Pillow
python3 tools/generate_tiles.py images/map_trammel.png tiles/trammel
```

## Deployment

The site runs on Cloudflare Workers as static files. Deploys are manual, and
upload whatever is in `images/`, so render the map images first:

```bash
npx wrangler@4 deploy
```

## Tech Stack

- HTML / CSS / JavaScript (no build step)
- [Leaflet.js](https://leafletjs.com/) - Map rendering
- [Font Awesome](https://fontawesome.com/) - Icons
- NPC vendor data from [ServUO](https://github.com/ServUO/ServUO) spawn XMLs
