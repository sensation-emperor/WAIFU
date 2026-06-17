package com.example.waifuphone.audio

// Import context helper to query asset managers
import android.content.Context
// Import log tools
import android.util.Log
// Import File helpers to verify models storage
import java.io.File

// Class definition wrapping local native C++ whisper.cpp inference engine
class WhisperSTT(private val context: Context) {
    // Log tag identifier
    private val TAG = "WhisperSTT"
    // Flag indicating if native JNI library loaded successfully
    private var isNativeLoaded = false
    // Store C++ pointer address to whisper model context
    private var whisperContextAddress: Long = 0L

    init {
        // Load libraries on instantiation
        loadNativeLibrary()
    }

    // Load compiled C++ JNI binary modules
    private fun loadNativeLibrary() {
        try {
            System.loadLibrary("ggml-base-whisper")
            System.loadLibrary("ggml-cpu-whisper")
            System.loadLibrary("ggml-whisper")
            System.loadLibrary("whisper")
            System.loadLibrary("whisper_jni")
            isNativeLoaded = true
            Log.i(TAG, "whisper.cpp JNI native library loaded successfully.")
        } catch (e: UnsatisfiedLinkError) {
            Log.w(TAG, "Native whisper library not found. Running in simulation mode: ${e.message}")
            isNativeLoaded = false
        } catch (e: Exception) {
            Log.e(TAG, "Error loading native whisper library: ${e.message}")
            isNativeLoaded = false
        }
    }

    // Copy model file from assets to local app storage and initialize context
    fun initialize(modelFileName: String = "ggml-tiny.bin"): Boolean {
        if (!isNativeLoaded) return false
        if (whisperContextAddress != 0L) return true

        try {
            val modelFile = File(context.filesDir, modelFileName)
            if (!modelFile.exists()) {
                val assetsList = context.assets.list("") ?: emptyArray()
                if (assetsList.contains(modelFileName)) {
                    context.assets.open(modelFileName).use { input ->
                        modelFile.outputStream().use { output ->
                            input.copyTo(output)
                        }
                    }
                    Log.i(TAG, "Model file $modelFileName copied to internal storage.")
                } else {
                    Log.w(TAG, "Whisper model file $modelFileName not found.")
                    return false
                }
            }

            // Call native JNI method passing absolute model path and store pointer address
            whisperContextAddress = initContext(modelFile.absolutePath)
            val success = whisperContextAddress != 0L
            Log.i(TAG, "Whisper model initialized status: $success")
            return success
        } catch (e: Exception) {
            Log.e(TAG, "Error initializing whisper context: ${e.message}")
            return false
        }
    }

    // Transcribe audio FloatArray to text transcript using JNI context pointer
    fun transcribeAudio(audioData: FloatArray): String {
        if (!isNativeLoaded || whisperContextAddress == 0L) {
            Log.w(TAG, "Whisper is not initialized. Cannot transcribe native audio.")
            return ""
        }

        return try {
            // Call native C++ transcribe function
            val transcript = transcribe(whisperContextAddress, audioData)
            Log.i(TAG, "Audio transcribed: '$transcript'")
            transcript
        } catch (e: Exception) {
            Log.e(TAG, "Error during native whisper transcription: ${e.message}")
            ""
        }
    }

    // Release JNI C++ memory context pointers
    fun release() {
        if (whisperContextAddress != 0L) {
            try {
                freeContext(whisperContextAddress)
                whisperContextAddress = 0L
                Log.i(TAG, "Whisper context freed.")
            } catch (e: Exception) {
                Log.e(TAG, "Error freeing whisper context: ${e.message}")
            }
        }
    }

    // --- Native whisper.cpp JNI Interface Declarations ---
    private external fun initContext(modelPath: String): Long
    private external fun transcribe(contextAddress: Long, audioData: FloatArray): String
    private external fun freeContext(contextAddress: Long)
}
