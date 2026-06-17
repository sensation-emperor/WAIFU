package com.example.waifuphone.audio

// Import AudioAttributes setting usage and content type parameters
import android.media.AudioAttributes
// Import AudioFormat mapping channel masks and bit resolutions
import android.media.AudioFormat
// Import AudioManager controlling system volumes and speakerphone routing
import android.media.AudioManager
// Import AudioTrack streaming PCM chunks directly to speaker hardware
import android.media.AudioTrack
// Import Log library
import android.util.Log
// Import Coroutine library elements
import kotlinx.coroutines.*
// Import Channel queues passing chunks thread-safely
import kotlinx.coroutines.channels.Channel
// Import MutableStateFlow representing dynamic reactive player states
import kotlinx.coroutines.flow.MutableStateFlow
// Import StateFlow representing read-only properties
import kotlinx.coroutines.flow.StateFlow
// Import asStateFlow casting helper
import kotlinx.coroutines.flow.asStateFlow

// Enum representing the active state of the audio player
enum class PlayerState {
    IDLE, PLAYING, INTERRUPTED, FINISHED
}

// Class definition managing raw PCM streaming and Speakerphone routing
class AudioTrackPlayer(private val audioManager: AudioManager? = null) {
    // Log tag string identifier
    private val TAG = "AudioTrackPlayer"
    // Audio playback sample rate (16000Hz)
    private val sampleRate = 16000
    // Playback in mono channel configuration
    private val channelConfig = AudioFormat.CHANNEL_OUT_MONO
    // Playback in 16-bit PCM resolution
    private val audioFormat = AudioFormat.ENCODING_PCM_16BIT

    // Queue passing audio chunks thread-safely using unlimited capacity Channel
    @Volatile private var audioQueue: Channel<ByteArray> = Channel(Channel.UNLIMITED)
    // Volatile reference to system AudioTrack
    @Volatile private var audioTrack: AudioTrack? = null
    // Volatile reference to active playback Coroutine job
    @Volatile private var playbackJob: Job? = null

    // Coroutine Scope executing player tasks thread-safely on Dispatchers.IO with SupervisorJob
    private val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    // Flag managing active playback loop status
    @Volatile private var isPlaying = false
    // Callback closure executed when audio finishes playing naturally
    var onPlaybackFinished: (() -> Unit)? = null

    // Mutable state flow tracking PlayerState status
    private val _playerState = MutableStateFlow(PlayerState.IDLE)
    // Expose read-only player state flow
    val playerState: StateFlow<PlayerState> = _playerState.asStateFlow()

    // Start player pipeline launching playback coroutine loop
    fun start() {
        // Skip execution if player loop is active
        if (isPlaying) return

        isPlaying = true
        _playerState.value = PlayerState.IDLE

        // Route speaker output to communication mode (improves echo cancellation)
        audioManager?.mode = AudioManager.MODE_IN_COMMUNICATION
        // Force audio routing to the loudspeaker instead of default earpiece
        audioManager?.isSpeakerphoneOn = true

        Log.i(TAG, "AudioTrackPlayer pipeline starting.")

        // Launch consumer coroutine playing queued audio chunks sequentially
        playbackJob = scope.launch {
            var audioTrackLocal: AudioTrack? = null
            var totalFramesWritten = 0L

            try {
                // Consume chunks from queue channel
                for (audioData in audioQueue) {
                    // Break loop if stop request occurs
                    if (!isPlaying) break

                    // Empty array represents end-of-stream sentinel packet
                    if (audioData.isEmpty()) {
                        // Calculate remaining playback time based on frames written and head positions
                        audioTrackLocal?.let { track ->
                            val headPos = (track.playbackHeadPosition.toLong() and 0xFFFFFFFFL)
                            val remaining = totalFramesWritten - headPos
                            if (remaining > 0) {
                                // Dynamic delay calculation letting final frames drain out
                                val drainMs = (remaining * 1000L / sampleRate).coerceAtMost(3000L) + 200L
                                delay(drainMs)
                            }
                        }

                        // Reset frame count
                        totalFramesWritten = 0L
                        // Set state to finished
                        _playerState.value = PlayerState.FINISHED
                        // Invoke callback on UI main thread
                        withContext(Dispatchers.Main) {
                            onPlaybackFinished?.invoke()
                        }
                        // Reset player state to IDLE
                        delay(200)
                        if (_playerState.value == PlayerState.FINISHED) {
                            _playerState.value = PlayerState.IDLE
                        }
                        continue
                    }

                    // Lazily build and start AudioTrack instance when first chunk arrives
                    if (audioTrackLocal == null) {
                        audioTrackLocal = buildAudioTrack()
                        if (audioTrackLocal == null) {
                            Log.e(TAG, "Failed to create AudioTrack — dropping chunk")
                            continue
                        }
                        this@AudioTrackPlayer.audioTrack = audioTrackLocal
                        Log.i(TAG, "AudioTrack created on first chunk.")
                        _playerState.value = PlayerState.PLAYING
                    }

                    try {
                        // Write raw PCM audio chunk to AudioTrack hardware buffer
                        val result = audioTrackLocal.write(audioData, 0, audioData.size)
                        // Trigger play status if track is in stopped/paused state
                        if (audioTrackLocal.playState != AudioTrack.PLAYSTATE_PLAYING) {
                            audioTrackLocal.play()
                        }
                        // Track frame write results and handle dead objects
                        when {
                            result > 0  -> totalFramesWritten += result / 2  // Convert bytes to 16-bit frames
                            result == AudioTrack.ERROR_INVALID_OPERATION ->
                                Log.e(TAG, "AudioTrack.write: ERROR_INVALID_OPERATION")
                            result == AudioTrack.ERROR_BAD_VALUE ->
                                Log.e(TAG, "AudioTrack.write: ERROR_BAD_VALUE")
                            result == AudioTrack.ERROR_DEAD_OBJECT -> {
                                Log.e(TAG, "AudioTrack.write: ERROR_DEAD_OBJECT — recreating")
                                audioTrackLocal.release()
                                audioTrackLocal = buildAudioTrack()
                                this@AudioTrackPlayer.audioTrack = audioTrackLocal
                                audioTrackLocal?.play()
                            }
                        }
                    } catch (e: Exception) {
                        Log.e(TAG, "Exception writing to AudioTrack: ${e.message}")
                    }
                }
            } catch (e: CancellationException) {
                Log.d(TAG, "Playback job cancelled.")
            } catch (e: Exception) {
                Log.e(TAG, "Unexpected error in playback loop: ${e.message}")
            } finally {
                // Safely release AudioTrack resources in finally block
                audioTrackLocal?.let {
                    try { it.stop() } catch (_: Exception) {}
                    try { it.release() } catch (_: Exception) {}
                }
                this@AudioTrackPlayer.audioTrack = null
                Log.i(TAG, "Playback loop exited, AudioTrack released.")
            }
        }
    }

