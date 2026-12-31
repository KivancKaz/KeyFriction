"""Measure how changing equality changes a two-table inner join."""
import argparse
import json
import sys
import csv
import re
import unicodedata
from bisect import insort
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from itertools import chain, combinations, groupby
from pathlib import Path
from operator import itemgetter
from tempfile import TemporaryDirectory

__version__ = "0.651.0"


def _keys(path, columns, delimiter, audit=None, label=None):
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("Choose distinct columns")
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(rows, [])
        if len(set(header)) != len(header) or not set(columns) <= set(header):
            raise ValueError("Missing or duplicate headers")
        indexes = [header.index(k) for k in columns]
        for number, row in enumerate(rows, 1):
            if len(row) != len(header):
                raise ValueError(f"Uneven row ending at line {rows.line_num}")
            if audit:
                for column, index in zip(columns, indexes):
                    audit.check(row[index], side=label, record=number, column=column)
            yield tuple(row[i] for i in indexes)


def read(path, columns, delimiter=",", *, audit=None, label=None):
    return Counter(_keys(path, columns, delimiter, audit, label))


def transform(value, rules):
    for rule in rules:
        if rule == "trim":
            value = value.strip()
        elif rule == "spaces":
            value = re.sub(r"\s+", " ", value)
        elif rule == "fold":
            value = value.casefold()
        elif rule in ("nfc", "nfkc"):
            value = unicodedata.normalize(rule.upper(), value)
        elif rule == "zeros":
            if value.isascii() and value.isdigit():
                value = value.lstrip("0") or "0"
        else:
            raise ValueError("Unknown rule")
    return value


def group(counts, rules):
    rules = tuple(rules)
    groups = defaultdict(Counter)
    for key, count in counts.items():
        normalized = tuple(transform(x, rules) for x in key)
        if all(normalized):
            groups[normalized][key] = count
    return groups


def pairs(left, right, rules):
    rules = tuple(rules)
    a, b = group(left, rules), group(right, rules)
    return sum(a[k].total() * b[k].total() for k in a.keys() & b.keys())


def _sample(values, key, limit, order=None):
    insort(values, key, key=order)
    if len(values) > limit:
        values.pop()


GROUP_METRICS = ("left_only", "right_only", "left_duplicates", "right_duplicates",
                 "left_frequency", "right_frequency", "group_pairs")


def _measure(stats, left, right):
    """Count valid key groups including one-sided rows, before dropping nonmatches."""
    stats["left_only"] += left if not right else 0
    stats["right_only"] += right if not left else 0
    stats["left_duplicates"] += int(left > 1)
    stats["right_duplicates"] += int(right > 1)
    stats["left_frequency"] = max(stats["left_frequency"], left)
    stats["right_frequency"] = max(stats["right_frequency"], right)
    stats["group_pairs"] = max(stats["group_pairs"], left * right)


def _summary(groups, rules, reveal, limit):
    """Reduce one normalized group at a time, one record per original key."""
    total = matched = ambiguous = gained = changed = 0
    fanout = new_fanout = skipped_left = skipped_right = 0
    stats = dict.fromkeys(GROUP_METRICS, 0)
    many_groups = many_pairs = 0
    examples = []
    for valid, variants in groups:
        left = right = lvar = rvar = same = already_many = 0
        lkeys, rkeys = [], []
        for key, x, y in variants:
            left += x
            right += y
            lvar += x > 0
            rvar += y > 0
            same += x * y
            if y > 1:
                already_many += x
            if reveal and limit and valid:
                if x:
                    _sample(lkeys, key, 3)
                if y:
                    _sample(rkeys, key, 3)
        if not valid:
            skipped_left += left
            skipped_right += right
            continue
        _measure(stats, left, right)
        if not left or not right:
            continue
        n = left * right
        if left > 1 and right > 1:
            many_groups += 1
            many_pairs += n
        total += n
        matched += left
        gained += n - same
        if right > 1:
            fanout += left
            new_fanout += left - already_many
        if lvar > 1 or rvar > 1:
            ambiguous += n - same
        if n > same:
            changed += 1
            if limit:
                item = dict(left_rows=left, right_rows=right, left_variants=lvar,
                            right_variants=rvar, new_pairs=n-same)
                if reveal:
                    item.update(left=lkeys, right=rkeys)
                # Compute the stable tie-breaker once per contender.
                rank = (same - n, str(item))
                _sample(examples, (rank, item), limit, itemgetter(0))
    return dict(**stats, rules=list(rules), pairs=total, matched_left=matched,
                new_pairs=gained, ambiguous_new_pairs=ambiguous,
                many_to_many_groups=many_groups, many_to_many_pairs=many_pairs,
                fanout_left=fanout, new_fanout_left=new_fanout,
                skipped_left=skipped_left, skipped_right=skipped_right,
                changed_groups=changed, examples=[item for _, item in examples])


def _exact(records):
    # A distinct original key is already a complete baseline group.
    stats = dict.fromkeys(GROUP_METRICS, 0)
    many_groups = many_pairs = 0
    matched = pairs = fanout = skip_l = skip_r = 0
    for key, x, y in records:
        if not all(key):
            skip_l += x
            skip_r += y
            continue
        _measure(stats, x, y)
        if y:
            if x > 1 and y > 1:
                many_groups += 1
                many_pairs += x * y
            pairs += x * y
            matched += x
            if y > 1:
                fanout += x
    return dict(**stats, rules=[], pairs=pairs, matched_left=matched, new_pairs=0,
                ambiguous_new_pairs=0, many_to_many_groups=many_groups,
                many_to_many_pairs=many_pairs, fanout_left=fanout, new_fanout_left=0,
                skipped_left=skip_l, skipped_right=skip_r, changed_groups=0, examples=[])


def _records(left, right):
    for key, count in left.items():
        yield key, count, right.get(key, 0)
    for key, count in right.items():
        if key not in left:
            yield key, 0, count


def _normalize(key, rules, protected):
    return tuple(value if i in protected else transform(value, rules)
                 for i, value in enumerate(key))


def _memory_groups(left, right, rules, protected=()):
    grouped = defaultdict(list)
    for record in _records(left, right):
        normalized = _normalize(record[0], rules, protected)
        grouped[normalized if all(normalized) else None].append(record)
    for key, variants in grouped.items():
        yield key is not None, variants


def report(left, right, rules, reveal=False, limit=5, *, protected=()):
    rules = tuple(rules)
    if not rules:
        return _exact(_records(left, right))
    return _summary(_memory_groups(left, right, rules, protected), rules, reveal, limit)


def _series(run, rules, grid):
    rules = tuple(rules)
    choices = (chain.from_iterable(combinations(rules, n) for n in range(len(rules)+1))
               if grid else (rules[:n] for n in range(len(rules)+1)))
    rows = []
    for subset in choices:
        row = run(subset)
        baseline = rows[0]["pairs"] if rows else row["pairs"]
        row["lost_exact_pairs"] = baseline - row["pairs"] + row["new_pairs"]
        rows.append(row)
    if grid:
        def costs(r):
            return (-r["matched_left"], r["ambiguous_new_pairs"], r["lost_exact_pairs"],
                    len(r["rules"]), r["new_fanout_left"])

        for row in rows:
            row["frontier"] = not any(
                costs(other) != costs(row) and all(a <= b for a, b in zip(costs(other), costs(row)))
                for other in rows
            )
    return rows


