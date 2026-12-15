"""Verify award ordering, selection, evidence, and static page integrity."""

import copy
import json
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_awards import average, build_data, improvement_leaders, render_page


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.references, self.players = [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in ("a", "link", "img", "script"):
            self.references.append(attrs.get("href") or attrs.get("src"))
        if tag == "tr" and "player-row" in attrs.get("class", "").split():
            self.players.append(attrs["id"])


class AwardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads((ROOT / "dartconnect_data_2026.json").read_text())
        cls.data = build_data(cls.source)
        cls.players = {p["name"]: p for p in cls.data["players"]}
        cls.awards = {a["id"]: a for a in cls.data["headlines"] + [a for s in cls.data["sections"] for a in s["awards"]]}

    def test_format_leaders_precede_scoring_improvement_and_win_rates(self):
        self.assertEqual([a["id"] for a in self.data["headlines"]],
                         ["best-doubles-501", "best-cricket", "best-singles-501"])
        self.assertEqual([s["id"] for s in self.data["sections"]],
                         ["scoring-achievements", "most-improved", "win-percentages", "other-statistics"])
        html = render_page(self.data)
        sections = ["format-leaders", "scoring-achievements", "most-improved", "win-percentages", "other-statistics", "player-summary"]
        positions = [html.index(f'<section class="awards-section{" format-section" if i == 0 else ""}" id="{key}"') for i, key in enumerate(sections)]
        self.assertEqual(positions, sorted(positions))

    def test_top_format_players_use_average_in_the_correct_format(self):
        for key, name, value in [("best-doubles-501", "Jason Noseworthy", "44.07"),
                                 ("best-cricket", "Jason Noseworthy", "1.882"),
                                 ("best-singles-501", "Dennis Martino", "45.78")]:
            award = self.awards[key]
            self.assertEqual(award["recipients"], [name])
            self.assertEqual(award["value"], value)
            self.assertEqual(len(award["ranking"]), 3)
            self.assertTrue(all(p["legs"] >= 5 for p in award["ranking"]))
        cricket = self.awards["best-cricket"]["ranking"]
        self.assertEqual(cricket[1]["value"], "1.878")

    def test_highest_out_and_highest_cricket_round_keep_ties(self):
        self.assertEqual(self.awards["highest-out"]["recipients"], ["Dennis Martino", "Paul Hebert"])
        self.assertEqual(self.awards["highest-out"]["value"], "79")
        self.assertEqual(self.awards["highest-cricket-round"]["recipients"], ["Dennis Martino", "Jason Noseworthy", "Steve Packard"])
        self.assertEqual(self.awards["highest-cricket-round"]["value"], "7")
        self.assertEqual(self.awards["most-180s"]["recipients"], ["Jason Noseworthy"])
        self.assertEqual(self.awards["most-180s"]["value"], "1")

    def test_improvement_uses_unrounded_values_and_two_seasons(self):
        award = self.awards["most-improved-501"]
        cory = award["statistics"]["Cory Garms"]
        self.assertEqual(award["value"], "+8.46")
        self.assertEqual((cory["spring_legs"], cory["fall_legs"]), (29, 31))
        for season, key in [("spring_2026", "before"), ("fall_2026", "after")]:
            row = next(p for p in self.source[season]["team_stats_singles_501"] if p["last_name"] == "Garms")
            self.assertAlmostEqual(cory[key], 3 * row["points_scored"] / row["darts_thrown"])
        neil = self.awards["most-improved-cricket"]["statistics"]["Neil Mulcahy"]
        self.assertAlmostEqual(neil["change"], neil["after"] - neil["before"])
        self.assertEqual(self.awards["most-improved-cricket"]["value"], "+0.16")
        self.assertEqual(self.awards["most-improved-doubles-501"]["recipients"], ["Robert Tanner"])

    def test_improvement_eligibility_and_ties(self):
        def row(points, legs=5, darts=30):
            return {"points_scored": points, "darts_thrown": darts, "legs": legs}
        spring = {"A": row(300), "B": row(300), "Small sample": row(10, 1), "No darts": row(100, darts=0)}
        fall = {"A": row(400), "B": row(400), "Small sample": row(900, 1), "New player": row(900), "No darts": row(900)}
        self.assertEqual(improvement_leaders(spring, fall), ["A", "B"])
        self.assertEqual(improvement_leaders({"A": row(400)}, {"A": row(300)}), [])
        self.assertIsNone(average(None))
        self.assertIsNone(average(row(0, darts=0)))

    def test_win_percentages_use_legs_and_sets_without_double_counting(self):
        for key, recipients, wins, played, value in [
            ("doubles-win-percentage", ["Matt Avella", "Robert Tanner"], 6, 9, "66.7%"),
            ("cricket-win-percentage", ["Matt Avella"], 9, 14, "64.3%"),
            ("singles-win-percentage", ["Jason Noseworthy"], 20, 32, "62.5%"),
            ("set-win-percentage", ["Jason Noseworthy"], 24, 37, "64.9%"),
        ]:
            award = self.awards[key]
            self.assertEqual(award["recipients"], recipients)
            self.assertEqual(award["value"], value)
            for name in recipients:
                self.assertEqual(award["statistics"][name], {"wins": wins, "played": played})

    def test_cricket_rounds_are_not_double_counted(self):
        award = self.awards["most-five-mark-rounds"]
        self.assertEqual(award["recipients"], ["Steve Packard"])
        self.assertEqual(award["value"], "7")
        row = next(p for p in self.source["fall_2026"]["team_stats_doubles_cricket"] if p["last_name"] == "Packard")
        self.assertEqual(row["m5"], sum(row[f"em{i}"] for i in range(5, 10)))

    def test_all_ten_rostered_players_have_recognitions_and_correct_seasons(self):
        roster = self.source["fall_2026"]["team_roster"]["players"]
        self.assertEqual({p["competitor_name"] for p in roster}, set(self.players))
        self.assertEqual(len(self.players), 10)
        self.assertEqual(list(self.players), sorted(self.players))
        self.assertTrue(all(p["recognitions"] for p in self.players.values()))
        scott = self.players["Scott Cullinane"]
        self.assertEqual(scott["period"], "Spring 2026")
        self.assertFalse(scott["statistics"]["fall_recorded"])
        self.assertEqual(scott["statistics"]["spring_matches"], 4)
        self.assertEqual(scott["statistics"]["spring_best_leg"], 25)

    def test_scoring_winner_is_calculated_from_the_source(self):
        source = copy.deepcopy(self.source)
        source["fall_2026"]["team_stats_all_01"][0]["high_double_out"] = 170
        data = build_data(source)
        award = data["sections"][0]["awards"][0]
        self.assertEqual(award["recipients"], ["Matt Avella"])
        self.assertEqual(award["value"], "170")

    def test_generated_page_is_current_with_unique_ids_and_valid_local_links(self):
        rendered = render_page(self.data)
        self.assertEqual(rendered, (ROOT / "awards.html").read_text())
        self.assertEqual(self.data, json.loads((ROOT / "awards_2026.json").read_text()))
        parser = PageParser()
        parser.feed(rendered)
        self.assertEqual(len(parser.ids), len(set(parser.ids)))
        self.assertEqual(len(parser.players), 10)
        for ref in parser.references:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                continue
            if url.path:
                self.assertTrue((ROOT / unquote(url.path)).is_file(), ref)
            elif url.fragment:
                self.assertIn(unquote(url.fragment), parser.ids, ref)
        index_parser = PageParser()
        index_parser.feed((ROOT / "index.html").read_text())
        self.assertIn("awards.html", index_parser.references)

    def test_slogans_and_commentary_are_removed(self):
        html = render_page(self.data).lower()
        for phrase in ["one team", "plenty to celebrate", "good darts", "great company", "toast", "whole crew", "maximum man", "one visit at a time", "next round together"]:
            self.assertNotIn(phrase, html)

    def test_public_export_contains_no_account_or_contact_fields(self):
        forbidden = {"email", "member_id", "player_guid", "phone", "address", "profile"}
        def check(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden.intersection(value))
                for child in value.values():
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)
        check(self.data)


if __name__ == "__main__":
    unittest.main()
