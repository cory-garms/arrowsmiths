#!/usr/bin/env python3
"""Build the static Fall 2026 awards page from the saved season data."""

import argparse
import json
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
MIN_LEGS = 5


def player_name(row):
    return f"{row['first_name']} {row['last_name']}"


def slug(name):
    return name.lower().replace(" ", "-")


def average(row):
    if row and row.get("darts_thrown"):
        return 3 * row["points_scored"] / row["darts_thrown"]
    return None


def leaders(rows, metric, minimum=0, lowest=False):
    values = {name: metric(row) for name, row in rows.items() if row["legs"] >= minimum}
    values = {name: value for name, value in values.items() if value is not None}
    if not values:
        return []
    best = (min if lowest else max)(values.values())
    return sorted(name for name, value in values.items() if value == best)


def comparisons(spring, fall, minimum=MIN_LEGS):
    return {
        name: {"before": average(spring[name]), "after": average(row),
               "change": average(row) - average(spring[name]),
               "spring_legs": spring[name]["legs"], "fall_legs": row["legs"],
               "legs": min(spring[name]["legs"], row["legs"])}
        for name, row in fall.items()
        if name in spring and min(row["legs"], spring[name]["legs"]) >= minimum
        and average(row) is not None and average(spring[name]) is not None
    }


def improvement_leaders(spring, fall, minimum=MIN_LEGS):
    rows = comparisons(spring, fall, minimum)
    rows = {name: row for name, row in rows.items() if row["change"] > 0}
    return leaders(rows, lambda row: row["change"])


def make_award(key, title, rows, metric, unit, detail, precision=0, minimum=0,
               lowest=False, signed=False):
    names = leaders(rows, metric, minimum, lowest)
    if not names:
        raise ValueError(f"No eligible players for {title}")
    value = metric(rows[names[0]])
    formatted = f"{value:+.{precision}f}" if signed else f"{value:.{precision}f}"
    return {"id": key, "title": title, "recipients": names, "value": formatted,
            "unit": unit, "detail": " · ".join(dict.fromkeys(detail(rows[n]) for n in names)),
            "statistics": {n: {"value": metric(rows[n]), "legs": rows[n]["legs"]} for n in names}}


