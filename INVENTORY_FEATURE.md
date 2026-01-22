# Chemical Inventory Tracking Feature

## Overview
The Cost Tracker now automatically tracks chemical consumption and maintains an inventory database. When you record a test, the application automatically updates the inventory to reflect consumed chemicals.

## New Features

### 1. Automatic Inventory Tracking
- When a test record is added, the system calculates the chemicals consumed based on:
  - Test type
  - Number of tests performed
  - Chemical consumption rates per test
- Automatically updates the inventory database

### 2. Inventory Menu (New)
Added a new "Inventory" menu with three options:

#### View Inventory
- Shows current stock levels of all chemicals
- Displays: Chemical Name, Quantity, Unit, Last Updated
- Real-time updates

#### Add Stock
- Manually add chemical stock to inventory
- Select chemical from dropdown
- Enter quantity to add
- Updates inventory and timestamp

#### View History
- Shows all consumption transactions
- Displays: Chemical, Consumed Amount, Test Type, Number of Tests, Date
- Helps track consumption patterns

## Database Structure

### inventory.db
Two new tables created:

**chemical_inventory**
- chemical_name (TEXT, UNIQUE) - Name of the chemical
- current_quantity (REAL) - Current stock quantity
- unit (TEXT) - Unit of measurement (L, kg, grams, etc.)
- last_updated (TIMESTAMP) - Last update time

**inventory_history**
- chemical_name (TEXT) - Chemical name
- consumed_quantity (REAL) - Amount consumed
- test_type (TEXT) - Type of test performed
- num_tests (INTEGER) - Number of tests
- transaction_date (TIMESTAMP) - When consumption occurred

## How It Works

### Recording a Test
1. Select test type and number of tests
2. Click "Add Test Record"
3. System automatically:
   - Calculates chemical consumption per test
   - Multiplies by number of tests
   - Updates inventory (subtracts consumed amount)
   - Records transaction in history

### Example
If you record 5 tests of "Chloride Content":
- Each test consumes specific amounts of chemicals (defined in tests_base_chemicals)
- System multiplies consumption rate × 5
- Each chemical's inventory is reduced accordingly
- Transaction is logged with date/time

## Consumption Rates
Consumption rates are already defined for each chemical in each test type:
- `quantity_per_unit` - Amount consumed per unit
- `tests_per_unit` - How many tests one unit supports

## Integration with Existing System
- Works seamlessly with cost tracking
- Uses same test definitions
- No changes needed to test recording workflow
- Additional tracking happens automatically

## Future Enhancements
- Low stock alerts
- Stock reorder suggestions
- Batch inventory updates
- Monthly consumption reports
