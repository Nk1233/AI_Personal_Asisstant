"""
Kayra — Wake-Word AI Assistant
-----------------------------------
- British female voice (edge-tts)
- Handles voice and text commands
- Wake-word: "kayra"
- Commands supported: open, search, play
- Unknown commands are handled by AI (via client.py)
"""
# DO pip install -r requirements.txt To install dependencies.
# Then use it.
# -----------------------------
# IMPORTS
# -----------------------------
import os
import sys
import time
import queue
import threading
import webbrowser
import urllib.parse
import asyncio
import tempfile

# External dependencies
import speech_recognition as sr
import pygame
from edge_tts import Communicate

# Custom imports
from client import chat_with_jarvis
import musiclibrary


# -----------------------------
# CONFIGURATION
# -----------------------------
MIC_INDEX = 3                     # Microphone index (change if needed)
WAKE_WORD = "kayra"               # Wake word trigger
VOICE = "en-GB-SoniaNeural"       # British female voice for TTS


# -----------------------------
# AUDIO WORKER (edge-tts + pygame)
# Handles text-to-speech playback asynchronously
# -----------------------------
class AudioWorker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.jobs = queue.Queue()
        self._stop = threading.Event()
        self.ready = False

        # Initialize pygame audio
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.init()
            pygame.mixer.init()
            self.ready = True
        except Exception as e:
            print("[AudioWorker] pygame init failed:", e)

    def run(self):
        asyncio.run(self._run_async())

    async def _run_async(self):
        while not self._stop.is_set():
            try:
                job = self.jobs.get(timeout=0.2)
            except queue.Empty:
                continue

            if not job:
                continue

            jtype, payload = job

            # Handle TTS jobs
            if jtype == "tts":
                text = payload
                if self.ready:
                    try:
                        # Create a temporary MP3 file
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
                            path = tmp_file.name

                        # Generate TTS and save
                        communicate = Communicate(text, VOICE)
                        await communicate.save(path)

                        # Play the TTS audio
                        pygame.mixer.music.load(path)
                        pygame.mixer.music.play()

                        # Wait until playback finishes
                        while pygame.mixer.music.get_busy():
                            time.sleep(0.05)

                        os.remove(path)
                    except Exception as e:
                        # print("[AudioWorker Error]", e)
                        pass
                else:
                    print("[Kayra]:", text)

            self.jobs.task_done()

    # Add text to the speech queue
    def speak(self, text):
        self.jobs.put(("tts", text))

    def stop(self):
        self._stop.set()


# -----------------------------
# GLOBAL AUDIO WORKER INSTANCE
# -----------------------------
audio_worker = AudioWorker()
audio_worker.start()


def speak(text):
    """Speak the given text aloud using the audio worker."""
    print("🔊 Kayra:", text)
    audio_worker.speak(text)


# -----------------------------
# AI FALLBACK FOR UNKNOWN COMMANDS
# -----------------------------
def ai_handle_unknown_command(cmd):
    """
    Handles unrecognized commands using the connected AI model.
    Sends the user's speech to the model and speaks the reply aloud.
    """
    print(f"[AI Handling Unknown Command]: {cmd}")

    try:
        reply = chat_with_jarvis(cmd)
        print(f"Kayra: {reply}")
        speak(reply)
    except Exception as e:
        print(f"[AI Error]: {e}")
        speak("Sorry, something went wrong while processing your command.")


