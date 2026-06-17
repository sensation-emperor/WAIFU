package com.example.waifuphone

// Import padding layout modifiers for Jetpack Compose UI layout
import androidx.compose.foundation.layout.padding
// Import safeDrawingPadding to layout UI content safely within system bars
import androidx.compose.foundation.layout.safeDrawingPadding
// Import Composable annotation representing declarative UI functions
import androidx.compose.runtime.Composable
// Import Modifier interface for Compose styling and placement properties
import androidx.compose.ui.Modifier
// Import dp dimension unit for UI measurements
import androidx.compose.ui.unit.dp
// Import entryProvider mapping routes to composables in navigation3
import androidx.navigation3.runtime.entryProvider
// Import rememberNavBackStack to manage navigation stack states
import androidx.navigation3.runtime.rememberNavBackStack
// Import NavDisplay container widget displaying active screen
import androidx.navigation3.ui.NavDisplay
// Import MainScreen composable representing the primary view
import com.example.waifuphone.ui.main.MainScreen

// Main entry Composable function for application navigation
@Composable
fun MainNavigation() {
  // Initialize and remember navigation backstack starting with Main route
  val backStack = rememberNavBackStack(Main)

  // Declare NavDisplay layout rendering active screens
  NavDisplay(
    // Pass managed navigation stack
    backStack = backStack,
    // Callback popping screens from stack when back action occurs
    onBack = { backStack.removeLastOrNull() },
    // Map of routes to screens
    entryProvider =
      entryProvider {
        // Map Main key to MainScreen composable
        entry<Main> {
          MainScreen()
        }
      },
  )
}
