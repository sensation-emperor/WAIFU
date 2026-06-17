package com.example.waifuphone.vision

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.util.Log
import androidx.annotation.OptIn
import androidx.camera.core.ExperimentalGetImage
import androidx.camera.core.ImageProxy
import com.google.mediapipe.framework.image.BitmapImageBuilder
import com.google.mediapipe.framework.image.MPImage
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.vision.core.RunningMode
import com.google.mediapipe.tasks.vision.facelandmarker.FaceLandmarker
import com.google.mediapipe.tasks.vision.facelandmarker.FaceLandmarkerResult
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarker
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarkerResult
import com.google.mediapipe.tasks.components.containers.NormalizedLandmark
import java.io.File

data class VisionContext(
    val facePresent: Boolean,
    val userPresent: Boolean,
    val expression: String,
    val pose: String,
    val activity: String,
    val faceConfidence: Float = 0f,
    val poseConfidence: Float = 0f,
    val expressionConfidence: Float = 0f,
    val lastSeenTimestamp: Long = 0L,
    val jpegBase64: String? = null
)

// Processes camera image frames to compute face landmarks, expressions, and user pose status
class VisionProcessor(private val context: Context) {
    private val TAG = "VisionProcessor"
    
    private var faceLandmarker: FaceLandmarker? = null
    private var poseLandmarker: PoseLandmarker? = null
    private var lastJpegTime = 0L

    var latestResult: VisionContext = VisionContext(
        facePresent = false,
        userPresent = false,
        expression = "neutral",
        pose = "sitting",
        activity = "idle",
        faceConfidence = 0f,
        poseConfidence = 0f,
        expressionConfidence = 0f,
        lastSeenTimestamp = 0L,
        jpegBase64 = null
    )
        private set

    init {
        initializeMediaPipe()
    }

    // Initialize Face and Pose Landmarker models from assets
    private fun initializeMediaPipe() {
        try {
            val assetsList = context.assets.list("") ?: emptyArray()
            val faceModelExists = assetsList.contains("face_landmarker.task")
            val poseModelExists = assetsList.contains("pose_landmarker.task")

            if (!faceModelExists || !poseModelExists) {
                Log.e(TAG, "MediaPipe models (face_landmarker.task, pose_landmarker.task) not found in assets.")
                throw RuntimeException("MediaPipe models missing from assets! Cannot start vision processor.")
            }

            val baseOptionsFace = BaseOptions.builder()
                .setModelAssetPath("face_landmarker.task")
                .build()

            val optionsFace = FaceLandmarker.FaceLandmarkerOptions.builder()
                .setBaseOptions(baseOptionsFace)
                .setMinFaceDetectionConfidence(0.5f)
                .setMinTrackingConfidence(0.5f)
                .setRunningMode(RunningMode.IMAGE)
                .build()

            faceLandmarker = FaceLandmarker.createFromOptions(context, optionsFace)

            val baseOptionsPose = BaseOptions.builder()
                .setModelAssetPath("pose_landmarker.task")
                .build()

            val optionsPose = PoseLandmarker.PoseLandmarkerOptions.builder()
                .setBaseOptions(baseOptionsPose)
                .setMinPoseDetectionConfidence(0.5f)
                .setMinTrackingConfidence(0.5f)
                .setRunningMode(RunningMode.IMAGE)
                .build()

            poseLandmarker = PoseLandmarker.createFromOptions(context, optionsPose)
            Log.i(TAG, "MediaPipe Face and Pose Landmarkers initialized successfully.")
        } catch (e: Exception) {
            Log.e(TAG, "Error initializing MediaPipe: ${e.message}")
            throw RuntimeException("Failed to initialize MediaPipe", e)
        }
    }

