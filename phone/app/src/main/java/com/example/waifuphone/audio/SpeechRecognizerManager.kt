package com.example.waifuphone.audio

// Import context helper to create recognizer instances
import android.content.Context
// Import Intent subclass to format recognition parameters
import android.content.Intent
// Import Bundle to access results mapping extras
import android.os.Bundle
// Import RecognitionListener callback interface
import android.speech.RecognitionListener
// Import RecognizerIntent constants mapping configuration keys
import android.speech.RecognizerIntent
// Import SpeechRecognizer interface exposing system STT
import android.speech.SpeechRecognizer
// Import Log class to write diagnostics
import android.util.Log

// Class definition managing Android system-level speech recognition (System STT)
class SpeechRecognizerManager(
    private val context: Context,
    private val onResults: (String) -> Unit,
    private val onError: (String) -> Unit,
    private val onPartialResults: (String) -> Unit = {}
) {
    // Log tag identifier
    private val TAG = "SpeechRecognizerManager"
    // Reference to native system SpeechRecognizer instance
    private var speechRecognizer: SpeechRecognizer? = null
    // Configuration intent parameters
    private var recognizerIntent: Intent? = null

    // Track initialization completion status volatilely
    @Volatile private var isInitialized = false
    // Store pending start requests if invoked prior to initialization
    @Volatile private var pendingStartRequest = false

    init {
        // Instantiate recognition instance on the main UI thread executor
        context.mainExecutor.execute {
            try {
                // Check if system speech recognition packages are installed
                if (!SpeechRecognizer.isRecognitionAvailable(context)) {
                    Log.e(TAG, "Speech recognition is NOT available on this device.")
                    onError("Speech recognition is not available on this device.")
                    return@execute
                }

                // Create system SpeechRecognizer instance and map listener callbacks
                speechRecognizer = SpeechRecognizer.createSpeechRecognizer(context).apply {
                    setRecognitionListener(object : RecognitionListener {
                        override fun onReadyForSpeech(params: Bundle?) {
                            Log.d(TAG, "Ready for speech")
                        }
                        override fun onBeginningOfSpeech() {
                            Log.d(TAG, "Beginning of speech")
                        }
                        override fun onRmsChanged(rmsdB: Float) {}
                        override fun onBufferReceived(buffer: ByteArray?) {}
                        override fun onEndOfSpeech() {
                            Log.d(TAG, "End of speech")
                        }
                        override fun onError(error: Int) {
                            val message = getErrorString(error)
                            Log.e(TAG, "SpeechRecognizer error code $error: $message")
                            onError(message)
                        }
                        override fun onResults(results: Bundle?) {
                            // Retrieve transcript string arrays
                            val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            // Retrieve top matching transcript string
                            val transcript = matches?.firstOrNull() ?: ""
                            Log.i(TAG, "Final transcript: '$transcript'")
                            onResults(transcript)
                        }
                        override fun onPartialResults(partialResults: Bundle?) {
                            val matches = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                            val transcript = matches?.firstOrNull() ?: ""
                            if (transcript.isNotEmpty()) {
                                onPartialResults(transcript)
                            }
                        }
                        override fun onEvent(eventType: Int, params: Bundle?) {}
                    })
                }

                // Configure speech recognition intent settings
                recognizerIntent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-US")
                    putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                    putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 1000L)
                    putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 1500L)
                    putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 1000L)
                }

                isInitialized = true
                Log.i(TAG, "SpeechRecognizer initialized successfully.")

                // Execute start action if requested prior to initialization
                if (pendingStartRequest) {
                    pendingStartRequest = false
                    Log.i(TAG, "Processing deferred startListening() request.")
                    speechRecognizer?.startListening(recognizerIntent)
                }
            } catch (e: Exception) {
                Log.e(TAG, "SpeechRecognizer initialization failed: ${e.message}", e)
                onError("Speech recognizer init failed: ${e.message}")
            }
        }
    }

    // Trigger speech recognition capture loop
    fun startListening() {
        context.mainExecutor.execute {
            if (!isInitialized) {
                Log.w(TAG, "startListening() called before init completed. Deferring...")
                pendingStartRequest = true
                return@execute
            }
            pendingStartRequest = false
            try {
                speechRecognizer?.startListening(recognizerIntent)
            } catch (e: Exception) {
                Log.e(TAG, "startListening error: ${e.message}")
                onError("Failed to start listening: ${e.message}")
            }
        }
    }

    // Stop recording capture and begin processing audio segment
    fun stopListening() {
        pendingStartRequest = false
        context.mainExecutor.execute {
            try {
                speechRecognizer?.stopListening()
            } catch (e: Exception) {
                Log.e(TAG, "stopListening error: ${e.message}")
            }
        }
    }

    // Destroy speech recognizer resources
    fun destroy() {
        pendingStartRequest = false
        isInitialized = false
        context.mainExecutor.execute {
            try {
                speechRecognizer?.destroy()
                speechRecognizer = null
            } catch (e: Exception) {
                Log.e(TAG, "destroy error: ${e.message}")
            }
        }
    }

    // Helper mapping integer error codes to descriptive messages
    private fun getErrorString(errorCode: Int): String {
        return when (errorCode) {
            SpeechRecognizer.ERROR_AUDIO -> "Audio recording error"
            SpeechRecognizer.ERROR_CLIENT -> "Client side error"
            SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "Insufficient permissions"
            SpeechRecognizer.ERROR_NETWORK -> "Network error"
            SpeechRecognizer.ERROR_NETWORK_TIMEOUT -> "Network timeout"
            SpeechRecognizer.ERROR_NO_MATCH -> "No speech match found"
            SpeechRecognizer.ERROR_RECOGNIZER_BUSY -> "Speech recognizer is busy"
            SpeechRecognizer.ERROR_SERVER -> "Server error"
            SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "No speech input detected"
            7 -> "No speech timeout"
            else -> "Unknown error code: $errorCode"
        }
    }
}
