import sys
from env import CyberCrimeInvestigatorEnv
from tasks import easy_task, medium_task, hard_task
from models import Action
from graders.fraud_grader import grade_final_decision

print("="*80)
print("COMPREHENSIVE SCORE VALIDATION - ALL PATHS")
print("="*80)

all_tests_pass = True

# ============================================================================
# TEST 1: GRADER SCORES - ALL COMBINATIONS
# ============================================================================
print("\n[TEST 1] GRADER - ALL COMBINATIONS")
print("-"*80)

test_cases = [
    ("No match", {"fraud_type": "x", "risk_level": "x", "recommended_action": "x"}),
    ("Fraud only", {"fraud_type": "phishing", "risk_level": "x", "recommended_action": "x"}),
    ("Risk only", {"fraud_type": "x", "risk_level": "high", "recommended_action": "x"}),
    ("Action only", {"fraud_type": "x", "risk_level": "x", "recommended_action": "block_phone"}),
    ("Fraud+Risk", {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "x"}),
    ("Fraud+Action", {"fraud_type": "phishing", "risk_level": "x", "recommended_action": "block_phone"}),
    ("Risk+Action", {"fraud_type": "x", "risk_level": "high", "recommended_action": "block_phone"}),
    ("All match", {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}),
]

gt = {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}

for desc, fields in test_cases:
    action = Action(action_type='final', fraud_type=fields["fraud_type"], 
                   risk_level=fields["risk_level"], recommended_action=fields["recommended_action"])
    score = grade_final_decision(action, gt)
    valid = 0 < score < 1
    status = "✓" if valid else "✗"
    print(f"{status} {desc:15} -> {score:.2f}")
    if not valid:
        all_tests_pass = False

# ============================================================================
# TEST 2: ENVIRONMENT - TOOL ACTIONS
# ============================================================================
print("\n[TEST 2] ENVIRONMENT - TOOL ACTIONS")
print("-"*80)

for task_name, task in [("easy", easy_task.task), ("medium", medium_task.task), ("hard", hard_task.task)]:
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(task, randomize=False)
    
    # Test first tool action
    action = Action(action_type='tool', tool_name='lookup_phone_reputation',
                   fraud_type=None, risk_level=None, recommended_action=None)
    obs, reward, terminated, truncated, info = env.step(action)
    
    valid = 0 < reward.value < 1
    status = "✓" if valid else "✗"
    print(f"{status} {task_name:10} tool reward -> {reward.value:.3f}")
    if not valid:
        all_tests_pass = False

# ============================================================================
# TEST 3: ENVIRONMENT - FINAL ACTIONS (CORRECT)
# ============================================================================
print("\n[TEST 3] ENVIRONMENT - FINAL ACTIONS (ALL CORRECT)")
print("-"*80)

test_finals = [
    ("easy", easy_task.task, {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}),
    ("medium", medium_task.task, {"fraud_type": "otp_fraud", "risk_level": "critical", "recommended_action": "freeze_account"}),
    ("hard", hard_task.task, {"fraud_type": "investment_scam", "risk_level": "critical", "recommended_action": "report_cybercrime"}),
]

for task_name, task, answer in test_finals:
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(task, randomize=False)
    
    action = Action(action_type='final', fraud_type=answer["fraud_type"],
                   risk_level=answer["risk_level"], recommended_action=answer["recommended_action"])
    obs, reward, terminated, truncated, info = env.step(action)
    
    valid_reward = 0 < reward.value < 1
    valid_base = 0 < info.get("base_score", -1) < 1
    valid = valid_reward and valid_base
    status = "✓" if valid else "✗"
    print(f"{status} {task_name:10} reward={reward.value:.3f}, base={info.get('base_score'):.2f}")
    if not valid:
        all_tests_pass = False

# ============================================================================
# TEST 4: ENVIRONMENT - FINAL ACTIONS (INCORRECT)
# ============================================================================
print("\n[TEST 4] ENVIRONMENT - FINAL ACTIONS (ALL INCORRECT)")
print("-"*80)

for task_name, task in [("easy", easy_task.task), ("medium", medium_task.task), ("hard", hard_task.task)]:
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(task, randomize=False)
    
    action = Action(action_type='final', fraud_type='wrong', risk_level='wrong', recommended_action='wrong')
    obs, reward, terminated, truncated, info = env.step(action)
    
    valid_reward = 0 < reward.value < 1
    valid_base = 0 < info.get("base_score", -1) < 1
    valid = valid_reward and valid_base
    status = "✓" if valid else "✗"
    print(f"{status} {task_name:10} reward={reward.value:.3f}, base={info.get('base_score'):.2f}")
    if not valid:
        all_tests_pass = False

# ============================================================================
# TEST 5: ENVIRONMENT - PARTIAL MATCHES
# ============================================================================
print("\n[TEST 5] ENVIRONMENT - FINAL ACTIONS (PARTIAL MATCHES)")
print("-"*80)

env = CyberCrimeInvestigatorEnv()
obs, info = env.reset(easy_task.task, randomize=False)

# Only fraud_type correct
action = Action(action_type='final', fraud_type='phishing', risk_level='wrong', recommended_action='wrong')
obs, reward, terminated, truncated, info = env.step(action)
valid = 0 < reward.value < 1 and 0 < info.get("base_score", -1) < 1
status = "✓" if valid else "✗"
print(f"{status} Fraud only      reward={reward.value:.3f}, base={info.get('base_score'):.2f}")
if not valid:
    all_tests_pass = False

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "="*80)
if all_tests_pass:
    print("✅ ALL TESTS PASSED - ALL SCORES ARE STRICTLY BETWEEN 0 AND 1")
    print("="*80)
    sys.exit(0)
else:
    print("❌ SOME TESTS FAILED - SCORES OUT OF RANGE")
    print("="*80)
    sys.exit(1)