    @OptIn(ExperimentalGetImage::class)
    // Process raw camera frames, converting and throttling for local VLM descriptives
    fun processFrame(imageProxy: ImageProxy, vlmEnabled: Boolean = false) {
        try {
            val bitmap = imageProxyToBitmap(imageProxy)
            if (bitmap != null) {
                val mpImage = BitmapImageBuilder(bitmap).build()
                runInference(mpImage)
                
                if (vlmEnabled) {
                    val currentTime = System.currentTimeMillis()
                    if (currentTime - lastJpegTime > 15000) { // Throttle 15 seconds
                        lastJpegTime = currentTime
                        
                        // Resize to low resolution (320x240) to save bandwidth
                        val ratio = Math.min(320f / bitmap.width, 240f / bitmap.height)
                        val scaledWidth = Math.round(ratio * bitmap.width)
                        val scaledHeight = Math.round(ratio * bitmap.height)
                        val scaledBitmap = Bitmap.createScaledBitmap(bitmap, scaledWidth, scaledHeight, true)
                        
                        val baos = java.io.ByteArrayOutputStream()
                        scaledBitmap.compress(Bitmap.CompressFormat.JPEG, 60, baos)
                        val imageBytes = baos.toByteArray()
                        val base64 = android.util.Base64.encodeToString(imageBytes, android.util.Base64.NO_WRAP)
                        
                        latestResult = latestResult.copy(jpegBase64 = base64)
                    }
                } else {
                    latestResult = latestResult.copy(jpegBase64 = null)
                }
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error processing frame: ${e.message}")
        } finally {
            imageProxy.close()
        }
    }

    private fun runInference(mpImage: MPImage) {
        var facePresent = false
        var userPresent = false
        var expression = "neutral"
        var pose = "sitting"
        var activity = "idle"
        
        var faceConfidence = 0.0f
        var poseConfidence = 0.0f
        var expressionConfidence = 0.0f
        var lastSeenTimestamp = latestResult.lastSeenTimestamp

        // 1. Run Face Landmarker
        faceLandmarker?.let { landmarker ->
            val result = landmarker.detect(mpImage)
            if (result.faceLandmarks().isNotEmpty()) {
                facePresent = true
                userPresent = true
                faceConfidence = 1.0f
                lastSeenTimestamp = System.currentTimeMillis()
                
                // Extract expression and confidence using blendshapes
                val blendshapes = result.faceBlendshapes()
                if (blendshapes.isPresent && blendshapes.get().isNotEmpty()) {
                    val shapes = blendshapes.get()[0]
                    val smileLeft = shapes.find { it.categoryName() == "mouthSmileLeft" }?.score() ?: 0f
                    val smileRight = shapes.find { it.categoryName() == "mouthSmileRight" }?.score() ?: 0f
                    val browDownLeft = shapes.find { it.categoryName() == "browDownLeft" }?.score() ?: 0f
                    val eyeBlinkLeft = shapes.find { it.categoryName() == "eyeBlinkLeft" }?.score() ?: 0f
                    val eyeLookDownLeft = shapes.find { it.categoryName() == "eyeLookDownLeft" }?.score() ?: 0f
                    val eyeLookDownRight = shapes.find { it.categoryName() == "eyeLookDownRight" }?.score() ?: 0f
                    val jawOpen = shapes.find { it.categoryName() == "jawOpen" }?.score() ?: 0f
                    
                    val smile = (smileLeft + smileRight) / 2f
                    val lookDown = (eyeLookDownLeft + eyeLookDownRight) / 2f

                    expression = when {
                        smile > 0.4f -> "happy"
                        browDownLeft > 0.4f -> "confused"
                        eyeBlinkLeft > 0.8f -> "wink"
                        else -> "neutral"
                    }
                    
                    expressionConfidence = Math.max(smile, Math.max(browDownLeft, eyeBlinkLeft))
                    
                    // Determine sub-activities based on facial details
                    if (jawOpen > 0.2f) {
                        activity = "speaking"
                    } else if (lookDown > 0.4f) {
                        activity = "looking at phone"
                    }
                }
            }
        }

        // 2. Run Pose Landmarker
        poseLandmarker?.let { landmarker ->
            val result = landmarker.detect(mpImage)
            val landmarksList = result.landmarks().firstOrNull()
            if (landmarksList != null && landmarksList.isNotEmpty()) {
                userPresent = true
                lastSeenTimestamp = System.currentTimeMillis()
                
                // Compute pose confidence as average landmark visibility
                var visSum = 0f
                var visCount = 0
                for (lm in landmarksList) {
                    try {
                        val vis = lm.visibility()
                        if (vis is java.util.Optional<*>) {
                            if (vis.isPresent) {
                                visSum += (vis.get() as Number).toFloat()
                                visCount++
                            }
                        } else if (vis is Number) {
                            visSum += vis.toFloat()
                            visCount++
                        }
                    } catch (e: Exception) {
                        // ignore
                    }
                }
                poseConfidence = if (visCount > 0) visSum / visCount else 1.0f
                
                pose = analyzePose(landmarksList)
                
                // Heuristic for focused (e.g. coding posture at desk)
                if (activity == "idle") {
                    val leftWristY = landmarksList.getOrNull(15)?.y() ?: 0f
                    val rightWristY = landmarksList.getOrNull(16)?.y() ?: 0f
                    val shoulderY = landmarksList.getOrNull(11)?.y() ?: 0f
                    
                    activity = if (leftWristY > shoulderY && rightWristY > shoulderY) {
                        "focused"
                    } else {
                        "idle"
                    }
                }
            }
        }
        
        if (!facePresent && !userPresent && (System.currentTimeMillis() - lastSeenTimestamp > 120000L)) {
            activity = "away"
        }

        latestResult = VisionContext(
            facePresent = facePresent,
            userPresent = userPresent,
            expression = expression,
            pose = pose,
            activity = activity,
            faceConfidence = faceConfidence,
            poseConfidence = poseConfidence,
            expressionConfidence = expressionConfidence,
            lastSeenTimestamp = lastSeenTimestamp,
            jpegBase64 = latestResult.jpegBase64
        )
    }

    private fun analyzePose(landmarks: List<NormalizedLandmark>): String {
        try {
            val hipY = landmarks.getOrNull(23)?.y() ?: 0f
            val shoulderY = landmarks.getOrNull(11)?.y() ?: 0f
            val torsoHeight = hipY - shoulderY
            return if (torsoHeight > 0.4f) "standing" else "sitting"
        } catch (e: Exception) {
            return "sitting"
        }
    }

    private fun imageProxyToBitmap(imageProxy: ImageProxy): Bitmap? {
        if (imageProxy.format == android.graphics.PixelFormat.RGBA_8888) {
            val buffer = imageProxy.planes[0].buffer
            val bitmap = Bitmap.createBitmap(imageProxy.width, imageProxy.height, Bitmap.Config.ARGB_8888)
            buffer.rewind()
            bitmap.copyPixelsFromBuffer(buffer)
            
            val rotationDegrees = imageProxy.imageInfo.rotationDegrees
            if (rotationDegrees != 0) {
                val matrix = Matrix()
                matrix.postRotate(rotationDegrees.toFloat())
                return Bitmap.createBitmap(bitmap, 0, 0, bitmap.width, bitmap.height, matrix, true)
            }
            return bitmap
        }
        return null
    }
}
