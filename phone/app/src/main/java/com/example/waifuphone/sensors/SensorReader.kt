package com.example.waifuphone.sensors

// Import Context subclass to access system sensors
import android.content.Context
// Import Sensor class to identify target device sensors
import android.hardware.Sensor
// Import SensorEvent storing sensor values and statuses
import android.hardware.SensorEvent
// Import SensorEventListener receiving sensor updates callbacks
import android.hardware.SensorEventListener
// Import SensorManager managing local hardware sensors
import android.hardware.SensorManager
// Import MutableStateFlow representing reactive read/write values
import kotlinx.coroutines.flow.MutableStateFlow
// Import StateFlow representing read-only state values
import kotlinx.coroutines.flow.StateFlow
// Import asStateFlow helper casting mutable flows to read-only
import kotlinx.coroutines.flow.asStateFlow

// Class definition managing device sensors (light sensor)
class SensorReader(context: Context) : SensorEventListener {

    // Obtain SensorManager system service instance
    private val sensorManager = context.getSystemService(Context.SENSOR_SERVICE) as SensorManager
    // Retrieve default light sensor hardware device
    private val lightSensor = sensorManager.getDefaultSensor(Sensor.TYPE_LIGHT)

    # Initialize light level state flow starting at 0 lux
    private val _lightLevel = MutableStateFlow(0f)
    # Expose read-only light level state flow
    val lightLevel: StateFlow<Float> = _lightLevel.asStateFlow()

    init {
        // Automatically start listening to sensor changes on initialization
        startListening()
    }

    // Register listener callback for light sensor events
    fun startListening() {
        lightSensor?.let {
            // Register this class to receive updates at normal delay frequency
            sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_NORMAL)
        }
    }

    // Unregister listener callback to conserve battery
    fun stopListening() {
        sensorManager.unregisterListener(this)
    }

    // Callback invoked when light sensor hardware reports changes
    override fun onSensorChanged(event: SensorEvent?) {
        // Skip null events
        if (event == null) return
        // Check if event corresponds to light sensor type
        if (event.sensor.type == Sensor.TYPE_LIGHT) {
            // Update mutable state flow with current lux values
            _lightLevel.value = event.values[0]
        }
    }

    // Callback invoked when accuracy properties change
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {
        // No-op (no operations needed)
    }

    // Helper returning string descriptor of ambient light conditions
    fun getLightDescription(): String {
        val lux = _lightLevel.value
        return when {
            lux < 5f -> "dark"
            lux < 50f -> "low"
            lux < 500f -> "indoor"
            else -> "bright"
        }
    }
}
