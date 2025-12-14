"""
Admin Dashboard Flask Application for Theatre Management System
"""

import sys
import os

# Add parent directory to path to import database module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, request, redirect, url_for, jsonify
import database

app = Flask(__name__)

# Initialize database
database.init_db()

@app.route('/admin')
@app.route('/')
def dashboard():
    """Dashboard homepage with statistics."""
    stats = database.get_dashboard_stats()
    recent_bookings = database.get_all_bookings()[:10]  # Latest 10 bookings
    return render_template('dashboard.html', stats=stats, recent_bookings=recent_bookings)

@app.route('/admin/movies')
def movies():
    """Movies management page."""
    movies = database.get_all_movies()
    return render_template('movies.html', movies=movies)

@app.route('/admin/movies/add', methods=['POST'])
def add_movie():
    """Add a new movie."""
    title = request.form.get('title')
    language = request.form.get('language')
    genre = request.form.get('genre')
    duration = request.form.get('duration_minutes')
    
    if title and language and genre and duration:
        database.add_movie(title, language, genre, int(duration))
    
    return redirect(url_for('movies'))

@app.route('/admin/movies/update/<int:movie_id>', methods=['POST'])
def update_movie(movie_id):
    """Update a movie."""
    title = request.form.get('title')
    language = request.form.get('language')
    genre = request.form.get('genre')
    duration = request.form.get('duration_minutes')
    
    if title and language and genre and duration:
        database.update_movie(movie_id, title, language, genre, int(duration))
    
    return redirect(url_for('movies'))

@app.route('/admin/movies/delete/<int:movie_id>', methods=['POST'])
def delete_movie(movie_id):
    """Delete a movie."""
    database.delete_movie(movie_id)
    return redirect(url_for('movies'))

@app.route('/admin/showtimes')
def showtimes():
    """Showtimes management page."""
    showtimes = database.get_all_showtimes()
    movies = database.get_all_movies()
    screens = database.get_all_screens()
    return render_template('showtimes.html', showtimes=showtimes, movies=movies, screens=screens)

@app.route('/admin/showtimes/add', methods=['POST'])
def add_showtime():
    """Add a new showtime."""
    movie_id = request.form.get('movie_id')
    screen_id = request.form.get('screen_id')
    start_time = request.form.get('start_time')
    price = request.form.get('price')
    
    if movie_id and screen_id and start_time and price:
        database.add_showtime(int(movie_id), int(screen_id), start_time, float(price))
    
    return redirect(url_for('showtimes'))

@app.route('/admin/showtimes/update/<int:showtime_id>', methods=['POST'])
def update_showtime(showtime_id):
    """Update a showtime."""
    movie_id = request.form.get('movie_id')
    screen_id = request.form.get('screen_id')
    start_time = request.form.get('start_time')
    price = request.form.get('price')
    
    if movie_id and screen_id and start_time and price:
        database.update_showtime(showtime_id, int(movie_id), int(screen_id), start_time, float(price))
    
    return redirect(url_for('showtimes'))

@app.route('/admin/showtimes/delete/<int:showtime_id>', methods=['POST'])
def delete_showtime(showtime_id):
    """Delete a showtime."""
    database.delete_showtime(showtime_id)
    return redirect(url_for('showtimes'))

@app.route('/admin/screens')
def screens():
    """Screens management page with seat layout."""
    screens = database.get_all_screens()
    
    # Get seat layout for each screen
    for screen in screens:
        screen['seats'] = database.get_screen_seats(screen['id'])
    
    return render_template('screens.html', screens=screens)

@app.route('/admin/screens/add_seat', methods=['POST'])
def add_seat():
    """Add a new seat to a screen."""
    screen_id = request.form.get('screen_id')
    row = request.form.get('row')
    number = request.form.get('number')
    section = request.form.get('section')
    
    if screen_id and row and number and section:
        result = database.add_seat(int(screen_id), row, int(number), section)
        # You could add flash messages here for user feedback
    
    return redirect(url_for('screens'))

@app.route('/admin/screens/delete_seat', methods=['POST'])
def delete_seat():
    """Delete a seat."""
    screen_id = request.form.get('screen_id')
    seat_label = request.form.get('seat_label')
    
    if screen_id and seat_label:
        seat_id = database.get_seat_by_label(int(screen_id), seat_label)
        if seat_id:
            result = database.delete_seat(seat_id)
            # Flash message could show success or error
    
    return redirect(url_for('screens'))

@app.route('/admin/screens/delete_row', methods=['POST'])
def delete_row():
    """Delete an entire row."""
    screen_id = request.form.get('screen_id')
    row = request.form.get('row')
    
    if screen_id and row:
        result = database.delete_row(int(screen_id), row)
    
    return redirect(url_for('screens'))

@app.route('/admin/screens/delete_multiple', methods=['POST'])
def delete_multiple_seats():
    """Delete multiple seats at once."""
    screen_id = request.form.get('screen_id')
    seat_labels = request.form.get('seat_labels')  # Comma-separated
    
    if screen_id and seat_labels:
        labels = [s.strip() for s in seat_labels.split(',')]
        result = database.delete_multiple_seats(int(screen_id), labels)
    
    return redirect(url_for('screens'))

@app.route('/admin/screens/rename_row', methods=['POST'])
def rename_row():
    """Rename a row."""
    screen_id = request.form.get('screen_id')
    old_row = request.form.get('old_row')
    new_row = request.form.get('new_row')
    
    if screen_id and old_row and new_row:
        result = database.rename_row(int(screen_id), old_row, new_row)
    
    return redirect(url_for('screens'))




@app.route('/admin/bookings')
def bookings():
    """Bookings management page."""
    status_filter = request.args.get('status', 'all')
    all_bookings = database.get_all_bookings()
    
    if status_filter != 'all':
        all_bookings = [b for b in all_bookings if b['status'] == status_filter]
    
    return render_template('bookings.html', bookings=all_bookings, status_filter=status_filter)

@app.route('/admin/bookings/update_status/<int:booking_id>', methods=['POST'])
def update_booking_status(booking_id):
    """Update booking status."""
    status = request.form.get('status')
    if status in ['pending', 'confirmed', 'cancelled']:
        database.update_booking_status(booking_id, status)
    return redirect(url_for('bookings'))

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🎬 Theatre Admin Dashboard")
    print("="*50)
    print("Dashboard running at: http://localhost:5001/admin")
    print("="*50 + "\n")
    app.run(host='0.0.0.0', port=5001, debug=True)
