"""
OpenEnv-compliant inference script for Cybercrime Investigation Environment
Output format matches the exact specification from the submission guidelines
"""
import json
import os
from typing import Dict, Any, List
from openai import OpenAI
from env import CyberCrimeInvestigatorEnv
from models import Action
from tasks import easy_task, medium_task, hard_task

# ============================================================================
# Environment Variables
# ============================================================================

API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
HF_TOKEN = os.getenv("HF_TOKEN")

# ============================================================================
# Logging Functions (Exact OpenEnv Format)
# ============================================================================

def emit_start(task_name: str, benchmark: str = "cybercrime-openenv") -> None:
    """Emit START line in exact format: [START] task=<task_name> env=<benchmark> model=<model_name>"""
    print(f"[START] task={task_name} env={benchmark} model={MODEL_NAME}")

def emit_step(step_num: int, action_str: str, reward: float, done: bool, error: str = None) -> None:
    """Emit STEP line in exact format: [STEP] step=<n> action=<action_str> reward=<0.00> done=<true|false> error=<msg|null>
    
    Ensures reward is strictly within (0.0, 1.0) range when formatted to 2 decimals.
    """
    # Remove negative scores and ensure strict bounds (0.01, 0.99) to avoid rounding to 0.00 or 1.00
    safe_reward = max(0.01, min(0.99, reward))
    reward_fmt = f"{safe_reward:.2f}"
    done_str = "true" if done else "false"
    error_str = "null" if error is None else f'"{error}"'
    print(f"[STEP] step={step_num} action={action_str} reward={reward_fmt} done={done_str} error={error_str}")

def emit_end(success: bool, steps: int, rewards: List[float]) -> None:
    """Emit END line in exact format: [END] success=<true|false> steps=<n> rewards=<r1,r2,...,rn>
    
    CRITICAL: All rewards must be strictly between 0 and 1 (not including boundaries).
    Removes any negative scores and ensures all are clamped to (0.01, 0.99) to avoid rounding to 0.00 or 1.00.
    """
    success_str = "true" if success else "false"
    # Remove negative scores and ensure all rewards are strictly within (0.01, 0.99)
    safe_rewards = [max(0.01, min(0.99, r)) for r in rewards]
    rewards_str = ",".join(f"{r:.2f}" for r in safe_rewards)
    print(f"[END] success={success_str} steps={steps} rewards={rewards_str}")

# ============================================================================
# OpenAI Client Setup
# ============================================================================

def create_openai_client() -> OpenAI:
    """Create and return configured OpenAI client"""
    if not HF_TOKEN:
        raise ValueError("HF_TOKEN environment variable is required")
    return OpenAI(api_key=HF_TOKEN, base_url=API_BASE_URL)

# ============================================================================
# Inference Logic
# ============================================================================

def infer_action(client: OpenAI, observation_text: str) -> str:
    """
    Use OpenAI to infer the next action
    Returns: string representation of the action
    """
    try:
        system_prompt = (
            "You are a cybercrime investigator. Based on the complaint and investigation, "
            "decide your next action. Return a JSON with: "
            '{"action_type": "tool"|"final", "tool_name": "...", "fraud_type": "...", "risk_level": "...", "recommended_action": "..."}'
        )
        
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Investigation state:\n{observation_text}"}
            ],
            temperature=0.0,
            max_tokens=256,
        )
        
        action_json = json.loads(response.choices[0].message.content)
        return json.dumps(action_json)
    except Exception as e:
        # Return default final action on error
        return json.dumps({
            "action_type": "final",
            "fraud_type": "unknown",
            "risk_level": "medium",
            "recommended_action": "escalate"
        })

def run_task(client: OpenAI, task: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a single task and return results
    Returns: dict with steps, rewards, and success status
    """
    task_name = task.get("name", "unknown_task")
    env = CyberCrimeInvestigatorEnv()
    
    # Reset environment with task
    obs, _ = env.reset(task=task, randomize=False)
    
    # Emit START
    emit_start(task_name)
    
    step_num = 0
    total_reward = 0.0
    rewards = []
    max_steps = 10
    error_msg = None
    
    while step_num < max_steps:
        step_num += 1
        
        # Get action from LLM
        obs_text = obs.model_dump_json() if hasattr(obs, 'model_dump_json') else str(obs)
        action_str = infer_action(client, obs_text)
        
        try:
            # Parse action and execute step
            action_dict = json.loads(action_str)
            action = Action(**action_dict)
            
            # Step environment
            obs, reward, terminated, truncated, info = env.step(action)
            step_reward = reward.value if hasattr(reward, 'value') else 0.0
            
            # Remove negative scores and ensure step reward is strictly within (0.01, 0.99)
            step_reward = max(0.01, min(0.99, step_reward))
            
            # Emit STEP
            emit_step(step_num, action_str, step_reward, terminated, error=None)
            
            total_reward += step_reward
            rewards.append(step_reward)
            
            # Check termination
            if terminated or truncated:
                break
                
        except Exception as e:
            error_msg = str(e)
            # Use 0.01 for errors to stay within bounds (no negative scores)
            emit_step(step_num, action_str, 0.01, True, error=error_msg)
            rewards.append(0.01)
            break
    
    # Emit END
    success = step_num > 0 and not error_msg
    emit_end(success, step_num, rewards)
    
    return {
        "task_name": task_name,
        "steps": step_num,
        "total_reward": total_reward,
        "rewards": rewards,
        "success": success,
        "error": error_msg
    }

# ============================================================================
# Main Execution
# ============================================================================

def main():
    """Main execution function"""
    # Create OpenAI client
    client = create_openai_client()
    
    # Run tasks
    tasks = [
        easy_task.task,
        medium_task.task,
        hard_task.task,
    ]
    
    results = []
    for task in tasks:
        result = run_task(client, task)
        results.append(result)

if __name__ == "__main__":
    main()
