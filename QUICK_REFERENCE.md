# Quick Reference: Using Enhanced Modules

## 🔧 Configuration Module (`config.py`)

### Access Thematic Colors
```python
from config import THEME

# Use in your application
self.root.configure(bg=THEME['primary'])
label.configure(fg_color=THEME['success'])
button.configure(fg_color=THEME['warning'])
```

### Access Constants
```python
from config import (
    DATABASE_PATH,
    INVENTORY_DB_PATH,
    MAIN_WINDOW_WIDTH,
    MAIN_WINDOW_HEIGHT,
    MIN_PASSWORD_LENGTH,
    DEFAULT_NUM_TESTS
)

# Use in your code
sqlite3.connect(DATABASE_PATH)
window.geometry(f"{MAIN_WINDOW_WIDTH}x{MAIN_WINDOW_HEIGHT}")
```

---

## ✅ Validation Module (`validators.py`)

### Validate User Input
```python
from validators import validate_price, validate_username, validate_password

# Validate price
is_valid, error_msg = validate_price(user_input)
if not is_valid:
    messagebox.showerror("Invalid Price", error_msg)
    return

# Validate username (min 3 chars, alphanumeric + _ -)
is_valid, error_msg = validate_username(username_input)
if not is_valid:
    messagebox.showerror("Invalid Username", error_msg)
    return

# Validate password (min 6 chars, needs uppercase, lowercase, digit)
is_valid, error_msg = validate_password(password_input)
if not is_valid:
    messagebox.showerror("Weak Password", error_msg)
    return
```

### All Available Validators
```python
from validators import (
    validate_price,           # Chemical prices
    validate_quantity,        # Chemical quantities
    validate_tests_per_unit,  # Tests per unit
    validate_username,        # User registration
    validate_password,        # Password strength
    validate_test_name,       # Test names
    validate_chemical_name,   # Chemical names
    validate_inflation_rate,  # Inflation percentage
    validate_num_tests,       # Number of tests
    validate_currency_value,  # Currency amounts
    validate_date_format      # Date YYYY-MM-DD
)

# All return: (is_valid: bool, error_message: str)
is_valid, error = validate_price("100.50")
if not is_valid:
    print(f"Validation failed: {error}")
```

---

## 🗄️ Database Utilities Module (`db_utils.py`)

### Safe Database Queries

#### Using Context Manager
```python
from db_utils import get_db_connection
from config import DATABASE_PATH

# Safe connection with auto-commit and close
with get_db_connection(DATABASE_PATH) as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM test_records WHERE id = ?", (1,))
    result = cursor.fetchone()
    # Connection auto-commits and closes here
```

#### Using Query Functions
```python
from db_utils import execute_query, execute_update, execute_insert
from config import DATABASE_PATH

# Safe SELECT query
records = execute_query(
    DATABASE_PATH,
    "SELECT * FROM test_records WHERE test_type = ?",
    ("X-ray Analysis",)
)

# Safe INSERT/UPDATE/DELETE
rows_affected = execute_update(
    DATABASE_PATH,
    "UPDATE test_records SET notes = ? WHERE id = ?",
    ("Updated notes", 1)
)

# Safe INSERT with lastrowid
new_id = execute_insert(
    DATABASE_PATH,
    "INSERT INTO test_records (date, test_type) VALUES (?, ?)",
    ("2026-01-21", "X-ray Analysis")
)
```

#### Batch Operations
```python
from db_utils import execute_many

# Insert multiple records at once
data = [
    ("2026-01-21", "Test1", 5),
    ("2026-01-22", "Test2", 3),
    ("2026-01-23", "Test3", 7)
]
rows_affected = execute_many(
    DATABASE_PATH,
    "INSERT INTO test_records (date, test_type, num_tests) VALUES (?, ?, ?)",
    data
)
```

#### Table Operations
```python
from db_utils import table_exists, get_table_columns, get_row_count

# Check if table exists
if table_exists(DATABASE_PATH, "test_records"):
    print("Table exists")

# Get column names
columns = get_table_columns(DATABASE_PATH, "test_records")
print(f"Columns: {columns}")

# Count rows
count = get_row_count(DATABASE_PATH, "test_records")
print(f"Total records: {count}")

# Count with WHERE clause
count = get_row_count(DATABASE_PATH, "test_records", "test_type = 'X-ray Analysis'")
```

---

## 📝 Logging

