"""
Flask app for handling Twilio inbound voice calls with real-time AI assistant.

This implementation:
- Receives inbound calls via the /voice endpoint
- Uses Twilio <Gather> for Speech-to-Text
- Generates AI responses using Groq API (Llama 3 70B)
- Uses Twilio <Say> for Text-to-Speech
"""

import os
import json
import threading
import time
from datetime import datetime, date
from flask import Flask, request, render_template, url_for
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
from dotenv import load_dotenv
from groq import Groq
import database
from faq_system.faq_manager import FAQManager

from decimal import Decimal

def json_serializer(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Type {type(obj)} not serializable")

# Load environment variables from .env file
load_dotenv()

# Initialize Flask application
app = Flask(__name__)

# Configuration
GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
TWILIO_PHONE_NUMBER = os.environ.get('TWILIO_PHONE_NUMBER', '')

# Initialize Groq client
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

# Initialize Twilio client
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN else None

# Initialize Database
database.init_db()

# Initialize FAQ Manager
faq_manager = FAQManager()

# Store active call sessions
# Note: In a production app with multiple workers, this should be in Redis or a database.
call_sessions = {}

@app.route('/voice', methods=['POST'])
def voice():
    """
    Handle inbound voice calls from Twilio.
    Presents language selection menu.
    """
    response = VoiceResponse()
    
    # Check if the caller already pressed a digit
    digit = request.form.get("Digits")
    call_sid = request.form.get("CallSid")
    
    # CASE 1: No digit yet → play language menu
    if digit is None:
        gather = response.gather(
            input="dtmf",
            num_digits=1,
            action="/voice",
            method="POST",
            timeout=5
        )
        
        gather.say("Press 1 for English.", language="en-US")
        gather.say("हिंदी के लिए 2 दबाइए.", voice="Google.hi-IN-Standard-C")
        gather.say("ಕನ್ನಡಕ್ಕೆ 3 ಒತ್ತಿ.", voice="Google.kn-IN-Standard-C")
        
        # If no input, repeat menu
        response.redirect("/voice")
    
    # CASE 2: Digit received → Initialize session and start conversation
    else:
        # Store language preference for this call
        language_map = {
            "1": {"code": "en-US", "name": "English", "voice": "Polly.Joanna-Neural"}, # or Google.en-US-Neural2-F
            "2": {"code": "hi-IN", "name": "Hindi", "voice": "Google.hi-IN-Standard-C"},
            "3": {"code": "kn-IN", "name": "Kannada", "voice": "Google.kn-IN-Standard-C"}
        }
        
        selected_language = language_map.get(digit, language_map["1"])
        caller_phone = request.form.get("From", "")
        
        call_sessions[call_sid] = {
            "language": selected_language,
            "transcript": [],
            "start_time": datetime.now(),
            "call_sid": call_sid,
            "phone_number": caller_phone,
            "current_showtime_id": None
        }
        
        # Greeting based on language
        greeting = ""
        if digit == "1":
            greeting = "Welcome to Anmol Cinemas! How can I help you today?"
        elif digit == "2":
            greeting = "हमारे थिएटर में आपका स्वागत है! मैं आपकी फिल्म टिकटों के साथ कैसे मदद कर सकता हूँ?"
        elif digit == "3":
            greeting = "ನಮ್ಮ ಥಿಯೇಟರ್ ಗೆ ಸ್ವಾಗತ! ಸಿನಿಮಾ ಟಿಕೆಟ್ ಬುಕ್ ಮಾಡಲು ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?"
        
        # Add greeting to transcript
        call_sessions[call_sid]['transcript'].append({
            "timestamp": datetime.now().isoformat(),
            "speaker": "assistant",
            "text": greeting
        })

        response.say(greeting, voice=selected_language['voice'], language=selected_language['code'])
        
        # Start listening for speech
        gather = response.gather(
            input="speech",
            action="/handle_speech",
            method="POST",
            language=selected_language['code'],
            speechTimeout="auto",
            enhanced=True # Use enhanced model if available
        )
        
        # If no speech detected, redirect to handle_speech (it will handle empty input) or reprompt
        # response.redirect("/handle_speech") 
        # Better to just say something and listen again if no input
        response.say("I didn't hear anything.", voice=selected_language['voice'], language=selected_language['code'])
        response.redirect("/handle_speech") # Loop back to listen again

    return str(response), 200, {'Content-Type': 'text/xml'}


@app.route('/handle_speech', methods=['POST'])
def handle_speech():
    """
    Handle speech input from Twilio <Gather>.
    """
    call_sid = request.form.get("CallSid")
    speech_result = request.form.get("SpeechResult")
    confidence = request.form.get("Confidence")
    
    response = VoiceResponse()
    
    if not call_sid or call_sid not in call_sessions:
        # Session lost or invalid
        response.say("Sorry, the connection was lost. Please call again.")
        response.hangup()
        return str(response), 200, {'Content-Type': 'text/xml'}
    
    session = call_sessions[call_sid]
    lang_config = session['language']
    
    if not speech_result:
        # No speech detected or empty result
        # Reprompt
        response.say("I'm listening.", voice=lang_config['voice'], language=lang_config['code'])
        gather = response.gather(
            input="speech",
            action="/handle_speech",
            method="POST",
            language=lang_config['code'],
            speechTimeout="auto"
        )
        return str(response), 200, {'Content-Type': 'text/xml'}

    print(f"🎤 USER SPEECH ({lang_config['code']}): {speech_result} (Confidence: {confidence})")
    
    # Add user speech to transcript
    session['transcript'].append({
        "timestamp": datetime.now().isoformat(),
        "speaker": "user",
        "text": speech_result
    })
    
    # Generate AI response
    ai_text = generate_ai_response(speech_result, session)
    
    # Add AI response to transcript
    session['transcript'].append({
        "timestamp": datetime.now().isoformat(),
        "speaker": "assistant",
        "text": ai_text
    })
    
    # Speak AI response
    response.say(ai_text, voice=lang_config['voice'], language=lang_config['code'])
    
    # Listen for next turn
    gather = response.gather(
        input="speech",
        action="/handle_speech",
        method="POST",
        language=lang_config['code'],
        speechTimeout="auto"
    )
    
    return str(response), 200, {'Content-Type': 'text/xml'}


def generate_ai_response(user_text, session):
    """
    Generate AI response using Groq based on user input, with Tool Calling.
    """
    if not client:
        return "I'm sorry, I'm not configured properly."
    
    # Define Tools
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_movies",
                "description": "Get a list of currently playing movies, optionally filtered by date.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "date": {
                            "type": "string",
                            "description": "Date to filter movies (YYYY-MM-DD). Optional."
                        }
                    },
                    "required": []
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_showtimes_for_movie",
                "description": "Get showtimes for a specific movie.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "movie_name": {
                            "type": "string",
                            "description": "Name of the movie"
                        },
                        "date": {
                            "type": "string",
                            "description": "Date to filter showtimes (YYYY-MM-DD). Optional."
                        }
                    },
                    "required": ["movie_name"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_available_seats",
                "description": "Get available seats for a showtime, optionally filtered by section.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "showtime_id": {
                            "type": "integer",
                            "description": "ID of the showtime"
                        },
                        "section": {
                            "type": "string",
                            "enum": ["front", "middle", "back"],
                            "description": "Seat section (front, middle, back)"
                        }
                    },
                    "required": ["showtime_id"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "prepare_booking_confirmation",
                "description": "Show booking confirmation details (movie, language, price, seats) to the user before final booking. MUST be called before book_seats.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "showtime_id": {
                            "type": "integer",
                            "description": "ID of the showtime"
                        },
                        "seat_labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of seat labels (e.g., ['A1', 'A2'])"
                        }
                    },
                    "required": ["showtime_id", "seat_labels"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "book_seats",
                "description": "Book specific seats for a showtime. ONLY call this after prepare_booking_confirmation and user confirms.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "showtime_id": {
                            "type": "integer",
                            "description": "ID of the showtime"
                        },
                        "seat_labels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of seat labels (e.g., ['A1', 'A2'])"
                        }
                    },
                    "required": ["showtime_id", "seat_labels"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "cancel_ticket",
                "description": "Cancel a booking by ticket ID.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticket_id": {
                            "type": "integer",
                            "description": "The ticket/booking ID to cancel"
                        }
                    },
                    "required": ["ticket_id"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "lookup_faq",
                "description": "Look up general information about the theatre (parking, refunds, location, food, etc).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The user's question or keywords (e.g., 'parking', 'refund policy')"
                        }
                    },
                    "required": ["query"]
                }
            }
        }
    ]

    try:
        # Get current date for context
        current_date = datetime.now().strftime('%Y-%m-%d')
        current_date_natural = datetime.now().strftime('%B %d, %Y')
        
        # Build conversation history
        messages = [
            {
                "role": "system",
                "content": f"""You are a helpful theatre assistant. Guide the user through the booking process step-by-step:
1. List available movies first.
2. When they choose a movie, ASK for the date they want to watch.
3. Call get_showtimes_for_movie with the movie name and the date provided.
4. Show showtimes for that specific date.
5. If there are MULTIPLE showtimes, ask the user to choose which showtime they want (e.g., "6:00 AM or 6:00 PM?").
6. Once a specific showtime is selected, ask for seat preference (Front/Middle/Back).
7. Show available seats in that section.
8. When user selects specific seats (e.g., 'B2'), FIRST call prepare_booking_confirmation to show them the booking details.
9. After showing confirmation, ask "Would you like to confirm this booking?" or similar.
10. ONLY if user confirms (says yes, confirm, proceed, etc.), then call book_seats.

Current Context:
Today's Date: {current_date_natural} ({current_date})
Showtime ID: {session.get('current_showtime_id')}

CRITICAL RULES:
- Respond in {session['language']['name']}.
- Keep responses concise (under 2 sentences).
- Always convert dates and times to natural language (e.g., 'December 3rd at 6 PM') when speaking.
- ALL PRICES MUST be displayed in Indian Rupees using the ₹ symbol (e.g., '₹250', '₹500'). NEVER use $ or other currency symbols.
- NEVER invent movies, showtimes, or seats. ONLY use data returned by tools.
- If the user has not provided a date, DO NOT guess. Ask the user for the date.
- When the user mentions a date without a year (e.g., "6 december"), assume they mean the UPCOMING occurrence of that date. Use the current date ({current_date}) as reference.
- Do not use placeholder text like 'date' or 'Give Date' in tool calls.
- If a user mentions a movie, use the EXACT name they said for the search, or call get_movies to find the correct title. DO NOT guess full titles.
- If a tool returns an empty list or an error, tell the user you couldn't find what they asked for. DO NOT pretend it succeeded.
- IF a tool returns an error status, you MUST report that error to the user.
- BEFORE calling book_seats, you MUST first call prepare_booking_confirmation and get user's explicit confirmation.
- If the user provides seat numbers (e.g. 'A1', 'B5'), call prepare_booking_confirmation first, NOT book_seats directly.
- BEFORE calling get_available_seats, you MUST have a specific showtime_id. If multiple showtimes were returned, ask the user to choose one first.
- DO NOT ask for seat preference (Front/Middle/Back) until the user has selected a specific showtime.
"""
            }
        ]
        
        # Add conversation history (last 10 turns)
        for entry in session['transcript'][-15:]: # Increased context window slightly
            if entry['speaker'] == "user":
                messages.append({"role": "user", "content": entry['text']})
            elif entry['speaker'] == "assistant":
                if "tool_calls" in entry:
                    messages.append({
                        "role": "assistant",
                        "content": entry.get('text'), # Might be None
                        "tool_calls": entry['tool_calls']
                    })
                else:
                    messages.append({"role": "assistant", "content": entry['text']})
            elif entry['speaker'] == "tool":
                messages.append({
                    "role": "tool",
                    "tool_call_id": entry['tool_call_id'],
                    "name": entry['name'],
                    "content": entry['content']
                })
            
        # First API Call
        print(f"\n🚀 INPUT TO LLM (1st call): {json.dumps(messages, indent=2, default=str)}")
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=150,
            temperature=0.1
        )
        
        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls
        
        print(f"🤖 LLM DECISION: {tool_calls if tool_calls else response_message.content}")
        
        # Handle Tool Calls
        if tool_calls:
            messages.append(response_message)
            
            # SAVE TOOL CALL TO TRANSCRIPT
            session['transcript'].append({
                "timestamp": datetime.now().isoformat(),
                "speaker": "assistant",
                "text": response_message.content,
                "tool_calls": tool_calls # This is the object list
            })
            
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                
                # Handle None/null arguments
                if function_args is None:
                    function_args = {}
                
                print(f"Executing tool: {function_name} with args: {function_args}")
                
                tool_response = ""
                
                if function_name == "get_movies":
                    date_str = function_args.get("date")
                    valid_date = True
                    
                    if date_str:
                        try:
                            datetime.strptime(date_str, '%Y-%m-%d')
                        except ValueError:
                            tool_response = json.dumps({"error": f"Invalid date format: '{date_str}'. Date must be in YYYY-MM-DD format. Please ask the user for the date."})
                            valid_date = False
                            
                    if valid_date:
                        result = database.get_movies_list(date=date_str)
                        if not result and date_str:
                             tool_response = json.dumps({"message": f"No movies found for {date_str}. Please ask the user to pick another date."})
                        else:
                             tool_response = json.dumps(result, default=json_serializer)
                    
                elif function_name == "get_showtimes_for_movie":
                    movie_name = function_args.get("movie_name")
                    date_str = function_args.get("date")
                    
                    valid_date = True
                    if date_str:
                        try:
                            datetime.strptime(date_str, '%Y-%m-%d')
                        except ValueError:
                            tool_response = json.dumps({"error": f"Invalid date format: '{date_str}'. Date must be in YYYY-MM-DD format. Please ask the user for the date."})
                            valid_date = False
                    
                    if valid_date:
                        result = database.get_showtimes_for_movie(
                            movie_name=movie_name,
                            date=date_str
                        )
                        if not result:
                            tool_response = json.dumps({"error": f"No showtimes found for '{movie_name}'. Please ask user to pick another movie."})
                        else:
                            tool_response = json.dumps(result, default=json_serializer)
                    
                elif function_name == "get_available_seats":
                    # Update context
                    if function_args.get("showtime_id"):
                        session['current_showtime_id'] = function_args.get("showtime_id")
                        
                    result = database.get_available_seats(
                        showtime_id=function_args.get("showtime_id"),
                        section=function_args.get("section")
                    )
                    tool_response = json.dumps(result, default=json_serializer)
                    
                elif function_name == "prepare_booking_confirmation":
                    result = database.get_booking_confirmation_details(
                        showtime_id=function_args.get("showtime_id"),
                        seat_labels=function_args.get("seat_labels")
                    )
                    tool_response = json.dumps(result, default=json_serializer)
                    
                elif function_name == "book_seats":
                    phone_number = session.get("phone_number")
                    result = database.book_seats(
                        call_sid=session.get("call_sid", "unknown"),
                        showtime_id=function_args.get("showtime_id"),
                        seat_labels=function_args.get("seat_labels"),
                        phone_number=phone_number
                    )
                    # Add payment link if booking was successful
                    if result.get("status") == "success":
                        booking_id = result["booking_id"]
                        # We need to construct the URL manually since we are not in a request context sometimes?
                        # Actually we are in a request context here.
                        payment_url = url_for('payment_page', booking_id=booking_id, _external=True)
                        result["payment_link"] = payment_url
                        
                        # Send SMS with payment link
                        if phone_number:
                            send_payment_link_sms(phone_number, booking_id, payment_url)
                    tool_response = json.dumps(result)
                    
                elif function_name == "cancel_ticket":
                    ticket_id = function_args.get("ticket_id")
                    
                    # Secure Cancellation Check
                    booking = database.get_booking(ticket_id)
                    caller_phone = session.get("phone_number")
                    
                    if not booking:
                         tool_response = json.dumps({"error": "Booking not found."})
                    elif booking.get('phone_number') != caller_phone:
                        tool_response = json.dumps({"error": "Security Alert: You can only cancel bookings made from your own phone number."})
                    else:
                        success = database.cancel_booking(ticket_id)
                        if success:
                            # Send SMS notification
                            send_cancellation_sms(booking)
                            result = {"status": "success", "message": f"Ticket {ticket_id} has been cancelled. An SMS confirmation has been sent."}
                        else:
                            result = {"status": "error", "message": "Failed to cancel ticket. Please check the ticket ID."}
                        tool_response = json.dumps(result)
                
                elif function_name == "lookup_faq":
                    query = function_args.get("query")
                    answer = faq_manager.get_answer(query)
                    tool_response = json.dumps({"answer": answer})
                
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": tool_response,
                })
                print(f"🔧 TOOL RESPONSE ({function_name}): {tool_response}")
                
                # SAVE TOOL OUTPUT TO TRANSCRIPT
                session['transcript'].append({
                    "timestamp": datetime.now().isoformat(),
                    "speaker": "tool",
                    "tool_call_id": tool_call.id,
                    "name": function_name,
                    "content": tool_response
                })
            
            # Second API Call
            print(f"\n🚀 INPUT TO LLM (2nd call): {json.dumps(messages, indent=2, default=str)}")
            second_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages
            )
            return second_response.choices[0].message.content
            
            
        else:
            print(f"🤖 LLM FINAL RESPONSE: {response_message.content}")
            return response_message.content
    
    except Exception as e:
        print(f"Error generating AI response: {str(e)}")
        return "I'm sorry, I encountered an error. Please try again."


