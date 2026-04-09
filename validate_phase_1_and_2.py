"""
COMPREHENSIVE PHASE 1 & PHASE 2 VALIDATION TEST
This verifies your submission is ready for OpenEnv validator.

Phase 1: API Accessibility & Configuration
Phase 2: Task Score Range Validation
"""

import os
import sys
import json
import yaml
from pathlib import Path

print("=" * 100)
print("OPENENV PHASE 1 & PHASE 2 VALIDATION CHECK")
print("=" * 100)

all_pass = True

# ============================================================================
# PHASE 1: API & CONFIGURATION CHECKS
# ============================================================================
print("\n[PHASE 1] API ENDPOINT & CONFIGURATION VALIDATION")
print("-" * 100)

# Check 1.1: README.md exists and has correct SDK
print("\n[1.1] README.md Configuration")
if os.path.exists("README.md"):
    try:
        with open("README.md", encoding="utf-8", errors="ignore") as f:
            readme_content = f.read()
            if "sdk: docker" in readme_content and "app_port: 7860" in readme_content:
                print("✓ README.md: Correct docker SDK configuration")
            else:
                print("✗ README.md: Missing 'sdk: docker' or 'app_port: 7860'")
                all_pass = False
    except Exception as e:
        print(f"✗ README.md: File reading error: {e}")
        all_pass = False
else:
    print("✗ README.md: File not found")
    all_pass = False

# Check 1.2: Dockerfile exists
print("\n[1.2] Dockerfile Configuration")
if os.path.exists("Dockerfile"):
    try:
        with open("Dockerfile", encoding="utf-8", errors="ignore") as f:
            dockerfile_content = f.read()
            checks = {
                "EXPOSE 7860": "EXPOSE 7860" in dockerfile_content,
                "uvicorn": "uvicorn" in dockerfile_content,
                "api entry point": ("api:app" in dockerfile_content or "api.py" in dockerfile_content),
            }
            for check, result in checks.items():
                status = "✓" if result else "✗"
                print(f"{status} Dockerfile: {check}")
                if not result:
                    all_pass = False
    except Exception as e:
        print(f"✗ Dockerfile: File reading error: {e}")
        all_pass = False
else:
    print("✗ Dockerfile: File not found")
    all_pass = False

# Check 1.3: openenv.yaml exists
print("\n[1.3] OpenEnv Configuration (openenv.yaml)")
if os.path.exists("openenv.yaml"):
    with open("openenv.yaml") as f:
        openenv_config = yaml.safe_load(f)
        checks = {
            "name": openenv_config.get("name") == "cybercrime-openenv",
            "entrypoint": "api.py" in openenv_config.get("entrypoint", ""),
            "ENV vars": openenv_config.get("environment") is not None,
        }
        for check, result in checks.items():
            status = "✓" if result else "✗"
            print(f"{status} openenv.yaml: {check}")
            if not result:
                all_pass = False
        
        # Check environment variables use correct names
        env_vars = openenv_config.get("environment", {})
        required_vars = ["API_BASE_URL", "MODEL_NAME", "HF_TOKEN"]
        for var in required_vars:
            if var in env_vars:
                print(f"✓ openenv.yaml: Env var {var} present")
            else:
                print(f"✗ openenv.yaml: Missing env var {var}")
                all_pass = False
else:
    print("✗ openenv.yaml: File not found")
    all_pass = False

# Check 1.4: Required Python files exist
print("\n[1.4] Required Python Files")
required_files = {
    "api.py": "FastAPI application",
    "env.py": "Environment implementation",
    "models.py": "Pydantic models",
    "inference.py": "Inference script",
    "requirements.txt": "Python dependencies",
}

for filename, description in required_files.items():
    if os.path.exists(filename):
        print(f"✓ {filename}: {description}")
    else:
        print(f"✗ {filename}: NOT FOUND")
        all_pass = False

# Check 1.5: API Implementation
print("\n[1.5] API Implementation Check")
if os.path.exists("api.py"):
    try:
        with open("api.py", encoding="utf-8", errors="ignore") as f:
            api_content = f.read()
            endpoints = {
                "/health": ("@app.get(" in api_content and "/health" in api_content),
                "/info": ("@app.get(" in api_content and "/info" in api_content),
                "/reset": ("@app" in api_content and "/reset" in api_content),
                "/step": ("@app" in api_content and "/step" in api_content),
                "/state": ("@app" in api_content and "/state" in api_content),
            }
            
            for endpoint, present in endpoints.items():
                status = "✓" if present else "✗"
                print(f"{status} API endpoint: {endpoint}")
                if not present:
                    all_pass = False
    except Exception as e:
        print(f"✗ api.py: File reading error: {e}")
        all_pass = False
else:
    print("✗ api.py not found for endpoint check")
    all_pass = False

# ============================================================================
# PHASE 2: SCORE VALIDATION CHECKS
# ============================================================================
print("\n[PHASE 2] TASK SCORE RANGE VALIDATION")
print("-" * 100)

