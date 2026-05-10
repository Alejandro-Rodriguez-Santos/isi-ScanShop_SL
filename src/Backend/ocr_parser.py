import re
import logging
from typing import List, Dict, Any
from dateutil.parser import parse

logging.basicConfig(level=logging.INFO, format="[OCR] %(message)s")
logger = logging.getLogger(__name__)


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
        "currency": "EUR",  # Por defecto EUR en España
    }

    # Asumimos que el vendedor suele estar en la primera o segunda línea
    # Limpiamos cosas que puedan ser ruido como signos de puntuación sueltos
    possible_vendors = [
        line.strip()
        for line in text_lines[:3]
        if len(line.strip()) > 3 and not re.search(r"\d", line)
    ]
    if possible_vendors:
        fields["vendor"] = possible_vendors[0]
        logger.info(f"Vendor detectado: {fields['vendor']}")

    # Expresiones regulares para fechas en formatos españoles
    # DD/MM/YY, DD/MM/YYYY, DD-MM-YYYY, etc.
    date_regexes = [
        r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b",
        r"\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b",
    ]

    # Expresiones regulares para el importe total
    # Buscamos palabras clave como "TOTAL", "IMPORTE" seguidas de un número (con coma o punto decimal)
    # Ejemplo: TOTAL 23,45 o IMPORTE: 23.45 €
    total_regexes = [
        r"(?i)(?:total|importe|suma|subtotal|base imponible)\s*[:;]?\s*(\d+[.,]\d{2})\s*[€$£]?",
        r"(?i)total\s+a\s+pagar\s*[:;]?\s*(\d+[.,]\d{2})\s*[€$£]?",
        r"(?i)(?:total|importe|suma|subtotal)\s+(\d+[.,]\d{2})",
    ]

    total_line_regex = r"(?i)\btotal\b|importe|suma|subtotal"

    pay_words = [
        "entregado",
        "efectivo",
        "cambio",
        "pagado",
        "tarjeta",
        "visa",
        "mastercard",
        "debito",
        "credito",
        "uevo",
        "recibido",
        "devolucion",
    ]

    all_amounts = []
    amount_regex = r"\b(\d+[.,]\d{2})\b"

    for i, line in enumerate(text_lines):
        line_lower = line.lower()

        if not fields["ticket_date"]:
            for regex in date_regexes:
                match = re.search(regex, line)
                if match:
                    date_str = match.group(0)
                    try:
                        parsed_date = parse(date_str, dayfirst=True)
                        fields["ticket_date"] = parsed_date.strftime("%Y-%m-%d")
                        logger.info(
                            f"Fecha detectada: {fields['ticket_date']} (original: {
                                date_str
                            })"
                        )
                        break
                    except Exception as e:
                        logger.warning(f"Error al parsear fecha '{date_str}': {e}")

        is_payment_line = any(word in line_lower for word in pay_words)

        if not fields["total_amount"]:
            for regex in total_regexes:
                match = re.search(regex, line)
                if match:
                    amount_str = match.group(1).replace(",", ".")
                    fields["total_amount"] = float(amount_str)
                    logger.info(
                        f"Total detectado (patrón explícito): {fields['total_amount']}"
                    )
                    break

        if not fields["total_amount"]:
            has_total_keyword = re.search(total_line_regex, line)
            if has_total_keyword:
                current_line_amount = re.search(r"(\d+[.,]\d{2})", line)
                if current_line_amount:
                    amount_str = current_line_amount.group(1).replace(",", ".")
                    fields["total_amount"] = float(amount_str)
                    logger.info(
                        f"Total detectado (misma línea): {fields['total_amount']}"
                    )
                elif i + 1 < len(text_lines):
                    next_line = text_lines[i + 1]
                    amount_match = re.search(r"(\d+[.,]\d{2})", next_line)
                    if amount_match:
                        amount_str = amount_match.group(1).replace(",", ".")
                        fields["total_amount"] = float(amount_str)
                        logger.info(
                            f"Total detectado (siguiente línea): {fields['total_amount']}"
                        )

        matches_amount = re.findall(amount_regex, line)
        for m in matches_amount:
            amount = float(m.replace(",", "."))
            all_amounts.append(amount)
            if is_payment_line:
                logger.debug(f"Importe encontrado (línea de pago): {m}")
            else:
                logger.debug(f"Importe encontrado (candidato): {m}")

    if not fields["total_amount"] and all_amounts:
        candidates = [a for a in all_amounts if a < 1000]
        if candidates:
            fields["total_amount"] = max(candidates)
            logger.info(
                f"Total detectado (fallback - máximo candidatos): {fields['total_amount']}"
            )
        else:
            fields["total_amount"] = max(all_amounts)
            logger.warning(
                f"Total detectado (fallback - máximo global): {fields['total_amount']}"
            )
        logger.info(f"Todos los importes: {all_amounts}")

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
        "vendor": 0.70 if fields["vendor"] else 0.0,
    }

    return {
        "text": full_text,
        "lines": text_lines,
        "language": "es",
        "fields": fields,
        "confidence": confidence,
        "error": None,
    }
