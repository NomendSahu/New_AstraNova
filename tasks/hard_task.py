task = {
    "description": "Detect coordinated fraud ring using shared IP and UPI.",
    "initial_observation": {
        "complaint_text": "I downloaded an app to invest in global stocks. It showed 200% returns in a week. When I tried to withdraw, they asked for a 30% tax fee via UPI.",
        "upi_id": "globaltrade_vip@icici",
        "ip_address": "192.168.10.55", 
        "transaction_amount": 150000.0,
        "victim_age": 42,
        "digital_literacy_level": "high",
        "previous_reports": 0
    },
    "hidden_evidence": {
        "ip_geolocation": "IP maps to a residential ISP in London. [WARNING: High probability of commercial VPN proxy routing].",
        "trace_transaction": "Funds bounced through 3 intermediate UPI accounts. Final destination obfuscated.",
        "domain_whois": "Domain registered 48 hours ago. Registrar info masked by privacy guard.",
        "check_previous_reports": "No previous reports found for this specific UPI ID (Likely a newly purchased mule account).",
        "detect_fraud_network": "CRITICAL MATCH: The device fingerprint and IP subnet were actively used in 14 other investment scams over the last month across 3 different states."
    },
    "ground_truth": {
        "fraud_type": "investment_scam",
        "risk_level": "critical",
        "recommended_action": "report_cybercrime"
    }
}