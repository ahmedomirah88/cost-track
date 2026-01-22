"""
Configuration file for Cement Lab Cost Tracker
Contains all constants and configuration values
"""

# Database paths
DATABASE_PATH = 'cement_lab_costs.db'
INVENTORY_DB_PATH = 'inventory.db'
AUTH_DB_PATH = 'auth.db'

# Window dimensions
DEFAULT_LOGIN_WIDTH = 500
DEFAULT_LOGIN_HEIGHT = 350
MAIN_WINDOW_WIDTH = 1200
MAIN_WINDOW_HEIGHT = 800
MIN_WINDOW_WIDTH = 1000
MIN_WINDOW_HEIGHT = 700

# Default values
DEFAULT_NUM_TESTS = 1
DEFAULT_INFLATION_RATE = 0.0
LOW_STOCK_THRESHOLD = 10

# Default credentials (for initial setup)
DEFAULT_ADMIN_USERNAME = 'admin'
DEFAULT_ADMIN_PASSWORD = 'admin123567'  # Should be changed by user

# Treeview column widths
TREE_COLUMN_WIDTH_DEFAULT = 100
TREE_COLUMN_WIDTH_TEST = 120
TREE_COLUMN_WIDTH_NOTES = 150
TREE_COLUMN_WIDTH_DATE = 90
TREE_COLUMN_WIDTH_CHEMICAL = 260
TREE_COLUMN_WIDTH_UNIT = 80
TREE_COLUMN_WIDTH_PRICE = 100

# Combobox widths
FILTER_COMBO_WIDTH_MONTH = 120
FILTER_COMBO_WIDTH_YEAR = 80
FILTER_COMBO_WIDTH_DAY = 60
FILTER_COMBO_WIDTH_TEST = 180

# Padding and spacing
DEFAULT_PADX = 15
DEFAULT_PADY = 10
DEFAULT_PADY_SMALL = 5

# Font sizes
FONT_SIZE_HEADER = 18
FONT_SIZE_TITLE = 14
FONT_SIZE_SECTION = 12
FONT_SIZE_NORMAL = 10
FONT_SIZE_SMALL = 8

# Text truncation
TEXT_TRUNCATE_LENGTH = 25

# CSV/PDF export
CSV_EXTENSION = '.csv'
PDF_EXTENSION = '.pdf'

# Months mapping
MONTH_MAP = {
    'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
    'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
    'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
}

MONTH_ABBR_LIST = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

# Year range
YEAR_RANGE_START = 2024
YEAR_RANGE_END = 2027

# Day range
DAY_RANGE_START = 1
DAY_RANGE_END = 31

# Password requirements
MIN_USERNAME_LENGTH = 3
MIN_PASSWORD_LENGTH = 6

# Inventory thresholds
INVENTORY_LOW_THRESHOLD = 10
INVENTORY_CRITICAL_THRESHOLD = 5

# Logging
LOG_FILE = 'cost_tracker.log'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# Modern Color Palette (Tailwind-inspired)
THEME = {
    'primary': '#0F172A',           # Slate 900
    'primary_light': '#334155',     # Slate 700
    'secondary': '#6366F1',         # Indigo 500
    'secondary_hover': '#4F46E5',   # Indigo 600
    'accent': '#F43F5E',            # Rose 500
    'success': '#10B981',           # Emerald 500
    'warning': '#F59E0B',           # Amber 500
    'background': '#F8FAFC',        # Slate 50
    'card_bg': '#FFFFFF',           # White
    'header': '#1E293B',            # Slate 800
    'text': '#334155',              # Slate 700
    'text_light': '#94A3B8',        # Slate 400
    'border': '#E2E8F0',            # Slate 200
    'input_bg': '#FFFFFF',          # White
    'error': '#DC2626',             # Red 600
    'info': '#0EA5E9',              # Sky 500
}
