"""
MySQL database adapter for theatre management system
Provides MySQL-specific implementations of all database operations
"""
import mysql.connector
from mysql.connector import Error
import os
import datetime
from dotenv import load_dotenv

load_dotenv()

# MySQL Configuration
MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', 3306)),
    'database': os.getenv('MYSQL_DATABASE', 'theatre_db'),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', ''),
}

def get_connection():
    """Create and return a MySQL connection."""
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        raise

def init_db():
    """Initialize MySQL database with tables and sample data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Create Tables
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            language VARCHAR(100) NOT NULL,
            genre VARCHAR(100),
            duration_minutes INT
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS screens (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            capacity INT
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS showtimes (
            id INT AUTO_INCREMENT PRIMARY KEY,
            movie_id INT,
            screen_id INT,
            start_time DATETIME,
            price DECIMAL(10,2),
            FOREIGN KEY(movie_id) REFERENCES movies(id) ON DELETE CASCADE,
            FOREIGN KEY(screen_id) REFERENCES screens(id) ON DELETE CASCADE
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            call_sid VARCHAR(255),
            showtime_id INT,
            seats_count INT,
            booking_time DATETIME,
            status VARCHAR(50) DEFAULT 'pending',
            phone_number VARCHAR(50),
            FOREIGN KEY(showtime_id) REFERENCES showtimes(id) ON DELETE CASCADE
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS seats (
            id INT AUTO_INCREMENT PRIMARY KEY,
            screen_id INT,
            `row` VARCHAR(1),
            number INT,
            section VARCHAR(50),
            FOREIGN KEY(screen_id) REFERENCES screens(id) ON DELETE CASCADE
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS seat_bookings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            booking_id INT,
            seat_id INT,
            FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
            FOREIGN KEY(seat_id) REFERENCES seats(id) ON DELETE CASCADE
        )
        ''')
        
        # Check if data exists, if not, populate sample data
        cursor.execute('SELECT count(*) FROM movies')
        if cursor.fetchone()[0] == 0:
            print("Populating sample data...")
            
            # Movies
            movies = [
                ("Kantara", "Kannada", "Action/Thriller", 150),
                ("KGF Chapter 2", "Kannada", "Action", 168),
                ("Jawan", "Hindi", "Action/Thriller", 165),
                ("Avengers: Endgame", "English", "Sci-Fi", 181),
                ("Spider-Man: No Way Home", "English", "Action", 148)
            ]
            cursor.executemany('INSERT INTO movies (title, language, genre, duration_minutes) VALUES (%s, %s, %s, %s)', movies)
            
            # Screens
            screens = [
                ("Screen 1", 200),
                ("Screen 2", 150)
            ]
            cursor.executemany('INSERT INTO screens (name, capacity) VALUES (%s, %s)', screens)
            
            # Initialize Seats
            print("Initializing seats...")
            cursor.execute('SELECT id, capacity FROM screens')
            screen_rows = cursor.fetchall()
            
            for screen_id, capacity in screen_rows:
                seats_data = []
                # Front: Rows A-D (10 seats each)
                for row in ['A', 'B', 'C', 'D']:
                    for num in range(1, 11):
                        seats_data.append((screen_id, row, num, 'front'))
                
                # Middle: Rows E-H (12 seats each)
                for row in ['E', 'F', 'G', 'H']:
                    for num in range(1, 13):
                        seats_data.append((screen_id, row, num, 'middle'))
                        
                # Back: Rows I-L (15 seats each)
                for row in ['I', 'J', 'K', 'L']:
                    for num in range(1, 16):
                        seats_data.append((screen_id, row, num, 'back'))
                
                cursor.executemany('INSERT INTO seats (screen_id, `row`, number, section) VALUES (%s, %s, %s, %s)', seats_data)
    
            # Showtimes (for today and tomorrow)
            now = datetime.datetime.now()
            today_str = now.strftime('%Y-%m-%d')
            tomorrow_str = (now + datetime.timedelta(days=1)).strftime('%Y-%m-%d')
            
            # Fetch IDs
            cursor.execute('SELECT id, title FROM movies')
            movie_map = {title: mid for mid, title in cursor.fetchall()}
            
            cursor.execute('SELECT id, name FROM screens')
            screen_map = {name: sid for sid, name in cursor.fetchall()}
            
            showtimes = [
                (movie_map["Kantara"], screen_map["Screen 1"], f"{today_str} 10:00:00", 200.0),
                (movie_map["Jawan"], screen_map["Screen 2"], f"{today_str} 11:00:00", 250.0),
                (movie_map["Avengers: Endgame"], screen_map["Screen 1"], f"{today_str} 14:00:00", 300.0),
                (movie_map["KGF Chapter 2"], screen_map["Screen 2"], f"{today_str} 15:00:00", 200.0),
                (movie_map["Spider-Man: No Way Home"], screen_map["Screen 1"], f"{today_str} 18:00:00", 280.0),
                (movie_map["Kantara"], screen_map["Screen 2"], f"{today_str} 19:00:00", 200.0),
                 # Tomorrow
                (movie_map["Kantara"], screen_map["Screen 1"], f"{tomorrow_str} 10:00:00", 200.0),
            ]
            
            cursor.executemany('INSERT INTO showtimes (movie_id, screen_id, start_time, price) VALUES (%s, %s, %s, %s)', showtimes)
            
        conn.commit()
        print("✅ MySQL database initialized successfully")
        
    except Error as e:
        print(f"Error initializing MySQL database: {e}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

def get_movies_list(date=None):
    """Get list of available movies, optionally filtered by date."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    if date:
        query = '''
            SELECT DISTINCT m.title 
            FROM movies m
            JOIN showtimes s ON m.id = s.movie_id
            WHERE DATE(s.start_time) = %s AND s.start_time >= NOW()
        '''
        cursor.execute(query, (date,))
    else:
        cursor.execute('SELECT DISTINCT title FROM movies')
        
    movies = [row['title'] for row in cursor.fetchall()]
    conn.close()
    return movies

