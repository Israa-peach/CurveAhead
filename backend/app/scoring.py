from typing import Dict, Any, List


def compute_stats(events: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Count how many times each event type happened.
    Example return:
    {
        "HARSH_BRAKE": 3,
        "OVERSPEED": 5,
        "RED_LIGHT_IGNORED": 1
    }
    """
    stats: Dict[str, int] = {}
    for ev in events:
        ev_type = ev.get("type", "UNKNOWN")
        stats[ev_type] = stats.get(ev_type, 0) + 1
    return stats


def compute_score(events: List[Dict[str, Any]]) -> int:
    """
    Very simple scoring:
    - Start from 100
    - Subtract points based on event type and intensity
    - Clamp between 0 and 100
    """
    score = 100

    for ev in events:
        ev_type = ev.get("type", "")
        intensity = ev.get("intensity", 1.0) or 1.0  # default 1.0 if None

        if ev_type == "HARSH_BRAKE":
            score -= 5
        elif ev_type == "SHARP_TURN":
            score -= 3
        elif ev_type == "OVERSPEED":
            score -= int(2 * intensity)
        elif ev_type == "RED_LIGHT_IGNORED":
            score -= 20
        else:
            # Unknown event: small penalty
            score -= 1

    if score < 0:
        score = 0
    if score > 100:
        score = 100

    return score