@app.route('/payment/<int:booking_id>', methods=['GET'])
def payment_page(booking_id):
    """Display payment page for a booking."""
    booking = database.get_booking(booking_id)
    if not booking:
        return "Booking not found", 404
    
    if booking['status'] != 'pending':
        return f"Booking already {booking['status']}", 400
    
    return render_template('payment.html', booking=booking)


@app.route('/payment/confirm/<int:booking_id>', methods=['POST'])
def confirm_payment(booking_id):
    """Handle payment confirmation."""
    booking = database.get_booking(booking_id)
    if not booking:
        return {"status": "error", "message": "Booking not found"}, 404
    
    if booking['status'] != 'pending':
        return {"status": "error", "message": f"Booking already {booking['status']}"}, 400
    
    # Update booking status
    success = database.update_booking_status(booking_id, 'confirmed')
    
    if success:
        # Send SMS confirmation
        send_sms_confirmation(booking)
        return {"status": "success", "message": "Payment confirmed"}
    else:
        return {"status": "error", "message": "Failed to confirm booking"}, 500


def send_payment_link_sms(phone_number, booking_id, payment_url):
    """Send SMS with payment link to the caller."""
    if not twilio_client or not TWILIO_PHONE_NUMBER:
        print(f"Twilio not configured. Would send payment link SMS to {phone_number}")
        return
    
    try:
        message_body = f"Your booking is created! Ticket ID: {booking_id}. Complete payment here: {payment_url}"
        
        message = twilio_client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=phone_number
        )
        print(f"Payment link SMS sent to {phone_number}: {message.sid}")
        
    except Exception as e:
        print(f"Error sending payment link SMS: {str(e)}")