def get_showtimes_for_movie(movie_name, date=None):
    """Get showtimes for a specific movie, optionally filtered by date (YYYY-MM-DD)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Normalize the search term by removing hyphens, spaces, and converting to lowercase
    # This allows "Spider-Man" to match "Spiderman", "spider man" to match "Spiderman", etc.
    query = '''
    SELECT s.id, s.start_time, sc.name as screen_name, s.price, m.language, m.title
    FROM showtimes s
    JOIN movies m ON s.movie_id = m.id
    JOIN screens sc ON s.screen_id = sc.id
    WHERE REPLACE(REPLACE(LOWER(m.title), '-', ''), ' ', '') LIKE REPLACE(REPLACE(LOWER(%s), '-', ''), ' ', '')
    AND s.start_time >= NOW()
    '''
    params = [f'%{movie_name}%']
    
    if date:
        query += ' AND DATE(s.start_time) = %s'
        params.append(date)
        
    query += ' ORDER BY s.start_time'
    
    cursor.execute(query, tuple(params))
    results = cursor.fetchall()
    conn.close()
    return results

def get_available_seats(showtime_id, section=None):
    """Get available seats for a showtime, optionally filtered by section."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get screen_id for the showtime
    cursor.execute('SELECT screen_id FROM showtimes WHERE id = %s', (showtime_id,))
    row = cursor.fetchone()
    if not row:
        return []
    screen_id = row['screen_id']
    
    # Get all seats for the screen
    query = 'SELECT id, `row`, number, section FROM seats WHERE screen_id = %s'
    params = [screen_id]
    
    if section:
        query += ' AND section = %s'
        params.append(section.lower())
        
    query += ' ORDER BY `row`, number'
    
    cursor.execute(query, params)
    all_seats = cursor.fetchall()
    
    # Get booked seat IDs
    cursor.execute('''
        SELECT sb.seat_id 
        FROM seat_bookings sb
        JOIN bookings b ON sb.booking_id = b.id
        WHERE b.showtime_id = %s AND b.status != 'cancelled'
    ''', (showtime_id,))
    booked_seat_ids = {row['seat_id'] for row in cursor.fetchall()}
    
    # Filter available seats
    available_seats = []
    for seat in all_seats:
        if seat['id'] not in booked_seat_ids:
            available_seats.append(f"{seat['row']}{seat['number']}")
            
    conn.close()
    return available_seats

