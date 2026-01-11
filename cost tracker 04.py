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

# Define tests and their base chemicals with quantities per unit
tests_base_chemicals = {
    "X-ray Analysis": [
        {"name": "GA powder", "unit": "kg", "quantity_per_unit": 1, "tests_per_unit": 1000, "base_price": 700000.00},  # 1gm per sample, 1000gm = 1kg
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
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Cement Lab Cost Tracker")
        self.root.geometry("1200x800")  # Increased size for better layout
        self.root.configure(bg='#F0F8FF')
        self.root.minsize(1000, 700)  # Minimum size
        
        # Modern color scheme with more options
        self.colors = {
            'primary': '#2C3E50',
            'secondary': '#3498DB',
            'accent': '#E74C3C',
            'success': '#27AE60',
            'warning': '#F39C12',
            'background': '#F0F8FF',
            'card_bg': '#FFFFFF',
            'header': '#1A237E',
            'button_hover': '#1976D2',
            'text': '#2C3E50',
            'border': '#BDC3C7'
        }
        
        self.create_menu()
        self.create_status_bar()
        self.setup_database()
        self.load_prices()
        self.create_widgets()
        self.apply_styles()
    
    def create_status_bar(self):
        self.status_frame = tk.Frame(self.root, bg=self.colors['primary'], height=25)
        self.status_frame.pack(fill='x', side='bottom')
        self.status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(
            self.status_frame, 
            text="Ready - Cement Lab Cost Tracker v2.0", 
            fg='white', 
            bg=self.colors['primary'],
            font=('Arial', 9)
        )
        self.status_label.pack(side='left', padx=10)
        
        self.record_count_label = tk.Label(
            self.status_frame, 
            text="Records: 0", 
            fg='white', 
            bg=self.colors['primary'],
            font=('Arial', 9)
        )
        self.record_count_label.pack(side='right', padx=10)
    
    def apply_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Button styles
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
                       fieldbackground=self.colors['card_bg'],
                       font=('Arial', 9))
        
        style.configure('Treeview.Heading',
                       background=self.colors['primary'],
                       foreground='white',
                       font=('Arial', 10, 'bold'))
        
        style.map('Treeview',
                 background=[('selected', self.colors['secondary'])],
                 foreground=[('selected', 'white')])
        
        # Combobox styles
        style.configure('TCombobox',
                       fieldbackground=self.colors['card_bg'],
                       font=('Arial', 10))
        
        # Label styles
        style.configure('TLabel', font=('Arial', 10))
    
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
        edit_menu.add_command(label="Update Chemical Prices", command=self.show_update_prices_dialog)
        edit_menu.add_command(label="Refresh Records", command=self.refresh_records, accelerator="F5")
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Filter by Month", command=self.show_filter_dialog)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-p>', lambda e: self.export_to_pdf())
        self.root.bind('<Control-c>', lambda e: self.export_to_csv())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        self.root.bind('<F5>', lambda e: self.refresh_records())
    
    def show_update_prices_dialog(self):
        # Create a dialog to select test for price update
        dialog = tk.Toplevel(self.root)
        dialog.title("Select Test for Price Update")
        dialog.geometry("300x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Select Test:", font=('Arial', 10, 'bold')).pack(pady=10)
        
        test_var = tk.StringVar()
        test_combo = ttk.Combobox(dialog, textvariable=test_var, values=list(tests_base_chemicals.keys()), state="readonly")
        test_combo.pack(pady=5)
        test_combo.set(list(tests_base_chemicals.keys())[0] if tests_base_chemicals else "")
        
        def proceed():
            if test_var.get():
                dialog.destroy()
                self.selected_test.set(test_var.get())
                self.update_chemical_prices()
            else:
                messagebox.showwarning("Warning", "Please select a test!")
        
        tk.Button(dialog, text="Update Prices", command=proceed, bg=self.colors['secondary'], fg='white').pack(pady=20)
    
    def show_filter_dialog(self):
        # Simple filter dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Filter Records")
        dialog.geometry("300x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Filter Options", font=('Arial', 12, 'bold')).pack(pady=10)
        
        # Month filter
        tk.Label(dialog, text="Month:").pack()
        month_var = tk.StringVar(value=self.month_filter.get())
        month_combo = ttk.Combobox(dialog, textvariable=month_var, 
                                  values=['All'] + [f"{month} {year}" for year in range(2024, 2027) for month in ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']], 
                                  state="readonly")
        month_combo.pack(pady=5)
        
        # Year filter
        tk.Label(dialog, text="Year:").pack()
        year_var = tk.StringVar(value=self.year_filter.get())
        year_combo = ttk.Combobox(dialog, textvariable=year_var, values=['All'] + list(map(str, range(2024, 2027))), state="readonly")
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
    
    def create_widgets(self):
        # Header
        header_frame = tk.Frame(self.root, bg=self.colors['header'], height=80)
        header_frame.pack(fill='x')
        header_frame.pack_propagate(False)
        
        header_label = tk.Label(
            header_frame,
            text="✏️ CEMENT LAB COST TRACKER",
            fg='white',
            bg=self.colors['header'],
            font=('Arial', 18, 'bold')
        )
        header_label.pack(expand=True)
        
        # Main content area
        main_frame = tk.Frame(self.root, bg=self.colors['background'])
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Left panel - Input form
        left_panel = tk.Frame(main_frame, bg=self.colors['card_bg'], relief='raised', bd=2)
        left_panel.pack(side='left', fill='y', padx=(0, 10), pady=10)
        
        # Right panel - Records view
        right_panel = tk.Frame(main_frame, bg=self.colors['card_bg'], relief='raised', bd=2)
        right_panel.pack(side='right', fill='both', expand=True, pady=10)
        
        self.create_input_form(left_panel)
        self.create_records_view(right_panel)
    
    def create_input_form(self, parent):
        # Create main container for input form
        input_container = tk.Frame(parent, bg=self.colors['card_bg'])
        input_container.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Scrollable area for main form content
        canvas = tk.Canvas(input_container, bg=self.colors['card_bg'])
        scrollbar = ttk.Scrollbar(input_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=self.colors['card_bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        canvas.pack(side="top", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Add form content to scrollable frame
        tk.Label(scrollable_frame, text="📝 NEW TEST ENTRY", 
                bg=self.colors['card_bg'], 
                fg=self.colors['primary'],
                font=('Arial', 14, 'bold')).pack(pady=15)
        
        # Test selection - NOW SHOWING ALL TESTS AS CHECKBOXES
        tk.Label(scrollable_frame, text="Select Test(s):", bg=self.colors['card_bg'], font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))
        
        # Frame for test checkboxes
        test_frame = tk.Frame(scrollable_frame, bg=self.colors['card_bg'])
        test_frame.pack(fill='x', padx=15, pady=5)
        
        self.selected_tests = {}  # Dictionary to store test selections
        for test_name in tests_base_chemicals.keys():
            var = tk.BooleanVar()
            checkbox = tk.Checkbutton(
                test_frame,
                text=test_name,
                variable=var,
                bg=self.colors['card_bg'],
                font=('Arial', 10),
                command=lambda t=test_name, v=var: self.on_test_checkbox_selected(t, v)
            )
            checkbox.pack(anchor='w', pady=2)
            self.selected_tests[test_name] = var
        
        # Update prices button
        update_btn = tk.Button(
            scrollable_frame,
            text="💰 Update Chemical Prices",
            command=self.update_chemical_prices,
            bg=self.colors['accent'],
            fg='white',
            font=('Arial', 9, 'bold'),
            relief='flat',
            height=1
        )
        update_btn.pack(pady=10, padx=15, fill='x')
        
        # Number of tests
        tk.Label(scrollable_frame, text="Number of Tests:", bg=self.colors['card_bg'], font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))
        self.num_tests_var = tk.IntVar(value=1)
        num_spinbox = tk.Spinbox(scrollable_frame, from_=1, to=1000, textvariable=self.num_tests_var, width=30, font=('Arial', 10))
        num_spinbox.pack(padx=15, pady=5)
        
        # Additional costs
        tk.Label(scrollable_frame, text="Additional Costs (per test):", bg=self.colors['card_bg'], font=('Arial', 11, 'bold')).pack(pady=(20, 5))
        
        tk.Label(scrollable_frame, text="Equipment Cost ($):", bg=self.colors['card_bg']).pack(anchor='w', padx=15)
        self.equipment_cost = tk.DoubleVar(value=0.0)
        tk.Spinbox(scrollable_frame, from_=0, to=1000, increment=0.1, textvariable=self.equipment_cost, width=30, font=('Arial', 10)).pack(padx=15, pady=2)
        
        tk.Label(scrollable_frame, text="Labor Cost ($):", bg=self.colors['card_bg']).pack(anchor='w', padx=15)
        self.labor_cost = tk.DoubleVar(value=0.0)
        tk.Spinbox(scrollable_frame, from_=0, to=1000, increment=0.1, textvariable=self.labor_cost, width=30, font=('Arial', 10)).pack(padx=15, pady=2)
        
        # Notes
        tk.Label(scrollable_frame, text="Notes:", bg=self.colors['card_bg'], font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(15, 5))
        self.notes_text = tk.Text(scrollable_frame, height=3, width=35, font=('Arial', 9))
        self.notes_text.pack(padx=15, pady=5)
        
        # Submit button
        submit_btn = tk.Button(
            scrollable_frame,
            text="✅ ADD TEST RECORD",
            command=self.add_test_record,
            bg=self.colors['success'],
            fg='white',
            font=('Arial', 11, 'bold'),
            relief='flat',
            height=2
        )
        submit_btn.pack(pady=20, padx=15, fill='x')
        
        # EXPORT SECTION - FIXED AT THE BOTTOM OF LEFT PANEL
        export_frame = tk.Frame(parent, bg=self.colors['card_bg'], relief='groove', bd=2)
        export_frame.pack(side='bottom', fill='x', padx=5, pady=5)
        
        # Title for export section
        tk.Label(export_frame, text="📊 EXPORT OPTIONS", 
                bg=self.colors['card_bg'], 
                fg=self.colors['primary'],
                font=('Arial', 12, 'bold')).pack(pady=5)
        
        # PDF Export Button - FIXED AND VISIBLE
        pdf_btn = tk.Button(
            export_frame,
            text="📄 EXPORT ALL RECORDS TO PDF",
            command=self.export_to_pdf,
            bg=self.colors['secondary'],
            fg='white',
            font=('Arial', 11, 'bold'),
            relief='flat',
            height=2,
            width=30
        )
        pdf_btn.pack(pady=10, padx=15, fill='x')
        
        # CSV Export Button
        csv_btn = tk.Button(
            export_frame,
            text="📈 EXPORT TO CSV",
            command=self.export_to_csv,
            bg='#9B59B6',
            fg='white',
            font=('Arial', 10, 'bold'),
            relief='flat',
            height=1,
            width=30
        )
        csv_btn.pack(pady=5, padx=15, fill='x')
        
        # Add a visual separator to make sure it's visible
        separator = tk.Frame(export_frame, bg=self.colors['accent'], height=2)
        separator.pack(fill='x', pady=5)
        
        # Add a small instruction label
        tk.Label(export_frame, text="Click above to export all records", 
                bg=self.colors['card_bg'], 
                fg=self.colors['primary'],
                font=('Arial', 8)).pack(pady=2)
    
    def on_test_checkbox_selected(self, test_name, var):
        if var.get():  # If checkbox is checked
            # Show detailed breakdown
            total_chem_cost = 0
            for chem in tests_base_chemicals[test_name]:
                cost_per_test = (chem['base_price'] * chem['quantity_per_unit']) / chem['tests_per_unit']
                total_chem_cost += cost_per_test
            
            details = f"Selected Test: {test_name}\n"
            details += f"Estimated Chemical Cost per test: ${total_chem_cost:.2f}\n\n"
            details += "Chemicals used:\n"
            for chem in tests_base_chemicals[test_name]:
                cost_per_test = (chem['base_price'] * chem['quantity_per_unit']) / chem['tests_per_unit']
                details += f"- {chem['name']} ({chem['quantity_per_unit']}{chem['unit']} per {chem['tests_per_unit']} tests): ${cost_per_test:.2f} per test\n"
            
            messagebox.showinfo("Chemical Information", details)
    
    def create_records_view(self, parent):
        tk.Label(parent, text="📊 TEST RECORDS", 
                bg=self.colors['card_bg'], 
                fg=self.colors['primary'],
                font=('Arial', 14, 'bold')).pack(pady=15)
        
        # Search and filter frame
        filter_frame = tk.Frame(parent, bg=self.colors['card_bg'])
        filter_frame.pack(fill='x', padx=15, pady=5)
        
        tk.Label(filter_frame, text="Month Filter:", bg=self.colors['card_bg']).pack(side='left')
        self.month_filter = tk.StringVar()
        month_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.month_filter,
            values=['All'] + [f"{month} {year}" for year in range(2024, 2027) for month in ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']],
            state="readonly",
            width=12
        )
        month_combo.set('All')
        month_combo.pack(side='left', padx=5)
        month_combo.bind('<<ComboboxSelected>>', self.filter_records)
        
        tk.Label(filter_frame, text="Year Filter:", bg=self.colors['card_bg']).pack(side='left', padx=(20, 0))
        self.year_filter = tk.StringVar()
        year_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.year_filter,
            values=['All'] + list(map(str, range(2024, 2027))),
            state="readonly",
            width=8
        )
        year_combo.set('All')
        year_combo.pack(side='left', padx=5)
        year_combo.bind('<<ComboboxSelected>>', self.filter_records)
        
        refresh_btn = tk.Button(
            filter_frame,
            text="🔄 Refresh",
            command=self.refresh_records,
            bg=self.colors['secondary'],
            fg='white',
            font=('Arial', 8),
            relief='flat'
        )
        refresh_btn.pack(side='right', padx=5)
        
        # Treeview for records
        columns = ('Date', 'Test', 'Tests', 'Chemical Cost', 'Equipment', 'Labor', 'Total', 'Notes')
        self.tree = ttk.Treeview(parent, columns=columns, show='headings', height=18)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=85, anchor='center')
        
        self.tree.column('Test', width=120)
        self.tree.column('Notes', width=150)
        self.tree.column('Date', width=90)
        
        v_scrollbar = ttk.Scrollbar(parent, orient='vertical', command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(parent, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        tree_frame = tk.Frame(parent)
        tree_frame.pack(fill='both', expand=True, padx=15, pady=5)
        
        self.tree.pack(side='left', fill='both', expand=True)
        v_scrollbar.pack(side='right', fill='y')
        h_scrollbar.pack(side='bottom', fill='x')
        
        # Bind double-click to show record summary
        self.tree.bind("<Double-1>", self.show_record_summary)
        
        # RIGHT-CLICK CONTEXT MENU FOR DELETE
        self.context_menu = tk.Menu(self.tree, tearoff=0)
        self.context_menu.add_command(label="Delete Record", command=self.delete_selected_record)
        
        # Bind right-click event
        self.tree.bind("<Button-3>", self.show_context_menu)  # Windows/Linux
        self.tree.bind("<Button-2>", self.show_context_menu)  # Mac
        
        summary_frame = tk.Frame(parent, bg=self.colors['card_bg'], relief='groove', bd=2)
        summary_frame.pack(fill='x', padx=15, pady=5)
        
        self.summary_label = tk.Label(
            summary_frame,
            text="Total Records: 0 | Total Cost: $0.00",
            bg=self.colors['card_bg'],
            fg=self.colors['primary'],
            font=('Arial', 11, 'bold')
        )
        self.summary_label.pack(pady=8)
        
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
        self.status_label.config(text=f"Record ID {record_id} deleted successfully!")
    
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
            cost_per_test = (chem['base_price'] * chem['quantity_per_unit']) / chem['tests_per_unit']
            total_for_chem = cost_per_test * num_tests
            total_chem_calc += total_for_chem
            details += f"- {chem['name']}: ${cost_per_test:.2f} per test x {num_tests} = ${total_for_chem:.2f}\n"
        
        details += f"\nCalculated Total Chemical Cost: ${total_chem_calc:.2f}\n"
        details += f"Stored Chemical Cost: ${record[4]:.2f}\n\n"
        
        equipment_total = record[5] * num_tests
        labor_total = record[6] * num_tests
        
        details += f"Equipment Cost: ${record[5]:.2f} per test x {num_tests} = ${equipment_total:.2f}\n"
        details += f"Labor Cost: ${record[6]:.2f} per test x {num_tests} = ${labor_total:.2f}\n\n"
        details += f"Grand Total: ${record[7]:.2f}\n"
        details += f"Notes: {record[8]}"
        
        messagebox.showinfo("Record Summary", details)
    
    def update_chemical_prices(self):
        # Create a dialog to select test for price update
        dialog = tk.Toplevel(self.root)
        dialog.title("Select Test for Price Update")
        dialog.geometry("300x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Select Test:", font=('Arial', 10, 'bold')).pack(pady=10)
        
        test_var = tk.StringVar()
        test_combo = ttk.Combobox(dialog, textvariable=test_var, values=list(tests_base_chemicals.keys()), state="readonly")
        test_combo.pack(pady=5)
        test_combo.set(list(tests_base_chemicals.keys())[0] if tests_base_chemicals else "")
        
        def proceed():
            if test_var.get():
                dialog.destroy()
                # Call the actual update function with the selected test
                self.selected_test = tk.StringVar(value=test_var.get())
                self._update_chemical_prices_actual(test_var.get())
            else:
                messagebox.showwarning("Warning", "Please select a test!")
        
        tk.Button(dialog, text="Update Prices", command=proceed, bg=self.colors['secondary'], fg='white').pack(pady=20)
    
    def _update_chemical_prices_actual(self, test_name):
        chemicals = tests_base_chemicals[test_name]
        
        popup = tk.Toplevel(self.root)
        popup.title(f"Update Chemical Prices - {test_name}")
        popup.geometry("600x500")
        popup.transient(self.root)
        popup.grab_set()
        
        tk.Label(popup, text=f"Update Chemical Prices for {test_name}", 
                font=('Arial', 14, 'bold'), fg=self.colors['primary']).pack(pady=15)
        
        chem_frame = tk.Frame(popup)
        chem_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        canvas_frame = tk.Canvas(chem_frame)
        scrollbar = ttk.Scrollbar(chem_frame, orient="vertical", command=canvas_frame.yview)
        scrollable_frame = tk.Frame(canvas_frame)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas_frame.configure(scrollregion=canvas_frame.bbox("all"))
        )
        
        canvas_frame.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas_frame.configure(yscrollcommand=scrollbar.set)
        
        chem_vars = []
        
        for i, chem in enumerate(chemicals):
            frame = tk.Frame(scrollable_frame, relief='groove', bd=1, bg='#F8F9FA')
            frame.pack(fill='x', pady=5, padx=5)
            
            # Left side: Chemical info
            info_frame = tk.Frame(frame, bg='#F8F9FA')
            info_frame.pack(side='left', padx=10, fill='x', expand=True)
            
            tk.Label(info_frame, text=chem['name'], width=25, anchor='w', bg='#F8F9FA', font=('Arial', 10, 'bold')).pack(anchor='w')
            tk.Label(info_frame, text=f"Per {chem['quantity_per_unit']}{chem['unit']}", anchor='w', bg='#F8F9FA', font=('Arial', 8)).pack(anchor='w')
            tk.Label(info_frame, text=f"For {chem['tests_per_unit']} tests", anchor='w', bg='#F8F9FA', font=('Arial', 8)).pack(anchor='w')
            
            # Right side: Price input
            price_frame = tk.Frame(frame, bg='#F8F9FA')
            price_frame.pack(side='right', padx=10)
            
            var = tk.DoubleVar(value=chem['base_price'])
            spinbox = tk.Spinbox(price_frame, from_=0, to=100000, increment=0.01, textvariable=var, width=12, font=('Arial', 10))
            spinbox.pack(pady=5)
            
            tk.Label(price_frame, text=f"Price per {chem['unit']}", bg='#F8F9FA', font=('Arial', 8)).pack()
            
            chem_vars.append((chem['name'], var))
        
        canvas_frame.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        def save_prices():
            for name, var in chem_vars:
                for chem in tests_base_chemicals[test_name]:
                    if chem['name'] == name:
                        chem['base_price'] = var.get()
                        break
            self.save_prices()
            popup.destroy()
            messagebox.showinfo("Success", "Chemical prices updated successfully!")
        
        save_btn = tk.Button(popup, text="💾 Save Changes", command=save_prices, 
                           bg=self.colors['success'], fg='white', font=('Arial', 10, 'bold'), height=2)
        save_btn.pack(pady=20)
    
    def add_test_record(self):
        # Check which test is selected
        selected_test_names = [name for name, var in self.selected_tests.items() if var.get()]
        
        if not selected_test_names:
            messagebox.showerror("Error", "Please select at least one test!")
            return
        
        if len(selected_test_names) > 1:
            messagebox.showwarning("Warning", "Multiple tests selected. Only the first one will be recorded.")
        
        test_name = selected_test_names[0]
        num_tests = self.num_tests_var.get()
        equipment_cost = self.equipment_cost.get()
        labor_cost = self.labor_cost.get()
        notes = self.notes_text.get("1.0", tk.END).strip()
        
        # Calculate chemical cost per test
        total_chem_cost_per_test = 0
        for chem in tests_base_chemicals[test_name]:
            cost_per_test = (chem['base_price'] * chem['quantity_per_unit']) / chem['tests_per_unit']
            total_chem_cost_per_test += cost_per_test
        
        total_chemical_cost = total_chem_cost_per_test * num_tests
        
        # Calculate totals
        total_equipment_cost = equipment_cost * num_tests
        total_labor_cost = labor_cost * num_tests
        grand_total = total_chemical_cost + total_equipment_cost + total_labor_cost
        
        # Insert into database
        conn = sqlite3.connect('cement_lab_costs.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO test_records 
            (date, test_type, num_tests, chemical_cost, equipment_cost, labor_cost, total_cost, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().strftime('%Y-%m-%d'),
            test_name, num_tests, total_chemical_cost,
            total_equipment_cost, total_labor_cost, grand_total, notes
        ))
        conn.commit()
        conn.close()
        
        messagebox.showinfo("Success", f"Test record added successfully!\nTotal cost: ${grand_total:.2f}\nChemical cost per test: ${total_chem_cost_per_test:.2f}")
        
        # Update status
        self.status_label.config(text=f"Record added - Total: ${grand_total:.2f}")
        
        # Clear form
        self.notes_text.delete("1.0", tk.END)
        # Uncheck all test checkboxes
        for var in self.selected_tests.values():
            var.set(False)
        self.refresh_records()
    
    def refresh_records(self):
        self.tree.delete(*self.tree.get_children())
        self.filter_records()
    
    def filter_records(self, event=None):
        self.tree.delete(*self.tree.get_children())
        
        conn = sqlite3.connect('cement_lab_costs.db')
        cursor = conn.cursor()
        
        query = "SELECT * FROM test_records"
        params = []
        
        conditions = []
        if self.month_filter.get() != 'All':
            parts = self.month_filter.get().split()
            if len(parts) == 2:
                month_abbr = parts[0]
                year = parts[1]
                months = {'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04', 'May': '05', 'Jun': '06',
                         'Jul': '07', 'Aug': '08', 'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'}
                if month_abbr in months:
                    month_num = months[month_abbr]
                    conditions.append(f"date LIKE '{year}-{month_num}%'")
        
        if self.year_filter.get() != 'All':
            if conditions:
                conditions.append(f"date LIKE '{self.year_filter.get()}%'")
            else:
                conditions.append(f"date LIKE '{self.year_filter.get()}%'")
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY date DESC"
        cursor.execute(query, params)
        records = cursor.fetchall()
        conn.close()
        
        total_records = len(records)
        total_cost = sum(record[7] for record in records)
        
        for record in records:
            formatted_record = (
                record[1],  # date
                record[2],  # test_type
                str(record[3]),  # num_tests
                f"${record[4]:.2f}",  # chemical_cost
                f"${record[5]:.2f}",  # equipment_cost
                f"${record[6]:.2f}",  # labor_cost
                f"${record[7]:.2f}",  # total_cost
                record[8][:25] + "..." if len(record[8]) > 25 else record[8]  # notes
            )
            self.tree.insert('', 'end', iid=record[0], values=formatted_record)
        
        self.summary_label.config(text=f"Total Records: {total_records} | Total Cost: ${total_cost:.2f}")
        
        # Update status bar
        self.record_count_label.config(text=f"Records: {total_records}")
        self.status_label.config(text=f"Filtered records displayed - Total Cost: ${total_cost:.2f}")
    
    def export_to_pdf(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Export to PDF"
        )
        
        if not filename:
            return
        
        try:
            doc = SimpleDocTemplate(filename, pagesize=letter)
            elements = []
            styles = getSampleStyleSheet()
            
            title = Paragraph("Cement Lab Test Cost Report", styles['Title'])
            elements.append(title)
            elements.append(Spacer(1, 12))
            
            date_para = Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal'])
            elements.append(date_para)
            elements.append(Spacer(1, 20))
            
            conn = sqlite3.connect('cement_lab_costs.db')
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM test_records ORDER BY date DESC")
            records = cursor.fetchall()
            conn.close()
            
            if not records:
                empty_msg = Paragraph("No records found.", styles['Normal'])
                elements.append(empty_msg)
                doc.build(elements)
                messagebox.showinfo("Info", "No records to export.")
                return
            
            table_data = [["Date", "Test", "Qty", "Chemical", "Equipment", "Labor", "Total"]]
            
            total_cost = 0
            for record in records:
                row = [
                    record[1],  # date
                    record[2][:15],  # test
                    str(record[3]),  # quantity
                    f"${record[4]:.2f}",  # chemical cost
                    f"${record[5]:.2f}",  # equipment cost
                    f"${record[6]:.2f}",  # labor cost
                    f"${record[7]:.2f}",  # total cost
                ]
                table_data.append(row)
                total_cost += record[7]
            
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor("#3498DB")),
                ('TEXTCOLOR', (0, 0), (-1, 0), HexColor("#FFFFFF")),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), HexColor("#F8F9FA")),
                ('GRID', (0, 0), (-1, -1), 1, HexColor("#DDDDDD")),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 20))
            
            summary_text = f"Total Records: {len(records)} | Grand Total: ${total_cost:.2f}"
            summary_para = Paragraph(summary_text, styles['Heading2'])
            elements.append(summary_para)
            
            doc.build(elements)
            messagebox.showinfo("Success", f"Report exported to {filename}")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export PDF:\n{str(e)}")
    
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
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = CementLabCostTracker()
    app.run()