package com.example.waifuphone.ui.main

import android.app.Application
import android.app.ActivityManager
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.util.Log
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.viewModelScope
import com.example.waifuphone.audio.AudioTrackPlayer
import com.example.waifuphone.audio.PlayerState
import com.example.waifuphone.audio.SpeechRecognizerManager
import com.example.waifuphone.audio.WhisperSTT
import com.example.waifuphone.audio.AudioRecorder
import kotlinx.coroutines.withContext
import com.example.waifuphone.network.ConnectionState
import com.example.waifuphone.network.WebSocketManager
import com.example.waifuphone.sensors.SensorReader
import com.example.waifuphone.services.WaifuNotificationListener
import com.example.waifuphone.vision.CameraManager
import com.example.waifuphone.vision.VisionProcessor
import com.google.gson.Gson
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.util.Date
import java.util.concurrent.atomic.AtomicBoolean

enum class InteractionMode {
    PUSH_TO_TALK, AUTO_LISTEN, CONTINUOUS
}

enum class MicState {
    IDLE, LISTENING, SPEECH_DETECTED, TRANSCRIBING, SENDING, WAITING_FOR_RESPONSE, SPEAKING
}

// Core ViewModel managing application state flows, audio streams, and background loops
class MainScreenViewModel(application: Application) : AndroidViewModel(application) {
    private val TAG = "MainScreenViewModel"
    private val gson = Gson()
    
    val webSocketManager = WebSocketManager()
    val sensorReader = SensorReader(application)

    // Audio and Vision Processors
    val audioTrackPlayer = AudioTrackPlayer(application.getSystemService(Context.AUDIO_SERVICE) as android.media.AudioManager)
    val whisperStt = WhisperSTT(application)
    val visionProcessor = VisionProcessor(application)
    private var cameraManager: CameraManager? = null
    
    private val prefs = application.getSharedPreferences("waifu_prefs", Context.MODE_PRIVATE)
    
    var savedIpAddress: String
        get() = prefs.getString("laptop_ip", "") ?: ""
        set(value) = prefs.edit().putString("laptop_ip", value).apply()

    var interactionMode by mutableStateOf(InteractionMode.AUTO_LISTEN)
    var micStateEnum by mutableStateOf(MicState.IDLE)
    
    // Latency metrics state
    var latencyTranscriptMs by mutableStateOf(0L)
    var latencyLlmMs by mutableStateOf(0L)
    var latencyTtsMs by mutableStateOf(0L)
    var latencyTotalMs by mutableStateOf(0L)
    
    var aecCalibratedThreshold by mutableStateOf(1500.0)

    private val _selectedPersonality = mutableStateOf("tsundere")
    var selectedPersonality: String
        get() = _selectedPersonality.value
        set(value) {
            _selectedPersonality.value = value
            prefs.edit().putString("selected_personality", value).apply()
        }

    var isWhisperActive by mutableStateOf(false)
        private set

    var isCameraTrackingEnabled by mutableStateOf(true)
    var isVlmEnabled by mutableStateOf(false)

    // Latency measurement helper
    private var lastSpeechSentTime = 0L
    private var isFirstAudioChunkForStream = AtomicBoolean(false)

    private val audioRecorder = AudioRecorder(
        onRecordingFinished = { samples ->
            viewModelScope.launch(Dispatchers.Default) {
                val speechStop = System.currentTimeMillis()
                transcriptionProgressText = "Transcribing..."
                micStateEnum = MicState.TRANSCRIBING
                
                val transcript = whisperStt.transcribeAudio(samples)
                val transcriptStop = System.currentTimeMillis()
                latencyTranscriptMs = transcriptStop - speechStop
                
                withContext(Dispatchers.Main) {
                    if (transcript.trim().isNotEmpty()) {
                        transcriptionProgressText = "Speech sent: '$transcript'"
                        micStateEnum = MicState.SENDING
                        lastSpeechSentTime = System.currentTimeMillis()
                        isFirstAudioChunkForStream.set(true)
                        
                        sendSpeechCommand(transcript)
                        micStateEnum = MicState.WAITING_FOR_RESPONSE
                    } else {
                        transcriptionProgressText = "No speech detected"
                        micStateEnum = MicState.IDLE
                        isRecordingMic = false
                        if (interactionMode == InteractionMode.CONTINUOUS && connectionState.value == ConnectionState.CONNECTED) {
                            delay(1000)
                            startMicrophoneRecording()
                        }
                    }
                }
            }
        },
        onBargeIn = {
            viewModelScope.launch {
                Log.i(TAG, "Barge-in detected via AudioRecorder!")
                audioTrackPlayer.stop()
                sendInterruptCommand()
                delay(300)
                if (interactionMode != InteractionMode.PUSH_TO_TALK) {
                    startMicrophoneRecording()
                } else {
                    micStateEnum = MicState.IDLE
                    isRecordingMic = false
                }
            }
        },
        onSpeechDetected = {
            micStateEnum = MicState.SPEECH_DETECTED
        }
    )