# -----------------------------
# COMMAND PROCESSING
# -----------------------------
def process_command(cmd):
    """Process recognized voice commands like open, search, play."""
    cmd = cmd.lower().strip()
    print(f"[Command Received]: {cmd}")

    # Termination command
    if any(x in cmd for x in ["terminate program", "shutdown", "exit", "quit"]):
        speak("Shutting down Kayra. Goodbye.")
        time.sleep(0.2)
        audio_worker.stop()
        sys.exit(0)

    # Open a website
    if cmd.startswith("open "):
        site = cmd.split("open ", 1)[1].strip()
        if site:
            url = f"https://www.{site}.com" if "." not in site else f"https://{site}"
            print(f"[Open] {url}")
            speak(f"Opening {site}.")
            webbrowser.open(url)
        else:
            speak("Please specify a website to open.")
        return

    # Search something on Google
    if cmd.startswith("search "):
        query = cmd.split("search ", 1)[1].strip()
        if query:
            enc = urllib.parse.quote(query)
            url = f"https://www.google.com/search?q={enc}"
            print(f"[Search] {query}")
            speak(f"Searching Google for {query}.")
            webbrowser.open(url)
        else:
            speak("Please tell me what to search for.")
        return

    # Play a song or file
    if cmd.startswith("play "):
        song = cmd.split("play ", 1)[1].strip()
        if not song:
            speak("Please specify a song to play.")
            return

        # Check if song is in music library
        if song in musiclibrary.music:
            link = musiclibrary.music[song]
            print(f"[Play music] {song} -> {link}")
            speak(f"Playing {song}.")
            webbrowser.open(link)
            return

        # Check if song is a local MP3
        if os.path.exists(song) and song.lower().endswith(".mp3"):
            speak(f"Playing {os.path.basename(song)}.")
            play_mp3(song)
            return

        # Not found
        speak(f"I couldn't find {song}.")
        return

    # If nothing matches, hand over to AI
    ai_handle_unknown_command(cmd)


# -----------------------------
# HELPER: PLAY LOCAL MP3 FILES
# -----------------------------
def play_mp3(path):
    """Play a local MP3 file."""
    if not os.path.exists(path):
        print(f"[Play MP3] Not found: {path}")
        return

    audio_worker.speak(f"Playing {os.path.basename(path)}")

    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.05)
    except Exception as e:
        print("[Play MP3 Error]", e)


# -----------------------------
# LISTENING HELPER
# -----------------------------
def listen_once(recognizer, timeout=5, phrase_time_limit=5):
    """Capture a single voice command using SpeechRecognition."""
    with sr.Microphone(device_index=(None if MIC_INDEX is None else MIC_INDEX)) as source:
        print("🎧 Listening...")
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        except sr.WaitTimeoutError:
            return ""

    try:
        print("🧠 Recognizing...")
        text = recognizer.recognize_google(audio, language="en-in")
        print("✅ Heard:", text)
        return text.lower()
    except sr.UnknownValueError:
        print("❓ Didn't catch that")
        return ""
    except sr.RequestError as e:
        print("[Speech API Error]", e)
        speak("Speech service is unavailable right now.")
        return ""


# -----------------------------
# MAIN PROGRAM LOOP
# -----------------------------
def main():
    """Start the main Kayra assistant loop."""
    speak("Initializing Kayra.")
    time.sleep(0.5)

    recognizer = sr.Recognizer()
    active = False

    print("\n============================")
    print("🤖 Kayra Ready")
    print("============================\n")

    while True:
        try:
            # Wake word detection phase
            if not active:
                print("🕓 Waiting for wake word...")
                text = listen_once(recognizer, timeout=6, phrase_time_limit=4)

                if WAKE_WORD in text:
                    active = True
                    speak("Yes, I'm listening.")
                    print("✅ Wake word detected. Kayra activated.\n")
                continue

            # Command listening phase
            print("💬 Listening for command...")
            command = listen_once(recognizer, timeout=6, phrase_time_limit=6)

            if not command:
                print("😶 Didn't catch that.")
                continue

            # Sleep / deactivate command
            if any(x in command for x in ["exit", "sleep mode", "deactivate", "go to sleep"]):
                speak("Okay, going to sleep.")
                print("💤 Kayra deactivated.\n")
                active = False
                continue

            # Process the given command
            process_command(command)

        except KeyboardInterrupt:
            print("\n🛑 Manual stop detected. Exiting Kayra.")
            speak("Goodbye.")
            audio_worker.stop()
            break

        except Exception as e:
            print("[Error]", e)
            time.sleep(0.2)
            continue


# -----------------------------
# ENTRY POINT
# -----------------------------
if __name__ == "__main__":
    main()
