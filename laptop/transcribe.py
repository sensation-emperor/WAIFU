# Import the speech recognition wrapper library
import speech_recognition as sr
# Import AudioSegment from pydub for file manipulation
from pydub import AudioSegment

# Path to the source MP3 file to transcribe
mp3_path = r'c:\Users\kaush\Downloads\Projects\WAIFU\ElevenLabs_2026-06-14T12_39_00_aria_gen_sp100_s50_sb75_se0_m2.mp3'
# Temp file path to save intermediate WAV output
wav_path = 'temp.wav'

# Load MP3 file using pydub
sound = AudioSegment.from_mp3(mp3_path)
# Export MP3 audio into standard WAV format
sound.export(wav_path, format='wav')

# Initialize the speech Recognizer object
r = sr.Recognizer()
# Open the exported WAV audio file for processing
with sr.AudioFile(wav_path) as source:
    # Record the audio content from wave file
    audio_data = r.record(source)
    # Perform transcription using Google Web Speech API and print results
    print('TRANSCRIPT:', r.recognize_google(audio_data))
