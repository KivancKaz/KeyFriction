import unittest
import keyfriction as app


class Checks(unittest.TestCase):
    def verify(self, rule, sample):
        audit = app.Audit([rule, rule])
        audit.check("demo/clean.txt", index=0)
        for i in range(1, 14):
            audit.check(sample, index=i)
        self.assertEqual(audit.counts[rule], 13)
        self.assertEqual(audit.examples[rule], [dict(index=i) for i in range(1, 11)])
        self.assertNotIn("examples", audit.report(True))

    def test_double_space(self):
        self.verify("double-space", 'a  b')

    def test_tab(self):
        self.verify("tab", 'a\tb')

    def test_nbsp(self):
        self.verify("nbsp", 'a\xa0b')

    def test_zero_width(self):
        self.verify("zero-width", 'a\u200bb')

    def test_replacement(self):
        self.verify("replacement", 'a�b')

    def test_embedded_bom(self):
        self.verify("embedded-bom", 'a\ufeffb')

    def test_non_nfc(self):
        self.verify("non-nfc", 'é')

    def test_bidi(self):
        self.verify("bidi", 'a\u202eb')

    def test_soft_hyphen(self):
        self.verify("soft-hyphen", 'a\xadb')

    def test_controls(self):
        self.verify("controls", 'a\x01b')

    def test_edge_space(self):
        self.verify("edge-space", ' A')

    def test_blank(self):
        self.verify("blank", '   ')

    def test_leading_zero(self):
        self.verify("leading-zero", '007')

    def test_unicode_digit(self):
        self.verify("unicode-digit", '１２')

    def test_exponent(self):
        self.verify("exponent", '1e03')

    def test_null_word(self):
        self.verify("null-word", 'NULL')

    def test_multiline(self):
        self.verify("multiline", 'a\nb')

    def test_long_integer(self):
        self.verify("long-integer", '1234567890123456')

    def test_compatibility(self):
        self.verify("compatibility", '①')

    def test_fold_expansion(self):
        self.verify("fold-expansion", 'Straße')

    def test_decimal_id(self):
        self.verify("decimal-id", '007.0')

    def test_date_like(self):
        self.verify("date-like", '2026-01-01')

    def test_signed_id(self):
        self.verify("signed-id", '+73')

    def test_grouped_number(self):
        self.verify("grouped-number", '1,234')

    def test_hex_id(self):
        self.verify("hex-id", '0xF1')

    def test_apostrophe(self):
        self.verify("apostrophe", "'123")

    def test_percent_id(self):
        self.verify("percent-id", '10%')

    def test_fraction_id(self):
        self.verify("fraction-id", '3/4')

    def test_dash_variant(self):
        self.verify("dash-variant", 'A−B')

    def test_join_control(self):
        self.verify("join-control", 'a\u200db')

    def test_private_use(self):
        self.verify("private-use", 'x\ue001')

    def test_fullwidth_ascii(self):
        self.verify("fullwidth-ascii", 'ＡB')