def book_seats(call_sid, showtime_id, seat_labels, phone_number=None):
    """
    Book specific seats (e.g., ['A1', 'A2']).
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Start transaction
        conn.start_transaction()
        
        # Handle string input for seat_labels (e.g., "A1, A2" or "A1")
        if isinstance(seat_labels, str):
            seat_labels = [s.strip() for s in seat_labels.split(',')]
        
        # Get screen_id
        cursor.execute('SELECT screen_id FROM showtimes WHERE id = %s', (showtime_id,))
        row = cursor.fetchone()
        if not row:
            conn.rollback()
            return {"status": "error", "message": "Showtime not found"}
        screen_id = row[0]
        
        # Resolve seat labels to IDs and check availability
        seat_ids = []
        for label in seat_labels:
            row_char = label[0].upper()
            number = int(label[1:])
            
            cursor.execute('''
                SELECT id FROM seats 
                WHERE screen_id = %s AND `row` = %s AND number = %s
            ''', (screen_id, row_char, number))
            seat_row = cursor.fetchone()
            
            if not seat_row:
                conn.rollback()
                return {"status": "error", "message": f"Seat {label} does not exist"}
            
            seat_id = seat_row[0]
            
            # Check if booked
            cursor.execute('''
                SELECT 1 FROM seat_bookings sb
                JOIN bookings b ON sb.booking_id = b.id
                WHERE sb.seat_id = %s AND b.showtime_id = %s AND b.status != 'cancelled'
            ''', (seat_id, showtime_id))
            
            if cursor.fetchone():
                conn.rollback()
                return {"status": "error", "message": f"Seat {label} is already booked"}
            
            seat_ids.append(seat_id)
            
        # Create booking
        cursor.execute('''
        INSERT INTO bookings (call_sid, showtime_id, seats_count, booking_time, status, phone_number)
        VALUES (%s, %s, %s, NOW(), 'pending', %s)
        ''', (call_sid, showtime_id, len(seat_ids), phone_number))
        
        booking_id = cursor.lastrowid
        
        # Link seats
        for seat_id in seat_ids:
            cursor.execute('INSERT INTO seat_bookings (booking_id, seat_id) VALUES (%s, %s)', (booking_id, seat_id))
            
        conn.commit()
        return {"status": "success", "booking_id": booking_id, "message": f"Booked seats: {', '.join(seat_labels)}"}
        
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()

def get_booking(booking_id):
    """Get booking details including specific seats."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = '''
    SELECT b.id, b.status, b.seats_count, m.title, s.start_time, s.price, b.call_sid, b.phone_number
    FROM bookings b
    JOIN showtimes s ON b.showtime_id = s.id
    JOIN movies m ON s.movie_id = m.id
    WHERE b.id = %s
    '''
    cursor.execute(query, (booking_id,))
    booking = cursor.fetchone()
    
    if not booking:
        conn.close()
        return None
        
    # Get seats
    cursor.execute('''
        SELECT CONCAT(s.row, s.number) as seat_label
        FROM seat_bookings sb
        JOIN seats s ON sb.seat_id = s.id
        WHERE sb.booking_id = %s
    ''', (booking_id,))
    seats = [row['seat_label'] for row in cursor.fetchall()]
    booking['seats'] = seats
    
    conn.close()
    return booking

def get_booking_confirmation_details(showtime_id, seat_labels):
    """Get booking confirmation details (movie, language, price, seats) before booking."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Handle string input for seat_labels
        if isinstance(seat_labels, str):
            seat_labels = [s.strip() for s in seat_labels.split(',')]
        
        # Get showtime details
        query = '''
        SELECT m.title, m.language, s.price, s.start_time
        FROM showtimes s
        JOIN movies m ON s.movie_id = m.id
        WHERE s.id = %s
        '''
        cursor.execute(query, (showtime_id,))
        showtime = cursor.fetchone()
        
        if not showtime:
            conn.close()
            return {"status": "error", "message": "Showtime not found"}
        
        # Calculate total
        num_seats = len(seat_labels)
        total_price = float(showtime['price']) * num_seats
        
        confirmation = {
            "status": "success",
            "movie_name": showtime['title'],
            "language": showtime['language'],
            "price_per_seat": float(showtime['price']),
            "seats": seat_labels,
            "num_seats": num_seats,
            "total_price": total_price,
            "showtime": showtime['start_time']
        }
        
        conn.close()
        return confirmation
        
    except Exception as e:
        conn.close()
        return {"status": "error", "message": str(e)}


def update_booking_status(booking_id, status):
    """Update the status of a booking."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE bookings SET status = %s WHERE id = %s', (status, booking_id))
    conn.commit()
    conn.close()
    return True

def cancel_booking(booking_id):
    """Cancel a booking."""
    update_booking_status(booking_id, 'cancelled')
    return True

# ============ ADMIN FUNCTIONS ============

def get_all_movies():
    """Get all movies with details."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM movies ORDER BY title')
    movies = cursor.fetchall()
    conn.close()
    return movies

def add_movie(title, language, genre, duration_minutes):
    """Add a new movie."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO movies (title, language, genre, duration_minutes)
        VALUES (%s, %s, %s, %s)
    ''', (title, language, genre, duration_minutes))
    conn.commit()
    movie_id = cursor.lastrowid
    conn.close()
    return movie_id

