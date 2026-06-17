package com.example.waifuphone.audio

// Import annotation suppressing missing permission warnings in code editor
import android.annotation.SuppressLint
// Import AudioFormat defining channel and encoding properties
import android.media.AudioFormat
// Import AudioRecord to record raw PCM data from microphone
import android.media.AudioRecord
// Import MediaRecorder exposing input audio sources
import android.media.MediaRecorder
// Import AcousticEchoCanceler to cancel speaker leakage sound
import android.media.audiofx.AcousticEchoCanceler
// Import NoiseSuppressor to clean voice records
import android.media.audiofx.NoiseSuppressor
// Import Log utility to output debug tags
import android.util.Log
// Import Coroutine scope components for background recording loop execution
import kotlinx.coroutines.*
// Import ByteArrayOutputStream to accumulate raw bytes in memory
import java.io.ByteArrayOutputStream

// Class definition capturing microphone audio and identifying barge-in events
class AudioRecorder(
    private val onRecordingFinished: (FloatArray) -> Unit,
    private val onBargeIn: (() -> Unit)? = null,
    private val onSpeechDetected: (() -> Unit)? = null
) {
    // Log tag string identifier
    private val TAG = "AudioRecorder"
    // Audio capture sample rate matching Whisper models (16000Hz)
    private val sampleRate = 16000
    // Record in mono channel
    private val channelConfig = AudioFormat.CHANNEL_IN_MONO
    // Record in 16-bit resolution
    private val audioFormat = AudioFormat.ENCODING_PCM_16BIT
    
    // Volatile reference to system AudioRecord instance
    private var audioRecord: AudioRecord? = null
    // Flag managing loop activity status
    private var isRecording = false
    // Reference to background coroutine job
    private var recordingJob: Job? = null
    
    // Bug Fix: Added + SupervisorJob() so a coroutine crash doesn't permanently cancel this scope
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
    
    // Flag showing barge-in mode status (true when Waifu speaks)
    var isBargeInMode = false
    // Calibrated AEC threshold preventing speaker output leakage from triggering barge-in
    var aecThreshold: Double = 1500.0

    // Start recording from microphone asynchronously in background coroutine
    @SuppressLint("MissingPermission")
    fun startRecording() {
        // Skip execution if recorder is already active
        if (isRecording) return

        // Compute minimal required system buffer size
        val bufferSize = AudioRecord.getMinBufferSize(sampleRate, channelConfig, audioFormat)
        if (bufferSize == AudioRecord.ERROR_BAD_VALUE) {
            Log.e(TAG, "Invalid AudioRecord parameters.")
            return
        }

        try {
            // Instantiate hardware AudioRecord connection
            audioRecord = AudioRecord(
                MediaRecorder.AudioSource.VOICE_COMMUNICATION, // Better for echo cancellation
                sampleRate,
                channelConfig,
                audioFormat,
                bufferSize * 2
            )

            // Verify if initialization succeeded
            if (audioRecord?.state != AudioRecord.STATE_INITIALIZED) {
                Log.e(TAG, "AudioRecord initialization failed.")
                return
            }

            // Attempt enabling system-level echo cancellation and noise suppression
            try {
                if (AcousticEchoCanceler.isAvailable()) {
                    val aec = AcousticEchoCanceler.create(audioRecord!!.audioSessionId)
                    aec?.enabled = true
                }
                if (NoiseSuppressor.isAvailable()) {
                    val ns = NoiseSuppressor.create(audioRecord!!.audioSessionId)
                    ns?.enabled = true
                }
            } catch (e: Exception) {
                Log.w(TAG, "Failed to init AcousticEchoCanceler: ${e.message}")
            }

            // Start hardware recording
            audioRecord?.startRecording()
            isRecording = true
            Log.i(TAG, "Audio recording started.")

            // Launch recording loop coroutine
            recordingJob = scope.launch {
                try {
                    val readBuffer = ShortArray(bufferSize)
                    val outputStream = ByteArrayOutputStream()

                    var hasSpoken = false
                    var consecutiveSpeechFrames = 0
                    val recordingStartTime = System.currentTimeMillis()
                    var lastSpeechTimestamp = recordingStartTime
                    val silenceTimeoutMs = 1500L
                    val noSpeechTimeoutMs = 5000L
                    val maxRecordingMs = 15000L
                    var noiseFloor = 30000.0

                    // Keep reading while recording flag is active
                    while (isRecording) {
                        // Read shorts chunk from system buffer
                        val readResult = audioRecord?.read(readBuffer, 0, readBuffer.size) ?: 0
                        if (readResult > 0) {
                            var sum = 0.0
                            for (i in 0 until readResult) {
                                val value = readBuffer[i]
                                // Write short integer as 2 little-endian bytes
                                outputStream.write(value.toInt() and 0xFF)
                                outputStream.write((value.toInt() shr 8) and 0xFF)
                                
                                val sample = value.toDouble()
                                // Accumulate squared values to compute RMS volume
                                sum += sample * sample
                            }
                            
                            // Compute Root Mean Square (RMS) volume
                            val rms = Math.sqrt(sum / readResult)
                            val now = System.currentTimeMillis()

                            // Update local dynamic noise floor
                            if (rms < noiseFloor && rms > 10.0) {
                                noiseFloor = rms
                            }
                            
                            // Determine threshold level based on current mode
                            val currentThreshold = if (isBargeInMode) {
                                aecThreshold
                            } else {
                                kotlin.math.max(1500.0, noiseFloor * 2.5)
                            }

                            // Trigger speech detection if volume exceeds threshold
                            if (rms > currentThreshold) {
                                consecutiveSpeechFrames++
                                // Require 3 consecutive frames to avoid noise spikes
                                if (consecutiveSpeechFrames >= 3) {
                                    if (!hasSpoken) {
                                        hasSpoken = true
                                        Log.d(TAG, "Speech detected (RMS: $rms, Threshold: $currentThreshold)")
                                        withContext(Dispatchers.Main) {
                                            onSpeechDetected?.invoke()
                                        }
                                        // Stop recording immediately if barge-in triggers during playback
                                        if (isBargeInMode) {
                                            Log.i(TAG, "Barge-in triggered! Stopping early.")
                                            withContext(Dispatchers.Main) {
                                                onBargeIn?.invoke()
                                            }
                                            isRecording = false
                                            break
                                        }
                                    }
                                    lastSpeechTimestamp = now
                                }
                            } else {
                                consecutiveSpeechFrames = 0
                            }

                            // Auto-stop conditions
                            if (now - recordingStartTime > maxRecordingMs) {
                                Log.i(TAG, "Maximum recording duration reached.")
                                isRecording = false
                            } else if (hasSpoken) {
                                if (now - lastSpeechTimestamp > silenceTimeoutMs) {
                                    Log.i(TAG, "Silence timeout reached.")
                                    isRecording = false
                                }
                            } else {
                                if (now - lastSpeechTimestamp > noSpeechTimeoutMs) {
                                    Log.i(TAG, "No speech timeout reached.")
                                    isRecording = false
                                }
                            }
                        } else if (readResult < 0) {
                            Log.e(TAG, "Error reading audio: $readResult")
                            break
                        }
                    }

                    // Convert accumulated bytes back to float values (-1.0 to 1.0) for Whisper input
                    val bytes = outputStream.toByteArray()
                    val shortsCount = bytes.size / 2
                    val floats = FloatArray(shortsCount)
                    
                    for (i in 0 until shortsCount) {
                        val low = bytes[i * 2].toInt() and 0xFF
                        val high = bytes[i * 2 + 1].toInt()
                        val shortVal = ((high shl 8) or low).toShort()
                        floats[i] = shortVal.toFloat() / 32768.0f
                    }

                    // Invoke success callback passing FloatArray
                    withContext(Dispatchers.Main) {
                        onRecordingFinished(floats)
                    }
                } catch (e: Exception) {
                    Log.e(TAG, "Error during recording loop: ${e.message}")
                } finally {
                    // Release AudioRecord components cleanly
                    try {
                        audioRecord?.stop()
                        audioRecord?.release()
                    } catch (e: Exception) {
                        Log.e(TAG, "Error releasing AudioRecord: ${e.message}")
                    }
                    audioRecord = null
                    isRecording = false
                }
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error during recording setup: ${e.message}")
        }
    }

    // Stop recording manually
    fun stopRecording() {
        if (!isRecording) return
        isRecording = false
        try {
            audioRecord?.stop()
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping AudioRecord: ${e.message}")
        }
        Log.i(TAG, "Audio recording stop requested.")
    }
}
