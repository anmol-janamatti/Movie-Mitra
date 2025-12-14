# Real-Time Two-Way Audio Streaming - Setup Guide (Free Version)

## What's Been Implemented

Your Flask app now supports **real-time bidirectional audio streaming** using free/local tools:

1. **WebSocket Connection**: Caller audio streams to your server in real-time
2. **Speech-to-Text**: **Local OpenAI Whisper** (runs on your computer, no API cost)
3. **AI Responses**: **Groq API** (Llama 3 70B, currently free/low cost)
4. **Conversation Logging**: Full transcripts saved to `transcripts/` folder

## Critical Requirements

### 1. Install FFmpeg (Required for Whisper)

The system detected that **FFmpeg is missing**. Whisper needs it to process audio.

1. Download FFmpeg from [ffmpeg.org](https://ffmpeg.org/download.html) (or use `winget install ffmpeg` in PowerShell)
2. Add it to your system PATH
3. Restart your terminal/VS Code

### 2. Get Your Groq API Key

1. Go to [Groq Console](https://console.groq.com/keys)
2. Create a new API key (it's currently free!)
3. Add it to your `.env` file

### 3. Fix Your `.env` File

Your `.env` file should look **exactly** like this:

```
TWILIO_ACCOUNT_SID=your sid
TWILIO_AUTH_TOKEN=your_actual_twilio_auth_token
GROQ_API_KEY=gsk_your_actual_groq_key
```

## How to Run

1. **Install Dependencies** (if not done):
   ```bash
   pip install -r requirements.txt
   ```
   *Note: This installs PyTorch (large download) for local Whisper.*

2. **Start the Server**:
   ```bash
   python app.py
   ```
   *First run will download the Whisper 'base' model (~140MB).*

3. **Test the System**:
   - Call your Twilio number
   - Speak your query
   - Check console for "Transcribed: ..." and "AI Response: ..."

## Troubleshooting

- **"FFmpeg not found"**: Make sure you installed FFmpeg and restarted your terminal.
- **Slow Transcription**: Local Whisper runs on your CPU. It might take 1-3 seconds to transcribe.
- **Groq Errors**: Check your API key and internet connection.
