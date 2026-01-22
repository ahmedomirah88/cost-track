import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import sqlite3
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import json
import hashlib
import csv
import customtkinter as ctk 
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import logging
from decimal import Decimal
from typing import Optional, List, Dict, Tuple, Any
from contextlib import contextmanager

# Configure logging
logging.basicConfig(
    filename='cost_tracker.log',
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Modern Color Palette
THEME = {
    'primary': '#0F172A',       # Slate 900
    'primary_light': '#334155', # Slate 700
    'secondary': '#6366F1',     # Indigo 500
    'secondary_hover': '#4F46E5', # Indigo 600
    'accent': '#F43F5E',        # Rose 500
    'success': '#10B981',       # Emerald 500
    'warning': '#F59E0B',       # Amber 500
    'background': '#F8FAFC',    # Slate 50
    'card_bg': '#FFFFFF',       # White
    'header': '#1E293B',        # Slate 800
    'text': '#334155',          # Slate 700
    'text_light': '#94A3B8',    # Slate 400
    'border': '#E2E8F0',        # Slate 200
    'input_bg': '#FFFFFF'
}

# Authentication Database Setup
def setup_auth_database():
    """Initialize authentication database with default user and roles"""
    db_path = os.path.join(os.path.dirname(__file__), "auth.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'viewer',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Ensure 'role' column exists for legacy DBs
    cursor.execute("PRAGMA table_info(users)")
    cols = [row[1] for row in cursor.fetchall()]
    if 'role' not in cols:
        cursor.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'viewer'")
    
    # Check if default user exists
    cursor.execute('SELECT COUNT(*) FROM users WHERE username = ?', ('admin',))
    if cursor.fetchone()[0] == 0:
        # Create default admin user with password 'admin123'
        default_password = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)', 
                      ('admin', default_password, 'admin'))
    else:
        # Ensure legacy admin has correct role
        cursor.execute('UPDATE users SET role = ? WHERE username = ?', ('admin', 'admin'))
    
    conn.commit()
    conn.close()

def verify_credentials(username, password):
    """Verify user credentials against the database and return (id, role) or None"""
    db_path = os.path.join(os.path.dirname(__file__), "auth.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    cursor.execute('SELECT id, role FROM users WHERE username = ? AND password_hash = ?', 
                  (username, password_hash))
    
    result = cursor.fetchone()
    conn.close()
    
    return result

