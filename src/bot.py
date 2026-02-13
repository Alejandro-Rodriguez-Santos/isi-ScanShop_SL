import os
import logging
import re
import shutil
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)
import easyocr

from src.database import save_ticket

# Configuración de logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Estados de la conversación
WAITING_PHOTO, WAITING_EDIT_SELECTION, WAITING_NEW_VALUE = range(3)

# Inicializar EasyOCR Reader a nivel global
reader = easyocr.Reader(['es', 'en'], gpu=False)

@dataclass
class Ticket:
    merchant: Optional[str] = None
    date: Optional[str] = None
    total: Optional[str] = None
    raw_text: str = ""

    def to_summary(self) -> str:
        return (
            f"🏷 **Comercio:** {self.merchant or 'No detectado'}\n"
            f"📅 **Fecha:** {self.date or 'No detectada'}\n"
            f"💰 **Total:** {self.total or 'No detectado'}\n\n"
            f"📝 **Texto extraído:**\n{self.raw_text[:200]}..."
        )

def extract_fields(text_lines: List[str]) -> Ticket:
    """Extrae campos básicos usando regex y heurísticas."""
    full_text = "\n".join(text_lines)
    ticket = Ticket(raw_text=full_text)
    
    # Heurística para el comercio: suele ser la primera línea con texto significativo
    for line in text_lines[:3]:
        clean_line = line.strip()
        if len(clean_line) > 3 and not any(c.isdigit() for c in clean_line[:3]):
            ticket.merchant = clean_line
            break
            
    # Regex para fechas (DD/MM/YYYY, DD-MM-YYYY, etc.)
    date_pattern = r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b'
    date_match = re.search(date_pattern, full_text)
    if date_match:
        ticket.date = date_match.group(1)
        
    # Regex para importe total
    # Busca palabras clave seguidas de un número con decimales
    total_patterns = [
        r'(?i)(?:total|importe|total eur|suma)[:\s]*([\d,.]+)',
        r'\b(\d+[.,]\d{2})\b\s*(?:€|EUR)?$' # Números al final de línea con decimales
    ]
    
    possible_totals = []
    for pattern in total_patterns:
        matches = re.findall(pattern, full_text)
        for m in matches:
            # Limpiar el número (cambiar coma por punto si hace falta)
            clean_val = m.replace(',', '.')
            try:
                val = float(clean_val)
                possible_totals.append(val)
            except ValueError:
                continue
    
    if possible_totals:
        # El total suele ser el valor más alto en el ticket
        ticket.total = f"{max(possible_totals):.2f}€"
        
    return ticket

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Maneja el comando /start."""
    await update.message.reply_text("👋 ¡Hola! Envíame una foto de tu ticket y extraeré la información.")
    return WAITING_PHOTO

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Descarga la foto, realiza el OCR y muestra resultados."""
    photo_file = await update.message.photo[-1].get_file()
    user_id = update.effective_user.id
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Crear carpetas si no existen
    os.makedirs("tmp", exist_ok=True)
    os.makedirs("tickets", exist_ok=True)
    
    # Nombre temporal único
    tmp_file_path = f"tmp/{user_id}_{timestamp}.jpg"
    await photo_file.download_to_drive(tmp_file_path)
    
    processing_msg = await update.message.reply_text("🔍 Procesando ticket con OCR...")
    
    try:
        results = reader.readtext(tmp_file_path, detail=0)
        if results:
            ticket = extract_fields(results)
            context.user_data['current_ticket'] = ticket
            context.user_data['tmp_image_path'] = tmp_file_path
            
            keyboard = [
                [InlineKeyboardButton("✏️ Editar Comercio", callback_data="edit_merchant")],
                [InlineKeyboardButton("📅 Editar Fecha", callback_data="edit_date")],
                [InlineKeyboardButton("💰 Editar Total", callback_data="edit_total")],
                [InlineKeyboardButton("✅ Confirmar", callback_data="confirm_ticket")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                ticket.to_summary(),
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return WAITING_EDIT_SELECTION
        else:
            if os.path.exists(tmp_file_path):
                os.remove(tmp_file_path)
            await update.message.reply_text("❌ No se encontró texto en la imagen. Inténtalo de nuevo.")
            return WAITING_PHOTO
            
    except Exception as e:
        logging.error(f"Error durante el OCR: {e}")
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)
        await update.message.reply_text("⚠️ Hubo un error al procesar la imagen.")
        return WAITING_PHOTO
    finally:
        await processing_msg.delete()

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Maneja los clics en los botones de edición y confirmación."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    if data == "confirm_ticket":
        ticket = context.user_data.get('current_ticket')
        tmp_path = context.user_data.get('tmp_image_path')
        
        if ticket and tmp_path and os.path.exists(tmp_path):
            user_id = update.effective_user.id
            chat_id = update.effective_chat.id
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            final_filename = f"{user_id}_{timestamp}.jpg"
            final_path = os.path.join("tickets", final_filename)
            
            # Mover imagen a carpeta definitiva
            shutil.move(tmp_path, final_path)
            
            # Guardar en BBDD
            save_ticket(
                user_id=user_id,
                chat_id=chat_id,
                merchant=ticket.merchant,
                date=ticket.date,
                total=ticket.total,
                image_path=final_path,
                raw_text=ticket.raw_text
            )
            
            await query.edit_message_text(f"✅ Ticket guardado correctamente en la base de datos.\nImagen: `{final_filename}`", parse_mode='Markdown')
        else:
            await query.edit_message_text("❌ Hubo un error al guardar el ticket. Es posible que la imagen ya no esté disponible.")
            
        return WAITING_PHOTO
    
    context.user_data['editing_field'] = data
    field_names = {
        "edit_merchant": "el nombre del comercio",
        "edit_date": "la fecha",
        "edit_total": "el importe total"
    }
    
    await query.message.reply_text(f"Dime el nuevo valor para {field_names[data]}:")
    return WAITING_NEW_VALUE

async def update_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Actualiza el campo editado y vuelve a mostrar el resumen."""
    new_value = update.message.text
    field = context.user_data.get('editing_field')
    ticket = context.user_data.get('current_ticket')
    
    if field == "edit_merchant":
        ticket.merchant = new_value
    elif field == "edit_date":
        ticket.date = new_value
    elif field == "edit_total":
        ticket.total = new_value
        
    keyboard = [
        [InlineKeyboardButton("✏️ Editar Comercio", callback_data="edit_merchant")],
        [InlineKeyboardButton("📅 Editar Fecha", callback_data="edit_date")],
        [InlineKeyboardButton("💰 Editar Total", callback_data="edit_total")],
        [InlineKeyboardButton("✅ Confirmar", callback_data="confirm_ticket")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "✅ Campo actualizado.\n\n" + ticket.to_summary(),
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    return WAITING_EDIT_SELECTION

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancela la conversación."""
    await update.message.reply_text("Operación cancelada.")
    return WAITING_PHOTO

if __name__ == "__main__":
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        print("Error: La variable de entorno TELEGRAM_TOKEN no está configurada.")
        exit(1)
        
    app = ApplicationBuilder().token(token).build()
    
    # Conversation Handler para gestionar el flujo
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start), MessageHandler(filters.PHOTO, handle_photo)],
        states={
            WAITING_PHOTO: [MessageHandler(filters.PHOTO, handle_photo)],
            WAITING_EDIT_SELECTION: [CallbackQueryHandler(button_handler)],
            WAITING_NEW_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, update_field)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )
    
    app.add_handler(conv_handler)
    
    print("Bot con extracción de datos iniciado...")
    app.run_polling()
