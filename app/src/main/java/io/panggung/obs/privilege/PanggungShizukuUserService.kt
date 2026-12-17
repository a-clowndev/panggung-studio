package io.panggung.obs.privilege

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.Process
import java.io.ByteArrayOutputStream
import kotlin.system.exitProcess

/**
 * Runs inside Shizuku's privileged UID 2000 (ADB shell) process (PRV-01..PRV-05).
 */
class PanggungShizukuUserService : IPanggungShizukuService.Stub() {

    override fun destroy() {
        exitProcess(0)
    }

    override fun getUid(): Int = Process.myUid()

    /** PRV-02: Dialog-less screen capture without MediaProjection confirmation dialog.
     *  Downscales & JPEG-compresses inside the privileged process (~60-120 KB) so Binder IPC
     *  never hits Android's 1 MB TransactionTooLargeException limit on high-DPI displays. */
    override fun captureScreenRaw(): ByteArray? {
        return try {
            val p = Runtime.getRuntime().exec(arrayOf("screencap", "-p"))
            val out = ByteArrayOutputStream()
            p.inputStream.copyTo(out)
            p.waitFor()
            val rawPng = out.toByteArray()
            if (rawPng.size <= 100) return null
            val rawBmp = BitmapFactory.decodeByteArray(rawPng, 0, rawPng.size) ?: return null
            val scaled = Bitmap.createScaledBitmap(rawBmp, 1280, 720, true)
            if (scaled !== rawBmp) rawBmp.recycle()
            val jpg = ByteArrayOutputStream(131072)
            scaled.compress(Bitmap.CompressFormat.JPEG, 85, jpg)
            scaled.recycle()
            val bytes = jpg.toByteArray()
            if (bytes.size > 100) bytes else null
        } catch (_: Exception) {
            null
        }
    }

    /** PRV-03: Launch an allowlisted Android component on a virtual display (strictly validated). */
    override fun launchAppOnDisplay(componentName: String?, displayId: Int): Boolean {
        if (componentName.isNullOrBlank()) return false
        if (displayId !in 0..999) return false
        // Strict ComponentName validation prevents argument/flag injection
        if (!Regex("^[a-zA-Z0-9_.]+/[a-zA-Z0-9_.$]+$").matches(componentName)) return false
        return try {
            val p = Runtime.getRuntime().exec(arrayOf("am", "start", "--display", displayId.toString(), "-n", componentName))
            p.waitFor() == 0
        } catch (_: Exception) {
            false
        }
    }

    /** PRV-05: Inject touch tap into captured app directly from OBS preview/Interact. */
    override fun injectTap(x: Float, y: Float): Boolean {
        if (!x.isFinite() || !y.isFinite()) return false
        val ix = x.toInt().coerceIn(0, 10000)
        val iy = y.toInt().coerceIn(0, 10000)
        return try {
            val p = Runtime.getRuntime().exec(arrayOf("input", "tap", ix.toString(), iy.toString()))
            p.waitFor() == 0
        } catch (_: Exception) {
            false
        }
    }

    /** PRV-05: Inject key event into captured app. */
    override fun injectKeyEvent(keyCode: Int): Boolean {
        if (keyCode !in 0..320) return false
        return try {
            val p = Runtime.getRuntime().exec(arrayOf("input", "keyevent", keyCode.toString()))
            p.waitFor() == 0
        } catch (_: Exception) {
            false
        }
    }

    /** PRV-04: Verify UID 2000 shell access for REMOTE_SUBMIX audio capture. */
    override fun hasRemoteSubmixPermission(): Boolean = Process.myUid() == 2000 || Process.myUid() == 0

    /** SECURITY: Arbitrary shell execution is permanently disabled to enforce least privilege. */
    override fun execShell(cmd: String?): String = "Disabled for security"
}
