from fastapi import FastAPI, HTTPException
from typing import Dict, Any, List
import uuid
from datetime import datetime

from .models import (
    StartSessionRequest,
    StartSessionResponse,
    Event,
    AddEventResponse,
    SessionStatus,
    SessionSummary,
    DriverHistory,
    SessionHistoryItem,
    TelemetrySample,
    TelemetryResponse,
)

from .scoring import compute_stats, compute_score
from .coach import generate_coach_message, maybe_generate_realtime_message
from .telemetry import detect_events_from_telemetry
# from .vision_stub import simulate_vision_events


app = FastAPI()

# "Database" in memory for the hackathon
SESSIONS: Dict[str, Dict[str, Any]] = {}



# ---------- ROUTES ----------

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/sessions/start", response_model=StartSessionResponse)
def start_session(payload: StartSessionRequest):
    """
    Start a new driving session and store it in memory.
    """
    session_id = str(uuid.uuid4())
    started_at = datetime.utcnow().isoformat()

    SESSIONS[session_id] = {
        "driver_id": payload.driver_id,
        "route_type": payload.route_type,
        "started_at": started_at,
        "events": [],        # list of Event dicts
        "ended_at": None,
        "last_telemetry": None,
        "coach_state": {
            "last_message_ts": None,        # last time we spoke
            "overspeed_start_ts": None,     # when long overspeed started
            "overspeed_warned": False,      # did we already warn for this overspeed episode?
        },
    }

    return StartSessionResponse(
        session_id=session_id,
        started_at=started_at
    )


@app.post("/sessions/{session_id}/events", response_model=AddEventResponse)
def add_event(session_id: str, event: Event):
    """
    Add a driving event (e.g. HARSH_BRAKE, OVERSPEED) to an existing session.
    """
    # Check that the session exists
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    # Convert Pydantic model to dict and store it
    SESSIONS[session_id]["events"].append(event.dict())

    return AddEventResponse(
        session_id=session_id,
        total_events=len(SESSIONS[session_id]["events"]),
        message="Event added successfully"
    )


@app.get("/sessions/{session_id}/status", response_model=SessionStatus)
def get_session_status(session_id: str):
    """
    Return current state of the session:
    - basic info
    - current score
    - last events
    - coach message
    """
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    session = SESSIONS[session_id]
    events = session["events"]

    # Compute score & stats based on events
    stats = compute_stats(events)
    score = compute_score(events)
    coach_message = generate_coach_message(score, stats)

    # Take last 5 events as "recent"
    recent_events = [Event(**e) for e in events[-5:]]

    return SessionStatus(
        session_id=session_id,
        driver_id=session["driver_id"],
        route_type=session["route_type"],
        started_at=session["started_at"],
        ended_at=session["ended_at"],
        current_score=score,
        events_count=len(events),
        recent_events=recent_events,
        coach_message=coach_message
    )

@app.post("/sessions/{session_id}/end", response_model=SessionSummary)
def end_session(session_id: str):
    """
    Mark a session as ended, compute final score and summary.
    """
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    session = SESSIONS[session_id]
    events = session["events"]

    # Compute stats & score
    stats = compute_stats(events)
    final_score = compute_score(events)
    coach_summary = generate_coach_message(final_score, stats)

    ended_at = datetime.utcnow().isoformat()
    session["ended_at"] = ended_at
    session["final_score"] = final_score
    session["stats"] = stats
    session["coach_summary"] = coach_summary

    return SessionSummary(
        session_id=session_id,
        driver_id=session["driver_id"],
        route_type=session["route_type"],
        started_at=session["started_at"],
        ended_at=ended_at,
        final_score=final_score,
        events_count=len(events),
        stats=stats,
        coach_summary=coach_summary,
    )

@app.get("/sessions/{session_id}/summary", response_model=SessionSummary)
def get_session_summary(session_id: str):
    """
    Return the final (or current) summary of a session.
    If final score/stats are not stored yet, compute them on the fly.
    """
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    session = SESSIONS[session_id]
    events = session["events"]

    stats = session.get("stats") or compute_stats(events)
    final_score = session.get("final_score") or compute_score(events)
    coach_summary = session.get("coach_summary") or generate_coach_message(final_score, stats)
    ended_at = session.get("ended_at")

    # Option : si pas encore fini, on peut auto-set ended_at ici.
    if ended_at is None:
        ended_at = datetime.utcnow().isoformat()
        session["ended_at"] = ended_at
        session["final_score"] = final_score
        session["stats"] = stats
        session["coach_summary"] = coach_summary

    return SessionSummary(
        session_id=session_id,
        driver_id=session["driver_id"],
        route_type=session["route_type"],
        started_at=session["started_at"],
        ended_at=ended_at,
        final_score=final_score,
        events_count=len(events),
        stats=stats,
        coach_summary=coach_summary,
    )
@app.get("/drivers/{driver_id}/history", response_model=DriverHistory)
def get_driver_history(driver_id: str):
    """
    Return list of past sessions for a given driver_id.
    Computes final_score on the fly if not already stored.
    """
    sessions_items: List[SessionHistoryItem] = []

    for sess_id, sess in SESSIONS.items():
        if sess["driver_id"] != driver_id:
            continue

        events = sess["events"]
        final_score = sess.get("final_score")
        if final_score is None:
            stats = compute_stats(events)
            final_score = compute_score(events)
        sessions_items.append(
            SessionHistoryItem(
                session_id=sess_id,
                started_at=sess["started_at"],
                ended_at=sess.get("ended_at"),
                final_score=final_score,
                route_type=sess["route_type"],
            )
        )

    return DriverHistory(
        driver_id=driver_id,
        sessions=sessions_items,
    )
 
@app.post("/sessions/{session_id}/telemetry", response_model=TelemetryResponse)
def push_telemetry(session_id: str, telemetry: TelemetrySample):
    """
    Receive raw telemetry from the mobile app (speed, accel, yaw...),
    detect driving events, update score, and *maybe* send a coach message
    only on significant events or long overspeed.
    """
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    session = SESSIONS[session_id]
    coach_state = session.get("coach_state", {})

    telemetry_dict = telemetry.dict()

    # 1) Detect events from this telemetry
    new_events_dicts = detect_events_from_telemetry(session, telemetry_dict)

    # 2) Store generated events
    for ev in new_events_dicts:
        session["events"].append(ev)

    all_events = session["events"]

    # 3) Recompute stats & score
    stats = compute_stats(all_events)
    current_score = compute_score(all_events)

    # 4) Decide if we send a coach message now
    #    (if None, UI should not display anything)
    coach_message = maybe_generate_realtime_message(
        coach_state=coach_state,
        telemetry_timestamp=telemetry.timestamp,
        new_events=new_events_dicts,
        score=current_score,
        stats=stats,
    )

    # store updated coach_state back into session
    session["coach_state"] = coach_state

    new_events_models = [Event(**ev) for ev in new_events_dicts]

    return TelemetryResponse(
        session_id=session_id,
        speed_kmh=telemetry.speed_kmh,
        detected_events=new_events_models,
        current_score=current_score,
        coach_message=coach_message,   # can be None = no new message
    )
