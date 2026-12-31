import unittest
import keyfriction as app


class Review(unittest.TestCase):
    def advice(self, key, sample):
        a = app.Audit([key], explain=True)
        a.check(sample)
        self.assertIn(key, a.report(True)["advice"])
        self.assertNotIn("advice", app.Audit([key]).report(False))

    def test_0_double_space(self):
        self.advice("double-space", 'a  b')

    def test_0_tab(self):
        self.advice("tab", 'a\tb')

    def test_0_nbsp(self):
        self.advice("nbsp", 'a\xa0b')

    def test_0_zero_width(self):
        self.advice("zero-width", 'a\u200bb')

    def test_0_replacement(self):
        self.advice("replacement", 'a�b')

    def test_0_embedded_bom(self):
        self.advice("embedded-bom", 'a\ufeffb')

    def test_0_non_nfc(self):
        self.advice("non-nfc", 'é')

    def test_0_bidi(self):
        self.advice("bidi", 'a\u202eb')

    def test_0_soft_hyphen(self):
        self.advice("soft-hyphen", 'a\xadb')

    def test_0_controls(self):
        self.advice("controls", 'a\x01b')

    def test_0_edge_space(self):
        self.advice("edge-space", ' A')

    def test_0_blank(self):
        self.advice("blank", '   ')

    def test_0_leading_zero(self):
        self.advice("leading-zero", '007')

    def test_0_unicode_digit(self):
        self.advice("unicode-digit", '１２')

    def test_0_exponent(self):
        self.advice("exponent", '1e03')

    def test_0_null_word(self):
        self.advice("null-word", 'NULL')

    def test_0_multiline(self):
        self.advice("multiline", 'a\nb')

    def test_0_long_integer(self):
        self.advice("long-integer", '1234567890123456')

    def test_0_compatibility(self):
        self.advice("compatibility", '①')

    def test_0_fold_expansion(self):
        self.advice("fold-expansion", 'Straße')

    def test_0_decimal_id(self):
        self.advice("decimal-id", '007.0')

    def test_0_date_like(self):
        self.advice("date-like", '2026-01-01')

    def test_0_signed_id(self):
        self.advice("signed-id", '+73')

    def test_0_grouped_number(self):
        self.advice("grouped-number", '1,234')

    def test_0_hex_id(self):
        self.advice("hex-id", '0xF1')

    def test_0_apostrophe(self):
        self.advice("apostrophe", "'123")

    def test_0_percent_id(self):
        self.advice("percent-id", '10%')

    def test_0_fraction_id(self):
        self.advice("fraction-id", '3/4')

    def test_0_dash_variant(self):
        self.advice("dash-variant", 'A−B')

    def test_0_join_control(self):
        self.advice("join-control", 'a\u200db')

    def test_0_private_use(self):
        self.advice("private-use", 'x\ue001')

    def test_0_fullwidth_ascii(self):
        self.advice("fullwidth-ascii", 'ＡB')

    def span(self, rule, sample, expected):
        audit = app.Audit([rule], positions=True)
        audit.check(sample)
        self.assertEqual(audit.examples[rule], [{"span": expected}])

    def test_1_double_space(self):
        self.span("double-space", 'a  b', [1, 3])

    def test_1_tab(self):
        self.span("tab", 'a\tb', [1, 2])

    def test_1_nbsp(self):
        self.span("nbsp", 'a\xa0b', [1, 2])

    def test_1_zero_width(self):
        self.span("zero-width", 'a\u200bb', [1, 2])

    def test_1_replacement(self):
        self.span("replacement", 'a�b', [1, 2])

    def test_1_embedded_bom(self):
        self.span("embedded-bom", 'a\ufeffb', [1, 2])

    def test_1_non_nfc(self):
        self.span("non-nfc", 'é', [0, 2])

    def test_1_bidi(self):
        self.span("bidi", 'a\u202eb', [1, 2])

    def test_1_soft_hyphen(self):
        self.span("soft-hyphen", 'a\xadb', [1, 2])

    def test_1_controls(self):
        self.span("controls", 'a\x01b', [1, 2])

    def test_1_edge_space(self):
        self.span("edge-space", ' A', [0, 1])

    def test_1_blank(self):
        self.span("blank", '   ', [0, 3])

    def test_1_leading_zero(self):
        self.span("leading-zero", '007', [0, 3])

    def test_1_unicode_digit(self):
        self.span("unicode-digit", '１２', [0, 2])

    def test_1_exponent(self):
        self.span("exponent", '1e03', [0, 4])

    def test_1_null_word(self):
        self.span("null-word", 'NULL', [0, 4])

    def test_1_multiline(self):
        self.span("multiline", 'a\nb', [1, 2])

    def test_1_long_integer(self):
        self.span("long-integer", '1234567890123456', [0, 16])

    def test_1_compatibility(self):
        self.span("compatibility", '①', [0, 1])

    def test_1_fold_expansion(self):
        self.span("fold-expansion", 'Straße', [0, 6])

    def test_1_decimal_id(self):
        self.span("decimal-id", '007.0', [0, 5])

    def test_1_date_like(self):
        self.span("date-like", '2026-01-01', [0, 10])

    def test_1_signed_id(self):
        self.span("signed-id", '+73', [0, 3])

    def test_1_grouped_number(self):
        self.span("grouped-number", '1,234', [0, 5])

    def test_1_hex_id(self):
        self.span("hex-id", '0xF1', [0, 4])

    def test_1_apostrophe(self):
        self.span("apostrophe", "'123", [0, 1])

    def test_1_percent_id(self):
        self.span("percent-id", '10%', [0, 3])

    def test_1_fraction_id(self):
        self.span("fraction-id", '3/4', [0, 3])

    def test_1_dash_variant(self):
        self.span("dash-variant", 'A−B', [1, 2])

    def test_1_join_control(self):
        self.span("join-control", 'a\u200db', [1, 2])

    def test_1_private_use(self):
        self.span("private-use", 'x\ue001', [1, 2])

    def test_1_fullwidth_ascii(self):
        self.span("fullwidth-ascii", 'ＡB', [0, 1])

    def example(self, key):
        result = app.run_example(key)
        self.assertTrue(result["passed"])
        self.assertIsNotNone(result["span"])
        self.assertNotEqual(result["flagged"], result["clean"])

    def test_2_double_space(self):
        self.example("double-space")

    def test_2_tab(self):
        self.example("tab")

    def test_2_nbsp(self):
        self.example("nbsp")

    def test_2_zero_width(self):
        self.example("zero-width")

    def test_2_replacement(self):
        self.example("replacement")

    def test_2_embedded_bom(self):
        self.example("embedded-bom")

    def test_2_non_nfc(self):
        self.example("non-nfc")

    def test_2_bidi(self):
        self.example("bidi")

    def test_2_soft_hyphen(self):
        self.example("soft-hyphen")

    def test_2_controls(self):
        self.example("controls")

    def test_2_edge_space(self):
        self.example("edge-space")

    def test_2_blank(self):
        self.example("blank")

    def test_2_leading_zero(self):
        self.example("leading-zero")

    def test_2_unicode_digit(self):
        self.example("unicode-digit")

    def test_2_exponent(self):
        self.example("exponent")

    def test_2_null_word(self):
        self.example("null-word")

    def test_2_multiline(self):
        self.example("multiline")

    def test_2_long_integer(self):
        self.example("long-integer")

    def test_2_compatibility(self):
        self.example("compatibility")

    def test_2_fold_expansion(self):
        self.example("fold-expansion")

    def test_2_decimal_id(self):
        self.example("decimal-id")

    def test_2_date_like(self):
        self.example("date-like")

    def test_2_signed_id(self):
        self.example("signed-id")

    def test_2_grouped_number(self):
        self.example("grouped-number")

    def test_2_hex_id(self):
        self.example("hex-id")

    def test_2_apostrophe(self):
        self.example("apostrophe")

    def test_2_percent_id(self):
        self.example("percent-id")

    def test_2_fraction_id(self):
        self.example("fraction-id")

    def test_2_dash_variant(self):
        self.example("dash-variant")

    def test_2_join_control(self):
        self.example("join-control")

    def test_2_private_use(self):
        self.example("private-use")

    def test_2_fullwidth_ascii(self):
        self.example("fullwidth-ascii")

    def test_3_double_space(self):
        import contextlib, io, json
        with contextlib.redirect_stdout(io.StringIO()) as buf, self.assertRaises(SystemExit) as e:
            app.main(["--catalog"])
        self.assertEqual(e.exception.code, 0)
        self.assertEqual([r["rule"] for r in json.loads(buf.getvalue())], sorted(app.AUDITS))

    def test_3_tab(self):
        import contextlib, io, json
        from unittest.mock import patch
        key = next(iter(app.AUDITS))
        with patch.dict(app.EXAMPLES, {key: ("same", "same")}), contextlib.redirect_stdout(io.StringIO()) as buf, self.assertRaises(SystemExit) as e:
            app.main(["--self-test"])
        self.assertEqual(e.exception.code, 1)
        self.assertEqual(json.loads(buf.getvalue())["failed"], [key])
