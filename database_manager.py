"""
SQLite Database Manager for Stable Classifier
Handles all database operations for the classification system.

Usage:
    from database_manager import DatabaseManager
    
    db = DatabaseManager()
    property_id = db.add_property(address, metro_name)
    classification_id = db.add_classification(property_id, result)
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from database_schema import DATABASE_SCHEMA, Property, Classification, Tenant, APICall


class DatabaseManager:
    """Manages SQLite database operations for the stable classifier."""
    
    def __init__(self, db_path: str = "data/stable_classifier.db"):
        self.db_path = db_path
        self._ensure_data_directory()
        self._initialize_database()
    
    def _ensure_data_directory(self):
        """Ensure the data directory exists."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
    
    def _initialize_database(self):
        """Initialize database with schema."""
        with self.get_connection() as conn:
            conn.executescript(DATABASE_SCHEMA)
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """Get database connection with proper error handling."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        try:
            yield conn
        finally:
            conn.close()
    
    # Property Management
    def add_property(self, address: str, formatted_address: str = None, 
                   latitude: float = None, longitude: float = None,
                   place_id: str = None, metro_name: str = None) -> int:
        """Add a new property to the database."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT OR REPLACE INTO properties 
                (address, formatted_address, latitude, longitude, place_id, metro_name)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (address, formatted_address, latitude, longitude, place_id, metro_name))
            conn.commit()
            return cursor.lastrowid
    
    def get_property_by_address(self, address: str) -> Optional[Dict[str, Any]]:
        """Get property by address."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM properties WHERE address = ?", (address,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_property(self, property_id: int) -> Optional[Dict[str, Any]]:
        """Get property by ID."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM properties WHERE id = ?", (property_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def search_properties(self, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Search properties by address or metro name."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM properties 
                WHERE address LIKE ? OR metro_name LIKE ?
                ORDER BY updated_at DESC
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", limit))
            return [dict(row) for row in cursor.fetchall()]
    
    # Classification Management
    def add_classification(self, property_id: int, result: Dict[str, Any]) -> int:
        """Add a new classification result."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO classifications 
                (property_id, is_strip_center, confidence, anchored, reasoning, raw_data)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                property_id,
                result.get('is_strip_center', 'UNCERTAIN'),
                result.get('confidence', 0),
                result.get('anchored', 'NO'),
                json.dumps(result.get('reasoning', [])),
                json.dumps(result)
            ))
            conn.commit()
            return cursor.lastrowid
    
    def get_classification(self, classification_id: int) -> Optional[Dict[str, Any]]:
        """Get classification by ID."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT c.*, p.address, p.metro_name
                FROM classifications c
                JOIN properties p ON c.property_id = p.id
                WHERE c.id = ?
            """, (classification_id,))
            row = cursor.fetchone()
            if row:
                result = dict(row)
                result['reasoning'] = json.loads(result['reasoning'] or '[]')
                result['raw_data'] = json.loads(result['raw_data'] or '{}')
                return result
            return None
    
    def get_classifications_by_property(self, property_id: int) -> List[Dict[str, Any]]:
        """Get all classifications for a property."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM classifications 
                WHERE property_id = ?
                ORDER BY classified_at DESC
            """, (property_id,))
            results = []
            for row in cursor.fetchall():
                result = dict(row)
                result['reasoning'] = json.loads(result['reasoning'] or '[]')
                result['raw_data'] = json.loads(result['raw_data'] or '{}')
                results.append(result)
            return results
    
    def search_classifications(self, is_strip_center: str = None, 
                             min_confidence: int = None, 
                             metro_name: str = None,
                             limit: int = 100) -> List[Dict[str, Any]]:
        """Search classifications with filters."""
        query = """
            SELECT c.*, p.address, p.metro_name, p.latitude, p.longitude
            FROM classifications c
            JOIN properties p ON c.property_id = p.id
            WHERE 1=1
        """
        params = []
        
        if is_strip_center:
            query += " AND c.is_strip_center = ?"
            params.append(is_strip_center)
        
        if min_confidence is not None:
            query += " AND c.confidence >= ?"
            params.append(min_confidence)
        
        if metro_name:
            query += " AND p.metro_name LIKE ?"
            params.append(f"%{metro_name}%")
        
        query += " ORDER BY c.classified_at DESC LIMIT ?"
        params.append(limit)
        
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            results = []
            for row in cursor.fetchall():
                result = dict(row)
                result['reasoning'] = json.loads(result['reasoning'] or '[]')
                result['raw_data'] = json.loads(result['raw_data'] or '{}')
                results.append(result)
            return results
    
    # Tenant Management
    def add_tenants(self, classification_id: int, tenants: List[Dict[str, Any]]):
        """Add tenants for a classification."""
        with self.get_connection() as conn:
            for tenant_data in tenants:
                conn.execute("""
                    INSERT INTO tenants 
                    (classification_id, name, place_type, business_status, rating, 
                     user_ratings_total, is_anchor, tenant_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    classification_id,
                    tenant_data.get('name', ''),
                    tenant_data.get('types', [''])[0] if tenant_data.get('types') else None,
                    tenant_data.get('business_status'),
                    tenant_data.get('rating'),
                    tenant_data.get('user_ratings_total'),
                    tenant_data.get('is_anchor', False),
                    tenant_data.get('tenant_type', 'OTHER')
                ))
            conn.commit()
    
    def get_tenants_by_classification(self, classification_id: int) -> List[Dict[str, Any]]:
        """Get all tenants for a classification."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM tenants 
                WHERE classification_id = ?
                ORDER BY is_anchor DESC, name
            """, (classification_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    # API Call Tracking
    def add_api_call(self, api_type: str, cost: float, was_free: bool = False,
                     quota_remaining: int = None, session_id: str = None,
                     property_id: int = None, classification_id: int = None) -> int:
        """Track an API call for cost management."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO api_calls 
                (api_type, cost, was_free, quota_remaining, session_id, 
                 property_id, classification_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (api_type, cost, was_free, quota_remaining, session_id,
                  property_id, classification_id))
            conn.commit()
            return cursor.lastrowid
    
    def get_api_costs(self, session_id: str = None, start_date: str = None,
                     end_date: str = None) -> Dict[str, Any]:
        """Get API cost statistics."""
        query = "SELECT COUNT(*), SUM(cost), SUM(was_free) FROM api_calls WHERE 1=1"
        params = []
        
        if session_id:
            query += " AND session_id = ?"
            params.append(session_id)
        
        if start_date:
            query += " AND called_at >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND called_at <= ?"
            params.append(end_date)
        
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            total_calls, total_cost, free_calls = cursor.fetchone()
            
            return {
                'total_calls': total_calls or 0,
                'total_cost': total_cost or 0.0,
                'free_calls': free_calls or 0,
                'paid_calls': (total_calls or 0) - (free_calls or 0)
            }
    
    # Data Export
    def export_to_csv(self, output_path: str, table: str = "classifications"):
        """Export table to CSV file."""
        import csv
        
        with self.get_connection() as conn:
            cursor = conn.execute(f"SELECT * FROM {table}")
            rows = cursor.fetchall()
            
            if rows:
                with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.DictWriter(csvfile, rows[0].keys())
                    writer.writeheader()
                    writer.writerows([dict(row) for row in rows])
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        with self.get_connection() as conn:
            stats = {}
            
            # Property counts
            cursor = conn.execute("SELECT COUNT(*) FROM properties")
            stats['total_properties'] = cursor.fetchone()[0]
            
            # Classification counts
            cursor = conn.execute("""
                SELECT is_strip_center, COUNT(*) 
                FROM classifications 
                GROUP BY is_strip_center
            """)
            stats['classifications'] = dict(cursor.fetchall())
            
            # Cost summary
            cursor = conn.execute("""
                SELECT COUNT(*), SUM(cost), AVG(confidence) 
                FROM classifications
            """)
            total_classifications, total_cost, avg_confidence = cursor.fetchone()
            stats['total_classifications'] = total_classifications or 0
            stats['total_cost'] = total_cost or 0.0
            stats['average_confidence'] = avg_confidence or 0.0
            
            return stats


# Global database instance
_db_manager = None

def get_database() -> DatabaseManager:
    """Get global database manager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager
