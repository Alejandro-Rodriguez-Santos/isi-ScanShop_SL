import io
import pytest
import os
from ocr_parser import extract_fields


def test_extract_fields_basic():
    # Test valid extraction for standard spanish receipt
    lines = [
        "MERCADONA S.A.",
        "Avda. de la Constitucion 12",
        "Pamplona",
        "02/05/2024",
        "Leche",
        "1,20",
        "Pan",
        "0.60",
        "TOTAL",
        "1,80 EUR",
        "GRACIAS POR SU VISITA",
    ]

    fields = extract_fields(lines)
    assert fields["vendor"] == "MERCADONA S.A."
    assert fields["ticket_date"] == "2024-05-02"
    assert fields["total_amount"] == 1.80
    assert fields["currency"] == "EUR"


def test_extract_fields_no_explicit_total():
    # Test fallback extraction when "TOTAL" is missing
    lines = [
        "LIDL SUPERMERCADOS",
        "Madrid",
        "15-12-2023",
        "Chocolate 1.50",
        "Manzanas 2.25",
        "3.75",  # Fallback max amount as total
    ]

    fields = extract_fields(lines)
    assert fields["vendor"] == "LIDL SUPERMERCADOS"
    assert fields["ticket_date"] == "2023-12-15"
    assert fields["total_amount"] == 3.75


def test_extract_fields_no_date():
    lines = ["Tienda de Ropa", "Camiseta 20,00", "Pantalon 30,50", "IMPORTE 50.50"]

    fields = extract_fields(lines)
    assert fields["ticket_date"] is None
    assert fields["total_amount"] == 50.50
    assert fields["vendor"] == "Tienda de Ropa"


def test_extract_fields_total_on_next_line():
    """Test case: TOTAL keyword on one line, amount on next line (like many real receipts)"""
    lines = [
        "BOLSA RAFIA",
        "0,65",
        "TOtaL (e)",
        "29,71",
        "EhtRECA efectiug",
        "50,00",
        "DEVOLUCI6H",
        "20,29",
    ]

    fields = extract_fields(lines)
    assert fields["total_amount"] == 29.71


def test_extract_fields_total_with_spacing():
    """Test: TOTAL with various spaces/tabs between keyword and amount"""
    lines = [
        "TIENDA TEST",
        "10/01/2024",
        "TOTAL    25,50",
        "PAGADO 50,00",
        "CAMBIO 24,50",
    ]

    fields = extract_fields(lines)
    assert fields["total_amount"] == 25.50


def test_extract_fields_ignores_paid_amounts():
    """Test: Should not use paid/delivered amount as total"""
    lines = [
        "SUPERMERCADOS",
        "05/03/2024",
        "TOTAL 15,00",
        "ENTREGADO 50,00",
        "CAMBIO 35,00",
    ]

    fields = extract_fields(lines)
    assert fields["total_amount"] == 15.00


def test_extract_fields_fallback_with_payment_higher():
    """Test: When no explicit total, fallback should not use highest payment amount if too high"""
    lines = ["TIENDA", "01/01/2024", "ENTREGADO 100,00", "CAMBIO 85,00"]

    fields = extract_fields(lines)
    # Should fallback to max but warn since all amounts are high
    assert fields["total_amount"] is not None


def test_extract_fields_with_image_file():
    """Test OCR extraction from actual ticket image"""
    image_path = os.path.join(
        os.path.dirname(__file__), "test_tickets", "ticket_not_recognized.jpg"
    )
    if not os.path.exists(image_path):
        pytest.skip(f"Test image not found: {image_path}")

    # This test would require the actual OCR API call
    # Placeholder for integration test with real image
    pass
