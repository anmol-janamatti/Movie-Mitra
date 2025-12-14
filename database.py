"""
Database Switcher
Delegates to either database_sqlite.py or database_mysql.py based on configuration.
"""
import os
from dotenv import load_dotenv

load_dotenv()

USE_MYSQL = os.getenv('USE_MYSQL', 'false').lower() == 'true'

if USE_MYSQL:
    print("Using MySQL Database")
    from database_mysql import *
else:
    print("Using SQLite Database")
    from database_sqlite import *