def update_movie(movie_id, title, language, genre, duration_minutes):
    """Update a movie."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE movies 
        SET title = %s, language = %s, genre = %s, duration_minutes = %s
        WHERE id = %s
    ''', (title, language, genre, duration_minutes, movie_id))
    conn.commit()
    conn.close()
    return True

def delete_movie(movie_id):
    """Delete a movie."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM movies WHERE id = %s', (movie_id,))
    conn.commit()
    conn.close()
    return True

def get_all_showtimes():
    """Get all showtimes with movie and screen details."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT s.*, m.title as movie_title, sc.name as screen_name
        FROM showtimes s
        JOIN movies m ON s.movie_id = m.id
        JOIN screens sc ON s.screen_id = sc.id
        ORDER BY s.start_time DESC
    ''')
    showtimes = cursor.fetchall()
    conn.close()
    return showtimes

def add_showtime(movie_id, screen_id, start_time, price):
    """Add a new showtime."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO showtimes (movie_id, screen_id, start_time, price)
        VALUES (%s, %s, %s, %s)
    ''', (movie_id, screen_id, start_time, price))
    conn.commit()
    showtime_id = cursor.lastrowid
    conn.close()
    return showtime_id

def update_showtime(showtime_id, movie_id, screen_id, start_time, price):
    """Update a showtime."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE showtimes 
        SET movie_id = %s, screen_id = %s, start_time = %s, price = %s
        WHERE id = %s
    ''', (movie_id, screen_id, start_time, price, showtime_id))
    conn.commit()
    conn.close()
    return True

def delete_showtime(showtime_id):
    """Delete a showtime."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM showtimes WHERE id = %s', (showtime_id,))
    conn.commit()
    conn.close()
    return True

def get_all_screens():
    """Get all screens."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM screens')
    screens = cursor.fetchall()
    conn.close()
    return screens

