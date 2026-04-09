from env import CyberCrimeInvestigatorEnv
from tasks import easy_task
from models import Action

env = CyberCrimeInvestigatorEnv()
obs, info = env.reset(easy_task.task, randomize=False)

# Test final action
act = Action(action_type='final', fraud_type='phishing', risk_level='high', recommended_action='block_phone')
o, r, t1, t2, i = env.step(act)

print(f'Final reward: {r.value:.3f} (valid: {0 < r.value < 1})')
print(f'Base score: {i.get("base_score", "N/A")}')
print(f'All scores valid: {0 < r.value < 1 and (0 < i.get("base_score", 0) < 1)}')
