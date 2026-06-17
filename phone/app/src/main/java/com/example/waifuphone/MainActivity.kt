package com.example.waifuphone

// Import Android Bundle class representing saved instance states
import android.os.Bundle
// Import Log subclass to output debugging tags and messages
import android.util.Log
// Import Context subclass to access system resources
import android.content.Context
// Import Intent subclass to launch overlay and battery optimization settings
import android.content.Intent
// Import Uri helper to parse package identifiers
import android.net.Uri
// Import Settings utility to check system permission status
import android.provider.Settings
// Import PowerManager to request battery optimizations ignores
import android.os.PowerManager
// Import WindowManager to apply flags keeping screen alive
import android.view.WindowManager
// Import Build properties to check Android version API levels
import android.os.Build
// Import ComponentActivity base class for Compose activities
import androidx.activity.ComponentActivity
// Import setContent helper mapping composable layouts to screen
import androidx.activity.compose.setContent
// Import enableEdgeToEdge to draw UI content underneath system bars
import androidx.activity.enableEdgeToEdge
// Import ActivityResultContracts to request system permissions
import androidx.activity.result.contract.ActivityResultContracts
// Import fillMaxSize modifier stretching surface contents
import androidx.compose.foundation.layout.fillMaxSize
// Import MaterialTheme design classes
import androidx.compose.material3.MaterialTheme
// Import Surface container widget
import androidx.compose.material3.Surface
// Import Modifier layout interface
import androidx.compose.ui.Modifier
// Import custom Theme theme class
import com.example.waifuphone.theme.WaifuPhoneTheme
// Import Foreground service managing microphone connection lifecycle
import com.example.waifuphone.services.AudioForegroundService

// Main Activity class starting the application components and loading the UI
class MainActivity : ComponentActivity() {
    // Register permissions requests launcher handling Camera and Mic permissions
    private val requestPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        // Retrieve camera granted status
        val cameraGranted = permissions[android.Manifest.permission.CAMERA] ?: false
        // Retrieve microphone granted status
        val micGranted = permissions[android.Manifest.permission.RECORD_AUDIO] ?: false
        // Log permissions statuses
        Log.i("MainActivity", "Permissions response - Camera: $cameraGranted, Mic: $micGranted")
    }

    // Lifecycle entry point invoked when Activity is initialized
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Draw screen content edge-to-edge
        enableEdgeToEdge()
        
        // Prevent screen from sleeping while application is active
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        
        // Request Camera and Microphone permissions on startup
        requestPermissionLauncher.launch(
            arrayOf(
                android.Manifest.permission.CAMERA,
                android.Manifest.permission.RECORD_AUDIO
            )
        )

        // Request overlay and battery optimization permissions to stay active
        try {
            checkAndRequestOverlayPermission()
            requestIgnoreBatteryOptimizations()
        } catch (e: Exception) {
            Log.e("MainActivity", "Failed to request overlay/battery permissions: ${e.message}")
        }
        
        // Start foreground service keeping WebSocket connections active in background
        val serviceIntent = Intent(this, AudioForegroundService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(serviceIntent)
        } else {
            startService(serviceIntent)
        }

        // Configure declarative Compose UI layout mapping
        setContent {
            WaifuPhoneTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    // Invoke main navigation host
                    MainNavigation()
                }
            }
        }
    }

    // Lifecycle trigger entering Picture-in-Picture mode when user leaves activity
    override fun onUserLeaveHint() {
        super.onUserLeaveHint()
        val pipBuilder = android.app.PictureInPictureParams.Builder()
        enterPictureInPictureMode(pipBuilder.build())
    }

    // Check drawing overlays status and request settings permission screen if not set
    private fun checkAndRequestOverlayPermission() {
        if (!Settings.canDrawOverlays(this)) {
            val intent = Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:$packageName")
            )
            startActivity(intent)
        }
    }

    // Check battery optimization status and request permission ignoring if needed
    private fun requestIgnoreBatteryOptimizations() {
        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        if (!pm.isIgnoringBatteryOptimizations(packageName)) {
            val intent = Intent(
                Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                Uri.parse("package:$packageName")
            )
            startActivity(intent)
        }
    }
}
