"""Quick test to verify cybercrime-openenv deployment works"""
from env import CyberCrimeInvestigatorEnv
from tasks import easy_task
from models import Action

env = CyberCrimeInvestigatorEnv()
obs, _ = env.reset(easy_task.task, randomize=False)
action = Action(action_type='final', fraud_type='phishing', risk_level='high', recommended_action='block_phone')
obs, r, t1, t2, i = env.step(action)

reward_valid = 0 < r.value < 1
base_score_valid = 0 < i.get("base_score", -1) < 1
final_episodic_valid = 0 < i.get("final_episodic_reward", -1) < 1

print(f"reward={r.value:.3f} (valid={reward_valid})")
print(f"base_score={i.get('base_score'):.3f} (valid={base_score_valid})")
print(f"final_episodic={i.get('final_episodic_reward'):.3f} (valid={final_episodic_valid})")

if reward_valid and base_score_valid and final_episodic_valid:
    print("✓ Deployed cybercrime-openenv works perfectly!")
    exit(0)
else:
    print("✗ Validation failed")
    exit(1)
