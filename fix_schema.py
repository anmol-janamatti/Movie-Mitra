import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', 3306)),
    'database': os.getenv('MYSQL_DATABASE', 'theatre_db'),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', ''),
}

try:
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor()
    
    print("Dropping tables to ensure clean schema...")
    cursor.execute("SET FOREIGN_KEY_CHECKS=0")
    
    tables = ['seat_bookings', 'seats', 'bookings', 'showtimes', 'screens', 'movies']
    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
        print(f"Dropped {table}")
        
    cursor.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.close()
    print("\nTables dropped. Please restart the admin dashboard to recreate them.")
    
except Exception as e:
    print(f"Error: {e}")
