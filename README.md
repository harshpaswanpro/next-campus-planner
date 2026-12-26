# Next campus planner

> **Where should a college open next?** Chennai, Coimbatore, then Vijayawada. They lift the share of students within reach from 24.8% to 43.9%.

**Newton School of Technology teaches in Bengaluru, Hyderabad, Pune and Delhi NCR. Where in South India should the next three campuses open?**

A growth decision worked through on real map data, with a blackboard you can plan on.

### [▶ Place three flags](https://harshpaswanpro.github.io/next-campus-planner/) · [Open the full board](https://harshpaswanpro.github.io/next-campus-planner/tool/)

[![A wooden map of South India on a table, with pins and red flags](assets/table.jpg)](https://harshpaswanpro.github.io/next-campus-planner/)

Place three flags on a wooden map and watch the pins of the students turn yellow. The numbers come from the full tool behind it:

[![Planting campus flags on the blackboard map](assets/board.gif)](https://harshpaswanpro.github.io/next-campus-planner/tool/)

Plant three flags, watch the chalk lines run to the students each campus reaches, then see if you beat the planner. The full tool is one file, [`docs/tool/index.html`](docs/tool/index.html), so it also works offline.

## The answer

**Open Chennai first, then Coimbatore, then Vijayawada.** Together they raise the share of South India's students within reach from **24.8% to 43.9%**.

| | City | Reach added | Tech and company offices within 25 km | Possible host colleges within 30 km |
|---|---|---|---|---|
| 1 | Chennai | 7.3 points | 154 | 79 |
| 2 | Coimbatore | 7.1 points | 34 | 61 |
| 3 | Vijayawada | 4.6 points | 17 | 21 |

![The plan](assets/plan.png)

## The trap I nearly fell into

My first version counted schools on the map. It said to open Thrissur, Kollam and Kozhikode: all three in Kerala.

That was wrong. Volunteers have mapped **13 times more schools per person in Kerala than in Tamil Nadu**:

![Schools on the map per 100,000 people](assets/mapping_gap.png)

So each state's schools are now scaled to its census population. Measured fairly, the first plan reaches only **34.9%** of students, not 43.9%. On the page, press "Count map pins as they are" to see it happen.

## How sure is it?

The assumptions are guesses, so I planned again 2,000 times with random ones: how far students will travel, how many offices a city needs, how much family income matters, and up to 20% error in every state's weight.

| City | In the top three |
|---|---|
| Chennai | 100% of plans |
| Coimbatore | 94% |
| Vijayawada | 69% |
| Thiruvananthapuram | 17% |
| Visakhapatnam | 15% |

**Chennai and Coimbatore are safe bets. Vijayawada is not settled**, so it deserves more research before anyone commits.

## What I would do next

1. Ask the admissions team which cities past applicants came from. That replaces the biggest guess, how fast pull falls with distance.
2. Shortlist three or four host universities in Chennai and compare terms.
3. For the third campus, compare Vijayawada, Visakhapatnam and Thiruvananthapuram on rival colleges and fees.

## What is real and what is assumed

| Real | Assumed (change them in [`config.yml`](config.yml) or on the page) |
|---|---|
| 22,350 schools, plus colleges, offices, cities and borders from OpenStreetMap | Every 75 km from a campus halves its pull |
| State populations from Census 2011 | A city needs 10 mapped offices and 3 possible hosts |
| Income per person by state, 2024-25 (used only in the 2,000 checks) | Mapped schools show where students live within a state |
| Campus cities named on [newtonschool.co](https://www.newtonschool.co/newton-school-of-technology-nst) | |

**Limits**

- Mapping is uneven inside states too, not only between them. A few districts are mapped far better than their neighbours, and that is not corrected.
- Census 2011 is old, but it is the latest full count.
- Offices and colleges are also mapped unevenly, so they are only used as a pass mark, never as a score.
- Rival colleges' intake, rents, partner terms, state rules and exam results are not covered.
- Distances are straight lines. The Hyderabad and Pune campuses are placed at their city centres.
- Reach is a score for comparing cities. It is not a forecast of admissions.

## How it works

1. `places.py` checks the map extract, removes schools mapped twice, joins suburbs to their city and groups schools into squares of about 11 km.
2. `plan.py` gives every square a weight, then adds one campus at a time: always the city that brings the most **new** reach, so a campus gets no credit for students another already serves.
3. It then tries **every possible group of three** cities that pass, to check that the quick method found the best one. It did.
4. It repeats the plan 2,000 times with random assumptions.
5. `site.py` writes the page. The browser uses the same rules, so every slider plans again.

## Run it

```
pip install -e ".[dev]"
nextcampus run
pytest
```

`nextcampus run` takes about 10 seconds and rebuilds everything:

| File | What it holds |
|---|---|
| [`results/cities.csv`](results/cities.csv) | All 82 cities with reach added, reach taken from open campuses, offices and hosts |
| [`results/summary.json`](results/summary.json) | Every result in this README |
| `results/scenarios.csv` | The 2,000 plans |
| `docs/tool/index.html` | The page |

With Docker: `docker build -t nextcampus . && docker run nextcampus`

The tests cover the data checks, the weighting, the planning rules and the finished page. One of them fails if the published results stop matching the code.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Details and other sources are in [`data/README.md`](data/README.md). Code: [MIT](LICENSE).

An independent project, not connected to Newton School.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

## The 3D place

The entrance page is written with three.js. Its code is in `web/`. Build it with `npm install && npm run build`.