### Enable Logging in Your Code
```python
import logging

logger = logging.getLogger(__name__)

# In your methods
def add_test_record(self):
    try:
        # Your code
        logger.info(f"Test record added: {test_name}")
    except sqlite3.Error as e:
        logger.error(f"Database error: {str(e)}")
    except Exception as e:
        logger.exception(f"Unexpected error: {str(e)}")
```

### View Logs
```
# Check the log file
cost_tracker.log

# Example log content:
2026-01-21 14:32:15,123 - __main__ - INFO - Test record added: X-ray Analysis
2026-01-21 14:33:42,456 - __main__ - ERROR - Database error: disk I/O error
2026-01-21 14:34:10,789 - __main__ - WARNING - Invalid inflation rate: invalid_value
```

---

## 🔒 Type Hints

### Using Type Annotations
```python
from typing import Dict, List, Optional, Tuple, Any

# Function with type hints
def compute_cost_per_test(self, chem: Dict[str, Any]) -> float:
    """
    Args:
        chem: Chemical dictionary
        
    Returns:
        float: Cost per test
    """
    return result

def filter_records(self, event: Optional[tk.Event] = None) -> None:
    """Filter records."""
    pass

def get_records(self) -> List[Tuple[int, str, float]]:
    """Get list of record tuples."""
    return records
```

---

## 🚀 Complete Example

```python
import tkinter as tk
from tkinter import messagebox
import sqlite3
import logging
from config import DATABASE_PATH, THEME, DEFAULT_NUM_TESTS
from validators import validate_price, validate_num_tests
from db_utils import execute_query, get_db_connection, get_row_count
from typing import Dict, List, Tuple, Any, Optional

logger = logging.getLogger(__name__)

class MyApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.configure(bg=THEME['background'])
        
    def add_record(self, price: str, num_tests: str) -> None:
        """Add a record with validation."""
        try:
            # Validate inputs
            is_valid, error = validate_price(price)
            if not is_valid:
                messagebox.showerror("Invalid Price", error)
                logger.warning(f"Invalid price input: {price}")
                return
            
            is_valid, error = validate_num_tests(num_tests)
            if not is_valid:
                messagebox.showerror("Invalid Number", error)
                logger.warning(f"Invalid num_tests input: {num_tests}")
                return
            
            # Safe database operation
            with get_db_connection(DATABASE_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO test_records (price, num_tests) VALUES (?, ?)",
                    (float(price), int(num_tests))
                )
            
            logger.info(f"Record added: price={price}, tests={num_tests}")
            messagebox.showinfo("Success", "Record added!")
            
        except Exception as e:
            logger.error(f"Error adding record: {str(e)}")
            messagebox.showerror("Error", f"Failed to add record: {str(e)}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        try:
            total_records = get_row_count(DATABASE_PATH, "test_records")
            total_cost = execute_query(
                DATABASE_PATH,
                "SELECT SUM(price) FROM test_records"
            )
            
            logger.info(f"Stats retrieved: {total_records} records")
            return {
                "total_records": total_records,
                "total_cost": total_cost[0][0] if total_cost else 0
            }
        except Exception as e:
            logger.error(f"Error getting stats: {str(e)}")
            return {}
```

---

## ⚠️ Common Mistakes to Avoid

### ❌ DON'T: Use string concatenation for queries
```python
# UNSAFE - SQL Injection!
query = f"SELECT * FROM users WHERE name = '{user_input}'"
```

### ✅ DO: Use parameterized queries
```python
# SAFE
query = "SELECT * FROM users WHERE name = ?"
records = execute_query(DATABASE_PATH, query, (user_input,))
```

---

### ❌ DON'T: Bare except clauses
```python
try:
    result = operation()
except:  # Catches EVERYTHING including system errors!
    pass
```

### ✅ DO: Catch specific exceptions
```python
try:
    result = operation()
except ValueError as e:
    logger.error(f"Invalid value: {str(e)}")
    messagebox.showerror("Input Error", "Invalid input provided")
except sqlite3.Error as e:
    logger.error(f"Database error: {str(e)}")
    messagebox.showerror("Database Error", "Could not access database")
```

---

### ❌ DON'T: Manual connection management
```python
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute(query)
# If error happens here, conn.close() never runs!
conn.close()
```

### ✅ DO: Use context managers
```python
with get_db_connection(db_path) as conn:
    cursor = conn.cursor()
    cursor.execute(query)
    # Auto-closes even if error occurs
```

---

## 📚 Further Reading

- Type hints: https://docs.python.org/3/library/typing.html
- SQLite: https://docs.python.org/3/library/sqlite3.html
- Logging: https://docs.python.org/3/library/logging.html
- Context managers: https://docs.python.org/3/library/contextlib.html

