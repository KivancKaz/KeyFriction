# KeyFriction v0.652.0

Release of the verified round-53 snapshot (53 development rounds).

## Release compatibility fix

- Make the CSV multiline fixture independent of operating-system newline conversion; assert the documented Python 3.10 CSV NUL limitation separately from newer versions. No runtime change.

## Changes

- Override the right table separator with --right-delimiter ';'. The left table uses --delimiter or the default comma. Also works with --disk.
- Malformed CSV errors include the input side and the physical line where parsing stopped.
- Use --skip-left N and --skip-right M for physical preamble lines before each CSV header. Both comparison engines keep original error line numbers.
- Use --skip-blank to ignore empty CSV records including before headers. Quoted empty fields and embedded blank lines are preserved.
- BOM-marked UTF-16 CSVs work on either side alongside UTF-8. Byte order is detected per file. UTF-32 is rejected explicitly.
- Malformed UTF input triggers a second streaming scan to identify the zero-based byte offset in the file. Keep the input unchanged during the scan.
- Headers containing NUL now report possible BOM-less UTF-16 or binary data. No byte order is guessed.
- Duplicate headers report both one-based file positions. Missing keys report requested key positions without printing column names.
- Missing keys suggest up to five file positions matching after trim, case folding and NFC. Suggestions never change the join.
- Use --strict-headers to reject distinct headers colliding after trim, Unicode case folding and NFC. Default exact matching remains unchanged.
- Empty header records have a dedicated error. Strict header mode rejects whitespace-only names with column positions.
- Use --require-data to report empty_left or empty_right and exit 1 for header-only tables. Quoted empty keys still count as data.
- Set --min-matched-left N to require N matched left rows per scenario. Duplicate right rows cannot inflate the count. Violations include matched_left_shortfall.
- Compare gained_matched_left and lost_matched_left against exact matching. These are left rows, independent of right-side multiplicity.
- Use --preserve-matches to fail if any previously matched left row loses its match, even if aggregate coverage grows.
- last_step compares each scenario with the same rules minus its final rule, including grid mode. It reports signed changes to matched rows, lost original matches and pairs.
- Combine --summary and --risk-reasons for loss_steps, sorted by additional lost left matches. Overlapping grid contexts remain separate.
- Coverage includes retention_rate among originally matched rows and recovery_rate among originally unmatched rows including skipped keys. Empty denominators produce null.
- Use --min-retention-pct N to require an integer percentage of exact left matches, rounded up to whole rows.
- With --show-keys, first_left_steps traces changes to the first sampled left key in each example. Keep this option off for sensitive data.
- With --show-keys, first_right_steps and first_equal_step trace the first sampled pair. Step zero means an existing match.
- With --show-keys, new_match identifies two distinct sampled keys and the first rule step that actually joined them.
- With --show-keys, converged_columns identifies the one-based key position and first rule step making each differing column equal in the new sample match.
- Summary with --risk-reasons includes rule_effects comparing each available rule context against the same context without that rule. Use --all for the full grid.
- With --all --summary --risk-reasons, pair_effects lists nonzero two-rule contrasts. Each equals the joint result minus both single results plus baseline. Other rules are off.
- Use --order-check with at least two rules to compare the full pipeline with its reverse. Differences are reverse minus forward. The reverse is evaluated on the same snapshot.
- With --order-check, reverse_order.impactful_swaps lists adjacent swaps that change reported metrics. Index is zero-based. Each additional order requires another evaluation.
- Order swaps now include changes in duplicate groups and many-to-many groups, with before and after cardinality across valid keys.
- With --cardinality, uniqueness_changes reports sides losing or regaining uniqueness against exact valid keys. Summary uses the full pipeline.
- --preserve-unique left|right|both fails on loss of baseline uniqueness in any evaluated scenario. Pre-existing duplicates alone do not fail.
- With --summary --cardinality, uniqueness_steps lists each loss or restoration relative to the immediate rule prefix, including grid contexts.
- --join-sizes and --join-limit right_anti=N include unmatched right rows, retaining invalid keys. Python callers can use join_sizes(row, include_right_anti=True).
- CLI join sizes now include right_semi. --join-limit right_semi=N checks matched right rows without left-side multiplication.
- --min-right-coverage PCT checks every scenario against all right rows including skipped keys. Empty tables require zero matches. Shortfalls count rows.
- --min-valid-rows N checks both sides for at least N rows with usable keys per scenario, including unmatched valid rows.
- --coverage now measures right_all_rate and right_valid_rate. --summary includes baseline and final coverage. Empty denominators yield null.
- Summary coverage.lows gives the minimum defined value and its rules for each coverage rate. Ties prefer shorter rule sequences.
- Coverage expansion records extra inner rows and multiplication factor per matched source row on both sides. The factor is null with no matches.
- --max-expansion bounds inner pairs per matched row on both sides with exact decimal comparison. Violations count excess output rows.
- Summary coverage.peak_expansion identifies the highest multiplication per side by exact ratio, breaking ties by rule count then name.
- Summary coverage.expansion_steps lists changes in excess output rows against each immediate prefix. Both sides are measured independently.
- Coverage unmatched_changes separates changes in valid unmatched rows and skipped rows for each evaluated prefix and side.
- Right-side gains, losses, recovery and retention now distinguish turnover from net changes compared with exact matches.
- --preserve-right-matches fails on any lost originally matched right row even if new matches offset the loss.
- --min-right-retention-pct PCT checks retention of original right matches. Newly matched rows cannot compensate for losses. The required count rounds up.
- Retention gates report retention_checks per scenario and side, with the original, required and retained counts plus the shortfall and verdict.
- Retention reports identify passing-to-failing transitions along evaluated transformation prefixes.
- Summary reports the worst retention check per configured side, preferring the shortest transformation path when shortfalls tie.
- Retention checks include signed margin and a closest-retention summary that identifies the tightest threshold even when all scenarios pass.
- Retention summary reports tested, passed and failed scenario counts jointly and per configured side.
- Retention gates can combine independent absolute row floors with percentage thresholds on either side.
- Add a minimum matched-right row gate independent of pair counts and existing left or retention limits.
- Summary includes both sides' minimum and maximum matched-row counts with shortest witnessing transformation paths.

## Verification

- 1251 tests passed again on the release snapshot.
- Original local snapshot: `356b41ed287cb0413f1f7e9eb99499d51582100e`.
- MIT license.
