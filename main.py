import os
import requests
import tempfile
import schedule
import time
import json
from datetime import datetime
import pytz

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY")
YOUTUBE_CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID")
YOUTUBE_CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET")
YOUTUBE_REFRESH_TOKEN = os.environ.get("YOUTUBE_REFRESH_TOKEN")

TOPICS = [
    "shocking money facts most people don't know",
    "AI tools that will make you rich in 2025",
    "why the rich get richer and poor get poorer",
    "financial mistakes destroying your future",
    "passive income secrets banks hide from you",
    "investing habits of billionaires revealed",
    "crypto facts that will blow your mind",
    "how to save money like the ultra wealthy",
    "side hustles making people millionaires",
    "the truth about the stock market nobody tells you"
]

UPLOAD_SCHEDULE = {
    "US": ["14:00", "17:00", "20:00"],
    "IL": ["16:00", "19:00", "21:00"],
}

def get_gemini_script(topic):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = f"""Write a viral YouTube Shorts script (60 seconds) about: {topic}
    
Structure:
- Hook (first 5 seconds): shocking statement
- 3 shocking facts with numbers
- CTA: follow for more

Return ONLY the script text, no labels."""

    response = requests.post(url, json={
        "contents": [{"parts": [{"text": prompt}]}]
    })
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

def get_elevenlabs_audio(text):
    voice_id = "21m00Tcm4TlvDq8ikWAM"
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {"xi-api-key": ELEVENLABS_API_KEY, "Content-Type": "application/json"}
    response = requests.post(url, headers=headers, json={
        "text": text,
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
    })
    return response.content

def get_youtube_access_token():
    response = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": YOUTUBE_CLIENT_ID,
        "client_secret": YOUTUBE_CLIENT_SECRET,
        "refresh_token": YOUTUBE_REFRESH_TOKEN,
        "grant_type": "refresh_token"
    })
    return response.json()["access_token"]

def upload_to_youtube(audio_content, title, description):
    access_token = get_youtube_access_token()
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    
    metadata = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": ["shorts", "finance", "money", "AI", "viral", "wealth"],
            "categoryId": "28"
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    
    init_response = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers=headers,
        json=metadata
    )
    
    upload_url = init_response.headers.get("Location")
    if not upload_url:
        print("Failed to get upload URL")
        return False
    
    upload_response = requests.put(
        upload_url,
        headers={"Content-Type": "audio/mpeg", "Content-Length": str(len(audio_content))},
        data=audio_content
    )
    return upload_response.status_code in [200, 201]

def run_pipeline():
    import random
    topic = random.choice(TOPICS)
    print(f"[{datetime.now()}] Generating video about: {topic}")
    
    script = get_gemini_script(topic)
    print(f"Script generated: {script[:100]}...")
    
    audio = get_elevenlabs_audio(script)
    print("Audio generated")
    
    title = f"{topic.title()} #shorts"
    description = f"WealthShock | {topic}\n\n#shorts #finance #AI #viral #money #wealth"
    
    success = upload_to_youtube(audio, title, description)
    print(f"Upload {'successful' if success else 'failed'}")

def start_scheduler():
    schedule.every().day.at("14:00").do(run_pipeline)
    schedule.every().day.at("17:00").do(run_pipeline)
    schedule.every().day.at("20:00").do(run_pipeline)
    
    print("WealthShock scheduler started. Running 3x daily.")
    run_pipeline()
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    start_scheduler()
