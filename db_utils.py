"""
Database utilities for Cement Lab Cost Tracker
Provides safe database operations with proper error handling and context management
"""

import sqlite3
import logging
from contextlib import contextmanager
from typing import List, Tuple, Optional, Any, Generator
from config import DATABASE_PATH, INVENTORY_DB_PATH, AUTH_DB_PATH

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Custom exception for database operations"""
    pass


@contextmanager
def get_db_connection(db_path: str) -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager for database connections with automatic closing.
    
    Args:
        db_path: Path to the database file
        
    Yields:
        sqlite3.Connection object
        
    Raises:
        DatabaseError: If connection fails
    """
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row  # Access columns by name
        yield conn
        conn.commit()
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
        logger.error(f"Database error with {db_path}: {str(e)}")
        raise DatabaseError(f"Database operation failed: {str(e)}") from e
    finally:
        if conn:
            conn.close()


def execute_query(db_path: str, query: str, params: Tuple = ()) -> List[Tuple]:
    """
    Execute a SELECT query and return results.
    
    Args:
        db_path: Path to the database file
        query: SQL query string
        params: Query parameters for safe parameterized queries
        
    Returns:
        List of result tuples
        
    Raises:
        DatabaseError: If query execution fails
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Query execution error: {str(e)}")
        raise DatabaseError(f"Query execution failed: {str(e)}") from e


def execute_update(db_path: str, query: str, params: Tuple = ()) -> int:
    """
    Execute an INSERT/UPDATE/DELETE query.
    
    Args:
        db_path: Path to the database file
        query: SQL query string
        params: Query parameters for safe parameterized queries
        
    Returns:
        Number of rows affected
        
    Raises:
        DatabaseError: If query execution fails
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.rowcount
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Update execution error: {str(e)}")
        raise DatabaseError(f"Update execution failed: {str(e)}") from e


def execute_insert(db_path: str, query: str, params: Tuple = ()) -> int:
    """
    Execute an INSERT query and return the last row ID.
    
    Args:
        db_path: Path to the database file
        query: SQL query string
        params: Query parameters for safe parameterized queries
        
    Returns:
        Last inserted row ID
        
    Raises:
        DatabaseError: If query execution fails
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.lastrowid
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Insert execution error: {str(e)}")
        raise DatabaseError(f"Insert execution failed: {str(e)}") from e


def execute_many(db_path: str, query: str, params_list: List[Tuple]) -> int:
    """
    Execute multiple INSERT/UPDATE/DELETE queries in batch.
    
    Args:
        db_path: Path to the database file
        query: SQL query string
        params_list: List of parameter tuples
        
    Returns:
        Number of rows affected
        
    Raises:
        DatabaseError: If query execution fails
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.executemany(query, params_list)
            return cursor.rowcount
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Batch execution error: {str(e)}")
        raise DatabaseError(f"Batch execution failed: {str(e)}") from e


def table_exists(db_path: str, table_name: str) -> bool:
    """
    Check if a table exists in the database.
    
    Args:
        db_path: Path to the database file
        table_name: Name of the table
        
    Returns:
        True if table exists, False otherwise
    """
    try:
        query = "SELECT name FROM sqlite_master WHERE type='table' AND name=?"
        result = execute_query(db_path, query, (table_name,))
        return len(result) > 0
    except DatabaseError:
        logger.warning(f"Could not check if table {table_name} exists")
        return False


def get_table_columns(db_path: str, table_name: str) -> List[str]:
    """
    Get list of column names from a table.
    
    Args:
        db_path: Path to the database file
        table_name: Name of the table
        
    Returns:
        List of column names
        
    Raises:
        DatabaseError: If query fails
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name})")
            results = cursor.fetchall()
            return [row[1] for row in results]  # Column name is at index 1
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Error getting table columns: {str(e)}")
        raise DatabaseError(f"Failed to get table columns: {str(e)}") from e


def add_column_if_not_exists(db_path: str, table_name: str, column_name: str, 
                             column_type: str = "TEXT") -> bool:
    """
    Add a column to a table if it doesn't already exist.
    
    Args:
        db_path: Path to the database file
        table_name: Name of the table
        column_name: Name of the column to add
        column_type: SQL type of the column
        
    Returns:
        True if column was added, False if it already existed
        
    Raises:
        DatabaseError: If operation fails
    """
    try:
        columns = get_table_columns(db_path, table_name)
        if column_name in columns:
            return False
        
        query = f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
        execute_update(db_path, query)
        logger.info(f"Added column {column_name} to table {table_name}")
        return True
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Error adding column: {str(e)}")
        raise DatabaseError(f"Failed to add column: {str(e)}") from e


def clear_table(db_path: str, table_name: str) -> int:
    """
    Delete all records from a table.
    
    Args:
        db_path: Path to the database file
        table_name: Name of the table
        
    Returns:
        Number of rows deleted
        
    Raises:
        DatabaseError: If operation fails
    """
    try:
        query = f"DELETE FROM {table_name}"
        return execute_update(db_path, query)
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Error clearing table: {str(e)}")
        raise DatabaseError(f"Failed to clear table: {str(e)}") from e


def get_row_count(db_path: str, table_name: str, where_clause: str = "") -> int:
    """
    Get the number of rows in a table.
    
    Args:
        db_path: Path to the database file
        table_name: Name of the table
        where_clause: Optional WHERE clause
        
    Returns:
        Number of rows
        
    Raises:
        DatabaseError: If query fails
    """
    try:
        query = f"SELECT COUNT(*) FROM {table_name}"
        if where_clause:
            query += f" WHERE {where_clause}"
        result = execute_query(db_path, query)
        return result[0][0] if result else 0
    except DatabaseError:
        raise
    except Exception as e:
        logger.error(f"Error counting rows: {str(e)}")
        raise DatabaseError(f"Failed to count rows: {str(e)}") from e