def compare(left, right, rules, reveal=False, limit=5, *, protected=()):
    return _series(lambda subset: report(left, right, subset, reveal, limit, protected=protected), rules, False)


RULES = ("trim", "nfkc", "fold", "zeros", "nfc", "spaces")


def scenarios(left, right, rules, reveal=False, limit=5, *, protected=()):
    return _series(lambda subset: report(left, right, subset, reveal, limit, protected=protected), rules, True)


def _load(db, path, columns, delimiter, side, audit=None):
    counts = (1, 0) if side == 0 else (0, 1)
    rows = ((json.dumps(key), *counts) for key in _keys(path, columns, delimiter, audit, ("left", "right")[side]))
    db.executemany("""INSERT INTO counts VALUES (?, ?, ?)
        ON CONFLICT(raw) DO UPDATE SET l=l+excluded.l, r=r+excluded.r""", rows)


def _disk_groups(db, rules, protected=()):
    # Store tuple boundaries losslessly, including embedded separators and NUL.
    # An empty string cannot be a serialized tuple, so marks excluded rows.
    def normalized_rows():
        for raw, x, y in db.execute("SELECT raw, l, r FROM counts"):
            norm = _normalize(json.loads(raw), rules, protected)
            yield json.dumps(norm) if all(norm) else "", raw, x, y

    db.execute("DELETE FROM stage")
    db.executemany("INSERT INTO stage VALUES (?, ?, ?, ?)", normalized_rows())
    stream = db.execute("SELECT norm, raw, l, r FROM stage ORDER BY norm, raw")
    for norm, group_rows in groupby(stream, lambda row: row[0]):
        yield bool(norm), ((tuple(json.loads(raw)), x, y) for _, raw, x, y in group_rows)


def disk_compare(left, right, left_key, right_key, rules, delimiter=",",
                 grid=False, reveal=False, limit=5, *, protected=(), audit=None):
    """Read each CSV once. Keep counts and the current scenario on disk."""
    try:
        import sqlite3
    except ImportError as exc:
        raise ValueError("--disk requires the Python sqlite3 module") from exc
    if len(left_key) != len(right_key):
        raise ValueError("Key lengths must agree")
    try:
        with TemporaryDirectory(prefix="keyfriction-") as tmp, closing(
                sqlite3.connect(Path(tmp) / "keys.sqlite")) as db:
            db.execute("PRAGMA cache_size=-4096")
            db.execute("PRAGMA mmap_size=0")
            db.execute("CREATE TABLE counts(raw TEXT PRIMARY KEY,l INTEGER,r INTEGER) WITHOUT ROWID")
            db.execute("""CREATE TABLE stage(norm TEXT,raw TEXT,l INTEGER,r INTEGER,
                          PRIMARY KEY(norm,raw)) WITHOUT ROWID""")
            _load(db, left, left_key, delimiter, 0, audit)
            _load(db, right, right_key, delimiter, 1, audit)
            db.commit()

            def run(subset):
                if not subset:
                    rows = db.execute("SELECT raw, l, r FROM counts")
                    return _exact((json.loads(raw), x, y) for raw, x, y in rows)
                result = _summary(_disk_groups(db, subset, protected), subset, reveal, limit)
                db.commit()
                return result

            return _series(run, rules, grid)
    except sqlite3.Error as exc:
        raise ValueError(f"Temporary SQLite storage: {exc}") from exc


def _write_outputs(report, destination, *, compact=False):
    """Reserve every new name before writing. Remove our files on failure."""
    with ExitStack() as rollback:
        with ExitStack() as streams:
            def create(path):
                stream = streams.enter_context(path.open("x", encoding="utf-8", newline="\n"))
                rollback.callback(path.unlink, missing_ok=True)
                return stream

            output = sys.stdout if destination == "-" else create(Path(destination))
            json.dump(report, output, indent=None if compact else 2, ensure_ascii=True,
                      separators=(",", ":") if compact else None)
            output.write("\n")
            output.flush()
        rollback.pop_all()


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("Expected a nonnegative limit")
    return number


def coverage(row):
    matched = row["matched_left"]
    valid = matched + row["left_only"]
    total = valid + row["skipped_left"]
    return dict(left_rows=total, valid_rows=valid, all_rate=matched / total if total else None,
                valid_rate=matched / valid if valid else None)


def delta(current, reference):
    return {k: current[k] - reference[k]
            for k in ("pairs", "matched_left", "ambiguous_new_pairs", "fanout_left")}


def annotate_steps(rows):
    index = {tuple(row["rules"]): row for row in rows}
    for rules, row in index.items():
        row["step_delta"] = (dict(rule=rules[-1], **delta(row, index[rules[:-1]]))
                             if rules else None)


def cardinality(row):
    left = "many" if row["left_duplicates"] else "one"
    right = "many" if row["right_duplicates"] else "one"
    return left + "-to-" + right


def shortlist(row, baseline):
    return (row["matched_left"] > baseline["matched_left"]
            and not row["ambiguous_new_pairs"] and not row["new_fanout_left"]
            and not row["lost_exact_pairs"])


def risk_reasons(row):
    return [name for name in ("ambiguous_new_pairs", "lost_exact_pairs", "new_fanout_left",
                              "many_to_many_groups", "skipped_left", "skipped_right")
            if row[name] > 0]


def summarize(rows, status):
    return dict(exit_code=status, scenarios=len(rows), baseline_pairs=rows[0]["pairs"],
                max_pairs=max(r["pairs"] for r in rows),
                max_matched_left=max(r["matched_left"] for r in rows),
                risk_scenarios=sum(bool(risk_reasons(r)) for r in rows),
                violations=sorted({k for r in rows for k in r.get("violations", {})}))


