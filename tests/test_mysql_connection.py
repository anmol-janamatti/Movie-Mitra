# Test MySQL connection
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

print("Testing MySQL Connection...")
print(f"Host: {os.getenv('MYSQL_HOST')}")
print(f"Port: {os.getenv('MYSQL_PORT')}")
print(f"User: {os.getenv('MYSQL_USER')}")
print(f"Database: {os.getenv('MYSQL_DATABASE')}")
print(f"Password set: {'Yes' if os.getenv('MYSQL_PASSWORD') else 'No'}\n")

try:
    # First try connecting without specifying database
    conn = mysql.connector.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        port=int(os.getenv('MYSQL_PORT', 3306)),
        user=os.getenv('MYSQL_USER', 'root'),
        password=os.getenv('MYSQL_PASSWORD', '')
    )
    print("✓ Connected to MySQL server successfully!")
    
    cursor = conn.cursor()
    cursor.execute("SHOW DATABASES")
    databases = [db[0] for db in cursor.fetchall()]
    print(f"\nDatabases found: {databases}")
    
    db_name = os.getenv('MYSQL_DATABASE', 'theatre_db')
    if db_name not in databases:
        print(f"\n! Database '{db_name}' does not exist. Creating it...")
        cursor.execute(f"CREATE DATABASE {db_name}")
        print(f"✓ Database '{db_name}' created successfully!")
    else:
        print(f"\n✓ Database '{db_name}' already exists")
    
    cursor.close()
    conn.close()
    print("\n✓ Connection test successful!")
    
except Exception as e:
    print(f"\n✗ Connection failed: {e}")
