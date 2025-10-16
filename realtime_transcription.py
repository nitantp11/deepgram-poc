"""
Real-time Audio Transcription using Deepgram API
This script captures audio from your microphone and transcribes it in real-time using Deepgram's live API.
"""

import asyncio
import pyaudio
import sys
import json
import os
from datetime import datetime
from pathlib import Path
from deepgram import AsyncDeepgramClient
from deepgram.core.events import EventType
from deepgram.extensions.types.sockets import ListenV1ResultsEvent

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv not installed, will use system environment variables
    pass

# =============================================================================
# CONFIGURATION
# =============================================================================
# Get your API key from environment variable
# Set it in your shell: export DEEPGRAM_API_KEY="your_key_here"
# Or use a .env file (recommended for development)
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

# Audio settings
SAMPLE_RATE = 16000  # 16kHz
CHANNELS = 1         # Mono audio
CHUNK_SIZE = 8192    # 8192 bytes per chunk
FORMAT = pyaudio.paInt16  # 16-bit PCM

# Transcript saving settings
SAVE_TRANSCRIPTS = True  # Set to False to disable saving transcripts
TRANSCRIPTS_DIR = "transcripts"  # Directory to save transcript files


class TranscriptionClient:
    """Handles real-time audio transcription using Deepgram API"""

    def __init__(self, api_key: str, save_transcripts: bool = SAVE_TRANSCRIPTS):
        """
        Initialize the transcription client

        Args:
            api_key: Your Deepgram API key
            save_transcripts: Whether to save transcripts to a JSON file
        """
        if not api_key:
            raise ValueError(
                "Deepgram API key not found!\n"
                "Please set the DEEPGRAM_API_KEY environment variable.\n"
            )

        self.api_key = api_key
        self.deepgram_client = None
        self.dg_connection = None
        self.audio_interface = None
        self.audio_stream = None
        self.is_running = False
        self.save_transcripts = save_transcripts
        self.transcripts = []
        self.session_start_time = None
        self.transcript_file_path = None
        
        # Buffer for accumulating speech segments
        self.current_segment = []
        self.segment_start_time = None

    def setup_microphone(self):
        """Initialize PyAudio and open microphone stream"""
        try:
            self.audio_interface = pyaudio.PyAudio()

            # Open audio stream
            self.audio_stream = self.audio_interface.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=SAMPLE_RATE,
                input=True,
                frames_per_buffer=CHUNK_SIZE,
            )

            print("✅ Microphone initialized")

        except Exception as e:
            print(f"❌ Error setting up microphone: {e}")
            print("Make sure your microphone is connected and accessible")
            raise

    async def stream_audio(self, connection):
        """Continuously capture audio from microphone and send to Deepgram"""
        print("🎤 Listening... (Press Ctrl+C to stop)")
        print("💡 Tip: Pause naturally between thoughts to auto-save segments")
        print("-" * 60)

        try:
            self.is_running = True

            while self.is_running:
                # Read audio chunk from microphone
                audio_data = self.audio_stream.read(CHUNK_SIZE, exception_on_overflow=False)

                # Send audio to Deepgram
                await connection._send(audio_data)

                # Small delay to prevent overwhelming the CPU
                await asyncio.sleep(0.01)

        except Exception as e:
            print(f"❌ Error streaming audio: {e}")
            raise

    def setup_transcript_file(self):
        """Set up the transcript file for saving"""
        if self.save_transcripts:
            # Create transcripts directory if it doesn't exist
            transcripts_dir = Path(TRANSCRIPTS_DIR)
            transcripts_dir.mkdir(exist_ok=True)

            # Generate filename with timestamp
            self.session_start_time = datetime.now()
            timestamp = self.session_start_time.strftime("%Y%m%d_%H%M%S")
            self.transcript_file_path = transcripts_dir / f"transcript_{timestamp}.json"

            print(f"💾 Saving transcripts to: {self.transcript_file_path}")

    def save_segment_to_file(self, segment_text: str, start_time: datetime, end_time: datetime):
        """Save a complete speech segment to the JSON file"""
        if self.save_transcripts and segment_text.strip():
            # Add segment to list with start and end timestamps
            self.transcripts.append({
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration_seconds": (end_time - start_time).total_seconds(),
                "text": segment_text.strip()
            })

            # Write to file
            try:
                with open(self.transcript_file_path, 'w', encoding='utf-8') as f:
                    json.dump({
                        "session_start": self.session_start_time.isoformat(),
                        "total_segments": len(self.transcripts),
                        "segments": self.transcripts
                    }, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"⚠️  Error saving transcript: {e}")

    def on_open(self, *args, **kwargs):
        """Called when WebSocket connection opens"""
        print("🔌 WebSocket connection opened")

    def on_message(self, message):
        """
        Called when a message is received from Deepgram
        Accumulates speech into meaningful segments before saving
        """
        # Check if this is a Results event (transcript)
        if isinstance(message, ListenV1ResultsEvent):
            # Get the transcript from the first alternative
            if message.channel and message.channel.alternatives:
                transcript = message.channel.alternatives[0].transcript

                if len(transcript) > 0:
                    is_final = message.is_final
                    speech_final = message.speech_final  # True when there's a natural pause
                    
                    # Start tracking segment time if this is the first part
                    if is_final and not self.current_segment:
                        self.segment_start_time = datetime.now()

                    if is_final:
                        # Add this final transcript to the current segment
                        self.current_segment.append(transcript)
                        
                        # Print the final transcript part with accumulation indicator
                        accumulated = len(self.current_segment)
                        print(f"  {transcript} [{accumulated} parts accumulated]")
                        
                        # If speech is final (natural pause detected), save the complete segment
                        if speech_final and self.current_segment:
                            # Combine all parts into one segment
                            full_segment = " ".join(self.current_segment)
                            segment_end_time = datetime.now()
                            
                            # Print the complete segment with checkmark
                            print(f"✓ SEGMENT: {full_segment}")
                            print("-" * 60)
                            
                            # Save to file
                            self.save_segment_to_file(
                                full_segment, 
                                self.segment_start_time, 
                                segment_end_time
                            )
                            
                            # Reset for next segment
                            self.current_segment = []
                            self.segment_start_time = None
                    else:
                        # Interim transcript - print without newline
                        print(f"  {transcript}", end="\r")

    def on_error(self, error):
        """Called when an error occurs"""
        print(f"❌ Error: {error}")

    def on_close(self, *args, **kwargs):
        """Called when WebSocket connection closes"""
        print("\n🔌 WebSocket connection closed")

    def cleanup_audio(self):
        """Clean up audio resources"""
        # Close audio stream
        if self.audio_stream:
            try:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
            except Exception as e:
                print(f"Error closing audio stream: {e}")

        # Terminate PyAudio
        if self.audio_interface:
            try:
                self.audio_interface.terminate()
            except Exception as e:
                print(f"Error terminating PyAudio: {e}")

    async def run(self):
        """Main execution method"""
        try:
            # Setup
            print("🚀 Starting Real-time Transcription")
            
            print("-" * 60)

            # Initialize Deepgram client (async version)
            self.deepgram_client = AsyncDeepgramClient(api_key=self.api_key)
            
            # Setup microphone and transcript file
            self.setup_microphone()
            self.setup_transcript_file()

            # Connect to Deepgram and start streaming
            async with self.deepgram_client.listen.v1.connect(
                model="nova-2",
                language="en-US",
                smart_format="true",
                encoding="linear16",
                sample_rate=str(SAMPLE_RATE),
                channels=str(CHANNELS),
                interim_results="true",
                endpointing="1000",  # waits for longer pause - good for interview responses 
                # Options: 100-2000ms (lower = more sensitive to short pauses)
            ) as connection:
                # Register event handlers
                connection.on(EventType.OPEN, self.on_open)
                connection.on(EventType.MESSAGE, self.on_message)
                connection.on(EventType.ERROR, self.on_error)
                connection.on(EventType.CLOSE, self.on_close)

                print("✅ Connected to Deepgram")

                # Run both tasks in parallel:
                # 1. Listen for responses from Deepgram
                # 2. Stream audio to Deepgram
                listen_task = asyncio.create_task(connection.start_listening())
                stream_task = asyncio.create_task(self.stream_audio(connection))

                # Wait for either task to complete (or be interrupted)
                await asyncio.gather(listen_task, stream_task)

        except KeyboardInterrupt:
            print("\n\n⏹️  Stopping transcription...")
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            print("\n🧹 Cleaning up...")
            self.is_running = False
            
            # Save any pending segment before cleanup
            if self.current_segment and self.segment_start_time:
                full_segment = " ".join(self.current_segment)
                segment_end_time = datetime.now()
                print(f"\n💾 Saving pending segment: {full_segment}")
                self.save_segment_to_file(
                    full_segment, 
                    self.segment_start_time, 
                    segment_end_time
                )
                self.current_segment = []
            
            self.cleanup_audio()
            print("✅ Cleanup complete")

            # Print summary if transcripts were saved
            if self.save_transcripts and self.transcripts:
                print(f"\n📄 {len(self.transcripts)} speech segment(s) saved to: {self.transcript_file_path}")


async def main():
    """Entry point for the application"""
    client = TranscriptionClient(DEEPGRAM_API_KEY)
    await client.run()


if __name__ == "__main__":
    # Check Python version
    if sys.version_info < (3, 7):
        print("❌ This script requires Python 3.7 or higher")
        sys.exit(1)

    # Run the async main function
    asyncio.run(main())
