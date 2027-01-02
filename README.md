# KeyFriction

**0.651.0** · Use `--join-limit full=100000 --join-limit left_anti=20` to check output size and unmatched left rows before materializing a join. The bounds apply to every scenario including the baseline. Equality passes. Exceeding a bound returns 1. Counts are included automatically.

**0.650.0** · Use `--join-sizes` to compare inner, left, right, full, left semi and left anti row counts per scenario without materializing joins. Empty key components are unmatched and retained on the appropriate outer side. The flag also works with --disk and --summary.

**See what you would merge by cleaning CSV identifiers.** Compare two tables as strings before changing either one. No data rows are joined or uploaded. Each scenario counts exact matches lost, new row pairs, and matches involving collapsed spellings.

Python 3.10 rejects embedded NUL bytes in CSV records. Use Python 3.11 or newer for files containing these characters.

    python keyfriction.py examples/orders.csv examples/catalog.csv --left-key code --rules trim fold zeros --all

The baseline matches one order. Trim alone matches two. All three rules match five, but three new pairs come from groups with multiple spellings. The codes 001 and 1 may refer to different products. Inspect with `--show-keys` only where printing raw identifiers is acceptable.

## Reading the JSON

* Pass multiple column names after `--left-key`. Supply corresponding `--right-key` names if different. Keys remain tuples. UTF-8 (optional BOM), comma by default, `--delimiter ";"` for semicolons. Duplicate headers and uneven records are errors.
* Default rules run in order: strip surrounding whitespace, Unicode NFKC, then casefold. Optional zeros strips leading zeros from ASCII digits only. Any empty component excludes that row at that stage. An exact pair can disappear if trimming creates an empty value.
* Normal mode compares each prefix to the raw baseline. `--all` checks every subset preserving your order, up to 64 scenarios. Frontier scenarios are not dominated across higher matched left rows, fewer ambiguous new pairs, fewer lost exact pairs, fewer newly multiplied left rows and fewer rules. This is a tradeoff, not proof of accuracy.
* For each shared transformed key, multiply left by right frequency. Subtract still-matching identical original pairs to count new pairs. A new pair is ambiguous here if either side contains multiple distinct raw spellings for that key. Duplicate identical rows still multiply output. One-to-one false matches remain possible. Up to five changed groups appear, with up to three example keys per side if enabled.
* Exit 0 for success. `--check` exits 1 for ambiguity or loss in any tested scenario. Invalid input exits 2. Default memory use scales with distinct keys, including intermediate groups. No dtype inference, fuzzy matching or locale-specific rules.

## Multiplication after cleaning (0.4.0)

    python keyfriction.py examples/orders.csv examples/repeated-catalog.csv --left-key code --rules zeros --disk --check-fanout

The order with code 1 already has two catalog matches. After zero removal, 001 also matches both catalog rows. The final report shows `fanout_left=2` and `new_fanout_left=1`. Exit status is 1. Each affected left row counts once regardless of the number of matching right rows. This is a comparison to the raw baseline, including moves from zero matches to many. Lost matches elsewhere do not offset this count. Repeats of one right spelling can cause multiplication even with zero ambiguous pairs.

Use `--check-fanout` to fail on newly multiplied left rows in any tested scenario. It can be combined with `--check`, whose original ambiguity and loss checks are unchanged. The new risk dimension can change which scenarios appear on the frontier. Neither test identifies wrong one-to-one matches. Confirm identifier semantics independently before removing zeros or applying compatibility normalization.

## Calling from Python

Pass ordered rules as a list, tuple or finite iterator. The API snapshots the sequence once so every column on both sides receives the same transformations. For example, `report({("A", "B"): 1}, {("a", "b"): 1}, iter(["fold"]))` returns one new pair. Rule order matters. The CLI accepts distinct rule names.

## Large inputs

`--disk` reads each CSV once and counts raw composite keys in a temporary SQLite database. A second table groups each scenario on disk. The program streams groups and keeps bounded example lists even when many spellings collapse. Both modes use the same counting logic and JSON schema. The optional disk mode needs Python sqlite3 with SQLite 3.24+ and sufficient writable temporary space. Run time grows with the number of scenarios. No hard memory or disk cap is enforced. The standard csv reader's field length limit still applies.

**Privacy.** The temporary database contains raw and normalized identifiers even without `--show-keys`. Use a trusted temporary directory. Normal exits and handled errors clean it up. Abrupt termination can leave files behind. Cleanup does not securely erase data.

For a reproducible Linux comparison run these separately. Each measurement includes one CLI invocation for the baseline and zeros scenarios. CSV generation is excluded.

    python benchmark.py --mode memory
    python benchmark.py --mode disk
    python benchmark.py --mode disk --size 500000

## Two stores share a code (0.5.1)

    python keyfriction.py examples/stores.csv examples/stock.csv --left-key shop code --rules trim nfkc zeros --check-fanout

Keep shop in the composite key. The baseline has four pairs. Trimming drops a space-only pair. Compatibility normalization converts full-width digits, then zero removal brings the total to eight pairs. Two more left rows now match multiple right rows. Expect exit 1. Try `--disk` for the same result or change the rule order to see why it matters.

The raw baseline now uses the original frequencies directly, skipping a second grouping pass. Each example's ordering key is computed once. Transformed scenarios still group the normalized keys.

## Portable CLI

    python keyfriction.py examples/orders.csv examples/catalog.csv --left-key code --report audit.json

Use `--tabs` for tab-separated inputs on both sides instead of passing a literal tab through your shell. It cannot be combined with `--delimiter`. Use the full `--show-keys` spelling to opt into printing raw examples. A saved report with that flag also contains sensitive values.