def build_data(source):
    tables = {
        season: {
            fmt: {player_name(p): p for p in source[season]["team_stats_" + fmt]}
            for fmt in ("all_01", "singles_501", "doubles_501", "doubles_cricket")
        }
        for season in ("spring_2026", "fall_2026")
    }
    spring, fall = tables["spring_2026"], tables["fall_2026"]
    team_matches = len(source["fall_2026"]["team_schedule"])
    headlines = []
    for fmt, title, precision, unit in [
        ("doubles_501", "Best doubles 501", 2, "three-dart average"),
        ("doubles_cricket", "Best cricket", 3, "marks per round"),
        ("singles_501", "Best singles 501", 2, "three-dart average"),
    ]:
        award = make_award("best-" + ("cricket" if fmt == "doubles_cricket" else fmt.replace("_", "-")),
                           title, fall[fmt], average, unit, lambda p: f"{p['legs']} legs",
                           precision=precision, minimum=MIN_LEGS)
        ranking = sorted((n for n, p in fall[fmt].items() if p["legs"] >= MIN_LEGS and average(p) is not None),
                         key=lambda n: (-average(fall[fmt][n]), n))
        award["ranking"] = [
            {"name": n, "rank": 1 + sum(average(fall[fmt][other]) > average(fall[fmt][n]) for other in ranking),
             "value": f"{average(fall[fmt][n]):.{precision}f}", "legs": fall[fmt][n]["legs"]}
            for n in ranking[:3]
        ]
        headlines.append(award)

    def highest_mark_round(p):
        return next((m for m in range(9, 4, -1) if (p.get(f"em{m}") or 0) > 0), None)

    scoring = [
        make_award("highest-out", "Highest out", fall["all_01"], lambda p: p.get("high_double_out"),
                   "point checkout", lambda p: "Singles & doubles 501"),
        make_award("highest-cricket-round", "Highest cricket round", fall["doubles_cricket"], highest_mark_round,
                   "marks in one round", lambda p: "Doubles cricket"),
        make_award("most-five-mark-rounds", "Most 5+ mark rounds", fall["doubles_cricket"], lambda p: p["m5"],
                   "rounds of 5+ marks", lambda p: f"{p['em5']} five-mark rounds; {p['em7']} seven-mark round"),
        make_award("most-180s", "Most 180 turns", fall["all_01"], lambda p: p.get("ton80") or 0,
                   "180 turn", lambda p: "Singles & doubles 501"),
    ]
    improvements = []
    for fmt, key, title, unit in [
        ("singles_501", "most-improved-501", "Most improved singles 501", "three-dart average"),
        ("doubles_cricket", "most-improved-cricket", "Most improved cricket", "marks per round"),
        ("doubles_501", "most-improved-doubles-501", "Most improved doubles 501", "three-dart average"),
    ]:
        rows = {n: p for n, p in comparisons(spring[fmt], fall[fmt]).items() if p["change"] > 0}
        award = make_award(key, title, rows, lambda p: p["change"], unit,
                           lambda p: f"{p['before']:.2f} → {p['after']:.2f} · Spring → Fall",
                           precision=2, signed=True)
        award["statistics"] = {n: rows[n] for n in award["recipients"]}
        improvements.append(award)
    out_gains = {
        n: {"before": spring["all_01"][n]["high_double_out"], "after": p["high_double_out"], "legs": p["legs"]}
        for n, p in fall["all_01"].items()
        if n in spring["all_01"] and p.get("high_double_out") and spring["all_01"][n].get("high_double_out")
        and p["high_double_out"] > spring["all_01"][n]["high_double_out"]
    }
    improvements.append(make_award("high-out-improvement", "Largest high-out increase", out_gains,
                                   lambda p: p["after"] - p["before"], "checkout points",
                                   lambda p: f"{p['before']} → {p['after']} · Spring → Fall", signed=True))

    win_rates = []
    for fmt, key, title in [
        ("doubles_501", "doubles-win-percentage", "Doubles 501 win percentage"),
        ("doubles_cricket", "cricket-win-percentage", "Cricket win percentage"),
        ("singles_501", "singles-win-percentage", "Singles 501 win percentage"),
    ]:
        award = make_award(key, title, fall[fmt], lambda p: 100 * p["wins"] / p["legs"],
                           "legs won", lambda p: f"{p['wins']} / {p['legs']} legs",
                           precision=1, minimum=MIN_LEGS)
        award["value"] += "%"
        award["statistics"] = {n: {"wins": fall[fmt][n]["wins"], "played": fall[fmt][n]["legs"]}
                               for n in award["recipients"]}
        win_rates.append(award)
    sets = make_award("set-win-percentage", "Overall set win percentage", fall["all_01"],
                      lambda p: 100 * p["all_set_wins"] / p["all_sets"] if p["all_sets"] >= MIN_LEGS else None,
                      "sets won", lambda p: f"{p['all_set_wins']} / {p['all_sets']} sets · All formats", precision=1)
    sets["value"] += "%"
    sets["statistics"] = {n: {"wins": fall["all_01"][n]["all_set_wins"], "played": fall["all_01"][n]["all_sets"]}
                          for n in sets["recipients"]}
    win_rates.append(sets)

    other = [
        make_award("fastest-leg", "Fastest singles 501 leg", fall["singles_501"],
                   lambda p: p["best_leg"] if 0 < (p.get("best_leg") or 0) < 99999 else None,
                   "darts", lambda p: "Singles 501", lowest=True),
        make_award("checkout-percentage", "Highest checkout percentage", fall["all_01"],
                   lambda p: 100 * p["cod"] / p["coo"] if (p.get("coo") or 0) >= 30 else None,
                   "successful checkouts", lambda p: f"{p['cod']} / {p['coo']} opportunities", precision=1),
        make_award("most-appearances", "Most match appearances", fall["all_01"], lambda p: p["all_matches"],
                   f"of {team_matches} matches", lambda p: "Fall 2026"),
    ]
    other[1]["value"] += "%"
    sections = [
        {"id": "scoring-achievements", "title": "High outs & scoring", "awards": scoring},
        {"id": "most-improved", "title": "Most improved", "awards": improvements},
        {"id": "win-percentages", "title": "Win percentages", "awards": win_rates},
        {"id": "other-statistics", "title": "Other statistics", "awards": other},
    ]
    all_awards = headlines + [award for section in sections for award in section["awards"]]
    players = []
    for member in sorted(source["fall_2026"]["team_roster"]["players"], key=lambda p: p["competitor_name"]):
        name = member["competitor_name"]
        current = any(name in rows for rows in fall.values())
        period = "Fall 2026" if current else "Spring 2026"
        # Preserve each roster member's source season, including missing Fall data.
        singles = (fall if current else spring)["singles_501"].get(name)
        recognitions = [{"id": a["id"], "title": a["title"], "value": a["value"]}
                        for a in all_awards if name in a["recipients"]][:2]
        stats = {"fall_recorded": current}
        if not current and singles:
            recognitions = [{"id": None, "title": "Spring singles 501 best leg", "value": f"{singles['best_leg']} darts"}]
            stats.update({"spring_best_leg": singles["best_leg"], "spring_matches": spring["all_01"][name]["all_matches"]})
        role = {"captain": "Captain", "co_captain": "Co-captain"}.get(member["team_role"], "")
        players.append({"id": slug(name), "name": name, "role": role, "period": period,
                        "recognitions": recognitions, "statistics": stats})
    return {"season": "Fall 2026", "comparison_season": "Spring 2026", "through": "2026-12-08",
            "minimum_legs": MIN_LEGS, "team_matches": team_matches,
            "headlines": headlines, "sections": sections, "players": players}


