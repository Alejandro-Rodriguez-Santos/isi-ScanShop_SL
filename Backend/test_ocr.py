import io
import pytest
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
        "GRACIAS POR SU VISITA"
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
        "3.75" # Fallback max amount as total
    ]
    
    fields = extract_fields(lines)
    assert fields["vendor"] == "LIDL SUPERMERCADOS"
    assert fields["ticket_date"] == "2023-12-15"
    assert fields["total_amount"] == 3.75

def test_extract_fields_no_date():
    lines = [
        "Tienda de Ropa",
        "Camiseta 20,00",
        "Pantalon 30,50",
        "IMPORTE 50.50"
    ]
    
    fields = extract_fields(lines)
    assert fields["ticket_date"] is None
    assert fields["total_amount"] == 50.50
    assert fields["vendor"] == "Tienda de Ropa"

