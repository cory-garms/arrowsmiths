# Arrowsmiths Dart Club — MMDL Team & Player Analytics (2025–2026)

<p align="center">
  <img src="Arrowsmiths_logo.jpeg" alt="Arrowsmiths Medford-Malden Crest" width="220" style="border-radius:50%;" />
</p>

Interactive web dashboard tracking team and individual player statistics from **DartConnect** for **Arrowsmiths** (Medford–Malden, MA Elks) in the **Minute Man Dart League (MMDL)** across the 2025 and 2026 seasons (`Division Bos C3` to `Division Bos B3`).

## Live Dashboard
- **GitHub Pages:** [https://cory-garms.github.io/arrowsmiths/](https://cory-garms.github.io/arrowsmiths/)

## Features
- **Team Overview & Standings (2025–2026):**
  - **Spring 2025 (Bos C3):** 2nd Place (101 pts, 10-4-1, Playoff Quarter-Finalists)
  - **Fall 2025 (Bos C3):** 1st Place Division Champions (115 pts, 11-3-1, Playoff Semi-Finalists) — *Promoted to Bos B3*
  - **Spring 2026 (Bos B3):** 5th Place (71 pts, 39.06 Team 3DA)
  - **Fall 2026 (Bos B3):** 5th Place (86 pts, 86–82 winning set record, 39.22 Team 3DA)
  - Interactive Division Standings Explorer across all 4 seasons.
- **Player Progression (Select Any Teammate):**
  - Select any Arrowsmiths player (**Neil Mulcahy**, **Steve Packard**, **Jason Noseworthy**, **Dennis Martino**, **Dan Spinosa**, **Cory Garms**, **Matt Avella**, **Paul Hebert**, **Robert Tanner**, **Scott Cullinane**, **Stephen Lebert**, **Rich Van Stry**) to view their personal progression:
    - Dynamic KPI Cards (Season & Career 01 3DA, First 9, Set Win %, Leg Win %, Checkout %, High Out, Best Leg, Cricket MPR, and Division Rank)
    - Interactive Match-by-Match 01 3DA & Doubles Cricket MPR Progression Chart (up to 62 matches per player) with 4-match rolling averages and opponent comparisons
    - Multi-Season Progression Bar Chart & Format/Throw Split Table (`Singles 501`, `Doubles 501`, `Doubles Cricket`, `With Darts`, `Against Darts`)
    - Complete Personal Match Log with direct links to official DartConnect Match Recaps
- **Team Leaderboard & Player Comparison:**
  - Filterable and sortable team leaderboard across all 4 seasons and game formats, plus a side-by-side **Player Comparison** tool to compare any two teammates.
- **[Season Honors](awards.html):**
  - Format leaders (doubles 501, cricket, singles 501), scoring records, Spring → Fall improvement, and leg/set win percentages, in that order.
  - A compact summary includes every Fall roster member, with Scott's Spring results labeled separately. All tied winners are included.
  - Mobile layout, permanent player links, individual dashboard links, and print / save PDF support. Award content works without JavaScript.

## Updating Season Honors

The page is generated ahead of time and checked into the repository, so GitHub Pages needs no build service or runtime data requests.

```sh
python3 scripts/build_awards.py
python3 scripts/build_awards.py --check
python3 -m unittest discover -s tests
```

Statistics come from `dartconnect_data_2026.json`. Award selection, ranking, and section order are calculated in `scripts/build_awards.py`. Layout lives in `templates/awards.html`, with styles in `awards.css` and print behavior in `awards.js`. Rebuild after changing data, selection rules, or the template; this updates `awards.html` and the public, awards-only `awards_2026.json`.

Tests verify format leaders, scoring ties, improvement eligibility, leg/set denominators, roster coverage, and section order. See [the awards plan](awards_plan_2026.md) for the selection criteria.

To preview locally, run `python3 -m http.server 8000` and open `http://localhost:8000/awards.html`.
