import mysql.connector
import os
from dotenv import load_dotenv
from datetime import datetime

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
    cursor = conn.cursor(dictionary=True)
    
    with open('showtimes_dump.txt', 'w', encoding='utf-8') as f:
        f.write(f"Current Server Time: {datetime.now()}\n\n")
        f.write("All Showtimes:\n")
        f.write("-" * 50 + "\n")
        
        cursor.execute('''
            SELECT m.title, s.start_time, sc.name as screen_name
            FROM showtimes s
            JOIN movies m ON s.movie_id = m.id
            JOIN screens sc ON s.screen_id = sc.id
            ORDER BY m.title, s.start_time
        ''')
        
        for row in cursor.fetchall():
            f.write(f"{row['title']} | {row['start_time']} | {row['screen_name']}\n")
            
    conn.close()
    print("Dumped to showtimes_dump.txt")
except Exception as e:
    print(f"Error: {e}")
