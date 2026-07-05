import os
import uuid
from typing import List
from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect, UploadFile, File, Form, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import sub-modules and services
from screen import router as screen_router, active_call_sessions
from stt_service import RealtimeSTT
from llm_service import LLMService
from tts_service import TTSService
from memory_service import MemoryService

app = FastAPI(title="Nova AI Backend", version="1.0.0")

# Enable CORS for full connectivity
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Services initialization
stt_service = RealtimeSTT()
llm_service = LLMService()
tts_service = TTSService()
memory_service = MemoryService()

# Include Screen share WS
app.include_router(screen_router)

# ════════════════════════════════════════
# DATA MODELS
# ════════════════════════════════════════
class LoginRequest(BaseModel):
    email: str
    password: str

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str

class ImageGenRequest(BaseModel):
    prompt: str

# Mock Database
users_db = {}
sessions_db = {}
messages_db = []
files_db = []

# ════════════════════════════════════════
# CORE ENDPOINTS
# ════════════════════════════════════════
@app.get("/health")
def health_check():
    return {"status": "ok", "service": "Nova AI", "timestamp": os.getenv("ENVIRONMENT", "production")}


@app.post("/api/v1/auth/register")
def register_user(req: RegisterRequest):
    if req.email in users_db:
        raise HTTPException(status_code=400, detail="ইমেইল ইতিমধ্যে নিবন্ধিত")
    
    user_id = str(uuid.uuid4())
    user_profile = {"id": user_id, "name": req.name, "email": req.email}
    users_db[req.email] = {"password": req.password, "profile": user_profile}
    
    return {
        "token": "nova_jwt_token_" + str(uuid.uuid4())[:8],
        "refreshToken": "nova_refresh_token_" + str(uuid.uuid4())[:8],
        "user": user_profile
    }


@app.post("/api/v1/auth/login")
def login_user(req: LoginRequest):
    if req.email not in users_db or users_db[req.email]["password"] != req.password:
        raise HTTPException(status_code=401, detail="ভুল ইমেইল অথবা পাসওয়ার্ড")
    
    profile = users_db[req.email]["profile"]
    return {
        "token": "nova_jwt_token_" + str(uuid.uuid4())[:8],
        "refreshToken": "nova_refresh_token_" + str(uuid.uuid4())[:8],
        "user": profile
    }


@app.post("/api/v1/auth/refresh")
def refresh_token():
    return {
        "token": "nova_jwt_token_refreshed_" + str(uuid.uuid4())[:8],
        "refreshToken": "nova_refresh_token_refreshed_" + str(uuid.uuid4())[:8]
    }


@app.post("/api/v1/auth/logout")
def logout_user():
    return {"status": "success"}


# Chat Session Endpoints
@app.get("/api/v1/chat/sessions")
def get_chat_sessions():
    return list(sessions_db.values())


@app.post("/api/v1/chat/sessions")
def create_chat_session():
    session_id = str(uuid.uuid4())
    session = {"id": session_id, "title": f"চ্যাট {session_id[:6]}"}
    sessions_db[session_id] = session
    return session


@app.get("/api/v1/chat/sessions/{session_id}/messages")
def get_messages(session_id: str):
    return [m for m in messages_db if m["sessionId"] == session_id]


# Chat WebSocket
@app.websocket("/ws/chat/{session_id}")
async def chat_websocket(websocket: WebSocket, session_id: str):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            # Save User Message
            user_msg = {"id": str(uuid.uuid4()), "sessionId": session_id, "sender": "user", "content": data}
            messages_db.append(user_msg)
            await websocket.send_json(user_msg)

            # Generate and stream LLM AI Response
            ai_chunks = []
            async for chunk in llm_service.generate_response_stream(data):
                ai_chunks.append(chunk)
                await websocket.send_json({
                    "id": session_id,
                    "sessionId": session_id,
                    "sender": "assistant",
                    "content": chunk,
                    "partial": True
                })

            full_ai_msg = "".join(ai_chunks)
            ai_msg = {"id": str(uuid.uuid4()), "sessionId": session_id, "sender": "assistant", "content": full_ai_msg}
            messages_db.append(ai_msg)
            await websocket.send_json(ai_msg)

    except WebSocketDisconnect:
        pass


