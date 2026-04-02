import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.parser_service import ParserService


class MockSession:
    def add(self, obj): pass
    def flush(self): pass
    def commit(self): pass


class FakeOCRRaw:
    def __init__(self, text):
        self.id = 1
        self.raw_text = text


class FakeReceipt:
    def __init__(self):
        self.id = 1


def make_ocr_raw(text):
    return FakeOCRRaw(text)


def make_receipt():
    return FakeReceipt()


def test_parse_simple_line():
    parser = ParserService()
    db = MockSession()
    ocr = make_ocr_raw("VOLLMILCH 3,5%  1,09")
    receipt = make_receipt()
    items = parser.parse(ocr, receipt, db)
    assert len(items) >= 1
    item = items[0]
    assert item.price == 1.09
    assert "VOLLMILCH" in item.product_label.upper()


def test_parse_quantity():
    parser = ParserService()
    db = MockSession()
    ocr = make_ocr_raw("2x JOGHURT NATUR  0,49")
    receipt = make_receipt()
    items = parser.parse(ocr, receipt, db)
    assert len(items) >= 1
    assert items[0].quantity == 2.0
    assert items[0].price == 0.49


def test_skip_total_line():
    parser = ParserService()
    db = MockSession()
    ocr = make_ocr_raw("MILCH 1L  1,09\nSUMME  EUR  23,45\nBAR  23,45")
    receipt = make_receipt()
    items = parser.parse(ocr, receipt, db)
    labels = [i.product_label.upper() for i in items]
    assert not any("SUMME" in l for l in labels)


def test_parse_german_receipt_block():
    text = """LIDL FILIALE 1234
VOLLMILCH 3,5%  1,09
BUTTER 250G  1,99
BANANEN  1,39
SPAGHETTI 500G  0,59
2x JOGHURT  0,65
SUMME  5,71
BAR  6,00"""
    parser = ParserService()
    db = MockSession()
    ocr = make_ocr_raw(text)
    receipt = make_receipt()
    items = parser.parse(ocr, receipt, db)
    assert len(items) >= 4


def test_discount_line():
    parser = ParserService()
    db = MockSession()
    ocr = make_ocr_raw("MILCH 1L  1,09\nRABATT  -0,50\nSUMME  0,59")
    receipt = make_receipt()
    items = parser.parse(ocr, receipt, db)
    product_names = [i.product_label.upper() for i in items]
    assert any("MILCH" in n for n in product_names)
