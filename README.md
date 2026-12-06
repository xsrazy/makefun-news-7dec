# Today's News in One Image: Monday 7 December 2026

[![make.fun · u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/xsrazy/makefun-news-7dec/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/xsrazy/makefun-news-7dec/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)

A newspaper front page summing up the world news of Monday 7 December
2026, drawn entirely in code by `main.py`. Entry for the make.fun
competition
[u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
("Today's News in One Image: sum up Monday 7 December 2026 in a single
page").

## The seven stories

The front page is "THE WORLD TODAY — MONDAY 7 DECEMBER 2026": one lead
story across the top, four stories in a 2x2 grid, and two more in the
"In Brief" strip. Every story names its source and the date on the page.

1. **GAZA (lead)** — An Israeli strike before dawn in Gaza City kills
   Nafiz Sobaih, head of Hamas's armed wing. Six die in all, including
   two children. (AP / Reuters)
2. **THE GULF** — A U.S. F-16 goes down in the Strait of Hormuz; an
   unmanned drone boat rescues the pilot. Four tankers are hit off the
   UAE coast. (CENTCOM / UKMTO)
3. **MARKETS** — Bitcoin slides below $50,000, down 25% in five days
   on AI encryption fears. (Reuters)
4. **AUSTRALIA** — The world-first under-16 social media ban takes
   effect, hitting 1.5 million accounts. (Reuters)
5. **WASHINGTON** — Chuck Schumer will not seek another term in 2028,
   ending nearly 50 years in Congress. (NYT)
6. **IN BRIEF — NIGERIA** — Voter card collection opens today in wards
   nationwide, Dec 7–13. (INEC)
7. **IN BRIEF — CONGO** — Ebola deaths pass 6,000 in the outbreak.
   (Health Ministry)

Each story has a small drawn scene: the Gaza skyline at dawn, a burning
tanker in the strait, a falling crypto chart, banned social apps, and
the U.S. Capitol dome.

## How to run

Requires Python 3.13 (standard library only — no packages to install,
no network access at runtime):

```sh
python3 main.py
```

This writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` (default `/output`).
To write elsewhere:

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## How it works

`main.py` draws the whole page itself:

- A tiny embedded 5x7 bitmap font (uppercase, digits, punctuation)
  renders every word on the page — no system fonts, no image files.
- Shape primitives (rectangles, circles, lines, polygons, stars) draw
  the masthead, the five panel illustrations, and the page furniture.
- A hand-rolled PNG encoder (zlib + struct, no Pillow) writes the file.

The output is deterministic: no timestamps, no randomness, no network
by default, so two runs produce byte-identical PNGs. The image is
1024x1024 pixels and well under the 1 MiB limit.

With `MAKEFUN_LIVE_NEWS=1` the program tries once, with a short
timeout, to fetch the BBC World RSS feed; only if at least five clean
items parse are their headlines used for the lead and grid panels
(the embedded stories remain the fallback, and the briefs are always
embedded). The grading sandbox has no network, so the default run is
the embedded page above.

## License

MIT — see [LICENSE](LICENSE).
