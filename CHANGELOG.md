# Changelog / Catatan Rilis

All notable changes to **Panggung Studio** (`io.panggung.obs`) are documented here.
Format follows [Semantic Versioning](https://semver.org/) (`vMAJOR.MINOR.PATCH`).

---

## [v0.3.0-alpha.1] — Multi-SoC Zero-Readback GPU Pipeline, Pro Camera, Shizuku & Gallery Auto-Save

### What's New (English)

- **True End-to-End Zero-Readback GPU-to-MediaCodec Pipeline.** Added `COLOR_FormatSurface` + `AMediaCodec_createInputSurface` zero-copy encoding (`obs_android_gpu_surface_encoder_delta`), OBS video clock PTS, `encode_credit` BufferQueue backpressure, per-SoC HDR10 routing (10-bit `P010` on Exynos / `GPU-SURFACE` Main10 BT.2020 PQ on Qualcomm `c2.qti`), and fatal NDK codec error guards — paired with `AHardwareBuffer` `EGLImageKHR + EGLSyncKHR` GPU fence ownership and CPU fallback (`panggung_push_camera_i420`, `panggung_push_screen_rgba`).
- **Pro Camera Controls & Strict Dual-Camera.** Added `ProCameraSheet` (multi-lens switching, ISO, shutter speed, EV, AE/AWB lock, manual focus, Kelvin white balance, zoom, torch, OIS/EIS) and strict `concurrentCameraIds` Dual-Camera PiP gating.
- **Direct Preview Editing & Persistent General Settings.** Added 4-corner resize, 4-edge `CROP` handles, magnetic snapping (`InteractivePreviewCanvas`), persistent crop in Scene Collection v2 (`SetSourceCrop` / `RemoveInput` WS handlers), persistent General Settings (`AppSettingsStore` `SharedPreferences` + runtime hooks for locale, confirm-stop, snapping, high-contrast, keep-screen-on, ABR, auto-reconnect, filename prefix), and automatic Gallery `MediaStore` export (`Movies/PanggungStudio`).
- **Hardened Multi-Device Broadcast, Security & Shizuku Bridge.** Added Web Remote `:8080..8085` port fallback, global `libobs` `passphrase=` logcat scrubbing, lock-free `StopStream` teardown, Binder-safe `1280x720` Shizuku dialog-less screen capture + auto-bind permission listener, and Multi-SoC QA (`qa/`) verified across Exynos 2400e and Qualcomm Snapdragon 865 Root.

### Yang Baru (Bahasa Indonesia)

- **Pipeline Zero-Readback GPU-ke-MediaCodec Penuh.** Menambahkan encoding `COLOR_FormatSurface` + `AMediaCodec_createInputSurface` (`obs_android_gpu_surface_encoder_delta`), PTS clock video OBS, gate backpressure `encode_credit`, routing HDR10 per-SoC (`P010` 10-bit di Exynos / `GPU-SURFACE` Main10 BT.2020 PQ di Qualcomm `c2.qti`), guard error NDK fatal, serta sinkronisasi fence `EGLImageKHR + EGLSyncKHR` dan fallback CPU (`panggung_push_camera_i420`, `panggung_push_screen_rgba`).
- **Kontrol Kamera Pro & Dual-Camera Ketat.** Menambahkan `ProCameraSheet` (ganti lensa, ISO, shutter, EV, kunci AE/AWB, fokus manual, Kelvin WB, zoom, torch, OIS/EIS) dan validasi ketat `concurrentCameraIds` untuk Dual-Camera PiP.
- **Edit Preview Langsung, General Settings Persisten & Auto-Save Galeri.** Menambahkan resize 4 sudut, handle `CROP` 4 sisi, snapping magnetik (`InteractivePreviewCanvas`), crop persisten (`SetSourceCrop` / `RemoveInput` WS), pengaturan General persisten (`AppSettingsStore` `SharedPreferences` + hook runtime penuh), dan auto-export rekaman MP4 ke Galeri via `MediaStore` (`Movies/PanggungStudio`).
- **Penguatan Multi-Device Broadcast, Keamanan & Shizuku.** Fallback port Web Remote `:8080..8085`, sensor global `passphrase=` di logcat `libobs`, teardown `StopStream` bebas deadlock, dialog-less capture Shizuku `1280x720` anti-`TransactionTooLargeException`, serta audit QA Multi-SoC (`qa/`) di Exynos 2400e dan Snapdragon 865 Root.

---

## [v0.2.0] — Hardware SRT, LAN TLS 1.3 Remote, Atomic Persistence & Broadcast Resilience

### What's New (English)

- **First-Class Hardware SRT & LAN TLS 1.3 Remote Control.** Added in-process MPEG-TS `panggung_srt_output` (H.264/HEVC AES-encrypted SRT & UDP), persistent LAN TLS 1.3 certificates (`HTTPS :8080` Web Remote & `WSS :4455` `obs-websocket v5` with QR connect and instant token rotation kick).
- **Atomic Persistence & IRL Resilience.** Added Scene Collection v2 atomic `.tmp/.bak/.corrupt` crash recovery, Dual-Loop Thermal/Network AIMD ABR, IRL Wi-Fi↔5G auto-reconnect with foreground WakeLock, and 16 KB ELF page alignment across `arm64-v8a` native libraries.

### Yang Baru (Bahasa Indonesia)

- **Hardware SRT & Kontrol Jarak Jauh LAN TLS 1.3.** Menambahkan `panggung_srt_output` MPEG-TS terenkripsi AES (H.264/HEVC SRT & UDP), sertifikat LAN TLS 1.3 persisten (`HTTPS :8080` Web Remote & `WSS :4455` `obs-websocket v5` lengkap dengan QR connect dan token rotation kick).
- **Persistensi Atomik & Ketahanan Siaran IRL.** Menambahkan pemulihan otomatis Scene Collection v2 (`.tmp/.bak/.corrupt`), ABR dual-loop Thermal/Network, auto-reconnect Wi-Fi↔5G, dan alignment halaman ELF 16 KB untuk seluruh library `arm64-v8a`.

---

## [v0.1.0] — Initial Standalone Release

Standalone live streaming & recording studio for Android 10+ · `arm64-v8a` · `io.panggung.obs`

### What's New (English)

- **Zero-Copy GLES 3.2 & 10-bit HDR Pipeline.** Cross-compiled `libobs 33.0.3` with custom `libobs-gles` (`AHardwareBuffer` → `EGLImageKHR` + `EGLSyncKHR`), `P010` / `GL_RGBA16F` 10-bit HDR PQ/HLG compositing, and hardware `MediaCodec` H.264 / HEVC / HEVC Main10 HDR / AV1 / VP9 encoding alongside `x264`, `x265 3.6`, and `libaom 3.10.0`.
- **Background-Safe Camera2 & Proportional Screen Capture.** Combined `CAMERA | MICROPHONE | MEDIA_PROJECTION` Foreground Service (`FGS=224`) so Front/Back cameras stay live in-game without Android 14–17 disconnects, paired with proportional aspect-preserving `VirtualDisplay` resize (`DisplayManager.DisplayListener`) and Per-App Internal Audio capture.
- **In-Game Floating Studio Hub & 1-Tap TikTok Portrait 9:16 Layouts.** Draggable `● LIVE` overlay pill with 1-tap `REC`, `MIC`, `CAM` (live drag, corner `◢` / `S`/`M`/`L` resize, `FRONT`/`BACK` flip, `↻ 90°` rotate, `⇄ H` / `⇅ V` mirror, `✓ DONE` lock), `LAYOUT` (`SPLIT 2`, `3-SLOT`, `GAME+PiP`, `FULL CAM` with 100% true aspect ratio), and `SCENE` switching.
- **Adaptive 3-Tier Jetpack Compose UI.** Seamless Phone Portrait, Compact 3-Column Landscape, and Tablet / Samsung DeX Full-Sidebar layouts, Orientation Lock (`AUTO`/`PORT`/`LAND`), interactive touch preview with magnetic snap, `obs-websocket v5` (`:4455`), Lua 5.4 scripting, USB UVC, NDI® BYOR, SpeexDSP noise suppression, and Thermal Governor.

### Yang Baru (Bahasa Indonesia)

- **Engine GLES 3.2 Zero-Copy & 10-bit HDR.** Ditenagai `libobs 33.0.3`, `libobs-gles` (`AHardwareBuffer`), komposisi 10-bit HDR PQ/HLG, serta encoder hardware `MediaCodec` (H.264, HEVC, HEVC HDR, AV1, VP9) dan software (`x264`, `x265`, `libaom`).
- **Kamera Aktif Saat Main Game & Screen Capture Proporsional.** Izin FGS gabungan (`FGS=224`) menjaga kamera depan/belakang tetap hidup di dalam game, lengkap dengan auto-resize layar proporsional bebas bar hitam & audio internal game.
- **Floating Studio Hub In-Game & Preset Layout TikTok 9:16.** Pil melayang `● LIVE` untuk kontrol `REC`, `MIC`, `CAM` (drag posisi, resize sudut `◢` / `S·M·L`, ganti `FRONT`/`BACK`, rotate `↻ 90°`, flip `⇄ H`/`⇅ V`), dan 1-tap `LAYOUT` (`SPLIT 2`, `3-SLOT`, `GAME+PiP`, `FULL CAM`) langsung dari dalam game.
- **UI Adaptif 3-Mode & Kontrol Lengkap.** Mendukung HP Portrait, Landscape 3-Kolom, dan Tablet/Samsung DeX, kunci orientasi, preview sentuh magnetik, `obs-websocket v5` (`:4455`), Lua 5.4, USB UVC, NDI®, SpeexDSP, dan Thermal Governor.
