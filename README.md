# Home Bot – Gestione spese su Telegram

Bot Telegram per tenere traccia delle spese personali e condivise. Ogni utente registra le proprie spese tramite chat, scrivendo se le ha condivise e può consultare il totale o scaricare i dati in formato CSV in qualsiasi momento.

L'accesso è riservato: solo gli utenti autorizzati dall'amministratore possono usare il bot.

## Funzionalità

- Registrazione guidata delle spese direttamente da Telegram;
- Riepilogo del totale speso;
- Un file CSV separato per ogni utente, scaricabile in chat;
- Reset del proprio file CSV;
- Gestione degli utenti autorizzati da parte dell'amministratore;

## Comandi

### Per tutti gli utenti autorizzati

| Comando | Descrizione |
| --- | --- |
| `/start` | Mostra il messaggio di benvenuto e l'elenco dei comandi |
| `/spesa` | Registra una nuova spesa |
| `/riepilogo` | Mostra il totale delle spese registrate |
| `/file` | Invia il tuo file CSV con tutte le spese |
| `/reset` | Svuota il tuo file CSV |
| `/annulla` | Annulla l'inserimento in corso |

### Solo per l'amministratore

| Comando | Descrizione |
| --- | --- |
| `/admin` | Gestisce gli utenti autorizzati a usare il bot |

## Requisiti

- Python 3.10 o superiore
- Un bot Telegram creato con [@BotFather](https://t.me/BotFather) e il relativo token
- Il proprio ID Telegram (si può ottenere, ad esempio, scrivendo a [@userinfobot](https://t.me/userinfobot))

## Installazione

1. Clona il repository:

   ```bash
   git clone https://github.com/manuelrovitti/NOME_REPOSITORY.git
   cd NOME_REPOSITORY
   ```

2. Crea e attiva un ambiente virtuale:

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Linux / macOS
   .venv\Scripts\activate         # Windows
   ```

3. Installa le dipendenze:

   ```bash
   pip install -r requirements.txt
   ```

## Configurazione

Crea un file `.env` nella cartella principale del progetto con queste variabili:

```env
TELEGRAM_TOKEN=il_token_del_bot
ADMIN_ID=il_tuo_id_telegram
```

- `TELEGRAM_TOKEN`: il token fornito da @BotFather
- `ADMIN_ID`: l'ID Telegram dell'amministratore del bot

> Il file `.env` contiene dati riservati: è escluso da Git tramite `.gitignore` e **non deve mai essere caricato nel repository**.

## Avvio

```bash
python home_bot.py
```

Poi apri la chat con il bot su Telegram e invia `/start`.

Il bot resta attivo finché lo script è in esecuzione. Per usarlo in modo continuativo, avvialo su un server o su un dispositivo sempre acceso (ad esempio un VPS o un Raspberry Pi).

## Sviluppo con Dev Container

Il repository include una configurazione `.devcontainer`: aprendo la cartella con Visual Studio Code (estensione *Dev Containers*) o con GitHub Codespaces, l'ambiente di sviluppo viene preparato automaticamente. Ricorda di creare il file `.env` anche all'interno del container.

## Dati

Le spese di ogni utente vengono salvate in un file CSV dedicato. Il file può essere scaricato con `/file` e svuotato con `/reset`.

> Il comando `/reset` cancella tutte le spese registrate: prima di usarlo, scarica il file con `/file` se vuoi conservarne una copia.

## Struttura del progetto

```
.
├── .devcontainer/      # Configurazione dell'ambiente di sviluppo
├── .gitignore
├── README.md
├── home_bot.py         # Codice del bot
└── requirements.txt    # Dipendenze Python
```