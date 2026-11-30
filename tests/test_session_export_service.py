import pytest

from app.services.session_export_service import sanitize_spreadsheet_text, sanitize_xlsx_text


@pytest.mark.parametrize(
    "value, expected",
    [
        (None, ""),
        ("Before\x01After", "BeforeAfter"),
        ("\x0b=1+1", "'=1+1"),
        ("\ufffe+1", "'+1"),
        ("Before\ud800After\uffff", "BeforeAfter"),
        ("Line 1\nLine 2\tEnd\r", "Line 1\nLine 2\tEnd\r"),
        ("\t=1+1", "'\t=1+1"),
        ("@SUM(A1)", "'@SUM(A1)"),
    ],
)
def test_xlsx_sanitization_handles_xml_and_formula_characters(value, expected):
    assert sanitize_xlsx_text(value) == expected


def test_csv_sanitization_preserves_control_characters():
    assert sanitize_spreadsheet_text("Before\x01After") == "Before\x01After"
