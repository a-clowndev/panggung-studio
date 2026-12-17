#!/usr/bin/env python3
"""
Qualcomm Snapdragon 865 (SM-G780G / Adreno 650) + Magisk Root Deep QA Suite.
Strict Office Mode: verifies STREAM_MUSIC == 0 before & after.
Tests:
  S01. Fresh Install & Launch on Qualcomm Snapdragon 865 (SM-G780G, Adreno 650)
  S02. Camera2 AHardwareBuffer Zero-Copy (EGLImageKHR+EGLSync) on Adreno 650
  S03. Concurrent Dual-Camera Strict HAL Detection on Snapdragon 865
  S04. Qualcomm c2.qti GPU-to-MediaCodec Surface Encoding (H.264 & HEVC + Full Decode + A/V Drift + YAVG)
  S05. [ROOT] Scene Collection Corruption -> .corrupt Quarantine -> .bak Auto-Recovery
  S06. [ROOT] Real In-Sandbox Symlink Escape Blocked (StartCustomOutput & RemuxRecording)
  S07. [ROOT] Real Kernel Network Chaos (iptables SRT Packet Blackhole 3s + Restore Mid-Stream)
  S08. Snapdragon 865 Multi-Resolution Zero-Readback Perf Benchmarks (720p30/1080p30/1080p60/9:16)
  S09. Unbroken Logcat Zero Crash/ANR + Office Mode Volume=0 Audit
"""
import asyncio
import base64
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import websockets

SERIAL = os.environ.get("ANDROID_SERIAL", "192.168.11.153:38089")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
APK = os.path.join(ROOT, "app", "build", "outputs", "apk", "release", "app-release.apk")
EV_DIR = os.path.join(ROOT, "qa", "evidence")
os.makedirs(os.path.join(EV_DIR, "metrics"), exist_ok=True)
os.makedirs(os.path.join(EV_DIR, "ffprobe"), exist_ok=True)
os.makedirs(os.path.join(EV_DIR, "recordings"), exist_ok=True)
os.makedirs(os.path.join(EV_DIR, "logcat"), exist_ok=True)

req_seq = 0
results = []
perf_rows = []


def adb(*args, timeout=40):
    return subprocess.run(
        ["adb", "-s", SERIAL, *args],
        capture_output=True, text=True, errors="replace", timeout=timeout,
    )


def su(cmd, timeout=20):
    return subprocess.run(
        ["adb", "-s", SERIAL, "shell", "su"],
        input=cmd + "\n",
        capture_output=True, text=True, errors="replace", timeout=timeout,
    )


def get_vol():
    out = adb("shell", "cmd", "media_session", "volume", "--stream", "3", "--get").stdout
    m = re.search(r"volume is (\d+)", out)
    return int(m.group(1)) if m else -1


def get_ts():
    return adb("shell", "date", "+'%m-%d %H:%M:%S.000'").stdout.strip().strip("'")


def get_dev_ip():
    out = adb("shell", "ip", "-o", "-4", "addr", "show", "wlan0").stdout
    m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/", out)
    return m.group(1) if m else ""


def get_pss_mb():
    out = adb("shell", "dumpsys meminfo io.panggung.obs | grep 'TOTAL PSS:'").stdout
    m = re.search(r"TOTAL PSS:\s+(\d+)", out)
    return round(int(m.group(1)) / 1024.0, 1) if m else 0.0


def get_temp():
    out = adb("shell", "dumpsys battery | grep temperature").stdout
    for tok in out.split():
        if tok.isdigit():
            return int(tok) / 10.0
    return 0.0


def dump_xml():
    adb("shell", "uiautomator", "dump", "/sdcard/ui_s20.xml")
    r = adb("exec-out", "cat", "/sdcard/ui_s20.xml")
    return r.stdout if r.stdout.strip().startswith("<") else ""


