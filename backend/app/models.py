from pydantic import BaseModel
from typing import Optional, Any, List, Dict


class StartSessionRequest(BaseModel):
    driver_id: str
    route_type: str  # e.g. "CITY", "HIGHWAY"


class StartSessionResponse(BaseModel):
    session_id: str
    started_at: str


class Event(BaseModel):
    timestamp: str
    type: str                # e.g. "HARSH_BRAKE", "OVERSPEED", "RED_LIGHT_IGNORED"
    intensity: Optional[float] = None   # how strong the event is (0.0–1.0, for example)
    metadata: Optional[dict] = None     # extra info if needed


class AddEventResponse(BaseModel):
    session_id: str
    total_events: int
    message: str


class SessionStatus(BaseModel):
    session_id: str
    driver_id: str
    route_type: str
    started_at: str
    ended_at: Optional[str]
    current_score: int
    events_count: int
    recent_events: List[Event]
    coach_message: str

class SessionSummary(BaseModel):
    session_id: str
    driver_id: str
    route_type: str
    started_at: str
    ended_at: Optional[str]
    final_score: int
    events_count: int
    stats: Dict[str, int]
    coach_summary: str


class SessionHistoryItem(BaseModel):
    session_id: str
    started_at: str
    ended_at: Optional[str]
    final_score: int
    route_type: str


class DriverHistory(BaseModel):
    driver_id: str
    sessions: List[SessionHistoryItem]

class TelemetrySample(BaseModel):
    timestamp: str
    speed_kmh: float           # current speed
    accel_ms2: float           # longitudinal acceleration (m/s²)
    yaw_rate_deg_s: float      # turn rate (deg/s) or rad/s if you prefer
    speed_limit_kmh: Optional[float] = None  # optional for now


class TelemetryResponse(BaseModel):
    session_id: str
    speed_kmh: float
    detected_events: List[Event]
    current_score: int
    coach_message: Optional[str] = None