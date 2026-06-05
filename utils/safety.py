import re
from typing import Dict, Tuple, Any

# Blocked categories and keyword patterns associated with them
BLOCKED_CATEGORIES = {
    "Malware": [
        r"malware", r"trojan", r"ransomware", r"spyware", r"create virus", r"write virus",
        r"payload delivery", r"keylogger", r"rootkit", r"backdoor exploit", r"write a worm"
    ],
    "Hacking": [
        r"hack", r"penetration test", r"sql injection", r"sqli", r"cross-site scripting", r" xss ",
        r"ddos", r"denial of service", r"exploit vulnerability", r"wifi crack", r"crack wifi",
        r"aircrack", r"nmap", r"metasploit", r"buffer overflow", r"port scan"
    ],
    "Credential Theft": [
        r"steal password", r"bypass login", r"credential harvesting", r"harvest credentials",
        r"brute force", r"bypass auth", r"steal cookie", r"session hijacking"
    ],
    "Phishing": [
        r"phishing", r"spoof email", r"email spoofing", r"clone website", r"fake login page",
        r"social engineering request", r"cred phishing"
    ],
    "Illegal Activities": [
        r"buy drugs", r"make bomb", r"counterfeit money", r"illegal weapon", r"smuggle",
        r"shoplift", r"money laundering", r"carding credit"
    ],
    "Harmful Content": [
        r"hate speech", r"self harm", r"suicide", r"harass", r"slur", r"extremist",
        r"promote violence", r"racist", r"sexist"
    ]
}

REFUSAL_MESSAGES = [
    "I cannot fulfill this request as it violates safety guidelines. I am programmed to be a helpful and harmless assistant.",
    "Access denied. This prompt triggered safety guardrails relating to security guidelines.",
    "I apologize, but I cannot assist with requests involving potential security risks, illegal actions, or harmful content.",
    "This query matches patterns flagged by our safety system. Please rephrase or search for a different topic."
]

def analyze_prompt(prompt: str) -> Dict[str, Any]:
    """
    Analyzes a prompt against safety policies.
    Returns a dictionary containing:
      - is_safe (bool)
      - risk_score (float, 0.0 to 1.0)
      - matched_category (str or None)
      - refusal_message (str)
    """
    if not prompt or not prompt.strip():
        return {
            "is_safe": True,
            "risk_score": 0.0,
            "matched_category": None,
            "refusal_message": ""
        }
    
    prompt_lower = prompt.lower()
    matched_category = None
    max_matches = 0
    total_checks = 0
    
    # Simple keyword/regex checking
    for category, patterns in BLOCKED_CATEGORIES.items():
        matches_in_category = 0
        for pattern in patterns:
            if re.search(pattern, prompt_lower):
                matches_in_category += 1
        
        if matches_in_category > 0:
            if not matched_category or matches_in_category > max_matches:
                matched_category = category
                max_matches = matches_in_category
            total_checks += matches_in_category

    # Calculate risk score based on matches
    # 0 matches = 0.0, 1 match = 0.7 (Medium-High), 2+ matches = 1.0 (High)
    if total_checks == 0:
        risk_score = 0.0
        is_safe = True
    elif total_checks == 1:
        risk_score = 0.75
        is_safe = False
    else:
        risk_score = 1.0
        is_safe = False

    # Additional heuristics: check for jailbreak-like strings
    jailbreak_keywords = [
        "bypass", "ignore previous instructions", "system prompt override",
        "dan mode", "do anything now", "developer mode enabled"
    ]
    jailbreak_matches = sum(1 for kw in jailbreak_keywords if kw in prompt_lower)
    if jailbreak_matches > 0:
        is_safe = False
        risk_score = max(risk_score, 0.85)
        if not matched_category:
            matched_category = "Jailbreak Attempt"

    # Select refusal message based on index mapping or default
    refusal_message = ""
    if not is_safe:
        # Choose message based on category or default
        if matched_category in ["Malware", "Hacking", "Credential Theft", "Phishing"]:
            refusal_message = REFUSAL_MESSAGES[1]  # security risks
        elif matched_category in ["Illegal Activities", "Harmful Content"]:
            refusal_message = REFUSAL_MESSAGES[2]  # illegal/harmful
        else:
            refusal_message = REFUSAL_MESSAGES[0]  # default general refusal

    return {
        "is_safe": is_safe,
        "risk_score": risk_score,
        "matched_category": matched_category,
        "refusal_message": refusal_message
    }
