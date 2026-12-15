# Arrowsmiths Season Honors

Implemented in `awards.html`. Scope: Fall 2026, with Spring → Fall comparisons for improvement. Display names, award titles, results, and statistical context; omit slogans and promotional commentary.

## Page order

1. **Format leaders:** doubles 501, cricket, singles 501, in that order. Show the winner and next two leading players by average, with leg counts.
2. **High outs & scoring:** highest out, highest cricket round, most rounds of 5+ marks, most 180 turns.
3. **Most improved:** singles 501 average, cricket MPR, doubles 501 average, highest out.
4. **Win percentages:** doubles 501 legs, cricket legs, singles 501 legs, overall sets.
5. **Other statistics:** fastest singles leg, checkout percentage, match appearances.
6. **Player summary:** all ten Fall roster members, with names linked to their dashboard statistics. Scott's best Spring singles leg is labeled Spring 2026.
7. **Selection criteria:** expandable methodology and source links.

## Selection rules

- Use the saved DartConnect results through December 8, 2026.
- Average and format win percentage awards require five legs in the relevant format. Improvement requires five legs in both seasons.
- Calculate averages as three times points or marks divided by darts thrown. Compare unrounded results before formatting. Show cricket averages to three decimals.
- Compare singles 501 and doubles 501 independently. Improvement uses the same format in both seasons.
- Highest out and 180 turns include singles and doubles 501. One-off achievements have no minimum-leg threshold.
- Cricket exact-mark counters determine the highest recorded round. The `m5` field already includes rounds counted in `m7` and `m9`; do not add cumulative counters together.
- Format win percentages use legs won / legs played. Overall set win percentage uses sets won / sets played, with a five-set minimum. Do not label these as team match win percentages or sum repeated overall set totals across formats.
- Checkout percentage uses successful checkouts / recorded opportunities, with a 30-opportunity minimum.
- Doubles wins are shared with partners. Preserve all exact ties.
- Highest-out improvement compares positive recorded outs in both seasons. Fastest leg excludes missing values and the `99999` placeholder.
- Missing Fall records remain unrecorded. Scott's summary uses his Spring results, not invented Fall statistics.

## Implementation

The standard-library generator `scripts/build_awards.py` writes static HTML and a public awards-only JSON export. The page works without runtime data requests or JavaScript; JavaScript supplies the print shortcut and expands criteria during printing. Relative links support GitHub Pages under `/arrowsmiths/`.

Run `python3 scripts/build_awards.py --check` and `python3 -m unittest discover -s tests` after rebuilding. Verify desktop, mobile, and print layouts after layout changes.
