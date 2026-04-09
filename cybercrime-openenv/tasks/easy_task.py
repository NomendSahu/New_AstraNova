task = {
    "description": "Detect obvious phishing message targeting an elderly victim.",
    "initial_observation": {
        "complaint_text": "I received an urgent SMS saying my bank account will be blocked. It asked me to click http://verify-kyc-hdfc-update.com/login to update my PAN card.",
        "phone_number": "+91-9876543210",
        "victim_age": 68,
        "digital_literacy_level": "low",
        "previous_reports": 0
    },
    "hidden_evidence": {
        "lookup_phone_reputation": "Phone number reported 54 times in the last 48 hours for SMS spam.",
        "domain_whois": "Domain registered 2 days ago. Registrar located offshore.",
        "check_previous_reports": "No previous reports from this specific victim."
    },
    "ground_truth": {
        "fraud_type": "phishing",
        "risk_level": "high",
        "recommended_action": "block_phone"
    }
}