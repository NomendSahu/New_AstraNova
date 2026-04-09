import random
import copy
import gymnasium as gym
from gymnasium import spaces
from models import Observation, Action, Reward
from graders.fraud_grader import grade_final_decision
from score_validator import ensure_score_bounds, validate_info_dict
from typing import Tuple, Dict, Any, Union

class CyberCrimeInvestigatorEnv(gym.Env):
    metadata = {"render_modes": ["human"]}
    # Define investigation rewards for tool usage (converted to positive values)
    # Higher values = more useful tools; Lower values = less useful tools
    # All values must be strictly between 0 and 1
    TOOL_COSTS = {
        "lookup_phone_reputation": 0.35,   # Previously -0.05
        "trace_transaction": 0.25,          # Previously -0.08 (most costly, lowest reward)
        "ip_geolocation": 0.35,             # Previously -0.05
        "domain_whois": 0.40,               # Previously -0.04 (least costly, highest reward)
        "check_previous_reports": 0.45,     # Previously -0.03
        "detect_fraud_network": 0.25        # Previously -0.07 (most costly, lowest reward)
    }

    def _randomize_task_data(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Procedurally manipulates the task data every episode to prevent memorization."""
        obs = task["initial_observation"]
        gt  = task["ground_truth"]

        # 1. Randomize Financial Data & Dynamically Shift Ground Truth
        if obs.get("transaction_amount") is not None:
            multiplier = random.uniform(0.4, 3.5)   # wider swing for more score variance
            obs["transaction_amount"] = round(obs["transaction_amount"] * multiplier, 2)

            if obs["transaction_amount"] > 100000.0:
                gt["risk_level"] = "critical"
            elif obs["transaction_amount"] < 10000.0 and gt["risk_level"] in ["critical", "high"]:
                gt["risk_level"] = "medium"
            elif 10000.0 <= obs["transaction_amount"] <= 40000.0:
                # borderline zone — occasionally downgrade to high
                if random.random() < 0.4:
                    gt["risk_level"] = "high"

        # 2. Randomize Identifiers (Phone, IP, Age, Reports)
        if obs.get("victim_age") is not None:
            obs["victim_age"] = max(18, min(80, obs["victim_age"] + random.randint(-12, 12)))

        if obs.get("phone_number") is not None:
            prefix = obs["phone_number"][:-4]
            obs["phone_number"] = f"{prefix}{random.randint(1000, 9999)}"

        if obs.get("ip_address") is not None:
            parts = obs["ip_address"].split(".")
            if len(parts) == 4:
                parts[2] = str(random.randint(0, 254))
                parts[3] = str(random.randint(1, 254))
                obs["ip_address"] = ".".join(parts)

        # Randomize previous_reports — none/few/many gives agent different signals
        if "previous_reports" in obs:
            obs["previous_reports"] = random.choice([0, 0, 1, 2, 3, 5, 8, 12])

        # Occasionally shuffle digital literacy to confuse a pattern-matching agent
        if obs.get("digital_literacy_level") is not None and random.random() < 0.35:
            obs["digital_literacy_level"] = random.choice(["low", "medium", "high"])

        # 3. Richer NLP noise pool
        noise_phrases = [
            " Please help me quickly.",
            " I am very stressed about this.",
            " Do I need to contact the police?",
            " They sounded extremely convincing.",
            " I replied before I realized what was happening.",
            " My bank has not responded to my complaint yet.",
            " This happened very late at night.",
            " I have never experienced anything like this before.",
            " I am not sure if I made a mistake.",
            " Several of my contacts received the same message.",
        ]
        obs["complaint_text"] += random.choice(noise_phrases)

        return task

    def __init__(self):
        super(CyberCrimeInvestigatorEnv, self).__init__()
        self.current_task = None
        self._observation = None
        self.done = False
        self.max_steps = 5  # Feature 5: Step limit
        self.cumulative_step_rewards = 0.0 # Track to ensure bounded final score
        
        # Define formal gymnasium Observation Space and Action Space to pass meta checks
        self.action_space = spaces.Dict({
            "action_type": spaces.Discrete(2), # 0: tool, 1: final
            "tool_name": spaces.Text(max_length=100),
            "fraud_type": spaces.Text(max_length=100),
            "risk_level": spaces.Text(max_length=100),
            "recommended_action": spaces.Text(max_length=100)
        })
        
        self.observation_space = spaces.Dict({
            "complaint_text": spaces.Text(max_length=5000),
            "phone_number": spaces.Text(max_length=20),
            "ip_address": spaces.Text(max_length=45),
            "step_count": spaces.Discrete(10)
        })

    def reset(self, task: Dict[str, Any], randomize: bool = True) -> Tuple[Observation, Dict[str, Any]]:
        """Resets the environment with a new task.

        Args:
            task:      The task definition dict.
            randomize: If True (default), apply procedural data randomization.
                       Set to False for user-provided tasks to preserve the
                       classifier's ground truth and extracted entities exactly.
        """
        self.current_task = copy.deepcopy(task)

        if randomize:
            self.current_task = self._randomize_task_data(self.current_task)
        else:
            # Still append a noise phrase so each re-run of the same case
            # presents slightly different text to the agent.
            noise_phrases = [
                " Please help me quickly.",
                " I am very stressed about this.",
                " Do I need to contact the police?",
                " They sounded extremely convincing.",
                " I replied before I realized what was happening.",
                " My bank has not responded to my complaint yet.",
                " This happened very late at night.",
                " Several of my contacts received the same message.",
            ]
            obs = self.current_task["initial_observation"]
            obs["complaint_text"] += random.choice(noise_phrases)

        self.done = False
        self.cumulative_step_rewards = 0.0

        obs_data = self.current_task["initial_observation"]
        self._observation = Observation(**obs_data)
        
        # Gymnasium standard requires reset to return observation, info
        return self._observation, {}

    def state(self) -> Tuple[Observation, Dict[str, Any]]:
        """Returns the current observation and environment state metadata."""
        if self._observation is None:
            raise RuntimeError("Environment has not been reset yet. Call reset() before state().")

        return self._observation, {
            "step_count": self._observation.step_count,
            "done": self.done,
            "tool_results": self._observation.tool_results.copy()
        }

    def step(self, action: Union[Action, dict]) -> Tuple[Observation, Reward, bool, bool, Dict[str, Any]]:
        if self.done:
            raise RuntimeError("Episode is already done. Call reset().")
            
        if isinstance(action, dict):
            action = Action(**action)
            
        self._observation.step_count += 1
        info = {}
        
        # FEATURE 1 & 2: Tools and Cost System
        if action.action_type == "tool":
            tool = action.tool_name
            hidden_evidence = self.current_task.get("hidden_evidence", {})
            
            if tool in self._observation.tool_results:
                step_reward_val = 0.15  # Low positive reward for redundant tool (previously -0.1)
                reason = f"Redundant tool usage: {tool} already queried."
            elif tool in hidden_evidence:
                self._observation.tool_results[tool] = hidden_evidence[tool]
                step_reward_val = self.TOOL_COSTS.get(tool, 0.30)  # Use positive tool rewards
                reason = f"Evidence gathered using {tool}."
            else:
                step_reward_val = 0.15  # Low positive reward for invalid tool (previously -0.1)
                reason = f"Invalid tool or no evidence available for {tool}."
            
            self.cumulative_step_rewards += step_reward_val
            # Clamp reward value to strictly between 0.01 and 0.99 (to avoid 0.00 or 1.00 when formatted)
            clamped_reward = max(0.01, min(0.99, step_reward_val))
            reward = Reward(value=clamped_reward, reason=reason)
            
            # FEATURE 5: Step Limit Enforcement
            if self._observation.step_count >= self.max_steps:
                self.done = True
                info["termination"] = "max_steps_reached"
                
                # Return minimum reward for max steps reached without final decision
                min_reward_value = 0.01  # Small positive reward instead of negative
                return self._observation, Reward(value=min_reward_value, reason="Max steps reached without final decision."), False, True, info
                
            return self._observation, reward, False, False, info

        # FEATURE 6: Reward Shaping
        elif action.action_type == "final":
            ground_truth = self.current_task["ground_truth"]
            base_score = grade_final_decision(action, ground_truth)
            
            # Feature 3 Bonus: Fraud network detection
            # Cap bonus to keep score strictly below 1.0
            if "detect_fraud_network" in self._observation.tool_results and base_score >= 0.7:
                base_score = min(0.99, base_score + 0.1)  # Cap at 0.99 instead of allowing 1.0
            
            # Small penalty for false accusations (reduce score, not go negative)
            if base_score < 0.6:
                base_score = max(0.01, base_score * 0.5)  # Reduce by half but keep positive
                reason = "Incorrect classification or false accusation."
            else:
                reason = "Investigation concluded successfully."
                
            # Bound total episodic reward strictly between (0.01, 0.99)
            expected_total = base_score + self.cumulative_step_rewards
            bounded_total = max(0.01, min(0.99, expected_total))
            
            # The RL step reward is the delta needed to hit the bounded_total
            step_reward_val = bounded_total - self.cumulative_step_rewards
            self.cumulative_step_rewards += step_reward_val
            
            self.done = True
            # Ensure final scores are within bounds
            final_reward = max(0.01, min(0.99, self.cumulative_step_rewards))
            base_bounded = max(0.01, min(0.99, base_score))
            info["final_episodic_reward"] = final_reward
            info["base_score"] = base_bounded
            
            # Ensure reward value is also strictly between 0.01 and 0.99
            reward_value = max(0.01, min(0.99, round(step_reward_val, 4)))
            
            # Return new Gym API mapping: obs, reward, terminated, truncated, info
            return self._observation, Reward(value=reward_value, reason=reason), True, False, info
            
        else:
            raise ValueError("Invalid action_type. Must be 'tool' or 'final'.")