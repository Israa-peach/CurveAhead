import requests
import time
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:8000"


def iso_now():
    return datetime.utcnow().isoformat() + "Z"


def main():
    # 1) Start a session
    start_res = requests.post(f"{BASE_URL}/sessions/start", json={
        "driver_id": "driver_1",
        "route_type": "CITY"
    })
    start_data = start_res.json()
    session_id = start_data["session_id"]
    print("Started session:", session_id)

    # 2) Normal driving (no events)
    print("\n--- Normal driving, no events expected ---")
    for i in range(3):
        telem = {
            "timestamp": iso_now(),
            "speed_kmh": 50,
            "accel_ms2": -0.5,
            "yaw_rate_deg_s": 5.0,
            "speed_limit_kmh": 50
        }
        r = requests.post(f"{BASE_URL}/sessions/{session_id}/telemetry", json=telem)
        print("Telemetry:", r.json())
        time.sleep(1)

    # 3) Harsh brake event
    print("\n--- Harsh brake, coach should speak ---")
    telem = {
        "timestamp": iso_now(),
        "speed_kmh": 60,
        "accel_ms2": -4.0,  # <= HARSH_BRAKE_THRESHOLD
        "yaw_rate_deg_s": 3.0,
        "speed_limit_kmh": 50
    }
    r = requests.post(f"{BASE_URL}/sessions/{session_id}/telemetry", json=telem)
    print("Telemetry:", r.json())
    time.sleep(1)

    # 4) Sharp turn event
    print("\n--- Sharp turn, coach should (maybe) speak if cooldown passed ---")
    telem = {
        "timestamp": iso_now(),
        "speed_kmh": 40,
        "accel_ms2": -1.0,
        "yaw_rate_deg_s": 30.0,  # >= SHARP_TURN_YAW_THRESHOLD
        "speed_limit_kmh": 50
    }
    r = requests.post(f"{BASE_URL}/sessions/{session_id}/telemetry", json=telem)
    print("Telemetry:", r.json())
    time.sleep(1)

    # 5) Long overspeed episode (simulate ~70 seconds)
    print("\n--- Long overspeed, coach should warn once after ~60s ---")
    start = datetime.utcnow()
    while True:
        now = datetime.utcnow()
        telem = {
            "timestamp": now.isoformat() + "Z",
            "speed_kmh": 90,          # over limit
            "accel_ms2": 0.2,
            "yaw_rate_deg_s": 2.0,
            "speed_limit_kmh": 70
        }
        r = requests.post(f"{BASE_URL}/sessions/{session_id}/telemetry", json=telem)
        data = r.json()
        print("Telemetry:", data)
        if data.get("coach_message"):
            print(">>> COACH SPOKE:", data["coach_message"])
        if (now - start).total_seconds() > 70:
            break
        time.sleep(5)

    # 6) End session + summary
    print("\n--- Ending session ---")
    end_res = requests.post(f"{BASE_URL}/sessions/{session_id}/end")
    print("Summary:", end_res.json())


if __name__ == "__main__":
    main()