    // Queue a new PCM chunk to the player channel
    fun playRawChunk(chunk: ByteArray) {
        if (!isPlaying) {
            start()
        }
        val queue = audioQueue
        if (!queue.isClosedForSend) {
            val result = queue.trySend(chunk)
            if (result.isFailure) {
                Log.w(TAG, "Audio chunk dropped — channel closed or full.")
            }
        }
    }

    // Stop playback immediately, cancel active coroutine jobs, and release AudioTrack instances
    fun stop() {
        if (!isPlaying && _playerState.value == PlayerState.IDLE) return

        val wasPlaying = isPlaying
        isPlaying = false

        // Cancel consumer coroutine job
        playbackJob?.cancel()
        playbackJob = null

        // Swap in a fresh queue channel before cancelling to avoid race conditions
        val oldQueue = audioQueue
        audioQueue = Channel(Channel.UNLIMITED)
        oldQueue.cancel()

        // Release system AudioTrack resources
        try {
            audioTrack?.pause()
            audioTrack?.flush()
            audioTrack?.stop()
            audioTrack?.release()
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping AudioTrack: ${e.message}")
        }
        audioTrack = null

        // Update player state
        _playerState.value = if (wasPlaying) PlayerState.INTERRUPTED else PlayerState.IDLE

        if (wasPlaying) {
            scope.launch {
                delay(300)
                if (_playerState.value == PlayerState.INTERRUPTED) {
                    _playerState.value = PlayerState.IDLE
                }
            }
        }
        Log.i(TAG, "AudioTrackPlayer stopped.")
    }

    // Builder method configuring AudioTrack instances with VOICE_COMMUNICATION features
    private fun buildAudioTrack(): AudioTrack? {
        return try {
            val minBuf = AudioTrack.getMinBufferSize(sampleRate, channelConfig, audioFormat)
            if (minBuf == AudioTrack.ERROR_BAD_VALUE || minBuf == AudioTrack.ERROR) {
                Log.e(TAG, "getMinBufferSize failed: $minBuf")
                return null
            }
            val bufSize = maxOf(minBuf * 4, sampleRate * 2 * 1)

            val track = AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(audioFormat)
                        .setSampleRate(sampleRate)
                        .setChannelMask(channelConfig)
                        .build()
                )
                .setBufferSizeInBytes(bufSize)
                .setTransferMode(AudioTrack.MODE_STREAM)
                .build()

            if (track.state != AudioTrack.STATE_INITIALIZED) {
                Log.e(TAG, "AudioTrack not initialized: state=${track.state}")
                track.release()
                return null
            }
            track
        } catch (e: Exception) {
            Log.e(TAG, "Exception building AudioTrack: ${e.message}")
            null
        }
    }
}
