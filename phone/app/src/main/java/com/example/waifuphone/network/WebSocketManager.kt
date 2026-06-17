package com.example.waifuphone.network

// Import log helpers
import android.util.Log
// Import Gson serialization/deserialization helper
import com.google.gson.Gson
// Import Coroutine scope elements
import kotlinx.coroutines.*
// Import MutableStateFlow representing reactive network states
import kotlinx.coroutines.flow.MutableStateFlow
// Import StateFlow representing read-only state values
import kotlinx.coroutines.flow.StateFlow
// Import asStateFlow casting helper
import kotlinx.coroutines.flow.asStateFlow
// Import OkHttpClient classes managing WebSockets
import okhttp3.*
// Import ByteBuffer to process binary payloads
import java.nio.ByteBuffer
// Import TimeUnit to define network timeouts
import java.util.concurrent.TimeUnit

// Enum mapping connection state values
enum class ConnectionState {
    DISCONNECTED, CONNECTING, CONNECTED
}

// Data class validation schemas mapping Command responses
data class CommandResponse(
    val type: String = "command",
    val emotion: String = "neutral",
    val voice_style: String = "gentle",
    val eye_anim: String = "normal_look",
    val text: String = ""
)

// Data class mapping Envelope parameters
data class MessageEnvelope(
    val type: String = "",
    val version: String = "1.0",
    val response_id: String? = null,
    val stream_id: Int? = null,
    val message: String? = null
)

// Class definition managing WebSocket network sessions
class WebSocketManager {
    // Log tag string identifier
    private val TAG = "WebSocketManager"
    // Configure OkHttpClient instance with ping intervals to maintain socket open status
    private val client = OkHttpClient.Builder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .writeTimeout(10, TimeUnit.SECONDS)
        .pingInterval(15, TimeUnit.SECONDS)
        .build()

    // Volatile reference to open WebSocket instance
    private var webSocket: WebSocket? = null
    private val gson = Gson()
    // Background execution coroutines scope
    private val scope = CoroutineScope(Dispatchers.IO)

    // Flow tracking connection state values
    private val _connectionState = MutableStateFlow(ConnectionState.DISCONNECTED)
    val connectionState: StateFlow<ConnectionState> = _connectionState.asStateFlow()

    // Flow tracking last command response
    private val _lastCommand = MutableStateFlow<CommandResponse?>(null)
    val lastCommand: StateFlow<CommandResponse?> = _lastCommand.asStateFlow()

    // Callback closure invoked when binary audio chunks are received
    var onBinaryMessageReceived: ((ByteArray) -> Unit)? = null

    private var savedIp: String = ""
    private var savedPort: Int = 8765
    private var shouldReconnect = false
    private var reconnectAttempts = 0
    
    // Store active audio stream index volatilely
    @Volatile
    private var activeStreamId = -1
    
    // Track timestamp of last message frame received
    @Volatile
    private var lastMessageTime = 0L
    // Background job executing socket timeout check
    private var timeoutJob: Job? = null

    // Open connection connection to server socket asynchronously
    fun connect(ipAddress: String, port: Int = 8765) {
        val cleanIp = ipAddress.trim()
        if (cleanIp.isEmpty()) return
        
        savedIp = cleanIp
        savedPort = port
        val url = "ws://$cleanIp:$port"
        Log.i(TAG, "Connecting to $url")
        shouldReconnect = true
        
        _connectionState.value = ConnectionState.CONNECTING
        
        val request = Request.Builder().url(url).build()
        // Instantiate WebSocket session using listener callbacks
        webSocket = client.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                Log.i(TAG, "WebSocket connection opened successfully.")
                _connectionState.value = ConnectionState.CONNECTED
                reconnectAttempts = 0
                lastMessageTime = System.currentTimeMillis()
                
                // Send handshake payload
                val helloMsg = mapOf(
                    "type" to "hello",
                    "version" to "1.0",
                    "client_id" to "android_phone",
                    "timestamp" to System.currentTimeMillis()
                )
                sendMessage(gson.toJson(helloMsg))
                
                // Start timeout checking thread
                startTimeoutMonitor()
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                lastMessageTime = System.currentTimeMillis()
                Log.d(TAG, "Received message: $text")
                try {
                    val envelope = gson.fromJson(text, MessageEnvelope::class.java)
                    when (envelope.type) {
                        "command" -> {
                            val command = gson.fromJson(text, CommandResponse::class.java)
                            _lastCommand.value = command
                        }
                        "audio_start" -> {
                            val streamId = envelope.stream_id ?: -1
                            activeStreamId = streamId
                            Log.i(TAG, "Audio stream started: $streamId")
                        }
                        "audio_end" -> {
                            val streamId = envelope.stream_id ?: -1
                            if (streamId == activeStreamId) {
                                Log.i(TAG, "Audio stream finished: $streamId. Sending sentinel.")
                                // Send empty array sentinel indicating end of stream
                                onBinaryMessageReceived?.invoke(ByteArray(0))
                            }
                        }
                        "error" -> {
                            Log.e(TAG, "Protocol error received from server: ${envelope.message}")
                        }
                        "health" -> {
                            Log.d(TAG, "Health check update received.")
                        }
                        else -> {
                            Log.w(TAG, "Unknown message type received: ${envelope.type}")
                        }
                    }
                } catch (e: Exception) {
                    Log.e(TAG, "Error parsing message: ${e.message}")
                }
            }

