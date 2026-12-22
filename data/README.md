# Data

`places.csv` and `states.csv` are extracts of OpenStreetMap for South India, downloaded from
[Geofabrik](https://download.geofabrik.de/asia/india/southern-zone.html) on 22 December 2026.

© OpenStreetMap contributors. This data is available under the
[Open Database Licence (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), not the MIT licence of the code.

To rebuild both files (needs `pip install -e ".[extract]"` and DuckDB's `spatial` add-on):

    python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf

| File | One row is | Main columns |
|---|---|---|
| `places.csv` | a named school, college, university, tech or company office, or city | `kind`, `osm`, `name`, `population`, `lat`, `lon`, `state` |
| `states.csv` | a state outline, simplified for drawing | `state`, `shape` |

Figures typed into `config.yml`:

| Figure | Source |
|---|---|
| State population | Census of India 2011, in millions. Andhra Pradesh and Telangana use the figures for today's borders |
| Income per person | GSDP per person at current prices, 2024-25, from [this list](https://en.wikipedia.org/wiki/List_of_Indian_states_and_union_territories_by_GDP_per_capita), read on 22 December 2026 |
| Campus cities | [newtonschool.co](https://www.newtonschool.co/newton-school-of-technology-nst), read on 22 December 2026 |