Run `python keyfriction.py --version` to identify a source copy. After installation, `keyfriction --version` and `python -m keyfriction --version` should agree. Spell long options in full. Use quotes around paths with spaces. A new `--report FILE` receives UTF-8 JSON with LF endings and no BOM. Omit it or use `--report -` for standard output. Reports are produced on exit 0 or 1. An existing output, missing directory, invalid input or invalid option exits 2 with diagnostics on stderr.

## Canonical normalization and conservative CI (0.6.0)

Use `--rules nfc` to compare canonical Unicode representations. For example e followed by a combining acute accent matches é, while fullwidth digits remain distinct from ASCII digits. The existing nfkc rule also collapses compatibility distinctions. NFC is opt-in and the default rule sequence is unchanged. With the original five rule names `--all` checks 32 ordered subsets.

Use `--check-new-pairs` if any normalization-induced raw-key pair should fail CI, even when it is one-to-one and ambiguous_new_pairs is zero. This flags a change, not proof of an incorrect match. It can be combined with --check and --check-fanout. Both memory and disk modes support these options.

## Related work

[joinforecast](https://pypi.org/project/joinforecast/) estimates join size. [joinspy](https://gillescolling.com/joinspy/index.html) diagnoses key mismatches. KeyFriction compares the effects of different cleaning policies before you pick one.

## Development

Python 3.10 or newer. No runtime dependencies. Run `python -m unittest -v` here. Use `python -m pip install .` for a local installation. Offline, install the matching wheel with pip --no-index. Reproduce issues with tiny synthetic examples, include the Python version and expected output, and add a regression test before changing behavior.

## 0.7.0

Use `--max-pairs 100000` to limit predicted inner join row pairs per scenario,
including the exact baseline. Each result adds excess_pairs (zero within budget).
Exit 1 if any count exceeds the inclusive nonnegative limit. This check runs after
analysis and does not limit memory or execution time.

## 0.8.0

Each scenario now reports many_to_many_groups and many_to_many_pairs.
These count matched nonempty keys repeated on both sides and their entire row
products, including pre-existing pairs. Use `--check-many-to-many` to exit 1 if
any scenario including baseline has such a group. A one-to-many join passes.

## Release checks

Optional inclusive nonnegative limits. Exit 1 on excess. JSON violations only lists failures. Checks cover every scenario including the baseline. Unmatched and duplicate metrics exclude skipped keys.

- 0.9.0 · `--max-left-only 2` · Karşılığı olmayan geçerli sol satırlar.

- 0.10.0 · `--max-right-only 1` · Karşılığı olmayan geçerli sağ satırlar.

- 0.11.0 · `--max-left-duplicates 2` · Sol tarafta tekrarlı geçerli anahtar grupları.

- 0.12.0 · `--max-right-duplicates 1` · Sağ tarafta tekrarlı geçerli anahtar grupları.

- 0.13.0 · `--max-left-frequency 2` · Bir geçerli sol anahtarın en yüksek satır sayısı.

- 0.14.0 · `--max-right-frequency 3` · Bir geçerli sağ anahtarın en yüksek satır sayısı.

- 0.15.0 · `--max-group-pairs 6` · Tek bir anahtarın ürettiği en yüksek çift sayısı.

- 0.16.0 · `--max-skipped 2` · İki tarafta toplam dışlanan satır sayısı.

- 0.17.0 · `--max-ambiguous 3` · Belirsiz yeni çift sayısı.

- 0.18.0 · `--max-exact-loss 1` · Kaybolan tam eşleşme çifti sayısı.

- 0.19.0 · `--coverage` Report left row match rates for all rows and valid rows. Fractions range from 0 to 1 and null denotes an empty denominator.

- 0.20.0 · `--baseline-delta` Subtract baseline metrics from each scenario. Signed changes count rows or pairs, not key identities.

- 0.21.0 · `--step-delta` Compare each scenario to its prefix without the final rule. Works in subset grids. The baseline has no previous step.

## 0.22.0

Use `--rules spaces` to replace each run of Unicode whitespace with one ASCII space.
Leading and trailing runs become one space too. Add trim explicitly to remove them.
Default rules are unchanged. With six selected rules --all checks 64 subsets.

## 0.23.0

Use `--protect-key shop` to preserve a left key column and the corresponding
right key by position, even if right headers differ. Repeat the option for multiple
columns. Blank key components are still excluded. Every scenario reports protected
column names. All rules continue to apply to other key components.

- 0.24.0 · `--cardinality` Describe key uniqueness on both sides for each scenario. Geçerli anahtarların tümünü kapsar. Eşleşmeyen tekrarlar da ilişki sınıfını etkiler.

- 0.25.0 · `--shortlist` Mark scenarios gaining matches without new ambiguity, fanout or lost exact pairs. Daha çok sol satır eşleştirirken belirsiz yeni çift, yeni çoklu eşleşme veya tam eşleşme kaybı oluşturmayan senaryoları işaretler. Kimlik doğruluğunu garanti etmez.

- 0.26.0 · `--risk-reasons` List observed join risk indicators for each scenario. Belirsiz yeni çift, tam eşleşme kaybı, yeni çoklu eşleşme, çoktan çoğa grup ve atlanan satırlar için sıfırdan büyük sayaçların adlarını listeler.

- 0.27.0 · `--compact` Write JSON on one line without indentation. Veriler ve çıkış kodu değişmeden tek satır JSON yazılır. Dosya ve standart çıktı desteklenir.

- 0.28.0 · `--summary` Replace detailed JSON with counts and exit code. Senaryo sayısını, en yüksek çift ve eşleşen satır sayılarını anahtar değerlerini göstermeden verir.

- 0.29.0 · `--envelope` Wrap the report in a versioned object for CI. Araç adı, sürüm, şema, çıktı türü ve çıkış kodu eklenir. Girdi hataları kod 2 ile standart hata kanalında kalır.

## Metrics

Repeat --metric NAME for multiple values. Empty samples yield null. Metrics remain available in summary mode. Each scenario including baseline has equal weight. With metrics, detailed output becomes an object with scenarios and metrics.

- `--metric mean_pairs` · Eşleşen satır çiftleri · aritmetik ortalama

- `--metric mean_left_only` · Karşılıksız geçerli sol satırlar · aritmetik ortalama

- `--metric mean_right_only` · Karşılıksız geçerli sağ satırlar · aritmetik ortalama

- `--metric mean_ambiguous_new_pairs` · Belirsiz yeni çiftler · aritmetik ortalama

- `--metric mean_changed_groups` · Yeni çift üreten gruplar · aritmetik ortalama

- `--metric mean_left_duplicates` · Tekrarlı sol anahtar grupları · aritmetik ortalama

- `--metric mean_group_pairs` · En büyük anahtar grubundaki çift sayısı · aritmetik ortalama

- `--metric mean_new_pairs` · Yeni çiftler · aritmetik ortalama

- `--metric mean_matched_left` · Eşleşen sol satırlar · aritmetik ortalama

- `--metric mean_new_fanout_left` · Yeni çoklu eşleşen sol satırlar · aritmetik ortalama

- `--metric median_pairs` · Eşleşen satır çiftleri · ortanca

- `--metric median_left_only` · Karşılıksız geçerli sol satırlar · ortanca

- `--metric median_right_only` · Karşılıksız geçerli sağ satırlar · ortanca

- `--metric median_ambiguous_new_pairs` · Belirsiz yeni çiftler · ortanca

- `--metric median_changed_groups` · Yeni çift üreten gruplar · ortanca

- `--metric median_left_duplicates` · Tekrarlı sol anahtar grupları · ortanca

- `--metric median_group_pairs` · En büyük anahtar grubundaki çift sayısı · ortanca

- `--metric median_new_pairs` · Yeni çiftler · ortanca

- `--metric median_matched_left` · Eşleşen sol satırlar · ortanca

- `--metric median_new_fanout_left` · Yeni çoklu eşleşen sol satırlar · ortanca

- `--metric p90_pairs` · Eşleşen satır çiftleri · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_left_only` · Karşılıksız geçerli sol satırlar · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_right_only` · Karşılıksız geçerli sağ satırlar · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_ambiguous_new_pairs` · Belirsiz yeni çiftler · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_changed_groups` · Yeni çift üreten gruplar · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_left_duplicates` · Tekrarlı sol anahtar grupları · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_group_pairs` · En büyük anahtar grubundaki çift sayısı · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_new_pairs` · Yeni çiftler · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_matched_left` · Eşleşen sol satırlar · 90. yüzdelik (en yakın üst sıra)

- `--metric p90_new_fanout_left` · Yeni çoklu eşleşen sol satırlar · 90. yüzdelik (en yakın üst sıra)

- `--metric range_pairs` · Eşleşen satır çiftleri · en büyük ile en küçük arasındaki fark

- `--metric range_left_only` · Karşılıksız geçerli sol satırlar · en büyük ile en küçük arasındaki fark

- `--metric range_right_only` · Karşılıksız geçerli sağ satırlar · en büyük ile en küçük arasındaki fark

- `--metric range_ambiguous_new_pairs` · Belirsiz yeni çiftler · en büyük ile en küçük arasındaki fark

- `--metric range_changed_groups` · Yeni çift üreten gruplar · en büyük ile en küçük arasındaki fark

- `--metric range_left_duplicates` · Tekrarlı sol anahtar grupları · en büyük ile en küçük arasındaki fark

- `--metric range_group_pairs` · En büyük anahtar grubundaki çift sayısı · en büyük ile en küçük arasındaki fark

- `--metric range_new_pairs` · Yeni çiftler · en büyük ile en küçük arasındaki fark

- `--metric range_matched_left` · Eşleşen sol satırlar · en büyük ile en küçük arasındaki fark

- `--metric range_new_fanout_left` · Yeni çoklu eşleşen sol satırlar · en büyük ile en küçük arasındaki fark

## Optional audits

Repeat --audit NAME or select --audit all. Matches exit 1 and show at most ten locations per rule. Summary omits examples. Heuristics can flag intentional data. Checks raw selected key cells on both sides before normalization. Detail wraps scenarios in an object. Records start at one after the header.

- `--audit double-space` · Art arda iki ASCII boşluğu

- `--audit tab` · Sekme karakteri

- `--audit nbsp` · Bölünemez boşluk

- `--audit zero-width` · Sıfır genişlikli boşluk

- `--audit replacement` · Kod çözme sırasında oluşabilen U+FFFD

- `--audit embedded-bom` · Metin içindeki U+FEFF

- `--audit non-nfc` · Kanonik NFC biçiminde olmayan metin

- `--audit bidi` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- `--audit soft-hyphen` · Görünmez heceleme işareti

- `--audit controls` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- `--audit edge-space` · Başta veya sonda boşluk

- `--audit blank` · Boş veya yalnız boşluk içeren alan

- `--audit leading-zero` · Sıfırla başlayan çok basamaklı ASCII kod

- `--audit unicode-digit` · ASCII dışı ondalık rakam

- `--audit exponent` · Bilimsel gösterime benzeyen kod

- `--audit null-word` · Eksik veri işaretine benzeyen metin

- `--audit multiline` · Birden fazla satıra yayılan alan

- `--audit long-integer` · 15 basamağı aşan ASCII sayı

- `--audit compatibility` · NFC ile NFKC sonuçları farklı

- `--audit fold-expansion` · Harf katlamasıyla uzunluğu değişen metin

- `--audit decimal-id` · Ondalık sıfırla biten sayı

- `--audit date-like` · Yıl ay gün biçiminde kod

- `--audit signed-id` · İşaretli tam sayı

- `--audit grouped-number` · Binlik ayraçlı sayıya benzer kod

- `--audit hex-id` · Onaltılık sayı öneki

- `--audit apostrophe` · Tek tırnakla başlayan kimlik

- `--audit percent-id` · Yüzde biçiminde değer

- `--audit fraction-id` · Kesir biçiminde kimlik

- `--audit dash-variant` · ASCII dışı kısa çizgi veya eksi

- `--audit join-control` · Birleştirme denetim karakteri

- `--audit private-use` · Özel kullanıma ayrılan Unicode kod noktası

- `--audit fullwidth-ascii` · Tam genişlikli ASCII karşılığı

- 0.102.0 · `--explain` · Art arda iki ASCII boşluğu

- 0.103.0 · `--explain` · Sekme karakteri

- 0.104.0 · `--explain` · Bölünemez boşluk

- 0.105.0 · `--explain` · Sıfır genişlikli boşluk

- 0.106.0 · `--explain` · Kod çözme sırasında oluşabilen U+FFFD

- 0.107.0 · `--explain` · Metin içindeki U+FEFF

- 0.108.0 · `--explain` · Kanonik NFC biçiminde olmayan metin

- 0.109.0 · `--explain` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- 0.110.0 · `--explain` · Görünmez heceleme işareti

- 0.111.0 · `--explain` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- 0.112.0 · `--explain` · Başta veya sonda boşluk

- 0.113.0 · `--explain` · Boş veya yalnız boşluk içeren alan

- 0.114.0 · `--explain` · Sıfırla başlayan çok basamaklı ASCII kod

- 0.115.0 · `--explain` · ASCII dışı ondalık rakam

- 0.116.0 · `--explain` · Bilimsel gösterime benzeyen kod

- 0.117.0 · `--explain` · Eksik veri işaretine benzeyen metin

- 0.118.0 · `--explain` · Birden fazla satıra yayılan alan

- 0.119.0 · `--explain` · 15 basamağı aşan ASCII sayı

- 0.120.0 · `--explain` · NFC ile NFKC sonuçları farklı

- 0.121.0 · `--explain` · Harf katlamasıyla uzunluğu değişen metin

- 0.122.0 · `--explain` · Ondalık sıfırla biten sayı

- 0.123.0 · `--explain` · Yıl ay gün biçiminde kod

- 0.124.0 · `--explain` · İşaretli tam sayı

- 0.125.0 · `--explain` · Binlik ayraçlı sayıya benzer kod

- 0.126.0 · `--explain` · Onaltılık sayı öneki

- 0.127.0 · `--explain` · Tek tırnakla başlayan kimlik

- 0.128.0 · `--explain` · Yüzde biçiminde değer

- 0.129.0 · `--explain` · Kesir biçiminde kimlik

- 0.130.0 · `--explain` · ASCII dışı kısa çizgi veya eksi

- 0.131.0 · `--explain` · Birleştirme denetim karakteri

- 0.132.0 · `--explain` · Özel kullanıma ayrılan Unicode kod noktası

- 0.133.0 · `--explain` · Tam genişlikli ASCII karşılığı

- 0.134.0 · `--positions` · Art arda iki ASCII boşluğu

- 0.135.0 · `--positions` · Sekme karakteri

- 0.136.0 · `--positions` · Bölünemez boşluk

- 0.137.0 · `--positions` · Sıfır genişlikli boşluk

- 0.138.0 · `--positions` · Kod çözme sırasında oluşabilen U+FFFD

- 0.139.0 · `--positions` · Metin içindeki U+FEFF

- 0.140.0 · `--positions` · Kanonik NFC biçiminde olmayan metin

- 0.141.0 · `--positions` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- 0.142.0 · `--positions` · Görünmez heceleme işareti

- 0.143.0 · `--positions` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- 0.144.0 · `--positions` · Başta veya sonda boşluk

- 0.145.0 · `--positions` · Boş veya yalnız boşluk içeren alan

- 0.146.0 · `--positions` · Sıfırla başlayan çok basamaklı ASCII kod

- 0.147.0 · `--positions` · ASCII dışı ondalık rakam

- 0.148.0 · `--positions` · Bilimsel gösterime benzeyen kod

- 0.149.0 · `--positions` · Eksik veri işaretine benzeyen metin

- 0.150.0 · `--positions` · Birden fazla satıra yayılan alan

- 0.151.0 · `--positions` · 15 basamağı aşan ASCII sayı

- 0.152.0 · `--positions` · NFC ile NFKC sonuçları farklı

- 0.153.0 · `--positions` · Harf katlamasıyla uzunluğu değişen metin

- 0.154.0 · `--positions` · Ondalık sıfırla biten sayı

- 0.155.0 · `--positions` · Yıl ay gün biçiminde kod

- 0.156.0 · `--positions` · İşaretli tam sayı

- 0.157.0 · `--positions` · Binlik ayraçlı sayıya benzer kod

- 0.158.0 · `--positions` · Onaltılık sayı öneki

- 0.159.0 · `--positions` · Tek tırnakla başlayan kimlik

- 0.160.0 · `--positions` · Yüzde biçiminde değer

- 0.161.0 · `--positions` · Kesir biçiminde kimlik

- 0.162.0 · `--positions` · ASCII dışı kısa çizgi veya eksi

- 0.163.0 · `--positions` · Birleştirme denetim karakteri

- 0.164.0 · `--positions` · Özel kullanıma ayrılan Unicode kod noktası

- 0.165.0 · `--positions` · Tam genişlikli ASCII karşılığı

- 0.166.0 · `--example` · Art arda iki ASCII boşluğu

- 0.167.0 · `--example` · Sekme karakteri

- 0.168.0 · `--example` · Bölünemez boşluk

- 0.169.0 · `--example` · Sıfır genişlikli boşluk

- 0.170.0 · `--example` · Kod çözme sırasında oluşabilen U+FFFD

- 0.171.0 · `--example` · Metin içindeki U+FEFF

- 0.172.0 · `--example` · Kanonik NFC biçiminde olmayan metin

- 0.173.0 · `--example` · Çift yönlü yazı yönlendirme ve yalıtım karakterleri

- 0.174.0 · `--example` · Görünmez heceleme işareti

- 0.175.0 · `--example` · Sekme ve satır sonu dışındaki C0 denetim karakterleri

- 0.176.0 · `--example` · Başta veya sonda boşluk

- 0.177.0 · `--example` · Boş veya yalnız boşluk içeren alan

- 0.178.0 · `--example` · Sıfırla başlayan çok basamaklı ASCII kod

- 0.179.0 · `--example` · ASCII dışı ondalık rakam

- 0.180.0 · `--example` · Bilimsel gösterime benzeyen kod

- 0.181.0 · `--example` · Eksik veri işaretine benzeyen metin

- 0.182.0 · `--example` · Birden fazla satıra yayılan alan

- 0.183.0 · `--example` · 15 basamağı aşan ASCII sayı

- 0.184.0 · `--example` · NFC ile NFKC sonuçları farklı

- 0.185.0 · `--example` · Harf katlamasıyla uzunluğu değişen metin

- 0.186.0 · `--example` · Ondalık sıfırla biten sayı

- 0.187.0 · `--example` · Yıl ay gün biçiminde kod

- 0.188.0 · `--example` · İşaretli tam sayı

- 0.189.0 · `--example` · Binlik ayraçlı sayıya benzer kod

- 0.190.0 · `--example` · Onaltılık sayı öneki

- 0.191.0 · `--example` · Tek tırnakla başlayan kimlik

- 0.192.0 · `--example` · Yüzde biçiminde değer

- 0.193.0 · `--example` · Kesir biçiminde kimlik

- 0.194.0 · `--example` · ASCII dışı kısa çizgi veya eksi

- 0.195.0 · `--example` · Birleştirme denetim karakteri

- 0.196.0 · `--example` · Özel kullanıma ayrılan Unicode kod noktası

- 0.197.0 · `--example` · Tam genişlikli ASCII karşılığı

- 0.198.0 · `--catalog` · Tüm kuralların adını ve önerisini JSON olarak listeler.

- 0.199.0 · `--self-test` · Yerleşik örneklerin tamamını sınar ve başarısız kuralları bildirir.

## Additional statistics

Count is zero for empty samples. Population standard deviation and unscaled median absolute deviation return null for empty samples.

- `--metric count_pairs` · Eşleşen satır çiftleri

- `--metric count_left_only` · Karşılıksız geçerli sol satırlar

- `--metric count_right_only` · Karşılıksız geçerli sağ satırlar

- `--metric count_ambiguous_new_pairs` · Belirsiz yeni çiftler

- `--metric count_changed_groups` · Yeni çift üreten gruplar

- `--metric count_left_duplicates` · Tekrarlı sol anahtar grupları

- `--metric count_group_pairs` · En büyük anahtar grubundaki çift sayısı

- `--metric count_new_pairs` · Yeni çiftler

- `--metric count_matched_left` · Eşleşen sol satırlar

- `--metric count_new_fanout_left` · Yeni çoklu eşleşen sol satırlar

- `--metric stdev_pairs` · Eşleşen satır çiftleri

- `--metric stdev_left_only` · Karşılıksız geçerli sol satırlar

- `--metric stdev_right_only` · Karşılıksız geçerli sağ satırlar

- `--metric stdev_ambiguous_new_pairs` · Belirsiz yeni çiftler

- `--metric stdev_changed_groups` · Yeni çift üreten gruplar

- `--metric stdev_left_duplicates` · Tekrarlı sol anahtar grupları

- `--metric stdev_group_pairs` · En büyük anahtar grubundaki çift sayısı

- `--metric stdev_new_pairs` · Yeni çiftler

- `--metric stdev_matched_left` · Eşleşen sol satırlar

- `--metric stdev_new_fanout_left` · Yeni çoklu eşleşen sol satırlar

- `--metric mad_pairs` · Eşleşen satır çiftleri

- `--metric mad_left_only` · Karşılıksız geçerli sol satırlar

- `--metric mad_right_only` · Karşılıksız geçerli sağ satırlar

- `--metric mad_ambiguous_new_pairs` · Belirsiz yeni çiftler

- `--metric mad_changed_groups` · Yeni çift üreten gruplar

- `--metric mad_left_duplicates` · Tekrarlı sol anahtar grupları

- `--metric mad_group_pairs` · En büyük anahtar grubundaki çift sayısı

- `--metric mad_new_pairs` · Yeni çiftler

- `--metric mad_matched_left` · Eşleşen sol satırlar

- `--metric mad_new_fanout_left` · Yeni çoklu eşleşen sol satırlar

## Metric limits

Use repeatable inclusive limits with a finite nonnegative decimal. Values are measured automatically. Missing samples fail with unavailable. The limits array contains each verdict. Exit 1 on failed checks and 2 on invalid input. Existing checks remain active.

- `--ceiling mean_pairs=N` · Eşleşen satır çiftleri

- `--ceiling mean_left_only=N` · Karşılıksız geçerli sol satırlar

- `--ceiling mean_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--ceiling mean_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--ceiling mean_changed_groups=N` · Yeni çift üreten gruplar

- `--ceiling mean_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--ceiling mean_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--ceiling mean_new_pairs=N` · Yeni çiftler

- `--ceiling mean_matched_left=N` · Eşleşen sol satırlar

- `--ceiling mean_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--ceiling median_pairs=N` · Eşleşen satır çiftleri

- `--ceiling median_left_only=N` · Karşılıksız geçerli sol satırlar

- `--ceiling median_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--ceiling median_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--ceiling median_changed_groups=N` · Yeni çift üreten gruplar

- `--ceiling median_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--ceiling median_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--ceiling median_new_pairs=N` · Yeni çiftler

- `--ceiling median_matched_left=N` · Eşleşen sol satırlar

- `--ceiling median_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--ceiling p90_pairs=N` · Eşleşen satır çiftleri

- `--ceiling p90_left_only=N` · Karşılıksız geçerli sol satırlar

- `--ceiling p90_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--ceiling p90_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--ceiling p90_changed_groups=N` · Yeni çift üreten gruplar

- `--ceiling p90_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--ceiling p90_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--ceiling p90_new_pairs=N` · Yeni çiftler

- `--ceiling p90_matched_left=N` · Eşleşen sol satırlar

- `--ceiling p90_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--ceiling range_pairs=N` · Eşleşen satır çiftleri

- `--ceiling range_left_only=N` · Karşılıksız geçerli sol satırlar

- `--ceiling range_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--ceiling range_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--ceiling range_changed_groups=N` · Yeni çift üreten gruplar

- `--ceiling range_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--ceiling range_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--ceiling range_new_pairs=N` · Yeni çiftler

- `--ceiling range_matched_left=N` · Eşleşen sol satırlar

- `--ceiling range_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--floor mean_pairs=N` · Eşleşen satır çiftleri

- `--floor mean_left_only=N` · Karşılıksız geçerli sol satırlar

- `--floor mean_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--floor mean_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--floor mean_changed_groups=N` · Yeni çift üreten gruplar

- `--floor mean_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--floor mean_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--floor mean_new_pairs=N` · Yeni çiftler

- `--floor mean_matched_left=N` · Eşleşen sol satırlar

- `--floor mean_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--floor median_pairs=N` · Eşleşen satır çiftleri

- `--floor median_left_only=N` · Karşılıksız geçerli sol satırlar

- `--floor median_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--floor median_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--floor median_changed_groups=N` · Yeni çift üreten gruplar

- `--floor median_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--floor median_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--floor median_new_pairs=N` · Yeni çiftler

- `--floor median_matched_left=N` · Eşleşen sol satırlar

- `--floor median_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--floor p90_pairs=N` · Eşleşen satır çiftleri

- `--floor p90_left_only=N` · Karşılıksız geçerli sol satırlar

- `--floor p90_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--floor p90_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--floor p90_changed_groups=N` · Yeni çift üreten gruplar

- `--floor p90_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--floor p90_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--floor p90_new_pairs=N` · Yeni çiftler

- `--floor p90_matched_left=N` · Eşleşen sol satırlar

- `--floor p90_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--floor range_pairs=N` · Eşleşen satır çiftleri

- `--floor range_left_only=N` · Karşılıksız geçerli sol satırlar

- `--floor range_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--floor range_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--floor range_changed_groups=N` · Yeni çift üreten gruplar

- `--floor range_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--floor range_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--floor range_new_pairs=N` · Yeni çiftler

- `--floor range_matched_left=N` · Eşleşen sol satırlar

- `--floor range_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

Save a previous run with --metric NAME --envelope --report FILE. Supply --baseline FILE --drift NAME=N on the new run. Match inputs and settings yourself. Tool and schema are verified, but settings are not recorded. Both increases and decreases count.

- `--drift mean_pairs=N` · Eşleşen satır çiftleri

- `--drift mean_left_only=N` · Karşılıksız geçerli sol satırlar

- `--drift mean_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--drift mean_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--drift mean_changed_groups=N` · Yeni çift üreten gruplar

- `--drift mean_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--drift mean_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--drift mean_new_pairs=N` · Yeni çiftler

- `--drift mean_matched_left=N` · Eşleşen sol satırlar

- `--drift mean_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--drift median_pairs=N` · Eşleşen satır çiftleri

- `--drift median_left_only=N` · Karşılıksız geçerli sol satırlar

- `--drift median_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--drift median_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--drift median_changed_groups=N` · Yeni çift üreten gruplar

- `--drift median_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--drift median_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--drift median_new_pairs=N` · Yeni çiftler

- `--drift median_matched_left=N` · Eşleşen sol satırlar

- `--drift median_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--drift p90_pairs=N` · Eşleşen satır çiftleri

- `--drift p90_left_only=N` · Karşılıksız geçerli sol satırlar

- `--drift p90_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--drift p90_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--drift p90_changed_groups=N` · Yeni çift üreten gruplar

- `--drift p90_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--drift p90_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--drift p90_new_pairs=N` · Yeni çiftler

- `--drift p90_matched_left=N` · Eşleşen sol satırlar

- `--drift p90_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

- `--drift range_pairs=N` · Eşleşen satır çiftleri

- `--drift range_left_only=N` · Karşılıksız geçerli sol satırlar

- `--drift range_right_only=N` · Karşılıksız geçerli sağ satırlar

- `--drift range_ambiguous_new_pairs=N` · Belirsiz yeni çiftler

- `--drift range_changed_groups=N` · Yeni çift üreten gruplar

- `--drift range_left_duplicates=N` · Tekrarlı sol anahtar grupları

- `--drift range_group_pairs=N` · En büyük anahtar grubundaki çift sayısı

- `--drift range_new_pairs=N` · Yeni çiftler

- `--drift range_matched_left=N` · Eşleşen sol satırlar

- `--drift range_new_fanout_left=N` · Yeni çoklu eşleşen sol satırlar

## --profile FILE

UTF-8 JSON with schema 1, tool "keyfriction" and metrics mapping names to {} or supported numeric bounds. CLI metrics merge. Duplicate bounds are errors. Drift requires --baseline.

- Profile metrics count_ambiguous_new_pairs

- Profile metrics count_changed_groups

- Profile metrics count_group_pairs

- Profile metrics count_left_duplicates

- Profile metrics count_left_only

- Profile metrics count_matched_left

- Profile metrics count_new_fanout_left

- Profile metrics count_new_pairs

- Profile metrics count_pairs

- Profile metrics count_right_only

- Profile metrics mad_ambiguous_new_pairs

- Profile metrics mad_changed_groups

- Profile metrics mad_group_pairs

- Profile metrics mad_left_duplicates

- Profile metrics mad_left_only

- Profile metrics mad_matched_left

- Profile metrics mad_new_fanout_left

- Profile metrics mad_new_pairs

- Profile metrics mad_pairs

- Profile metrics mad_right_only

- Profile metrics mean_ambiguous_new_pairs

- Profile metrics mean_changed_groups

- Profile metrics mean_group_pairs

- Profile metrics mean_left_duplicates

- Profile metrics mean_left_only

- Profile metrics mean_matched_left

- Profile metrics mean_new_fanout_left

- Profile metrics mean_new_pairs

- Profile metrics mean_pairs

- Profile metrics mean_right_only

- Profile metrics median_ambiguous_new_pairs

- Profile metrics median_changed_groups

- Profile metrics median_group_pairs

- Profile metrics median_left_duplicates

- Profile metrics median_left_only

- Profile metrics median_matched_left

- Profile metrics median_new_fanout_left

- Profile metrics median_new_pairs

- Profile metrics median_pairs

- Profile metrics median_right_only

- Profile metrics p90_ambiguous_new_pairs

- Profile metrics p90_changed_groups

- Profile metrics p90_group_pairs

- Profile metrics p90_left_duplicates

- Profile metrics p90_left_only

- Profile metrics p90_matched_left

- Profile metrics p90_new_fanout_left

- Profile metrics p90_new_pairs

- Profile metrics p90_pairs

- Profile metrics p90_right_only

- Profile metrics range_ambiguous_new_pairs

- Profile metrics range_changed_groups

- Profile metrics range_group_pairs

- Profile metrics range_left_duplicates

- Profile metrics range_left_only

- Profile metrics range_matched_left

- Profile metrics range_new_fanout_left

- Profile metrics range_new_pairs

- Profile metrics range_pairs

- Profile metrics range_right_only

- Profile metrics stdev_ambiguous_new_pairs

- Profile metrics stdev_changed_groups

- Profile metrics stdev_group_pairs

- Profile metrics stdev_left_duplicates

- Profile metrics stdev_left_only

- Profile metrics stdev_matched_left

- Profile metrics stdev_new_fanout_left

- Profile metrics stdev_new_pairs

- Profile metrics stdev_pairs

- Profile metrics stdev_right_only

### Profile audit

Map rule names under "audit" to nonnegative integer allowances. A count above the allowance fails. Do not repeat these rules via --audit. See audit.verdicts.

- Profile rules fullwidth-ascii

- Profile rules private-use

- Profile rules join-control

- Profile rules dash-variant

- Profile rules fraction-id

- Profile rules percent-id

- Profile rules apostrophe

- Profile rules hex-id

- Profile rules grouped-number

- Profile rules signed-id

- Profile rules date-like

- Profile rules decimal-id

- Profile rules fold-expansion

- Profile rules compatibility

- Profile rules long-integer

- Profile rules multiline

- Profile rules null-word

- Profile rules exponent

- Profile rules unicode-digit

- Profile rules leading-zero

- Profile rules blank

- Profile rules edge-space

- Profile rules controls

- Profile rules soft-hyphen

- Profile rules bidi

- Profile rules non-nfc

- Profile rules embedded-bom

- Profile rules replacement

- Profile rules zero-width

- Profile rules nbsp

- Profile rules tab

- Profile rules double-space

### Profile warnings

List audit keys under "warn" to record overages without failing the run. Independent failures still apply.

- Profile warn fullwidth-ascii

- Profile warn private-use

- Profile warn join-control

- Profile warn dash-variant

- Profile warn fraction-id

- Profile warn percent-id

- Profile warn apostrophe

- Profile warn hex-id

- Profile warn grouped-number

- Profile warn signed-id

- Profile warn date-like

- Profile warn decimal-id

- Profile warn fold-expansion

- Profile warn compatibility

- Profile warn long-integer

- Profile warn multiline

- Profile warn null-word

- Profile warn exponent

- Profile warn unicode-digit

- Profile warn leading-zero

- Profile warn blank

- Profile warn edge-space

- Profile warn controls

- Profile warn soft-hyphen

- Profile warn bidi

- Profile warn non-nfc

- Profile warn embedded-bom

- Profile warn replacement

- Profile warn zero-width

- Profile warn nbsp

- Profile warn tab

- Profile warn double-space

### Profile flags

Use a list of switch names without leading dashes under "flags". Switches add to CLI options. No input, output, baseline paths or raw key disclosure settings are accepted.

- Profile flags compact

- Profile flags summary

- Profile flags envelope

- Profile flags positions

- Profile flags explain

- Profile flags coverage

- Profile flags cardinality

- Profile flags risk-reasons

- Profile flags check

- Profile flags check-fanout

- Profile flags check-new-pairs

- Profile flags check-many-to-many

### --profile-help

Print a machine-readable capability catalog and exit. This catalog describes the accepted fields. It is not itself an input profile.

- Profile  catalog metrics

- Profile  catalog bounds

- Profile  catalog audit

- Profile  catalog flags

Override the right table separator with --right-delimiter ';'. The left table uses --delimiter or the default comma. Also works with --disk.

Malformed CSV errors include the input side and the physical line where parsing stopped.

Use --skip-left N and --skip-right M for physical preamble lines before each CSV header. Both comparison engines keep original error line numbers.

Use --skip-blank to ignore empty CSV records including before headers. Quoted empty fields and embedded blank lines are preserved.

BOM-marked UTF-16 CSVs work on either side alongside UTF-8. Byte order is detected per file. UTF-32 is rejected explicitly.

Malformed UTF input triggers a second streaming scan to identify the zero-based byte offset in the file. Keep the input unchanged during the scan.

Headers containing NUL now report possible BOM-less UTF-16 or binary data. No byte order is guessed.

Duplicate headers report both one-based file positions. Missing keys report requested key positions without printing column names.

Missing keys suggest up to five file positions matching after trim, case folding and NFC. Suggestions never change the join.

Use --strict-headers to reject distinct headers colliding after trim, Unicode case folding and NFC. Default exact matching remains unchanged.

Empty header records have a dedicated error. Strict header mode rejects whitespace-only names with column positions.

Use --require-data to report empty_left or empty_right and exit 1 for header-only tables. Quoted empty keys still count as data.

Set --min-matched-left N to require N matched left rows per scenario. Duplicate right rows cannot inflate the count. Violations include matched_left_shortfall.

Compare gained_matched_left and lost_matched_left against exact matching. These are left rows, independent of right-side multiplicity.

Use --preserve-matches to fail if any previously matched left row loses its match, even if aggregate coverage grows.

last_step compares each scenario with the same rules minus its final rule, including grid mode. It reports signed changes to matched rows, lost original matches and pairs.

Combine --summary and --risk-reasons for loss_steps, sorted by additional lost left matches. Overlapping grid contexts remain separate.

Coverage includes retention_rate among originally matched rows and recovery_rate among originally unmatched rows including skipped keys. Empty denominators produce null.

Use --min-retention-pct N to require an integer percentage of exact left matches, rounded up to whole rows.

With --show-keys, first_left_steps traces changes to the first sampled left key in each example. Keep this option off for sensitive data.

With --show-keys, first_right_steps and first_equal_step trace the first sampled pair. Step zero means an existing match.

With --show-keys, new_match identifies two distinct sampled keys and the first rule step that actually joined them.

With --show-keys, converged_columns identifies the one-based key position and first rule step making each differing column equal in the new sample match.

Summary with --risk-reasons includes rule_effects comparing each available rule context against the same context without that rule. Use --all for the full grid.

With --all --summary --risk-reasons, pair_effects lists nonzero two-rule contrasts. Each equals the joint result minus both single results plus baseline. Other rules are off.

Use --order-check with at least two rules to compare the full pipeline with its reverse. Differences are reverse minus forward. The reverse is evaluated on the same snapshot.

With --order-check, reverse_order.impactful_swaps lists adjacent swaps that change reported metrics. Index is zero-based. Each additional order requires another evaluation.

Order swaps now include changes in duplicate groups and many-to-many groups, with before and after cardinality across valid keys.

With --cardinality, uniqueness_changes reports sides losing or regaining uniqueness against exact valid keys. Summary uses the full pipeline.

--preserve-unique left|right|both fails on loss of baseline uniqueness in any evaluated scenario. Pre-existing duplicates alone do not fail.

With --summary --cardinality, uniqueness_steps lists each loss or restoration relative to the immediate rule prefix, including grid contexts.

--join-sizes and --join-limit right_anti=N include unmatched right rows, retaining invalid keys. Python callers can use join_sizes(row, include_right_anti=True).

CLI join sizes now include right_semi. --join-limit right_semi=N checks matched right rows without left-side multiplication.

--min-right-coverage PCT checks every scenario against all right rows including skipped keys. Empty tables require zero matches. Shortfalls count rows.

--min-valid-rows N checks both sides for at least N rows with usable keys per scenario, including unmatched valid rows.

--coverage now measures right_all_rate and right_valid_rate. --summary includes baseline and final coverage. Empty denominators yield null.

Summary coverage.lows gives the minimum defined value and its rules for each coverage rate. Ties prefer shorter rule sequences.

Coverage expansion records extra inner rows and multiplication factor per matched source row on both sides. The factor is null with no matches.

--max-expansion bounds inner pairs per matched row on both sides with exact decimal comparison. Violations count excess output rows.

Summary coverage.peak_expansion identifies the highest multiplication per side by exact ratio, breaking ties by rule count then name.

Summary coverage.expansion_steps lists changes in excess output rows against each immediate prefix. Both sides are measured independently.

Coverage unmatched_changes separates changes in valid unmatched rows and skipped rows for each evaluated prefix and side.

Right-side gains, losses, recovery and retention now distinguish turnover from net changes compared with exact matches.

--preserve-right-matches fails on any lost originally matched right row even if new matches offset the loss.

--min-right-retention-pct PCT checks retention of original right matches. Newly matched rows cannot compensate for losses. The required count rounds up.

Retention gates report retention_checks per scenario and side, with the original, required and retained counts plus the shortfall and verdict.

Retention reports identify passing-to-failing transitions along evaluated transformation prefixes.

Summary reports the worst retention check per configured side, preferring the shortest transformation path when shortfalls tie.

Retention checks include signed margin and a closest-retention summary that identifies the tightest threshold even when all scenarios pass.

Retention summary reports tested, passed and failed scenario counts jointly and per configured side.

Retention gates can combine independent absolute row floors with percentage thresholds on either side.

Add a minimum matched-right row gate independent of pair counts and existing left or retention limits.

Summary includes both sides' minimum and maximum matched-row counts with shortest witnessing transformation paths.

[MIT license](LICENSE)
