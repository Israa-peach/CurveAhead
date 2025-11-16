# Hackathon – AI Road Safety Coach

This project is a hackathon prototype for an AI-powered road safety coach:
- Real-time telemetry analysis (speed, acceleration, yaw)
- Detection of risky events (harsh brake, sharp turn, overspeed)
- Scoring engine for the driver 
- Real-time coaching messages (rule based for the moment)
- Future integration with computer vision (traffic lights, speed signs, pedestrians)
- Future integration with a fine-tuned chatbot for personalized coaching

## Project structure

- `backend/`: FastAPI backend (sessions, telemetry, scoring, coach, history)
- `mobile-or-web-ui/`: mobile app / frontend (React Native)
- `docs/`: API and architecture documentation

## Backend – how to run

```bash
cd backend
python -m venv venv
# activate venv (Windows)
venv\Scripts\activate
# or Linux/Mac:
# source venv/bin/activate

pip install -r requirements.txt

uvicorn app.main:app --reload