def get_expired_pending_bookings(minutes=5):
    """Get pending bookings older than specified minutes."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute('''
        SELECT b.id, b.phone_number, m.title, s.start_time
        FROM bookings b
        JOIN showtimes s ON b.showtime_id = s.id
        JOIN movies m ON s.movie_id = m.id
        WHERE b.status = 'pending' 
        AND b.booking_time < DATE_SUB(NOW(), INTERVAL %s MINUTE)
    ''', (minutes,))
    
    expired_bookings = cursor.fetchall()
    conn.close()
    return expired_bookings

def get_all_bookings():
    """Get all bookings with details."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT b.*, m.title, s.start_time, s.price
        FROM bookings b
        JOIN showtimes s ON b.showtime_id = s.id
        JOIN movies m ON s.movie_id = m.id
        ORDER BY b.booking_time DESC
    ''')
    bookings = cursor.fetchall()
    
    # Get seats for each booking
    for booking in bookings:
        cursor.execute('''
            SELECT CONCAT(s.row, s.number) as seat_label
            FROM seat_bookings sb
            JOIN seats s ON sb.seat_id = s.id
            WHERE sb.booking_id = %s
        ''', (booking['id'],))
        seats = [row['seat_label'] for row in cursor.fetchall()]
        booking['seats'] = ', '.join(seats)
    
    conn.close()
    return bookings

def get_dashboard_stats():
    """Get dashboard statistics."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    
    stats = {}
    
    # Total movies
    cursor.execute('SELECT COUNT(*) as count FROM movies')
    stats['total_movies'] = cursor.fetchone()['count']
    
    # Total screens
    cursor.execute('SELECT COUNT(*) as count FROM screens')
    stats['total_screens'] = cursor.fetchone()['count']
    
    # Total bookings
    cursor.execute('SELECT COUNT(*) as count FROM bookings')
    stats['total_bookings'] = cursor.fetchone()['count']
    
    # Pending bookings
    cursor.execute('SELECT COUNT(*) as count FROM bookings WHERE status = "pending"')
    stats['pending_bookings'] = cursor.fetchone()['count']
    
    # Confirmed bookings
    cursor.execute('SELECT COUNT(*) as count FROM bookings WHERE status = "confirmed"')
    stats['confirmed_bookings'] = cursor.fetchone()['count']
    
    # Total revenue (confirmed only)
    cursor.execute('''
        SELECT SUM(s.price * b.seats_count) as revenue
        FROM bookings b
        JOIN showtimes s ON b.showtime_id = s.id
        WHERE b.status = "confirmed"
    ''')
    revenue = cursor.fetchone()['revenue']
    stats['total_revenue'] = float(revenue) if revenue else 0
    
    conn.close()
    return stats

def get_screen_seats(screen_id):
    """Get seat layout for a specific screen."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT `row`, number, section 
        FROM seats 
        WHERE screen_id = %s
        ORDER BY 
            CASE section 
                WHEN 'front' THEN 1 
                WHEN 'middle' THEN 2 
                WHEN 'back' THEN 3 
            END,
            `row`, number
    ''', (screen_id,))
    seats = cursor.fetchall()
    conn.close()
    
    # Organize seats by section and row
    layout = {'front': {}, 'middle': {}, 'back': {}}
    for seat in seats:
        section = seat['section']
        row = seat['row']
        if row not in layout[section]:
            layout[section][row] = []
        layout[section][row].append(seat['number'])
    
    return layout

def add_seat(screen_id, row, number, section):
    """Add a new seat to a screen."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if seat already exists
    cursor.execute('''
        SELECT id FROM seats 
        WHERE screen_id = %s AND `row` = %s AND number = %s
    ''', (screen_id, row.upper(), number))
    
    if cursor.fetchone():
        conn.close()
        return {"status": "error", "message": f"Seat {row}{number} already exists"}
    
    cursor.execute('''
        INSERT INTO seats (screen_id, `row`, number, section)
        VALUES (%s, %s, %s, %s)
    ''', (screen_id, row.upper(), number, section.lower()))
    
    seat_id = cursor.lastrowid
    
    # Update screen capacity
    cursor.execute('UPDATE screens SET capacity = capacity + 1 WHERE id = %s', (screen_id,))
    
    conn.commit()
    conn.close()
    return {"status": "success", "seat_id": seat_id}

def delete_seat(seat_id):
    """Delete a seat if it has no active bookings."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get screen_id before deleting
    cursor.execute('SELECT screen_id FROM seats WHERE id = %s', (seat_id,))
    result = cursor.fetchone()
    if not result:
        conn.close()
        return {"status": "error", "message": "Seat not found"}
    screen_id = result[0]
    
    # Check if seat has any active bookings
    cursor.execute('''
        SELECT COUNT(*) as count FROM seat_bookings sb
        JOIN bookings b ON sb.booking_id = b.id
        WHERE sb.seat_id = %s AND b.status != 'cancelled'
    ''', (seat_id,))
    
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        return {"status": "error", "message": f"Cannot delete seat with {count} active booking(s)"}
    
    cursor.execute('DELETE FROM seats WHERE id = %s', (seat_id,))
    
    # Update screen capacity
    cursor.execute('UPDATE screens SET capacity = capacity - 1 WHERE id = %s', (screen_id,))
    
    conn.commit()
    conn.close()
    return {"status": "success"}

