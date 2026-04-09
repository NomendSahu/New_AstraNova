# OpenEnv Submission Fix Checklist

## Critical Phase 1 Fixes (Validator can't reach your Space)

### 1. Make GitHub Repository PUBLIC ✓ NEED TO DO
- Go to: https://github.com/saveyagroup/Meta_Project  
- Click **Settings** (repo settings, not your profile)
- Scroll to **Danger Zone** → **Change repository visibility**
- Select **Public** and confirm
- **Why**: OpenEnv validator needs to read your repo files

### 2. Make HF Space PUBLIC ✓ NEED TO DO
- Go to: https://huggingface.co/spaces/saveyagroup/Meta_Project
- Click the **gear icon** (Settings)
- Look for **Visibility** setting
- Change to **Public** instead of Private
- **Why**: Validator must be able to access your Space URL

### 3. Verify Space is RUNNING ✓ NEED TO CHECK
- Go to: https://huggingface.co/spaces/saveyagroup/Meta_Project
- Look at the top of the page
- You should see a green **"Running"** status
- If it says **"Error"** or **"Building"** or **"Stopped"**:
  - If Building: Wait 5-10 minutes for build to complete
  - If Error: Check the build logs in the Space settings
  - If Stopped: Click the play button to restart

### 4. Sync Latest Code to HF Spaces ✓ DONE (BUT NEEDS PUSH)

**Changes made locally (need to push to trigger rebuild):**

#### Fixed: README.md
Old:
```yaml
sdk: streamlit
sdk_version: "1.33.0"
app_file: app.py
```

New (correct for Docker):
```yaml
sdk: docker
app_port: 7860
```

#### Fixed: openenv.yaml  
Old:
```yaml
environment:
  api_base_url: ${API_BASE_URL}
  model_name: ${MODEL_NAME}
  auth_token: ${HF_TOKEN}
```

New:
```yaml
environment:
  API_BASE_URL: ${API_BASE_URL}
  MODEL_NAME: ${MODEL_NAME}
  HF_TOKEN: ${HF_TOKEN}
```

#### Fixed: inference.py
✓ Now outputs exact format: `[START] task=... env=... model=...`
✓ Uses OpenAI Client with HF_TOKEN
✓ Emits [STEP] and [END] with correct fields
✓ Rewards formatted to 2 decimal places
✓ Booleans are lowercase (true/false)

---

## How to Push Changes (Git Authentication Issue)

Since git push is failing with authentication, try one of these:

### Option A: Create New Access Token on HF
1. Go to: https://huggingface.co/settings/tokens
2. Click **New token**
3. Name: "Meta_Project"
4. Type: **Fine-grained API token**
5. Permissions: **repo**
6. Copy the token

Then in PowerShell:
```powershell
cd "d:\Hugging Face\Meta_Project"
git remote set-url origin "https://YOUR_NEW_TOKEN@huggingface.co/spaces/saveyagroup/Meta_Project"
git push origin main
```

### Option B: Manually Update Files on HF Spaces Web Interface
1. Go to: https://huggingface.co/spaces/saveyagroup/Meta_Project
2. Click **Files and versions**
3. Click each file to edit:
   - **README.md**: Change `sdk: streamlit` → `sdk: docker` and add `app_port: 7860`
   - **openenv.yaml**: Change env var names to uppercase (API_BASE_URL, MODEL_NAME, HF_TOKEN)

---

## Test After Changes

Once Space is public and running, test the API:

```bash
curl -X POST "https://saveyagroup-meta-project.hf.space/reset" \
  -H "Content-Type: application/json" \
  -d '{"task":{},"randomize":true}'
```

Should return **200** with JSON:
```json
{
  "observation": {...},
  "info": {...}
}
```

---

## Summary: What's Already Fixed

✅ **inference.py** - Matches exact OpenEnv output format  
✅ **api.py** - FastAPI with /reset, /step, /state endpoints  
✅ **Dockerfile** - Runs uvicorn on port 7860  
✅ **openenv.yaml** - Fixed environment variables (locally)  
✅ **README.md** - Fixed SDK to docker (locally)  
✅ **requirements.txt** - Has fastapi, uvicorn, openai  
✅ **3 tasks** - easy_task, medium_task, hard_task with graders  

## What YOU Need to Do

1. **Make repo & space PUBLIC** (most critical!)
2. **Verify space is RUNNING** (green status)
3. **Push changes** (or manually update files via web interface)
4. **Re-submit** to OpenEnv

Once these Phase 1 checks pass, the validator will then check:
- Phase 2: /reset endpoint returns 200
- Phase 3: inference.py output format
- Phase 4: LLM integration with OpenAI Client
- etc...
