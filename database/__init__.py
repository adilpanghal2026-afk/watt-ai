"""SQLite storage for the WATT-AI Day 1 prototype."""

from .db import Database, initialize_database

__all__ = ["Database", "initialize_database"]