    // UI state flows
    val connectionState = webSocketManager.connectionState
    val lastCommand = webSocketManager.lastCommand

    // Simulated/Real States for Heartbeat context
    var userPresent by mutableStateOf(true)
    var facePresent by mutableStateOf(true)
    var simulatedExpression by mutableStateOf("neutral")
    var simulatedPose by mutableStateOf("sitting")
    var simulatedActivity by mutableStateOf("coding")

    var isRecordingMic by mutableStateOf(false)
        private set

    var transcriptionProgressText by mutableStateOf("")
        private set

    private var heartbeatJob: Job? = null

    private val speechRecognizerManager = SpeechRecognizerManager(
        context = application,
        onResults = { transcript ->
            viewModelScope.launch {
                val speechStop = System.currentTimeMillis()
                latencyTranscriptMs = System.currentTimeMillis() - speechStop // System STT is immediate
                
                if (transcript.trim().isNotEmpty()) {
                    transcriptionProgressText = "Speech sent: '$transcript'"
                    micStateEnum = MicState.SENDING
                    lastSpeechSentTime = System.currentTimeMillis()
                    isFirstAudioChunkForStream.set(true)
                    
                    sendSpeechCommand(transcript)
                    micStateEnum = MicState.WAITING_FOR_RESPONSE
                } else {
                    transcriptionProgressText = "No speech detected"
                    micStateEnum = MicState.IDLE
                    isRecordingMic = false
                    if (interactionMode == InteractionMode.CONTINUOUS && connectionState.value == ConnectionState.CONNECTED) {
                        delay(1000)
                        startMicrophoneRecording()
                    }
                }
            }
        },
        onError = { errorMsg ->
            viewModelScope.launch {
                transcriptionProgressText = "Error: $errorMsg"
                isRecordingMic = false
                micStateEnum = MicState.IDLE
                delay(3000)
                transcriptionProgressText = ""
            }
        },
        onPartialResults = { partialTranscript ->
            if (partialTranscript.trim().isNotEmpty()) {
                transcriptionProgressText = "Listening: $partialTranscript"
            }
        }
    )

