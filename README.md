# 📱 Gestione Turni Pro v2.0

Sistema completo di gestione turni lavorativi con login, ruoli e export avanzati.

## ✨ Funzionalità

### 🔐 Sistema Login
- Username e password criptate (bcrypt)
- Ruoli: Capo e Dipendente
- Sessioni sicure

### �� Funzioni Capo
- ✅ Visualizza tutti i turni di tutti i dipendenti
- ✅ Form completo con gestione personale e materiali
- ✅ Aggiunta nuovi utenti
- ✅ Export PDF/Excel globale
- ✅ Gestione completa database

### 👷 Funzioni Dipendente
- ✅ Visualizza solo i propri turni
- ✅ Form semplificato e veloce
- ✅ Registrazione turno in 3 click
- ✅ Export PDF personale
- ✅ Copia ultimo turno

### 📊 Funzionalità Avanzate
- 🔄 **Copia ultimo turno** - Ripeti lavori simili
- 🔍 **Ricerca** - Trova turni per commessa
- ✏️ **Modifica turni** - Correggi errori
- 🗑️ **Elimina turni** - Rimuovi registrazioni
- 📅 **Date picker** - Seleziona data con calendario
- 📄 **Export PDF** - Report mensile dettagliato
- 📊 **Export Excel** - File CSV per elaborazione
- 💾 **Backup database** - Salvataggio sicurezza
- 📈 **Statistiche** - Ore giornaliere/mensili/totali

## 🚀 Installazione

### Requisiti
```bash
Python 3.8+
pip install flet reportlab bcrypt
```

### Avvio
```bash
python main.py
```

## 🔑 Credenziali Default

**Username:** `admin`  
**Password:** `admin123`  
**Ruolo:** Capo

## 📖 Guida Uso

### Per il Capo

1. **Login** con credenziali admin
2. **Aggiungi Dipendenti:**
   - Vai in Impostazioni
   - Click "Aggiungi Utente"
   - Compila form (username, password, nome, ruolo)
3. **Nuovo Turno:**
   - Click "Nuovo Turno"
   - Compila: data, commessa, descrizione
   - Aggiungi personale e materiali
   - Salva
4. **Visualizza Storico:**
   - Vedi tutti i turni
   - Cerca per commessa
   - Elimina turni se necessario
5. **Export Report:**
   - Vai in Impostazioni
   - Seleziona mese/anno
   - Genera PDF o Excel

### Per il Dipendente

1. **Login** con credenziali personali
2. **Nuovo Turno:**
   - Click "Nuovo Turno"
   - Data auto-compilata
   - Inserisci: commessa, descrizione, ore
   - Salva
3. **Copia Ultimo:**
   - Click "Copia Ultimo Turno"
   - Modifica se necessario
   - Salva
4. **Storico Personale:**
   - Vedi solo i tuoi turni
   - Cerca per commessa
5. **Export Personale:**
   - PDF con solo i tuoi turni

## 🎨 Screenshot

### Login
![Login](screenshots/login.png)

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Form Turno
![Form](screenshots/form.png)

## 📁 Struttura Database

### Tabella `utenti`
- id, username, password_hash, nome_completo, ruolo

### Tabella `turni`
- id, data, commessa, descrizione, utente_id, ore_lavorate, note

### Tabella `personale`
- id, turno_id, nome, ore

### Tabella `materiali`
- id, turno_id, descrizione, quantita

## 🔧 Tecnologie

- **Frontend:** Flet (Flutter per Python)
- **Backend:** Python 3
- **Database:** SQLite
- **PDF:** ReportLab
- **Security:** bcrypt

## 📝 Changelog

### v2.0.0 (29/11/2024)
- ✅ Sistema login completo
- ✅ Gestione ruoli (Capo/Dipendente)
- ✅ Export PDF e Excel
- ✅ Ricerca e filtri
- ✅ Modifica ed elimina turni
- ✅ Copia ultimo turno
- ✅ Date picker
- ✅ Backup database
- ✅ UI migliorata e responsive
- ✅ Form scrollabile con bottoni fissi

### v1.0.0 (28/11/2024)
- Prima versione base

## 📄 Licenza

MIT License - Libero uso per scopi commerciali e non

## 👨‍💻 Autore

Saad - [@Artkill24](https://github.com/Artkill24)

## 🤝 Contributi

Pull requests benvenute!

## 📞 Supporto

Per problemi o domande, apri un Issue su GitHub

---

**Made with ❤️ using Flet and Python**
