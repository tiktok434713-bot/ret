import os
import tempfile
import soundfile as sf
try:
    from TTS.api import TTS
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

class TTSService:
    def __init__(self):
        self.tts = None
        if TTS_AVAILABLE:
            try:
                # Load Coqui XTTS-v2 model
                self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
            except Exception as e:
                print(f"XTTS Load failed: {e}")

    def synthesize(self, text: str, output_path: str = None, speaker_wav: str = None, language: str = "bn") -> str:
        if not output_path:
            temp_dir = tempfile.gettempdir()
            output_path = os.path.join(temp_dir, f"synthesized_{SystemTime()}.wav")

        if TTS_AVAILABLE and self.tts:
            try:
                # Synthesize text using speaker cloning if reference WAV is supplied
                self.tts.tts_to_file(
                    text=text,
                    file_path=output_path,
                    speaker_wav=speaker_wav,
                    language=language
                )
                return output_path
            except Exception as e:
                print(f"Synthesis failed: {e}")
        
        # Fallback dummy audio generation if Coqui TTS is not fully loaded
        print("Mock TTS generation triggered")
        import numpy as np
        sample_rate = 16000
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        audio = 0.5 * np.sin(2 * np.pi * 440 * t)
        sf.write(output_path, audio, sample_rate)
        return output_path

def SystemTime():
    import time
    return int(time.time())