    init {
        // Setup preferences
        val modeSaved = prefs.getString("interaction_mode", InteractionMode.AUTO_LISTEN.name) ?: InteractionMode.AUTO_LISTEN.name
        interactionMode = InteractionMode.valueOf(modeSaved)
        aecCalibratedThreshold = prefs.getFloat("aec_threshold", 1500f).toDouble()
        audioRecorder.aecThreshold = aecCalibratedThreshold
        _selectedPersonality.value = prefs.getString("selected_personality", "tsundere") ?: "tsundere"

        // Setup binary audio receiver callback
        webSocketManager.onBinaryMessageReceived = { audioChunk ->
            if (audioChunk.isEmpty()) {
                // Empty array is the sentinel indicating the stream has ended
                // Signal the player that this stream is done
                audioTrackPlayer.playRawChunk(ByteArray(0))
            } else {
                // Normal audio chunk
                if (isFirstAudioChunkForStream.compareAndSet(true, false)) {
                    val now = System.currentTimeMillis()
                    // latencyLlmMs = time from speech sent until first audio chunk arrives (TTFT + TTS generation)
                    latencyLlmMs = now - lastSpeechSentTime
                    // TTS stream delay is a separate measurement; we don't have a separate LLM-done signal,
                    // so set it to a placeholder (0 means "not separately measured")
                    latencyTtsMs = 0L
                    latencyTotalMs = now - lastSpeechSentTime
                    Log.i(TAG, "Latency Metrics - TTFT+TTS: ${latencyLlmMs}ms, Total: ${latencyTotalMs}ms")
                }
                audioTrackPlayer.playRawChunk(audioChunk)
                // Start barge-in listening if not already recording
                if (!isRecordingMic && connectionState.value == ConnectionState.CONNECTED
                    && interactionMode != InteractionMode.PUSH_TO_TALK) {
                    audioRecorder.isBargeInMode = true
                    startMicrophoneRecording()
                }
            }
        }

        // Monitor player state to update mic state and handle speech continuous loops
        viewModelScope.launch {
            audioTrackPlayer.playerState.collect { state ->
                when (state) {
                    PlayerState.PLAYING -> {
                        micStateEnum = MicState.SPEAKING
                        audioRecorder.isBargeInMode = true
                    }
                    PlayerState.FINISHED -> {
                        audioRecorder.isBargeInMode = false
                        if (connectionState.value == ConnectionState.CONNECTED) {
                            if (interactionMode != InteractionMode.PUSH_TO_TALK) {
                                delay(300) // 300ms delay to prevent picking up ending audio echo
                                if (!isRecordingMic) {
                                    startMicrophoneRecording()
                                }
                            } else {
                                micStateEnum = MicState.IDLE
                                isRecordingMic = false
                            }
                        } else {
                            micStateEnum = MicState.IDLE
                            isRecordingMic = false
                        }
                    }
                    PlayerState.INTERRUPTED -> {
                        audioRecorder.isBargeInMode = false
                        micStateEnum = MicState.IDLE
                        isRecordingMic = false
                    }
                    PlayerState.IDLE -> {
                        if (micStateEnum == MicState.SPEAKING) {
                            micStateEnum = MicState.IDLE
                        }
                    }
                }
            }
        }

        // Monitor connection state to start/stop the heartbeat loop
        viewModelScope.launch {
            connectionState.collect { state ->
                if (state == ConnectionState.CONNECTED) {
                    audioTrackPlayer.start()
                    startHeartbeatLoop()
                } else {
                    stopHeartbeatLoop()
                    audioTrackPlayer.stop()
                    micStateEnum = MicState.IDLE
                    isRecordingMic = false
                }
            }
        }

        // Initialize local whisper.cpp engine
        viewModelScope.launch(Dispatchers.IO) {
            isWhisperActive = whisperStt.initialize("ggml-tiny.bin")
            Log.i(TAG, "Local Whisper initialization completed. Active: $isWhisperActive")
        }

        // Wire Notification Listener
        WaifuNotificationListener.notificationCallback = { title, text, packageName ->
            if (connectionState.value == ConnectionState.CONNECTED) {
                val payload = mapOf(
                    "type" to "notification",
                    "version" to "1.0",
                    "msg_id" to java.util.UUID.randomUUID().toString(),
                    "title" to title,
                    "text" to text,
                    "package_name" to packageName,
                    "timestamp" to System.currentTimeMillis()
                )
                webSocketManager.sendMessage(gson.toJson(payload))
            }
        }

        // Auto-connect to laptop orchestrator server on launch
        viewModelScope.launch(Dispatchers.IO) {
            val lastIp = savedIpAddress
            if (lastIp.isNotEmpty()) {
                Log.i(TAG, "Auto-connecting to saved laptop server at $lastIp")
                connectToServer(lastIp)
            } else {
                Log.i(TAG, "No saved IP address, waiting for manual connection.")
            }
        }
    }

    fun changeInteractionMode(mode: InteractionMode) {
        interactionMode = mode
        prefs.edit().putString("interaction_mode", mode.name).apply()
        Log.i(TAG, "Interaction mode changed to: ${mode.name}")
        
        // Reset mic state
        if (isRecordingMic) {
            toggleMicrophoneRecording()
        }
    }

