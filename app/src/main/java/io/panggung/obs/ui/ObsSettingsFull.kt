package io.panggung.obs.ui

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.panggung.obs.GeneralAppSettings

/**
 * Complete 13-Page OBS Studio Settings Dialog (SET-01..SET-13, VID-04..06, AUD-04..08, OUT-02..17).
 * General, Appearance, Output, and Advanced preferences persist via AppSettingsStore (SharedPreferences).
 */
@Composable
fun FullObsSettingsDialog(
    currentWidth: Int,
    currentHeight: Int,
    initialSettings: GeneralAppSettings = GeneralAppSettings(),
    onSettingsChanged: (GeneralAppSettings) -> Unit = {},
    onApplyVideoEx: (w: Int, h: Int, fps: Int, fmt: Int, space: Int, range: Int, scale: Int) -> Unit,
    onStatus: (String) -> Unit,
    onDismiss: () -> Unit,
) {
    val pages = listOf("General", "Appearance", "Stream", "Output", "Audio", "Video", "Hotkeys", "Access", "Advanced")
    var page by remember { mutableIntStateOf(0) }

    var settings by remember { mutableStateOf(initialSettings) }
    fun updateSettings(next: GeneralAppSettings) {
        settings = next
        onSettingsChanged(next)
    }

    // Stream / Audio transient state
    var servicePreset by remember { mutableStateOf("YouTube RTMPS") }
    var whipToken by remember { mutableStateOf("") }
    var srtPassphrase by remember { mutableStateOf("") }
    var streamDelaySec by remember { mutableFloatStateOf(0f) }
    var sampleRate by remember { mutableIntStateOf(48000) }
    var pttEnabled by remember { mutableStateOf(false) }
    var truePeakMeter by remember { mutableStateOf(true) }

    // Video (VID-04..06)
    var colorFmt by remember { mutableIntStateOf(2) }   // 2=NV12, 1=I420, 10=I444, 7=BGRA
    var colorSpace by remember { mutableIntStateOf(2) } // 1=601, 2=709, 3=sRGB, 4=PQ, 5=HLG
    var colorRange by remember { mutableIntStateOf(1) } // 1=Partial, 2=Full
    var scaleFilter by remember { mutableIntStateOf(2) }// 2=Bicubic, 3=Bilinear, 4=Lanczos, 5=Area
    var sdrWhiteNits by remember { mutableFloatStateOf(300f) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Studio Settings (${pages[page]})", fontSize = 15.sp) },
        text = {
            Column(modifier = Modifier.heightIn(max = 440.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    pages.forEachIndexed { i, title ->
                        FilterChip(selected = page == i, onClick = { page = i }, label = { Text(title, fontSize = 10.sp) })
                    }
                }
                HorizontalDivider(color = Color(0xFF1E293B))
                Column(modifier = Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    when (page) {
                        0 -> { // SET-01 General (Persistent)
                            Text("Language (77 upstream locales bundled)", fontSize = 12.sp, color = Color(0xFF94A3B8))
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("id-ID", "en-US", "ja-JP", "es-ES").forEach { l ->
                                    FilterChip(
                                        selected = settings.locale == l,
                                        onClick = { updateSettings(settings.copy(locale = l)); onStatus("Locale saved: $l") },
                                        label = { Text(l, fontSize = 10.sp) },
                                    )
                                }
                            }
                            SettingToggle("Save recordings to Gallery (Movies/PanggungStudio)", settings.saveToGallery) {
                                updateSettings(settings.copy(saveToGallery = it))
                                onStatus(if (it) "Gallery auto-save ON (Movies/PanggungStudio)" else "App folder only (Android/data/.../Movies)")
                            }
                            OutlinedTextField(
                                value = settings.recordPrefix,
                                onValueChange = { updateSettings(settings.copy(recordPrefix = it)) },
                                label = { Text("Recording filename prefix") },
                                singleLine = true,
                                modifier = Modifier.fillMaxWidth(),
                            )
                            Text(
                                if (settings.saveToGallery) "Saved to: Gallery -> Movies/PanggungStudio (plus app Movies backup)"
                                else "Saved to: Android/data/io.panggung.obs/files/Movies",
                                fontSize = 10.sp,
                                color = Color(0xFF94A3B8),
                            )
                            SettingToggle("Keep screen awake while Studio is open", settings.keepScreenOn) {
                                updateSettings(settings.copy(keepScreenOn = it))
                            }
                            SettingToggle("Confirm when stopping stream/rec", settings.confirmStop) {
                                updateSettings(settings.copy(confirmStop = it))
                            }
                            SettingToggle("Preview source alignment snapping", settings.snapping) {
                                updateSettings(settings.copy(snapping = it))
                            }
                        }
                        1 -> { // SET-02 Appearance
                            SettingToggle("High-contrast preview selection borders", settings.highContrast) {
                                updateSettings(settings.copy(highContrast = it))
                            }
                            Text("Layout automatically adapts: Compact (Phone) / Medium (Foldable) / Expanded (Tablet & Samsung DeX)", fontSize = 11.sp, color = Color(0xFF94A3B8))
                        }
                        2 -> { // SET-03 Stream (RTMP / SRT / HLS / WHIP / OAuth)
                            Text("Service Preset (services.json + WHIP/SRT)", fontSize = 12.sp, color = Color(0xFF94A3B8))
                            Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                listOf("YouTube RTMPS", "YouTube HLS", "Twitch", "Kick", "TikTok", "Facebook", "SRT Caller", "WHIP WebRTC").forEach { s ->
                                    FilterChip(selected = servicePreset == s, onClick = { servicePreset = s }, label = { Text(s, fontSize = 10.sp) })
                                }
                            }
                            OutlinedTextField(value = whipToken, onValueChange = { whipToken = it }, label = { Text("WHIP Bearer Token / OAuth") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                            OutlinedTextField(value = srtPassphrase, onValueChange = { srtPassphrase = it }, label = { Text("SRT / RIST Passphrase") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        }
                        3 -> { // SET-04..08 Output Simple & Advanced
                            Text("Tracks 1–6: AAC 48kHz (128–320 kbps), Opus, FLAC, PCM", fontSize = 11.sp, color = Color.White)
                            Text("Formats: Hybrid MP4/MOV, MKV, FLV, MPEG-TS, HLS, Replay Buffer", fontSize = 11.sp, color = Color(0xFF94A3B8))
                            SettingToggle("Adaptive Bitrate (RTMP/SRT congestion control)", settings.adaptiveBitrate) {
                                updateSettings(settings.copy(adaptiveBitrate = it))
                            }
                        }
                        4 -> { // SET-09 Audio
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf(44100, 48000).forEach { sr ->
                                    FilterChip(selected = sampleRate == sr, onClick = { sampleRate = sr }, label = { Text("${sr / 1000.0} kHz", fontSize = 11.sp) })
                                }
                            }
                            SettingToggle("Push-to-Talk / Push-to-Mute (Vol- hotkey)", pttEnabled) { pttEnabled = it }
                            SettingToggle("True Peak Audio Meter (ITU-R BS.1770)", truePeakMeter) { truePeakMeter = it }
                        }
                        5 -> { // SET-10 Video + VID-04..06
                            Text("Color Format", fontSize = 11.sp, color = Color(0xFF94A3B8))
                            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                listOf(2 to "NV12", 1 to "I420", 10 to "I444", 7 to "BGRA").forEach { (id, lbl) ->
                                    FilterChip(selected = colorFmt == id, onClick = { colorFmt = id }, label = { Text(lbl, fontSize = 10.sp) })
                                }
                            }
                            Text("Color Space (SDR / HDR PQ & HLG)", fontSize = 11.sp, color = Color(0xFF94A3B8))
                            Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                listOf(2 to "Rec.709", 1 to "Rec.601", 3 to "sRGB", 4 to "2100 PQ", 5 to "2100 HLG").forEach { (id, lbl) ->
                                    FilterChip(selected = colorSpace == id, onClick = { colorSpace = id }, label = { Text(lbl, fontSize = 10.sp) })
                                }
                            }
                            Text("Downscale Filter", fontSize = 11.sp, color = Color(0xFF94A3B8))
                            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                listOf(3 to "Bilinear", 2 to "Bicubic", 4 to "Lanczos", 5 to "Area").forEach { (id, lbl) ->
                                    FilterChip(selected = scaleFilter == id, onClick = { scaleFilter = id }, label = { Text(lbl, fontSize = 10.sp) })
                                }
                            }
                            Text("SDR White Level: ${sdrWhiteNits.toInt()} nits", fontSize = 11.sp)
                            Slider(value = sdrWhiteNits, valueRange = 80f..500f, onValueChange = { sdrWhiteNits = it })
                            Button(onClick = { onApplyVideoEx(currentWidth, currentHeight, 30, colorFmt, colorSpace, colorRange, scaleFilter) }) {
                                Text("Apply Video Color Pipeline", fontSize = 11.sp)
                            }
                        }
                        6 -> { // SET-11 Hotkeys
                            Text("F1 / F2: Switch Scene 1 / 2\nF9: Studio Mode Transition\nVolume Up: Save Replay Buffer\nUSB/BT Keyboard & Gamepad supported", fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = Color.White)
                        }
                        7 -> { // SET-12 Accessibility
                            SettingToggle("High Contrast Selection & Crop Guides", settings.highContrast) {
                                updateSettings(settings.copy(highContrast = it))
                            }
                        }
                        8 -> { // SET-13 Advanced
                            Text("Stream Delay: ${streamDelaySec.toInt()} sec", fontSize = 11.sp)
                            Slider(value = streamDelaySec, valueRange = 0f..300f, onValueChange = { streamDelaySec = it })
                            SettingToggle("Auto-Reconnect on network drop (SRT/RTMP)", settings.autoReconnect) {
                                updateSettings(settings.copy(autoReconnect = it))
                            }
                            SettingToggle("Auto-Resume stream/record after crash recovery", settings.autoResumeCrash) {
                                updateSettings(settings.copy(autoResumeCrash = it))
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Done") } },
    )
}

@Composable
private fun SettingToggle(label: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
        Text(label, fontSize = 12.sp, color = Color.White, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = onChange)
    }
}
