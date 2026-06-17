package com.example.waifuphone

// Import NavKey from Android Jetpack Navigation3 library
import androidx.navigation3.runtime.NavKey
// Import Serializable to allow object serialization for navigation states
import kotlinx.serialization.Serializable

// Define the Main route as a serializable data object implementing NavKey
@Serializable data object Main : NavKey
