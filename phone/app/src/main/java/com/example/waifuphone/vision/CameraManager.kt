package com.example.waifuphone.vision

// Import Context class
import android.content.Context
// Import log helpers
import android.util.Log
// Import experimental camera annotations
import androidx.annotation.OptIn
// Import experimental image getters
import androidx.camera.core.ExperimentalGetImage
// Import ImageAnalysis use case analyzing camera frames
import androidx.camera.core.ImageAnalysis
// Import ImageProxy containing frame references
import androidx.camera.core.ImageProxy
// Import ProcessCameraProvider binding lifecycle to CameraX
import androidx.camera.lifecycle.ProcessCameraProvider
// Import ContextCompat accessing main threads execution
import androidx.core.content.ContextCompat
// Import LifecycleOwner matching Compose view scopes
import androidx.lifecycle.LifecycleOwner
// Import ExecutorService executing frame processing in background
import java.util.concurrent.ExecutorService
// Import Executors launching single thread executors pool
import java.util.concurrent.Executors

// Class definition configuring and binding CameraX selfie analysis pipeline
class CameraManager(
    private val context: Context,
    private val lifecycleOwner: LifecycleOwner,
    private val onFrameAnalyzed: (ImageProxy) -> Unit
) {
    // Log tag identifier
    private val TAG = "CameraManager"
    // Single background thread executing frame analysis sequentially
    private var cameraExecutor: ExecutorService = Executors.newSingleThreadExecutor()
    // Track timestamps of last analyzed frames
    private var lastAnalysisTimestamp = 0L
    // Frame throttle (max 1 frame per second) to conserve CPU
    private val minAnalysisIntervalMs = 1000L

    // Initialize CameraX provider and bind ImageAnalysis to device lifecycle
    fun startCamera() {
        val cameraProviderFuture = ProcessCameraProvider.getInstance(context)
        cameraProviderFuture.addListener({
            try {
                val cameraProvider = cameraProviderFuture.get()

                // Configure ImageAnalysis parameters (RGBA format and keep latest frame)
                val imageAnalysis = ImageAnalysis.Builder()
                    .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                    .build()

                // Register frame analyzer callback
                imageAnalysis.setAnalyzer(cameraExecutor) { imageProxy ->
                    val currentTimestamp = System.currentTimeMillis()
                    // Apply frame rate throttling
                    if (currentTimestamp - lastAnalysisTimestamp >= minAnalysisIntervalMs) {
                        lastAnalysisTimestamp = currentTimestamp
                        onFrameAnalyzed(imageProxy)
                    } else {
                        // Close frame reference instantly if throttled
                        imageProxy.close()
                    }
                }

                // Choose front selfie camera
                val cameraSelector = androidx.camera.core.CameraSelector.DEFAULT_FRONT_CAMERA

                cameraProvider.unbindAll()
                // Bind ImageAnalysis use case
                cameraProvider.bindToLifecycle(
                    lifecycleOwner,
                    cameraSelector,
                    imageAnalysis
                )
                Log.i(TAG, "CameraX background image analysis started successfully.")
            } catch (e: Exception) {
                Log.e(TAG, "Failed to bind CameraX use cases: ${e.message}")
            }
        }, ContextCompat.getMainExecutor(context))
    }

    // Shutdown execution threads when camera stops
    fun stopCamera() {
        cameraExecutor.shutdown()
    }
}
