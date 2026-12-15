"""API for viewing activities and managing student registrations."""

import hmac
import json
import os
import secrets
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Mergington High School API",
              description="API for viewing activities and managing registrations")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

SESSION_COOKIE = "teacher_session"
SESSION_DURATION_SECONDS = 8 * 60 * 60
teacher_sessions: dict[str, float] = {}


class TeacherLogin(BaseModel):
    username: str
    password: str


def load_teacher_credentials() -> dict[str, str]:
    raw_credentials = os.getenv("TEACHER_CREDENTIALS")
    if not raw_credentials:
        raise HTTPException(
            status_code=503,
            detail="Teacher login is not configured"
        )

    try:
        credentials = json.loads(raw_credentials)
    except json.JSONDecodeError as error:
        raise HTTPException(
            status_code=500,
            detail="Teacher login configuration is invalid"
        ) from error

    if (
        not isinstance(credentials, dict)
        or not credentials
        or any(
            not isinstance(username, str) or not isinstance(password, str)
            for username, password in credentials.items()
        )
    ):
        raise HTTPException(
            status_code=500,
            detail="Teacher login configuration must map usernames to passwords"
        )
    return credentials


def is_teacher_authenticated(request: Request) -> bool:
    session_id = request.cookies.get(SESSION_COOKIE)
    if session_id is None:
        return False

    expires_at = teacher_sessions.get(session_id)
    if expires_at is None:
        return False
    if expires_at <= time.time():
        teacher_sessions.pop(session_id, None)
        return False
    return True


def require_teacher(request: Request) -> None:
    if not is_teacher_authenticated(request):
        raise HTTPException(status_code=401, detail="Teacher login required")


def secure_cookie_enabled() -> bool:
    return os.getenv("COOKIE_SECURE", "false").strip().lower() in {
        "true",
        "1",
        "yes",
    }


# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.get("/auth/status")
def get_auth_status(request: Request):
    return {"authenticated": is_teacher_authenticated(request)}


@app.post("/auth/login")
def login(teacher: TeacherLogin):
    credentials = load_teacher_credentials()
    expected_password = credentials.get(teacher.username)
    if (
        expected_password is None
        or not hmac.compare_digest(
            teacher.password.encode("utf-8"), expected_password.encode("utf-8")
        )
    ):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    now = time.time()
    for expired_session, expires_at in list(teacher_sessions.items()):
        if expires_at <= now:
            teacher_sessions.pop(expired_session, None)

    session_id = secrets.token_urlsafe(32)
    teacher_sessions[session_id] = now + SESSION_DURATION_SECONDS
    response = JSONResponse({"message": "Logged in"})
    response.set_cookie(
        key=SESSION_COOKIE,
        value=session_id,
        max_age=SESSION_DURATION_SECONDS,
        httponly=True,
        secure=secure_cookie_enabled(),
        samesite="strict",
        path="/",
    )
    return response


@app.post("/auth/logout")
def logout(request: Request):
    session_id = request.cookies.get(SESSION_COOKIE)
    if session_id is not None:
        teacher_sessions.pop(session_id, None)

    response = JSONResponse({"message": "Logged out"})
    response.delete_cookie(
        key=SESSION_COOKIE,
        httponly=True,
        secure=secure_cookie_enabled(),
        samesite="strict",
        path="/",
    )
    return response


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    _: None = Depends(require_teacher),
):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    _: None = Depends(require_teacher),
):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
