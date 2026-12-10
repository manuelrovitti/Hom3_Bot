"""
Bot Telegram per registrare spese.

Flusso: /spesa -> scelta tipologia -> prezzo -> numero di persone -> salvataggio.
Ogni utente ha il proprio file CSV in data/<id_utente>.csv.

Comandi:
  /start   - messaggio di benvenuto
  /spesa   - registra una nuova spesa
  /riepilogo - totale delle spese inserite
  /file    - ricevi il tuo file CSV
  /annulla - interrompe l'inserimento in corso
"""

import ast
import csv
import logging
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

# --- Configurazione -------------------------------------------------------

# Legge il token dal file .env nella stessa cartella del bot
load_dotenv(Path(__file__).parent / ".env")
TOKEN = os.environ.get("BOT_TOKEN")
USER_ACCESS = ast.literal_eval(os.environ.get("Access_User", "[]"))

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

CATEGORIE = ["Cibo", "Trasporti", "Alloggio", "Svago", "Spesa casa", "Altro"]

# Separatore ";" e decimali con la virgola: il file si apre bene con Excel in italiano.
INTESTAZIONE = ["data", "utente", "categoria", "prezzo", "persone", "quota_a_persona"]

# Stati della conversazione
CATEGORIA, PREZZO, PERSONE = range(3)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


# --- Funzioni di supporto -------------------------------------------------

def file_utente(user_id: int) -> Path:
    return DATA_DIR / f"{user_id}.csv"


def formatta_euro(valore: float) -> str:
    return f"{valore:.2f}".replace(",", ".")


def salva_spesa(user, categoria: str, prezzo: float, persone: int) -> float:
    """Aggiunge una riga al CSV dell'utente e restituisce la quota a persona."""
    percorso = file_utente(user.id)
    nuovo_file = not percorso.exists()
    quota = round(prezzo / persone, 2)
    nome = user.username or user.full_name

    with percorso.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        if nuovo_file:
            writer.writerow(INTESTAZIONE)
        writer.writerow([
            datetime.now().strftime("%d/%m/%Y %H:%M"),
            nome,
            categoria,
            formatta_euro(prezzo),
            persone,
            formatta_euro(quota),
        ])
    return quota


def leggi_spese(user_id: int) -> list[dict]:
    percorso = file_utente(user_id)
    if not percorso.exists():
        return []
    with percorso.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def tastiera_categorie() -> InlineKeyboardMarkup:
    pulsanti = [InlineKeyboardButton(c, callback_data=c) for c in CATEGORIE]
    righe = [pulsanti[i:i + 2] for i in range(0, len(pulsanti), 2)]  # 2 per riga
    return InlineKeyboardMarkup(righe)

