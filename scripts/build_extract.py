"""Pull schools, colleges, offices, cities and state outlines out of the OpenStreetMap file for South India.

    python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf

Writes data/places.csv and data/states.csv. Needs DuckDB's `spatial` add-on. The rest of the project does not.
A place drawn as an area is put at the average of its outline points.
"""

import sys
from pathlib import Path

import duckdb

SOURCE = Path(sys.argv[1]).as_posix()
OUT = Path(__file__).resolve().parents[1] / "data"

KIND = """case
    when tags['amenity'] = 'school' then 'school'
    when tags['amenity'] in ('college', 'university') then tags['amenity']
    when tags['office'] in ('it', 'software', 'company', 'technology') then 'office'
    when tags['place'] = 'city' and kind = 'node' then 'city'
end"""

con = duckdb.connect()
con.execute("load spatial")
con.execute("set memory_limit = '2500MB'")
con.execute("set threads = 4")
con.execute(f"""create table things as
    select kind::varchar as type, id, lat, lon, refs, tags, {KIND} as place,
           false as border
    from st_readosm('{SOURCE}')
    where tags is not null and kind in ('node', 'way') and {KIND} is not null""")
con.execute(f"""create table members as
    select coalesce(tags['name:en'], tags['name']) as state, unnest(refs) as id, unnest(ref_types)::varchar as member
    from st_readosm('{SOURCE}') where kind = 'relation' and tags['boundary'] = 'administrative' and tags['admin_level'] = '4'""")
con.execute(f"""insert into things select 'way', w.id, null, null, w.refs, null, null, true from st_readosm('{SOURCE}') w
    semi join (select id from members where member = 'way') m on w.id = m.id where w.kind = 'way'""")
con.execute("create table wanted as select distinct unnest(refs) as id from things where type = 'way'")
con.execute(f"""create table nodes as select n.id, n.lat, n.lon from st_readosm('{SOURCE}') n
                semi join wanted w on n.id = w.id where n.kind = 'node'""")
con.execute("""create table points as
    select t.id, u.i, n.lat, n.lon from things t, unnest(range(1, len(t.refs) + 1)) u(i)
    join nodes n on n.id = t.refs[u.i] where t.type = 'way'""")
con.execute("""create table lines as select t.id, st_makeline(list(st_point(p.lon, p.lat) order by p.i)) as shape
    from things t join points p using (id) where t.border group by t.id having count(*) > 1""")
con.execute("""create table states as select m.state, st_polygonize(list(l.shape)) as shape
    from members m join lines l using (id) where m.member = 'way' group by 1""")
con.execute(f"""copy (
    with spots as (
        select t.place as kind, t.type || '/' || t.id as osm, trim(coalesce(t.tags['name:en'], t.tags['name'])) as name,
               try_cast(t.tags['population'] as integer) as population, coalesce(t.lat, w.lat) as lat, coalesce(t.lon, w.lon) as lon
        from things t left join (select id, avg(lat) lat, avg(lon) lon from points group by 1) w on t.type = 'way' and w.id = t.id
        where not t.border and coalesce(t.tags['name:en'], t.tags['name']) is not null)
    select kind, osm, name, population, round(lat, 4) as lat, round(lon, 4) as lon, state
    from spots left join states on st_intersects(states.shape, st_point(lon, lat))
    where lat is not null  -- Puducherry's enclaves sit inside other states' outlines: the smaller one is right
    qualify row_number() over (partition by osm order by st_area(states.shape) nulls last) = 1
    order by 1, 5, 6, 2) to '{(OUT / "places.csv").as_posix()}' (header)""")
con.execute(f"""copy (
    select state, st_astext(st_simplify(st_reduceprecision(shape, 0.001), 0.012)) as shape from states order by 1)
    to '{(OUT / "states.csv").as_posix()}' (header)""")
csv = (OUT / "places.csv").as_posix()
for row in con.execute(f"select kind, state, count(*) from read_csv('{csv}') group by all order by all").fetchall():
    print(*row)