    fun calibrateAec() {
        viewModelScope.launch {
            transcriptionProgressText = "Calibrating AEC... Please keep quiet."
            delay(1000)
            
            // Generate 1-second 440Hz sine wave calibration data
            val calData = ByteArray(16000 * 2) 
            for (i in 0 until 16000) {
                val angle = 2.0 * Math.PI * i * 440.0 / 16000.0
                val value = (Math.sin(angle) * 16384.0).toInt().toShort()
                calData[i * 2] = (value.toInt() and 0xFF).toByte()
                calData[i * 2 + 1] = ((value.toInt() shr 8) and 0xFF).toByte()
            }
            
            val samplesList = mutableListOf<Double>()
            val calibrationJob = viewModelScope.launch(Dispatchers.IO) {
                val minSize = AudioRecord.getMinBufferSize(16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
                val recorder = AudioRecord(
                    MediaRecorder.AudioSource.MIC, 
                    16000, 
                    AudioFormat.CHANNEL_IN_MONO, 
                    AudioFormat.ENCODING_PCM_16BIT, 
                    minSize * 2
                )
                val buf = ShortArray(minSize)
                recorder.startRecording()
                val stopTime = System.currentTimeMillis() + 1500
                while (System.currentTimeMillis() < stopTime) {
                    val read = recorder.read(buf, 0, buf.size)
                    if (read > 0) {
                        var sum = 0.0
                        for (i in 0 until read) {
                            sum += buf[i].toDouble() * buf[i].toDouble()
                        }
                        val rms = Math.sqrt(sum / read)
                        samplesList.add(rms)
                    }
                }
                recorder.stop()
                recorder.release()
            }
            
            // Play sine sound
            audioTrackPlayer.playRawChunk(calData)
            audioTrackPlayer.playRawChunk(ByteArray(0)) // Sentinel
            
            calibrationJob.join()
            
            val peakRms = samplesList.maxOrNull() ?: 1000.0
            aecCalibratedThreshold = Math.max(1500.0, peakRms * 1.25)
            audioRecorder.aecThreshold = aecCalibratedThreshold
            
            // Save to prefs
            prefs.edit().putFloat("aec_threshold", aecCalibratedThreshold.toFloat()).apply()
            
            transcriptionProgressText = "Calibration Success! Threshold: ${aecCalibratedThreshold.toInt()}"
            delay(3000)
            transcriptionProgressText = ""
        }
    }

    // Initialize selfie camera and register face/pose classification callback
    fun initializeCamera(lifecycleOwner: LifecycleOwner) {
        viewModelScope.launch {
            try {
                var lastUserDetectedTime = System.currentTimeMillis()
                var lastProcessedFrameTime = 0L
                val presenceTimeoutMs = 120000L // 2 minutes presence timeout
                
                cameraManager = CameraManager(getApplication(), lifecycleOwner) { imageProxy ->
                    val now = System.currentTimeMillis()
                    val frameThrottleMs = if (userPresent) 0L else 1500L // Slow speed detection (1.5s) if user is away

                    if (isCameraTrackingEnabled && (now - lastProcessedFrameTime >= frameThrottleMs)) {
                        lastProcessedFrameTime = now
                        visionProcessor.processFrame(imageProxy, isVlmEnabled)
                        val result = visionProcessor.latestResult
                        
                        facePresent = result.facePresent
                        if (result.userPresent) {
                            lastUserDetectedTime = now
                            userPresent = true
                            simulatedExpression = result.expression
                            simulatedPose = result.pose
                            simulatedActivity = result.activity
                        } else {
                            if (now - lastUserDetectedTime > presenceTimeoutMs) {
                                userPresent = false
                            }
                        }
                    } else {
                        imageProxy.close()
                    }
                }
                cameraManager?.startCamera()
            } catch (e: Exception) {
                Log.e(TAG, "Failed to initialize CameraX: ${e.message}")
            }
        }
    }

    // Trigger voice recognition using local Whisper or system fallback STT
    fun startMicrophoneRecording() {
        if (isRecordingMic) return
        isRecordingMic = true
        micStateEnum = MicState.LISTENING
        if (isWhisperActive) {
            transcriptionProgressText = "Listening (Local Whisper)..."
            audioRecorder.startRecording()
        } else {
            transcriptionProgressText = "Listening (System STT)..."
            speechRecognizerManager.startListening()
        }
    }

    fun toggleMicrophoneRecording() {
        if (isWhisperActive) {
            if (isRecordingMic) {
                isRecordingMic = false
                micStateEnum = MicState.IDLE
                audioRecorder.stopRecording()
            } else {
                isRecordingMic = true
                micStateEnum = MicState.LISTENING
                transcriptionProgressText = "Listening (Local Whisper)..."
                audioRecorder.startRecording()
            }
        } else {
            if (isRecordingMic) {
                isRecordingMic = false
                micStateEnum = MicState.IDLE
                speechRecognizerManager.stopListening()
            } else {
                isRecordingMic = true
                micStateEnum = MicState.LISTENING
                transcriptionProgressText = "Listening (System STT)..."
                speechRecognizerManager.startListening()
            }
        }
    }

    fun optimizeMemory() {
        try {
            val context = getApplication<Application>()
            val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
            val runningAppProcesses = am.runningAppProcesses
            if (runningAppProcesses != null) {
                for (processInfo in runningAppProcesses) {
                    if (processInfo.pkgList != null && processInfo.processName != context.packageName) {
                        for (pkg in processInfo.pkgList) {
                            Log.i("MainScreenViewModel", "Killing background package to release RAM: $pkg")
                            am.killBackgroundProcesses(pkg)
                        }
                    }
                }
            }
            transcriptionProgressText = "RAM optimized: Background processes purged!"
            viewModelScope.launch {
                delay(3000)
                transcriptionProgressText = ""
            }
        } catch (e: Exception) {
            Log.e("MainScreenViewModel", "Failed to kill background processes: ${e.message}")
        }
    }

    fun connectToServer(ip: String) {
        webSocketManager.connect(ip)
    }

    fun disconnectFromServer() {
        webSocketManager.disconnect()
    }

    fun sendInterruptCommand() {
        viewModelScope.launch {
            val payload = mapOf(
                "type" to "interrupt",
                "version" to "1.0",
                "msg_id" to java.util.UUID.randomUUID().toString(),
                "timestamp" to System.currentTimeMillis()
            )
            val json = gson.toJson(payload)
            webSocketManager.sendMessage(json)
        }
    }

    fun sendSpeechCommand(transcript: String) {
        viewModelScope.launch {
            val payload = mapOf(
                "type" to "speech",
                "version" to "1.0",
                "msg_id" to java.util.UUID.randomUUID().toString(),
                "transcript" to transcript,
                "user_present" to userPresent,
                "expression" to (if (isCameraTrackingEnabled) visionProcessor.latestResult.expression else simulatedExpression),
                "activity" to if (micStateEnum == MicState.SPEAKING) "speaking" else (if (isCameraTrackingEnabled) visionProcessor.latestResult.activity else simulatedActivity),
                "personality" to selectedPersonality,
                "timestamp" to System.currentTimeMillis()
            )
            val json = gson.toJson(payload)
            webSocketManager.sendMessage(json)
        }
    }

    private fun startHeartbeatLoop() {
        stopHeartbeatLoop() // Ensure clean state
        heartbeatJob = viewModelScope.launch {
            Log.i(TAG, "Starting heartbeat nagging loop.")
            while (true) {
                try {
                    sendHeartbeat()
                } catch (e: Exception) {
                    Log.e(TAG, "Error sending heartbeat: ${e.message}")
                }
                delay(5000) // Send every 5 seconds
            }
        }
    }

    private fun stopHeartbeatLoop() {
        heartbeatJob?.cancel()
        heartbeatJob = null
        Log.i(TAG, "Stopped heartbeat nagging loop.")
    }

    private fun sendHeartbeat() {
        val result = visionProcessor.latestResult
        val payload = mapOf(
            "type" to "heartbeat",
            "version" to "1.0",
            "msg_id" to java.util.UUID.randomUUID().toString(),
            "user_present" to userPresent,
            "face_present" to facePresent,
            "expression" to (if (isCameraTrackingEnabled) result.expression else simulatedExpression),
            "pose" to (if (isCameraTrackingEnabled) result.pose else simulatedPose),
            "activity" to (if (isCameraTrackingEnabled) result.activity else simulatedActivity),
            "light" to sensorReader.getLightDescription(),
            "mic_state" to micStateEnum.name.lowercase(),
            "timestamp" to System.currentTimeMillis(),
            "personality" to selectedPersonality,
            "face_confidence" to (if (isCameraTrackingEnabled) result.faceConfidence else 0f),
            "pose_confidence" to (if (isCameraTrackingEnabled) result.poseConfidence else 0f),
            "expression_confidence" to (if (isCameraTrackingEnabled) result.expressionConfidence else 0f),
            "camera_frame" to result.jpegBase64
        )
        val json = gson.toJson(payload)
        webSocketManager.sendMessage(json)
    }

    override fun onCleared() {
        super.onCleared()
        sensorReader.stopListening()
        cameraManager?.stopCamera()
        speechRecognizerManager.destroy()
        audioTrackPlayer.stop()
        webSocketManager.disconnect()
    }
}
