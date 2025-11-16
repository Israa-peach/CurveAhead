from typing import Dict
from datetime import datetime, timedelta


def generate_coach_message(score: int, stats: Dict[str, int]) -> str:
    """
    Generate a simple coaching message based on score and stats.
    Priority-based rules.
    """
    red_lights = stats.get("RED_LIGHT_IGNORED", 0)
    harsh_brakes = stats.get("HARSH_BRAKE", 0)
    overspeeds = stats.get("OVERSPEED", 0)

    if red_lights > 0:
        return (
            "You ignored a red light. This is extremely dangerous. "
            "Make sure to stop completely at intersections."
        )

    if harsh_brakes >= 3:
        return (
            "You are braking too late and too hard. "
            "Try to keep a larger safety distance and anticipate traffic earlier."
        )

    if overspeeds >= 3:
        return (
            "You frequently exceed the speed limit. "
            "Reducing your speed will significantly lower your risk and improve your score."
        )

    if score >= 85:
        return (
            "Great driving! Your behavior is generally smooth and safe. "
            "Keep this level of attention and anticipation."
        )

    if score <= 60:
        return (
            "Your driving behavior shows several risk factors. "
            "Focus on smoother braking and respecting speed limits to improve your safety."
        )

    return "Keep focusing on smooth braking and consistent respect of speed limits."

def parse_iso(ts: str) -> datetime:
    # Helper: tolerant ISO parser
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def maybe_generate_realtime_message(
    coach_state: Dict[str, any],
    telemetry_timestamp: str,
    new_events: list,
    score: int,
    stats: Dict[str, int],
) -> str | None:
    """
    Decide whether to send a real-time coach message now.
    Conditions:
    - Immediately after HARSH_BRAKE or SHARP_TURN (with cooldown)
    - After ~60s of continuous OVERSPEED (one warning per overspeed episode)
    """

    now = parse_iso(telemetry_timestamp)

    last_message_ts = coach_state.get("last_message_ts")
    overspeed_start_ts = coach_state.get("overspeed_start_ts")
    overspeed_warned = coach_state.get("overspeed_warned", False)

    COOLDOWN_SECONDS = 15      # min delay between messages
    LONG_OVERSPEED_SECONDS = 60

    # 1) If we recently oversped:
    has_overspeed_event = any(ev.get("type") == "OVERSPEED" for ev in new_events)

    # Update overspeed episode state
    if has_overspeed_event:
        if overspeed_start_ts is None:
            # Start of new overspeed episode
            overspeed_start_ts = now
            overspeed_warned = False
    else:
        # No overspeed now -> reset episode
        overspeed_start_ts = None
        overspeed_warned = False

    # 2) Check cooldown
    can_speak = False
    if last_message_ts is None:
        can_speak = True
    else:
        if (now - last_message_ts).total_seconds() >= COOLDOWN_SECONDS:
            can_speak = True

    message: str | None = None

    # 3) Immediate feedback for harsh events (harsh brake / sharp turn)
    if can_speak:
        has_harsh_brake = any(ev.get("type") == "HARSH_BRAKE" for ev in new_events)
        has_sharp_turn = any(ev.get("type") == "SHARP_TURN" for ev in new_events)

        if has_harsh_brake:
            message = (
                "You just braked very hard. Try to anticipate traffic earlier and "
                "keep a larger distance to avoid emergency braking."
            )
        elif has_sharp_turn:
            message = (
                "That was a sharp turn. Slow down more before the curve to keep "
                "better control and stability."
            )

    # 4) Long overspeed coaching (e.g. after 60s of overspeed)
    if message is None and overspeed_start_ts is not None and not overspeed_warned:
        duration = (now - overspeed_start_ts).total_seconds()
        if duration >= LONG_OVERSPEED_SECONDS and can_speak:
            message = (
                "You have been driving over the speed limit for a while. "
                "Reducing your speed will significantly improve your safety and driver score."
            )
            overspeed_warned = True

    # 5) If still no specific message, we stay silent
    # (or you could occasionally use the global rule-based message, but not required)

    # Update coach_state before returning
    if message is not None:
        coach_state["last_message_ts"] = now

    coach_state["overspeed_start_ts"] = overspeed_start_ts
    coach_state["overspeed_warned"] = overspeed_warned

    return message
