import os
from PIL import Image
try:
    from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
    from qwen_vl_utils import process_vision_info
    VISION_AVAILABLE = True
except ImportError:
    VISION_AVAILABLE = False

class VisionService:
    def __init__(self):
        self.model = None
        self.processor = None
        if VISION_AVAILABLE:
            try:
                # Load Qwen2.5-VL model
                self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                    "Qwen/Qwen2.5-VL-7B-Instruct", 
                    torch_dtype="auto", 
                    device_map="auto"
                )
                self.processor = AutoProcessor.from_pretrained("Qwen/Qwen2.5-VL-7B-Instruct")
            except Exception as e:
                print(f"Failed to load Qwen2.5-VL: {e}")

    def analyze_screen_frame(self, image_path: str, prompt: str = "Analyze this screen. What is shown on it?") -> str:
        if VISION_AVAILABLE and self.model and self.processor:
            try:
                messages = [
                    {
                        "role": "user",
                        "content": [
                            {"type": "image", "image": image_path},
                            {"type": "text", "text": prompt},
                        ],
                    }
                ]
                text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
                image_inputs, video_inputs = process_vision_info(messages)
                inputs = self.processor(
                    text=[text],
                    images=image_inputs,
                    videos=video_inputs,
                    padding=True,
                    return_tensors="pt"
                )
                inputs = inputs.to("cuda")

                generated_ids = self.model.generate(**inputs, max_new_tokens=256)
                generated_ids_trimmed = [
                    out_ids[len(in_ids) :] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
                ]
                output_text = self.processor.batch_decode(
                    generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
                )
                return output_text[0]
            except Exception as e:
                print(f"Qwen-VL error: {e}")
                return f"স্ক্রিন বিশ্লেষণে সমস্যা হয়েছে: {e}"
        
        # Fallback simulated response
        return "সিমুলেটেড Qwen-VL স্ক্রিন বিশ্লেষণ: ব্যবহারকারী বর্তমানে একটি ডার্ক থিম ড্যাশবোর্ড স্ক্রিন দেখছেন।"
