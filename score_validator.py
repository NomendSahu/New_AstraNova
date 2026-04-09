"""
Score Validation Module - DEFENSIVE LAYER FOR OPENENV PHASE 2

This module provides strict validation to ensure ALL scores returned to the validator
are strictly within (0, 1) bounds. Used at every point where scores are created or serialized.

CRITICAL: This is the last line of defense to prevent Phase 2 failures.
"""

import math
from typing import Union, Tuple

# ============================================================================
# Strict Constants
# ============================================================================

MIN_SAFE_SCORE = 0.01  # Minimum allowed score (won't round to 0.00 when formatted to 2 decimals)
MAX_SAFE_SCORE = 0.99  # Maximum allowed score (won't round to 1.00 when formatted to 2 decimals)

def ensure_score_bounds(value: Union[float, int]) -> float:
    """
    CRITICAL FUNCTION: Ensures a score is strictly within (0.01, 0.99).
    
    This function ensures scores won't round to 0.00 or 1.00 when formatted to 2 decimals.
    It is used as the final safety check before any score leaves the system.
    
    Args:
        value: A float or int score to validate
        
    Returns:
        float: A score strictly within (MIN_SAFE_SCORE, MAX_SAFE_SCORE)
        
    Raises:
        ValueError: If the bounded value somehow equals 0.0 or 1.0 (should never happen)
    """
    # Handle NaN and Inf
    if value != value:  # NaN check
        return 0.5  # Default to middle
    if math.isinf(value):
        return MAX_SAFE_SCORE if value > 0 else MIN_SAFE_SCORE
    
    # Clamp to safe range (0.01, 0.99)
    bounded = max(MIN_SAFE_SCORE, min(MAX_SAFE_SCORE, float(value)))
    
    # SANITY CHECK: Ensure we never return exact boundaries
    if bounded <= 0.0 or bounded == 0.0:
        return MIN_SAFE_SCORE
    if bounded >= 1.0 or bounded == 1.0:
        return MAX_SAFE_SCORE
    
    # Final verification
    assert 0.0 < bounded < 1.0, f"CRITICAL: Score {bounded} is not strictly in (0, 1)!"
    
    return bounded


def validate_episode_scores(rewards: list) -> Tuple[list, bool]:
    """
    Validate that all episode rewards are within bounds and return safe versions.
    
    Args:
        rewards: List of float rewards from an episode
        
    Returns:
        Tuple of (safe_rewards, all_valid_bool)
    """
    safe_rewards = []
    for r in rewards:
        safe = ensure_score_bounds(r)
        safe_rewards.append(safe)
    
    all_valid = all(0.0 < r < 1.0 for r in safe_rewards)
    return safe_rewards, all_valid


def validate_reward_object(reward_value: float) -> dict:
    """
    Validate and return a safe reward dictionary for API response.
    
    This should be called EVERY time a Reward is serialized for HTTP response.
    
    Args:
        reward_value: The float reward value
        
    Returns:
        dict: Safe reward dict with bounded value
    """
    safe_value = ensure_score_bounds(reward_value)
    return {
        "value": safe_value,
        "timestamp_checked": True
    }


def validate_info_dict(info: dict) -> dict:
    """
    Validate all score fields in an info dict.
    
    Checks for fields like 'final_episodic_reward', 'base_score', etc.
    
    Args:
        info: Info dictionary that might contain scores
        
    Returns:
        dict: Safe info dict with all scores bounded
    """
    safe_info = dict(info)
    
    # List of fields that might contain scores
    score_fields = ['final_episodic_reward', 'base_score', 'cumulative_reward', 'episode_return']
    
    for field in score_fields:
        if field in safe_info:
            try:
                val = safe_info[field]
                if isinstance(val, (int, float)):
                    safe_info[field] = ensure_score_bounds(val)
            except:
                # If we can't validate, keep the field as-is
                pass
    
    return safe_info


def check_score_validity(score: float, context: str = "") -> bool:
    """
    Check if a score is valid without modifying it.
    Returns True if valid, False otherwise.
    
    Useful for assertions and logging.
    """
    is_valid = 0.0 < score < 1.0
    is_exact_boundary = (score == 0.0 or score == 1.0)
    
    if not is_valid:
        print(f"[SCORE_VALIDATOR] INVALID SCORE DETECTED: {score} {context} (exact_boundary={is_exact_boundary})")
    
    return is_valid


# ============================================================================
# API Response Wrapper
# ============================================================================

class SafeRewardResponse:
    """
    Wrapper for reward responses that guarantees score bounds.
    """
    def __init__(self, value: float, reason: str = ""):
        self.value = ensure_score_bounds(value)
        self.reason = reason
    
    def model_dump(self) -> dict:
        return {"value": self.value, "reason": self.reason}
    
    def __dict__(self) -> dict:
        return {"value": self.value, "reason": self.reason}


# ============================================================================
# Test & Verification
# ============================================================================

if __name__ == "__main__":
    print("Testing score validator...")
    
    test_cases = [
        (-1.0, "negative"),
        (0.0, "exact zero"),
        (0.001, "min boundary"),
        (0.5, "middle"),
        (0.999, "max boundary"),
        (1.0, "exact one"),
        (2.0, "over one"),
        (float('inf'), "infinity"),
        (float('-inf'), "negative infinity"),
        (float('nan'), "NaN"),
    ]
    
    for val, desc in test_cases:
        bounded = ensure_score_bounds(val)
        valid = 0.0 < bounded < 1.0
        status = "✓" if valid else "✗"
        print(f"{status} {desc:20} {val:10} -> {bounded:.3f}")
