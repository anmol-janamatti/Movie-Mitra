import database
import datetime

def test_movie_filtering():
    print("--- Testing Movie Date Filtering ---")
    conn = database.get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Setup Test Data
    print("Setting up test data...")
    # Create a unique movie
    movie_title = f"Test Movie {datetime.datetime.now().timestamp()}"
    cursor.execute("INSERT INTO movies (title, language, genre, duration_minutes) VALUES (%s, 'En', 'Test', 120)", (movie_title,))
    movie_id = cursor.lastrowid
    
    # Get a screen
    cursor.execute("SELECT id FROM screens LIMIT 1")
    screen_row = cursor.fetchone()
    if not screen_row:
         cursor.execute("INSERT INTO screens (name, capacity) VALUES ('Test Screen', 100)")
         screen_id = cursor.lastrowid
    else:
         screen_id = screen_row['id']
         
    # Create showtime for TOMORROW
    tomorrow = datetime.date.today() + datetime.timedelta(days=1)
    tomorrow_str = tomorrow.strftime('%Y-%m-%d')
    start_time = f"{tomorrow_str} 10:00:00"
    
    cursor.execute("INSERT INTO showtimes (movie_id, screen_id, start_time, price) VALUES (%s, %s, %s, 100)", (movie_id, screen_id, start_time))
    showtime_id = cursor.lastrowid
    conn.commit()
    print(f"Created '{movie_title}' with showtime on {tomorrow_str}")
    
    # 2. Test Matching Date
    print(f"\nQuerying for date: {tomorrow_str}")
    movies = database.get_movies_list(date=tomorrow_str)
    if movie_title in movies:
        print("✅ Success: Movie found for correct date.")
    else:
        print(f"❌ Failure: Movie NOT found. Got: {movies}")
        
    # 3. Test Non-Matching Date
    day_after = datetime.date.today() + datetime.timedelta(days=2)
    day_after_str = day_after.strftime('%Y-%m-%d')
    print(f"\nQuerying for date: {day_after_str}")
    movies = database.get_movies_list(date=day_after_str)
    if movie_title not in movies:
        print("✅ Success: Movie correctly excluded for incorrect date.")
    else:
        print(f"❌ Failure: Movie found when it shouldn't be. Got: {movies}")
        
    # 4. Cleanup
    print("\nCleaning up...")
    cursor.execute("DELETE FROM showtimes WHERE id = %s", (showtime_id,))
    cursor.execute("DELETE FROM movies WHERE id = %s", (movie_id,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    try:
        test_movie_filtering()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Test failed: {e}")
