import io
import numpy as np
import soundfile as sf
try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

class RealtimeSTT:
    def __init__(self, model_size: str = "base", device: str = "cpu"):
        self.model = None
        if WHISPER_AVAILABLE:
            try:
                # load model
                self.model = WhisperModel(model_size, device=device, compute_type="float32")
            except Exception as e:
                print(f"Failed to load Whisper model: {e}")

    def transcribe_audio_chunk(self, audio_bytes: bytes, sample_rate: int = 16000) -> str:
        if not (WHISPER_AVAILABLE and self.model):
            # Fallback when faster-whisper isn't installed in this deployment
            return ""
        try:
            # Convert audio bytes buffer (PCM 16-bit) to Float32 numpy array
            audio_data = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            
            # Transcribe the float array
            segments, info = self.model.transcribe(audio_data, beam_size=5)
            
            text_segments = [segment.text for segment in segments]
            return " ".join(text_segments).strip()
        except Exception as e:
            print(f"STT Error: {e}")
            return ""
