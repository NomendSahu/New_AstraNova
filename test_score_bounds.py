"""
Enhanced test to verify all possible task scores are strictly within (0, 1) bounds.
This test verifies the fix for the OpenEnv submission issue:
"One or more task scores are out of range"
"""

import sys
from env import CyberCrimeInvestigatorEnv
from tasks import easy_task, medium_task, hard_task
from models import Action
from graders.fraud_grader import grade_final_decision

print("=" * 90)
print("SCORE BOUNDARY VALIDATION - OpenEnv Submission Phase 2 Fix")
print("=" * 90)

all_pass = True

# ============================================================================
# TEST 1: VERIFY EMIT_END SAFETY
# ============================================================================
print("\n[TEST 1] emit_end() safety function")
print("-" * 90)

def safe_emit_end_rewards(rewards):
    """Mirror of the emit_end clamping logic"""
    return [max(0.001, min(0.999, r)) for r in rewards]

test_reward_lists = [
    ([-0.5, 0.0, 0.5, 1.0, 1.5], "extreme values"),
    ([0.0, 0.0, 0.0], "all zeros"),
    ([1.0, 1.0, 1.0], "all ones"),
    ([0.001, 0.5, 0.999], "valid boundaries"),
]

for rewards, desc in test_reward_lists:
    safe = safe_emit_end_rewards(rewards)
    all_valid = all(0 < r < 1 for r in safe)
    status = "✓" if all_valid else "✗"
    print(f"{status} {desc:20} -> {rewards} -> {safe}")
    if not all_valid:
        all_pass = False

# ============================================================================
# TEST 2: GRADER OUTPUT BOUNDARIES
# ============================================================================
print("\n[TEST 2] Grader function returns strictly within (0, 1)")
print("-" * 90)

test_cases = [
    ("No match", {"fraud_type": "x", "risk_level": "x", "recommended_action": "x"}),
    ("Fraud only", {"fraud_type": "phishing", "risk_level": "x", "recommended_action": "x"}),
    ("Risk only", {"fraud_type": "x", "risk_level": "high", "recommended_action": "x"}),
    ("Action only", {"fraud_type": "x", "risk_level": "x", "recommended_action": "block_phone"}),
    ("All match", {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}),
]

gt = {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}

for desc, fields in test_cases:
    action = Action(
        action_type='final',
        fraud_type=fields["fraud_type"],
        risk_level=fields["risk_level"],
        recommended_action=fields["recommended_action"]
    )
    score = grade_final_decision(action, gt)
    valid = 0 < score < 1
    status = "✓" if valid else "✗"
    print(f"{status} {desc:15} -> {score:.3f} (valid: {valid})")
    if not valid:
        all_pass = False

# ============================================================================
# TEST 3: ENV.PY STEP REWARD CLAMPING
# ============================================================================
print("\n[TEST 3] Environment step reward clamping (0.001, 0.999)")
print("-" * 90)

for task_name, task in [("easy", easy_task.task), ("medium", medium_task.task)]:
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(task, randomize=False)
    
    # Tool action
    action = Action(
        action_type='tool',
        tool_name='lookup_phone_reputation',
        fraud_type=None,
        risk_level=None,
        recommended_action=None
    )
    obs, reward, terminated, truncated, info = env.step(action)
    valid = 0 < reward.value < 1
    status = "✓" if valid else "✗"
    print(f"{status} {task_name:10} tool reward -> {reward.value:.3f}")
    if not valid:
        all_pass = False

# ============================================================================
# TEST 4: ENV.PY FINAL REWARD BOUNDARIES
# ============================================================================
print("\n[TEST 4] Environment final reward boundaries")
print("-" * 90)

scenario_tests = [
    ("Correct", easy_task.task, {"fraud_type": "phishing", "risk_level": "high", "recommended_action": "block_phone"}),
    ("Incorrect", easy_task.task, {"fraud_type": "wrong", "risk_level": "wrong", "recommended_action": "wrong"}),
]

for scenario, task, answer in scenario_tests:
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(task, randomize=False)
    
    action = Action(
        action_type='final',
        fraud_type=answer["fraud_type"],
        risk_level=answer["risk_level"],
        recommended_action=answer["recommended_action"]
    )
    obs, reward, terminated, truncated, info = env.step(action)
    
    valid_reward = 0 < reward.value < 1
    valid_base = 0 < info.get("base_score", -1) < 1
    valid = valid_reward and valid_base
    status = "✓" if valid else "✗"
    
    print(f"{status} {scenario:10} reward={reward.value:.3f}, base_score={info.get('base_score'):.3f}")
    if not valid:
        all_pass = False
        if not valid_reward:
            print(f"   WARNING: reward {reward.value} not in (0, 1)")
        if not valid_base:
            print(f"   WARNING: base_score {info.get('base_score')} not in (0, 1)")

# ============================================================================
# TEST 5: FULL EPISODE SIMULATION (TOOL + FINAL)
# ============================================================================
print("\n[TEST 5] Full episode simulation (multiple tools + final decision)")
print("-" * 90)

for task_name, task in [("easy", easy_task.task), ("medium", medium_task.task)]:
    env = CyberCrimeInvestigatorEnv()
    obs, info = env.reset(task, randomize=False)
    
    episode_rewards = []
    
    # Tool steps
    tools = ["lookup_phone_reputation", "check_previous_reports"]
    for tool in tools:
        action = Action(
            action_type='tool',
            tool_name=tool,
            fraud_type=None,
            risk_level=None,
            recommended_action=None
        )
        obs, reward, terminated, truncated, info = env.step(action)
        episode_rewards.append(reward.value)
        if terminated or truncated:
            break
    
    # Final decision
    if not terminated and not truncated:
        action = Action(
            action_type='final',
            fraud_type=task["ground_truth"]["fraud_type"],
            risk_level=task["ground_truth"]["risk_level"],
            recommended_action=task["ground_truth"]["recommended_action"]
        )
        obs, reward, terminated, truncated, info = env.step(action)
        episode_rewards.append(reward.value)
    
    # Check all rewards
    all_valid = all(0 < r < 1 for r in episode_rewards)
    status = "✓" if all_valid else "✗"
    final_reward = episode_rewards[-1] if episode_rewards else None
    
    print(f"{status} {task_name:10} final_reward={final_reward:.3f}, all_valid={all_valid}")
    if not all_valid:
        all_pass = False
        print(f"   Rewards: {episode_rewards}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 90)
if all_pass:
    print("✅ ALL TESTS PASSED - All scores strictly within (0, 1) for OpenEnv submission")
    print("=" * 90)
    sys.exit(0)
else:
    print("❌ SOME TESTS FAILED - Score boundary violations detected")
    print("=" * 90)
    sys.exit(1)