def get_seat_by_label(screen_id, seat_label):
    """Get seat ID by label (e.g., 'A1')."""
    conn = get_connection()
    cursor = conn.cursor()
    
    row = seat_label[0].upper()
    number = int(seat_label[1:])
    
    cursor.execute('''
        SELECT id FROM seats 
        WHERE screen_id = %s AND `row` = %s AND number = %s
    ''', (screen_id, row, number))
    
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

def delete_row(screen_id, row):
    """Delete all seats in a row if none have active bookings."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get all seat IDs in this row
    cursor.execute('''
        SELECT id FROM seats 
        WHERE screen_id = %s AND `row` = %s
    ''', (screen_id, row.upper()))
    
    seat_ids = [r[0] for r in cursor.fetchall()]
    
    if not seat_ids:
        conn.close()
        return {"status": "error", "message": f"No seats found in row {row}"}
    
    # Check if any seats have active bookings
    placeholders = ','.join(['%s'] * len(seat_ids))
    cursor.execute(f'''
        SELECT COUNT(*) as count FROM seat_bookings sb
        JOIN bookings b ON sb.booking_id = b.id
        WHERE sb.seat_id IN ({placeholders}) AND b.status != 'cancelled'
    ''', tuple(seat_ids))
    
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        return {"status": "error", "message": f"Cannot delete row with {count} active booking(s)"}
    
    # Delete all seats in the row
    cursor.execute(f'DELETE FROM seats WHERE id IN ({placeholders})', tuple(seat_ids))
    
    # Update screen capacity
    cursor.execute('UPDATE screens SET capacity = capacity - %s WHERE id = %s', (len(seat_ids), screen_id))
    
    conn.commit()
    conn.close()
    return {"status": "success", "deleted": len(seat_ids)}

def delete_multiple_seats(screen_id, seat_labels):
    """Delete multiple seats at once."""
    conn = get_connection()
    cursor = conn.cursor()
    
    seat_ids = []
    errors = []
    
    for label in seat_labels:
        row = label[0].upper()
        number = int(label[1:])
        
        cursor.execute('''
            SELECT id FROM seats 
            WHERE screen_id = %s AND `row` = %s AND number = %s
        ''', (screen_id, row, number))
        
        result = cursor.fetchone()
        if result:
            seat_id = result[0]
            
            # Check if seat has active bookings
            cursor.execute('''
                SELECT COUNT(*) as count FROM seat_bookings sb
                JOIN bookings b ON sb.booking_id = b.id
                WHERE sb.seat_id = %s AND b.status != 'cancelled'
            ''', (seat_id,))
            
            if cursor.fetchone()[0] > 0:
                errors.append(f"{label} (booked)")
            else:
                seat_ids.append(seat_id)
    
    if seat_ids:
        placeholders = ','.join(['%s'] * len(seat_ids))
        cursor.execute(f'DELETE FROM seats WHERE id IN ({placeholders})', tuple(seat_ids))
        
        # Update screen capacity
        cursor.execute('UPDATE screens SET capacity = capacity - %s WHERE id = %s', (len(seat_ids), screen_id))
        
        conn.commit()
    
    conn.close()
    
    if errors:
        return {"status": "partial", "deleted": len(seat_ids), "errors": errors}
    else:
        return {"status": "success", "deleted": len(seat_ids)}

def rename_row(screen_id, old_row, new_row):
    """Rename a row (change row letter)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if new row already exists
    cursor.execute('''
        SELECT COUNT(*) FROM seats 
        WHERE screen_id = %s AND `row` = %s
    ''', (screen_id, new_row.upper()))
    
    if cursor.fetchone()[0] > 0:
        conn.close()
        return {"status": "error", "message": f"Row {new_row.upper()} already exists"}
    
    # Update all seats in the old row
    cursor.execute('''
        UPDATE seats 
        SET `row` = %s 
        WHERE screen_id = %s AND `row` = %s
    ''', (new_row.upper(), screen_id, old_row.upper()))
    
    updated = cursor.rowcount
    conn.commit()
    conn.close()
    
    if updated > 0:
        return {"status": "success", "updated": updated}
    else:
        return {"status": "error", "message": f"Row {old_row.upper()} not found"}

if __name__ == "__main__":
    init_db()
    print("\nTesting Tools:")
    print(get_movies_list())
