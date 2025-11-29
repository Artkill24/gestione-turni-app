import flet as ft
from datetime import datetime, timedelta
import sqlite3
import os
import bcrypt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import calendar
import csv

# ============================================
# DATABASE INITIALIZATION
# ============================================

def init_db():
    """Initialize SQLite database with all tables"""
    conn = sqlite3.connect('turni.db')
    cursor = conn.cursor()
    
    # Tabella Utenti
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS utenti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nome_completo TEXT NOT NULL,
            ruolo TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabella Turni
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS turni (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            commessa TEXT,
            descrizione TEXT,
            utente_id INTEGER,
            ore_lavorate INTEGER DEFAULT 8,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (utente_id) REFERENCES utenti(id)
        )
    ''')
    
    # Tabella Personale
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS personale (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            turno_id INTEGER,
            nome TEXT NOT NULL,
            ore INTEGER,
            FOREIGN KEY (turno_id) REFERENCES turni(id) ON DELETE CASCADE
        )
    ''')
    
    # Tabella Materiali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS materiali (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            turno_id INTEGER,
            descrizione TEXT,
            quantita TEXT,
            FOREIGN KEY (turno_id) REFERENCES turni(id) ON DELETE CASCADE
        )
    ''')
    
    # Admin default
    cursor.execute('SELECT COUNT(*) FROM utenti WHERE username = ?', ('admin',))
    if cursor.fetchone()[0] == 0:
        password_hash = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
        cursor.execute('''
            INSERT INTO utenti (username, password_hash, nome_completo, ruolo)
            VALUES (?, ?, ?, ?)
        ''', ('admin', password_hash, 'Amministratore', 'capo'))
    
    conn.commit()
    conn.close()


# ============================================
# EXPORT FUNCTIONS
# ============================================

def export_monthly_pdf(month, year, user_id=None, username=""):
    """Export monthly report to PDF"""
    filename = f"report_{year}_{month:02d}.pdf"
    
    doc = SimpleDocTemplate(filename, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    month_name = calendar.month_name[month]
    title = Paragraph(f"<b>Report Mensile - {month_name} {year}</b>", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 0.5*cm))
    
    if username:
        subtitle = Paragraph(f"Dipendente: {username}", styles['Normal'])
        elements.append(subtitle)
        elements.append(Spacer(1, 0.3*cm))
    
    conn = sqlite3.connect('turni.db')
    cursor = conn.cursor()
    
    start_date = f"{year}-{month:02d}-01"
    if month == 12:
        end_date = f"{year + 1}-01-01"
    else:
        end_date = f"{year}-{month + 1:02d}-01"
    
    if user_id:
        cursor.execute('''
            SELECT t.data, t.commessa, t.descrizione, t.ore_lavorate, u.nome_completo
            FROM turni t
            JOIN utenti u ON t.utente_id = u.id
            WHERE t.data >= ? AND t.data < ? AND t.utente_id = ?
            ORDER BY t.data
        ''', (start_date, end_date, user_id))
    else:
        cursor.execute('''
            SELECT t.data, t.commessa, t.descrizione, t.ore_lavorate, u.nome_completo
            FROM turni t
            JOIN utenti u ON t.utente_id = u.id
            WHERE t.data >= ? AND t.data < ?
            ORDER BY t.data
        ''', (start_date, end_date))
    
    shifts = cursor.fetchall()
    
    data = [['Data', 'Commessa', 'Descrizione', 'Ore', 'Dipendente']]
    total_hours = 0
    
    for shift in shifts:
        date_obj = datetime.strptime(shift[0], '%Y-%m-%d')
        formatted_date = date_obj.strftime('%d/%m/%Y')
        hours = shift[3] if shift[3] else 8
        total_hours += hours
        
        data.append([
            formatted_date,
            shift[1] or 'N/A',
            shift[2][:25] + '...' if shift[2] and len(shift[2]) > 25 else shift[2] or 'N/A',
            str(hours),
            shift[4]
        ])
    
    table = Table(data, colWidths=[2.5*cm, 3.5*cm, 6*cm, 1.5*cm, 3.5*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
    ]))
    
    elements.append(table)
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph(f"<b>Totale Ore: {total_hours}h</b>", styles['Heading2']))
    
    conn.close()
    doc.build(elements)
    
    return filename

def export_monthly_excel(month, year, user_id=None):
    """Export monthly report to CSV"""
    filename = f"report_{year}_{month:02d}.csv"
    
    conn = sqlite3.connect('turni.db')
    cursor = conn.cursor()
    
    start_date = f"{year}-{month:02d}-01"
    if month == 12:
        end_date = f"{year + 1}-01-01"
    else:
        end_date = f"{year}-{month + 1:02d}-01"
    
    if user_id:
        cursor.execute('''
            SELECT t.data, t.commessa, t.descrizione, t.ore_lavorate, u.nome_completo
            FROM turni t
            JOIN utenti u ON t.utente_id = u.id
            WHERE t.data >= ? AND t.data < ? AND t.utente_id = ?
            ORDER BY t.data
        ''', (start_date, end_date, user_id))
    else:
        cursor.execute('''
            SELECT t.data, t.commessa, t.descrizione, t.ore_lavorate, u.nome_completo
            FROM turni t
            JOIN utenti u ON t.utente_id = u.id
            WHERE t.data >= ? AND t.data < ?
            ORDER BY t.data
        ''', (start_date, end_date))
    
    shifts = cursor.fetchall()
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Data', 'Commessa', 'Descrizione', 'Ore', 'Dipendente'])
        
        for shift in shifts:
            date_obj = datetime.strptime(shift[0], '%Y-%m-%d')
            formatted_date = date_obj.strftime('%d/%m/%Y')
            writer.writerow([
                formatted_date,
                shift[1] or '',
                shift[2] or '',
                shift[3] if shift[3] else 8,
                shift[4]
            ])
    
    conn.close()
    return filename


# ============================================
# MAIN APPLICATION
# ============================================

class ShiftManagerApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Gestione Turni Pro"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 0
        
        self.current_user = None
        self.current_user_id = None
        self.current_user_role = None
        
        init_db()
        self.show_login()
        
    def show_login(self):
        """Show login screen"""
        self.page.clean()
        
        username_field = ft.TextField(
            label="Username",
            icon=ft.Icons.PERSON,
            width=300,
            autofocus=True,
        )
        
        password_field = ft.TextField(
            label="Password",
            icon=ft.Icons.LOCK,
            password=True,
            can_reveal_password=True,
            width=300,
        )
        
        error_text = ft.Text("", color=ft.Colors.RED, size=14)
        
        def do_login(e):
            if not username_field.value or not password_field.value:
                error_text.value = "⚠️ Inserire username e password!"
                self.page.update()
                return
            
            conn = sqlite3.connect('turni.db')
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, password_hash, nome_completo, ruolo
                FROM utenti
                WHERE username = ?
            ''', (username_field.value,))
            
            user = cursor.fetchone()
            conn.close()
            
            if user and bcrypt.checkpw(password_field.value.encode('utf-8'), user[1]):
                self.current_user_id = user[0]
                self.current_user = user[2]
                self.current_user_role = user[3]
                self.setup_ui()
            else:
                error_text.value = "❌ Credenziali non valide!"
                password_field.value = ""
                self.page.update()
        
        username_field.on_submit = lambda _: do_login(_)
        password_field.on_submit = lambda _: do_login(_)
        
        login_btn = ft.ElevatedButton(
            "Accedi",
            icon=ft.Icons.LOGIN,
            on_click=do_login,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.BLUE_700,
                color=ft.Colors.WHITE,
            ),
            width=300,
            height=50,
        )
        
        info_text = ft.Text(
            "Credenziali default:\nUsername: admin\nPassword: admin123",
            size=12,
            color=ft.Colors.GREY_600,
            text_align=ft.TextAlign.CENTER,
        )
        
        login_form = ft.Column(
            [
                ft.Container(height=80),
                ft.Icon(ft.Icons.WORK, size=80, color=ft.Colors.BLUE_700),
                ft.Text("Gestione Turni Pro", size=32, weight=ft.FontWeight.BOLD),
                ft.Text("Sistema completo di gestione", size=14, color=ft.Colors.GREY_600),
                ft.Container(height=30),
                username_field,
                password_field,
                error_text,
                ft.Container(height=20),
                login_btn,
                ft.Container(height=30),
                info_text,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        
        self.page.add(login_form)
        self.page.update()
    
    def setup_ui(self):
        """Setup main UI"""
        self.page.clean()
        
        self.page.appbar = ft.AppBar(
            title=ft.Text("Gestione Turni Pro", size=18, weight=ft.FontWeight.BOLD),
            center_title=False,
            bgcolor=ft.Colors.BLUE_700,
            color=ft.Colors.WHITE,
            actions=[
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.Icons.PERSON, size=20),
                        ft.Text(f"{self.current_user}", size=14),
                        ft.IconButton(
                            icon=ft.Icons.LOGOUT,
                            icon_size=20,
                            on_click=lambda _: self.show_login(),
                            tooltip="Logout",
                        ),
                    ], spacing=5),
                    padding=ft.padding.only(right=10),
                ),
            ],
        )
        
        self.page.navigation_bar = ft.NavigationBar(
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.HOME, label="Home"),
                ft.NavigationBarDestination(icon=ft.Icons.ADD_CIRCLE, label="Nuovo"),
                ft.NavigationBarDestination(icon=ft.Icons.HISTORY, label="Storico"),
                ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Altro"),
            ],
            on_change=self.on_nav_change,
        )
        
        self.show_home_view()
        
    def on_nav_change(self, e):
        selected_index = e.control.selected_index
        
        if selected_index == 0:
            self.show_home_view()
        elif selected_index == 1:
            self.show_new_shift_view()
        elif selected_index == 2:
            self.show_history_view()
        elif selected_index == 3:
            self.show_settings_view()
    
    # ============================================
    # HOME VIEW
    # ============================================
    
    def show_home_view(self):
        """Home with quick actions"""
        self.page.clean()
        
        conn = sqlite3.connect('turni.db')
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        
        if self.current_user_role == 'dipendente':
            user_filter = ' AND utente_id = ?'
            params = (self.current_user_id,)
        else:
            user_filter = ''
            params = ()
        
        cursor.execute(f'SELECT COUNT(*) FROM turni WHERE date(data) = date(?){user_filter}', (today,) + params)
        today_count = cursor.fetchone()[0]
        
        cursor.execute(f'SELECT COUNT(*) FROM turni WHERE 1=1{user_filter}', params)
        total_count = cursor.fetchone()[0]
        
        # Ore questo mese
        cursor.execute(f'''
            SELECT SUM(ore_lavorate) FROM turni 
            WHERE strftime('%Y-%m', data) = strftime('%Y-%m', 'now'){user_filter}
        ''', params)
        month_hours = cursor.fetchone()[0] or 0
        
        conn.close()
        
        stats = ft.Row([
            ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.TODAY, size=35, color=ft.Colors.BLUE),
                    ft.Text("Oggi", size=14),
                    ft.Text(str(today_count), size=28, weight=ft.FontWeight.BOLD),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=5),
                bgcolor=ft.Colors.BLUE_50,
                border_radius=10,
                padding=15,
                expand=1,
            ),
            ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.ACCESS_TIME, size=35, color=ft.Colors.GREEN),
                    ft.Text("Ore Mese", size=14),
                    ft.Text(f"{month_hours}h", size=28, weight=ft.FontWeight.BOLD),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=5),
                bgcolor=ft.Colors.GREEN_50,
                border_radius=10,
                padding=15,
                expand=1,
            ),
            ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.ANALYTICS, size=35, color=ft.Colors.ORANGE),
                    ft.Text("Totali", size=14),
                    ft.Text(str(total_count), size=28, weight=ft.FontWeight.BOLD),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=5),
                bgcolor=ft.Colors.ORANGE_50,
                border_radius=10,
                padding=15,
                expand=1,
            ),
        ], spacing=10)
        
        # Quick actions
        def quick_copy_last():
            conn = sqlite3.connect('turni.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT commessa, descrizione, ore_lavorate
                FROM turni
                WHERE utente_id = ?
                ORDER BY created_at DESC
                LIMIT 1
            ''', (self.current_user_id,))
            last = cursor.fetchone()
            conn.close()
            
            if last:
                self.show_new_shift_view(prefill={
                    'commessa': last[0],
                    'descrizione': last[1],
                    'ore': last[2] or 8
                })
            else:
                self.show_snackbar("Nessun turno precedente da copiare", ft.Colors.ORANGE)
        
        actions = ft.Column([
            ft.Text("Azioni Rapide", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            ft.ElevatedButton(
                "➕ Nuovo Turno",
                icon=ft.Icons.ADD_CIRCLE,
                on_click=lambda _: self.show_new_shift_view(),
                style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE),
                width=320,
                height=50,
            ),
            ft.ElevatedButton(
                "🔄 Copia Ultimo Turno",
                icon=ft.Icons.COPY,
                on_click=lambda _: quick_copy_last(),
                width=320,
                height=45,
            ),
            ft.ElevatedButton(
                "📋 Storico Completo",
                icon=ft.Icons.HISTORY,
                on_click=lambda _: self.show_history_view(),
                width=320,
                height=45,
            ),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)
        
        content = ft.ListView(
            controls=[
                ft.Container(
                    content=ft.Column([
                        ft.Container(height=20),
                        stats,
                        ft.Container(height=20),
                        actions,
                        ft.Container(height=100),
                    ]),
                    padding=20,
                )
            ],
            spacing=0,
            expand=True,
        )
        
        self.page.add(content)
        self.page.update()
    
    # ============================================
    # NEW SHIFT VIEW - CON BOTTONI VISIBILI
    # ============================================
    
    def show_new_shift_view(self, prefill=None):
        """Form with FIXED buttons at bottom"""
        self.page.clean()
        
        # Date picker
        def pick_date(e):
            def date_changed(e):
                if e.control.value:
                    date_field.value = e.control.value.strftime('%d/%m/%Y')
                    self.page.update()
                date_picker.open = False
                self.page.update()
            
            date_picker = ft.DatePicker(
                on_change=date_changed,
            )
            self.page.overlay.append(date_picker)
            date_picker.open = True
            self.page.update()
        
        date_field = ft.TextField(
            label="📅 Data",
            value=datetime.now().strftime('%d/%m/%Y'),
            width=300,
            read_only=True,
            on_click=pick_date,
        )
        
        if self.current_user_role == 'dipendente':
            # FORM SEMPLICE DIPENDENTE
            ore_field = ft.TextField(
                label="⏱️ Ore",
                value=str(prefill.get('ore', 8)) if prefill else "8",
                width=300,
                keyboard_type=ft.KeyboardType.NUMBER,
            )
            
            commessa_field = ft.TextField(
                label="🏗️ Commessa",
                value=prefill.get('commessa', '') if prefill else '',
                width=300,
                hint_text="es. Cantiere Via Roma",
            )
            
            descrizione_field = ft.TextField(
                label="📝 Descrizione",
                value=prefill.get('descrizione', '') if prefill else '',
                multiline=True,
                min_lines=3,
                width=300,
            )
            
            def save(e):
                if not commessa_field.value:
                    self.show_snackbar("⚠️ Inserire la commessa!", ft.Colors.ORANGE)
                    return
                
                try:
                    date_obj = datetime.strptime(date_field.value, '%d/%m/%Y')
                    date_str = date_obj.strftime('%Y-%m-%d')
                except:
                    self.show_snackbar("⚠️ Data non valida!", ft.Colors.RED)
                    return
                
                conn = sqlite3.connect('turni.db')
                cursor = conn.cursor()
                
                try:
                    ore = int(ore_field.value) if ore_field.value else 8
                    cursor.execute('''
                        INSERT INTO turni (data, commessa, descrizione, utente_id, ore_lavorate)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (date_str, commessa_field.value, descrizione_field.value, self.current_user_id, ore))
                    
                    turno_id = cursor.lastrowid
                    
                    # Auto-add dipendente
                    cursor.execute('''
                        INSERT INTO personale (turno_id, nome, ore)
                        VALUES (?, ?, ?)
                    ''', (turno_id, self.current_user, ore))
                    
                    conn.commit()
                    self.show_snackbar("✅ Turno salvato!", ft.Colors.GREEN)
                    
                    import time
                    time.sleep(0.5)
                    self.show_home_view()
                except Exception as ex:
                    self.show_snackbar(f"❌ Errore: {ex}", ft.Colors.RED)
                finally:
                    conn.close()
            
            form_fields = ft.Column([
                ft.Text(f"👋 Ciao {self.current_user}!", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Registra il turno", color=ft.Colors.GREY_600),
                ft.Divider(),
                date_field,
                ore_field,
                commessa_field,
                descrizione_field,
            ], spacing=12)
            
        else:
            # FORM COMPLETO CAPO
            commessa_field = ft.TextField(
                label="🏗️ Commessa",
                value=prefill.get('commessa', '') if prefill else '',
                width=300,
            )
            
            descrizione_field = ft.TextField(
                label="📝 Descrizione",
                value=prefill.get('descrizione', '') if prefill else '',
                multiline=True,
                min_lines=2,
                width=300,
            )
            
            personnel_list = ft.Column(spacing=8)
            materials_list = ft.Column(spacing=8)
            
            def add_person():
                row = ft.Row([
                    ft.TextField(label="Nome", width=180, height=45),
                    ft.TextField(label="Ore", width=70, height=45, value="8"),
                    ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED, 
                                on_click=lambda _: remove_row(personnel_list, row)),
                ], spacing=5)
                personnel_list.controls.append(row)
                self.page.update()
            
            def add_material():
                row = ft.Row([
                    ft.TextField(label="Materiale", width=180, height=45),
                    ft.TextField(label="Qty", width=70, height=45),
                    ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED,
                                on_click=lambda _: remove_row(materials_list, row)),
                ], spacing=5)
                materials_list.controls.append(row)
                self.page.update()
            
            def remove_row(lst, row):
                lst.controls.remove(row)
                self.page.update()
            
            def save(e):
                if not commessa_field.value:
                    self.show_snackbar("⚠️ Inserire commessa!", ft.Colors.ORANGE)
                    return
                
                try:
                    date_obj = datetime.strptime(date_field.value, '%d/%m/%Y')
                    date_str = date_obj.strftime('%Y-%m-%d')
                except:
                    self.show_snackbar("⚠️ Data non valida!", ft.Colors.RED)
                    return
                
                conn = sqlite3.connect('turni.db')
                cursor = conn.cursor()
                
                try:
                    cursor.execute('''
                        INSERT INTO turni (data, commessa, descrizione, utente_id)
                        VALUES (?, ?, ?, ?)
                    ''', (date_str, commessa_field.value, descrizione_field.value, self.current_user_id))
                    
                    turno_id = cursor.lastrowid
                    
                    for row in personnel_list.controls:
                        nome = row.controls[0].value
                        ore = row.controls[1].value
                        if nome:
                            cursor.execute('INSERT INTO personale (turno_id, nome, ore) VALUES (?, ?, ?)',
                                         (turno_id, nome, int(ore) if ore else 8))
                    
                    for row in materials_list.controls:
                        desc = row.controls[0].value
                        qty = row.controls[1].value
                        if desc:
                            cursor.execute('INSERT INTO materiali (turno_id, descrizione, quantita) VALUES (?, ?, ?)',
                                         (turno_id, desc, qty or ''))
                    
                    conn.commit()
                    self.show_snackbar("✅ Turno salvato!", ft.Colors.GREEN)
                    
                    import time
                    time.sleep(0.5)
                    self.show_home_view()
                except Exception as ex:
                    self.show_snackbar(f"❌ Errore: {ex}", ft.Colors.RED)
                finally:
                    conn.close()
            
            form_fields = ft.Column([
                ft.Text("📝 Nuovo Turno", size=22, weight=ft.FontWeight.BOLD),
                ft.Divider(),
                date_field,
                commessa_field,
                descrizione_field,
                ft.Container(height=10),
                ft.Text("👥 Personale", size=16, weight=ft.FontWeight.BOLD),
                personnel_list,
                ft.OutlinedButton("➕ Aggiungi Persona", on_click=lambda _: add_person(), width=300),
                ft.Container(height=10),
                ft.Text("📦 Materiali", size=16, weight=ft.FontWeight.BOLD),
                materials_list,
                ft.OutlinedButton("➕ Aggiungi Materiale", on_click=lambda _: add_material(), width=300),
            ], spacing=10)
        
        # BOTTONI FISSI
        buttons = ft.Container(
            content=ft.Column([
                ft.Divider(height=2),
                ft.ElevatedButton(
                    "💾 SALVA TURNO",
                    on_click=save,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                    width=300,
                    height=50,
                ),
                ft.OutlinedButton(
                    "❌ Annulla",
                    on_click=lambda _: self.show_home_view(),
                    width=300,
                ),
            ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=ft.Colors.WHITE,
            padding=15,
        )
        
        # Layout con scroll + bottoni fissi
        scroll_content = ft.Container(
            content=form_fields,
            padding=20,
        )
        
        layout = ft.Column([
            ft.Container(
                content=ft.ListView([scroll_content], spacing=0),
                expand=True,
            ),
            buttons,
        ], spacing=0, expand=True)
        
        self.page.add(layout)
        self.page.update()
    
    # ============================================
    # HISTORY VIEW
    # ============================================
    
    def show_history_view(self):
        """History with search and edit"""
        self.page.clean()
        
        search_field = ft.TextField(
            label="🔍 Cerca commessa",
            width=300,
            on_change=lambda e: filter_shifts(e.control.value),
        )
        
        shifts_container = ft.Column(spacing=10)
        
        def load_shifts(search=''):
            conn = sqlite3.connect('turni.db')
            cursor = conn.cursor()
            
            if self.current_user_role == 'dipendente':
                if search:
                    cursor.execute('''
                        SELECT id, data, commessa, descrizione, ore_lavorate
                        FROM turni
                        WHERE utente_id = ? AND commessa LIKE ?
                        ORDER BY data DESC
                    ''', (self.current_user_id, f'%{search}%'))
                else:
                    cursor.execute('''
                        SELECT id, data, commessa, descrizione, ore_lavorate
                        FROM turni
                        WHERE utente_id = ?
                        ORDER BY data DESC
                    ''', (self.current_user_id,))
            else:
                if search:
                    cursor.execute('''
                        SELECT id, data, commessa, descrizione, ore_lavorate
                        FROM turni
                        WHERE commessa LIKE ?
                        ORDER BY data DESC
                    ''', (f'%{search}%',))
                else:
                    cursor.execute('SELECT id, data, commessa, descrizione, ore_lavorate FROM turni ORDER BY data DESC')
            
            shifts = cursor.fetchall()
            conn.close()
            
            shifts_container.controls.clear()
            
            for shift in shifts:
                sid, data, commessa, desc, ore = shift
                
                try:
                    date_obj = datetime.strptime(data, '%Y-%m-%d')
                    formatted = date_obj.strftime('%d/%m/%Y')
                except:
                    formatted = data
                
                def delete_shift(shift_id):
                    def confirm(e):
                        conn = sqlite3.connect('turni.db')
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM turni WHERE id = ?', (shift_id,))
                        conn.commit()
                        conn.close()
                        
                        dialog.open = False
                        self.page.update()
                        self.show_snackbar("🗑️ Turno eliminato", ft.Colors.ORANGE)
                        load_shifts(search_field.value)
                    
                    dialog = ft.AlertDialog(
                        title=ft.Text("Conferma"),
                        content=ft.Text("Eliminare questo turno?"),
                        actions=[
                            ft.TextButton("Annulla", on_click=lambda _: self.close_dialog()),
                            ft.TextButton("Elimina", on_click=confirm),
                        ],
                    )
                    self.page.dialog = dialog
                    dialog.open = True
                    self.page.update()
                
                card = ft.Card(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Icon(ft.Icons.WORK, color=ft.Colors.BLUE, size=18),
                                ft.Text(commessa or "N/A", weight=ft.FontWeight.BOLD, size=15, expand=1),
                                ft.Text(formatted, size=11, color=ft.Colors.GREY_600),
                            ]),
                            ft.Text(desc or "Nessuna descrizione", size=13, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                            ft.Row([
                                ft.Icon(ft.Icons.ACCESS_TIME, size=14, color=ft.Colors.ORANGE),
                                ft.Text(f"{ore or 8}h", size=12),
                                ft.Container(expand=1),
                                ft.IconButton(icon=ft.Icons.DELETE, icon_size=18, icon_color=ft.Colors.RED,
                                            on_click=lambda _, s=sid: delete_shift(s), tooltip="Elimina"),
                            ]),
                        ], spacing=5),
                        padding=12,
                    ),
                    margin=ft.margin.only(bottom=8),
                )
                
                shifts_container.controls.append(card)
            
            self.page.update()
        
        def filter_shifts(search):
            load_shifts(search)
        
        load_shifts()
        
        content = ft.ListView(
            controls=[
                ft.Container(
                    content=ft.Column([
                        ft.Text("📋 Storico Turni", size=24, weight=ft.FontWeight.BOLD),
                        search_field,
                        ft.Container(height=10),
                        shifts_container,
                        ft.Container(height=80),
                    ]),
                    padding=20,
                )
            ],
            spacing=0,
            expand=True,
        )
        
        self.page.add(content)
        self.page.update()
    
    # ============================================
    # SETTINGS VIEW
    # ============================================
    
    def show_settings_view(self):
        """Settings with export options"""
        self.page.clean()
        
        month_field = ft.Dropdown(
            label="Mese",
            options=[ft.dropdown.Option(str(i), calendar.month_name[i]) for i in range(1, 13)],
            value=str(datetime.now().month),
            width=140,
        )
        
        year_field = ft.Dropdown(
            label="Anno",
            options=[ft.dropdown.Option(str(y)) for y in range(2020, 2031)],
            value=str(datetime.now().year),
            width=110,
        )
        
        def export_pdf(e):
            try:
                month = int(month_field.value)
                year = int(year_field.value)
                
                if self.current_user_role == 'dipendente':
                    filename = export_monthly_pdf(month, year, self.current_user_id, self.current_user)
                else:
                    filename = export_monthly_pdf(month, year)
                
                self.show_snackbar(f"✅ PDF creato: {filename}", ft.Colors.GREEN)
            except Exception as ex:
                self.show_snackbar(f"❌ Errore: {ex}", ft.Colors.RED)
        
        def export_excel(e):
            try:
                month = int(month_field.value)
                year = int(year_field.value)
                
                if self.current_user_role == 'dipendente':
                    filename = export_monthly_excel(month, year, self.current_user_id)
                else:
                    filename = export_monthly_excel(month, year)
                
                self.show_snackbar(f"✅ Excel creato: {filename}", ft.Colors.GREEN)
            except Exception as ex:
                self.show_snackbar(f"❌ Errore: {ex}", ft.Colors.RED)
        
        def backup_db(e):
            import shutil
            from datetime import datetime
            backup_name = f"turni_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            shutil.copy2('turni.db', backup_name)
            self.show_snackbar(f"💾 Backup: {backup_name}", ft.Colors.GREEN)
        
        export_section = ft.Column([
            ft.Text("📊 Export Report", size=18, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            ft.Row([month_field, year_field], spacing=10),
            ft.Container(height=10),
            ft.ElevatedButton(
                "📄 Genera PDF",
                on_click=export_pdf,
                style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
                width=280,
            ),
            ft.ElevatedButton(
                "📊 Genera Excel (CSV)",
                on_click=export_excel,
                style=ft.ButtonStyle(bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE),
                width=280,
            ),
            ft.Container(height=20),
            ft.ElevatedButton(
                "💾 Backup Database",
                on_click=backup_db,
                width=280,
            ),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        
        # User management
        user_section = None
        if self.current_user_role == 'capo':
            def add_user_dialog(e):
                u = ft.TextField(label="Username", width=250)
                p = ft.TextField(label="Password", password=True, width=250)
                n = ft.TextField(label="Nome Completo", width=250)
                r = ft.Dropdown(
                    label="Ruolo",
                    options=[
                        ft.dropdown.Option("capo", "Capo"),
                        ft.dropdown.Option("dipendente", "Dipendente"),
                    ],
                    value="dipendente",
                    width=250,
                )
                
                def save_user(e):
                    if not u.value or not p.value or not n.value:
                        return
                    
                    password_hash = bcrypt.hashpw(p.value.encode('utf-8'), bcrypt.gensalt())
                    
                    conn = sqlite3.connect('turni.db')
                    cursor = conn.cursor()
                    
                    try:
                        cursor.execute('''
                            INSERT INTO utenti (username, password_hash, nome_completo, ruolo)
                            VALUES (?, ?, ?, ?)
                        ''', (u.value, password_hash, n.value, r.value))
                        conn.commit()
                        self.show_snackbar(f"✅ Utente {u.value} creato!", ft.Colors.GREEN)
                        dialog.open = False
                        self.page.update()
                    except sqlite3.IntegrityError:
                        self.show_snackbar("❌ Username esistente!", ft.Colors.RED)
                    finally:
                        conn.close()
                
                dialog = ft.AlertDialog(
                    title=ft.Text("Nuovo Utente"),
                    content=ft.Column([u, p, n, r], tight=True, height=280),
                    actions=[
                        ft.TextButton("Annulla", on_click=lambda _: self.close_dialog()),
                        ft.TextButton("Crea", on_click=save_user),
                    ],
                )
                
                self.page.dialog = dialog
                dialog.open = True
                self.page.update()
            
            user_section = ft.Column([
                ft.Divider(),
                ft.Text("👥 Gestione Utenti", size=18, weight=ft.FontWeight.BOLD),
                ft.ElevatedButton(
                    "➕ Aggiungi Utente",
                    on_click=add_user_dialog,
                    width=280,
                ),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        
        info = ft.Column([
            ft.Divider(),
            ft.Text("ℹ️ Info App", size=18, weight=ft.FontWeight.BOLD),
            ft.Text("Gestione Turni Pro v2.0", size=14),
            ft.Text("Sistema completo", size=12, color=ft.Colors.GREY_600),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        
        items = [
            ft.Container(height=20),
            ft.Text("⚙️ Impostazioni", size=24, weight=ft.FontWeight.BOLD),
            ft.Container(height=20),
            export_section,
            ft.Container(height=20),
        ]
        
        if user_section:
            items.append(user_section)
            items.append(ft.Container(height=20))
        
        items.append(info)
        items.append(ft.Container(height=80))
        
        content = ft.ListView(
            controls=[ft.Container(content=ft.Column(items, horizontal_alignment=ft.CrossAxisAlignment.CENTER), padding=20)],
            spacing=0,
            expand=True,
        )
        
        self.page.add(content)
        self.page.update()
    
    # ============================================
    # UTILITIES
    # ============================================
    
    def show_snackbar(self, message, bgcolor=ft.Colors.GREEN):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=bgcolor,
        )
        self.page.snack_bar.open = True
        self.page.update()
    
    def close_dialog(self):
        if self.page.dialog:
            self.page.dialog.open = False
            self.page.update()


# ============================================
# MAIN
# ============================================

def main(page: ft.Page):
    ShiftManagerApp(page)


if __name__ == "__main__":
    ft.app(target=main)