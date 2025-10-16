# Real-time Audio Transcription with Deepgram

A Python proof-of-concept for real-time audio transcription using Deepgram's API. Captures microphone audio, transcribes it in real-time, and saves intelligent speech segments to JSON files - ideal for AI coding interviews or voice-based applications.

## Features

- Real-time audio capture and transcription using Deepgram's Nova-2 model
- **Smart segmentation**: Groups speech into natural segments (not word-by-word)
- **Timestamp tracking**: Records start/end times and duration for each segment
- Live terminal output with interim and final transcripts
- Automatic JSON export with structured segment data
- Built for AI interviewer applications

## Prerequisites

- Python 3.7 or higher
- A microphone connected to your system
- A Deepgram API key (free tier available)

## Installation

```bash
# 1. Navigate to project directory
cd deepgram-poc

# 2. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install PyAudio (macOS - requires Homebrew)
brew install portaudio && pip install pyaudio

# For Linux: sudo apt-get install portaudio19-dev && pip install pyaudio
# For Windows: pip install pyaudio
```

## Configuration

1. Get your free Deepgram API key at [console.deepgram.com/signup](https://console.deepgram.com/signup) ($200 free credits)

2. Set up your API key (choose one method):

   **Option A: Using .env file (recommended)**
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env and add your API key
   # DEEPGRAM_API_KEY=your_actual_api_key_here
   ```

   **Option B: Export as environment variable**
   ```bash
   export DEEPGRAM_API_KEY="your_actual_api_key_here"
   # Add to ~/.zshrc or ~/.bashrc to make it permanent
   ```

## Usage

```bash
python realtime_transcription.py
```

**Sample Output:**
```
🚀 Starting Real-time Transcription
------------------------------------------------------------
✅ Microphone initialized
💾 Saving transcripts to: transcripts/transcript_20251016_143025.json
✅ Connected to Deepgram
🔌 WebSocket connection opened
🎤 Listening... (Press Ctrl+C to stop)
------------------------------------------------------------
  Hello, this is a test
  Hello, this is a test of the
  Hello, this is a test of the real-time transcription.
✓ SEGMENT: Hello, this is a test of the real-time transcription.
------------------------------------------------------------
  I'm building
  I'm building an AI coding interviewer.
✓ SEGMENT: I'm building an AI coding interviewer.
------------------------------------------------------------

^C
⏹️  Stopping transcription...
🧹 Cleaning up...
✅ Cleanup complete
📄 2 speech segment(s) saved to: transcripts/transcript_20251016_143025.json
```

Press `Ctrl+C` to stop.

## Output Format

Transcripts are saved to `transcripts/transcript_YYYYMMDD_HHMMSS.json`:

```json
{
  "session_start": "2025-10-16T14:30:25.123456",
  "total_segments": 2,
  "segments": [
    {
      "start_time": "2025-10-16T14:30:28.456789",
      "end_time": "2025-10-16T14:30:32.123456",
      "duration_seconds": 3.67,
      "text": "Hello, this is a test of the real-time transcription."
    },
    {
      "start_time": "2025-10-16T14:30:35.789012",
      "end_time": "2025-10-16T14:30:38.901234",
      "duration_seconds": 3.11,
      "text": "I'm building an AI coding interviewer."
    }
  ]
}
```

**Key Features:**
- Segments are natural speech chunks (not word-by-word)
- Each segment includes start/end timestamps and duration
- Perfect for AI analysis of interview responses
- Maintains conversation flow and context

## Customization

Edit `realtime_transcription.py` to customize:

```python
SAVE_TRANSCRIPTS = True        # Set False to disable saving
TRANSCRIPTS_DIR = "transcripts" # Output directory
SAMPLE_RATE = 16000            # Audio quality (Hz)
DEEPGRAM_API_KEY = "your_key"  # Your API key
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| **PyAudio import error** | Run `brew install portaudio && pip install pyaudio` (macOS)<br>For Linux: `sudo apt-get install portaudio19-dev && pip install pyaudio` |
| **Microphone not found** | Check system permissions (macOS: System Preferences → Privacy → Microphone)<br>Test mic in another app to verify it works |
| **Invalid API key** | Verify you've replaced `YOUR_DEEPGRAM_API_KEY_HERE` with actual key<br>Check key is active at [console.deepgram.com](https://console.deepgram.com) |
| **No transcripts appearing** | Ensure microphone is working and permissions granted<br>Speak clearly, check internet connection |
| **WebSocket connection error** | Check internet connection<br>Verify firewall isn't blocking WebSocket connections |

## Technical Stack

- **Deepgram SDK** (v5.0.0): Nova-2 model with smart formatting
- **PyAudio**: Audio capture at 16kHz, mono, 16-bit PCM
- **AsyncIO**: Bidirectional WebSocket streaming (send audio + receive transcripts)

## Project Structure

```
deepgram-poc/
├── realtime_transcription.py  # Main script
├── requirements.txt           # Dependencies
├── .env.example              # Environment variables template
├── .env                      # Your API key (git-ignored)
├── .gitignore               # Git ignore rules
└── transcripts/             # Auto-generated JSON files (git-ignored)
```

## Resources

- [Deepgram Documentation](https://developers.deepgram.com/)
- [Deepgram Python SDK](https://github.com/deepgram/deepgram-python-sdk)
- [Get Free API Key ($200 credits)](https://console.deepgram.com/signup)
