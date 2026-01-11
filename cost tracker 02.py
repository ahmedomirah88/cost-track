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

class CementLabCostTracker:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Cement Lab Cost Tracker")
        self.root.geometry("1000x750")
        self.root.configure(bg='#F0F8FF')
        
        # Modern color scheme
        self.colors = {
            'primary': '#2C3E50',
            'secondary': '#3498DB',
            'accent': '#E74C3C',
            'success': '#27AE60',
            'background': '#F0F8FF',
            'card_bg': '#FFFFFF',
            'header': '#1A237E',
            'button_hover': '#1976D2'
        }
        
        # Define tests and their chemicals
        self.tests_chemicals = {
            "X-ray Analysis": [
                {"name": "Sample preparation solution", "current_price": 15.00},
                {"name": "Calibration standard", "current_price": 25.00},
                {"name": "X-ray target material", "current_price": 8.00}
            ],
            "Insoluble Residue (IR)": [
                {"name": "Hydrochloric acid (HCl)", "current_price": 5.00},
                {"name": "Sulfuric acid (H2SO4)", "current_price": 7.00},
                {"name": "Filter paper", "current_price": 2.00},
                {"name": "Distilled water", "current_price": 1.00}
            ],
            "Cl by Methrom": [
                {"name": "Methanol", "current_price": 12.00},
                {"name": "Titration solution", "current_price": 18.00},
                {"name": "Indicator solution", "current_price": 8.00}
            ],
            "Free SiO2": [
                {"name": "HF acid", "current_price": 20.00},
                {"name": "NaOH solution", "current_price": 6.00},
                {"name": "Buffer solution", "current_price": 10.00}
            ],
            "Free Lime": [
                {"name": "Glycerol-ethanol solution", "current_price": 15.00},
                {"name": "Phenolphthalein indicator", "current_price": 5.00},
                {"name": "Standard acid", "current_price": 8.00}
            ],
            "CK Content": [
                {"name": "EDTA solution", "current_price": 22.00},
                {"name": "Ammonia buffer", "current_price": 8.00},
                {"name": "Indicator Eriochrome Black T", "current_price": 12.00}
            ]
        }
        
        self.setup_database()
        self.load_prices()
        self.create_widgets()
        self.apply_styles()
    
    def apply_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Custom.TButton', 
                       background=self.colors['secondary'],
                       foreground='white',
                       font=('Arial', 10, 'bold'))
        
        style.map('Custom.TButton',
                 background=[('active', self.colors['button_hover'])],
                 foreground=[('active', 'white')])
    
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
                    if test in self.tests_chemicals:
                        for chem in self.tests_chemicals[test]:
                            for saved_chem in chemicals:
                                if chem['name'] == saved_chem['name']:
                                    chem['current_price'] = saved_chem['price']
        except FileNotFoundError:
            self.save_prices()
    
    def save_prices(self):
        prices_to_save = {}
        for test, chemicals in self.tests_chemicals.items():
            prices_to_save[test] = [
                {"name": chem["name"], "price": chem["current_price"]}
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
        canvas = tk.Canvas(parent, bg=self.colors['card_bg'])
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=self.colors['card_bg'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        tk.Label(scrollable_frame, text="📝 NEW TEST ENTRY", 
                bg=self.colors['card_bg'], 
                fg=self.colors['primary'],
                font=('Arial', 14, 'bold')).pack(pady=15)
        
        # Test selection
        tk.Label(scrollable_frame, text="Select Test:", bg=self.colors['card_bg'], font=('Arial', 10, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))
        self.selected_test = tk.StringVar()
        test_combo = ttk.Combobox(
            scrollable_frame,
            textvariable=self.selected_test,
            values=list(self.tests_chemicals.keys()),
            state="readonly",
            width=28,
            font=('Arial', 10)
        )
        test_combo.pack(padx=15, pady=5)
        test_combo.bind('<<ComboboxSelected>>', self.on_test_selected)
        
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
        
        # EXPORT SECTION - THIS IS THE FIX
        # Create a dedicated frame for export buttons with clear visual separation
        export_frame = tk.Frame(scrollable_frame, bg=self.colors['card_bg'], relief='groove', bd=2)
        export_frame.pack(pady=15, padx=15, fill='x')
        
        # Title for export section
        tk.Label(export_frame, text="📊 EXPORT OPTIONS", 
                bg=self.colors['card_bg'], 
                fg=self.colors['primary'],
                font=('Arial', 12, 'bold')).pack(pady=5)
        
        # PDF Export Button - MADE MORE VISIBLE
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
    
    def on_test_selected(self, event=None):
        if self.selected_test.get():
            test_name = self.selected_test.get()
            if test_name in self.tests_chemicals:
                total_chem_cost = sum(chem['current_price'] for chem in self.tests_chemicals[test_name])
                messagebox.showinfo(
                    "Chemical Information",
                    f"Selected Test: {test_name}\n"
                    f"Estimated Chemical Cost per test: ${total_chem_cost:.2f}\n\n"
                    f"Click 'Update Chemical Prices' to adjust individual chemical costs."
                )
    
    def update_chemical_prices(self):
        if not self.selected_test.get():
            messagebox.showwarning("Warning", "Please select a test first!")
            return
        
        test_name = self.selected_test.get()
        chemicals = self.tests_chemicals[test_name]
        
        popup = tk.Toplevel(self.root)
        popup.title(f"Update Chemical Prices - {test_name}")
        popup.geometry("500x500")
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
            
            tk.Label(frame, text=chem['name'], width=30, anchor='w', bg='#F8F9FA', font=('Arial', 10)).pack(side='left', padx=10)
            var = tk.DoubleVar(value=chem['current_price'])
            spinbox = tk.Spinbox(frame, from_=0, to=1000, increment=0.01, textvariable=var, width=10, font=('Arial', 10))
            spinbox.pack(side='right', padx=10)
            chem_vars.append((chem['name'], var))
        
        canvas_frame.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        def save_prices():
            for name, var in chem_vars:
                for chem in self.tests_chemicals[test_name]:
                    if chem['name'] == name:
                        chem['current_price'] = var.get()
                        break
            self.save_prices()
            popup.destroy()
            messagebox.showinfo("Success", "Chemical prices updated successfully!")
        
        save_btn = tk.Button(popup, text="💾 Save Changes", command=save_prices, 
                           bg=self.colors['success'], fg='white', font=('Arial', 10, 'bold'), height=2)
        save_btn.pack(pady=20)
    
    def add_test_record(self):
        if not self.selected_test.get():
            messagebox.showerror("Error", "Please select a test!")
            return
        
        test_name = self.selected_test.get()
        num_tests = self.num_tests_var.get()
        equipment_cost = self.equipment_cost.get()
        labor_cost = self.labor_cost.get()
        notes = self.notes_text.get("1.0", tk.END).strip()
        
        total_chem_cost = sum(chem['current_price'] for chem in self.tests_chemicals[test_name])
        total_chemical_cost = total_chem_cost * num_tests
        
        total_equipment_cost = equipment_cost * num_tests
        total_labor_cost = labor_cost * num_tests
        grand_total = total_chemical_cost + total_equipment_cost + total_labor_cost
        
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
        
        messagebox.showinfo("Success", f"Test record added successfully!\nTotal cost: ${grand_total:.2f}")
        
        self.notes_text.delete("1.0", tk.END)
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
            self.tree.insert('', 'end', values=formatted_record)
        
        self.summary_label.config(text=f"Total Records: {total_records} | Total Cost: ${total_cost:.2f}")
    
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