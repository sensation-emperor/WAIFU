package com.example.waifuphone.services

// Import Notification class to read package extras properties
import android.app.Notification
// Import NotificationListenerService allowing notification intercept
import android.service.notification.NotificationListenerService
// Import StatusBarNotification encapsulation of active notifications
import android.service.notification.StatusBarNotification
// Import Log helper to output debug info
import android.util.Log

// Service intercepting phone notifications and forwarding transcripts
class WaifuNotificationListener : NotificationListenerService() {

    companion object {
        // Tag used for class logs
        private const val TAG = "WaifuNotificationListener"
        // Callback closure invoked when notifications are intercepted
        var notificationCallback: ((String, String, String) -> Unit)? = null
    }

    // Intercept when notifications are posted
    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        super.onNotificationPosted(sbn)
        sbn?.let {
            // Extract source app package name
            val packageName = it.packageName
            // Extract notification extras bundle
            val extras = it.notification.extras
            // Get notification title text
            val title = extras.getString(Notification.EXTRA_TITLE) ?: ""
            // Get notification body text
            val text = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString() ?: ""

            // Process notification if title or text contents exist
            if (title.isNotEmpty() || text.isNotEmpty()) {
                Log.i(TAG, "Notification received from $packageName: $title - $text")
                // Avoid capturing system notifications to prevent loops
                if (packageName != "android" && packageName != "com.android.systemui") {
                    // Invoke callback sending title, text, and package parameters
                    notificationCallback?.invoke(title, text, packageName)
                }
            }
        }
    }

    // Intercept when notifications are dismissed or removed
    override fun onNotificationRemoved(sbn: StatusBarNotification?) {
        super.onNotificationRemoved(sbn)
        // Ignored for current pipeline
    }
}