METRICS = {
    "mad_new_fanout_left": ("new_fanout_left", "mad"),
    "mad_matched_left": ("matched_left", "mad"),
    "mad_new_pairs": ("new_pairs", "mad"),
    "mad_group_pairs": ("group_pairs", "mad"),
    "mad_left_duplicates": ("left_duplicates", "mad"),
    "mad_changed_groups": ("changed_groups", "mad"),
    "mad_ambiguous_new_pairs": ("ambiguous_new_pairs", "mad"),
    "mad_right_only": ("right_only", "mad"),
    "mad_left_only": ("left_only", "mad"),
    "mad_pairs": ("pairs", "mad"),
    "stdev_new_fanout_left": ("new_fanout_left", "stdev"),
    "stdev_matched_left": ("matched_left", "stdev"),
    "stdev_new_pairs": ("new_pairs", "stdev"),
    "stdev_group_pairs": ("group_pairs", "stdev"),
    "stdev_left_duplicates": ("left_duplicates", "stdev"),
    "stdev_changed_groups": ("changed_groups", "stdev"),
    "stdev_ambiguous_new_pairs": ("ambiguous_new_pairs", "stdev"),
    "stdev_right_only": ("right_only", "stdev"),
    "stdev_left_only": ("left_only", "stdev"),
    "stdev_pairs": ("pairs", "stdev"),
    "count_new_fanout_left": ("new_fanout_left", "count"),
    "count_matched_left": ("matched_left", "count"),
    "count_new_pairs": ("new_pairs", "count"),
    "count_group_pairs": ("group_pairs", "count"),
    "count_left_duplicates": ("left_duplicates", "count"),
    "count_changed_groups": ("changed_groups", "count"),
    "count_ambiguous_new_pairs": ("ambiguous_new_pairs", "count"),
    "count_right_only": ("right_only", "count"),
    "count_left_only": ("left_only", "count"),
    "count_pairs": ("pairs", "count"),
    "mean_pairs": ("pairs", "mean"),
    "mean_left_only": ("left_only", "mean"),
    "mean_right_only": ("right_only", "mean"),
    "mean_ambiguous_new_pairs": ("ambiguous_new_pairs", "mean"),
    "mean_changed_groups": ("changed_groups", "mean"),
    "mean_left_duplicates": ("left_duplicates", "mean"),
    "mean_group_pairs": ("group_pairs", "mean"),
    "mean_new_pairs": ("new_pairs", "mean"),
    "mean_matched_left": ("matched_left", "mean"),
    "mean_new_fanout_left": ("new_fanout_left", "mean"),
    "median_pairs": ("pairs", "median"),
    "median_left_only": ("left_only", "median"),
    "median_right_only": ("right_only", "median"),
    "median_ambiguous_new_pairs": ("ambiguous_new_pairs", "median"),
    "median_changed_groups": ("changed_groups", "median"),
    "median_left_duplicates": ("left_duplicates", "median"),
    "median_group_pairs": ("group_pairs", "median"),
    "median_new_pairs": ("new_pairs", "median"),
    "median_matched_left": ("matched_left", "median"),
    "median_new_fanout_left": ("new_fanout_left", "median"),
    "p90_pairs": ("pairs", "p90"),
    "p90_left_only": ("left_only", "p90"),
    "p90_right_only": ("right_only", "p90"),
    "p90_ambiguous_new_pairs": ("ambiguous_new_pairs", "p90"),
    "p90_changed_groups": ("changed_groups", "p90"),
    "p90_left_duplicates": ("left_duplicates", "p90"),
    "p90_group_pairs": ("group_pairs", "p90"),
    "p90_new_pairs": ("new_pairs", "p90"),
    "p90_matched_left": ("matched_left", "p90"),
    "p90_new_fanout_left": ("new_fanout_left", "p90"),
    "range_pairs": ("pairs", "range"),
    "range_left_only": ("left_only", "range"),
    "range_right_only": ("right_only", "range"),
    "range_ambiguous_new_pairs": ("ambiguous_new_pairs", "range"),
    "range_changed_groups": ("changed_groups", "range"),
    "range_left_duplicates": ("left_duplicates", "range"),
    "range_group_pairs": ("group_pairs", "range"),
    "range_new_pairs": ("new_pairs", "range"),
    "range_matched_left": ("matched_left", "range"),
    "range_new_fanout_left": ("new_fanout_left", "range"),
}


def measure(requested, rows):
    result = {}
    for field in dict.fromkeys(METRICS[m][0] for m in requested):
        values = sorted(metric_values(field, rows))
        for metric in requested:
            source, op = METRICS[metric]
            if source != field:
                continue
            if op == "count":
                result[metric] = len(values)
            elif not values:
                result[metric] = None
            else:
                result[metric] = aggregate(values, op)
    return result