# Import validators and environment
try:
    from env import CyberCrimeInvestigatorEnv
    from tasks import easy_task, medium_task, hard_task
    from models import Action
    from score_validator import ensure_score_bounds, check_score_validity
    
    print("✓ All validators imported successfully")
    
    # Test 2.1: Validator is present and working
    print("\n[2.1] Score Validator Function")
    test_vals = [0.0, 0.5, 1.0, -1.0, 2.0, float('inf'), float('nan')]
    validator_works = True
    for val in test_vals:
        try:
            bounded = ensure_score_bounds(val)
            if not (0.0 < bounded < 1.0):
                print(f"✗ Validator failed for {val}: returned {bounded}")
                validator_works = False
        except:
            print(f"✗ Validator crashed on {val}")
            validator_works = False
    
    if validator_works:
        print("✓ Score validator working correctly")
    else:
        all_pass = False
    
    # Test 2.2: All three tasks score validation
    print("\n[2.2] Task Score Validation (correct answers)")
    
    tasks = [
        ("easy", easy_task.task, {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}),
        ("medium", medium_task.task, {"fraud_type": "otp_fraud", "risk_level": "critical", "recommended_action": "freeze_account"}),
        ("hard", hard_task.task, {"fraud_type": "investment_scam", "risk_level": "critical", "recommended_action": "report_cybercrime"}),
    ]
    
    for task_name, task, correct_answer in tasks:
        env = CyberCrimeInvestigatorEnv()
        obs, info = env.reset(task, randomize=False)
        
        action = Action(
            action_type='final',
            fraud_type=correct_answer["fraud_type"],
            risk_level=correct_answer["risk_level"],
            recommended_action=correct_answer["recommended_action"]
        )
        
        obs, reward, terminated, truncated, info = env.step(action)
        
        # Check reward is valid
        reward_valid = check_score_validity(reward.value, f"{task_name}:reward")
        
        # Check base_score in info
        base_valid = True
        if "base_score" in info:
            base_valid = check_score_validity(info["base_score"], f"{task_name}:base_score")
        
        # Check final_episodic_reward in info
        episodic_valid = True
        if "final_episodic_reward" in info:
            episodic_valid = check_score_validity(info["final_episodic_reward"], f"{task_name}:episodic")
        
        all_valid = reward_valid and base_valid and episodic_valid
        status = "✓" if all_valid else "✗"
        
        print(f"{status} {task_name:10} reward={reward.value:.3f}, base={info.get('base_score', 'N/A')}, episodic={info.get('final_episodic_reward', 'N/A')}")
        
        if not all_valid:
            all_pass = False
    
    # Test 2.3: Wrong answers also score within bounds
    print("\n[2.3] Task Score Validation (wrong answers)")
    
    for task_name, task, _ in tasks:
        env = CyberCrimeInvestigatorEnv()
        obs, info = env.reset(task, randomize=False)
        
        action = Action(
            action_type='final',
            fraud_type='WRONG',
            risk_level='WRONG',
            recommended_action='WRONG'
        )
        
        obs, reward, terminated, truncated, info = env.step(action)
        
        # Check all scores are valid
        reward_valid = check_score_validity(reward.value, f"{task_name}:wrong")
        base_valid = check_score_validity(info.get("base_score", 0.5), f"{task_name}:base_wrong")
        episodic_valid = check_score_validity(info.get("final_episodic_reward", 0.5), f"{task_name}:episodic_wrong")
        
        all_valid = reward_valid and base_valid and episodic_valid
        status = "✓" if all_valid else "✗"
        
        print(f"{status} {task_name:10} (wrong) reward={reward.value:.3f}")
        
        if not all_valid:
            all_pass = False
    
    # Test 2.4: Tool usage also has valid scores
    print("\n[2.4] Tool Action Score Validation")
    
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(easy_task.task, randomize=False)
    
    tool_action = Action(
        action_type='tool',
        tool_name='lookup_phone_reputation',
        fraud_type=None,
        risk_level=None,
        recommended_action=None
    )
    
    obs, reward, terminated, truncated, info = env.step(tool_action)
    
    tool_valid = check_score_validity(reward.value, "tool_action")
    status = "✓" if tool_valid else "✗"
    print(f"{status} Tool action reward={reward.value:.3f}")
    
    if not tool_valid:
        all_pass = False
    
except ImportError as e:
    print(f"✗ Import error: {e}")
    all_pass = False
except Exception as e:
    print(f"✗ Error during Phase 2 validation: {e}")
    import traceback
    traceback.print_exc()
    all_pass = False

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 100)
if all_pass:
    print("✅ PHASE 1 & PHASE 2 VALIDATION PASSED")
    print("\n🚀 Your submission is ready!")
    print("\n📋 Next steps:")
    print("   1. Push changes: git add -A && git commit -m 'Final Phase 1 & 2 fix' && git push")
    print("   2. Verify HF Space is PUBLIC and RUNNING (green status)")
    print("   3. Verify GitHub repo is PUBLIC")
    print("   4. Resubmit to OpenEnv validator")
    print("=" * 100)
    sys.exit(0)
else:
    print("❌ VALIDATION FAILED - Fix issues above")
    print("=" * 100)
    sys.exit(1)