def accetta_utente(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Controlla se l'utente è autorizzato a usare il bot."""
    user = update.effective_user
    if user is None:
        return False
    if user.id in USER_ACCESS:  # Sostituisci con gli ID degli utenti autorizzati
        return True
    else: 
        logger.warning(f"Utente non autorizzato: {user.id} ({user.username})")
        return False
    #return True  # Accetta tutti gli utenti

def admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Controlla se l'utente è un amministratore (per eventuali comandi futuri)."""
    user = update.effective_user
    if user is None:
        return False
    # Sostituisci con gli ID degli amministratori
    if user.id == USER_ACCESS[0]:
        logger.info(f"Amministratore: {user.id} ({user.username})")
        return True
    return False

# --- Comandi --------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not accetta_utente(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo bot.")
        return
    if admin(update, context):
        await update.message.reply_text(
            "Ciao! Sei l'amministratore del bot.\n\n"
            "/spesa – registra una nuova spesa\n"
            "/riepilogo – vedi il totale\n"
            "/file – ricevi il tuo file CSV\n"
            "/reset – resetta il tuo file CSV\n"
            "/annulla – annulla l'inserimento in corso\n"
            "/admin – gestisci gli utenti autorizzati\n"
        )
    else:
        await update.message.reply_text(
            "Ciao! Ti aiuto a tenere traccia delle spese.\n\n"
            "/spesa – registra una nuova spesa\n"
            "/riepilogo – vedi il totale\n"
            "/file – ricevi il tuo file CSV\n"
            "/reset – resetta il tuo file CSV\n"
            "/annulla – annulla l'inserimento in corso"
        )


async def nuova_spesa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not accetta_utente(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo bot.")
        return ConversationHandler.END

    context.user_data.clear()
    await update.message.reply_text(
        "Scegli la tipologia di spesa:", reply_markup=tastiera_categorie()
    )
    return CATEGORIA


async def scelta_categoria(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["categoria"] = query.data
    await query.edit_message_text(
        f"Tipologia: {query.data}\n\nInserisci il prezzo totale (es. 25.50):"
    )
    return PREZZO


async def inserisci_prezzo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    testo = update.message.text.strip().replace("€", "").replace(",", ".").strip()
    try:
        prezzo = float(testo)
        if prezzo <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Prezzo non valido. Scrivi un numero, es. 25.50")
        return PREZZO
    
    context.user_data["prezzo"] = prezzo
    await update.message.reply_text("Tra quante persone va divisa la spesa?")
    return PERSONE


async def inserisci_persone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        persone = int(update.message.text.strip())
        if persone < 1:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Scrivi un numero intero maggiore di 0, es. 3")
        return PERSONE

    categoria = context.user_data["categoria"]
    prezzo = context.user_data["prezzo"]
    quota = salva_spesa(update.effective_user, categoria, prezzo, persone)

    await update.message.reply_text(
        "✅ Spesa salvata!\n\n"
        f"Tipologia: {categoria}\n"
        f"Prezzo: {formatta_euro(prezzo)} €\n"
        f"Persone: {persone}\n"
        f"Quota a persona: {formatta_euro(quota)} €\n\n"
        "/spesa per inserirne un'altra, /file per scaricare il CSV."
    )
    context.user_data.clear()
    return ConversationHandler.END


async def annulla(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("Inserimento annullato.")
    return ConversationHandler.END


async def riepilogo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not accetta_utente(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo bot.")
        return

    spese = leggi_spese(update.effective_user.id)
    if not spese:
        await update.message.reply_text("Non hai ancora inserito spese. Usa /spesa")
        return

    def num(s: str) -> float:
        return float(s.replace(",", "."))

    totale = sum(num(r["prezzo"]) for r in spese)
    totale_quote = sum(num(r["quota_a_persona"]) for r in spese)

    per_categoria: dict[str, float] = {}
    for r in spese:
        per_categoria[r["categoria"]] = per_categoria.get(r["categoria"], 0) + num(r["prezzo"])

    righe = "\n".join(f"• {c}: {formatta_euro(v)} €" for c, v in per_categoria.items())
    await update.message.reply_text(
        f"Spese registrate: {len(spese)}\n"
        f"Totale: {formatta_euro(totale)} €\n"
        f"Totale delle tue quote: {formatta_euro(totale_quote)} €\n\n"
        f"Per tipologia:\n{righe}"
    )


async def invia_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not accetta_utente(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo bot.")
        return

    percorso = file_utente(update.effective_user.id)
    if not percorso.exists():
        await update.message.reply_text("Non hai ancora inserito spese. Usa /spesa")
        return
    with percorso.open("rb") as f:
        await update.message.reply_document(f, filename="spese.csv")

async def reset_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not admin(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo comando.")
        return

    percorso = file_utente(update.effective_user.id)
    if percorso.exists():
        percorso.unlink()
        await update.message.reply_text("File CSV resettato.")
    else:
        await update.message.reply_text("Non esiste alcun file CSV da resettare.")

#-- Admin command -----------------------------------

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not admin(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo comando.")
        return

    await update.message.reply_text(
        "Comando amministratore.\n"
        "Qui potresti gestire gli utenti autorizzati o altre funzioni.\n"
        "/add <user_id> - aggiungi un utente autorizzato\n"
        "/remove <user_id> - rimuovi un utente autorizzato\n"
        "/lista - mostra gli utenti autorizzati"
    )

async def add_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not admin(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo comando.")
        return

    if len(context.args) != 1:
        await update.message.reply_text("Uso corretto: /add <user_id>")
        return

    try:
        user_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID utente non valido. Deve essere un numero intero.")
        return

    if user_id in USER_ACCESS:
        await update.message.reply_text(f"Utente {user_id} è già autorizzato.")
        return

    USER_ACCESS.append(user_id)
    os.environ["Access_User"] = str(USER_ACCESS)
    await update.message.reply_text(f"Utente {user_id} aggiunto agli utenti autorizzati.")

async def remove_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not admin(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo comando.")
        return

    if len(context.args) != 1:
        await update.message.reply_text("Uso corretto: /remove <user_id>")
        return

    try:
        user_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID utente non valido. Deve essere un numero intero.")
        return

    if user_id not in USER_ACCESS:
        await update.message.reply_text(f"Utente {user_id} non è autorizzato.")
        return

    USER_ACCESS.remove(user_id)
    os.environ["Access_User"] = str(USER_ACCESS)
    await update.message.reply_text(f"Utente {user_id} rimosso dagli utenti autorizzati.")

async def lista_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not admin(update, context):
        await update.message.reply_text("Mi dispiace, non sei autorizzato a usare questo comando.")
        return

    if not USER_ACCESS:
        await update.message.reply_text("Nessun utente autorizzato.")
        return

    utenti = "\n".join(str(uid) for uid in USER_ACCESS)
    await update.message.reply_text(f"Utenti autorizzati:\n{utenti}")

# --- Avvio ----------------------------------------------------------------

def main() -> None:
    if not TOKEN:
        raise SystemExit("Token mancante: crea un file .env con BOT_TOKEN=<token di @BotFather>")

    app = Application.builder().token(TOKEN).build()

    conversazione = ConversationHandler(
        entry_points=[CommandHandler("spesa", nuova_spesa)],
        states={
            CATEGORIA: [CallbackQueryHandler(scelta_categoria)],
            PREZZO: [MessageHandler(filters.TEXT & ~filters.COMMAND, inserisci_prezzo)],
            PERSONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, inserisci_persone)],
        },
        fallbacks=[CommandHandler("annulla", annulla)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conversazione)
    app.add_handler(CommandHandler("riepilogo", riepilogo))
    app.add_handler(CommandHandler("file", invia_file))
    app.add_handler(CommandHandler("reset", reset_file))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("add", add_user))
    app.add_handler(CommandHandler("remove", remove_user))
    app.add_handler(CommandHandler("lista", lista_admin))
    logger.info("Bot avviato")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()