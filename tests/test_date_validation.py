import json
from datetime import datetime

# Mocking the context to test the logic snippet from app.py
def test_validation(date_str):
    print(f"Testing date: '{date_str}'")
    
    # Logic copied from app.py
    valid_date = True
    tool_response = ""
    
    if date_str:
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            print("Date is valid.")
        except ValueError:
            tool_response = json.dumps({"error": f"Invalid date format: '{date_str}'. Date must be in YYYY-MM-DD format. Please ask the user for the date."})
            valid_date = False
            print(f"Validation failed. Response: {tool_response}")
    else:
        print("No date provided (valid case for optional date, but logic handles it).")

    return valid_date, tool_response

if __name__ == "__main__":
    print("--- Test Case 1: Invalid Date ---")
    valid, response = test_validation("ದಿನಾಂಕ ನೀಡಿ")
    assert not valid
    assert "Invalid date format" in response
    
    print("\n--- Test Case 2: Valid Date ---")
    valid, response = test_validation("2023-12-03")
    assert valid
    assert response == ""
    
    print("\n--- Test Case 3: No Date ---")
    valid, response = test_validation(None)
    assert valid
    assert response == ""
    
    print("\n✅ All validation tests passed!")
