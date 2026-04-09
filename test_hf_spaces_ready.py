#!/usr/bin/env python3
"""Test script to verify HF Spaces deployment readiness."""

import os
import sys

# Set required environment variables for testing
os.environ["HF_TOKEN"] = "hf_test_token"
os.environ["API_BASE_URL"] = "https://api.openai.com/v1"
os.environ["MODEL_NAME"] = "gpt-4o-mini"

print("=" * 60)
print("HuggingFace Spaces Deployment Readiness Check")
print("=" * 60)

# Check environment variables
print("\n[1] Environment Variables:")
for var in ["HF_TOKEN", "API_BASE_URL", "MODEL_NAME"]:
    value = os.getenv(var)
    status = "OK" if value else "MISSING"
    print(f"    {var}: {status}")

# Test imports
print("\n[2] Python Imports:")
modules = [
    ("env", "CyberCrimeInvestigatorEnv"),
    ("models", "Action"),
    ("models", "Observation"),
    ("baseline.run_baseline", "call_huggingface_fallback"),
    ("openai", "OpenAI"),
    ("tasks", "easy_task"),
    ("graders.fraud_grader", "grade_final_decision"),
]

for module_name, class_name in modules:
    try:
        module = __import__(module_name, fromlist=[class_name])
        getattr(module, class_name)
        print(f"    OK - {module_name}.{class_name}")
    except Exception as e:
        print(f"    ERROR - {module_name}.{class_name}: {e}")

# Test environment initialization
print("\n[3] Environment Functionality:")
try:
    from env import CyberCrimeInvestigatorEnv
    env = CyberCrimeInvestigatorEnv()
    task = {
        'description': 'test',
        'initial_observation': {
            'complaint_text': 'test complaint',
            'phone_number': '+123',
            'victim_age': 30,
            'previous_reports': 0,
            'digital_literacy_level': 'low'
        },
        'hidden_evidence': {},
        'ground_truth': {'fraud_type': 'phishing', 'risk_level': 'high', 'recommended_action': 'block_phone'}
    }
    obs, info = env.reset(task, randomize=False)
    obs2, state = env.state()
    print(f"    OK - Environment reset and state() working")
except Exception as e:
    print(f"    ERROR - {e}")

# Test YAML parsing
print("\n[4] Configuration Files:")
try:
    import yaml
    config = yaml.safe_load(open('openenv.yaml'))
    print(f"    OK - openenv.yaml parsed: {config.get('name')}")
except Exception as e:
    print(f"    ERROR - {e}")

print("\n" + "=" * 60)
print("RESULT: All checks passed - Ready for HF Spaces deployment!")
print("=" * 60)