def aggregate(values, op):
    if op == "mean":
        return sum(values) / len(values)
    if op == "median":
        from statistics import median
        return median(values)
    if op == "p90":
        return values[(9 * len(values) - 1) // 10]
    if op == "range":
        return values[-1] - values[0]
    if op == "stdev":
        from statistics import pstdev
        return pstdev(values)
    if op == "mad":
        from statistics import median
        center = median(values)
        return median(abs(x - center) for x in values)
    raise ValueError(op)


def metric_values(field, rows):
    if field == "pairs":
        return (r["pairs"] for r in rows)
    if field == "left_only":
        return (r["left_only"] for r in rows)
    if field == "right_only":
        return (r["right_only"] for r in rows)
    if field == "ambiguous_new_pairs":
        return (r["ambiguous_new_pairs"] for r in rows)
    if field == "changed_groups":
        return (r["changed_groups"] for r in rows)
    if field == "left_duplicates":
        return (r["left_duplicates"] for r in rows)
    if field == "group_pairs":
        return (r["group_pairs"] for r in rows)
    if field == "new_pairs":
        return (r["new_pairs"] for r in rows)
    if field == "matched_left":
        return (r["matched_left"] for r in rows)
    if field == "new_fanout_left":
        return (r["new_fanout_left"] for r in rows)
    raise ValueError(field)


AUDITS = {
    "fullwidth-ascii": lambda x: re.search(r"[\uff01-\uff5e]", x),
    "private-use": lambda x: re.search(r"[\ue000-\uf8ff\U000f0000-\U000ffffd\U00100000-\U0010fffd]", x),
    "join-control": lambda x: re.search(r"[\u200c\u200d]", x),
    "dash-variant": lambda x: re.search(r"[‐‑‒–—−]", x),
    "fraction-id": lambda x: re.search(r"^\d+/\d+\Z", x),
    "percent-id": lambda x: re.search(r"^[+-]?\d+(?:[.,]\d+)?%\Z", x),
    "apostrophe": lambda x: re.search(r"^\x27", x),
    "hex-id": lambda x: re.search(r"(?i)^0x[0-9a-f]+\Z", x),
    "grouped-number": lambda x: re.search(r"^\d{1,3}(?:[, .]\d{3})+\Z", x),
    "signed-id": lambda x: re.search(r"^[+-][0-9]+\Z", x),
    "date-like": lambda x: re.search(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}\Z", x),
    "decimal-id": lambda x: re.search(r"^[+-]?[0-9]+\.0+\Z", x),
    "fold-expansion": lambda x: len(x.casefold()) != len(x),
    "compatibility": lambda x: unicodedata.normalize("NFC", x) != unicodedata.normalize("NFKC", x),
    "long-integer": lambda x: len(x)>15 and x.isascii() and x.isdigit(),
    "multiline": lambda x: "\n" in x or "\r" in x,
    "null-word": lambda x: x.strip().casefold() in {"na", "n/a", "null", "none", "nan"},
    "exponent": lambda x: re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?[eE][+-]?[0-9]+", x),
    "unicode-digit": lambda x: any(c.isdecimal() and not c.isascii() for c in x),
    "leading-zero": lambda x: len(x)>1 and x.isascii() and x.isdigit() and x.startswith("0"),
    "blank": lambda x: not x.strip(),
    "edge-space": lambda x: x.strip() != x,
    "controls": lambda x: any(ord(c) < 32 and ord(c) not in (9, 10, 13) for c in x),
    "soft-hyphen": lambda x: "\u00ad" in x,
    "bidi": lambda x: any(0x202A <= ord(c) <= 0x202E or 0x2066 <= ord(c) <= 0x2069 for c in x),
    "non-nfc": lambda x: unicodedata.normalize("NFC", x) != x,
    "embedded-bom": lambda x: "\ufeff" in x,
    "replacement": lambda x: "\ufffd" in x,
    "zero-width": lambda x: "\u200b" in x,
    "nbsp": lambda x: "\u00a0" in x,
    "tab": lambda x: "\t" in x,
    "double-space": lambda x: "  " in x,
}


ADVICE = {
    "fullwidth-ascii": 'Genişlik farkları eşleşmeyi etkiler. NFKC etkisini ölçün.',
    "private-use": 'Özel karakter yalnız belirli yazı tipinde çalışabilir. Kaynak eşlemesini inceleyin.',
    "join-control": 'Birleştirme işareti yazımı etkiler. Dil gereksinimini doğrulayın.',
    "dash-variant": 'Farklı çizgiler eşleşmeyebilir. Kod noktalarını karşılaştırın.',
    "fraction-id": 'Kesir tarih gibi okunabilir. Metin biçimini koruyun.',
    "percent-id": 'Yüzde dönüşümü ölçeği değiştirir. Birimi doğrulayın.',
    "apostrophe": 'Tablo işareti değere karışabilir. Ham CSV alanını inceleyin.',
    "hex-id": 'Onaltılık önek anlamlı olabilir. Kimlik şemasına bakın.',
    "grouped-number": 'Gruplama yerel ayara bağlıdır. Sayı biçimini doğrulayın.',
    "signed-id": 'İşaret kodun parçası olabilir. Sayıya çevirmeden sözlüğü inceleyin.',
    "date-like": 'Tarih dönüşümü kodu değiştirebilir. Özgün metni kontrol edin.',
    "decimal-id": 'Ondalık ek tablo dönüşümünden kalabilir. Kaynak türüne bakın.',
    "fold-expansion": 'Katlama harf sayısını değiştirebilir. fold sonucunu karşılaştırın.',
    "compatibility": 'Uyumluluk dönüşümü ayrı kodları birleştirebilir. NFC ve NFKC karşılaştırın.',
    "long-integer": 'Uzun sayılar yuvarlanabilir. Kaynağı metin olarak okuyun.',
    "multiline": 'Satır sonu gizli fark yaratır. CSV alıntılamasını inceleyin.',
    "null-word": 'Eksik değer etiketi gerçek kod olabilir. Sözlükle karşılaştırın.',
    "exponent": 'Bilimsel gösterim kimliği bozmuş olabilir. Özgün dışa aktarımı kontrol edin.',
    "unicode-digit": 'Rakamlar farklı alfabelerdendir. Hedef kod standardını doğrulayın.',
    "leading-zero": 'Baştaki sıfır anlamlı olabilir. zeros öncesi çakışmaları inceleyin.',
    "blank": 'Boş değer anahtar dışında kalabilir. Eksik değer politikasını doğrulayın.',
    "edge-space": 'Kenar boşluğu eşleşmeyi engelleyebilir. trim etkisini ölçün.',
    "controls": 'Denetim kodu görüntülemeyi bozabilir. Kaynak kodlamasını doğrulayın.',
    "soft-hyphen": 'Yumuşak tire yalnız satır sonunda görünebilir. Bölünme yerini inceleyin.',
    "bidi": 'Yazı yönü görünümü değiştirir. Çift yönlü dil kullanımını kontrol edin.',
    "non-nfc": 'Aynı görünen harflerin kodları farklı olabilir. NFC sonuçlarını karşılaştırın.',
    "embedded-bom": 'Birleştirilmiş metinden işaret kalmış olabilir. Dosya sınırlarını inceleyin.',
    "replacement": 'Kod çözme sırasında veri kaybolmuş olabilir. Özgün baytları doğru kodlamayla açın.',
    "zero-width": 'Görünmez boşluk metin karşılaştırmasını etkiler. Kaynakta sözcük sınırına bakın.',
    "nbsp": 'Bölünemez boşluk olağan boşluk gibi görünür. Satır kırma amacını kontrol edin.',
    "tab": 'Sekme genişliği uygulamaya göre değişir. Boşluk beklentisini doğrulayın.',
    "double-space": 'Çift boşluk eşleşmeyi veya hizayı değiştirebilir. Tek boşlukla karşılaştırın.',
}


POSITION_RULES = {
    "fullwidth-ascii": None,
    "private-use": None,
    "join-control": None,
    "dash-variant": None,
    "fraction-id": None,
    "percent-id": None,
    "apostrophe": None,
    "hex-id": None,
    "grouped-number": None,
    "signed-id": None,
    "date-like": None,
    "decimal-id": None,
    "fold-expansion": None,
    "compatibility": None,
    "long-integer": None,
    "multiline": '[\\n\\r]',
    "null-word": None,
    "exponent": None,
    "unicode-digit": None,
    "leading-zero": None,
    "blank": None,
    "edge-space": '^\\s+|\\s+$',
    "controls": '[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]',
    "soft-hyphen": '\xad',
    "bidi": '[\\u202a-\\u202e\\u2066-\\u2069]',
    "non-nfc": None,
    "embedded-bom": '\ufeff',
    "replacement": '�',
    "zero-width": '\u200b',
    "nbsp": '\xa0',
    "tab": '\\\t',
    "double-space": '\\ \\ ',
}


def evidence_span(rule, text, match):
    if hasattr(match, "span"):
        return list(match.span())
    pattern = POSITION_RULES[rule]
    if pattern:
        hit = re.search(pattern, text)
        if hit:
            return list(hit.span())
    # A whole-field predicate has no unique offending character.
    return [0, len(text)]


EXAMPLES = {
    "fullwidth-ascii": ('ＡB', 'AB'),
    "private-use": ('x\ue001', 'x1'),
    "join-control": ('a\u200db', 'ab'),
    "dash-variant": ('A−B', 'A-B'),
    "fraction-id": ('3/4', '34'),
    "percent-id": ('10%', '10'),
    "apostrophe": ("'123", '123'),
    "hex-id": ('0xF1', 'F1'),
    "grouped-number": ('1,234', '1234'),
    "signed-id": ('+73', '73'),
    "date-like": ('2026-01-01', '20260101'),
    "decimal-id": ('007.0', '007'),
    "fold-expansion": ('Straße', 'ID42'),
    "compatibility": ('①', 'ID42'),
    "long-integer": ('1234567890123456', 'ID42'),
    "multiline": ('a\nb', 'ID42'),
    "null-word": ('NULL', 'ID42'),
    "exponent": ('1e03', 'ID42'),
    "unicode-digit": ('１２', 'ID42'),
    "leading-zero": ('007', 'ID42'),
    "blank": ('   ', 'ID42'),
    "edge-space": (' A', 'ID42'),
    "controls": ('a\x01b', 'ID42'),
    "soft-hyphen": ('a\xadb', 'ID42'),
    "bidi": ('a\u202eb', 'ID42'),
    "non-nfc": ('é', 'ID42'),
    "embedded-bom": ('a\ufeffb', 'ID42'),
    "replacement": ('a�b', 'ID42'),
    "zero-width": ('a\u200bb', 'ID42'),
    "nbsp": ('a\xa0b', 'ID42'),
    "tab": ('a\tb', 'ID42'),
    "double-space": ('a  b', 'ID42'),
}


def run_example(rule):
    flagged, clean = EXAMPLES[rule]
    check = AUDITS[rule]
    found = check(flagged)
    return dict(rule=rule, flagged=flagged, clean=clean,
                span=evidence_span(rule, flagged, found) if found else None,
                passed=bool(found) and not bool(check(clean)), advice=ADVICE[rule])


class ProfileHelp(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        info = dict(tool=parser.prog, schema=1)
        info["metrics"] = sorted(PROFILE_METRICS)
        info["bounds"] = {k: sorted(v) for k, v in LIMITS.items()}
        info["audit"] = {k: k in PROFILE_WARN for k in sorted(PROFILE_RULES)}
        info["flags"] = sorted(PROFILE_FLAGS)
        print(json.dumps(info, sort_keys=True, indent=2))
        parser.exit()


class CatalogAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        rows = [dict(rule=key, advice=ADVICE[key], example=key in EXAMPLES,
                     positions=key in POSITION_RULES) for key in sorted(AUDITS)]
        print(json.dumps(rows, indent=2, ensure_ascii=True))
        parser.exit()


class SelfTestAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        failed = [key for key in sorted(AUDITS)
                  if key not in EXAMPLES or not run_example(key)["passed"]]
        print(json.dumps(dict(tool=parser.prog, version=__version__,
                              tested=len(AUDITS), failed=failed)))
        parser.exit(int(bool(failed)))


class ExampleAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        result = run_example(values)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        parser.exit(0 if result["passed"] else 1)


class Audit:
    """Count all matches and bound detailed evidence per rule."""
    def __init__(self, selected, explain=False, positions=False):
        self.positions = positions
        self.explain = explain
        self.rules = dict.fromkeys(AUDITS if "all" in selected else selected)
        self.counts = Counter()
        self.examples = {}

    def check(self, x, **location):
        for rule in self.rules:
            if match := AUDITS[rule](x):
                self.counts[rule] += 1
                if self.counts[rule] <= 10:
                    item = location.copy()
                    if self.positions and rule in POSITION_RULES:
                        item["span"] = evidence_span(rule, x, match)
                    self.examples.setdefault(rule, []).append(item)

    def report(self, summary):
        data = dict(counts={rule: self.counts[rule] for rule in self.rules})
        if not summary:
            data["examples"] = self.examples
        if self.explain:
            data["advice"] = {k: ADVICE[k] for k in self.counts if k in ADVICE}
        return data


LIMITS = {
    "drift": ['count_ambiguous_new_pairs', 'count_changed_groups', 'count_group_pairs', 'count_left_duplicates', 'count_left_only', 'count_matched_left', 'count_new_fanout_left', 'count_new_pairs', 'count_pairs', 'count_right_only', 'mad_ambiguous_new_pairs', 'mad_changed_groups', 'mad_group_pairs', 'mad_left_duplicates', 'mad_left_only', 'mad_matched_left', 'mad_new_fanout_left', 'mad_new_pairs', 'mad_pairs', 'mad_right_only', 'mean_ambiguous_new_pairs', 'mean_changed_groups', 'mean_group_pairs', 'mean_left_duplicates', 'mean_left_only', 'mean_matched_left', 'mean_new_fanout_left', 'mean_new_pairs', 'mean_pairs', 'mean_right_only', 'median_ambiguous_new_pairs', 'median_changed_groups', 'median_group_pairs', 'median_left_duplicates', 'median_left_only', 'median_matched_left', 'median_new_fanout_left', 'median_new_pairs', 'median_pairs', 'median_right_only', 'p90_ambiguous_new_pairs', 'p90_changed_groups', 'p90_group_pairs', 'p90_left_duplicates', 'p90_left_only', 'p90_matched_left', 'p90_new_fanout_left', 'p90_new_pairs', 'p90_pairs', 'p90_right_only', 'range_ambiguous_new_pairs', 'range_changed_groups', 'range_group_pairs', 'range_left_duplicates', 'range_left_only', 'range_matched_left', 'range_new_fanout_left', 'range_new_pairs', 'range_pairs', 'range_right_only', 'stdev_ambiguous_new_pairs', 'stdev_changed_groups', 'stdev_group_pairs', 'stdev_left_duplicates', 'stdev_left_only', 'stdev_matched_left', 'stdev_new_fanout_left', 'stdev_new_pairs', 'stdev_pairs', 'stdev_right_only'],
    "floor": ['count_ambiguous_new_pairs', 'count_changed_groups', 'count_group_pairs', 'count_left_duplicates', 'count_left_only', 'count_matched_left', 'count_new_fanout_left', 'count_new_pairs', 'count_pairs', 'count_right_only', 'mad_ambiguous_new_pairs', 'mad_changed_groups', 'mad_group_pairs', 'mad_left_duplicates', 'mad_left_only', 'mad_matched_left', 'mad_new_fanout_left', 'mad_new_pairs', 'mad_pairs', 'mad_right_only', 'mean_ambiguous_new_pairs', 'mean_changed_groups', 'mean_group_pairs', 'mean_left_duplicates', 'mean_left_only', 'mean_matched_left', 'mean_new_fanout_left', 'mean_new_pairs', 'mean_pairs', 'mean_right_only', 'median_ambiguous_new_pairs', 'median_changed_groups', 'median_group_pairs', 'median_left_duplicates', 'median_left_only', 'median_matched_left', 'median_new_fanout_left', 'median_new_pairs', 'median_pairs', 'median_right_only', 'p90_ambiguous_new_pairs', 'p90_changed_groups', 'p90_group_pairs', 'p90_left_duplicates', 'p90_left_only', 'p90_matched_left', 'p90_new_fanout_left', 'p90_new_pairs', 'p90_pairs', 'p90_right_only', 'range_ambiguous_new_pairs', 'range_changed_groups', 'range_group_pairs', 'range_left_duplicates', 'range_left_only', 'range_matched_left', 'range_new_fanout_left', 'range_new_pairs', 'range_pairs', 'range_right_only', 'stdev_ambiguous_new_pairs', 'stdev_changed_groups', 'stdev_group_pairs', 'stdev_left_duplicates', 'stdev_left_only', 'stdev_matched_left', 'stdev_new_fanout_left', 'stdev_new_pairs', 'stdev_pairs', 'stdev_right_only'],
    "ceiling": ['count_ambiguous_new_pairs', 'count_changed_groups', 'count_group_pairs', 'count_left_duplicates', 'count_left_only', 'count_matched_left', 'count_new_fanout_left', 'count_new_pairs', 'count_pairs', 'count_right_only', 'mad_ambiguous_new_pairs', 'mad_changed_groups', 'mad_group_pairs', 'mad_left_duplicates', 'mad_left_only', 'mad_matched_left', 'mad_new_fanout_left', 'mad_new_pairs', 'mad_pairs', 'mad_right_only', 'mean_ambiguous_new_pairs', 'mean_changed_groups', 'mean_group_pairs', 'mean_left_duplicates', 'mean_left_only', 'mean_matched_left', 'mean_new_fanout_left', 'mean_new_pairs', 'mean_pairs', 'mean_right_only', 'median_ambiguous_new_pairs', 'median_changed_groups', 'median_group_pairs', 'median_left_duplicates', 'median_left_only', 'median_matched_left', 'median_new_fanout_left', 'median_new_pairs', 'median_pairs', 'median_right_only', 'p90_ambiguous_new_pairs', 'p90_changed_groups', 'p90_group_pairs', 'p90_left_duplicates', 'p90_left_only', 'p90_matched_left', 'p90_new_fanout_left', 'p90_new_pairs', 'p90_pairs', 'p90_right_only', 'range_ambiguous_new_pairs', 'range_changed_groups', 'range_group_pairs', 'range_left_duplicates', 'range_left_only', 'range_matched_left', 'range_new_fanout_left', 'range_new_pairs', 'range_pairs', 'range_right_only', 'stdev_ambiguous_new_pairs', 'stdev_changed_groups', 'stdev_group_pairs', 'stdev_left_duplicates', 'stdev_left_only', 'stdev_matched_left', 'stdev_new_fanout_left', 'stdev_new_pairs', 'stdev_pairs', 'stdev_right_only'],
}


PROFILE_METRICS = {
    "stdev_right_only",
    "stdev_pairs",
    "stdev_new_pairs",
    "stdev_new_fanout_left",
    "stdev_matched_left",
    "stdev_left_only",
    "stdev_left_duplicates",
    "stdev_group_pairs",
    "stdev_changed_groups",
    "stdev_ambiguous_new_pairs",
    "range_right_only",
    "range_pairs",
    "range_new_pairs",
    "range_new_fanout_left",
    "range_matched_left",
    "range_left_only",
    "range_left_duplicates",
    "range_group_pairs",
    "range_changed_groups",
    "range_ambiguous_new_pairs",
    "p90_right_only",
    "p90_pairs",
    "p90_new_pairs",
    "p90_new_fanout_left",
    "p90_matched_left",
    "p90_left_only",
    "p90_left_duplicates",
    "p90_group_pairs",
    "p90_changed_groups",
    "p90_ambiguous_new_pairs",
    "median_right_only",
    "median_pairs",
    "median_new_pairs",
    "median_new_fanout_left",
    "median_matched_left",
    "median_left_only",
    "median_left_duplicates",
    "median_group_pairs",
    "median_changed_groups",
    "median_ambiguous_new_pairs",
    "mean_right_only",
    "mean_pairs",
    "mean_new_pairs",
    "mean_new_fanout_left",
    "mean_matched_left",
    "mean_left_only",
    "mean_left_duplicates",
    "mean_group_pairs",
    "mean_changed_groups",
    "mean_ambiguous_new_pairs",
    "mad_right_only",
    "mad_pairs",
    "mad_new_pairs",
    "mad_new_fanout_left",
    "mad_matched_left",
    "mad_left_only",
    "mad_left_duplicates",
    "mad_group_pairs",
    "mad_changed_groups",
    "mad_ambiguous_new_pairs",
    "count_right_only",
    "count_pairs",
    "count_new_pairs",
    "count_new_fanout_left",
    "count_matched_left",
    "count_left_only",
    "count_left_duplicates",
    "count_group_pairs",
    "count_changed_groups",
    "count_ambiguous_new_pairs",
}


def profile_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Repeated profile field: {key}")
        obj[key] = value
    return obj


PROFILE_RULES = {
    "double-space",
    "tab",
    "nbsp",
    "zero-width",
    "replacement",
    "embedded-bom",
    "non-nfc",
    "bidi",
    "soft-hyphen",
    "controls",
    "edge-space",
    "blank",
    "leading-zero",
    "unicode-digit",
    "exponent",
    "null-word",
    "multiline",
    "long-integer",
    "compatibility",
    "fold-expansion",
    "decimal-id",
    "date-like",
    "signed-id",
    "grouped-number",
    "hex-id",
    "apostrophe",
    "percent-id",
    "fraction-id",
    "dash-variant",
    "join-control",
    "private-use",
    "fullwidth-ascii",
}


PROFILE_WARN = {
    "double-space",
    "tab",
    "nbsp",
    "zero-width",
    "replacement",
    "embedded-bom",
    "non-nfc",
    "bidi",
    "soft-hyphen",
    "controls",
    "edge-space",
    "blank",
    "leading-zero",
    "unicode-digit",
    "exponent",
    "null-word",
    "multiline",
    "long-integer",
    "compatibility",
    "fold-expansion",
    "decimal-id",
    "date-like",
    "signed-id",
    "grouped-number",
    "hex-id",
    "apostrophe",
    "percent-id",
    "fraction-id",
    "dash-variant",
    "join-control",
    "private-use",
    "fullwidth-ascii",
}


def audit_verdicts(counts, args):
    results = {}
    for key in sorted(set(args.budgets) | set(counts)):
        maximum = args.budgets.get(key, 0)
        status = "pass" if counts[key] <= maximum else "fail"
        if status == "fail" and key in args.warnings:
            status = "warn"
        results[key] = dict(actual=counts[key], maximum=maximum, status=status)
    return results


PROFILE_FLAGS = {
    "check-many-to-many",
    "check-new-pairs",
    "check-fanout",
    "check",
    "risk-reasons",
    "cardinality",
    "coverage",
    "explain",
    "positions",
    "envelope",
    "summary",
    "compact",
}


def apply_profile(parser, args):
    from decimal import Decimal
    args.budgets = {}
    args.warnings = set()
    if args.profile is None:
        return
    try:
        data = json.loads(args.profile.read_text(encoding="utf-8-sig"),
                          object_pairs_hook=profile_object, parse_float=Decimal)
        if not isinstance(data, dict) or set(data) - {"schema", "tool", "metrics", "audit", "warn", "flags"}:
            raise ValueError("Unexpected profile structure")
        if type(data.get("schema")) is not int or data["schema"] != 1 or data.get("tool") != parser.prog:
            raise ValueError("Expected schema 1 and matching tool")
        flags = data.get("flags", [])
        if not isinstance(flags, list):
            raise ValueError("Expected flags array")
        seen = set()
        for flag in flags:
            if not isinstance(flag, str) or flag not in PROFILE_FLAGS or flag in seen:
                raise ValueError("Unsupported or duplicate profile option")
            seen.add(flag)
            setattr(args, flag.replace("-", "_"), True)
        budgets = data.get("audit", {})
        if not isinstance(budgets, dict):
            raise ValueError("Expected audit object")
        for rule, maximum in budgets.items():
            if rule not in PROFILE_RULES or type(maximum) is not int or maximum < 0:
                raise ValueError(f"Invalid audit allowance: {rule}")
            if "all" in args.audit or rule in args.audit:
                raise ValueError(f"Repeated CLI/profile rule: {rule}")
            args.budgets[rule] = maximum
        warnings = data.get("warn", [])
        if not isinstance(warnings, list):
            raise ValueError("Expected warn array")
        for rule in warnings:
            if (not isinstance(rule, str) or rule not in PROFILE_WARN or
                    rule not in budgets or rule in args.warnings):
                raise ValueError("Invalid or duplicate warning rule")
            args.warnings.add(rule)
        args.audit = args.audit + list(budgets)
        metrics = data.get("metrics", {})
        if not isinstance(metrics, dict):
            raise ValueError("Expected metrics object")
        args.metric = list(args.metric or [])
        for key, bounds in metrics.items():
            if key not in PROFILE_METRICS or not isinstance(bounds, dict):
                raise ValueError(f"Invalid profile metric: {key}")
            if key not in args.metric:
                args.metric.append(key)
            for kind, limit in bounds.items():
                if kind not in LIMITS or type(limit) not in (int, Decimal):
                    raise ValueError(f"Invalid bound for {key}")
                setattr(args, kind, getattr(args, kind) + [f"{key}={limit}"])
    except (OSError, ValueError, RecursionError, ArithmeticError) as error:
        parser.error(f"Invalid profile: {error}")


def parse_limits(parser, args):
    from decimal import Decimal, InvalidOperation

    limits = {}
    for kind, allowed in LIMITS.items():
        for spec in getattr(args, kind):
            key, sep, raw = spec.partition("=")
            if not sep or key not in allowed:
                parser.error(f"Unsupported --{kind} metric: {key}")
            if (kind, key) in limits:
                parser.error(f"Repeated --{kind} for {key}")
            try:
                value = Decimal(raw)
            except InvalidOperation:
                parser.error(f"Invalid limit for {key}")
            if not value.is_finite() or value < 0:
                parser.error("Expected a finite nonnegative limit")
            limits[kind, key] = value
    if limits:
        args.metric = list(dict.fromkeys((args.metric or []) + [key for _, key in limits]))
    for kind, key in limits:
        if kind == "floor" and limits[kind, key] > limits.get(("ceiling", key), Decimal("Infinity")):
            parser.error(f"Floor exceeds ceiling for {key}")
    return limits


def load_baseline(parser, args, limits):
    import math
    if bool(args.baseline) != bool(args.drift):
        parser.error("--drift and --baseline must be used together")
    if not args.drift:
        return {}
    try:
        report = json.loads(args.baseline.read_text(encoding="utf-8-sig"))
        if (not isinstance(report, dict) or report.get("tool") != parser.prog
                or type(report.get("schema")) is not int or report["schema"] != 1
                or not isinstance(report.get("data"), dict)):
            raise ValueError("Expected this tool's schema 1 envelope")
        values = report["data"].get("metrics")
        if not isinstance(values, dict):
            raise ValueError("Missing metrics in baseline")
        for kind, key in limits:
            if kind != "drift":
                continue
            x = values.get(key)
            if type(x) not in (int, float) or x < 0 or not math.isfinite(x):
                raise ValueError(f"Missing or invalid baseline value for {key}")
        return values
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        parser.error(str(error))


def evaluate_limits(limits, measurements, baseline):
    from decimal import Decimal

    results = []
    for (kind, key), bound in limits.items():
        actual = measurements[key]
        row = dict(kind=kind, metric=key, limit=str(bound), actual=actual)
        if actual is None:
            row["status"] = "unavailable"
        else:
            value = Decimal(str(actual))
            if kind == "drift":
                row["baseline"] = baseline[key]
                value = abs(value - Decimal(str(baseline[key])))
                row["absolute_change"] = str(value)
            passed = value >= bound if kind == "floor" else value <= bound
            row["status"] = "pass" if passed else "fail"
        results.append(row)
    return results


def join_sizes(row):
    """Predict output cardinalities with invalid keys kept as unmatched rows."""
    left = row["left_only"] + row["skipped_left"]
    right = row["right_only"] + row["skipped_right"]
    pairs = row["pairs"]
    return dict(inner=pairs, left=pairs + left, right=pairs + right,
                full=pairs + left + right, left_semi=row["matched_left"],
                left_anti=left)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="keyfriction", description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--report", default="-", metavar="FILE",
                        help="Write JSON to a new UTF-8 file (default: - for stdout)")
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--left-key", nargs="+", required=True)
    parser.add_argument("--right-key", nargs="+", help="Defaults to left key names")
    separators = parser.add_mutually_exclusive_group()
    separators.add_argument("--delimiter", help="Input separator (default comma)")
    separators.add_argument("--tabs", action="store_const", const="\t", dest="delimiter",
                            help="Read tab-separated input on both sides")
    parser.add_argument("--rules", nargs="+", choices=RULES, default=list(RULES[:3]))
    parser.add_argument("--all", action="store_true", help="Check all ordered subsets")
    parser.add_argument("--show-keys", action="store_true", help="Include sensitive values")
    parser.add_argument("--check", action="store_true", help="Fail for ambiguity or lost pairs")
    parser.add_argument("--disk", action="store_true",
                        help="Use temporary SQLite storage containing raw keys")
    parser.add_argument("--check-fanout", action="store_true",
                        help="Fail if any left row newly matches multiple right rows")
    parser.add_argument("--check-new-pairs", action="store_true",
                        help="Fail on any newly matched raw-key pair, including one-to-one")
    parser.add_argument("--max-pairs", type=int, metavar="N",
                        help="Fail if any scenario including baseline exceeds N row pairs")
    parser.add_argument("--check-many-to-many", action="store_true",
                        help="Fail on matched keys repeated on both sides in any scenario")
    parser.add_argument("--max-left-only", type=nonnegative, metavar="N",
                        help="Fail above N (left only)")
    parser.add_argument("--max-right-only", type=nonnegative, metavar="N",
                        help="Fail above N (right only)")
    parser.add_argument("--max-left-duplicates", type=nonnegative, metavar="N",
                        help="Fail above N (left duplicates)")
    parser.add_argument("--max-right-duplicates", type=nonnegative, metavar="N",
                        help="Fail above N (right duplicates)")
    parser.add_argument("--max-left-frequency", type=nonnegative, metavar="N",
                        help="Fail above N (left frequency)")
    parser.add_argument("--max-right-frequency", type=nonnegative, metavar="N",
                        help="Fail above N (right frequency)")
    parser.add_argument("--max-group-pairs", type=nonnegative, metavar="N",
                        help="Fail above N (group pairs)")
    parser.add_argument("--max-skipped", type=nonnegative, metavar="N",
                        help="Fail above N (skipped)")
    parser.add_argument("--max-ambiguous", type=nonnegative, metavar="N",
                        help="Fail above N (ambiguous)")
    parser.add_argument("--max-exact-loss", type=nonnegative, metavar="N",
                        help="Fail above N (exact loss)")
    parser.add_argument("--coverage", action="store_true", default=None,
                        help="Report left row match rates for all rows and valid rows")
    parser.add_argument("--baseline-delta", action="store_true", default=None,
                        help="Subtract baseline metrics from each scenario")
    parser.add_argument("--step-delta", action="store_true", default=None,
                        help="Compare each scenario to its prefix without the final rule")
    parser.add_argument("--protect-key", action="append", default=[], metavar="COLUMN",
                        help="Skip normalization for this left key and its right counterpart")
    parser.add_argument("--cardinality", action="store_true",
                        help="Describe key uniqueness on both sides for each scenario")
    parser.add_argument("--shortlist", action="store_true",
                        help="Mark scenarios gaining matches without new ambiguity, fanout or lost exact pairs")
    parser.add_argument("--risk-reasons", action="store_true",
                        help="List observed join risk indicators for each scenario")
    parser.add_argument("--compact", action="store_true",
                        help="Write JSON on one line without indentation")
    parser.add_argument("--summary", action="store_true",
                        help="Replace detailed JSON with counts and exit code")
    parser.add_argument("--envelope", action="store_true",
                        help="Wrap the report in a versioned object for CI")
    parser.add_argument("--metric", choices=METRICS, action="append", metavar="NAME",
                        help="Add a statistic, repeatable (see README for names)")
    parser.add_argument("--audit", action="append", choices=["all", *AUDITS], default=[],
                        help="Repeat to select checks, or use all. Exit 1 on matches")
    parser.add_argument("--explain", action="store_true", help="Add Turkish review notes for supported audit hits")
    parser.add_argument("--positions", action="store_true",
                        help="Include zero-based half-open code point spans in audit examples")
    parser.add_argument("--example", choices=EXAMPLES, action=ExampleAction,
                        metavar="RULE", help="Run a built-in positive and negative example")
    parser.add_argument("--catalog", action=CatalogAction, nargs=0,
                        help="List audit rules, advice and example availability as JSON")
    parser.add_argument("--self-test", action=SelfTestAction, nargs=0,
                        help="Check all built-in examples and list failed rules")
    parser.add_argument("--ceiling", action="append", default=[], metavar="METRIC=N",
                        help="Require an available metric at or below N (repeatable)")
    parser.add_argument("--floor", action="append", default=[], metavar="METRIC=N",
                        help="Require an available metric at or above N (repeatable)")
    parser.add_argument("--baseline", type=Path, help="Previous JSON envelope from this tool")
    parser.add_argument("--drift", action="append", default=[], metavar="METRIC=N",
                        help="Require absolute change from baseline at or below N")
    parser.add_argument("--profile-help", nargs=0, action=ProfileHelp,
                        help="List supported JSON profile settings and exit")
    parser.add_argument("--profile", type=Path, help="Read a schema 1 JSON profile")
    parser.add_argument("--join-sizes", action="store_true", help="Estimate inner, outer, semi and anti join sizes")
    parser.add_argument("--join-limit", action="append", default=[], metavar="TYPE=N",
                        help="Fail when a scenario exceeds an output row limit (repeatable)")
    args = parser.parse_args(argv)
    join_limits = {}
    for spec in args.join_limit:
        kind, _, value = spec.partition("=")
        if (kind not in ("inner", "left", "right", "full", "left_semi", "left_anti")
                or kind in join_limits or not value.isascii() or not value.isdecimal() or len(value) > 30):
            parser.error("Expected distinct join types with nonnegative integer limits")
        join_limits[kind] = int(value)
    if join_limits:
        args.join_sizes = True
    apply_profile(parser, args)
    limits = parse_limits(parser, args)
    baseline = load_baseline(parser, args, limits)
    audit = Audit(args.audit, args.explain, args.positions) if args.audit else None
    if args.max_pairs is not None and args.max_pairs < 0:
        parser.error("--max-pairs must be nonnegative")
    keys = args.right_key or args.left_key
    if len(args.left_key) != len(keys) or len(set(args.rules)) != len(args.rules):
        parser.error("Key lengths must agree and rules must be distinct")
    if not set(args.protect_key) <= set(args.left_key):
        parser.error("--protect-key requires a selected left key name")
    protected = frozenset(args.left_key.index(k) for k in args.protect_key)
    if args.delimiter is None:
        args.delimiter = ","
    if len(args.delimiter) != 1 or args.delimiter in "\r\n\0":
        parser.error("Expected one delimiter character")
    try:
        if args.disk:
            rows = disk_compare(args.left, args.right, args.left_key, keys, args.rules,
                                args.delimiter, args.all, args.show_keys, protected=protected, audit=audit)
        else:
            a = read(args.left, args.left_key, args.delimiter, audit=audit, label="left")
            b = read(args.right, keys, args.delimiter, audit=audit, label="right")
            analyze = scenarios if args.all else compare
            rows = analyze(a, b, args.rules, args.show_keys, protected=protected)
        if protected:
            for row in rows:
                row["protected_keys"] = [dict(left=args.left_key[i], right=keys[i])
                                         for i in sorted(protected)]
        if args.max_pairs is not None:
            for row in rows:
                row["excess_pairs"] = max(0, row["pairs"] - args.max_pairs)
        for row in rows:
            values = {name: row[name] for name in GROUP_METRICS}
            values.update(skipped=row["skipped_left"] + row["skipped_right"],
                          ambiguous=row["ambiguous_new_pairs"],
                          exact_loss=row["lost_exact_pairs"])
            violations = {key: value for key, value in values.items()
                          if (limit := getattr(args, "max_" + key)) is not None
                          and value > limit}
            if join_limits:
                counts = join_sizes(row)
                violations.update({"join_" + k: counts[k] for k, cap in join_limits.items()
                                   if counts[k] > cap})
            if violations:
                row["violations"] = violations
        if args.coverage:
            for row in rows:
                row["coverage"] = coverage(row)
        if args.baseline_delta:
            for row in rows:
                row["baseline_delta"] = delta(row, rows[0])
        if args.step_delta:
            annotate_steps(rows)
        if args.cardinality:
            for row in rows:
                row["cardinality"] = cardinality(row)
        if args.shortlist:
            for row in rows:
                row["shortlisted"] = shortlist(row, rows[0])
        if args.risk_reasons:
            for row in rows:
                row["risk_reasons"] = risk_reasons(row)
        status = int(any(r.get("violations") or (args.check_many_to_many and r["many_to_many_groups"])
                       or r.get("excess_pairs") or (args.check and (r["ambiguous_new_pairs"] or r["lost_exact_pairs"]))
                       or (args.check_fanout and r["new_fanout_left"])
                       or (args.check_new_pairs and r["new_pairs"]) for r in rows))
        if args.metric:
            measurements = measure(args.metric, rows)
        decisions = audit_verdicts(audit.counts, args) if audit else {}
        if any(item["status"] == "fail" for item in decisions.values()):
            status = 1
        if limits:
            verdicts = evaluate_limits(limits, measurements, baseline)
            if any(r["status"] != "pass" for r in verdicts):
                status = 1
        if args.join_sizes:
            sizes = [dict(rules=r["rules"], **join_sizes(r)) for r in rows]
            if not args.summary:
                for row, item in zip(rows, sizes):
                    row["join_sizes"] = item
        if args.summary:
            rows = summarize(rows, status)
        if args.metric:
            if not args.summary:
                rows = dict(scenarios=rows)
            rows["metrics"] = measurements
        if audit:
            if isinstance(rows, list):
                rows = dict(scenarios=rows)
            rows["audit"] = audit.report(args.summary)
        if limits:
            rows["limits"] = verdicts
        if args.join_sizes and args.summary:
            rows["join_sizes"] = sizes
        if args.budgets:
            rows["audit"]["verdicts"] = decisions
        if args.envelope:
            rows = dict(schema=1, tool="keyfriction", version=__version__, exit_code=status,
                          mode="summary" if args.summary else "detail", data=rows)
        _write_outputs(rows, args.report, compact=args.compact)
        return status
    except (csv.Error, ValueError, OSError) as error:
        print(f"keyfriction: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
