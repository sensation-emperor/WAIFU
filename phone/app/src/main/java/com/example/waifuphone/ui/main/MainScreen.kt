package com.example.waifuphone.ui.main

import android.app.Application
import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.waifuphone.network.ConnectionState
import com.example.waifuphone.ui.WaifuEyesView
import com.example.waifuphone.ui.WaifuEmotion
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Settings

@Composable
// Compose Screen displaying animated eyes, subtitles bubble, and system HUD
@Composable
fun MainScreen(
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current.applicationContext as Application
    val viewModel: MainScreenViewModel = viewModel { MainScreenViewModel(context) }

    val connectionState by viewModel.connectionState.collectAsStateWithLifecycle()
    val lastCommand by viewModel.lastCommand.collectAsStateWithLifecycle()

    val lifecycleOwner = androidx.compose.ui.platform.LocalLifecycleOwner.current
    LaunchedEffect(lifecycleOwner) {
        viewModel.initializeCamera(lifecycleOwner)
    }

    var showConfigPanel by remember { mutableStateOf(false) }
    var ipAddressInput by remember { mutableStateOf(viewModel.savedIpAddress) }
    var speechInput by remember { mutableStateOf("") }

    // Map string emotion from command to Enum
    val currentEmotion = remember(lastCommand, viewModel.userPresent) {
        if (!viewModel.userPresent) {
            WaifuEmotion.SLEEPING
        } else {
            when (lastCommand?.emotion?.lowercase()) {
                "happy", "soft_happy" -> WaifuEmotion.SOFT_HAPPY
                "curious" -> WaifuEmotion.CURIOUS
                "sleeping", "sleep" -> WaifuEmotion.SLEEPING
                "confused" -> WaifuEmotion.CONFUSED
                "gasp" -> WaifuEmotion.GASP
                else -> WaifuEmotion.NEUTRAL
            }
        }
    }

    val eyeAnimCommand = lastCommand?.eye_anim ?: "normal_look"

    Box(
        modifier = Modifier.fillMaxSize()
    ) {
        // 1. Animated Waifu Eyes
        WaifuEyesView(
            emotion = currentEmotion,
            eyeAnimCommand = eyeAnimCommand,
            modifier = Modifier.fillMaxSize()
        )

        // 2. Subtitles (Waifu Speech Text Bubble)
        val subtitleText = lastCommand?.text ?: ""
        AnimatedVisibility(
            visible = subtitleText.isNotEmpty() && viewModel.userPresent,
            enter = fadeIn() + expandVertically(expandFrom = Alignment.Bottom),
            exit = fadeOut() + shrinkVertically(shrinkTowards = Alignment.Bottom),
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .padding(bottom = 32.dp, start = 48.dp, end = 48.dp)
        ) {
            Box(
                modifier = Modifier
                    .clip(RoundedCornerShape(16.dp))
                    .background(Color(0xE00C0F1D)) // Semi-transparent cyber dark
                    .border(1.dp, Color(0xFF00FFCC).copy(alpha = 0.4f), RoundedCornerShape(16.dp))
                    .padding(horizontal = 24.dp, vertical = 12.dp)
            ) {
                Text(
                    text = subtitleText,
                    color = Color.White,
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Medium,
                    textAlign = TextAlign.Center
                )
            }
        }

        IconButton(
            onClick = { showConfigPanel = !showConfigPanel },
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(16.dp)
                .background(Color(0x800C0F1D), RoundedCornerShape(50))
        ) {
            Icon(
                imageVector = if (showConfigPanel) Icons.Default.Close else Icons.Default.Settings,
                contentDescription = "Configuration HUD Toggle",
                tint = Color(0xFF00FFCC),
                modifier = Modifier.size(24.dp)
            )
        }

        // Camera & VLM Indicators (Top Right)
        Row(
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(16.dp)
                .clip(RoundedCornerShape(8.dp))
                .background(Color(0x800C0F1D))
                .border(1.dp, Color.White.copy(alpha = 0.1f), RoundedCornerShape(8.dp))
                .padding(horizontal = 12.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            // Camera Tracking Indicator
            val cameraColor = if (viewModel.isCameraTrackingEnabled) Color(0xFF00FF66) else Color.Gray
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(RoundedCornerShape(50))
                    .background(cameraColor)
            )
            Text(
                text = "CAM",
                color = if (viewModel.isCameraTrackingEnabled) Color.White else Color.White.copy(alpha = 0.4f),
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold
            )

            // VLM Active Frame Sharing Indicator
            val vlmColor = if (viewModel.isVlmEnabled && connectionState == ConnectionState.CONNECTED) Color(0xFFBD00FF) else Color.Gray
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(RoundedCornerShape(50))
                    .background(vlmColor)
            )
            Text(
                text = "VLM",
                color = if (viewModel.isVlmEnabled && connectionState == ConnectionState.CONNECTED) Color.White else Color.White.copy(alpha = 0.4f),
                fontSize = 10.sp,
                fontWeight = FontWeight.Bold
            )
        }

        // 4. Configuration HUD Panel
        AnimatedVisibility(
            visible = showConfigPanel,
            enter = slideInHorizontally() + fadeIn(),
            exit = slideOutHorizontally() + fadeOut(),
            modifier = Modifier
                .align(Alignment.TopStart)
                .padding(start = 72.dp, top = 16.dp)
                .width(320.dp)
                .heightIn(max = 500.dp)
                .clip(RoundedCornerShape(12.dp))
                .background(Color(0xF0070B19)) // Glassmorphic cyber panel background
                .border(1.dp, Color(0xFF8A2BE2).copy(alpha = 0.5f), RoundedCornerShape(12.dp))
                .padding(16.dp)
        ) {
            Column(
                modifier = Modifier
                    .verticalScroll(rememberScrollState())
                    .fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Text(
                    text = "WAIFU SYSTEM HUD",
                    color = Color(0xFF00FFCC),
                    fontWeight = FontWeight.Bold,
                    fontSize = 16.sp
                )

                // Connection status badge
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    val statusColor = when (connectionState) {
                        ConnectionState.CONNECTED -> Color(0xFF00FF66)
                        ConnectionState.CONNECTING -> Color(0xFFFFCC00)
                        ConnectionState.DISCONNECTED -> Color(0xFFFF3366)
                    }
                    Box(
                        modifier = Modifier
                            .size(10.dp)
                            .clip(RoundedCornerShape(50))
                            .background(statusColor)
                    )
                    Text(
                        text = "Status: ${connectionState.name}",
                        color = Color.White.copy(alpha = 0.8f),
                        fontSize = 12.sp
                    )
                }

                // IP Config
                OutlinedTextField(
                    value = ipAddressInput,
                    onValueChange = { ipAddressInput = it },
                    label = { Text("Laptop IP", color = Color.White.copy(alpha = 0.6f)) },
                    singleLine = true,
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = Color.White,
                        unfocusedTextColor = Color.White,
                        focusedBorderColor = Color(0xFF00FFCC),
                        unfocusedBorderColor = Color.White.copy(alpha = 0.3f)
                    ),
                    modifier = Modifier.fillMaxWidth()
                )

                Button(
                    onClick = {
                        if (connectionState == ConnectionState.DISCONNECTED) {
                            viewModel.savedIpAddress = ipAddressInput
                            viewModel.connectToServer(ipAddressInput)
                        } else {
                            viewModel.disconnectFromServer()
                        }
                    },
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (connectionState == ConnectionState.DISCONNECTED) Color(0xFF8A2BE2) else Color(0xFFFF3366)
                    ),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        text = if (connectionState == ConnectionState.DISCONNECTED) "Connect" else "Disconnect",
                        color = Color.White
                    )
                }

                HorizontalDivider(color = Color.White.copy(alpha = 0.1f))

                // Interaction Mode Selector
                Text(
                    text = "INTERACTION MODE",
                    color = Color(0xFF00FFCC),
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 12.sp
                )
                
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    val modes = listOf(InteractionMode.PUSH_TO_TALK, InteractionMode.AUTO_LISTEN, InteractionMode.CONTINUOUS)
                    modes.forEach { m ->
                        val isSelected = viewModel.interactionMode == m
                        Box(
                            contentAlignment = Alignment.Center,
                            modifier = Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(4.dp))
                                .background(if (isSelected) Color(0xFF8A2BE2) else Color(0x30FFFFFF))
                                .clickable { viewModel.changeInteractionMode(m) }
                                .padding(vertical = 6.dp)
                        ) {
                            Text(
                                text = m.name.replace("_", " "),
                                color = Color.White,
                                fontSize = 8.sp,
                                fontWeight = FontWeight.Bold,
                                textAlign = TextAlign.Center
                            )
                        }
                    }
                }

                HorizontalDivider(color = Color.White.copy(alpha = 0.1f))

                // Personality Selection
                Text(
                    text = "PERSONALITY",
                    color = Color(0xFF00FFCC),
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 12.sp
                )
                
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    val personalities = listOf("tsundere", "kuudere", "dandere", "yandere")
                    personalities.forEach { p ->
                        val isSelected = viewModel.selectedPersonality == p
                        Box(
                            contentAlignment = Alignment.Center,
                            modifier = Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(4.dp))
                                .background(if (isSelected) Color(0xFF8A2BE2) else Color(0x30FFFFFF))
                                .clickable { viewModel.selectedPersonality = p }
                                .padding(vertical = 6.dp)
                        ) {
                            Text(
                                text = p.uppercase().take(4),
                                color = Color.White,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Bold
                            )
                        }
                    }
                }

                HorizontalDivider(color = Color.White.copy(alpha = 0.1f))

                // Sensors & Vision Controls
                Text(
                    text = "VISION & SENSOR CONTROLS",
                    color = Color(0xFF8A2BE2),
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 12.sp
                )

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Camera Tracking", color = Color.White, fontSize = 14.sp)
                    Switch(
                        checked = viewModel.isCameraTrackingEnabled,
                        onCheckedChange = { viewModel.isCameraTrackingEnabled = it },
                        colors = SwitchDefaults.colors(checkedThumbColor = Color(0xFF00FFCC))
                    )
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("VLM (Send Camera Frames)", color = Color.White, fontSize = 14.sp)
                    Switch(
                        checked = viewModel.isVlmEnabled,
                        onCheckedChange = { viewModel.isVlmEnabled = it },
                        colors = SwitchDefaults.colors(checkedThumbColor = Color(0xFF00FFCC))
                    )
                }

                Button(
                    onClick = { viewModel.calibrateAec() },
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF8A2BE2).copy(alpha = 0.8f)),
                    shape = RoundedCornerShape(8.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Calibrate AEC Speaker Leakage", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("User Present", color = if (!viewModel.isCameraTrackingEnabled) Color.White else Color.White.copy(alpha = 0.5f), fontSize = 14.sp)
                    Switch(
                        checked = viewModel.userPresent,
                        enabled = !viewModel.isCameraTrackingEnabled,
                        onCheckedChange = { viewModel.userPresent = it },
                        colors = SwitchDefaults.colors(checkedThumbColor = Color(0xFF00FFCC))
                    )
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Face Detected", color = if (!viewModel.isCameraTrackingEnabled) Color.White else Color.White.copy(alpha = 0.5f), fontSize = 14.sp)
                    Switch(
                        checked = viewModel.facePresent,
                        enabled = !viewModel.isCameraTrackingEnabled,
                        onCheckedChange = { viewModel.facePresent = it },
                        colors = SwitchDefaults.colors(checkedThumbColor = Color(0xFF00FFCC))
                    )
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Light Level (Sensor)", color = Color.White, fontSize = 14.sp)
                    Text(
                        text = "${viewModel.sensorReader.lightLevel.collectAsState().value} lx (${viewModel.sensorReader.getLightDescription()})",
                        color = Color(0xFF00FFCC),
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold
                    )
                }

                Button(
                    onClick = { viewModel.optimizeMemory() },
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFFF3366).copy(alpha = 0.8f)),
                    shape = RoundedCornerShape(8.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Purge Background Apps (Optimize RAM)", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                }

                HorizontalDivider(color = Color.White.copy(alpha = 0.1f))

                // Voice Input STT Controls
                Text(
                    text = "VOICE INPUT (LOCAL WHISPER)",
                    color = Color(0xFF8A2BE2),
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 12.sp
                )

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Microphone", color = Color.White, fontSize = 14.sp)
                    Button(
                        onClick = { viewModel.toggleMicrophoneRecording() },
                        enabled = connectionState == ConnectionState.CONNECTED,
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (viewModel.isRecordingMic) Color(0xFFFF3366) else Color(0xFF00FFCC)
                        ),
                        shape = RoundedCornerShape(8.dp)
                    ) {
                        Text(
                            text = if (viewModel.isRecordingMic) "STOP Recording" else "Speak (STT)",
                            color = if (viewModel.isRecordingMic) Color.White else Color.Black,
                            fontSize = 11.sp
                        )
                    }
                }

                if (viewModel.transcriptionProgressText.isNotEmpty()) {
                    Text(
                        text = viewModel.transcriptionProgressText,
                        color = Color(0xFF00FFCC),
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold,
                        textAlign = TextAlign.Center,
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                HorizontalDivider(color = Color.White.copy(alpha = 0.1f))

                // Speech Simulation Input
                Text(
                    text = "SPEECH SIMULATION (STT)",
                    color = Color(0xFF8A2BE2),
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 12.sp
                )

                OutlinedTextField(
                    value = speechInput,
                    onValueChange = { speechInput = it },
                    label = { Text("What did you say?", color = Color.White.copy(alpha = 0.6f)) },
                    singleLine = true,
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = Color.White,
                        unfocusedTextColor = Color.White,
                        focusedBorderColor = Color(0xFF00FFCC),
                        unfocusedBorderColor = Color.White.copy(alpha = 0.3f)
                    ),
                    modifier = Modifier.fillMaxWidth()
                )

                Button(
                    onClick = {
                        if (speechInput.trim().isNotEmpty()) {
                            viewModel.sendSpeechCommand(speechInput)
                            speechInput = ""
                        }
                    },
                    enabled = connectionState == ConnectionState.CONNECTED,
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF00FFCC)),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Simulate STT Send", color = Color.Black)
                }

                // Show Latency Statistics
                HorizontalDivider(color = Color.White.copy(alpha = 0.1f))
                Text(
                    text = "LATENCY METRICS:\n" +
                           "STT: ${viewModel.latencyTranscriptMs}ms\n" +
                           "LLM (TTFT): ${viewModel.latencyLlmMs}ms\n" +
                           "TTS Stream: ${viewModel.latencyTtsMs}ms\n" +
                           "Total Delay: ${viewModel.latencyTotalMs}ms\n" +
                           "AEC Threshold: ${viewModel.aecCalibratedThreshold.toInt()}",
                    color = Color(0xFF00FFCC).copy(alpha = 0.7f),
                    fontSize = 10.sp,
                    lineHeight = 13.sp,
                    fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace
                )

                // Show last parsed command info
                lastCommand?.let { cmd ->
                    HorizontalDivider(color = Color.White.copy(alpha = 0.1f))
                    Text(
                        text = "LAST RECEIVED COMMAND:\n" +
                               "Emotion: ${cmd.emotion}\n" +
                               "Eye Anim: ${cmd.eye_anim}\n" +
                               "Text: ${cmd.text}",
                        color = Color.White.copy(alpha = 0.6f),
                        fontSize = 10.sp,
                        lineHeight = 12.sp
                    )
                }
            }
        }

        // 5. Floating Microphone button on Main Screen (Bottom Right)
        val micColor = when (viewModel.micStateEnum) {
            MicState.SPEAKING -> Color(0xFF8A2BE2) // Purple when Waifu is speaking
            MicState.LISTENING -> Color(0xFF00FFCC) // Cyan when listening
            MicState.SPEECH_DETECTED -> Color(0xFF00FF66) // Green when user speech detected
            MicState.TRANSCRIBING -> Color(0xFFFFCC00) // Yellow when transcribing
            MicState.SENDING -> Color(0xFFFFCC00) // Yellow when sending
            MicState.WAITING_FOR_RESPONSE -> Color(0xFFFF3366) // Red when waiting
            MicState.IDLE -> Color(0x30FFFFFF) // Gray when idle
        }

        val micLabel = when (viewModel.micStateEnum) {
            MicState.LISTENING -> "Listen"
            MicState.SPEECH_DETECTED -> "Speech"
            MicState.TRANSCRIBING -> "STT..."
            MicState.SENDING -> "STT..."
            MicState.WAITING_FOR_RESPONSE -> "Think"
            MicState.SPEAKING -> "Stop"
            MicState.IDLE -> "🎤"
        }

        IconButton(
            onClick = { 
                if (viewModel.micStateEnum == MicState.SPEAKING) {
                    viewModel.sendInterruptCommand()
                    viewModel.audioTrackPlayer.stop()
                } else {
                    viewModel.toggleMicrophoneRecording() 
                }
            },
            enabled = connectionState == ConnectionState.CONNECTED,
            modifier = Modifier
                .align(Alignment.BottomEnd)
                .padding(24.dp)
                .size(64.dp)
                .background(micColor.copy(alpha = 0.85f), RoundedCornerShape(50))
                .border(2.dp, Color.White.copy(alpha = 0.5f), RoundedCornerShape(50))
        ) {
            Text(
                text = micLabel,
                color = if (viewModel.micStateEnum == MicState.IDLE) Color.White else Color.Black,
                fontSize = 12.sp,
                fontWeight = FontWeight.Bold
            )
        }

        // 6. Main Screen Transcription Progress Text (Bottom Center, above subtitles)
        if (viewModel.transcriptionProgressText.isNotEmpty()) {
            Box(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 96.dp)
                    .clip(RoundedCornerShape(8.dp))
                    .background(Color(0xCC0C0F1D))
                    .border(1.dp, Color(0xFFBD00FF).copy(alpha = 0.5f), RoundedCornerShape(8.dp))
                    .padding(horizontal = 16.dp, vertical = 8.dp)
            ) {
                Text(
                    text = viewModel.transcriptionProgressText,
                    color = Color(0xFF00FFCC),
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold,
                    textAlign = TextAlign.Center
                )
            }
        }
    }
}
