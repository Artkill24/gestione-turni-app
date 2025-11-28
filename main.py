import flet as ft
from datetime import datetime
import sqlite3
import os

# ============================================
# DATABASE INITIALIZATION
# ============================================

def init_db():
    """Initialize SQLite database with all tables"""
    conn = sqlite3.connect('turni.db')
    cursor = conn.cursor()
    
    # Tabella Turni (Shifts)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS turni (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            commessa TEXT,
            descrizione TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabella Personale (Personnel)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS personale (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            turno_id INTEGER,
            nome TEXT NOT NULL,
            ore INTEGER,
            FOREIGN KEY (turno_id) REFERENCES turni(id) ON DELETE CASCADE
        )
    ''')
    
    # Tabella Materiali (Materials)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS materiali (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            turno_id INTEGER,
            descrizione TEXT,
            quantita TEXT,
            FOREIGN KEY (turno_id) REFERENCES turni(id) ON DELETE CASCADE
        )
    ''')
    
    conn.commit()
    conn.close()


# ============================================
# MAIN APPLICATION CLASS
# ============================================

class ShiftManagerApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Gestione Turni"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 0
        self.page.scroll = ft.ScrollMode.AUTO
        
        # Initialize database
        init_db()
        
        # Setup UI
        self.setup_ui()
        
    def setup_ui(self):
        """Setup main UI components"""
        self.page.clean()
        
        # AppBar
        self.page.appbar = ft.AppBar(
            title=ft.Text("Gestione Turni", size=20, weight=ft.FontWeight.BOLD),
            center_title=True,
            bgcolor=ft.Colors.BLUE_700,
            color=ft.Colors.WHITE,
        )
        
        # Bottom Navigation Bar
        self.page.navigation_bar = ft.NavigationBar(
            destinations=[
                ft.NavigationDestination(icon=ft.icons.HOME, label="Home"),
                ft.NavigationDestination(icon=ft.icons.ADD_CIRCLE, label="Nuovo"),
                ft.NavigationDestination(icon=ft.icons.HISTORY, label="Storico"),
                ft.NavigationDestination(icon=ft.icons.SETTINGS, label="Impostazioni"),
            ],
            on_change=self.on_nav_change,
        )
        
        # Show home view by default
        self.show_home_view()
        
    def on_nav_change(self, e):
        """Handle navigation bar changes"""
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
        """Display home dashboard with statistics"""
        self.page.clean()
        
        # Get statistics from database
        conn = sqlite3.connect('turni.db')
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Today's shifts count
        cursor.execute('''
            SELECT COUNT(*) FROM turni WHERE date(data) = date(?)
        ''', (today,))
        today_count = cursor.fetchone()[0]
        
        # Total shifts count
        cursor.execute('SELECT COUNT(*) FROM turni')
        total_count = cursor.fetchone()[0]
        
        # This week's shifts
        cursor.execute('''
            SELECT COUNT(*) FROM turni 
            WHERE date(data) >= date('now', '-7 days')
        ''')
        week_count = cursor.fetchone()[0]
        
        conn.close()
        
        # Statistics cards
        stats_row = ft.Row(
            [
                # Today's shifts card
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.icons.TODAY, size=40, color=ft.Colors.BLUE),
                        ft.Text("Oggi", size=16, weight=ft.FontWeight.BOLD),
                        ft.Text(str(today_count), size=32, weight=ft.FontWeight.BOLD),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    bgcolor=ft.Colors.BLUE_50,
                    border_radius=10,
                    padding=20,
                    expand=1,
                ),
                # Week's shifts card
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.icons.CALENDAR_WEEK, size=40, color=ft.Colors.GREEN),
                        ft.Text("Settimana", size=16, weight=ft.FontWeight.BOLD),
                        ft.Text(str(week_count), size=32, weight=ft.FontWeight.BOLD),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    bgcolor=ft.Colors.GREEN_50,
                    border_radius=10,
                    padding=20,
                    expand=1,
                ),
                # Total shifts card
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.icons.ANALYTICS, size=40, color=ft.Colors.ORANGE),
                        ft.Text("Totali", size=16, weight=ft.FontWeight.BOLD),
                        ft.Text(str(total_count), size=32, weight=ft.FontWeight.BOLD),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    bgcolor=ft.Colors.ORANGE_50,
                    border_radius=10,
                    padding=20,
                    expand=1,
                ),
            ],
            spacing=10,
        )
        
        # Quick actions
        quick_actions = ft.Column([
            ft.Container(height=20),
            ft.Text("Azioni Rapide", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            ft.ElevatedButton(
                "Nuovo Turno",
                icon=ft.icons.ADD,
                on_click=lambda _: self.show_new_shift_view(),
                style=ft.ButtonStyle(
                    bgcolor=ft.Colors.BLUE_700,
                    color=ft.Colors.WHITE,
                ),
                width=300,
                height=50,
            ),
            ft.ElevatedButton(
                "Visualizza Storico",
                icon=ft.icons.HISTORY,
                on_click=lambda _: self.show_history_view(),
                width=300,
                height=50,
            ),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)
        
        # Recent shifts section
        recent_shifts = self.get_recent_shifts_widget()
        
        # Main content
        content = ft.Column(
            [
                ft.Container(height=20),
                stats_row,
                quick_actions,
                ft.Container(height=20),
                recent_shifts,
                ft.Container(height=20),
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        
        self.page.add(ft.Container(content=content, padding=20))
        self.page.update()
    
    def get_recent_shifts_widget(self):
        """Get widget displaying recent shifts"""
        conn = sqlite3.connect('turni.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, data, commessa, descrizione 
            FROM turni 
            ORDER BY data DESC, created_at DESC
            LIMIT 5
        ''')
        shifts = cursor.fetchall()
        conn.close()
        
        if not shifts:
            return ft.Container(
                content=ft.Column([
                    ft.Icon(ft.icons.INBOX, size=60, color=ft.Colors.GREY_400),
                    ft.Text("Nessun turno registrato", italic=True, color=ft.Colors.GREY_600),
                    ft.Text("Inizia creando il tuo primo turno!", size=12, color=ft.Colors.GREY_500),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=40,
            )
        
        shift_tiles = []
        for shift in shifts:
            shift_id, data, commessa, descrizione = shift
            
            # Format date nicely
            try:
                date_obj = datetime.strptime(data, '%Y-%m-%d')
                formatted_date = date_obj.strftime('%d/%m/%Y')
            except:
                formatted_date = data
            
            tile = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.icons.WORK, size=20, color=ft.Colors.BLUE),
                        ft.Text(
                            commessa or "Nessuna commessa", 
                            weight=ft.FontWeight.BOLD,
                            size=16,
                            expand=1
                        ),
                    ]),
                    ft.Row([
                        ft.Icon(ft.icons.CALENDAR_TODAY, size=16, color=ft.Colors.GREY_600),
                        ft.Text(formatted_date, size=12, color=ft.Colors.GREY_700),
                    ]),
                    ft.Text(
                        descrizione or "Nessuna descrizione", 
                        size=14,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS
                    ),
                ], spacing=5),
                bgcolor=ft.Colors.GREY_100,
                border_radius=10,
                padding=15,
                margin=ft.margin.only(bottom=10),
                on_click=lambda e, sid=shift_id: self.show_shift_details(sid),
            )
            shift_tiles.append(tile)
        
        return ft.Column([
            ft.Text("Turni Recenti", size=20, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            *shift_tiles,
        ])
    
    def show_shift_details(self, shift_id):
        """Show details of a specific shift"""
        conn = sqlite3.connect('turni.db')
        cursor = conn.cursor()
        
        # Get shift details
        cursor.execute('''
            SELECT data, commessa, descrizione 
            FROM turni 
            WHERE id = ?
        ''', (shift_id,))
        shift = cursor.fetchone()
        
        # Get personnel
        cursor.execute('''
            SELECT nome, ore 
            FROM personale 
            WHERE turno_id = ?
        ''', (shift_id,))
        personnel = cursor.fetchall()
        
        # Get materials
        cursor.execute('''
            SELECT descrizione, quantita 
            FROM materiali 
            WHERE turno_id = ?
        ''', (shift_id,))
        materials = cursor.fetchall()
        
        conn.close()
        
        if not shift:
            return
        
        data, commessa, descrizione = shift
        
        # Format date
        try:
            date_obj = datetime.strptime(data, '%Y-%m-%d')
            formatted_date = date_obj.strftime('%d/%m/%Y')
        except:
            formatted_date = data
        
        # Create details dialog
        details_content = ft.Column([
            ft.Text(commessa or "Turno", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            ft.Row([
                ft.Icon(ft.icons.CALENDAR_TODAY, color=ft.Colors.BLUE),
                ft.Text(f"Data: {formatted_date}", size=16),
            ]),
            ft.Container(height=10),
            ft.Text("Descrizione:", weight=ft.FontWeight.BOLD),
            ft.Text(descrizione or "Nessuna descrizione", size=14),
            ft.Container(height=10),
        ])
        
        # Add personnel if any
        if personnel:
            details_content.controls.append(ft.Text("Personale:", weight=ft.FontWeight.BOLD))
            for nome, ore in personnel:
                details_content.controls.append(
                    ft.Text(f"• {nome} ({ore}h)", size=14)
                )
            details_content.controls.append(ft.Container(height=10))
        
        # Add materials if any
        if materials:
            details_content.controls.append(ft.Text("Materiali:", weight=ft.FontWeight.BOLD))
            for desc, qty in materials:
                details_content.controls.append(
                    ft.Text(f"• {desc} ({qty})", size=14)
                )
        
        dialog = ft.AlertDialog(
            title=ft.Text("Dettagli Turno"),
            content=ft.Container(
                content=details_content,
                width=400,
            ),
            actions=[
                ft.TextButton("Chiudi", on_click=lambda _: self.close_dialog()),
            ],
        )
        
        self.page.dialog = dialog
        dialog.open = True
        self.page.update()
    
    # ============================================
    # NEW SHIFT VIEW
    # ============================================
    
    def show_new_shift_view(self):
        """Display form to create new shift"""
        self.page.clean()
        
        # Form fields
        date_field = ft.TextField(
            label="Data",
            value=datetime.now().strftime('%d/%m/%Y'),
            icon=ft.icons.CALENDAR_TODAY,
            width=300,
            hint_text="gg/mm/aaaa"
        )
        
        commessa_field = ft.TextField(
            label="Commessa",
            hint_text="es. Gordola 2 x 3",
            icon=ft.icons.WORK,
            width=300,
        )
        
        descrizione_field = ft.TextField(
            label="Descrizione Lavoro",
            hint_text="Dettagli del lavoro svolto",
            multiline=True,
            min_lines=3,
            max_lines=5,
            width=300,
        )
        
        # Personnel section
        personnel_list = ft.Column(spacing=10)
        
        def add_personnel():
            nome_field = ft.TextField(label="Nome", width=180)
            ore_field = ft.TextField(
                label="Ore", 
                width=80, 
                keyboard_type=ft.KeyboardType.NUMBER,
                value="8"
            )
            
            row = ft.Row([
                nome_field,
                ore_field,
                ft.IconButton(
                    icon=ft.icons.DELETE,
                    icon_color=ft.Colors.RED,
                    on_click=lambda _: remove_personnel(row),
                ),
            ])
            
            personnel_list.controls.append(row)
            self.page.update()
        
        def remove_personnel(row):
            personnel_list.controls.remove(row)
            self.page.update()
        
        add_personnel_btn = ft.ElevatedButton(
            "Aggiungi Persona",
            icon=ft.icons.PERSON_ADD,
            on_click=lambda _: add_personnel(),
        )
        
        # Materials section
        materials_list = ft.Column(spacing=10)
        
        def add_material():
            desc_field = ft.TextField(label="Materiale", width=180)
            qty_field = ft.TextField(label="Quantità", width=80)
            
            row = ft.Row([
                desc_field,
                qty_field,
                ft.IconButton(
                    icon=ft.icons.DELETE,
                    icon_color=ft.Colors.RED,
                    on_click=lambda _: remove_material(row),
                ),
            ])
            
            materials_list.controls.append(row)
            self.page.update()
        
        def remove_material(row):
            materials_list.controls.remove(row)
            self.page.update()
        
        add_material_btn = ft.ElevatedButton(
            "Aggiungi Materiale",
            icon=ft.icons.ADD_BOX,
            on_click=lambda _: add_material(),
        )
        
        # Save button
        def save_shift(e):
            # Validate required fields
            if not date_field.value or not commessa_field.value:
                self.show_snackbar("⚠️ Compilare data e commessa!", ft.Colors.ORANGE)
                return
            
            # Parse and validate date
            try:
                date_obj = datetime.strptime(date_field.value, '%d/%m/%Y')
                date_str = date_obj.strftime('%Y-%m-%d')
            except ValueError:
                self.show_snackbar("⚠️ Data non valida! Usa formato gg/mm/aaaa", ft.Colors.ORANGE)
                return
            
            # Save to database
            conn = sqlite3.connect('turni.db')
            cursor = conn.cursor()
            
            try:
                # Insert shift
                cursor.execute('''
                    INSERT INTO turni (data, commessa, descrizione)
                    VALUES (?, ?, ?)
                ''', (date_str, commessa_field.value, descrizione_field.value))
                
                turno_id = cursor.lastrowid
                
                # Insert personnel
                for row in personnel_list.controls:
                    nome = row.controls[0].value
                    ore = row.controls[1].value
                    if nome:
                        try:
                            ore_int = int(ore) if ore else 0
                            cursor.execute('''
                                INSERT INTO personale (turno_id, nome, ore)
                                VALUES (?, ?, ?)
                            ''', (turno_id, nome, ore_int))
                        except ValueError:
                            pass
                
                # Insert materials
                for row in materials_list.controls:
                    desc = row.controls[0].value
                    qty = row.controls[1].value
                    if desc:
                        cursor.execute('''
                            INSERT INTO materiali (turno_id, descrizione, quantita)
                            VALUES (?, ?, ?)
                        ''', (turno_id, desc, qty or ""))
                
                conn.commit()
                self.show_snackbar("✅ Turno salvato con successo!", ft.Colors.GREEN)
                
                # Return to home after short delay
                self.page.update()
                import time
                time.sleep(1)
                self.show_home_view()
                
            except Exception as ex:
                self.show_snackbar(f"❌ Errore: {str(ex)}", ft.Colors.RED)
            finally:
                conn.close()
        
        save_btn = ft.ElevatedButton(
            "Salva Turno",
            icon=ft.icons.SAVE,
            on_click=save_shift,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.GREEN_700,
                color=ft.Colors.WHITE,
            ),
            width=300,
            height=50,
        )
        
        # Cancel button
        cancel_btn = ft.OutlinedButton(
            "Annulla",
            icon=ft.icons.CANCEL,
            on_click=lambda _: self.show_home_view(),
            width=300,
            height=50,
        )
        
        # Form layout
        form = ft.Column(
            [
                ft.Text("Nuovo Turno", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(height=20),
                
                ft.Text("Informazioni Base", size=18, weight=ft.FontWeight.BOLD),
                ft.Container(height=5),
                date_field,
                commessa_field,
                descrizione_field,
                
                ft.Container(height=20),
                ft.Text("Personale", size=18, weight=ft.FontWeight.BOLD),
                ft.Container(height=5),
                personnel_list,
                add_personnel_btn,
                
                ft.Container(height=20),
                ft.Text("Materiali", size=18, weight=ft.FontWeight.BOLD),
                ft.Container(height=5),
                materials_list,
                add_material_btn,
                
                ft.Container(height=30),
                save_btn,
                cancel_btn,
                ft.Container(height=20),
            ],
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        
        self.page.add(ft.Container(content=form, padding=20))
        self.page.update()
    
    # ============================================
    # HISTORY VIEW
    # ============================================
    
    def show_history_view(self):
        """Display shift history"""
        self.page.clean()
        
        # Get all shifts
        conn = sqlite3.connect('turni.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                t.id,
                t.data,
                t.commessa,
                t.descrizione,
                GROUP_CONCAT(p.nome, ', ') as persone,
                COUNT(DISTINCT p.id) as num_persone
            FROM turni t
            LEFT JOIN personale p ON t.id = p.turno_id
            GROUP BY t.id
            ORDER BY t.data DESC, t.created_at DESC
        ''')
        shifts = cursor.fetchall()
        conn.close()
        
        if not shifts:
            content = ft.Column([
                ft.Container(height=40),
                ft.Icon(ft.icons.HISTORY, size=100, color=ft.Colors.GREY_400),
                ft.Text("Nessuno storico disponibile", size=18, color=ft.Colors.GREY_600),
                ft.Container(height=10),
                ft.Text("I turni registrati appariranno qui", size=14, color=ft.Colors.GREY_500),
                ft.Container(height=20),
                ft.ElevatedButton(
                    "Crea Primo Turno",
                    icon=ft.icons.ADD,
                    on_click=lambda _: self.show_new_shift_view(),
                ),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)
        else:
            shift_cards = []
            for shift in shifts:
                shift_id, data, commessa, descrizione, persone, num_persone = shift
                
                # Format date
                try:
                    date_obj = datetime.strptime(data, '%Y-%m-%d')
                    formatted_date = date_obj.strftime('%d/%m/%Y')
                except:
                    formatted_date = data
                
                card = ft.Card(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Icon(ft.icons.WORK, color=ft.Colors.BLUE),
                                ft.Text(
                                    commessa or "Nessuna commessa", 
                                    weight=ft.FontWeight.BOLD, 
                                    size=16, 
                                    expand=1
                                ),
                                ft.Text(formatted_date, size=12, color=ft.Colors.GREY_700),
                            ]),
                            ft.Divider(height=1),
                            ft.Text(
                                descrizione or "Nessuna descrizione", 
                                size=14,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS
                            ),
                            ft.Row([
                                ft.Icon(ft.icons.PEOPLE, size=16, color=ft.Colors.GREEN),
                                ft.Text(
                                    persone or "Nessuno", 
                                    size=12, 
                                    color=ft.Colors.GREY_700,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                    expand=1
                                ),
                            ]),
                        ], spacing=5),
                        padding=15,
                        on_click=lambda e, sid=shift_id: self.show_shift_details(sid),
                    ),
                    margin=ft.margin.only(bottom=10),
                )
                shift_cards.append(card)
            
            content = ft.Column(
                [
                    ft.Row([
                        ft.Text("Storico Turni", size=24, weight=ft.FontWeight.BOLD, expand=1),
                        ft.Text(f"{len(shifts)} turni", size=14, color=ft.Colors.GREY_600),
                    ]),
                    ft.Container(height=20),
                    *shift_cards,
                ],
                scroll=ft.ScrollMode.AUTO,
            )
        
        self.page.add(ft.Container(content=content, padding=20, expand=True))
        self.page.update()
    
    # ============================================
    # SETTINGS VIEW
    # ============================================
    
    def show_settings_view(self):
        """Display settings"""
        self.page.clean()
        
        # Get database statistics
        conn = sqlite3.connect('turni.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM turni')
        total_shifts = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM personale')
        total_personnel = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM materiali')
        total_materials = cursor.fetchone()[0]
        
        # Get database size
        try:
            db_size = os.path.getsize('turni.db') / 1024  # KB
            db_size_str = f"{db_size:.2f} KB"
        except:
            db_size_str = "N/A"
        
        conn.close()
        
        # Statistics
        stats = ft.Column([
            ft.Text("Statistiche Database", size=18, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            ft.Row([
                ft.Icon(ft.icons.WORK, color=ft.Colors.BLUE),
                ft.Text(f"Turni: {total_shifts}", size=14),
            ]),
            ft.Row([
                ft.Icon(ft.icons.PEOPLE, color=ft.Colors.GREEN),
                ft.Text(f"Personale: {total_personnel}", size=14),
            ]),
            ft.Row([
                ft.Icon(ft.icons.INVENTORY, color=ft.Colors.ORANGE),
                ft.Text(f"Materiali: {total_materials}", size=14),
            ]),
            ft.Row([
                ft.Icon(ft.icons.STORAGE, color=ft.Colors.PURPLE),
                ft.Text(f"Dimensione DB: {db_size_str}", size=14),
            ]),
        ])
        
        # Export button
        def export_data(e):
            conn = sqlite3.connect('turni.db')
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM turni')
            count = cursor.fetchone()[0]
            conn.close()
            
            self.show_snackbar(
                f"📊 Funzione export in sviluppo ({count} turni disponibili)",
                ft.Colors.BLUE
            )
        
        export_btn = ft.ElevatedButton(
            "Esporta Dati (CSV)",
            icon=ft.icons.DOWNLOAD,
            on_click=export_data,
            width=300,
        )
        
        # Clear data button
        def clear_data(e):
            def confirm_clear(e):
                conn = sqlite3.connect('turni.db')
                cursor = conn.cursor()
                cursor.execute('DELETE FROM materiali')
                cursor.execute('DELETE FROM personale')
                cursor.execute('DELETE FROM turni')
                conn.commit()
                conn.close()
                
                dialog.open = False
                self.page.update()
                self.show_snackbar("🗑️ Tutti i dati sono stati cancellati", ft.Colors.ORANGE)
                self.show_home_view()
            
            def cancel_clear(e):
                dialog.open = False
                self.page.update()
            
            dialog = ft.AlertDialog(
                title=ft.Text("⚠️ Conferma Cancellazione"),
                content=ft.Text(
                    "Eliminare tutti i dati?\n\n"
                    "Questa azione cancellerà:\n"
                    f"• {total_shifts} turni\n"
                    f"• {total_personnel} registrazioni personale\n"
                    f"• {total_materials} materiali\n\n"
                    "Questa azione NON può essere annullata!"
                ),
                actions=[
                    ft.TextButton("Annulla", on_click=cancel_clear),
                    ft.TextButton("Elimina Tutto", on_click=confirm_clear),
                ],
            )
            self.page.dialog = dialog
            dialog.open = True
            self.page.update()
        
        clear_btn = ft.ElevatedButton(
            "Cancella Tutti i Dati",
            icon=ft.icons.DELETE_FOREVER,
            on_click=clear_data,
            width=300,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.RED_700,
                color=ft.Colors.WHITE,
            ),
        )
        
        # App info
        info = ft.Column([
            ft.Text("Informazioni App", size=18, weight=ft.FontWeight.BOLD),
            ft.Container(height=10),
            ft.Text("📱 Gestione Turni", size=16, weight=ft.FontWeight.BOLD),
            ft.Text("Versione: 1.0.0", size=14),
            ft.Text("Sviluppata con Python + Flet", size=14),
            ft.Container(height=5),
            ft.Text("© 2024 - MIT License", size=12, color=ft.Colors.GREY_600),
        ])
        
        # About button
        def show_about(e):
            about_dialog = ft.AlertDialog(
                title=ft.Text("Informazioni"),
                content=ft.Column([
                    ft.Text("📱 Gestione Turni", size=18, weight=ft.FontWeight.BOLD),
                    ft.Container(height=10),
                    ft.Text("App per la gestione dei turni lavorativi", size=14),
                    ft.Container(height=10),
                    ft.Text("Caratteristiche:", weight=ft.FontWeight.BOLD),
                    ft.Text("• Registrazione turni giornalieri", size=12),
                    ft.Text("• Gestione personale e materiali", size=12),
                    ft.Text("• Dashboard con statistiche", size=12),
                    ft.Text("• Storico completo", size=12),
                    ft.Container(height=10),
                    ft.Text("Tecnologie:", weight=ft.FontWeight.BOLD),
                    ft.Text("• Python 3.8+", size=12),
                    ft.Text("• Flet Framework", size=12),
                    ft.Text("• SQLite Database", size=12),
                ], tight=True),
                actions=[
                    ft.TextButton("Chiudi", on_click=lambda _: self.close_dialog()),
                ],
            )
            self.page.dialog = about_dialog
            about_dialog.open = True
            self.page.update()
        
        about_btn = ft.OutlinedButton(
            "Info App",
            icon=ft.icons.INFO_OUTLINE,
            on_click=show_about,
            width=300,
        )
        
        # Main content
        content = ft.Column(
            [
                ft.Text("Impostazioni", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(height=20),
                stats,
                ft.Container(height=30),
                export_btn,
                ft.Container(height=10),
                about_btn,
                ft.Container(height=30),
                ft.Divider(),
                ft.Container(height=10),
                clear_btn,
                ft.Container(height=20),
                info,
                ft.Container(height=20),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        
        self.page.add(ft.Container(content=content, padding=20))
        self.page.update()
    
    # ============================================
    # UTILITY METHODS
    # ============================================
    
    def show_snackbar(self, message, bgcolor=ft.Colors.GREEN):
        """Show snackbar notification"""
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=bgcolor,
        )
        self.page.snack_bar.open = True
        self.page.update()
    
    def close_dialog(self):
        """Close any open dialog"""
        if self.page.dialog:
            self.page.dialog.open = False
            self.page.update()


# ============================================
# MAIN ENTRY POINT
# ============================================

def main(page: ft.Page):
    """Main entry point for the application"""
    ShiftManagerApp(page)


if __name__ == "__main__":
    # Run the app
    ft.app(target=main)