def send_sms_confirmation(booking):
    """Send SMS confirmation to the caller."""
    if not twilio_client or not TWILIO_PHONE_NUMBER:
        print("Twilio not configured. SMS not sent.")
        return
    
    phone_number = booking.get('phone_number')
    if not phone_number:
        print("No phone number in booking. Cannot send SMS.")
        return
    
    try:
        message_body = f"✅ Payment Confirmed! Ticket ID: {booking['id']}. Movie: {booking['title']} at {booking['start_time']}. Seats: {booking['seats_count']}. Total: ₹{booking['price'] * booking['seats_count']}. Show this SMS at the theatre."
        
        message = twilio_client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=phone_number
        )
        print(f"Ticket SMS sent to {phone_number}: {message.sid}")
        
    except Exception as e:
        print(f"Error sending ticket SMS: {str(e)}")


def send_cancellation_sms(booking):
    """Send SMS cancellation notice to the caller."""
    if not twilio_client or not TWILIO_PHONE_NUMBER:
        print("Twilio not configured. SMS not sent.")
        return
    
    phone_number = booking.get('phone_number')
    if not phone_number:
        return
    
    try:
        message_body = f"❌ Booking Cancelled. Ticket ID: {booking['id']} for {booking.get('title', 'Movie')} has been cancelled."
        
        message = twilio_client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=phone_number
        )
        print(f"Cancellation SMS sent to {phone_number}: {message.sid}")
        
    except Exception as e:
        print(f"Error sending cancellation SMS: {str(e)}")


def check_expired_bookings():
    """Background task to auto-cancel expired pending bookings."""
    while True:
        try:
            # Check for pending bookings older than 5 minutes
            expired_bookings = database.get_expired_pending_bookings(minutes=5)
            
            for booking in expired_bookings:
                print(f"⏳ Auto-cancelling expired booking {booking['id']}...")
                database.cancel_booking(booking['id'])
                send_cancellation_sms(booking)
                
        except Exception as e:
            print(f"Error in auto-cancellation task: {e}")
            
        # Run every minute
        time.sleep(60)

# Start background thread for auto-cancellation
cancellation_thread = threading.Thread(target=check_expired_bookings, daemon=True)
cancellation_thread.start()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
