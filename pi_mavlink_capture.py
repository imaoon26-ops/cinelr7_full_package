
# pi_mavlink_capture.py
# Tailored capture daemon for CineLR7 build; captures RGB + MLX90640 + MAVLink metadata.
# Usage: sudo python3 pi_mavlink_capture.py --serial /dev/ttyAMA1 --baud 115200 --outdir captures

import argparse, os, time, json, threading
from pymavlink import mavutil
from picamera2 import Picamera2
from mlx90640 import MLX90640
import numpy as np, cv2
from datetime import datetime

parser = argparse.ArgumentParser()
parser.add_argument("--serial", default="/dev/ttyAMA1")
parser.add_argument("--baud", type=int, default=115200)
parser.add_argument("--outdir", default="captures")
parser.add_argument("--interval", type=float, default=1.0, help="capture interval seconds")
args = parser.parse_args()

os.makedirs(args.outdir, exist_ok=True)
mav = mavutil.mavlink_connection(args.serial, baud=args.baud)
print("Waiting for heartbeat...")
mav.wait_heartbeat(timeout=30)
print("Connected to MAVLink")

state = {"lat": None, "lon": None, "alt": None, "roll": None, "pitch": None, "yaw": None}

def mav_thread():
    while True:
        msg = mav.recv_match(blocking=True, timeout=1)
        if not msg:
            continue
        t = msg.get_type()
        if t == "GLOBAL_POSITION_INT":
            state["lat"] = msg.lat / 1e7
            state["lon"] = msg.lon / 1e7
            state["alt"] = msg.relative_alt / 1000.0
        elif t == "ATTITUDE":
            state["roll"] = msg.roll
            state["pitch"] = msg.pitch
            state["yaw"] = msg.yaw

threading.Thread(target=mav_thread, daemon=True).start()

picam2 = Picamera2()
picam2.configure(picam2.create_still_configuration({"size": (1920,1080)}))
picam2.start()
time.sleep(1.0)

mlx = MLX90640()
mlx.refresh_rate = MLX90640.REFRESH_8_HZ

idx = 0
try:
    while True:
        frame = picam2.capture_array()
        rgb_path = os.path.join(args.outdir, f"rgb_{idx:06d}.jpg")
        cv2.imwrite(rgb_path, frame[:, :, ::-1])
        raw = np.zeros((24*32,), dtype=float)
        mlx.getFrame(raw)
        thermal = raw.reshape((24,32))
        thermal_path = os.path.join(args.outdir, f"thermal_{idx:06d}.npy")
        np.save(thermal_path, thermal)
        meta = {
            "timestamp": datetime.utcnow().isoformat()+"Z",
            "lat": state.get("lat"),
            "lon": state.get("lon"),
            "alt": state.get("alt"),
            "roll": state.get("roll"),
            "pitch": state.get("pitch"),
            "yaw": state.get("yaw"),
            "rgb": os.path.basename(rgb_path),
            "thermal": os.path.basename(thermal_path)
        }
        meta_path = os.path.join(args.outdir, f"meta_{idx:06d}.json")
        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=2)
        print("Saved:", rgb_path, thermal_path)
        idx += 1
        time.sleep(args.interval)
except KeyboardInterrupt:
    print("Stopped")
finally:
    picam2.stop()
