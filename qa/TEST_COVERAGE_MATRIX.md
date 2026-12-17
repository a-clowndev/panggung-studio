# Master Test Coverage Matrix (`v0.3.0-alpha.1`)

## Exact Inventory-Denominated Metrics (Post `BUG-001` & `BUG-002` Verification)

| Metric | Numerator / Denominator | Percentage | Notes |
| --- | --- | --- | --- |
| **Inventory Coverage** | `37 / 37` top-level features mapped | **100.0%** | Covers 82 JNI, 63 WS handlers, 16 C plugins, 155 UI elements + Persistent General Settings |
| **Executed Feature Test Coverage** | `33 / 37` features executed | **89.2%** | 2 BLOCKED (UVC, NDI), 2 PARTIAL/NOT_TESTED (live Screen AHB consent, real cellular handoff) |
| **Feature Pass Rate (of executed)** | `32 / 33` PASS (`1 PARTIAL`) | **97.0%** | `BUG-002`, `FEAT-027` Gallery MediaStore & `FEAT-037` General Settings persistence **PASS** on `SM-G780G`; only `FEAT-012` live MediaProjection consent remains `PARTIAL` |
| **UI Interaction Pass Rate** | `19 / 19` stages (`12/12` + `7/7`) | **100.0%** | `BUG-001`, `BUG-003`, & `FLK-001` all closed — `ui_tap_e2e_test.py` passed `12/12` on `SM-S721B` |
| **Flow Transition Coverage** | `16 / 16` PASS | **100.0%** | `FLOW-11` (Scene + Crop + TLS Cert persistence across `force-stop`) now **100% PASS** |
| **Regression Pass Rate** | `12 / 12` executed runs PASS | **100.0%** | All suites (`e2e`, `ui_tap` `12/12`, `barbar`, `stress`, `SRT`, `zerocopy`, `SSIM`, `soak`, `s20fe_snapdragon_root` `9/9`, `dual_hdr`, `multi_device_brutal` `7/7`, `s20fe_general_settings_gallery`) 100% PASS |
| **Security Test Pass Rate** | `10 / 10` security controls PASS | **100.0%** | Includes Root-created real in-sandbox symlink escape (`S06`) blocked on `SM-G780G`; zero leaks, zero crashes |
| **Device Coverage** | `2 / 5` target device classes tested | **40.0%** | `SM-S721B` (Exynos 2400e / Xclipse 940) + `SM-G780G` (Qualcomm Snapdragon 865 / Adreno 650, Magisk Root) |
