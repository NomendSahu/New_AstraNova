task = {
    "description": "Analyze suspicious transaction after a scam call.",
    "initial_observation": {
        "complaint_text": "A customer service exec called saying my credit card had a fraudulent charge of 50k. He sent me an OTP to 'cancel' it, but 50k was deducted.",
        "phone_number": "+91-8888888888",
        "transaction_amount": 50000.0,
        "upi_id": "refunddesk@ybl",
        "victim_age": 35,
        "digital_literacy_level": "medium",
        "previous_reports": 1
    },
    "hidden_evidence": {
        "lookup_phone_reputation": "Number is unlisted. Caller ID spoofing strongly suspected.",
        "trace_transaction": "Funds instantly transferred from refunddesk@ybl to a crypto exchange account.",
        "check_previous_reports": "UPI ID involved in 5 other complaints this month.",
        "detect_fraud_network": "Phone number metadata matches tools used by a known OTP-harvesting operation."
    },
    "ground_truth": {
        "fraud_type": "otp_fraud",
        "risk_level": "critical",
        "recommended_action": "freeze_account"
    }
}