def render_award(award, headline=False):
    key = award["id"]
    recipients = '<span class="name-divider"> &amp; </span>'.join(
        f'<a href="#{slug(n)}">{escape(n)}</a>' for n in award["recipients"])
    ranking = ""
    if headline:
        items = "".join(
            f'<li><span class="rank">{r["rank"]}</span><a href="#{slug(r["name"])}">{escape(r["name"])}</a><strong>{r["value"]}</strong><span class="rank-legs">{r["legs"]} legs</span></li>'
            for r in award["ranking"] if r["name"] not in award["recipients"])
        ranking = f'<ol class="ranking" aria-label="Other leading players">{items}</ol>'
    return f'''<article class="award-card{' headline-card' if headline else ''}" id="{key}" aria-labelledby="{key}-title">
          <h3 id="{key}-title">{escape(award['title'])}</h3>
          <p class="recipients">{recipients}</p>
          <div class="award-result"><strong>{escape(award['value'])}</strong><span>{escape(award['unit'])}</span></div>
          <p class="award-detail">{escape(award['detail'])}</p>
          {ranking}
        </article>'''


def render_player(player):
    items = []
    for recognition in player["recognitions"]:
        title = escape(recognition["title"])
        if recognition["id"]:
            title = f'<a href="#{recognition["id"]}">{title}</a>'
        items.append(f'<li>{title}<strong>{escape(recognition["value"])}</strong></li>')
    role = f'<span class="player-role">{escape(player["role"])}</span>' if player["role"] else ""
    return f'''<tr class="player-row" id="{player['id']}">
          <th scope="row"><a href="index.html?player={quote(player['name'])}">{escape(player['name'])}</a>{role}<span class="period-label">{player['period']}</span></th>
          <td><ul class="summary-recognitions">{''.join(items)}</ul></td>
        </tr>'''


def render_page(data):
    sections = "\n".join(
        f'''<section class="awards-section" id="{s['id']}" aria-labelledby="{s['id']}-title">
        <h2 id="{s['id']}-title">{escape(s['title'])}</h2>
        <div class="awards-grid">{''.join(render_award(a) for a in s['awards'])}</div>
      </section>'''
        for s in data["sections"])
    page = Template((ROOT / "templates" / "awards.html").read_text()).substitute(
        headlines="\n".join(render_award(a, True) for a in data["headlines"]),
        sections=sections, players="\n".join(render_player(p) for p in data["players"]),
        player_count=len(data["players"]), matches=data["team_matches"])
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if generated files are out of date")
    args = parser.parse_args()
    data = build_data(json.loads((ROOT / "dartconnect_data_2026.json").read_text()))
    for filename, content in {"awards_2026.json": json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                              "awards.html": render_page(data)}.items():
        path = ROOT / filename
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f"{filename} is out of date. Run python3 scripts/build_awards.py")
        else:
            path.write_text(content)
    print("Verified generated awards files." if args.check else "Built awards.html and awards_2026.json.")


if __name__ == "__main__":
    main()
