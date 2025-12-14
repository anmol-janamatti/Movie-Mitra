"""
Test script to verify that movie name matching works with variations.
Tests: "Spider-Man", "Spiderman", "spider man", etc.
"""

import database

# Test cases
test_cases = [
    "Spider-Man",
    "Spiderman", 
    "spider-man",
    "spiderman",
    "SPIDER-MAN",
    "Spider Man",
    "Batman",
    "Star Wars"
]

print("Testing movie name matching with variations:\n")
print("=" * 60)

for movie_name in test_cases:
    print(f"\nSearching for: '{movie_name}'")
    results = database.get_showtimes_for_movie(movie_name)
    
    if results:
        print(f"  ✅ Found {len(results)} showtime(s)")
        for showtime in results:
            print(f"     - {showtime.get('title', 'N/A')} at {showtime['start_time']}")
    else:
        print(f"  ❌ No showtimes found")

print("\n" + "=" * 60)
print("\nTest complete!")
