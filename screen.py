import os
import tempfile
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from vision_service import VisionService

router = APIRouter()
vision_service = VisionService()

# Global active call transcripts to inject results into
# In production, this can use Redis or PostgreSQL, but a shared in-memory map is robust and fast
active_call_sessions = {}

@router.websocket("/ws/screen/{user_id}")
async def screen_share_websocket(websocket: WebSocket, user_id: str):
    await websocket.accept()
    print(f"Screen share WebSocket connected for user: {user_id}")
    
    try:
        while True:
            # Receive binary frame from Android client
            data = await websocket.receive_bytes()
            if not data:
                continue

            # Save incoming frame to temporary file for Qwen-VL processing
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_img:
                temp_img.write(data)
                temp_img_path = temp_img.name

            try:
                # Perform Qwen2.5-VL screen frame analysis
                analysis_result = vision_service.analyze_screen_frame(
                    image_path=temp_img_path,
                    prompt="Analyze this mobile screen frame briefly. Tell what is shown."
                )

                # Inject analysis results into active call session transcript
                if user_id in active_call_sessions:
                    active_call_sessions[user_id].append(f"Screen Analysis: {analysis_result}")
                
                # Send brief confirmation back to Android client
                await websocket.send_json({
                    "status": "success",
                    "analysis": analysis_result
                })
            except Exception as e:
                print(f"Frame analysis error: {e}")
                await websocket.send_json({"status": "error", "message": str(e)})
            finally:
                if os.path.exists(temp_img_path):
                    os.remove(temp_img_path)

    except WebSocketDisconnect:
        print(f"Screen share WebSocket disconnected for user: {user_id}")
    except Exception as e:
        print(f"WebSocket session error: {e}")
