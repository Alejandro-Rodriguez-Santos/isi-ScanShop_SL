import re
from typing import List, Dict, Any
from dateutil.parser import parse

def extract_fields(text_lines: List[str]) -> Dict[str, Any]:
    """
    Extrea campos específicos de una lista de líneas de texto de un ticket.
    Se espera que el ticket esté en español.
    Campos a extraer:
    - total_amount (Monto total del ticket)
    - ticket_date (Fecha del ticket)
    - vendor (Nombre del comercio)
    - currency (Moneda, usualmente EUR)
    """
    fields = {
        "total_amount": None,
        "ticket_date": None,
        "vendor": None,
        "currency": "EUR"  # Por defecto EUR en España
    }

    # Asumimos que el vendedor suele estar en la primera o segunda línea
    # Limpiamos cosas que puedan ser ruido como signos de puntuación sueltos
    possible_vendors = [line.strip() for line in text_lines[:3] if len(line.strip()) > 3 and not re.search(r'\d', line)]
    if possible_vendors:
        fields["vendor"] = possible_vendors[0]

    # Expresiones regulares para fechas en formatos españoles
    # DD/MM/YY, DD/MM/YYYY, DD-MM-YYYY, etc.
    date_regexes = [
        r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b',
        r'\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b'
    ]
    
    # Expresiones regulares para el importe total
    # Buscamos palabras clave como "TOTAL", "IMPORTE" seguidas de un número (con coma o punto decimal)
    # Ejemplo: TOTAL 23,45 o IMPORTE: 23.45 €
    total_regexes = [
        r'(?i)(?:total|importe)\s*:?\s*(\d+[.,]\d{2})\b',
        r'(?i)(?:total a pagar)\s*:?\s*(\d+[.,]\d{2})\b'
    ]
    
    # Si no encontramos "TOTAL", la mayor cantidad suele ser el total (esto es heurístico, podría fallar si hay importes pagados)
    all_amounts = []
    amount_regex = r'\b(\d+[.,]\d{2})\b'

    for line in text_lines:
        # Detectar fecha
        if not fields["ticket_date"]:
            for regex in date_regexes:
                match = re.search(regex, line)
                if match:
                    try:
                        # Intenta parsear la fecha, dateutil la convierte a objeto datetime
                        date_str = match.group(0)
                        # Reemplazamos guiones o barras por estandar
                        parsed_date = parse(date_str, dayfirst=True)
                        fields["ticket_date"] = parsed_date.strftime("%Y-%m-%d")
                        break
                    except Exception:
                        pass
        
        # Detectar totales explícitos
        if not fields["total_amount"]:
            for regex in total_regexes:
                match = re.search(regex, line)
                if match:
                    amount_str = match.group(1).replace(',', '.')
                    fields["total_amount"] = float(amount_str)
                    break
        
        # Guardar todos los importes encontrados
        matches_amount = re.findall(amount_regex, line)
        for m in matches_amount:
            all_amounts.append(float(m.replace(',', '.')))

    # Si no ubicamos "TOTAL" explícito, tomamos el número heurístico más grande que encontramos
    # (a veces esto puede ser el total o el entregado/cambio, pero es un fallback)
    if not fields["total_amount"] and all_amounts:
        # Algunos tickets tienen el "PAGADO" que puede ser mayor o igual al total
        # pero normalmente el total es el importe de los ítems.
        fields["total_amount"] = max(all_amounts)

    return fields

def parse_ocr_text(text_lines: List[str]) -> Dict[str, Any]:
    """
    Formatea la respuesta del OCR con los campos esperados.
    """
    full_text = "\n".join(text_lines)
    fields = extract_fields(text_lines)

    # Añadimos un valor 'fake' de confianzas
    confidence = {
        "total_amount": 0.85 if fields["total_amount"] else 0.0,
        "ticket_date": 0.90 if fields["ticket_date"] else 0.0,
        "vendor": 0.70 if fields["vendor"] else 0.0
    }

    return {
        "text": full_text,
        "lines": text_lines,
        "language": "es",
        "fields": fields,
        "confidence": confidence,
        "error": None
    }