# AI Real-time Call WebSocket
@app.websocket("/ws/call/{user_id}")
async def call_websocket(websocket: WebSocket, user_id: str):
    await websocket.accept()
    active_call_sessions[user_id] = ["Nova AI: কল সংযুক্ত হয়েছে। কথোপকথন শুরু করুন..."]
    print(f"Call active for user: {user_id}")

    try:
        while True:
            # Receive real-time audio chunk (4096 bytes buffer size)
            audio_data = await websocket.receive_bytes()
            if not audio_data:
                continue

            # Perform Whisper Speech-to-Text
            transcription = stt_service.transcribe_audio_chunk(audio_data)
            if transcription.strip():
                print(f"STT: {transcription}")
                active_call_sessions[user_id].append(f"User: {transcription}")

                # Send live transcript update to client
                await websocket.send_json({
                    "event": "transcript",
                    "sender": "user",
                    "text": transcription
                })

                # Stream response from vLLM and speak via Coqui XTTS-v2
                ai_response_chunks = []
                async for chunk in llm_service.generate_response_stream(transcription):
                    ai_response_chunks.append(chunk)

                full_response = "".join(ai_response_chunks)
                active_call_sessions[user_id].append(f"Nova: {full_response}")

                # Send response as transcript
                await websocket.send_json({
                    "event": "transcript",
                    "sender": "assistant",
                    "text": full_response
                })

                # Synthesize via Coqui XTTS
                try:
                    out_audio = tts_service.synthesize(full_response)
                    if os.path.exists(out_audio):
                        with open(out_audio, "rb") as audio_file:
                            await websocket.send_bytes(audio_file.read())
                except Exception as e:
                    print(f"TTS Synthesize error: {e}")

    except WebSocketDisconnect:
        if user_id in active_call_sessions:
            # Save historical call memory via Qdrant
            history_text = "\n".join(active_call_sessions[user_id])
            memory_service.save_memory(
                memory_id=str(uuid.uuid4()),
                content=history_text,
                metadata={"user_id": user_id}
            )
            del active_call_sessions[user_id]
        print(f"Call ended for user: {user_id}")


# Image & Media Tools API
@app.post("/api/v1/tools/image/generate")
def generate_image(req: ImageGenRequest):
    return {"imageUrl": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=800&q=80"}


@app.post("/api/v1/tools/image/bg-remove")
def remove_background(image: UploadFile = File(...)):
    return {"imageUrl": "https://images.unsplash.com/photo-1579783900882-c0d3dad7b119?auto=format&fit=crop&w=800&q=80"}


@app.post("/api/v1/tools/image/face-swap")
def face_swap(target: UploadFile = File(...), source: UploadFile = File(...)):
    return {"imageUrl": "https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=800&q=80"}


@app.post("/api/v1/tools/audio/vocal-remove")
def vocal_remove(audio: UploadFile = File(...)):
    return {"vocalUrl": "https://example.com/vocals.mp3", "bgmUrl": "https://example.com/bgm.mp3"}


# File uploads
@app.post("/api/v1/storage/upload")
def upload_file(file: UploadFile = File(...)):
    file_id = "file_" + str(uuid.uuid4())[:8]
    record = {
        "fileId": file_id,
        "fileName": file.filename,
        "url": "https://example.com/download/" + file_id,
        "timestamp": 1783263135000
    }
    files_db.append(record)
    return record


@app.get("/api/v1/storage/files")
def get_files():
    return files_db


@app.get("/api/v1/storage/download/{file_id}")
def download_file(file_id: str):
    return {"fileId": file_id, "url": "https://example.com/download/" + file_id}


# User Profile Endpoints
@app.get("/api/v1/user/profile")
def get_profile():
    return {"id": "mock_user_123", "name": "ব্যবহারকারী", "email": "user@example.com"}


@app.put("/api/v1/user/profile")
def update_profile(name: str = Form(...), email: str = Form(...)):
    return {"id": "mock_user_123", "name": name, "email": email}


@app.get("/api/v1/user/call-history")
def get_call_history():
    return []
