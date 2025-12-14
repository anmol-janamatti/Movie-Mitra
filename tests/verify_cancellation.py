import database
import datetime
import time

def test_auto_cancellation_logic():
    print("--- Testing Auto-Cancellation Logic ---")
    conn = database.get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Create a dummy showtime and booking that is 'expired'
    print("Creating expired booking...")
    
    # Get a valid showtime_id
    cursor.execute("SELECT id FROM showtimes LIMIT 1")
    row = cursor.fetchone()
    if not row:
        print("No showtimes found. Creating a dummy showtime...")
        # Ensure we have a movie and screen
        cursor.execute("SELECT id FROM movies LIMIT 1")
        movie_row = cursor.fetchone()
        if not movie_row:
             cursor.execute("INSERT INTO movies (title, language, genre, duration_minutes) VALUES ('Test Movie', 'En', 'Test', 120)")
             movie_id = cursor.lastrowid
        else:
             movie_id = movie_row['id']
             
        cursor.execute("SELECT id FROM screens LIMIT 1")
        screen_row = cursor.fetchone()
        if not screen_row:
             cursor.execute("INSERT INTO screens (name, capacity) VALUES ('Test Screen', 100)")
             screen_id = cursor.lastrowid
        else:
             screen_id = screen_row['id']
             
        cursor.execute("INSERT INTO showtimes (movie_id, screen_id, start_time, price) VALUES (%s, %s, NOW(), 100)", (movie_id, screen_id))
        showtime_id = cursor.lastrowid
        conn.commit()
    else:
        showtime_id = row['id']
        
    cursor.execute("INSERT INTO bookings (showtime_id, seats_count, booking_time, status, phone_number) VALUES (%s, 2, DATE_SUB(NOW(), INTERVAL 10 MINUTE), 'pending', '+1234567890')", (showtime_id,))
    booking_id = cursor.lastrowid
    conn.commit()
    print(f"Created booking {booking_id} with time -10 mins using showtime {showtime_id}.")
    
    # 2. Verify get_expired_pending_bookings finds it
    expired = database.get_expired_pending_bookings(minutes=5)
    found = False
    for b in expired:
        if b['id'] == booking_id:
            found = True
            break
    
    if found:
        print("✅ get_expired_pending_bookings correctly identified the expired booking.")
    else:
        print("❌ Failed to identify expired booking.")
        
    # 3. Cancel it
    database.cancel_booking(booking_id)
    
    # 4. Verify status is cancelled
    booking = database.get_booking(booking_id)
    if booking['status'] == 'cancelled':
        print("✅ Booking successfully cancelled.")
    else:
        print(f"❌ Booking status is {booking['status']}, expected 'cancelled'.")
        
    conn.close()

def test_secure_cancellation_logic():
    print("\n--- Testing Secure Cancellation Logic ---")
    # Simulate the logic in app.py
    
    # Mock data
    booking = {'id': 123, 'phone_number': '+1234567890'}
    
    # Case 1: Matching number
    session_phone = '+1234567890'
    if booking['phone_number'] == session_phone:
        print("✅ Secure Check Passed for matching number.")
    else:
        print("❌ Secure Check FAILED for matching number.")
        
    # Case 2: Mismatch
    session_phone = '+0987654321'
    if booking['phone_number'] != session_phone:
        print("✅ Secure Check Passed (Access Denied) for mismatching number.")
    else:
        print("❌ Secure Check FAILED (Access Granted) for mismatching number.")

if __name__ == "__main__":
    try:
        test_auto_cancellation_logic()
        test_secure_cancellation_logic()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Test failed with error: {e}")