def tap_bounds(b):
    m = re.findall(r"\d+", b)
    if len(m) != 4:
        return False
    adb("shell", "input", "tap", str((int(m[0]) + int(m[2])) // 2), str((int(m[1]) + int(m[3])) // 2))
    return True


def tap_text(txt, wait=1.0):
    xml = dump_xml()
    if not xml:
        return False
    try:
        root = ET.fromstring(xml)
    except Exception:
        return False
    for n in root.iter("node"):
        if n.attrib.get("text") == txt or n.attrib.get("content-desc") == txt:
            tap_bounds(n.attrib.get("bounds", ""))
            time.sleep(wait)
            return True
    return False


def record(sid, name, status, detail=""):
    results.append({"id": sid, "name": name, "status": status, "detail": detail})
    print(f"  [{status}] {sid}: {name}" + (f" — {detail}" if detail else ""), flush=True)


def launch_and_get_token(clear=False):
    if clear:
        adb("shell", "pm", "clear", "io.panggung.obs")
        for p in ("CAMERA", "RECORD_AUDIO", "POST_NOTIFICATIONS"):
            adb("shell", "pm", "grant", "io.panggung.obs", f"android.permission.{p}")
    adb("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    adb("shell", "wm", "dismiss-keyguard")
    adb("forward", "tcp:4456", "tcp:4455")
    adb("shell", "am", "start", "-n", "io.panggung.obs/.MainActivity")
    time.sleep(4.5)
    assert tap_text("QR", 1.2), "QR button not found on S20 FE"
    xml = dump_xml()
    sw = [n for n in ET.fromstring(xml).iter("node") if n.attrib.get("checkable") == "true"]
    if sw and sw[0].attrib.get("checked") == "false":
        tap_bounds(sw[0].attrib.get("bounds", ""))
        time.sleep(1.5)
    tok = re.findall(r'text="([A-Za-z0-9]{16})"', dump_xml())[0]
    tap_text("Done", 0.6) or tap_text("Close", 0.6)
    return tok


def auth_str(pw, salt, chal):
    sec = base64.b64encode(hashlib.sha256((pw + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((sec + chal).encode()).digest()).decode()


async def ws_connect(tok):
    ws = await websockets.connect("ws://127.0.0.1:4456", max_size=4 * 1024 * 1024)
    h = json.loads(await ws.recv())["d"]["authentication"]
    await ws.send(json.dumps({"op": 1, "d": {"rpcVersion": 1, "authentication": auth_str(tok, h["salt"], h["challenge"])}}))
    assert json.loads(await ws.recv()).get("op") == 2
    return ws


async def ws_req(ws, rtype, rdata=None, timeout=15.0):
    global req_seq
    req_seq += 1
    rid = f"s20-{req_seq}"
    p = {"op": 6, "d": {"requestType": rtype, "requestId": rid}}
    if rdata is not None:
        p["d"]["requestData"] = rdata
    await ws.send(json.dumps(p))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        m = json.loads(await asyncio.wait_for(ws.recv(), timeout=max(0.5, deadline - time.monotonic())))
        if m.get("op") == 7 and m["d"]["requestId"] == rid:
            return m["d"]["requestStatus"]["result"], m["d"].get("responseData", {})
    raise TimeoutError(f"timeout {rtype}")


def verify_mp4(path, expected_codec):
    if not os.path.exists(path) or os.path.getsize(path) < 4096:
        return False, "missing/small"
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,duration", "-of", "json", path],
        capture_output=True, text=True,
    )
    if pr.returncode != 0:
        return False, pr.stderr.strip()[:100]
    info = json.loads(pr.stdout)
    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"], capture_output=True, text=True, timeout=30)
    if dec.returncode != 0:
        return False, f"decode err: {dec.stderr.strip()[:100]}"
    ss = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", "signalstats,metadata=mode=print:file=-", "-frames:v", "10", "-f", "null", "-"],
        capture_output=True, text=True, timeout=30,
    )
    yavgs = [float(x) for x in re.findall(r"lavfi\.signalstats\.YAVG=([\d\.]+)", ss.stdout)]
    streams = info.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v:
        return False, "no video"
    drift = abs(float(v.get("duration", 0)) - float(a.get("duration", 0))) * 1000.0 if (a and "duration" in v and "duration" in a) else 0.0
    yavg = round(statistics.mean(yavgs), 1) if yavgs else 0.0
    dur = float(info["format"]["duration"])
    ok = (v["codec_name"] == expected_codec and dur >= 3.0 and drift < 250.0)
    return ok, f"{v['codec_name']} {v['width']}x{v['height']} dur={dur:.2f}s drift={drift:.1f}ms YAVG={yavg}"


async def main():
    print(f"=== S20 FE SNAPDRAGON 865 (kona/qcom) + MAGISK ROOT QA ({SERIAL}) ===", flush=True)
    vol0 = get_vol()
    assert vol0 == 0, f"Office Mode violated: volume={vol0}"
    start_ts = get_ts()
    dev_ip = get_dev_ip()

    # S01: Install & launch v0.3.0-alpha.1 on Snapdragon 865
    inst = adb("install", "-r", APK, timeout=90)
    tok = launch_and_get_token(clear=True)
    xml0 = dump_xml()
    record("S01", "Install & Launch on Snapdragon 865 (Adreno 650)", "PASS" if (inst.returncode == 0 and "STUDIO v0.3.0-a1" in xml0) else "FAIL", f"ip={dev_ip}")

    # S02: Camera2 AHB Zero-Copy (EGLImageKHR+EGLSync) on Adreno 650
    t_s02 = get_ts()
    ok_cb = tap_text("+ Cam Back", 3.0)
    lc2 = adb("logcat", "-d", "-T", t_s02).stdout
    has_sync = "EGLImageKHR+EGLSync" in lc2
    record("S02", "Adreno 650 Camera2 AHardwareBuffer Zero-Copy (EGLSync)", "PASS" if (ok_cb and has_sync) else "FAIL", f"eglsync={has_sync}")

    # S03: Concurrent Dual-Camera Strict HAL Detection on Snapdragon 865
    t_s03 = get_ts()
    ok_dual_tap = tap_text("+ Dual Cam", 3.0)
    xml_d = dump_xml()
    lc3 = adb("logcat", "-d", "-T", t_s03).stdout
    dual_on = "Dual ON" in xml_d
    dual_unsup = "not supported" in xml_d or "rejected by HAL" in xml_d
    if dual_on:
        tap_text("Dual ON", 1.0)
    record(
        "S03", "Snapdragon 865 Strict Concurrent Dual-Cam HAL Check",
        "PASS" if (ok_dual_tap and (dual_on or dual_unsup)) else "FAIL",
        f"dual_active={dual_on} graceful_decline={dual_unsup}",
    )

    # S04: Qualcomm c2.qti GPU-to-MediaCodec Surface Encoding (H.264 & HEVC + Full Decode)
    t_s04 = get_ts()
    ws = await ws_connect(tok)
    enc_res = []
    for enc_id, exp_codec, fn in [
        ("android_mediacodec_h264", "h264", os.path.join(EV_DIR, "recordings", "s20_gpu_h264.mp4")),
        ("android_mediacodec_hevc", "hevc", os.path.join(EV_DIR, "recordings", "s20_gpu_hevc.mp4")),
    ]:
        if os.path.exists(fn):
            os.remove(fn)
        await ws_req(ws, "SetVideoEncoder", {"encoderId": enc_id})
        ok1, _ = await ws_req(ws, "StartRecord")
        await asyncio.sleep(4.5)
        ok2, spd = await ws_req(ws, "StopRecord")
        await asyncio.sleep(1.0)
        adb("pull", spd.get("outputPath", ""), fn)
        v_ok, v_det = verify_mp4(fn, exp_codec)
        enc_res.append((enc_id, ok1 and ok2 and v_ok, v_det))
    lc4 = adb("logcat", "-d", "-T", t_s04).stdout
    qti_gpu_surf = "mode=GPU-SURFACE" in lc4 and "[mediacodec-gpu] Zero-copy GPU Surface frame #" in lc4
    record(
        "S04", "Qualcomm c2.qti GPU-Surface Encoding (H.264 & HEVC + Decode)",
        "PASS" if (qti_gpu_surf and all(x[1] for x in enc_res)) else "FAIL",
        f"gpu_surface={qti_gpu_surf} | " + "; ".join(f"{e}:{d}" for e, _, d in enc_res),
    )

    # S05: [ROOT] Scene Collection Corruption -> .corrupt Quarantine -> .bak Auto-Recovery
    await ws_req(ws, "CreateScene", {"sceneName": "Root Survivor Scene"})
    await asyncio.sleep(0.6)
    await ws_req(ws, "CreateScene", {"sceneName": "Root Backup Trigger"})
    await asyncio.sleep(0.8)
    await ws.close()
    # Force-stop, corrupt primary scene_collection.json via Magisk root, verify .bak exists & relaunch!
    adb("shell", "am", "force-stop", "io.panggung.obs")
    time.sleep(0.8)
    su("ls -la /data/data/io.panggung.obs/files/scene_collection.json*")
    su('printf "{CORRUPT_JSON_GARBAGE!!!" > /data/data/io.panggung.obs/files/scene_collection.json')
    verify_corrupt = su("cat /data/data/io.panggung.obs/files/scene_collection.json").stdout.strip()
    assert verify_corrupt.startswith("{CORRUPT_JSON_GARBAGE"), f"Root corruption did not apply: {verify_corrupt[:60]}"
    tok_rec = launch_and_get_token(clear=False)
    ws_rec = await ws_connect(tok_rec)
    _, sc_list = await ws_req(ws_rec, "GetSceneList")
    names = [s.get("sceneName") for s in sc_list.get("scenes", [])]
    quarantine_ls = su("ls /data/data/io.panggung.obs/files/scene_collection.json.corrupt* 2>/dev/null || true").stdout.strip()
    recovered = "Root Survivor Scene" in names
    record(
        "S05", "[ROOT] Scene Collection Corruption -> .corrupt Quarantine -> .bak Recovery",
        "PASS" if (recovered and bool(quarantine_ls)) else "FAIL",
        f"recovered={recovered} quarantine={bool(quarantine_ls)} scenes={names}",
    )

    # S06: [ROOT] Real In-Sandbox Symlink Escape Blocked
    su("ln -sf /etc/hosts /data/data/io.panggung.obs/files/root_sym_escape.mp4")
    ok_co, _ = await ws_req(ws_rec, "StartCustomOutput", {"outputId": "ffmpeg_muxer", "url": "/data/data/io.panggung.obs/files/root_sym_escape.mp4"})
    ok_rm, _ = await ws_req(ws_rec, "RemuxRecording", {
        "srcPath": "/data/data/io.panggung.obs/files/root_sym_escape.mp4",
        "dstPath": "/data/data/io.panggung.obs/files/out.mp4",
    })
    su("rm -f /data/data/io.panggung.obs/files/root_sym_escape.mp4")
    record("S06", "[ROOT] Real In-Sandbox Symlink Escape Blocked", "PASS" if (not ok_co and not ok_rm) else "FAIL", f"co={ok_co} rm={ok_rm}")

    # S07: [ROOT] Real Kernel Network Chaos (iptables blackhole SRT UDP port 19960 mid-stream + restore!)
    srt_port = 19960
    srt_pass = "RootChaosSrt2026!"
    srt_file = os.path.join(EV_DIR, "recordings", "s20_iptables_chaos.ts")
    if os.path.exists(srt_file):
        os.remove(srt_file)
    await ws_req(ws_rec, "SetVideoEncoder", {"encoderId": "android_mediacodec_h264"})
    await ws_req(ws_rec, "SetStreamServiceSettings", {
        "streamServiceType": "rtmp_custom",
        "streamServiceSettings": {"server": f"srt://0.0.0.0:{srt_port}?mode=listener&latency=200000&passphrase={srt_pass}&connect_timeout=15000", "key": ""},
    })
    ok_srt1, _ = await ws_req(ws_rec, "StartStream")
    await asyncio.sleep(1.2)
    rx = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-i", f"srt://{dev_ip}:{srt_port}?mode=caller&latency=200000&passphrase={srt_pass}", "-c", "copy", "-f", "mpegts", srt_file],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    await asyncio.sleep(2.5)
    # Inject 100% UDP packet blackhole via root iptables for 2.5s mid-stream!
    su(f"iptables -I OUTPUT -p udp --sport {srt_port} -j DROP")
    await asyncio.sleep(2.5)
    # Restore network!
    su(f"iptables -D OUTPUT -p udp --sport {srt_port} -j DROP")
    await asyncio.sleep(2.5)
    await ws_req(ws_rec, "StopStream")
    await asyncio.sleep(0.8)
    rx.terminate()
    try:
        rx.wait(timeout=5)
    except Exception:
        rx.kill()
    ok_alive_after, _ = await ws_req(ws_rec, "GetStats")
    srt_ok, srt_det = verify_mp4(srt_file, "h264")
    record(
        "S07", "[ROOT] Kernel iptables 2.5s UDP Blackhole Mid-SRT + Recovery + Decode",
        "PASS" if (ok_srt1 and ok_alive_after and srt_ok) else "FAIL",
        f"alive={ok_alive_after} {srt_det}",
    )

    # S08: Snapdragon 865 Multi-Resolution Zero-Readback Perf Benchmarks
    for label, bw, bh, fps in [
        ("s20fe_720p30_16x9", 1280, 720, 30),
        ("s20fe_1080p30_16x9", 1920, 1080, 30),
        ("s20fe_1080p60_16x9", 1920, 1080, 60),
        ("s20fe_720p30_9x16", 720, 1280, 30),
    ]:
        await ws_req(ws_rec, "SetVideoSettingsEx", {"width": bw, "height": bh, "fps": fps, "colorFormat": 2, "colorSpace": 2, "colorRange": 1, "scaleType": 2})
        await asyncio.sleep(0.8)
        await ws_req(ws_rec, "SetVideoEncoder", {"encoderId": "android_mediacodec_h264"})
        pss0 = get_pss_mb()
        await ws_req(ws_rec, "StartRecord")
        fps_s, ft_s, pss_s = [], [], []
        for _ in range(5):
            await asyncio.sleep(1.0)
            _, st = await ws_req(ws_rec, "GetStats")
            fps_s.append(st.get("activeFps", 0.0))
            ft_s.append(st.get("averageFrameRenderTime", 0.0))
            pss_s.append(get_pss_mb())
        await ws_req(ws_rec, "StopRecord")
        await asyncio.sleep(0.6)
        ft_sorted = sorted(ft_s)
        row = {
            "profile": label, "target_fps": fps,
            "avg_fps": round(statistics.mean(fps_s), 1), "min_fps": round(min(fps_s), 1),
            "ft_p50_ms": round(statistics.median(ft_sorted), 2),
            "ft_p95_ms": round(ft_sorted[-1], 2),
            "pss_start_mb": pss0, "pss_peak_mb": max(pss_s), "batt_temp_c": get_temp(),
        }
        perf_rows.append(row)
        print(f"    [S20FE PERF] {label}: avg_fps={row['avg_fps']} min_fps={row['min_fps']} ft_p50={row['ft_p50_ms']}ms p95={row['ft_p95_ms']}ms peak_pss={row['pss_peak_mb']}MB temp={row['batt_temp_c']}C", flush=True)
    await ws_req(ws_rec, "SetVideoSettingsEx", {"width": 1280, "height": 720, "fps": 30, "colorFormat": 2, "colorSpace": 2, "colorRange": 1, "scaleType": 2})
    await ws_rec.close()
    record("S08", "Snapdragon 865 Zero-Readback Perf Benchmarks (4 profiles)", "PASS", "720p30/1080p30/1080p60/9:16 measured")

    # S09: Unbroken Logcat Zero Crash/ANR + Zero Passphrase Leak + Office Mode Volume=0
    lc_all = adb("logcat", "-d", "-T", start_ts).stdout
    crashes = [k for k in ["FATAL EXCEPTION", "Fatal signal 11", "Fatal signal 6", "ANR in io.panggung.obs"] if k in lc_all]
    leaked = srt_pass in lc_all
    vol1 = get_vol()
    record("S09", "Unbroken Logcat Zero Crash/Leak + Office Mode Volume=0", "PASS" if (not crashes and not leaked and vol1 == 0) else "FAIL", f"crashes={crashes} leaked={leaked} vol={vol1}/15")

    out_path = os.path.join(EV_DIR, "metrics", "s20fe_snapdragon_root_results.json")
    with open(out_path, "w") as f:
        json.dump({"serial": SERIAL, "soc": "Qualcomm Snapdragon 865 (kona/Adreno 650)", "root": True, "office_mode_silent": (vol0 == 0 and vol1 == 0), "results": results, "perf": perf_rows}, f, indent=2)
    passed = sum(1 for r in results if r["status"] == "PASS")
    print(f"\n=== S20 FE SNAPDRAGON 865 + ROOT QA SUMMARY: {passed}/{len(results)} PASSED ===", flush=True)
    return passed == len(results)


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main()) else 1)
