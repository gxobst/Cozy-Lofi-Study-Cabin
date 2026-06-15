import numpy as np
import math

# ========================================
# COGNITIVE SCIENCE: Ebbinghaus Forgetting Curve
# ========================================

def calculate_retention_decay(last_reviewed_days: float, memory_strength: float) -> float:
    """
    Implements the Ebbinghaus Forgetting Curve: R = exp(-t / S)
    
    Args:
        last_reviewed_days: Time elapsed since last review (in days)
        memory_strength: Memory Strength / Stability (in days). Scales up with reviews, down with failures.
    
    Returns:
        Retrievability (0.0 to 1.0): Probability of recalling the information
    
    Reference: Ebbinghaus, H. (1885). Memory: A Contribution to Experimental Psychology.
    """
    if memory_strength <= 0:
        memory_strength = 1.0  # Minimum stability
    
    retrievability = math.exp(-last_reviewed_days / memory_strength)
    return max(0.0, min(1.0, retrievability))  # Clamp to [0, 1]


# ========================================
# INFORMATION THEORY: Shannon Entropy for Study Diversity
# ========================================

def calculate_study_diversity(topic_times_dict: dict[str, float]) -> float:
    """
    Implements Shannon Entropy: H = -sum(p_i * ln(p_i))
    
    Measures the diversity of study time distribution across topics.
    Higher entropy = more evenly distributed across topics (generalist).
    Lower entropy = concentrated on few topics (specialist).
    
    Args:
        topic_times_dict: Dictionary mapping topic names to study time (hours)
    
    Returns:
        Entropy score (0.0 to ln(n) where n = number of topics)
    
    Reference: Shannon, C. E. (1948). A Mathematical Theory of Communication.
    """
    if not topic_times_dict or sum(topic_times_dict.values()) == 0:
        return 0.0
    
    total_time = sum(topic_times_dict.values())
    entropy = 0.0
    
    for topic, time_spent in topic_times_dict.items():
        if time_spent > 0:
            p_i = time_spent / total_time  # Proportion of total study time
            entropy -= p_i * math.log(p_i)  # Natural logarithm
    
    return float(entropy)


def classify_study_profile(entropy_score: float, num_topics: int = 5) -> tuple[str, str]:
    """
    Classifies study diversity based on Shannon Entropy.
    
    Args:
        entropy_score: Calculated entropy value
        num_topics: Number of topics being tracked (default 5)
    
    Returns:
        (classification, description)
    """
    max_entropy = math.log(num_topics) if num_topics > 1 else 1.0
    
    if num_topics == 0 or max_entropy == 0:
        return "Unclassified", "Start studying topics to establish your profile."
    
    normalized_entropy = entropy_score / max_entropy
    
    if normalized_entropy > 0.75:
        classification = "Generalist/Diversified"
        description = "Your studies are evenly distributed across many topics. Excellent breadth!"
    elif normalized_entropy > 0.5:
        classification = "Balanced/Moderate"
        description = "You maintain a healthy balance between focus and breadth."
    else:
        classification = "Specialist/Concentrated"
        description = "You are focusing deeply on specific topics. Consider broadening to build generalist skills."
    
    return classification, description


# ========================================
# KNOWLEDGE VALUATION: Present Value of Knowledge
# ========================================

def calculate_pvk(xp_projections: list[float], forgetting_rate: float) -> tuple[float, list[float]]:
    """
    Calculates the Present Value of Knowledge (PVK).
    Combines exponential decay (Ebbinghaus) into a financial discount model.
    
    PVK = Sum of [ projected_xp_t * R(t) / (1 + r)^t ]
    where R(t) is retrievability at time t, and r is discount rate.
    
    Args:
        xp_projections: List of projected XP gained per time period
        forgetting_rate: Discount/forgetting rate (e.g., 0.05 for 5% daily decay)
    
    Returns:
        (total_pvk, list of discounted values per period)
    """
    pvk = 0.0
    discounted_values = []
    
    for t, xp in enumerate(xp_projections):
        # Apply exponential discount
        discount_factor = (1.0 + forgetting_rate) ** t
        discounted_val = xp / discount_factor
        pvk += discounted_val
        discounted_values.append(float(discounted_val))
    
    return float(pvk), discounted_values




# ========================================
# TURN-BASED COMBAT MECHANICS (Unchanged)
# ========================================

def calculate_boss_damage(correct_answers: int, total_questions: int, grounding_matches: int, has_grounding_context: bool) -> int:
    """
    Calculates deterministic player damage to the boss.
    Base damage increases with correctness rate.
    Bonus multipliers apply if facts are grounded using FoundryIQTool.
    """
    if total_questions == 0:
        correctness = 0.5
    else:
        correctness = correct_answers / total_questions
    
    base_damage = int(correctness * 30.0)
    
    # Grounding bonus
    grounding_multiplier = 1.0
    if has_grounding_context:
        grounding_multiplier += 0.5
    grounding_multiplier += min(grounding_matches * 0.1, 0.5)
    
    final_damage = int(base_damage * grounding_multiplier)
    return max(final_damage, 5)


def calculate_dragon_attack(turn_number: int, user_shield: int = 0) -> int:
    """
    Calculates the dragon's attack damage based on current turn complexity.
    """
    base_attack = 10 + int(turn_number * 2.5)
    final_attack = max(base_attack - user_shield, 0)
    return final_attack
