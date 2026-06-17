package com.example.waifuphone.ui

import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.random.Random

enum class WaifuEmotion {
    NEUTRAL, SOFT_HAPPY, CURIOUS, SLEEPING, CONFUSED, GASP
}

@Composable
// Render dynamic, animated eyes Canvas based on custom expressions
@Composable
fun WaifuEyesView(
    emotion: WaifuEmotion,
    eyeAnimCommand: String,
    modifier: Modifier = Modifier
) {
    // Animation targets based on emotion
    var leftEyeOpenTarget by remember { mutableFloatStateOf(1f) }
    var rightEyeOpenTarget by remember { mutableFloatStateOf(1f) }
    var gazeXTarget by remember { mutableFloatStateOf(0f) }
    var gazeYTarget by remember { mutableFloatStateOf(0f) }
    var browYOffsetTarget by remember { mutableFloatStateOf(0f) }
    var pupilScaleTarget by remember { mutableFloatStateOf(1f) }
    var isHappyTarget by remember { mutableStateOf(false) }

    var isHeartTarget by remember { mutableStateOf(false) }
    var isStarTarget by remember { mutableStateOf(false) }
    var isDizzyTarget by remember { mutableStateOf(false) }
    var tiltAngleTarget by remember { mutableFloatStateOf(0f) }
    var browAngleLeftTarget by remember { mutableFloatStateOf(0f) }
    var browAngleRightTarget by remember { mutableFloatStateOf(0f) }

    var internalBlink by remember { mutableStateOf(false) }

    LaunchedEffect(emotion, eyeAnimCommand) {
        isHappyTarget = false
        isHeartTarget = false
        isStarTarget = false
        isDizzyTarget = false
        tiltAngleTarget = 0f
        browAngleLeftTarget = 0f
        browAngleRightTarget = 0f
        pupilScaleTarget = 1f
        browYOffsetTarget = 0f
        
        when (emotion) {
            WaifuEmotion.NEUTRAL -> {
                leftEyeOpenTarget = 1f
                rightEyeOpenTarget = 1f
                gazeXTarget = 0f
                gazeYTarget = 0f
            }
            WaifuEmotion.SOFT_HAPPY -> {
                leftEyeOpenTarget = 0f
                rightEyeOpenTarget = 0f
                isHappyTarget = true
                gazeYTarget = 0.1f
            }
            WaifuEmotion.CURIOUS -> {
                leftEyeOpenTarget = 1.1f
                rightEyeOpenTarget = 1.1f
                pupilScaleTarget = 1.15f
                gazeYTarget = -0.15f
                browYOffsetTarget = -5f
            }
            WaifuEmotion.SLEEPING -> {
                leftEyeOpenTarget = 0f
                rightEyeOpenTarget = 0f
                browYOffsetTarget = 10f
            }
            WaifuEmotion.CONFUSED -> {
                leftEyeOpenTarget = 1f
                rightEyeOpenTarget = 0.6f
                pupilScaleTarget = 0.9f
                gazeXTarget = -0.2f
                gazeYTarget = -0.1f
            }
            WaifuEmotion.GASP -> {
                leftEyeOpenTarget = 1.3f
                rightEyeOpenTarget = 1.3f
                pupilScaleTarget = 0.6f
                browYOffsetTarget = -12f
            }
        }

        when (eyeAnimCommand) {
            "sleep" -> {
                leftEyeOpenTarget = 0f
                rightEyeOpenTarget = 0f
                browYOffsetTarget = 10f
            }
            "tilt" -> {
                tiltAngleTarget = 12f
            }
            "happy_squint" -> {
                leftEyeOpenTarget = 0.4f
                rightEyeOpenTarget = 0.4f
                browYOffsetTarget = 3f
                isHappyTarget = true
            }
            "surprised_wide" -> {
                leftEyeOpenTarget = 1.4f
                rightEyeOpenTarget = 1.4f
                pupilScaleTarget = 0.65f
                browYOffsetTarget = -15f
            }
            "angry_glare" -> {
                leftEyeOpenTarget = 0.6f
                rightEyeOpenTarget = 0.6f
                browYOffsetTarget = 8f
                browAngleLeftTarget = 15f
                browAngleRightTarget = -15f
            }
            "sad_droop" -> {
                leftEyeOpenTarget = 0.7f
                rightEyeOpenTarget = 0.7f
                browYOffsetTarget = 5f
                browAngleLeftTarget = -15f
                browAngleRightTarget = 15f
            }
            "wink" -> {
                leftEyeOpenTarget = 0f
                rightEyeOpenTarget = 1.1f
            }
            "heart_eyes" -> {
                isHeartTarget = true
                pupilScaleTarget = 1.2f
                leftEyeOpenTarget = 1.1f
                rightEyeOpenTarget = 1.1f
            }
            "star_eyes" -> {
                isStarTarget = true
                pupilScaleTarget = 1.2f
                leftEyeOpenTarget = 1.1f
                rightEyeOpenTarget = 1.1f
            }
            "dizzy" -> {
                isDizzyTarget = true
                leftEyeOpenTarget = 1.0f
                rightEyeOpenTarget = 1.0f
            }
            "slow_blink" -> {
                leftEyeOpenTarget = 0f
                rightEyeOpenTarget = 0f
                delay(600)
                leftEyeOpenTarget = if (emotion == WaifuEmotion.SLEEPING || emotion == WaifuEmotion.SOFT_HAPPY) 0f else 1f
                rightEyeOpenTarget = leftEyeOpenTarget
            }
            "wide_blink" -> {
                leftEyeOpenTarget = 1.3f
                rightEyeOpenTarget = 1.3f
                delay(400)
                leftEyeOpenTarget = if (emotion == WaifuEmotion.SLEEPING || emotion == WaifuEmotion.SOFT_HAPPY) 0f else 1f
                rightEyeOpenTarget = leftEyeOpenTarget
            }
        }
    }

    LaunchedEffect(emotion) {
        if (emotion != WaifuEmotion.SLEEPING && emotion != WaifuEmotion.SOFT_HAPPY) {
            while (true) {
                delay(Random.nextLong(2000, 6000))
                internalBlink = true
                delay(150)
                internalBlink = false
            }
        }
    }

    LaunchedEffect(emotion) {
        if (emotion != WaifuEmotion.SLEEPING && emotion != WaifuEmotion.SOFT_HAPPY) {
            while (true) {
                delay(Random.nextLong(3000, 7000))
                gazeXTarget = Random.nextFloat() * 0.4f - 0.2f
                gazeYTarget = Random.nextFloat() * 0.2f - 0.1f
                delay(Random.nextLong(800, 2000))
                gazeXTarget = 0f
                gazeYTarget = 0f
            }
        }
    }

    val leftEyeOpen by animateFloatAsState(
        targetValue = if (internalBlink) 0f else leftEyeOpenTarget,
        animationSpec = spring(dampingRatio = Spring.DampingRatioNoBouncy, stiffness = Spring.StiffnessMedium),
        label = "left_eye_open"
    )
    val rightEyeOpen by animateFloatAsState(
        targetValue = if (internalBlink) 0f else rightEyeOpenTarget,
        animationSpec = spring(dampingRatio = Spring.DampingRatioNoBouncy, stiffness = Spring.StiffnessMedium),
        label = "right_eye_open"
    )
    val gazeX by animateFloatAsState(targetValue = gazeXTarget, animationSpec = tween(300), label = "gaze_x")
    val gazeY by animateFloatAsState(targetValue = gazeYTarget, animationSpec = tween(300), label = "gaze_y")
    val browY by animateFloatAsState(targetValue = browYOffsetTarget, animationSpec = tween(400), label = "brow_y")
    val pupilScale by animateFloatAsState(targetValue = pupilScaleTarget, animationSpec = tween(300), label = "pupil_scale")
    val tiltAngle by animateFloatAsState(targetValue = tiltAngleTarget, animationSpec = tween(300), label = "tilt_angle")
    val browAngleLeft by animateFloatAsState(targetValue = browAngleLeftTarget, animationSpec = tween(300), label = "brow_angle_left")
    val browAngleRight by animateFloatAsState(targetValue = browAngleRightTarget, animationSpec = tween(300), label = "brow_angle_right")

    Canvas(
        modifier = modifier
            .fillMaxSize()
            .background(Color(0xFF0D001A)) // Dark purple/black bg from html
    ) {
        val viewWidth = size.width
        val viewHeight = size.height
        
        // Base coordinate system matches HTML viewBox="0 0 700 280"
        val svgWidth = 700f
        val svgHeight = 280f
        
        // Calculate uniform scale to fit height and center horizontally
        val scaleFactor = minOf(viewWidth / svgWidth, viewHeight / svgHeight) * 0.95f
        
        val offsetX = (viewWidth - (svgWidth * scaleFactor)) / 2f
        val offsetY = (viewHeight - (svgHeight * scaleFactor)) / 2f

        translate(left = offsetX, top = offsetY) {
            scale(scaleX = scaleFactor, scaleY = scaleFactor, pivot = Offset.Zero) {
                drawContext.canvas.save()
                drawContext.canvas.rotate(tiltAngle, 350f, 140f)
                
                // SVG Draw Function
                fun drawWaifuEyeSVG(isLeft: Boolean, openAmount: Float) {
                    val cx = if (isLeft) 200f else 500f
                    val cy = 140f
                    val sign = if (isLeft) 1f else -1f // Used for mirroring asymmetrical features
                    
                    // Eyebrow
                    if (isLeft) {
                        drawContext.canvas.save()
                        drawContext.canvas.rotate(browAngleLeft, 170f, 70f + browY)
                        val browPath = Path().apply {
                            moveTo(100f, 85f + browY)
                            quadraticTo(160f, 55f + browY, 240f, 70f + browY)
                        }
                        drawPath(
                            path = browPath,
                            color = Color(0xFF5A0080),
                            style = Stroke(width = 9f, cap = StrokeCap.Round),
                            alpha = 0.9f
                        )
                        drawContext.canvas.restore()
                    } else {
                        drawContext.canvas.save()
                        drawContext.canvas.rotate(browAngleRight, 530f, 70f + browY)
                        val browPath = Path().apply {
                            moveTo(460f, 70f + browY)
                            quadraticTo(540f, 55f + browY, 600f, 85f + browY)
                        }
                        drawPath(
                            path = browPath,
                            color = Color(0xFF5A0080),
                            style = Stroke(width = 9f, cap = StrokeCap.Round),
                            alpha = 0.9f
                        )
                        drawContext.canvas.restore()
                    }

                    // Eye Socket Area (Sclera)
                    val scleraPath = Path().apply {
                        addOval(Rect(left = cx - 115f, top = cy - 75f, right = cx + 115f, bottom = cy + 75f))
                    }
                    
                    // The dynamic eyelid path that acts as a clip bounds
                    val upperLidY = 65f
                    val closedY = 140f
                    val midY = upperLidY + (closedY - upperLidY) * (1f - openAmount.coerceIn(0f, 1f))
                    val ctrlY = upperLidY + (midY - upperLidY) * 0.5f

                    val eyelidClipPath = Path().apply {
                        moveTo(cx - 115f, closedY)
                        quadraticTo(cx - 55f, ctrlY, cx, midY)
                        quadraticTo(cx + 55f, ctrlY, cx + 115f, closedY)
                        quadraticTo(cx, cy + 75f, cx - 115f, closedY) // Bottom curve of eye
                    }

                    // Sclera Gradient
                    drawPath(
                        path = scleraPath,
                        brush = Brush.radialGradient(
                            colors = listOf(Color(0xFFFFF8FE), Color(0xFFF0D8F8)),
                            center = Offset(cx, cy - 28f),
                            radius = 168f
                        )
                    )

                    // Clip to Eyelid and Sclera
                    drawContext.canvas.save()
                    drawContext.canvas.clipPath(scleraPath)
                    drawContext.canvas.clipPath(eyelidClipPath)

                    // Iris positioning (Gaze)
                    val maxGazeX = 22f
                    val maxGazeY = 14f
                    val irisCenterX = cx + (gazeX * maxGazeX)
                    val irisCenterY = cy + (gazeY * maxGazeY)

                    // Iris Gradient
                    val irisRadius = 72f
                    drawCircle(
                        brush = Brush.radialGradient(
                            colors = listOf(
                                Color(0xFF0A0018),
                                Color(0xFF2D006A),
                                Color(0xFF7B2FFF),
                                Color(0xFFC060FF),
                                Color(0xFFE080FF),
                                Color(0xFFFF90E0),
                                Color(0xFFFFE0F8)
                            ),
                            center = Offset(irisCenterX, irisCenterY),
                            radius = irisRadius
                        ),
                        radius = irisRadius,
                        center = Offset(irisCenterX, irisCenterY)
                    )

                    // Limbal ring (Iris border)
                    drawCircle(
                        color = Color(0xFF1A0030),
                        radius = irisRadius,
                        center = Offset(irisCenterX, irisCenterY),
                        style = Stroke(width = 4f)
                    )

                    // Pupil
                    val pupilRad = 30f * pupilScale
                    if (isHeartTarget) {
                        val heartPath = Path().apply {
                            val size = pupilRad * 2.2f
                            val hx = irisCenterX
                            val hy = irisCenterY - size * 0.1f
                            moveTo(hx, hy)
                            cubicTo(hx - size / 2, hy - size / 2, hx - size, hy + size / 3, hx, hy + size * 0.8f)
                            cubicTo(hx + size, hy + size / 3, hx + size / 2, hy - size / 2, hx, hy)
                            close()
                        }
                        drawPath(
                            path = heartPath,
                            brush = Brush.radialGradient(
                                colors = listOf(Color(0xFFFF3366), Color(0xFFFF0066), Color(0xFF800033)),
                                center = Offset(irisCenterX, irisCenterY),
                                radius = pupilRad * 1.5f
                            )
                        )
                    } else if (isStarTarget) {
                        val starPath = Path().apply {
                            val rOuter = pupilRad * 1.3f
                            val rInner = pupilRad * 0.5f
                            val points = 5
                            val doublePoints = points * 2
                            for (i in 0 until doublePoints) {
                                val r = if (i % 2 == 0) rOuter else rInner
                                val angle = i * Math.PI / points - Math.PI / 2.0
                                val x = irisCenterX + (r * Math.cos(angle)).toFloat()
                                val y = irisCenterY + (r * Math.sin(angle)).toFloat()
                                if (i == 0) {
                                    moveTo(x, y)
                                } else {
                                    lineTo(x, y)
                                }
                            }
                            close()
                        }
                        drawPath(
                            path = starPath,
                            brush = Brush.radialGradient(
                                colors = listOf(Color(0xFFFFE060), Color(0xFFFFCC00), Color(0xFFD09000)),
                                center = Offset(irisCenterX, irisCenterY),
                                radius = pupilRad * 1.5f
                            )
                        )
                    } else if (isDizzyTarget) {
                        drawCircle(
                            color = Color(0xFF08000F),
                            radius = pupilRad,
                            center = Offset(irisCenterX, irisCenterY)
                        )
                        val spiralPath = Path().apply {
                            val loops = 3
                            val points = 60
                            for (i in 0..points) {
                                val theta = (i.toFloat() / points) * loops * 2.0 * Math.PI
                                val r = (i.toFloat() / points) * pupilRad
                                val x = irisCenterX + (r * Math.cos(theta)).toFloat()
                                val y = irisCenterY + (r * Math.sin(theta)).toFloat()
                                if (i == 0) {
                                    moveTo(x, y)
                                } else {
                                    lineTo(x, y)
                                }
                            }
                        }
                        drawPath(
                            path = spiralPath,
                            color = Color(0xFF00FFCC),
                            style = Stroke(width = 3f),
                            alpha = 0.9f
                        )
                    } else {
                        drawCircle(
                            brush = Brush.radialGradient(
                                colors = listOf(Color(0xFF1A0028), Color(0xFF08000F), Color(0xFF000000)),
                                center = Offset(irisCenterX - pupilRad*0.2f, irisCenterY - pupilRad*0.2f),
                                radius = pupilRad * 1.5f
                            ),
                            radius = pupilRad,
                            center = Offset(irisCenterX, irisCenterY)
                        )
                    }

                    // Pupil reflection
                    drawCircle(
                        color = Color.White.copy(alpha = 0.12f),
                        radius = 8f,
                        center = Offset(irisCenterX - 5f, irisCenterY - 10f)
                    )

                    // Highlights
                    drawCircle(
                        brush = Brush.radialGradient(
                            colors = listOf(Color.White, Color(0x99F0C8FF), Color.Transparent),
                            center = Offset(irisCenterX - 22f, irisCenterY - 20f),
                            radius = 35f
                        ),
                        radius = 22f,
                        center = Offset(irisCenterX - 22f, irisCenterY - 20f),
                        alpha = 0.95f
                    )
                    
                    drawCircle(
                        color = Color(0xD9FFFFFF),
                        radius = 10f,
                        center = Offset(irisCenterX + 22f, irisCenterY - 25f)
                    )
                    
                    drawCircle(
                        color = Color(0x80FFFFFF),
                        radius = 5f,
                        center = Offset(irisCenterX - 15f, irisCenterY + 18f)
                    )

                    // Inner Iris Shimmer
                    drawCircle(
                        color = Color(0x40C864FF),
                        radius = 50f,
                        center = Offset(irisCenterX, irisCenterY),
                        style = Stroke(width = 6f)
                    )

                    // Upper lid shadow overlay
                    drawRect(
                        brush = Brush.verticalGradient(
                            colors = listOf(Color(0x8C3C0064), Color.Transparent),
                            startY = 65f,
                            endY = 145f
                        ),
                        topLeft = Offset(cx - 115f, 65f),
                        size = Size(230f, 80f)
                    )

                    drawContext.canvas.restore()

                    // Upper Eyelid Cover (The part that covers the eye when closing)
                    if (openAmount < 0.99f) {
                        val coverPath = Path().apply {
                            moveTo(cx - 115f, 140f)
                            quadraticTo(cx - 55f, 68f, cx, 65f)
                            quadraticTo(cx + 55f, 68f, cx + 115f, 140f)
                            // Draw back through the dynamic eyelid to fill the top
                            quadraticTo(cx + 55f, ctrlY, cx, midY)
                            quadraticTo(cx - 55f, ctrlY, cx - 115f, 140f)
                        }
                        drawPath(coverPath, Color(0xFF0D001A))
                    }

                    // Eyelid Top Line (Lashes base line)
                    val lidLine = Path().apply {
                        moveTo(cx - 115f, 140f)
                        quadraticTo(cx - 55f, ctrlY, cx, midY)
                        quadraticTo(cx + 55f, ctrlY, cx + 115f, 140f)
                    }
                    drawPath(
                        path = lidLine,
                        color = Color(0xFF1A0030),
                        style = Stroke(width = 4.5f, cap = StrokeCap.Round),
                        alpha = openAmount.coerceIn(0.2f, 1f)
                    )

                    // Bottom eyelid line
                    val botLid = Path().apply {
                        moveTo(cx - 115f, 140f)
                        quadraticTo(cx, 215f, cx + 115f, 140f)
                    }
                    drawPath(
                        path = botLid,
                        color = Color(0xFF2A0050),
                        style = Stroke(width = 2.5f, cap = StrokeCap.Round),
                        alpha = 0.6f
                    )

                    // Simple Eyelashes based on HTML points (shifted by Y difference of eyelid)
                    val yShift = midY - 65f // Offset based on how closed the eye is
                    val lashAlpha = openAmount.coerceIn(0f, 1f)
                    
                    if (isLeft) {
                        drawLine(Color(0xFF1A0030), Offset(105f, 120f+yShift*0.8f), Offset(88f, 96f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(122f, 104f+yShift*0.8f), Offset(108f, 78f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(143f, 92f+yShift*0.8f), Offset(133f, 64f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(166f, 83f+yShift*0.8f), Offset(160f, 54f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(190f, 78f+yShift*0.8f), Offset(187f, 48f+yShift), 3.0f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(214f, 78f+yShift*0.8f), Offset(214f, 48f+yShift), 3.0f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(237f, 82f+yShift*0.8f), Offset(241f, 52f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(259f, 90f+yShift*0.8f), Offset(267f, 61f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(279f, 102f+yShift*0.8f), Offset(292f, 75f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(296f, 118f+yShift*0.8f), Offset(314f, 96f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                    } else {
                        drawLine(Color(0xFF1A0030), Offset(405f, 120f+yShift*0.8f), Offset(388f, 96f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(422f, 104f+yShift*0.8f), Offset(408f, 78f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(443f, 92f+yShift*0.8f), Offset(433f, 64f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(466f, 83f+yShift*0.8f), Offset(460f, 54f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(490f, 78f+yShift*0.8f), Offset(487f, 48f+yShift), 3.0f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(514f, 78f+yShift*0.8f), Offset(514f, 48f+yShift), 3.0f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(537f, 82f+yShift*0.8f), Offset(541f, 52f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(559f, 90f+yShift*0.8f), Offset(567f, 61f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(579f, 102f+yShift*0.8f), Offset(592f, 75f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                        drawLine(Color(0xFF1A0030), Offset(596f, 118f+yShift*0.8f), Offset(614f, 96f+yShift), 3.5f, StrokeCap.Round, alpha = lashAlpha)
                    }

                    // Happy star eyes override
                    if (isHappyTarget) {
                        val starPath = Path().apply {
                            if (isLeft) {
                                moveTo(200f, 108f)
                                lineTo(207f, 128f); lineTo(228f, 128f)
                                lineTo(212f, 140f); lineTo(219f, 162f)
                                lineTo(200f, 150f); lineTo(181f, 162f)
                                lineTo(188f, 140f); lineTo(172f, 128f)
                                lineTo(193f, 128f); close()
                            } else {
                                moveTo(500f, 108f)
                                lineTo(507f, 128f); lineTo(528f, 128f)
                                lineTo(512f, 140f); lineTo(519f, 162f)
                                lineTo(500f, 150f); lineTo(481f, 162f)
                                lineTo(488f, 140f); lineTo(472f, 128f)
                                lineTo(493f, 128f); close()
                            }
                        }
                        drawPath(starPath, Color(0xFFFFE060), alpha = 0.95f)
                    }
                }

                drawWaifuEyeSVG(isLeft = true, openAmount = leftEyeOpen)
                drawWaifuEyeSVG(isLeft = false, openAmount = rightEyeOpen)
                
                // Nose Tip (subtle)
                drawOval(
                    color = Color(0x2EC88CDC),
                    topLeft = Offset(338f, 229f),
                    size = Size(24f, 12f)
                )
                drawContext.canvas.restore()
            }
        }
    }
}
