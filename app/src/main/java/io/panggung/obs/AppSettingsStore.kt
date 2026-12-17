package io.panggung.obs

import android.content.ContentValues
import android.content.Context
import android.os.Environment
import android.provider.MediaStore
import android.util.Log
import java.io.File
import java.io.FileInputStream

data class GeneralAppSettings(
    val locale: String = "id-ID",
    val saveToGallery: Boolean = true,
    val recordPrefix: String = "panggung",
    val keepScreenOn: Boolean = true,
    val confirmStop: Boolean = true,
    val snapping: Boolean = true,
    val highContrast: Boolean = false,
    val adaptiveBitrate: Boolean = true,
    val autoReconnect: Boolean = true,
    val autoResumeCrash: Boolean = true,
    val sampleRate: Int = 48000,
    val pttEnabled: Boolean = false,
    val truePeakMeter: Boolean = true,
    val streamDelaySec: Int = 0,
)

object AppSettingsStore {
    private const val PREFS = "panggung_general_settings"

    @Volatile var snappingEnabled: Boolean = true
    @Volatile var highContrastEnabled: Boolean = false

    fun sanitizePrefix(raw: String): String {
        val cleaned = raw.trim().replace(Regex("[^A-Za-z0-9_-]"), "")
        return cleaned.ifEmpty { "panggung" }.take(32)
    }

    fun load(ctx: Context): GeneralAppSettings {
        val sp = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val res = GeneralAppSettings(
            locale = sp.getString("locale", "id-ID") ?: "id-ID",
            saveToGallery = sp.getBoolean("save_to_gallery", true),
            recordPrefix = sanitizePrefix(sp.getString("record_prefix", "panggung") ?: "panggung"),
            keepScreenOn = sp.getBoolean("keep_screen_on", true),
            confirmStop = sp.getBoolean("confirm_stop", true),
            snapping = sp.getBoolean("snapping", true),
            highContrast = sp.getBoolean("high_contrast", false),
            adaptiveBitrate = sp.getBoolean("adaptive_bitrate", true),
            autoReconnect = sp.getBoolean("auto_reconnect", true),
            autoResumeCrash = sp.getBoolean("auto_resume_crash", true),
            sampleRate = sp.getInt("sample_rate", 48000),
            pttEnabled = sp.getBoolean("ptt_enabled", false),
            truePeakMeter = sp.getBoolean("true_peak_meter", true),
            streamDelaySec = sp.getInt("stream_delay_sec", 0).coerceIn(0, 300),
        )
        snappingEnabled = res.snapping
        highContrastEnabled = res.highContrast
        return res
    }

    fun save(ctx: Context, s: GeneralAppSettings): GeneralAppSettings {
        val clean = s.copy(recordPrefix = sanitizePrefix(s.recordPrefix))
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putString("locale", clean.locale)
            .putBoolean("save_to_gallery", clean.saveToGallery)
            .putString("record_prefix", clean.recordPrefix)
            .putBoolean("keep_screen_on", clean.keepScreenOn)
            .putBoolean("confirm_stop", clean.confirmStop)
            .putBoolean("snapping", clean.snapping)
            .putBoolean("high_contrast", clean.highContrast)
            .putBoolean("adaptive_bitrate", clean.adaptiveBitrate)
            .putBoolean("auto_reconnect", clean.autoReconnect)
            .putBoolean("auto_resume_crash", clean.autoResumeCrash)
            .putInt("sample_rate", clean.sampleRate)
            .putBoolean("ptt_enabled", clean.pttEnabled)
            .putBoolean("true_peak_meter", clean.truePeakMeter)
            .putInt("stream_delay_sec", clean.streamDelaySec.coerceIn(0, 300))
            .apply()
        snappingEnabled = clean.snapping
        highContrastEnabled = clean.highContrast
        return clean
    }

    /**
     * Copies a finalized MP4 recording into Android's public Gallery (Movies/PanggungStudio)
     * using scoped MediaStore (no storage permission required on Android 10+).
     */
    fun exportRecordingToGallery(ctx: Context, sourceFile: File): String? {
        if (!sourceFile.exists() || sourceFile.length() < 1024L) return null
        val resolver = ctx.contentResolver
        val values = ContentValues().apply {
            put(MediaStore.Video.Media.DISPLAY_NAME, sourceFile.name)
            put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
            put(MediaStore.Video.Media.RELATIVE_PATH, "${Environment.DIRECTORY_MOVIES}/PanggungStudio")
            put(MediaStore.Video.Media.IS_PENDING, 1)
        }
        val uri = resolver.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, values) ?: return null
        return try {
            resolver.openOutputStream(uri)?.use { out ->
                FileInputStream(sourceFile).use { inp -> inp.copyTo(out) }
            } ?: return null
            val done = ContentValues().apply { put(MediaStore.Video.Media.IS_PENDING, 0) }
            resolver.update(uri, done, null, null)
            "Movies/PanggungStudio/${sourceFile.name}"
        } catch (e: Exception) {
            Log.w("AppSettingsStore", "Gallery export failed: ${e.message}")
            try { resolver.delete(uri, null, null) } catch (_: Exception) {}
            null
        }
    }
}
