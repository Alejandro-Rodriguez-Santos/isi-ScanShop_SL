import os
import requests
import configparser
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
)

from db import init_db, save_user, save_ticket
from geolocation import extract_city_country_from_photo

# DESPUÉS
config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.ini"))
load_dotenv(os.path.expanduser(config.get("paths", "env_path", fallback="/app/runtime/.env")))
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OCR_API_URL = os.getenv("OCR_API_URL")

# State Definitions for ConversationHandler
AWAITING_PHOTO = 1
AWAITING_ACTION = 2
EDITING_FIELD = 3


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    save_user(user.id, user.username, user.first_name, user.last_name)

    await update.message.reply_text(
        "¡Hola! Soy el bot de ScanShop. Envíame una **foto de un ticket** y extraeré sus datos.\n\n"
        "ℹ️ *Consejo: Si envías la foto como 'Archivo' (Documento) en Telegram en lugar de foto comprimida, podré extraer también tu ubicación GPS.*",
        parse_mode="Markdown",
    )
    return AWAITING_PHOTO


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    msg = await update.message.reply_text("⏳ Procesando imagen y metadatos...")

    if update.message.photo:
        photo_file = await update.message.photo[-1].get_file()
        was_photo = True
    else:
        photo_file = await update.message.document.get_file()
        was_photo = False

    photo_bytes = await photo_file.download_as_bytearray()

    # EXIF geolocation
    city, country = extract_city_country_from_photo(bytes(photo_bytes))

    try:
        response = requests.post(
            OCR_API_URL,
            files={"image": ("ticket.jpg", bytes(photo_bytes), "image/jpeg")},
        )
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        await msg.edit_text(
            f"❌ Error al contactar con la API OCR local.\nDetalle: {e}"
        )
        return AWAITING_PHOTO

    if data.get("error"):
        await msg.edit_text(f"❌ OCR ha devuelto un error: {data['error']}")
        return AWAITING_PHOTO

    fields = data.get("fields", {})
    if not fields:
        await msg.edit_text("❌ No he podido leer ningún campo del ticket.")
        return AWAITING_PHOTO

    missing_fields = []
    if not fields.get("vendor"):
        missing_fields.append("comercio")
    if not fields.get("ticket_date"):
        missing_fields.append("fecha")
    if not fields.get("total_amount"):
        missing_fields.append("importe")

    warning_msg = ""
    if missing_fields:
        warning_msg = (
            f"\n⚠️ *Advertencia:* No se han detectado los siguientes campos: {
                ', '.join(missing_fields)
            }.\n"
            "ℹ️ *Nota:* Imágenes en horizontal o imágenes que no son tickets no son detectadas correctamente. "
            "Puedes cancelar operación y volver a enviar la foto o editar manualmente los campos.\n"
        )

    context.user_data["ticket_data"] = {
        "total_amount": fields.get("total_amount"),
        "ticket_date": fields.get("ticket_date"),
        "vendor": fields.get("vendor"),
        "currency": fields.get("currency", "EUR"),
        "country": country,
        "city": city,
        "ocr_text": data.get("text", ""),
    }
    context.user_data["ticket_image"] = bytes(photo_bytes)
    context.user_data["warning_msg"] = warning_msg

    await display_ticket_summary(update, context, msg, was_photo)
    return AWAITING_ACTION