class LoginWindow:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Cement Lab Cost Tracker - Login")
        self.root.geometry("500x350")
        self.root.resizable(False, False)
        
        # Center window on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.root.winfo_screenheight() // 2) - (350 // 2)
        self.root.geometry(f"+{x}+{y}")
        
        self.authenticated = False
        self.user_role = 'viewer'
        self.username = None
        self.create_login_widgets()
    
    def create_login_widgets(self):
        # Main frame
        main_frame = ctk.CTkFrame(self.root, fg_color=THEME['primary'], height=250)
        main_frame.pack(fill='both', expand=True)
        
        # Header
        header = ctk.CTkLabel(main_frame, text="Cement Lab Cost Tracker", 
                         font=('Arial', 16, 'bold'), text_color='white')
        header.pack(pady=20)
        
        subtitle = ctk.CTkLabel(main_frame, text="Please log in to continue", 
                           font=('Arial', 10), text_color=THEME['text_light'])
        subtitle.pack(pady=(0, 20))
        
        # Login form frame
        form_frame = ctk.CTkFrame(main_frame, fg_color=THEME['primary'])
        form_frame.pack(padx=40, pady=10)
        
        # Username
        ctk.CTkLabel(form_frame, text="Username:", font=('Arial', 10), 
                text_color='white').pack(anchor='w', pady=(10, 5))
        self.username_entry = ctk.CTkEntry(form_frame, width=250, fg_color=THEME['input_bg'], text_color=THEME['text'])
        self.username_entry.pack(pady=(0, 15))
        self.username_entry.insert(0, "admin")
        self.username_entry.bind('<Return>', self.focus_password)
        
        # Password
        ctk.CTkLabel(form_frame, text="Password:", font=('Arial', 10), 
                text_color='white').pack(anchor='w', pady=(0, 5))
        self.password_entry = ctk.CTkEntry(form_frame, width=250, show='●', fg_color=THEME['input_bg'], text_color=THEME['text'])
        self.password_entry.pack(pady=(0, 20))
        self.password_entry.insert(0, "admin123")
        
        # Bind Enter key to login
        self.password_entry.bind('<Return>', lambda e: self.login())
        
        # Buttons frame
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=10)
        
        login_btn = ctk.CTkButton(button_frame, text="Login", font=('Arial', 11, 'bold'),
                             fg_color=THEME['secondary'], hover_color=THEME['secondary_hover'], text_color='white', width=120, command=self.login)
        login_btn.pack(side='left', padx=5)
        
        register_btn = ctk.CTkButton(button_frame, text="Register", font=('Arial', 11, 'bold'),
                                fg_color=THEME['success'], text_color='white', width=120, command=self.show_register)
        register_btn.pack(side='left', padx=5)
        
        # Info label
        self.info_label = ctk.CTkLabel(main_frame, text="Default: admin / admin123", 
                                   font=('Arial', 8), text_color=THEME['warning'])
        self.info_label.pack(pady=(10, 0))
    
    def focus_password(self, event=None):
        """Focus on password entry field"""
        self.password_entry.focus()
        return 'break'
    
    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showwarning("Input Error", "Please enter username and password")
            return
        
        result = verify_credentials(username, password)
        if result:
            self.authenticated = True
            self.user_role = result[1]
            self.username = username
            self.root.destroy()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password")
            self.password_entry.delete(0, tk.END)
            self.username_entry.select_range(0, tk.END)
            self.username_entry.focus()
    
    def show_register(self):
        register_window = ctk.CTkToplevel(self.root)
        register_window.title("Register New User")
        register_window.geometry("500x400")
        register_window.resizable(False, False)
        
        # Center on login window
        register_window.transient(self.root)
        register_window.grab_set()
        
        # Center window on screen
        register_window.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.root.winfo_screenheight() // 2) - (400 // 2)
        register_window.geometry(f"+{x}+{y}")
        
        main_frame = tk.Frame(register_window, bg=THEME['primary'], height=400)
        main_frame.pack(fill='both', expand=True)
        
        tk.Label(main_frame, text="Register New User", font=('Arial', 14, 'bold'),
                fg='white', bg=THEME['primary']).pack(pady=15)
        
        form_frame = tk.Frame(main_frame, bg=THEME['primary'])
        form_frame.pack(padx=40, pady=10)
        
        # New username
        tk.Label(form_frame, text="New Username:", font=('Arial', 10),
                fg='white', bg=THEME['primary']).pack(anchor='w', pady=(10, 5))
        new_username = tk.Entry(form_frame, width=30, font=('Arial', 10))
        new_username.pack(pady=(0, 15))
        
        # New password
        tk.Label(form_frame, text="Password:", font=('Arial', 10),
                fg='white', bg=THEME['primary']).pack(anchor='w', pady=(0, 5))
        new_password = tk.Entry(form_frame, width=30, font=('Arial', 10), show='●')
        new_password.pack(pady=(0, 15))
        
        # Confirm password
        tk.Label(form_frame, text="Confirm Password:", font=('Arial', 10),
                fg='white', bg=THEME['primary']).pack(anchor='w', pady=(0, 5))
        confirm_password = tk.Entry(form_frame, width=30, font=('Arial', 10), show='●')
        confirm_password.pack(pady=(0, 20))
        
        def register_user(event=None):
            username = new_username.get().strip()
            password = new_password.get()
            confirm = confirm_password.get()
            
            if not username or not password or not confirm:
                messagebox.showwarning("Input Error", "Please fill all fields")
                return
            
            if len(username) < 3:
                messagebox.showwarning("Invalid Username", "Username must be at least 3 characters")
                return
            
            if len(password) < 6:
                messagebox.showwarning("Weak Password", "Password must be at least 6 characters")
                return
            
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match")
                confirm_password.delete(0, tk.END)
                confirm_password.focus()
                return
            
            try:
                db_path = os.path.join(os.path.dirname(__file__), "auth.db")
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                password_hash = hashlib.sha256(password.encode()).hexdigest()
                cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                             (username, password_hash))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", f"User '{username}' registered successfully!")
                register_window.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists")
                new_username.delete(0, tk.END)
                new_username.focus()
            except Exception as e:
                messagebox.showerror("Error", f"Registration failed: {str(e)}")
        
        # Bind Enter key on confirm password field to register
        confirm_password.bind('<Return>', register_user)
        
        button_frame = tk.Frame(main_frame, bg=THEME['primary'])
        button_frame.pack(pady=15)
        
        tk.Button(button_frame, text="Register", font=('Arial', 11, 'bold'),
                 bg=THEME['success'], fg='white', width=12, command=register_user,
                 relief='raised', bd=1).pack(side='left', padx=5)
        
        tk.Button(button_frame, text="Cancel", font=('Arial', 11, 'bold'),
                 bg=THEME['accent'], fg='white', width=12, command=register_window.destroy,
                 relief='raised', bd=1).pack(side='left', padx=5)
    
    def show(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()
        return self.authenticated
    
    def on_closing(self):
        """Handle window close button"""
        if messagebox.askokcancel("Quit", "Are you sure you want to exit?"):
            self.root.destroy()

# Define tests and their base chemicals with quantities per unit
tests_base_chemicals = {
    "X-ray Analysis": [
        {"name": "GA powder", "unit": "kg", "quantity_per_unit": 1, "tests_per_unit": 1000, "base_price": 9000.00},  # 1gm per sample, 1000gm = 1kg
    ],
    "Insoluble Residue (IR)": [
        {"name": "HCl 37%", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 66, "base_price": 1000.00},  # 2.5L for 165 tests
        {"name": "NaOH", "unit": "kg", "quantity_per_unit": 1.0, "tests_per_unit": 100, "base_price": 1000.00},  # 1kg for 100 tests
        {"name": "Filter paper", "unit": "100 papers", "quantity_per_unit": 1.0, "tests_per_unit": 66.67, "base_price": 1450.00},  # 1.5 per test, so 100/1.5 = 66.67 tests per 100 papers
    ],
    "Free SiO2": [
        {"name": "HCl 37%", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 20, "base_price": 1000.00},  # 2.5L for 50 tests
        {"name": "NaOH", "unit": "kg", "quantity_per_unit": 1.0, "tests_per_unit": 83, "base_price": 1000.00},  # 1kg for 83 tests
        {"name": "KHSO₄", "unit": "kg", "quantity_per_unit": 1.0, "tests_per_unit": 100, "base_price": 1500.00},  # 1kg for 100 tests
        {"name": "Filter paper", "unit": "100 papers", "quantity_per_unit": 1.0, "tests_per_unit": 50, "base_price": 1450.00},  # 2 per test, so 100/2 = 50 tests per 100 papers
    ],
    "Cl by Methrom": [
        {"name": "HNO3", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 100, "base_price": 1000.00},  # 2.5L for 250 tests
        {"name": "AgNO3 0.05N", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 22.22, "base_price": 755.56},  # 45ml per test, so 1L contains ~22 tests worth
        {"name": "Filter paper", "unit": "100 papers", "quantity_per_unit": 1.0, "tests_per_unit": 100, "base_price": 1450.00},  # 1 per test, so 100 papers = 100 tests
        {"name": "Electrode share", "unit": "each", "quantity_per_unit": 1, "tests_per_unit": 100, "base_price": 200.00},  # Assume electrode lasts 100 tests
    ],
    "Free Lime": [
        {"name": "Ethylene glycol", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 12.5, "base_price": 1250.00},  # 80ml per test
        {"name": "Filter paper", "unit": "100 papers", "quantity_per_unit": 1.0, "tests_per_unit": 100, "base_price": 1450.00},  # 1 per test, so 100 papers = 100 tests
    ],
    "CK Content": [
        {"name": "EDTA 0.05N", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 4, "base_price": 372.00},  # 250ml per test, so 1L contains 4 tests worth
        {"name": "NaOH", "unit": "kg", "quantity_per_unit": 1, "tests_per_unit": 1000, "base_price": 150000.00},  # 1gm per test
        {"name": "Triethylamine", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 80, "base_price": 24000.00},  # 12.5ml per test
        {"name": "GF filter paper", "unit": "100 papers", "quantity_per_unit": 1.0, "tests_per_unit": 100, "base_price": 1450.00},  # 1 per test, so 100 papers = 100 tests
        {"name": "Ethanol", "unit": "L", "quantity_per_unit": 1, "tests_per_unit": 50, "base_price": 2500.00},  # 20ml per test
    ]
}

class CementLabCostTracker:
    def __init__(self, user_role='viewer', username=None):
        self.root = ctk.CTk()
        self.root.title("Cement Lab Cost Tracker")
        self.user_role = user_role
        self.username = username
        self.low_stock_threshold = 10
        self.root.geometry("1200x800")  # Increased size for better layout
        
        # Use global modern theme
        self.colors = THEME.copy()
        # Add compatibility alias
        self.colors['button_hover'] = self.colors['secondary_hover']
        
        self.root.configure(bg=self.colors['background'])
        self.root.minsize(1000, 700)  # Minimum size
        
        self.create_menu()
        self.create_status_bar()
        self.setup_database()
        self.load_prices()
        self.load_consumptions()
        self.create_widgets()
        self.apply_styles()
    
    def create_status_bar(self):
        self.status_frame = ctk.CTkFrame(self.root, fg_color=self.colors['primary'], height=25)
        self.status_frame.pack(fill='x', side='bottom')
        self.status_frame.pack_propagate(False)
        
        self.status_label = ctk.CTkLabel(
            self.status_frame, 
            text="Ready - Cement Lab Cost Tracker v2.0", 
            text_color='white',
            font=('Arial', 9)
        )
        self.status_label.pack(side='left', padx=10)
        
        self.record_count_label = ctk.CTkLabel(
            self.status_frame, 
            text="Records: 0", 
            text_color='white',
            font=('Arial', 9)
        )
        self.record_count_label.pack(side='right', padx=10)
    
    def apply_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Button styles (Legacy support, though most are CTkButton now)
        style.configure('Custom.TButton', 
                       background=self.colors['secondary'],
                       foreground='white',
                       font=('Arial', 10, 'bold'),
                       borderwidth=1,
                       relief='raised')
        
        style.map('Custom.TButton',
                 background=[('active', self.colors['button_hover'])],
                 foreground=[('active', 'white')])
        
        # Treeview styles
        style.configure('Treeview',
                       background=self.colors['card_bg'],
                       foreground=self.colors['text'],
                       fieldbackground=self.colors['card_bg'],
                       font=('Arial', 9))
        
        style.configure('Treeview.Heading',
                       background=self.colors['header'],
                       foreground='white',
                       font=('Arial', 10, 'bold'))
        
        style.map('Treeview',
                 background=[('selected', self.colors['secondary'])],
                 foreground=[('selected', 'white')])
        
        # Combobox styles
        style.configure('TCombobox',
                       fieldbackground=self.colors['card_bg'],
                       background=self.colors['card_bg'],
                       foreground=self.colors['text'],
                       arrowcolor=self.colors['text'],
                       font=('Arial', 10))
        
        # Scrollbar
        style.configure("Vertical.TScrollbar",
                       background=self.colors['border'],
                       troughcolor=self.colors['background'],
                       arrowcolor=self.colors['text'])
        
        # Label styles
        style.configure('TLabel', background=self.colors['background'], foreground=self.colors['text'], font=('Arial', 10))
    
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Export to PDF", command=self.export_to_pdf, accelerator="Ctrl+P")
        file_menu.add_command(label="Export to CSV", command=self.export_to_csv, accelerator="Ctrl+C")
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit, accelerator="Ctrl+Q")
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        # 'Update Chemical Prices' removed — use Export → Show Price List instead
        edit_menu.add_command(label="Refresh Records", command=self.refresh_records, accelerator="F5")
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Filter by Month", command=self.show_filter_dialog)
        view_menu.add_command(label="Analytics & Charts", command=self.show_analytics)
        
        # Inventory menu
        inventory_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Inventory", menu=inventory_menu)
        inventory_menu.add_command(label="View Inventory", command=self.show_inventory_view)
        inventory_menu.add_command(label="Add Stock", command=self.show_add_stock_dialog)
        inventory_menu.add_command(label="View History", command=self.show_inventory_history)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-p>', lambda e: self.export_to_pdf())
        self.root.bind('<Control-c>', lambda e: self.export_to_csv())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        self.root.bind('<F5>', lambda e: self.refresh_records())
    
    
    
    def show_filter_dialog(self):
        # Simple filter dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Filter Records")
        dialog.geometry("300x200")
        dialog.resizable(True, True)
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Filter Options", font=('Arial', 12, 'bold')).pack(pady=10)
        
        # Month filter
        tk.Label(dialog, text="Month:").pack()
        month_var = tk.StringVar(value=self.month_filter.get())
        month_combo = ttk.Combobox(dialog, textvariable=month_var, 
                                  values=['All'] + [f"{month} {year}" for year in range(2024, 2028) for month in ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']], 
                                  state="readonly")
        month_combo.pack(pady=5)
        
        # Year filter
        tk.Label(dialog, text="Year:").pack()
        year_var = tk.StringVar(value=self.year_filter.get())
        year_combo = ttk.Combobox(dialog, textvariable=year_var, values=['All'] + list(map(str, range(2024, 2028))), state="readonly")
        year_combo.pack(pady=5)
        
        def apply_filter():
            self.month_filter.set(month_var.get())
            self.year_filter.set(year_var.get())
            self.filter_records()
            dialog.destroy()
        
        tk.Button(dialog, text="Apply Filter", command=apply_filter, bg=self.colors['secondary'], fg='white').pack(pady=10)
    
    def show_about(self):
        about_text = """Cement Lab Cost Tracker v2.0
        
A comprehensive tool for tracking laboratory test costs
in cement manufacturing processes.

Features:
- Chemical cost calculation per test
- Equipment and labor cost tracking
- Detailed record summaries
- Export to PDF and CSV
- Modern GUI with menu system

Developed with Python and Tkinter"""
        
        messagebox.showinfo("About", about_text)
    
    def setup_database(self):
        conn = sqlite3.connect('cement_lab_costs.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                test_type TEXT,
                num_tests INTEGER,
                chemical_cost REAL,
                equipment_cost REAL,
                labor_cost REAL,
                total_cost REAL,
                notes TEXT
            )
        ''')
        conn.commit()
        conn.close()
        
        # Setup inventory database
        self.setup_inventory_database()
    
    def setup_inventory_database(self):
        """Initialize inventory database to track chemical stock"""
        conn = sqlite3.connect('inventory.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chemical_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chemical_name TEXT UNIQUE NOT NULL,
                current_quantity REAL DEFAULT 0,
                unit TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chemical_name TEXT NOT NULL,
                consumed_quantity REAL,
                test_type TEXT,
                num_tests INTEGER,
                transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(chemical_name) REFERENCES chemical_inventory(chemical_name)
            )
        ''')
        
        # Initialize all chemicals from tests_base_chemicals
        chemicals_set = set()
        for test, chems in tests_base_chemicals.items():
            for chem in chems:
                chemicals_set.add((chem['name'], chem.get('unit', '')))
        
        for chem_name, unit in chemicals_set:
            cursor.execute('''
                INSERT OR IGNORE INTO chemical_inventory (chemical_name, unit, current_quantity)
                VALUES (?, ?, 0)
            ''', (chem_name, unit))
        
        conn.commit()
        conn.close()
    
    def load_prices(self):
        try:
            with open('chemical_prices.json', 'r') as f:
                saved_prices = json.load(f)
                for test, chemicals in saved_prices.items():
                    if test in tests_base_chemicals:
                        for chem in tests_base_chemicals[test]:
                            for saved_chem in chemicals:
                                if chem['name'] == saved_chem['name']:
                                    chem['base_price'] = saved_chem['price']
        except FileNotFoundError:
            self.save_prices()
    
    def save_prices(self):
        prices_to_save = {}
        for test, chemicals in tests_base_chemicals.items():
            prices_to_save[test] = [
                {"name": chem["name"], "price": chem["base_price"]}
                for chem in chemicals
            ]
        
        with open('chemical_prices.json', 'w') as f:
            json.dump(prices_to_save, f, indent=2)

    def load_consumptions(self):
        try:
            with open('chemical_consumption.json', 'r') as f:
                saved = json.load(f)
                for test, chemicals in saved.items():
                    if test in tests_base_chemicals:
                        for chem in tests_base_chemicals[test]:
                            for saved_chem in chemicals:
                                if chem['name'] == saved_chem.get('name'):
                                    # update numeric fields if present
                                    if 'quantity_per_unit' in saved_chem:
                                        chem['quantity_per_unit'] = saved_chem['quantity_per_unit']
                                    if 'tests_per_unit' in saved_chem:
                                        chem['tests_per_unit'] = saved_chem['tests_per_unit']
                                    if 'unit' in saved_chem:
                                        chem['unit'] = saved_chem['unit']
        except FileNotFoundError:
            self.save_consumptions()

    def save_consumptions(self):
        data = {}
        for test, chems in tests_base_chemicals.items():
            data[test] = [
                {
                    'name': chem['name'],
                    'quantity_per_unit': chem.get('quantity_per_unit', 1),
                    'tests_per_unit': chem.get('tests_per_unit', 1),
                    'unit': chem.get('unit', '')
                }
                for chem in chems
            ]
        with open('chemical_consumption.json', 'w') as f:
            json.dump(data, f, indent=2)
    
    def update_inventory_on_test_record(self, test_name, num_tests):
        """Update inventory database when a test record is added"""
        if test_name not in tests_base_chemicals:
            return
        
        conn = sqlite3.connect('inventory.db')
        cursor = conn.cursor()
        
        for chem in tests_base_chemicals[test_name]:
            chem_name = chem['name']
            # Calculate quantity consumed
            quantity_consumed = (num_tests / chem.get('tests_per_unit', 1)) * chem.get('quantity_per_unit', 1)
            
            # Update current inventory
            cursor.execute('''
                UPDATE chemical_inventory 
                SET current_quantity = current_quantity - ?
                WHERE chemical_name = ?
            ''', (quantity_consumed, chem_name))
            
            # Record transaction in history
            cursor.execute('''
                INSERT INTO inventory_history (chemical_name, consumed_quantity, test_type, num_tests)
                VALUES (?, ?, ?, ?)
            ''', (chem_name, quantity_consumed, test_name, num_tests))
        
        conn.commit()
        conn.close()

    def refresh_consumption_preview(self):
        try:
            # ensure preview_tree exists
            if not hasattr(self, 'preview_tree'):
                return
            self.preview_tree.delete(*self.preview_tree.get_children())
            for test, chems in tests_base_chemicals.items():
                parts = []
                for chem in chems:
                    qty_per_test = 0
                    try:
                        qty_per_test = (chem.get('quantity_per_unit', 1) ) / float(chem.get('tests_per_unit', 1))
                    except Exception:
                        qty_per_test = 0
                    parts.append(f"{chem['name']}: {qty_per_test:.4g}{chem.get('unit','')}")
                self.preview_tree.insert('', 'end', values=(test, ' ; '.join(parts)))
        except Exception:
            pass
    
    def create_widgets(self):
        # Header
        header_frame = ctk.CTkFrame(self.root, fg_color=self.colors['header'], height=80)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        header_label = ctk.CTkLabel(
            header_frame,
            text="✏️ CEMENT LAB COST TRACKER",
            text_color='white',
            font=('Arial', 18, 'bold')
        )
        header_label.pack(expand=True)
        
        # Main content area (use PanedWindow so user can resize left/right panes by dragging sash)
        main_frame = ctk.CTkFrame(self.root, fg_color=self.colors['background'])
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)

        paned = tk.PanedWindow(main_frame, orient='horizontal')
        paned.pack(fill='both', expand=True)

        # Left pane: vertical paned window (input area above, export area below)
        left_pane = tk.PanedWindow(paned, orient='vertical')
        paned.add(left_pane, minsize=300)

        # Right pane: vertical paned window (records area above, summary below)
        right_pane = tk.PanedWindow(paned, orient='vertical')
        paned.add(right_pane)

        # Build UI inside the vertical panes
        self.create_input_form(left_pane)
        self.create_records_view(right_pane)
    
    def create_input_form(self, parent):
        # Create main container for input form. If parent is a PanedWindow, add two panes (input and export).
        input_container = ctk.CTkFrame(parent if not isinstance(parent, tk.PanedWindow) else None, fg_color=self.colors['card_bg'])
        # When parent is a PanedWindow, we add panes instead of packing
        if isinstance(parent, tk.PanedWindow):
            input_container = ctk.CTkFrame(parent, fg_color=self.colors['card_bg'])
            parent.add(input_container, minsize=200)
        else:
            input_container.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Scrollable area for main form content
        canvas = tk.Canvas(input_container, bg=self.colors['card_bg'])
        scrollbar = ttk.Scrollbar(input_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=self.colors['card_bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        # Make inner frame width follow canvas width when resized
        canvas.bind('<Configure>', lambda e: canvas.itemconfig(window_id, width=e.width))

        # Pack canvas and scrollbar so scrollbar spans full left-panel height
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Add form content to scrollable frame
        ctk.CTkLabel(scrollable_frame, text="📝 NEW TEST ENTRY", 
                text_color='black',
                font=('Arial', 18, 'bold')).pack(pady=15)
        
        # Test selection - NOW SHOWING ALL TESTS AS CHECKBOXES
        ctk.CTkLabel(scrollable_frame, text="Select Test(s):", text_color='black', font=('Arial', 12, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))
        
        # Frame for test checkboxes
        self.test_frame = ctk.CTkFrame(scrollable_frame, fg_color=self.colors['card_bg'])
        self.test_frame.pack(fill='x', padx=15, pady=5)
        
        self.selected_tests = {}  # Dictionary to store test selections
        for test_name in tests_base_chemicals.keys():
            var = tk.BooleanVar()
            checkbox = ctk.CTkCheckBox(
                self.test_frame,
                text=test_name,
                variable=var,
                command=lambda t=test_name, v=var: self.on_test_checkbox_selected(t, v),
                font=('Arial', 12, 'bold'),
                text_color='black'
            )
            checkbox.pack(anchor='w', pady=2)
            self.selected_tests[test_name] = var
        
        # (Update Chemical Prices button removed — use Price List in Export Options)
        
        def open_add_test_dialog():
            if getattr(self, 'user_role', 'viewer') != 'admin':
                messagebox.showerror("Access Denied", "Only admins can add new tests.")
                return
            popup = tk.Toplevel(self.root)
            popup.title("Add New Test")
            popup.geometry("360x160")
            popup.transient(self.root)
            popup.grab_set()
            ctk.CTkLabel(popup, text="New Test Name:", text_color='black', font=('Arial', 12, 'bold')).pack(pady=(12, 6))
            name_var = tk.StringVar()
            ctk.CTkEntry(popup, textvariable=name_var, width=280, text_color='black').pack(pady=(0, 12))
            def submit():
                name = name_var.get().strip()
                if not name:
                    messagebox.showwarning("Input Error", "Please enter a test name")
                    return
                if name in tests_base_chemicals:
                    messagebox.showwarning("Duplicate", "Test already exists")
                    return
                tests_base_chemicals[name] = []
                try:
                    self.save_prices()
                    self.save_consumptions()
                except Exception:
                    pass
                var = tk.BooleanVar()
                checkbox = ctk.CTkCheckBox(
                    self.test_frame,
                    text=name,
                    variable=var,
                    command=lambda t=name, v=var: self.on_test_checkbox_selected(t, v),
                    font=('Arial', 12),
                    text_color=self.colors.get('text', 'white')
                )
                checkbox.pack(anchor='w', pady=2)
                self.selected_tests[name] = var
                if hasattr(self, 'test_filter_combo'):
                    try:
                        self.test_filter_combo.configure(values=['All'] + list(tests_base_chemicals.keys()))
                    except Exception:
                        pass
                popup.destroy()
            ctk.CTkButton(popup, text="Add Test", command=submit, fg_color=self.colors['success'], text_color='black', font=('Arial', 12, 'bold')).pack(pady=(0, 10))
        
        if getattr(self, 'user_role', 'viewer') == 'admin':
            add_test_btn = ctk.CTkButton(self.test_frame, text="➕ Add New Test", command=open_add_test_dialog, fg_color=self.colors['accent'], text_color='white')
            add_test_btn.pack(anchor='w', padx=15, pady=(8, 4))
        
        # Number of tests
        ctk.CTkLabel(scrollable_frame, text="Number of Tests:", text_color='black', font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))
        self.num_tests_var = tk.IntVar(value=1)
        num_spinbox = tk.Spinbox(scrollable_frame, from_=1, to=1000, textvariable=self.num_tests_var, width=30, font=('Arial', 10))
        num_spinbox.pack(padx=15, pady=5)
        
        # Additional costs
        ctk.CTkLabel(scrollable_frame, text="Additional Costs (per test):", text_color='black', font=('Arial', 11, 'bold')).pack(pady=(20, 5))
        
        ctk.CTkLabel(scrollable_frame, text="Equipment Cost (EGP):", text_color='black').pack(anchor='w', padx=15)
        self.equipment_cost = tk.DoubleVar(value=0.0)
        tk.Spinbox(scrollable_frame, from_=0, to=1000, increment=0.1, textvariable=self.equipment_cost, width=30, font=('Arial', 10)).pack(padx=15, pady=2)
        
        ctk.CTkLabel(scrollable_frame, text="Labor Cost (EGP):", text_color='black').pack(anchor='w', padx=15)
        self.labor_cost = tk.DoubleVar(value=0.0)
        labor_spinbox = tk.Spinbox(scrollable_frame, from_=0, to=1000, increment=0.1, textvariable=self.labor_cost, width=30, font=('Arial', 10))
        labor_spinbox.pack(padx=15, pady=2)
        
        # Total labor cost display
        self.labor_total_label = ctk.CTkLabel(scrollable_frame, text="Total Labor Cost: EGP0.00", text_color='black', font=('Arial', 10, 'bold'))
        self.labor_total_label.pack(anchor='w', padx=15, pady=(2, 10))
        # Inflation inputs
        ctk.CTkLabel(scrollable_frame, text="Inflation Rate (%)", text_color='black').pack(anchor='w', padx=15)
        self.inflation_rate = tk.StringVar(value="0.0")
        ctk.CTkEntry(scrollable_frame, textvariable=self.inflation_rate, width=120).pack(padx=15, pady=2)
        self.apply_inflation = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(scrollable_frame, text="Apply inflation to total", variable=self.apply_inflation, text_color='black').pack(anchor='w', padx=15, pady=(2,10))
        
        # Bind updates to show total labor cost
        self.num_tests_var.trace('w', lambda *args: self.update_labor_total_display())
        self.labor_cost.trace('w', lambda *args: self.update_labor_total_display())
        
        # Notes
        ctk.CTkLabel(scrollable_frame, text="Notes:", text_color='black', font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(15, 5))
        notes_frame = ctk.CTkFrame(scrollable_frame, fg_color='transparent', corner_radius=0, border_color=self.colors['primary'], border_width=1)
        notes_frame.pack(padx=15, pady=5, fill='x')
        self.notes_text = ctk.CTkTextbox(notes_frame, height=80, width=350, fg_color=self.colors['input_bg'], text_color='black')
        self.notes_text.pack(padx=4, pady=4, fill='x')
        
        # Submit button
        submit_btn = ctk.CTkButton(
            scrollable_frame,
            text="✅ ADD TEST RECORD",
            command=self.add_test_record,
            fg_color=self.colors['success'],
            text_color='white',
            font=('Arial', 11, 'bold'),
        )
        submit_btn.pack(pady=20, padx=15, fill='x')
        
        # EXPORT SECTION - fixed at bottom of left panel; if parent is PanedWindow, add as bottom pane
        export_frame = ctk.CTkFrame(parent if not isinstance(parent, tk.PanedWindow) else None, fg_color=self.colors['card_bg'])
        if isinstance(parent, tk.PanedWindow):
            export_frame = ctk.CTkFrame(parent, fg_color=self.colors['card_bg'])
            parent.add(export_frame, minsize=120)
        else:
            export_frame.pack(side='bottom', fill='x', padx=5, pady=5)
        
        # Title for export section
        ctk.CTkLabel(export_frame, text="📊 EXPORT OPTIONS", 
                text_color=self.colors['primary'],
                font=('Arial', 12, 'bold')).pack(pady=5)
        
        # PDF Export Button - FIXED AND VISIBLE
        pdf_btn = ctk.CTkButton(
            export_frame,
            text="📄 EXPORT ALL RECORDS TO PDF",
            command=self.export_to_pdf,
            fg_color=self.colors['secondary'],
            text_color='white',
            font=('Arial', 11, 'bold'),
            width=200
        )
        pdf_btn.pack(pady=10, padx=15, fill='x')
        
        # CSV Export Button
        csv_btn = ctk.CTkButton(
            export_frame,
            text="📈 EXPORT TO CSV",
            command=self.export_to_csv,
            fg_color=self.colors['primary_light'],
            text_color='white',
            font=('Arial', 10, 'bold'),
            width=200
        )
        csv_btn.pack(pady=5, padx=15, fill='x')
        
        # Show price list button (bottom area of left panel)
        price_btn = ctk.CTkButton(
            export_frame,
            text="📋 SHOW PRICE LIST",
            command=self.show_price_list,
            fg_color=self.colors['primary_light'],
            text_color='white',
            font=('Arial', 10, 'bold')
        )
        price_btn.pack(pady=6, padx=15, fill='x')

        # Edit consumptions button
        cons_btn = ctk.CTkButton(
            export_frame,
            text="⚖️ EDIT CONSUMPTIONS",
            command=self.show_consumption_list,
            fg_color=self.colors['primary_light'],
            text_color='white',
            font=('Arial', 10, 'bold')
        )
        cons_btn.pack(pady=6, padx=15, fill='x')

        # Add a visual separator to make sure it's visible
        separator = ctk.CTkFrame(export_frame, fg_color=self.colors['accent'], height=2)
        separator.pack(fill='x', pady=5)
        
        # Add a small instruction label
        ctk.CTkLabel(export_frame, text="Click above to export all records", 
                text_color=self.colors['primary'],
                font=('Arial', 8)).pack(pady=2)
        
        # Consumption preview (per test) - small Treeview
        preview_frame = ctk.CTkFrame(export_frame, fg_color=self.colors['card_bg'])
        preview_frame.pack(fill='both', padx=8, pady=(6,8))

        pv_cols = ('Test', 'Consumption')
        self.preview_tree = ttk.Treeview(preview_frame, columns=pv_cols, show='headings', height=5)
        for c in pv_cols:
            self.preview_tree.heading(c, text=c)
        self.preview_tree.column('Test', width=140)
        self.preview_tree.column('Consumption', width=240)

        pv_scroll = ttk.Scrollbar(preview_frame, orient='vertical', command=self.preview_tree.yview)
        self.preview_tree.configure(yscrollcommand=pv_scroll.set)
        self.preview_tree.pack(side='left', fill='both', expand=True)
        pv_scroll.pack(side='right', fill='y')

        # populate preview
        self.refresh_consumption_preview()

        def edit_selected_preview():
            sel = self.preview_tree.selection()
            if not sel:
                messagebox.showwarning('Select', 'Please select a test to edit')
                return
            test_name = self.preview_tree.item(sel[0], 'values')[0]
            self.show_consumption_list(test_name)

        edit_preview_btn = ctk.CTkButton(export_frame, text='✏️ Edit Selected', command=edit_selected_preview, fg_color=self.colors['warning'], text_color='white')
        edit_preview_btn.pack(pady=(0,8), padx=15, fill='x')
    
    def on_test_checkbox_selected(self, test_name, var):
        if var.get():  # If checkbox is checked
            # Show detailed breakdown
            total_chem_cost = 0
            for chem in tests_base_chemicals[test_name]:
                cost_per_test = self.compute_cost_per_test(chem)
                total_chem_cost += cost_per_test
            
            details = f"Selected Test: {test_name}\n"
            details += f"Estimated Chemical Cost per test: EGP{total_chem_cost:.2f}\n\n"
            details += "Chemicals used:\n"
            for chem in tests_base_chemicals[test_name]:
                cost_per_test = self.compute_cost_per_test(chem)
                details += f"- {chem['name']} ({chem['quantity_per_unit']}{chem['unit']} per {chem['tests_per_unit']} tests): EGP{cost_per_test:.2f} per test\n"
            
            messagebox.showinfo("Chemical Information", details)
    
    def update_labor_total_display(self):
        """Update the total labor cost display based on number of tests and labor cost"""
        num_tests = self.num_tests_var.get()
        labor_cost = self.labor_cost.get()
        total_labor = num_tests * labor_cost
        self.labor_total_label.configure(text=f"Total Labor Cost: EGP{total_labor:.2f}")

    def compute_cost_per_test(self, chem: Dict[str, Any]) -> float:
        """
        Compute cost per test for a chemical.
        
        Special-case: if the unit is 'each' (e.g. Electrode share), treat the stored
        `base_price` as a per-test price (do not divide by `tests_per_unit`).
        Otherwise compute (base_price * quantity_per_unit) / tests_per_unit.
        
        Args:
            chem: Chemical dictionary with keys: unit, quantity_per_unit, tests_per_unit, base_price
            
        Returns:
            float: Cost per test for this chemical
        """
        try:
            unit = str(chem.get('unit', '')).lower()
            qty = float(chem.get('quantity_per_unit', 1))
            tests_per = float(chem.get('tests_per_unit', 1))
            base_price = float(chem.get('base_price', 0.0))

            if unit.startswith('each') or unit == 'each':
                return base_price * qty
            
            # fallback: if tests_per is <= 1 treat base_price as per-test
            if tests_per <= 1:
                return base_price * qty

            return (base_price * qty) / tests_per
        except (ValueError, TypeError) as e:
            logger.warning(f"Error computing cost for chemical {chem.get('name', 'unknown')}: {str(e)}")
            return 0.0
    
    def create_records_view(self, parent):
        # If parent is a PanedWindow, split into upper (filters + tree) and lower (summary)
        if isinstance(parent, tk.PanedWindow):
            upper = ctk.CTkFrame(parent, fg_color=self.colors['card_bg'])
            parent.add(upper, minsize=300)
            lower = ctk.CTkFrame(parent, fg_color=self.colors['card_bg'])
            parent.add(lower, minsize=60)
            container = upper
            summary_parent = lower
        else:
            container = parent
            summary_parent = parent

        header_frame = ctk.CTkFrame(container, fg_color=self.colors['primary'])
        header_frame.pack(fill='x', padx=15, pady=(10, 5))
        ctk.CTkLabel(header_frame, text="📊 TEST RECORDS", 
                text_color='white',
                font=('Arial', 14, 'bold')).pack(pady=8)

        # Search and filter frame
        filter_frame = ctk.CTkFrame(container, fg_color=self.colors['card_bg'])
        filter_frame.pack(fill='x', padx=15, pady=5)
        
        ctk.CTkLabel(filter_frame, text="Month Filter:", text_color=self.colors['header']).pack(side='left')
        self.month_filter = tk.StringVar()
        month_combo = ctk.CTkComboBox(
            filter_frame,
            variable=self.month_filter,
            values=['All'] + [f"{month} {year}" for year in range(2024, 2027) for month in ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']],
            width=120,
            command=lambda _: self.filter_records(),
            fg_color=self.colors['card_bg'],
            text_color=self.colors['text'],
            border_color=self.colors['primary'],
            button_color=self.colors['secondary'],
            button_hover_color=self.colors['button_hover'],
            dropdown_fg_color=self.colors['card_bg'],
            dropdown_text_color=self.colors['text']
        )
        month_combo.set('All')
        month_combo.pack(side='left', padx=5)
        
        ctk.CTkLabel(filter_frame, text="Year Filter:", text_color=self.colors['header']).pack(side='left', padx=(20, 0))
        self.year_filter = tk.StringVar()
        year_combo = ctk.CTkComboBox(
            filter_frame,
            variable=self.year_filter,
            values=['All'] + list(map(str, range(2024, 2027))),
            width=80,
            command=lambda _: self.filter_records(),
            fg_color=self.colors['card_bg'],
            text_color=self.colors['text'],
            border_color=self.colors['primary'],
            button_color=self.colors['secondary'],
            button_hover_color=self.colors['button_hover'],
            dropdown_fg_color=self.colors['card_bg'],
            dropdown_text_color=self.colors['text']
        )
        year_combo.set('All')
        year_combo.pack(side='left', padx=5)

        # Day filter added beside Month/Year
        ctk.CTkLabel(filter_frame, text="Day:", text_color=self.colors['header']).pack(side='left', padx=(10, 0))
        self.day_filter = tk.StringVar()
        day_values = ['All'] + [f"{i:02d}" for i in range(1, 32)]
        day_combo = ctk.CTkComboBox(
            filter_frame,
            variable=self.day_filter,
            values=day_values,
            width=60,
            command=lambda _: self.filter_records(),
            fg_color=self.colors['card_bg'],
            text_color=self.colors['text'],
            border_color=self.colors['primary'],
            button_color=self.colors['secondary'],
            button_hover_color=self.colors['button_hover'],
            dropdown_fg_color=self.colors['card_bg'],
            dropdown_text_color=self.colors['text']
        )
        day_combo.set('All')
        day_combo.pack(side='left', padx=5)

        # Test type filter
        ctk.CTkLabel(filter_frame, text="Test:", text_color=self.colors['accent']).pack(side='left', padx=(10, 0))
        self.test_filter = tk.StringVar()
        self.test_filter_combo = ctk.CTkComboBox(
            filter_frame,
            variable=self.test_filter,
            values=['All'] + list(tests_base_chemicals.keys()),
            width=180,
            command=lambda _: self.filter_records(),
            fg_color=self.colors['card_bg'],
            text_color=self.colors['text'],
            border_color=self.colors['accent'],
            button_color=self.colors['secondary'],
            button_hover_color=self.colors['button_hover'],
            dropdown_fg_color=self.colors['card_bg'],
            dropdown_text_color=self.colors['text']
        )
        self.test_filter_combo.set('All')
        self.test_filter_combo.pack(side='left', padx=5)
        
        refresh_btn = ctk.CTkButton(
            filter_frame,
            text="🔄 Refresh",
            command=self.refresh_records,
            fg_color=self.colors['secondary'],
            text_color='white',
            font=('Arial', 12)
        )
        refresh_btn.pack(side='right', padx=5)
        
        # Treeview for records (placed inside a frame so it resizes with the pane)
        columns = ('Date', 'Test', 'Tests', 'Chemical Cost', 'Equipment', 'Labor', 'Total', 'Notes')

        tree_frame = ctk.CTkFrame(container, fg_color=self.colors['card_bg'])
        tree_frame.pack(fill='both', expand=True, padx=15, pady=5)

        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=18)

        for col in columns:
            self.tree.heading(col, text=col)
            # Increase default column width and allow stretching so horizontal scrollbar isn't needed
            self.tree.column(col, width=100, anchor='center', stretch=True)

        self.tree.column('Test', width=120)
        self.tree.column('Notes', width=150)
        self.tree.column('Date', width=90)

        v_scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        # Configure only vertical scrolling and attach scrollbar within tree_frame
        self.tree.configure(yscrollcommand=v_scrollbar.set)

        self.tree.pack(side='left', fill='both', expand=True)
        v_scrollbar.pack(side='right', fill='y')
        
        # Bind double-click to show record summary
        self.tree.bind("<Double-1>", self.show_record_summary)
        
        # RIGHT-CLICK CONTEXT MENU FOR DELETE
        self.context_menu = tk.Menu(self.tree, tearoff=0)
        self.context_menu.add_command(label="Delete Record", command=self.delete_selected_record)
        
        # Bind right-click event
        self.tree.bind("<Button-3>", self.show_context_menu)  # Windows/Linux
        self.tree.bind("<Button-2>", self.show_context_menu)  # Mac
        
        # Place summary into summary_parent (lower pane if using PanedWindow)
        summary_frame = ctk.CTkFrame(summary_parent, fg_color=self.colors['card_bg'], border_width=1, border_color=self.colors['border'])
        summary_frame.pack(fill='x', padx=15, pady=5)
        # Fix height and prevent automatic shrinking so the summary text stays visible
        summary_frame.pack_propagate(False)
        summary_frame.configure(height=44)

        # Split summary into two labels so both values are always visible
        self.summary_records_label = ctk.CTkLabel(
            summary_frame,
            text="Total Records: 0",
            text_color=self.colors['primary'],
            font=('Arial', 10, 'bold'),
            anchor='w',
            justify='left'
        )
        self.summary_records_label.pack(side='left', fill='x', expand=True, padx=(8,4), pady=4)

        self.summary_cost_label = ctk.CTkLabel(
            summary_frame,
            text="Total Cost: EGP0.00",
            text_color=self.colors['primary'],
            font=('Arial', 10, 'bold'),
            anchor='e',
            justify='right'
        )
        self.summary_cost_label.pack(side='right', fill='x', expand=True, padx=(4,8), pady=4)
        
        self.refresh_records()
    
    def show_context_menu(self, event):
        # Get the item that was clicked
        item = self.tree.identify_row(event.y)
        if item:
            # Select the item
            self.tree.selection_set(item)
            # Show the context menu
            try:
                self.context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self.context_menu.grab_release()
    
    def delete_selected_record(self):
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Warning", "Please select a record to delete!")
            return
        
        # Get the record ID
        record_id = selected_items[0]
        
        # Confirm deletion
        result = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete record ID {record_id}?")
        if not result:
            return
        
        # Delete from database
        conn = sqlite3.connect('cement_lab_costs.db')
        cursor = conn.cursor()
        cursor.execute("DELETE FROM test_records WHERE id=?", (record_id,))
        conn.commit()
        conn.close()
        
        # Remove from treeview
        self.tree.delete(record_id)
        
        # Refresh summary
        self.refresh_records()
        self.status_label.configure(text=f"Record ID {record_id} deleted successfully!")
    
    def show_record_summary(self, event):
        selected_items = self.tree.selection()
        if not selected_items:
            return
        record_id = selected_items[0]
        
        # Fetch record from database
        conn = sqlite3.connect('cement_lab_costs.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test_records WHERE id=?", (record_id,))
        record = cursor.fetchone()
        conn.close()
        
        if not record:
            messagebox.showerror("Error", "Record not found.")
            return
        
        # Calculate breakdown
        test_name = record[2]
        num_tests = record[3]
        
        details = f"Record ID: {record[0]}\n"
        details += f"Date: {record[1]}\n"
        details += f"Test: {test_name}\n"
        details += f"Number of Tests: {num_tests}\n\n"
        details += "Chemical Cost Breakdown:\n"
        
        total_chem_calc = 0
        for chem in tests_base_chemicals[test_name]:
            cost_per_test = self.compute_cost_per_test(chem)
            total_for_chem = cost_per_test * num_tests
            total_chem_calc += total_for_chem
            details += f"- {chem['name']}: EGP{cost_per_test:.2f} per test x {num_tests} = EGP{total_for_chem:.2f}\n"

        details += f"\nCalculated Total Chemical Cost: EGP{total_chem_calc:.2f}\n"
        details += f"Stored Chemical Cost: EGP{record[4]:.2f}\n\n"

        equipment_total = record[5] * num_tests
        labor_total = record[6] * num_tests

        details += f"Equipment Cost: EGP{record[5]:.2f} per test x {num_tests} = EGP{equipment_total:.2f}\n"
        details += f"Labor Cost: EGP{record[6]:.2f} per test x {num_tests} = EGP{labor_total:.2f}\n\n"
        details += f"Grand Total: EGP{record[7]:.2f}\n"
        details += f"Notes: {record[8]}"
        
        messagebox.showinfo("Record Summary", details)
    
    

    def show_price_list(self):
        if getattr(self, 'user_role', 'viewer') != 'admin':
            messagebox.showerror("Access Denied", "Only admins can edit price list.")
            return
        popup = ctk.CTkToplevel(self.root)
        popup.title("Price List")
        popup.geometry("700x400")
        popup.resizable(True, True)
        popup.transient(self.root)
        popup.grab_set()

        cols = ('Test', 'Chemical', 'Unit', 'Price')
        tree = ttk.Treeview(popup, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c)
        tree.column('Test', width=180)
        tree.column('Chemical', width=260)
        tree.column('Unit', width=80, anchor='center')
        tree.column('Price', width=100, anchor='e')

        vscroll = ttk.Scrollbar(popup, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=vscroll.set)

        tree.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        vscroll.pack(side='right', fill='y', pady=10)

        # Populate
        for test, chems in tests_base_chemicals.items():
            for chem in chems:
                tree.insert('', 'end', values=(test, chem['name'], chem.get('unit',''), f"EGP{chem.get('base_price',0):.2f}"))

        # Inline edit: double-click Price cell to edit
        edit_entry = None

        def on_double_click(event):
            nonlocal edit_entry
            # identify row and column
            item_id = tree.identify_row(event.y)
            col = tree.identify_column(event.x)
            # Price is the 4th column -> '#4'
            if not item_id or col != '#4':
                return

            x, y, width, height = tree.bbox(item_id, col)
            value = tree.set(item_id, 'Price')
            # remove EGP and commas
            clean = value.replace('EGP', '').replace(',', '')

            edit_entry = tk.Entry(tree)
            edit_entry.insert(0, clean)
            edit_entry.place(x=x, y=y, width=width, height=height)
            edit_entry.focus()

            def commit(event=None):
                nonlocal edit_entry
                new_val = edit_entry.get().strip()
                try:
                    num = float(new_val)
                except ValueError:
                    messagebox.showerror('Invalid', 'Please enter a numeric price')
                    edit_entry.focus()
                    return

                # update tree display
                tree.set(item_id, 'Price', f"EGP{num:.2f}")

                # update underlying data structure (in-memory only)
                vals = tree.item(item_id, 'values')
                test_name = vals[0]
                chem_name = vals[1]
                for chem in tests_base_chemicals.get(test_name, []):
                    if chem['name'] == chem_name:
                        chem['base_price'] = num
                        break

                edit_entry.destroy()
                edit_entry = None

            def cancel(event=None):
                nonlocal edit_entry
                if edit_entry:
                    edit_entry.destroy()
                    edit_entry = None

            edit_entry.bind('<Return>', commit)
            edit_entry.bind('<FocusOut>', commit)

        tree.bind('<Double-1>', on_double_click)

        # Bottom buttons: Save, Refresh, Close
        btn_frame = ctk.CTkFrame(popup, fg_color='transparent')
        btn_frame.pack(fill='x', padx=10, pady=(0,10))

        def save_from_tree():
            # Read all rows and update tests_base_chemicals, then persist
            for iid in tree.get_children():
                vals = tree.item(iid, 'values')
                test_name, chem_name, unit, price_str = vals
                # parse price (strip EGP and commas)
                try:
                    num = float(str(price_str).replace('EGP', '').replace(',', ''))
                except Exception:
                    continue
                for chem in tests_base_chemicals.get(test_name, []):
                    if chem['name'] == chem_name:
                        chem['base_price'] = num
                        break
            try:
                self.save_prices()
                messagebox.showinfo('Saved', 'Prices saved successfully.')
            except Exception as e:
                messagebox.showerror('Error', f'Failed to save prices:\n{e}')

        def refresh_tree():
            # reload from tests_base_chemicals
            for iid in tree.get_children():
                tree.delete(iid)
            for test, chems in tests_base_chemicals.items():
                for chem in chems:
                    tree.insert('', 'end', values=(test, chem['name'], chem.get('unit',''), f"EGP{chem.get('base_price',0):.2f}"))

        def export_price_list_pdf():
            filename = filedialog.asksaveasfilename(
                defaultextension='.pdf',
                filetypes=[('PDF files', '*.pdf'), ('All files', '*.*')],
                title='Export Price List to PDF'
            )
            if not filename:
                return
            
            try:
                doc = SimpleDocTemplate(filename, pagesize=letter)
                elements = []
                styles = getSampleStyleSheet()
                
                title = Paragraph('Chemical Price List', styles['Title'])
                elements.append(title)
                elements.append(Spacer(1, 12))
                
                date_para = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
                elements.append(date_para)
                elements.append(Spacer(1, 20))
                
                table_data = [['Test', 'Chemical', 'Unit', 'Price']]
                for iid in tree.get_children():
                    vals = tree.item(iid, 'values')
                    table_data.append(list(vals))
                
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor(self.colors['secondary'])),
                    ('TEXTCOLOR', (0, 0), (-1, 0), HexColor(self.colors['card_bg'])), # White text
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), HexColor(self.colors['background'])),
                    ('GRID', (0, 0), (-1, -1), 1, HexColor(self.colors['border'])),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                elements.append(table)
                doc.build(elements)
                messagebox.showinfo('Success', f'Price list exported to {filename}')
            except Exception as e:
                messagebox.showerror('Error', f'Failed to export:\n{e}')

        save_btn = ctk.CTkButton(btn_frame, text='💾 Save', command=save_from_tree, fg_color=self.colors['success'], text_color='white')
        save_btn.pack(side='left', padx=6)

        refresh_btn = ctk.CTkButton(btn_frame, text='🔄 Refresh', command=refresh_tree, fg_color=self.colors['secondary'], text_color='white')
        refresh_btn.pack(side='left', padx=6)

        export_btn = ctk.CTkButton(btn_frame, text='📄 Export PDF', command=export_price_list_pdf, fg_color=self.colors['warning'], text_color='white')
        export_btn.pack(side='left', padx=6)

        close_btn = ctk.CTkButton(btn_frame, text='Close', command=popup.destroy, fg_color=self.colors['primary_light'], text_color='white')
        close_btn.pack(side='right', padx=6)
        
        def open_add_price_chemical_dialog():
            pop = ctk.CTkToplevel(self.root)
            pop.title("Add Chemical to Price List")
            pop.geometry("420x300")
            pop.transient(self.root)
            pop.grab_set()
            
            ctk.CTkLabel(pop, text="Assign to Test:").pack(anchor='w', padx=15, pady=(12, 4))
            test_var = tk.StringVar()
            test_combo = ctk.CTkComboBox(pop, variable=test_var, values=list(tests_base_chemicals.keys()), width=280)
            if tests_base_chemicals:
                test_combo.set(list(tests_base_chemicals.keys())[0])
            test_combo.pack(padx=15, pady=(0, 10))
            
            ctk.CTkLabel(pop, text="Chemical Name:").pack(anchor='w', padx=15)
            name_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=name_var, width=280).pack(padx=15, pady=(0, 10))
            
            ctk.CTkLabel(pop, text="Unit (e.g., L, kg, each):").pack(anchor='w', padx=15)
            unit_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=unit_var, width=160).pack(padx=15, pady=(0, 10))
            
            ctk.CTkLabel(pop, text="Base Price:").pack(anchor='w', padx=15)
            price_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=price_var, width=120).pack(padx=15, pady=(0, 10))
            
            def submit():
                test_name = test_var.get().strip()
                chem_name = name_var.get().strip()
                unit = unit_var.get().strip()
                try:
                    price = float(price_var.get().strip() or '0')
                except ValueError:
                    messagebox.showerror("Invalid Input", "Please enter numeric value for price")
                    return
                if not test_name or not chem_name:
                    messagebox.showwarning("Input Error", "Please fill in test and chemical names")
                    return
                chem = {
                    'name': chem_name,
                    'unit': unit,
                    'base_price': price
                }
                tests_base_chemicals.setdefault(test_name, []).append(chem)
                try:
                    self.save_prices()
                except Exception:
                    pass
                try:
                    conn = sqlite3.connect('inventory.db')
                    cur = conn.cursor()
                    cur.execute('''
                        INSERT OR IGNORE INTO chemical_inventory (chemical_name, unit, current_quantity)
                        VALUES (?, ?, 0)
                    ''', (chem_name, unit))
                    conn.commit()
                    conn.close()
                except Exception:
                    pass
                # reflect new row in the tree
                tree.insert('', 'end', values=(test_name, chem_name, unit, f"EGP{price:.2f}"))
                messagebox.showinfo("Success", f"Added chemical '{chem_name}' to test '{test_name}' in price list")
                pop.destroy()
            
            ctk.CTkButton(pop, text="Add Chemical", command=submit, fg_color=self.colors['success'], text_color='white').pack(pady=(10, 12))
        
        add_btn = ctk.CTkButton(btn_frame, text='➕ Add Chemical', command=open_add_price_chemical_dialog, fg_color=self.colors['success'], text_color='white')
        add_btn.pack(side='left', padx=6)

    def show_consumption_list(self, test_filter=None):
        if getattr(self, 'user_role', 'viewer') != 'admin':
            messagebox.showerror("Access Denied", "Only admins can edit consumptions.")
            return
        popup = ctk.CTkToplevel(self.root)
        popup.title("Chemical Consumptions")
        popup.geometry("800x450")
        popup.resizable(True, True)
        popup.transient(self.root)
        popup.grab_set()

        cols = ('Test', 'Chemical', 'Quantity', 'Unit', 'TestsPerUnit')
        tree = ttk.Treeview(popup, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c)
        tree.column('Test', width=180)
        tree.column('Chemical', width=300)
        tree.column('Quantity', width=100, anchor='e')
        tree.column('Unit', width=80, anchor='center')
        tree.column('TestsPerUnit', width=120, anchor='e')

        vscroll = ttk.Scrollbar(popup, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=vscroll.set)

        tree.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        vscroll.pack(side='right', fill='y', pady=10)

        # Add buttons to insert new chemical/test
        btns = ctk.CTkFrame(popup, fg_color='transparent')
        btns.pack(fill='x', padx=10, pady=(0,10))
        
        def refresh_tree():
            for item in tree.get_children():
                tree.delete(item)
            for test, chems in tests_base_chemicals.items():
                if test_filter and test != test_filter:
                    continue
                for chem in chems:
                    tree.insert('', 'end', values=(test, chem['name'], chem.get('quantity_per_unit', 1), chem.get('unit',''), chem.get('tests_per_unit',1)))
        def open_add_chemical_dialog():
            pop = ctk.CTkToplevel(self.root)
            pop.title("Add New Chemical")
            pop.geometry("420x360")
            pop.transient(self.root)
            pop.grab_set()
            ctk.CTkLabel(pop, text="Assign to Test:").pack(anchor='w', padx=15, pady=(12, 4))
            test_var = tk.StringVar()
            test_combo = ctk.CTkComboBox(pop, variable=test_var, values=list(tests_base_chemicals.keys()), width=280)
            if tests_base_chemicals:
                test_combo.set(list(tests_base_chemicals.keys())[0])
            test_combo.pack(padx=15, pady=(0, 10))
            ctk.CTkLabel(pop, text="Chemical Name:").pack(anchor='w', padx=15)
            name_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=name_var, width=280).pack(padx=15, pady=(0, 10))
            ctk.CTkLabel(pop, text="Unit (e.g., L, kg, each):").pack(anchor='w', padx=15)
            unit_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=unit_var, width=160).pack(padx=15, pady=(0, 10))
            ctk.CTkLabel(pop, text="Quantity per Unit:").pack(anchor='w', padx=15)
            qty_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=qty_var, width=120).pack(padx=15, pady=(0, 10))
            ctk.CTkLabel(pop, text="Tests per Unit:").pack(anchor='w', padx=15)
            tpu_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=tpu_var, width=120).pack(padx=15, pady=(0, 10))
            ctk.CTkLabel(pop, text="Price:").pack(anchor='w', padx=15)
            price_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=price_var, width=120).pack(padx=15, pady=(0, 10))
            def submit():
                test_name = test_var.get().strip()
                chem_name = name_var.get().strip()
                unit = unit_var.get().strip()
                try:
                    qty = float(qty_var.get().strip() or '0')
                    tpu = float(tpu_var.get().strip() or '1')
                    price = float(price_var.get().strip() or '0')
                except ValueError:
                    messagebox.showerror("Invalid Input", "Please enter numeric values for quantity, tests per unit, and price")
                    return
                if not test_name or not chem_name:
                    messagebox.showwarning("Input Error", "Please fill in test and chemical names")
                    return
                chem = {
                    'name': chem_name,
                    'unit': unit,
                    'quantity_per_unit': qty,
                    'tests_per_unit': tpu,
                    'base_price': price
                }
                tests_base_chemicals.setdefault(test_name, []).append(chem)
                try:
                    self.save_consumptions()
                    self.save_prices()
                except Exception:
                    pass
                try:
                    conn = sqlite3.connect('inventory.db')
                    cur = conn.cursor()
                    cur.execute('''
                        INSERT OR IGNORE INTO chemical_inventory (chemical_name, unit, current_quantity)
                        VALUES (?, ?, 0)
                    ''', (chem_name, unit))
                    conn.commit()
                    conn.close()
                except Exception:
                    pass
                refresh_tree()
                messagebox.showinfo("Success", f"Added chemical '{chem_name}' to test '{test_name}'")
                pop.destroy()
            ctk.CTkButton(pop, text="Add Chemical", command=submit, fg_color=self.colors['success'], text_color='white').pack(pady=(10, 12))
        
        ctk.CTkButton(btns, text='Add Chemical', command=open_add_chemical_dialog, fg_color=self.colors['success'], text_color='white').pack(side='left')
        
        # Note: open_add_test_dialog must be available in scope or method
        try:
            cmd = lambda: [open_add_test_dialog(), refresh_tree()]
        except NameError:
            cmd = None
            
        if 'open_add_test_dialog' in globals() or 'open_add_test_dialog' in locals():
             ctk.CTkButton(btns, text='Add Test', command=lambda: [open_add_test_dialog(), refresh_tree()], fg_color=self.colors['accent'], text_color='white').pack(side='left', padx=8)
        else:
             # Fallback if function is missing in this scope (it was local to create_input_form)
             pass

        # Populate (optionally filter to a single test)
        for test, chems in tests_base_chemicals.items():
            if test_filter and test != test_filter:
                continue
            for chem in chems:
                tree.insert('', 'end', values=(test, chem['name'], chem.get('quantity_per_unit', 1), chem.get('unit',''), chem.get('tests_per_unit',1)))

        edit_entry = None

        def on_double_click(event):
            nonlocal edit_entry
            item_id = tree.identify_row(event.y)
            col = tree.identify_column(event.x)
            # editable cols: Quantity '#3' and TestsPerUnit '#5'
            if not item_id or col not in ('#3', '#5'):
                return
            x, y, width, height = tree.bbox(item_id, col)
            value = tree.set(item_id, cols[int(col[1:]) - 1])

            edit_entry = tk.Entry(tree)
            edit_entry.insert(0, str(value))
            edit_entry.place(x=x, y=y, width=width, height=height)
            edit_entry.focus()

            def commit(event=None):
                nonlocal edit_entry
                new_val = edit_entry.get().strip()
                try:
                    num = float(new_val)
                except ValueError:
                    messagebox.showerror('Invalid', 'Please enter a numeric value')
                    edit_entry.focus()
                    return
                # update display and in-memory
                if col == '#3':
                    tree.set(item_id, 'Quantity', str(num))
                else:
                    tree.set(item_id, 'TestsPerUnit', str(num))

                vals = tree.item(item_id, 'values')
                test_name = vals[0]
                chem_name = vals[1]
                for chem in tests_base_chemicals.get(test_name, []):
                    if chem['name'] == chem_name:
                        if col == '#3':
                            chem['quantity_per_unit'] = num
                        else:
                            chem['tests_per_unit'] = num
                        break

                edit_entry.destroy()
                edit_entry = None

            edit_entry.bind('<Return>', commit)
            edit_entry.bind('<FocusOut>', commit)

        tree.bind('<Double-1>', on_double_click)

        # Buttons
        btn_frame = ctk.CTkFrame(popup, fg_color='transparent')
        btn_frame.pack(fill='x', padx=10, pady=(0,10))

        def save_from_tree():
            # Persist current tests_base_chemicals consumption values
            try:
                self.save_consumptions()
                # refresh preview after saving
                try:
                    self.refresh_consumption_preview()
                except Exception:
                    pass
                messagebox.showinfo('Saved', 'Consumptions saved successfully.')
            except Exception as e:
                messagebox.showerror('Error', f'Failed to save consumptions:\n{e}')

        def refresh_tree():
            for iid in tree.get_children():
                tree.delete(iid)
            for test, chems in tests_base_chemicals.items():
                for chem in chems:
                    tree.insert('', 'end', values=(test, chem['name'], chem.get('quantity_per_unit', 1), chem.get('unit',''), chem.get('tests_per_unit',1)))

        def export_consumption_list_pdf():
            filename = filedialog.asksaveasfilename(
                defaultextension='.pdf',
                filetypes=[('PDF files', '*.pdf'), ('All files', '*.*')],
                title='Export Consumption List to PDF'
            )
            if not filename:
                return
            
            try:
                doc = SimpleDocTemplate(filename, pagesize=letter)
                elements = []
                styles = getSampleStyleSheet()
                
                title = Paragraph('Chemical Consumption List', styles['Title'])
                elements.append(title)
                elements.append(Spacer(1, 12))
                
                date_para = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
                elements.append(date_para)
                elements.append(Spacer(1, 20))
                
                table_data = [['Test', 'Chemical', 'Quantity', 'Unit', 'Tests Per Unit']]
                for iid in tree.get_children():
                    vals = tree.item(iid, 'values')
                    table_data.append(list(vals))
                
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor(self.colors['secondary'])),
                    ('TEXTCOLOR', (0, 0), (-1, 0), HexColor(self.colors['card_bg'])), # White text
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), HexColor(self.colors['background'])),
                    ('GRID', (0, 0), (-1, -1), 1, HexColor(self.colors['border'])),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                ]))
                
                elements.append(table)
                doc.build(elements)
                messagebox.showinfo('Success', f'Consumption list exported to {filename}')
            except Exception as e:
                messagebox.showerror('Error', f'Failed to export:\n{e}')

        save_btn = ctk.CTkButton(btn_frame, text='💾 Save', command=save_from_tree, fg_color=self.colors['success'], text_color='white')
        save_btn.pack(side='left', padx=6)

        refresh_btn = ctk.CTkButton(btn_frame, text='🔄 Refresh', command=refresh_tree, fg_color=self.colors['secondary'], text_color='white')
        refresh_btn.pack(side='left', padx=6)

        export_btn = ctk.CTkButton(btn_frame, text='📄 Export PDF', command=export_consumption_list_pdf, fg_color=self.colors['warning'], text_color='white')
        export_btn.pack(side='left', padx=6)

        close_btn = ctk.CTkButton(btn_frame, text='Close', command=popup.destroy, fg_color=self.colors['primary_light'], text_color='white')
        close_btn.pack(side='right', padx=6)
    
    
    def add_test_record(self) -> None:
        """Add a new test record to the database with error handling."""
        try:
            # Check which test is selected
            selected_test_names = [name for name, var in self.selected_tests.items() if var.get()]
            
            if not selected_test_names:
                messagebox.showerror("Error", "Please select at least one test!")
                logger.warning("Add test record attempted with no test selected")
                return
            
            if len(selected_test_names) > 1:
                messagebox.showwarning("Warning", "Multiple tests selected. Only the first one will be recorded.")
            
            test_name = selected_test_names[0]
            num_tests = self.num_tests_var.get()
            equipment_cost = self.equipment_cost.get()
            labor_cost = self.labor_cost.get()
            notes = self.notes_text.get("1.0", tk.END).strip()
            
            # Calculate chemical cost per test
            total_chem_cost_per_test = 0.0
            for chem in tests_base_chemicals[test_name]:
                cost_per_test = self.compute_cost_per_test(chem)
                total_chem_cost_per_test += cost_per_test
            
            total_chemical_cost = total_chem_cost_per_test * num_tests
            
            # Calculate totals
            total_equipment_cost = equipment_cost * num_tests
            total_labor_cost = labor_cost * num_tests
            grand_total = total_chemical_cost + total_equipment_cost + total_labor_cost
            
            # Apply inflation if selected
            if hasattr(self, 'apply_inflation') and self.apply_inflation.get():
                try:
                    rate = float(self.inflation_rate.get() or 0.0)
                    grand_total *= (1 + (rate / 100.0))
                    notes = (notes + f"\nInflation applied: {rate:.2f}%").strip()
                except ValueError as e:
                    logger.warning(f"Invalid inflation rate: {str(e)}")
                    messagebox.showwarning("Invalid Input", "Inflation rate must be a valid number")
                    return
            
            # Insert into database with error handling
            try:
                with sqlite3.connect('cement_lab_costs.db') as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO test_records 
                        (date, test_type, num_tests, chemical_cost, equipment_cost, labor_cost, total_cost, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        datetime.now().strftime('%Y-%m-%d'),
                        test_name, num_tests, total_chemical_cost,
                        equipment_cost, labor_cost, grand_total, notes
                    ))
                    conn.commit()
            except sqlite3.Error as e:
                logger.error(f"Database error when adding test record: {str(e)}")
                messagebox.showerror("Database Error", f"Failed to save record: {str(e)}")
                return
            
            # Update inventory with consumed chemicals
            self.update_inventory_on_test_record(test_name, num_tests)
            
            logger.info(f"Test record added: {test_name}, {num_tests} tests, Total: EGP{grand_total:.2f}")
            messagebox.showinfo("Success", f"Test record added successfully!\nTotal cost: EGP{grand_total:.2f}\nChemical cost per test: EGP{total_chem_cost_per_test:.2f}")
            
            # Update status
            self.status_label.configure(text=f"Record added - Total: EGP{grand_total:.2f}")
            
            # Clear form
            self.notes_text.delete("1.0", tk.END)
            # Uncheck all test checkboxes
            for var in self.selected_tests.values():
                var.set(False)
            self.refresh_records()
        
        except ValueError as e:
            logger.error(f"Value error in add_test_record: {str(e)}")
            messagebox.showerror("Input Error", f"Invalid input: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in add_test_record: {str(e)}")
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")
    
    def refresh_records(self) -> None:
        """Refresh the records display."""
        self.tree.delete(*self.tree.get_children())
        self.filter_records()
    
    def filter_records(self, event=None) -> None:
        """Filter records based on selected date and test type criteria."""
        try:
            self.tree.delete(*self.tree.get_children())
            
            with sqlite3.connect('cement_lab_costs.db') as conn:
                cursor = conn.cursor()
                
                query = "SELECT * FROM test_records WHERE 1=1"
                params: List[str] = []
                
                # Day selection (two-digit) if any
                day_sel = self.day_filter.get() if hasattr(self, 'day_filter') else 'All'
                
                # If month filter is set (contains month and year), prefer it
                if self.month_filter.get() != 'All':
                    parts = self.month_filter.get().split()
                    if len(parts) == 2:
                        month_abbr = parts[0]
                        year = parts[1]
                        months = {'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04', 'May': '05', 'Jun': '06',
                                 'Jul': '07', 'Aug': '08', 'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'}
                        if month_abbr in months:
                            month_num = months[month_abbr]
                            if day_sel and day_sel != 'All':
                                query += " AND date = ?"
                                params.append(f"{year}-{month_num}-{day_sel}")
                            else:
                                query += " AND date LIKE ?"
                                params.append(f"{year}-{month_num}%")
                
                # If month not set but year set
                elif self.year_filter.get() != 'All':
                    yr = self.year_filter.get()
                    if day_sel and day_sel != 'All':
                        query += " AND date LIKE ?"
                        params.append(f"{yr}-%-{day_sel}")
                    else:
                        query += " AND date LIKE ?"
                        params.append(f"{yr}%")
                
                # If neither month nor year set but day selected -> match any year/month with that day
                else:
                    if day_sel and day_sel != 'All':
                        query += " AND date LIKE ?"
                        params.append(f"%-{day_sel}")
                
                # Test type condition
                if hasattr(self, 'test_filter') and self.test_filter.get() and self.test_filter.get() != 'All':
                    query += " AND test_type = ?"
                    params.append(self.test_filter.get())
                
                query += " ORDER BY date DESC"
                cursor.execute(query, params)
                records = cursor.fetchall()
            
            total_records = len(records)
            total_cost = sum(record[7] for record in records)
            
            for record in records:
                formatted_record = (
                    record[1],  # date
                    record[2],  # test_type
                    str(record[3]),  # num_tests
                    f"EGP{record[4]:.2f}",  # chemical_cost
                    f"EGP{record[5]:.2f}",  # equipment_cost
                    f"EGP{record[6]:.2f}",  # labor_cost
                    f"EGP{record[7]:.2f}",  # total_cost
                    record[8][:25] + "..." if len(record[8]) > 25 else record[8]  # notes
                )
                self.tree.insert('', 'end', iid=record[0], values=formatted_record)
            
            # Update split summary labels
            self.summary_records_label.configure(text=f"Total Records: {total_records}")
            self.summary_cost_label.configure(text=f"Total Cost: EGP{total_cost:.2f}")
            
            # Update status bar
            self.record_count_label.configure(text=f"Records: {total_records}")
            self.status_label.configure(text=f"Filtered records displayed - Total Cost: EGP{total_cost:.2f}")
            
            logger.info(f"Records filtered: {total_records} records, Total cost: EGP{total_cost:.2f}")
        
        except sqlite3.Error as e:
            logger.error(f"Database error in filter_records: {str(e)}")
            messagebox.showerror("Database Error", f"Failed to filter records: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in filter_records: {str(e)}")
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")
    
    def export_to_pdf(self):
        # Dialog to choose export range: All, Single Date, or Date Range
        dlg = ctk.CTkToplevel(self.root)
        dlg.title("Export to PDF - Select Range")
        dlg.geometry("380x200")
        dlg.transient(self.root)
        dlg.grab_set()

        mode_var = tk.StringVar(value='all')

        ctk.CTkLabel(dlg, text="Export Records", font=('Arial', 12, 'bold'), text_color=self.colors['header']).pack(pady=(8,4))
        modes_frame = ctk.CTkFrame(dlg, fg_color='transparent')
        modes_frame.pack(pady=4)

        ctk.CTkRadioButton(modes_frame, text='All records', variable=mode_var, value='all', text_color=self.colors['text']).grid(row=0, column=0, sticky='w')
        ctk.CTkRadioButton(modes_frame, text='Single date (YYYY-MM-DD)', variable=mode_var, value='single', text_color=self.colors['text']).grid(row=1, column=0, sticky='w')
        ctk.CTkRadioButton(modes_frame, text='Date range (YYYY-MM-DD)', variable=mode_var, value='range', text_color=self.colors['text']).grid(row=2, column=0, sticky='w')

        inputs_frame = ctk.CTkFrame(dlg, fg_color='transparent')
        inputs_frame.pack(pady=6, fill='x', padx=10)

        ctk.CTkLabel(inputs_frame, text='Start / Date:', text_color=self.colors['text']).grid(row=0, column=0, sticky='e')
        start_var = tk.StringVar()
        start_entry = ctk.CTkEntry(inputs_frame, textvariable=start_var, width=160, fg_color=self.colors['card_bg'], text_color=self.colors['text'])
        start_entry.grid(row=0, column=1, padx=6)

        ctk.CTkLabel(inputs_frame, text='End:', text_color=self.colors['text']).grid(row=1, column=0, sticky='e')
        end_var = tk.StringVar()
        end_entry = ctk.CTkEntry(inputs_frame, textvariable=end_var, width=160, fg_color=self.colors['card_bg'], text_color=self.colors['text'])
        end_entry.grid(row=1, column=1, padx=6)

        def gather_and_export():
            mode = mode_var.get()
            s = start_var.get().strip()
            e = end_var.get().strip()

            # Validate dates when needed
            try:
                if mode == 'single':
                    if not s:
                        messagebox.showerror('Invalid', 'Please enter a date for export (YYYY-MM-DD)')
                        return
                    datetime.strptime(s, '%Y-%m-%d')
                elif mode == 'range':
                    if not s or not e:
                        messagebox.showerror('Invalid', 'Please enter both start and end dates (YYYY-MM-DD)')
                        return
                    sd = datetime.strptime(s, '%Y-%m-%d')
                    ed = datetime.strptime(e, '%Y-%m-%d')
                    if sd > ed:
                        messagebox.showerror('Invalid', 'Start date must be <= end date')
                        return
            except ValueError:
                messagebox.showerror('Invalid', 'Dates must be in YYYY-MM-DD format')
                return

            # Query DB with filters
            conn = sqlite3.connect('cement_lab_costs.db')
            cursor = conn.cursor()
            if mode == 'all':
                cursor.execute("SELECT * FROM test_records ORDER BY date DESC")
            elif mode == 'single':
                cursor.execute("SELECT * FROM test_records WHERE date = ? ORDER BY date DESC", (s,))
            else:
                cursor.execute("SELECT * FROM test_records WHERE date BETWEEN ? AND ? ORDER BY date DESC", (s, e))
            records = cursor.fetchall()
            conn.close()

            dlg.destroy()

            if not records:
                messagebox.showinfo('Info', 'No records found for selected date(s).')
                return

            # Ask for filename and perform export
            filename = filedialog.asksaveasfilename(
                defaultextension='.pdf',
                filetypes=[('PDF files', '*.pdf'), ('All files', '*.*')],
                title='Export to PDF'
            )
            if not filename:
                return

            try:
                doc = SimpleDocTemplate(filename, pagesize=letter)
                elements = []
                styles = getSampleStyleSheet()

                title = Paragraph('Cement Lab Test Cost Report', styles['Title'])
                elements.append(title)
                elements.append(Spacer(1, 12))

                date_para = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
                elements.append(date_para)
                elements.append(Spacer(1, 20))

                table_data = [['Date', 'Test', 'Qty', 'Chemical', 'Equipment', 'Labor', 'Total', 'Notes']]
                total_cost = 0
                for record in records:
                    row = [
                        record[1],
                        record[2][:15],
                        str(record[3]),
                        f"EGP{record[4]:.2f}",
                        f"EGP{record[5]:.2f}",
                        f"EGP{record[6]:.2f}",
                        f"EGP{record[7]:.2f}",
                        record[8] if len(record) > 8 else '',
                    ]
                    table_data.append(row)
                    total_cost += record[7]

                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor(self.colors['secondary'])),
                    ('TEXTCOLOR', (0, 0), (-1, 0), HexColor(self.colors['card_bg'])),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), HexColor(self.colors['background'])),
                    ('GRID', (0, 0), (-1, -1), 1, HexColor(self.colors['border'])),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                ]))

                elements.append(table)
                elements.append(Spacer(1, 20))

                summary_text = f"Total Records: {len(records)} | Grand Total: EGP{total_cost:.2f}"
                summary_para = Paragraph(summary_text, styles['Heading2'])
                elements.append(summary_para)

                doc.build(elements)
                messagebox.showinfo('Success', f'Report exported to {filename}')

            except Exception as e:
                messagebox.showerror('Error', f'Failed to export PDF:\n{str(e)}')

        ctk.CTkButton(dlg, text='Export', command=gather_and_export, fg_color=self.colors['secondary'], text_color='white').pack(pady=10)
        ctk.CTkButton(dlg, text='Cancel', command=dlg.destroy, fg_color=self.colors['primary_light'], text_color='white').pack()
    
    def export_to_csv(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Export to CSV"
        )
        
        if not filename:
            return
        
        try:
            import csv
            conn = sqlite3.connect('cement_lab_costs.db')
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM test_records ORDER BY date DESC")
            records = cursor.fetchall()
            conn.close()
            
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['ID', 'Date', 'Test Type', 'Num Tests', 'Chemical Cost', 'Equipment Cost', 'Labor Cost', 'Total Cost', 'Notes'])
                
                for record in records:
                    writer.writerow(record)
            
            messagebox.showinfo("Success", f"Data exported to {filename}")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export CSV:\n{str(e)}")
    
    def show_inventory_view(self):
        """Display current inventory status"""
        inv_window = ctk.CTkToplevel(self.root)
        inv_window.title("Chemical Inventory")
        inv_window.geometry("700x500")
        
        header = ctk.CTkFrame(inv_window, fg_color=self.colors['primary'])
        header.pack(fill='x')
        ctk.CTkLabel(header, text="Current Chemical Inventory", font=('Arial', 14, 'bold'),
                text_color='white').pack(fill='x', padx=20, pady=15)
        
        tree_frame = ctk.CTkFrame(inv_window, fg_color='transparent')
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        columns = ('Chemical', 'Quantity', 'Unit', 'Last Updated')
        tree = ttk.Treeview(tree_frame, columns=columns, height=15, show='headings')
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=170)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        tree.config(yscroll=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        tree.pack(fill='both', expand=True)
        
        # Load inventory data
        conn = sqlite3.connect('inventory.db')
        cursor = conn.cursor()
        cursor.execute('SELECT chemical_name, current_quantity, unit, last_updated FROM chemical_inventory ORDER BY chemical_name')
        records = cursor.fetchall()
        conn.close()
        
        for record in records:
            tree.insert('', 'end', values=(record[0], f"{record[1]:.2f}", record[2], record[3][:10] if record[3] else 'N/A'))
        
        # Buttons
        btn_frame = ctk.CTkFrame(inv_window, fg_color='transparent')
        btn_frame.pack(pady=10, fill='x')
        
        def refresh_tree():
            for iid in tree.get_children():
                tree.delete(iid)
            conn2 = sqlite3.connect('inventory.db')
            cur2 = conn2.cursor()
            cur2.execute('SELECT chemical_name, current_quantity, unit, last_updated FROM chemical_inventory ORDER BY chemical_name')
            rows = cur2.fetchall()
            conn2.close()
            for r in rows:
                tree.insert('', 'end', values=(r[0], f"{r[1]:.2f}", r[2], r[3][:10] if r[3] else 'N/A'))
        
        def open_add_inventory_chemical_dialog():
            pop = ctk.CTkToplevel(self.root)
            pop.title("Add New Chemical to Inventory")
            pop.geometry("420x300")
            pop.transient(self.root)
            pop.grab_set()
            
            ctk.CTkLabel(pop, text="Chemical Name:").pack(anchor='w', padx=15, pady=(12, 4))
            name_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=name_var, width=280).pack(padx=15, pady=(0, 10))
            
            ctk.CTkLabel(pop, text="Unit (e.g., L, kg, each):").pack(anchor='w', padx=15)
            unit_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=unit_var, width=160).pack(padx=15, pady=(0, 10))
            
            ctk.CTkLabel(pop, text="Initial Quantity:").pack(anchor='w', padx=15)
            qty_var = tk.StringVar()
            ctk.CTkEntry(pop, textvariable=qty_var, width=120).pack(padx=15, pady=(0, 10))
            
            def submit():
                chem_name = name_var.get().strip()
                unit = unit_var.get().strip()
                try:
                    qty = float(qty_var.get().strip() or '0')
                except ValueError:
                    messagebox.showerror("Invalid Input", "Please enter numeric value for quantity")
                    return
                if not chem_name:
                    messagebox.showwarning("Input Error", "Please enter chemical name")
                    return
                try:
                    conn3 = sqlite3.connect('inventory.db')
                    cur3 = conn3.cursor()
                    cur3.execute('''
                        INSERT OR IGNORE INTO chemical_inventory (chemical_name, unit, current_quantity)
                        VALUES (?, ?, 0)
                    ''', (chem_name, unit))
                    # Set initial quantity explicitly
                    cur3.execute('''
                        UPDATE chemical_inventory
                        SET current_quantity = ?, last_updated = CURRENT_TIMESTAMP, unit = COALESCE(?, unit)
                        WHERE chemical_name = ?
                    ''', (qty, unit if unit else None, chem_name))
                    conn3.commit()
                    conn3.close()
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to add chemical: {e}")
                    return
                refresh_tree()
                messagebox.showinfo("Success", f"Added '{chem_name}' to inventory")
                pop.destroy()
            
            ctk.CTkButton(pop, text="Add Chemical", command=submit, fg_color=self.colors['success'], text_color='white').pack(pady=(10, 12))
        
        ctk.CTkButton(btn_frame, text="Add Chemical", command=open_add_inventory_chemical_dialog, fg_color=self.colors['success'], text_color='white').pack(side='left', padx=6)
        ctk.CTkButton(btn_frame, text="Refresh", command=refresh_tree, fg_color=self.colors['secondary'], text_color='white').pack(side='left', padx=6)
        ctk.CTkButton(btn_frame, text="Close", command=inv_window.destroy, fg_color=self.colors['primary_light'], text_color='white').pack(side='right', padx=6)
    
    def show_add_stock_dialog(self):
        """Add stock to inventory"""
        add_window = tk.Toplevel(self.root)
        add_window.title("Add Chemical Stock")
        add_window.geometry("400x300")
        
        tk.Label(add_window, text="Add Stock to Inventory", font=('Arial', 12, 'bold')).pack(pady=15)
        
        form_frame = tk.Frame(add_window)
        form_frame.pack(padx=20, pady=10)
        
        # Chemical selection
        tk.Label(form_frame, text="Chemical:").pack(anchor='w', pady=(10, 5))
        chem_var = tk.StringVar()
        
        chemicals = []
        conn = sqlite3.connect('inventory.db')
        cursor = conn.cursor()
        cursor.execute('SELECT DISTINCT chemical_name FROM chemical_inventory ORDER BY chemical_name')
        chemicals = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        chem_combo = ttk.Combobox(form_frame, textvariable=chem_var, values=chemicals, width=40)
        chem_combo.pack(pady=(0, 15))
        
        # Quantity
        tk.Label(form_frame, text="Quantity to Add:").pack(anchor='w', pady=(0, 5))
        qty_var = tk.DoubleVar()
        tk.Entry(form_frame, textvariable=qty_var).pack(pady=(0, 15))
        
        def add_stock():
            chem = chem_var.get()
            qty = qty_var.get()
            
            if not chem or qty <= 0:
                messagebox.showwarning("Input Error", "Please select chemical and enter positive quantity")
                return
            
            try:
                conn = sqlite3.connect('inventory.db')
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE chemical_inventory 
                    SET current_quantity = current_quantity + ?, last_updated = CURRENT_TIMESTAMP
                    WHERE chemical_name = ?
                ''', (qty, chem))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Success", f"Added {qty} units to {chem}")
                add_window.destroy()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add stock: {str(e)}")
        
        tk.Button(form_frame, text="Add Stock", command=add_stock, 
                 bg=self.colors['success'], fg='white').pack(pady=20)
    
    def show_inventory_history(self):
        """Display inventory consumption history"""
        hist_window = ctk.CTkToplevel(self.root)
        hist_window.title("Inventory Consumption History")
        hist_window.geometry("900x600")
        
        header = ctk.CTkFrame(hist_window, fg_color=self.colors['primary'])
        header.pack(fill='x')
        ctk.CTkLabel(header, text="Chemical Consumption History", font=('Arial', 14, 'bold'),
                text_color='white').pack(fill='x', padx=20, pady=15)
        
        tree_frame = ctk.CTkFrame(hist_window, fg_color='transparent')
        tree_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        columns = ('Chemical', 'Consumed', 'Test Type', 'Tests', 'Date')
        tree = ttk.Treeview(tree_frame, columns=columns, height=20, show='headings')
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=175)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        tree.config(yscroll=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        tree.pack(fill='both', expand=True)
        
        # Load history data
        conn = sqlite3.connect('inventory.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT chemical_name, consumed_quantity, test_type, num_tests, transaction_date 
            FROM inventory_history 
            ORDER BY transaction_date DESC
        ''')
        records = cursor.fetchall()
        conn.close()
        
        tree.tag_configure('low', foreground='red')
        low_items = []
        for record in records:
            qty = record[1]
            tags = ('low',) if qty < self.low_stock_threshold else ()
            tree.insert('', 'end', values=(
                record[0],
                f"{record[1]:.2f}",
                record[2],
                record[3],
                record[4][:10] if record[4] else 'N/A'
            ), tags=tags)
            if qty < self.low_stock_threshold:
                low_items.append((record[0], qty, record[2]))
        if low_items:
            warn_text = "Low stock detected:\n" + "\n".join([f"{name}: {qty} {unit}" for name, qty, unit in low_items])
            messagebox.showwarning("Inventory Alert", warn_text)
        
        # Buttons
        btn_frame = tk.Frame(hist_window)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Close", command=hist_window.destroy, 
                 bg=self.colors['secondary'], fg='white').pack()
    
    def show_analytics(self):
        win = ctk.CTkToplevel(self.root)
        win.title("Analytics & Charts")
        win.geometry("900x700")
        nb = ttk.Notebook(win)
        nb.pack(fill='both', expand=True)

        # Monthly cost trends
        frame1 = ctk.CTkFrame(nb)
        nb.add(frame1, text="Monthly Cost")
        fig1, ax1 = plt.subplots(figsize=(8,4))
        conn = sqlite3.connect('cement_lab_costs.db')
        cur = conn.cursor()
        cur.execute("SELECT substr(date,1,7) as ym, SUM(total_cost) FROM test_records GROUP BY ym ORDER BY ym")
        data = cur.fetchall()
        conn.close()
        months = [row[0] for row in data]
        totals = [row[1] for row in data]
        ax1.plot(months, totals, marker='o')
        ax1.set_title('Monthly Total Cost')
        ax1.set_xlabel('Month')
        ax1.set_ylabel('EGP')
        fig1.tight_layout()
        canvas1 = FigureCanvasTkAgg(fig1, master=frame1)
        canvas1.draw()
        canvas1.get_tk_widget().pack(fill='both', expand=True)

        # Most expensive tests
        frame2 = ctk.CTkFrame(nb)
        nb.add(frame2, text="Top Tests")
        fig2, ax2 = plt.subplots(figsize=(8,4))
        conn = sqlite3.connect('cement_lab_costs.db')
        cur = conn.cursor()
        cur.execute("SELECT test_type, SUM(total_cost) as s FROM test_records GROUP BY test_type ORDER BY s DESC LIMIT 10")
        data2 = cur.fetchall()
        conn.close()
        tests = [row[0] for row in data2]
        values = [row[1] for row in data2]
        ax2.bar(tests, values)
        ax2.set_title('Most Expensive Tests')
        ax2.set_xlabel('Test')
        ax2.set_ylabel('EGP')
        ax2.tick_params(axis='x', rotation=45)
        fig2.tight_layout()
        canvas2 = FigureCanvasTkAgg(fig2, master=frame2)
        canvas2.draw()
        canvas2.get_tk_widget().pack(fill='both', expand=True)

        # Chemical usage over time
        frame3 = ctk.CTkFrame(nb)
        nb.add(frame3, text="Chemical Usage")
        fig3, ax3 = plt.subplots(figsize=(8,4))
        conn = sqlite3.connect('inventory.db')
        cur = conn.cursor()
        cur.execute("SELECT substr(transaction_date,1,10) as d, SUM(consumed_quantity) FROM inventory_history GROUP BY d ORDER BY d")
        data3 = cur.fetchall()
        conn.close()
        days = [row[0] for row in data3]
        usage = [row[1] for row in data3]
        ax3.plot(days, usage, color='orange')
        ax3.set_title('Chemical Usage Over Time')
        ax3.set_xlabel('Date')
        ax3.set_ylabel('Quantity')
        fig3.tight_layout()
        canvas3 = FigureCanvasTkAgg(fig3, master=frame3)
        canvas3.draw()
        canvas3.get_tk_widget().pack(fill='both', expand=True)

        frame4 = ctk.CTkFrame(nb)
        nb.add(frame4, text="Daily Cost")
        fig4, ax4 = plt.subplots(figsize=(8,4))
        conn = sqlite3.connect('cement_lab_costs.db')
        cur = conn.cursor()
        cur.execute("SELECT date, SUM(total_cost) FROM test_records GROUP BY date ORDER BY date")
        data4 = cur.fetchall()
        conn.close()
        days = [row[0] for row in data4]
        totals_day = [row[1] for row in data4]
        ax4.plot(days, totals_day, marker='o', color='green')
        ax4.set_title('Daily Total Cost')
        ax4.set_xlabel('Date')
        ax4.set_ylabel('EGP')
        ax4.tick_params(axis='x', rotation=45)
        fig4.tight_layout()
        canvas4 = FigureCanvasTkAgg(fig4, master=frame4)
        canvas4.draw()
        canvas4.get_tk_widget().pack(fill='both', expand=True)
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    # Setup authentication database
    setup_auth_database()
    
    # Show login window
    login = LoginWindow()
    if login.show():
        # If login successful, run the app
        app = CementLabCostTracker(user_role=login.user_role, username=login.username)
        app.run()
    else:
        # If login cancelled, exit
        pass
