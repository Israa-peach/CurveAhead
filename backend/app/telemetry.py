from typing import Dict, Any, List
from datetime import datetime

# Thresholds – tweak as you like
HARSH_BRAKE_THRESHOLD = -3.0      # m/s²
SHARP_TURN_YAW_THRESHOLD = 25.0   # deg/s (example)
OVERSPEED_MARGIN_KMH = 10.0       # allowed over speed limit


def parse_iso(ts: str) -> datetime:
    # cheap helper, you can improve if needed
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def detect_events_from_telemetry(
    session: Dict[str, Any],
    telemetry: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Given a session dict and current telemetry sample (dict),
    decide if new events (HARSH_BRAKE, SHARP_TURN, OVERSPEED) should be created.
    """
    events: List[Dict[str, Any]] = []

    # Optionally store last telemetry in session for delta-based detection
    last_telemetry = session.get("last_telemetry")

    speed_kmh = telemetry["speed_kmh"]
    accel_ms2 = telemetry["accel_ms2"]
    yaw_rate_deg_s = telemetry["yaw_rate_deg_s"]
    speed_limit_kmh = telemetry.get("speed_limit_kmh")

    timestamp = telemetry["timestamp"]

    # 1) Harsh brake based on acceleration
    if accel_ms2 <= HARSH_BRAKE_THRESHOLD:
        events.append({
            "timestamp": timestamp,
            "type": "HARSH_BRAKE",
            "intensity": abs(accel_ms2) / abs(HARSH_BRAKE_THRESHOLD),
            "metadata": {
                "accel_ms2": accel_ms2,
                "speed_kmh": speed_kmh,
            }
        })

    # 2) Sharp turn based on yaw rate
    if abs(yaw_rate_deg_s) >= SHARP_TURN_YAW_THRESHOLD:
        events.append({
            "timestamp": timestamp,
            "type": "SHARP_TURN",
            "intensity": abs(yaw_rate_deg_s) / SHARP_TURN_YAW_THRESHOLD,
            "metadata": {
                "yaw_rate_deg_s": yaw_rate_deg_s,
                "speed_kmh": speed_kmh,
            }
        })

    # 3) Overspeed based on speed and speed_limit
    if speed_limit_kmh is not None:
        if speed_kmh > speed_limit_kmh + OVERSPEED_MARGIN_KMH:
            overspeed_amount = speed_kmh - speed_limit_kmh
            events.append({
                "timestamp": timestamp,
                "type": "OVERSPEED",
                "intensity": overspeed_amount / OVERSPEED_MARGIN_KMH,
                "metadata": {
                    "speed_kmh": speed_kmh,
                    "speed_limit_kmh": speed_limit_kmh,
                    "overspeed_kmh": overspeed_amount,
                }
            })

    # Save latest telemetry in session (if you want delta speed later)
    session["last_telemetry"] = telemetry

    return events