async def display_ticket_summary(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    message_obj=None,
    was_photo=False,
) -> None:
    t_data = context.user_data.get("ticket_data", {})
    warning_msg = context.user_data.get("warning_msg", "")

    text = (
        "✅ **Datos Detectados:**\n\n"
        f"🏢 **Comercio:** {t_data.get('vendor') or 'No detectado'}\n"
        f"📅 **Fecha:** {t_data.get('ticket_date') or 'No detectada'}\n"
        f"💰 **Importe:** {t_data.get('total_amount') or 'No detectado'} {
            t_data.get('currency', 'EUR')
        }\n"
        f"🌍 **País:** {
            t_data.get('country')
            or ('Debes enviarla como archivo' if was_photo else 'No detectado')
        }\n"
        f"🏙️ **Ciudad:** {
            t_data.get('city')
            or ('Debes enviarla como archivo' if was_photo else 'No detectada')
        }\n\n"
        f"{warning_msg}"
        "¿Quieres editar algún campo?"
    )

    keyboard = [
        [
            InlineKeyboardButton("✏️ Comercio", callback_data="edit_vendor"),
            InlineKeyboardButton("✏️ Fecha", callback_data="edit_date"),
            InlineKeyboardButton("✏️ Importe", callback_data="edit_amount"),
        ],
        [
            InlineKeyboardButton("✏️ País", callback_data="edit_country"),
            InlineKeyboardButton("✏️ Ciudad", callback_data="edit_city"),
        ],
        [
            InlineKeyboardButton("✅ Guardar Ticket", callback_data="save_ticket"),
            InlineKeyboardButton("❌ Cancelar", callback_data="cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if message_obj:
        await message_obj.edit_text(
            text, reply_markup=reply_markup, parse_mode="Markdown"
        )
    elif update.callback_query:
        await update.callback_query.message.edit_text(
            text, reply_markup=reply_markup, parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            text, reply_markup=reply_markup, parse_mode="Markdown"
        )


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "save_ticket":
        user = update.effective_user
        t_data = context.user_data.get("ticket_data")
        img_bytes = context.user_data.get("ticket_image")

        user_internal_id = save_user(
            user.id, user.username, user.first_name, user.last_name
        )
        save_ticket(
            user_id=user_internal_id,
            ocr_text=t_data.get("ocr_text", ""),
            total_amount=t_data.get("total_amount"),
            currency=t_data.get("currency", "EUR"),
            ticket_date=t_data.get("ticket_date"),
            vendor=t_data.get("vendor"),
            image_bytes=img_bytes,
            country=t_data.get("country"),
            city=t_data.get("city"),
        )

        await query.message.edit_text(
            "✅ **Ticket guardado correctamente.**\n\nPuedes enviarme otra foto cuando quieras.",
            parse_mode="Markdown",
        )
        context.user_data.clear()
        return AWAITING_PHOTO

    elif data == "cancel":
        await query.message.edit_text("❌ Operación cancelada.")
        context.user_data.clear()
        return AWAITING_PHOTO

    elif data.startswith("edit_"):
        field = data.split("_")[1]
        context.user_data["editing_field"] = field

        field_es = {
            "vendor": "Comercio",
            "date": "Fecha (ej: 2024-03-10)",
            "amount": "Importe total (ej: 23.45)",
            "country": "País",
            "city": "Ciudad",
        }
        await query.message.edit_text(
            f"Escribe el nuevo valor para **{field_es[field]}**:", parse_mode="Markdown"
        )
        return EDITING_FIELD


async def handle_edit_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    new_value = update.message.text
    field = context.user_data.get("editing_field")
    t_data = context.user_data.get("ticket_data", {})

    if field == "vendor":
        t_data["vendor"] = new_value
    elif field == "date":
        t_data["ticket_date"] = new_value
    elif field == "amount":
        try:
            float_val = float(new_value.replace(",", "."))
            t_data["total_amount"] = float_val
        except ValueError:
            await update.message.reply_text("❌ Formato numérico incorrecto.")
            return EDITING_FIELD
    elif field == "country":
        t_data["country"] = new_value
    elif field == "city":
        t_data["city"] = new_value

    context.user_data["ticket_data"] = t_data
    await display_ticket_summary(update, context)
    return AWAITING_ACTION


def main():
    init_db()
    if not TELEGRAM_TOKEN or not OCR_API_URL:
        return

    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    photo_filter = filters.PHOTO | filters.Document.IMAGE

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(photo_filter, handle_photo),
        ],
        states={
            AWAITING_PHOTO: [MessageHandler(photo_filter, handle_photo)],
            AWAITING_ACTION: [CallbackQueryHandler(callback_handler)],
            EDITING_FIELD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_edit_text)
            ],
        },
        fallbacks=[CommandHandler("start", start)],
    )

    application.add_handler(conv_handler)
    print("Telegram Bot Started! Polling...")
    application.run_polling()


if __name__ == "__main__":
    main()
