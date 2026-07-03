import os
import json
import asyncio
from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional

# Google Auth imports
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

app = FastAPI(title="AI Video Production SaaS")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Mount static files and templates
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Mock OAuth setup (Replace with actual secrets in production)
CLIENT_SECRETS_FILE = "client_secrets.json"
SCOPES = ['https://www.googleapis.com/auth/drive.file', 'https://www.googleapis.com/auth/youtube.upload']

class VideoGenerationRequest(BaseModel):
    topic: str
    language: str
    primary_api_key: str
    backup_api_key: str
    publish_youtube: bool = False
    upload_drive: bool = False

def generate_storyboard(topic: str, language: str) -> dict:
    # Simulated Storyboarding AI Logic
    return {
        "title": f"The Science of {topic}",
        "language": language,
        "scenes": [
            {"scene_number": 1, "character": "Scientist Alice", "location": "Lab", "action": f"Introducing {topic}."},
            {"scene_number": 2, "character": "Scientist Alice", "location": "Microscope View", "action": f"Deep dive into {topic} structure."},
            {"scene_number": 3, "character": "Narrator", "location": "Abstract Graph", "action": "Summary and conclusions."}
        ]
    }

async def call_video_model(api_key: str, storyboard: dict, provider: str) -> str:
    # Simulated Video Generation API Call
    await asyncio.sleep(2) # Simulate processing time
    
    # Simulate a failure if the API key is "fail" or empty for testing failover
    if not api_key or api_key.lower() == "fail" or api_key.lower() == "bad_key":
        raise Exception(f"{provider} API call failed due to invalid/rejected API key.")
        
    return f"https://storage.googleapis.com/mock-video-bucket/{provider}_{storyboard['title'].replace(' ', '_')}.mp4"

@app.get("/", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.post("/api/generate")
async def generate_video(req: VideoGenerationRequest):
    try:
        # 1. Storyboarding
        storyboard = generate_storyboard(req.topic, req.language)
        print(f"Generated Storyboard: {json.dumps(storyboard, indent=2)}")

        video_url = None
        used_api = None

        # 2. API Execution & Failover Logic
        try:
            print("Attempting primary video generation API...")
            video_url = await call_video_model(req.primary_api_key, storyboard, "PrimaryModel")
            used_api = "Primary"
        except Exception as e:
            print(f"Primary API Failed: {e}. Initiating Failover to Backup API...")
            try:
                video_url = await call_video_model(req.backup_api_key, storyboard, "BackupModel")
                used_api = "Backup"
            except Exception as backup_e:
                print(f"Backup API Failed: {backup_e}")
                raise HTTPException(status_code=500, detail="Both Primary and Backup video generation APIs failed.")

        # 3. Storage & Publishing (Mocked integration)
        drive_status = "Skipped"
        youtube_status = "Skipped"
        
        if req.upload_drive:
            # Here you would use googleapiclient with stored credentials
            drive_status = "Successfully uploaded to Google Drive"
            
        if req.publish_youtube:
            # Here you would use googleapiclient with stored credentials
            youtube_status = "Successfully published to YouTube"

        return {
            "status": "success",
            "message": "Video generated successfully.",
            "video_url": video_url,
            "used_api": used_api,
            "storyboard": storyboard,
            "integrations": {
                "drive": drive_status,
                "youtube": youtube_status
            }
        }

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
async def api_health_check():
    # Simple health check endpoint for the frontend indicator
    return {"status": "healthy", "primary_api": "online", "backup_api": "online"}

@app.get("/auth/google/login")
async def google_login():
    # Setup OAuth flow
    # This requires a valid client_secrets.json. Mocking redirect for now.
    if not os.path.exists(CLIENT_SECRETS_FILE):
         return RedirectResponse(url="/?error=missing_client_secrets")
    
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES)
    flow.redirect_uri = 'http://localhost:8000/auth/google/callback'
    
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true')
    
    return RedirectResponse(url=authorization_url)

@app.get("/auth/google/callback")
async def google_callback(state: str, code: str):
    # Process callback
    if not os.path.exists(CLIENT_SECRETS_FILE):
        return RedirectResponse(url="/?error=missing_client_secrets")
        
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE, scopes=SCOPES, state=state)
    flow.redirect_uri = 'http://localhost:8000/auth/google/callback'
    
    flow.fetch_token(code=code)
    credentials = flow.credentials
    # Save credentials securely in production (e.g., database)
    
    return RedirectResponse(url="/?success=google_auth_linked")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
