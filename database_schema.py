"""
Database Schema Design for Stable Classifier
SQLite database structure for storing classification results and metadata.

Tables:
- properties: Core property information and classifications
- classifications: Individual classification results
- tenants: Business/tenant information
- api_calls: Cost tracking and API usage
- users: User sessions and preferences
"""

# SQL Schema
DATABASE_SCHEMA = """
-- Properties table - core property information
CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address TEXT NOT NULL,
    formatted_address TEXT,
    latitude REAL,
    longitude REAL,
    place_id TEXT,
    metro_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(address)
);

-- Classifications table - classification results
CREATE TABLE IF NOT EXISTS classifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    property_id INTEGER NOT NULL,
    is_strip_center TEXT CHECK(is_strip_center IN ('YES', 'NO', 'UNCERTAIN')),
    confidence INTEGER CHECK(confidence >= 0 AND confidence <= 100),
    anchored TEXT CHECK(anchored IN ('YES', 'NO')),
    reasoning TEXT,
    raw_data TEXT,  -- JSON string of raw API response
    api_calls_used INTEGER DEFAULT 0,
    cost_incurred REAL DEFAULT 0.0,
    classified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (property_id) REFERENCES properties (id)
);

-- Tenants table - business/tenant information
CREATE TABLE IF NOT EXISTS tenants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    classification_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    place_type TEXT,
    business_status TEXT,
    rating REAL,
    user_ratings_total INTEGER,
    is_anchor BOOLEAN DEFAULT FALSE,
    tenant_type TEXT CHECK(tenant_type IN ('ANCHOR', 'JUNIOR_ANCHOR', 'INLINE', 'OTHER')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (classification_id) REFERENCES classifications (id)
);

-- API Calls table - cost tracking
CREATE TABLE IF NOT EXISTS api_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    api_type TEXT NOT NULL,
    endpoint TEXT,
    cost REAL NOT NULL,
    was_free BOOLEAN DEFAULT FALSE,
    quota_remaining INTEGER,
    session_id TEXT,
    property_id INTEGER,
    classification_id INTEGER,
    called_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (property_id) REFERENCES properties (id),
    FOREIGN KEY (classification_id) REFERENCES classifications (id)
);

-- Users table - user sessions and preferences
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT UNIQUE NOT NULL,
    budget_limit REAL DEFAULT 10.0,
    preferences TEXT,  -- JSON string of user preferences
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_properties_address ON properties(address);
CREATE INDEX IF NOT EXISTS idx_classifications_property_id ON classifications(property_id);
CREATE INDEX IF NOT EXISTS idx_classifications_confidence ON classifications(confidence);
CREATE INDEX IF NOT EXISTS idx_tenants_classification_id ON tenants(classification_id);
CREATE INDEX IF NOT EXISTS idx_api_calls_session_id ON api_calls(session_id);
CREATE INDEX IF NOT EXISTS idx_api_calls_called_at ON api_calls(called_at);
"""

# Data Models for Python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
import json

@dataclass
class Property:
    address: str
    formatted_address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    place_id: Optional[str] = None
    metro_name: Optional[str] = None
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

@dataclass
class Classification:
    property_id: int
    is_strip_center: str
    confidence: int
    anchored: str
    reasoning: List[str]
    raw_data: dict
    api_calls_used: int = 0
    cost_incurred: float = 0.0
    id: Optional[int] = None
    classified_at: Optional[datetime] = None

@dataclass
class Tenant:
    classification_id: int
    name: str
    place_type: Optional[str] = None
    business_status: Optional[str] = None
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    is_anchor: bool = False
    tenant_type: str = 'OTHER'
    id: Optional[int] = None
    created_at: Optional[datetime] = None

@dataclass
class APICall:
    api_type: str
    endpoint: Optional[str] = None
    cost: float = 0.0
    was_free: bool = False
    quota_remaining: Optional[int] = None
    session_id: Optional[str] = None
    property_id: Optional[int] = None
    classification_id: Optional[int] = None
    id: Optional[int] = None
    called_at: Optional[datetime] = None