            override fun onMessage(webSocket: WebSocket, bytes: okio.ByteString) {
                lastMessageTime = System.currentTimeMillis()
                val byteData = bytes.toByteArray()
                if (byteData.size >= 4) {
                    val buffer = ByteBuffer.wrap(byteData)
                    // Extract big-endian 4-byte stream ID header
                    val streamId = buffer.int
                    val pcmData = ByteArray(buffer.remaining())
                    buffer.get(pcmData)
                    
                    // Route binary data only if it matches active stream ID
                    if (streamId == activeStreamId) {
                        onBinaryMessageReceived?.invoke(pcmData)
                    } else {
                        Log.d(TAG, "Discarding binary chunk from stale stream $streamId")
                    }
                }
            }

            override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                Log.i(TAG, "WebSocket closing: $code / $reason")
                _connectionState.value = ConnectionState.DISCONNECTED
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                Log.i(TAG, "WebSocket closed: $code / $reason")
                _connectionState.value = ConnectionState.DISCONNECTED
                stopTimeoutMonitor()
                triggerReconnect()
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                Log.e(TAG, "WebSocket failure: ${t.message}")
                _connectionState.value = ConnectionState.DISCONNECTED
                stopTimeoutMonitor()
                triggerReconnect()
            }
        })
    }

    // Close active socket connection manually
    fun disconnect() {
        shouldReconnect = false
        stopTimeoutMonitor()
        webSocket?.close(1000, "User disconnected")
        webSocket = null
        _connectionState.value = ConnectionState.DISCONNECTED
        Log.i(TAG, "Disconnected manually.")
    }

    // Send text payload down the WebSocket
    fun sendMessage(jsonMessage: String): Boolean {
        return if (_connectionState.value == ConnectionState.CONNECTED) {
            webSocket?.send(jsonMessage) == true
        } else {
            Log.w(TAG, "Cannot send message. WebSocket is not connected.")
            false
        }
    }

    // Start monitoring connection timeouts (pings heartbeat)
    private fun startTimeoutMonitor() {
        timeoutJob?.cancel()
        timeoutJob = scope.launch {
            while (connectionState.value == ConnectionState.CONNECTED) {
                delay(2000)
                // Trigger disconnect if no messages arrive within 15 seconds
                if (System.currentTimeMillis() - lastMessageTime > 15000) {
                    Log.w(TAG, "No response from server for 15s. Heartbeat timeout!")
                    webSocket?.close(1001, "Heartbeat Timeout")
                    break
                }
            }
        }
    }

    private fun stopTimeoutMonitor() {
        timeoutJob?.cancel()
        timeoutJob = null
    }

    // Run connection backoff reconnect loop if disconnected unexpectedly
    private fun triggerReconnect() {
        if (!shouldReconnect) return
        scope.launch {
            // Apply exponential backoff delay based on retry count
            val backoffDelay = when {
                reconnectAttempts == 0 -> 2000L
                reconnectAttempts == 1 -> 5000L
                reconnectAttempts == 2 -> 10000L
                reconnectAttempts == 3 -> 20000L
                else -> 30000L
            }
            reconnectAttempts++
            Log.i(TAG, "Reconnect attempt #$reconnectAttempts in ${backoffDelay / 1000}s...")
            delay(backoffDelay)
            if (shouldReconnect && _connectionState.value == ConnectionState.DISCONNECTED) {
                connect(savedIp, savedPort)
            }
        }
    }
}
