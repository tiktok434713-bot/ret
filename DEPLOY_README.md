# Nova AI Backend — Flat Structure (Railway Deploy Ready)

কোনো sub-folder নেই — সব ফাইল একদম root-এ। এতে GitHub website দিয়ে "Upload files" বাটনে সরাসরি সব ফাইল select করে (drag ছাড়াই) আপলোড করা যাবে।

## যা বাদ দেওয়া হয়েছে (flat করার জন্য)
- `server/` ফোল্ডার সরিয়ে সব `.py` ফাইল সরাসরি root-এ আনা হয়েছে
- সব import থেকে `server.` prefix বাদ দেওয়া হয়েছে (যেমন `from server.screen import` → `from screen import`)
- `migrations/` ও `models/user.py` বাদ দেওয়া হয়েছে — app আসলে এখনো real database ব্যবহার করছে না (mock in-memory data), তাই এগুলো এখন দরকার নেই। পরে real DB যোগ করার সময় এগুলো আবার লাগবে, তখন বানিয়ে দিব।

## যা ঠিক করা আছে (আগের bug fix গুলো)
- `stt_service.py`: `faster_whisper` import optional (try/except) করা
- Lightweight `requirements-deploy.txt` — ভারী ML lib ছাড়া

## Upload করার ধাপ (GitHub website দিয়ে, folder ছাড়াই)
1. GitHub-এ নতুন blank repo বানাও
2. **Add file → Upload files**
3. এই ফোল্ডারের ভেতরের **সব ফাইল একসাথে সিলেক্ট করে** (Ctrl/Cmd+A) upload করো — কোনো sub-folder নেই তাই সরাসরি click করে browse করলেও কাজ করবে
4. **Commit changes**

## Railway Deploy
1. Railway.com → New Project → Deploy from GitHub repo
2. `railway.toml` অনুযায়ী automatic build হবে
3. Deploy শেষে `/health` চেক করো

কোনো env variable ছাড়াই বুট হবে। Real LLM লাগাতে চাইলে Railway Variables ট্যাবে:
```
LLM_BASE_URL=...
LLM_API_KEY=...
LLM_MODEL=...
```
