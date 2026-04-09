from models import Action
from typing import Dict, Any

def grade_final_decision(action: Action, ground_truth: Dict[str, str]) -> float:
    """
    Grades the agent's final decision. Base score maxes out at 0.9.
    The remaining 0.1 is awarded dynamically in the environment for network detection.
    """
    score = 0.0
    
    if action.fraud_type == ground_truth.get('fraud_type'):
        score += 0.4
    if action.risk_level == ground_truth.get('risk_level'):
        score += 0.3
    if action.recommended_action == ground_truth.get('recommended_action'):
        score += 0.2
    
    # Ensure score is strictly between 0 and 1 (not including boundaries)
    # Minimum score of 0.01 when no conditions match (won't round to 0.00 in output)
    # Maximum of 0.99 (won't round to 1.00 in output)
    bounded = max(0.01, min(0.99, round(score, 2)))
    # Prevent exact boundaries even after rounding
    if bounded == 0.0:
        bounded = 0.01
    if bounded == 1.0:
        bounded = 0.99
    return bounded