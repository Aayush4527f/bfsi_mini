"""
Synthetic Dataset for Axiom Validation & Testing.

Contains 20 diverse AML cases spanning all typology categories with:
- Realistic PII for privacy guard testing
- Multi-jurisdiction transactions for geographic anomaly detection
- Structuring patterns for volume/velocity analysis
- Sanctions-adjacent entities for external intelligence testing
- Golden-reference narratives for evaluation framework benchmarking

Each case is tagged with expected typologies and risk levels so tests
can assert the right agents get activated and the right indicators fire.
"""

from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional
import json
from data.schemas import (
    Transaction, Account, Customer, CaseData,
    CommunicationRecord, TransactionType, RiskLevel,
)


# ─────────────────────────────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────────────────────────────

_BASE = datetime(2025, 6, 1)


def _dt(days: int = 0, hours: int = 0) -> datetime:
    return _BASE + timedelta(days=days, hours=hours)


# ─────────────────────────────────────────────────────────────────────
# Case 1 — Classic Structuring (Smurfing)
# Expected: volume_velocity, transaction_fraud
# ─────────────────────────────────────────────────────────────────────

def case_structuring_smurfing() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-001",
        name="David Raymond Chen",
        date_of_birth=datetime(1978, 11, 2),
        ssn_last_four="6734",
        address="892 Birchwood Lane",
        city="Miami",
        state="FL",
        country="US",
        phone="305-555-0147",
        email="dchen78@protonmail.com",
        occupation="Import/Export Consultant",
        employer="Pacific Freight Logistics LLC",
        annual_income=78000.0,
        customer_since=datetime(2022, 3, 10),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-001", "SYN-ACCT-002"],
        notes=["Multiple cash deposits just below CTR threshold"],
    )

    acct_checking = Account(
        account_id="SYN-ACCT-001",
        account_type="checking",
        owner_id="SYN-CUST-001",
        opened_date=datetime(2022, 3, 10),
        status="active",
        balance=34500.00,
        average_monthly_balance=12000.00,
        typical_transaction_amount=800.00,
        risk_flags=["structuring_pattern", "cash_intensive"],
    )
    acct_savings = Account(
        account_id="SYN-ACCT-002",
        account_type="savings",
        owner_id="SYN-CUST-001",
        opened_date=datetime(2022, 3, 10),
        status="active",
        balance=61200.00,
        average_monthly_balance=45000.00,
        typical_transaction_amount=2000.00,
        risk_flags=["rapid_balance_increase"],
    )

    txns = []
    # 14 cash deposits in 10 days, all $8,000-$9,900
    amounts = [9800, 9500, 9700, 8900, 9200, 9600, 9100, 9400, 9900, 8800, 9300, 9000, 9700, 9500]
    for i, amt in enumerate(amounts):
        branch = ["Miami Downtown", "Coral Gables", "Brickell", "Doral"][i % 4]
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-001-{i+1:03d}",
            date=_dt(days=i, hours=10 + (i % 3)),
            amount=float(amt),
            currency="USD",
            transaction_type=TransactionType.CASH,
            sender_account=None,
            receiver_account="SYN-ACCT-001",
            receiver_name="David Raymond Chen",
            location=f"{branch} Branch",
            country="US",
            description=f"Cash deposit at {branch}",
            risk_flags=["just_below_ctr"] if amt < 10000 else [],
        ))
    # Immediate wire out after accumulation
    txns.append(Transaction(
        transaction_id="SYN-TXN-001-015",
        date=_dt(days=15),
        amount=125000.00,
        transaction_type=TransactionType.INTERNATIONAL_WIRE,
        sender_account="SYN-ACCT-001",
        receiver_account="EXT-HK-88432",
        sender_name="David Raymond Chen",
        receiver_name="Golden Horizon Trading Ltd",
        country="HK",
        description="Wire to Hong Kong — invoice payment",
        risk_flags=["large_wire", "high_risk_jurisdiction"],
    ))

    return CaseData(
        case_id="SYN-CASE-001",
        alert_date=_dt(days=16),
        alert_reason="Structuring: 14 cash deposits below $10,000 CTR threshold in 10-day window",
        alert_source="TMS-Automated",
        subjects=[subject],
        accounts=[acct_checking, acct_savings],
        transactions=txns,
        total_amount=258800.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=15),
        initial_risk_score=0.88,
        priority=RiskLevel.HIGH,
        notes=["Deposits rotated across 4 branches", "Wire recipient in Hong Kong"],
        metadata={"expected_typologies": ["volume_velocity", "transaction_fraud", "geographic_anomaly"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 2 — Trade-Based Money Laundering
# Expected: transaction_fraud, country_risk, geographic_anomaly
# ─────────────────────────────────────────────────────────────────────

def case_trade_based_ml() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-002",
        name="Ahmed Al-Rashid",
        date_of_birth=datetime(1970, 5, 18),
        ssn_last_four="2291",
        address="1500 Commercial Blvd, Suite 410",
        city="Houston",
        state="TX",
        country="US",
        phone="713-555-0289",
        email="ahmed.rashid@globaltradeventures.com",
        occupation="CEO",
        employer="Global Trade Ventures Inc",
        annual_income=250000.0,
        customer_since=datetime(2019, 8, 1),
        risk_rating=RiskLevel.HIGH,
        pep_status=False,
        accounts=["SYN-ACCT-003"],
        notes=["Trade-based company with inconsistent invoicing"],
    )

    acct = Account(
        account_id="SYN-ACCT-003",
        account_type="business_checking",
        owner_id="SYN-CUST-002",
        opened_date=datetime(2019, 8, 1),
        status="active",
        balance=420000.00,
        average_monthly_balance=300000.00,
        typical_transaction_amount=50000.00,
        risk_flags=["trade_discrepancy", "round_amounts"],
    )

    txns = [
        # Incoming wires — over-invoiced goods
        Transaction(
            transaction_id="SYN-TXN-002-001",
            date=_dt(days=0),
            amount=185000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-UAE-55100",
            receiver_account="SYN-ACCT-003",
            sender_name="Al Maktoum Trading FZE",
            receiver_name="Global Trade Ventures Inc",
            country="AE",
            description="Payment for 500 metric tons steel rebar — INV-2025-0891",
            risk_flags=["over_invoiced"],
        ),
        Transaction(
            transaction_id="SYN-TXN-002-002",
            date=_dt(days=5),
            amount=220000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-UAE-55100",
            receiver_account="SYN-ACCT-003",
            sender_name="Al Maktoum Trading FZE",
            receiver_name="Global Trade Ventures Inc",
            country="AE",
            description="Payment for 600 metric tons steel rebar — INV-2025-0912",
            risk_flags=["over_invoiced"],
        ),
        # Outgoing wires — actual cost of goods (much lower)
        Transaction(
            transaction_id="SYN-TXN-002-003",
            date=_dt(days=7),
            amount=95000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-003",
            receiver_account="EXT-CN-33200",
            sender_name="Global Trade Ventures Inc",
            receiver_name="Shenzhen Iron & Steel Co.",
            country="CN",
            description="Supplier payment — PO-2025-3341",
        ),
        Transaction(
            transaction_id="SYN-TXN-002-004",
            date=_dt(days=8),
            amount=110000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-003",
            receiver_account="EXT-TR-44100",
            sender_name="Global Trade Ventures Inc",
            receiver_name="Istanbul Metal Export AS",
            country="TR",
            description="Supplier payment — PO-2025-3355",
        ),
        # Profit extraction — wired to personal account offshore
        Transaction(
            transaction_id="SYN-TXN-002-005",
            date=_dt(days=12),
            amount=195000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-003",
            receiver_account="EXT-CH-77000",
            sender_name="Global Trade Ventures Inc",
            receiver_name="Rashid Holdings AG",
            country="CH",
            description="Management consulting fees Q2-2025",
            risk_flags=["shell_company", "tax_haven"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-002",
        alert_date=_dt(days=14),
        alert_reason="Trade-based ML: Over-invoiced imports with profit extraction to Swiss entity",
        alert_source="TMS-Automated",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        total_amount=805000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=12),
        initial_risk_score=0.82,
        priority=RiskLevel.HIGH,
        notes=[
            "Invoice amounts exceed market rates by ~60%",
            "Swiss recipient shares surname with subject",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "country_risk", "geographic_anomaly"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 3 — Funnel Account (Money Mule Network)
# Expected: volume_velocity, account_health, transaction_fraud
# ─────────────────────────────────────────────────────────────────────

def case_funnel_account() -> CaseData:
    mule = Customer(
        customer_id="SYN-CUST-003",
        name="Jessica Marie Thompson",
        date_of_birth=datetime(1995, 8, 30),
        ssn_last_four="1187",
        address="2247 Sunset Ave, Apt 3B",
        city="Phoenix",
        state="AZ",
        country="US",
        phone="480-555-0331",
        email="jthompson95@gmail.com",
        occupation="Freelance Social Media Manager",
        annual_income=32000.0,
        customer_since=datetime(2024, 11, 1),
        risk_rating=RiskLevel.HIGH,
        accounts=["SYN-ACCT-004"],
        notes=["New account with immediate high-volume activity"],
    )

    acct = Account(
        account_id="SYN-ACCT-004",
        account_type="checking",
        owner_id="SYN-CUST-003",
        opened_date=datetime(2024, 11, 1),
        status="active",
        balance=890.00,
        average_monthly_balance=2500.00,
        typical_transaction_amount=150.00,
        risk_flags=["funnel_account", "rapid_in_out", "new_account_high_volume"],
    )

    txns = []
    # Multiple P2P deposits from different senders, then quick withdrawal
    senders = [
        ("Carlos Mendez", "EXT-P2P-101"), ("Brianna Wallace", "EXT-P2P-102"),
        ("Raj Patel", "EXT-P2P-103"), ("Yuki Tanaka", "EXT-P2P-104"),
        ("Dmitri Volkov", "EXT-P2P-105"), ("Fatima Osei", "EXT-P2P-106"),
        ("Liam O'Brien", "EXT-P2P-107"), ("Mei-Lin Zhao", "EXT-P2P-108"),
    ]
    for i, (name, acct_id) in enumerate(senders):
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-003-{i+1:03d}",
            date=_dt(days=i // 2, hours=9 + i),
            amount=float([2800, 3200, 2500, 3400, 2900, 3100, 2700, 3300][i]),
            transaction_type=TransactionType.ACH,
            sender_account=acct_id,
            receiver_account="SYN-ACCT-004",
            sender_name=name,
            receiver_name="Jessica Marie Thompson",
            country="US",
            description=f"Zelle from {name}",
            risk_flags=["P2P_unrelated_sender"],
        ))
    # Quick withdrawals / crypto purchase
    txns.append(Transaction(
        transaction_id="SYN-TXN-003-009",
        date=_dt(days=5),
        amount=12000.00,
        transaction_type=TransactionType.CRYPTO,
        sender_account="SYN-ACCT-004",
        receiver_name="Coinbase BTC Purchase",
        description="Bitcoin purchase via linked exchange",
        risk_flags=["crypto_offramp"],
    ))
    txns.append(Transaction(
        transaction_id="SYN-TXN-003-010",
        date=_dt(days=5, hours=2),
        amount=9500.00,
        transaction_type=TransactionType.CASH,
        sender_account="SYN-ACCT-004",
        sender_name="Jessica Marie Thompson",
        location="Phoenix Central Branch",
        country="US",
        description="Cash withdrawal",
        risk_flags=["just_below_ctr"],
    ))

    return CaseData(
        case_id="SYN-CASE-003",
        alert_date=_dt(days=6),
        alert_reason="Funnel account: 8 unrelated P2P senders, rapid crypto/cash extraction",
        alert_source="TMS-Automated",
        subjects=[mule],
        accounts=[acct],
        transactions=txns,
        total_amount=45400.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=5),
        initial_risk_score=0.91,
        priority=RiskLevel.CRITICAL,
        notes=["Account opened 30 days prior to activity surge"],
        metadata={"expected_typologies": ["volume_velocity", "account_health", "transaction_fraud"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 4 — PEP Corruption & Bribery
# Expected: country_risk, geographic_anomaly, (external intelligence)
# ─────────────────────────────────────────────────────────────────────

def case_pep_corruption() -> CaseData:
    pep = Customer(
        customer_id="SYN-CUST-004",
        name="Alejandro Gutiérrez-Morales",
        date_of_birth=datetime(1965, 2, 14),
        ssn_last_four="9903",
        address="7701 Biscayne Blvd, Penthouse",
        city="Miami",
        state="FL",
        country="US",
        phone="305-555-0772",
        email="a.gutierrez@gmail.com",
        occupation="Former Deputy Minister of Infrastructure",
        employer="Government of Veridonia (retired)",
        annual_income=120000.0,
        customer_since=datetime(2021, 6, 15),
        risk_rating=RiskLevel.HIGH,
        pep_status=True,
        accounts=["SYN-ACCT-005", "SYN-ACCT-006"],
        notes=[
            "PEP — Former Deputy Minister, Veridonia",
            "US permanent resident since 2020",
            "Multiple luxury real estate purchases",
        ],
    )

    shell_entity = Customer(
        customer_id="SYN-CUST-004B",
        name="Veridonia Development Corp",
        address="1209 Orange Street",
        city="Wilmington",
        state="DE",
        country="US",
        occupation="Real estate holding company",
        customer_since=datetime(2021, 7, 1),
        risk_rating=RiskLevel.HIGH,
        accounts=["SYN-ACCT-006"],
        notes=["Delaware-registered shell, sole director is subject"],
    )

    personal = Account(
        account_id="SYN-ACCT-005",
        account_type="checking",
        owner_id="SYN-CUST-004",
        opened_date=datetime(2021, 6, 15),
        status="active",
        balance=89000.00,
        average_monthly_balance=75000.00,
        typical_transaction_amount=5000.00,
        risk_flags=["pep_account"],
    )
    shell_acct = Account(
        account_id="SYN-ACCT-006",
        account_type="business_checking",
        owner_id="SYN-CUST-004B",
        opened_date=datetime(2021, 7, 1),
        status="active",
        balance=2300000.00,
        risk_flags=["shell_company", "pep_linked", "high_balance"],
    )

    txns = [
        Transaction(
            transaction_id="SYN-TXN-004-001",
            date=_dt(days=0),
            amount=500000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-VD-90001",
            receiver_account="SYN-ACCT-006",
            sender_name="Construcciones del Estado SA",
            receiver_name="Veridonia Development Corp",
            country="VE",
            description="Consulting services — infrastructure advisory",
            risk_flags=["pep_origin", "government_contract"],
        ),
        Transaction(
            transaction_id="SYN-TXN-004-002",
            date=_dt(days=3),
            amount=750000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-PA-60200",
            receiver_account="SYN-ACCT-006",
            sender_name="Central American Infrastructure Fund",
            receiver_name="Veridonia Development Corp",
            country="PA",
            description="Project management fee",
            risk_flags=["pep_origin", "panama"],
        ),
        Transaction(
            transaction_id="SYN-TXN-004-003",
            date=_dt(days=10),
            amount=1100000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-006",
            receiver_account="EXT-TITLE-001",
            sender_name="Veridonia Development Corp",
            receiver_name="Florida Prestige Title Co.",
            country="US",
            description="Purchase — 7701 Biscayne Blvd Penthouse",
            risk_flags=["real_estate_purchase", "luxury_asset"],
        ),
        Transaction(
            transaction_id="SYN-TXN-004-004",
            date=_dt(days=15),
            amount=85000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-006",
            receiver_account="SYN-ACCT-005",
            sender_name="Veridonia Development Corp",
            receiver_name="Alejandro Gutiérrez-Morales",
            country="US",
            description="Director compensation",
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-004",
        alert_date=_dt(days=17),
        alert_reason="PEP alert: Large inflows from government-linked entities via shell company",
        alert_source="KYC-PEP Screening",
        subjects=[pep, shell_entity],
        accounts=[personal, shell_acct],
        transactions=txns,
        total_amount=2435000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=15),
        initial_risk_score=0.95,
        priority=RiskLevel.CRITICAL,
        notes=[
            "Subject was Deputy Minister during contracts awarded to sender",
            "Shell company has no employees and minimal operating history",
        ],
        metadata={"expected_typologies": ["country_risk", "geographic_anomaly", "account_health"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 5 — Cryptocurrency Layering & Mixing
# Expected: transaction_fraud, volume_velocity
# ─────────────────────────────────────────────────────────────────────

def case_crypto_mixing() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-005",
        name="Tyler James Bennett",
        date_of_birth=datetime(1992, 4, 10),
        ssn_last_four="5502",
        address="1881 NW 23rd St",
        city="Portland",
        state="OR",
        country="US",
        phone="503-555-0198",
        email="tyler.b@tutanota.com",
        occupation="Independent Software Developer",
        annual_income=95000.0,
        customer_since=datetime(2023, 1, 20),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-007"],
        notes=["Self-declared crypto investor"],
    )

    acct = Account(
        account_id="SYN-ACCT-007",
        account_type="checking",
        owner_id="SYN-CUST-005",
        opened_date=datetime(2023, 1, 20),
        status="active",
        balance=18200.00,
        average_monthly_balance=15000.00,
        typical_transaction_amount=3000.00,
        risk_flags=["crypto_high_volume"],
    )

    txns = [
        # Fiat in
        Transaction(
            transaction_id="SYN-TXN-005-001",
            date=_dt(days=0),
            amount=49500.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-KRAKEN-001",
            receiver_account="SYN-ACCT-007",
            sender_name="Payward Inc (Kraken)",
            receiver_name="Tyler James Bennett",
            description="Crypto exchange withdrawal",
            country="US",
            risk_flags=["crypto_exchange"],
        ),
        Transaction(
            transaction_id="SYN-TXN-005-002",
            date=_dt(days=1),
            amount=49500.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-007",
            receiver_account="EXT-BINANCE-001",
            sender_name="Tyler James Bennett",
            receiver_name="Binance Holdings Ltd",
            country="KY",
            description="Wire to exchange — BTC purchase",
            risk_flags=["crypto_exchange", "offshore"],
        ),
        # Pattern repeats — mixing
        Transaction(
            transaction_id="SYN-TXN-005-003",
            date=_dt(days=3),
            amount=48000.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-COINBASE-001",
            receiver_account="SYN-ACCT-007",
            sender_name="Coinbase Inc",
            receiver_name="Tyler James Bennett",
            description="Crypto liquidation",
            country="US",
        ),
        Transaction(
            transaction_id="SYN-TXN-005-004",
            date=_dt(days=4),
            amount=47000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-007",
            receiver_account="EXT-KUCOIN-001",
            sender_name="Tyler James Bennett",
            receiver_name="KuCoin International",
            country="SC",  # Seychelles
            description="Wire to exchange",
            risk_flags=["crypto_exchange", "high_risk_jurisdiction"],
        ),
        Transaction(
            transaction_id="SYN-TXN-005-005",
            date=_dt(days=7),
            amount=45000.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-GEMINI-001",
            receiver_account="SYN-ACCT-007",
            sender_name="Gemini Trust Company",
            receiver_name="Tyler James Bennett",
            description="Crypto liquidation",
            country="US",
        ),
        Transaction(
            transaction_id="SYN-TXN-005-006",
            date=_dt(days=8),
            amount=44500.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-007",
            receiver_account="EXT-BYBIT-001",
            sender_name="Tyler James Bennett",
            receiver_name="Bybit Fintech Ltd",
            country="AE",
            description="Wire to exchange",
            risk_flags=["crypto_exchange"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-005",
        alert_date=_dt(days=10),
        alert_reason="Crypto layering: Rapid cycling through 5+ exchanges with offshore destinations",
        alert_source="TMS-Automated",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        total_amount=283500.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=8),
        initial_risk_score=0.79,
        priority=RiskLevel.HIGH,
        notes=[
            "Funds cycle through US-regulated then offshore exchanges",
            "Consistent 1-3% value loss per cycle suggestive of mixer fees",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "volume_velocity", "geographic_anomaly"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 6 — Human Trafficking Indicators
# Expected: textual_content, volume_velocity, geographic_anomaly
# ─────────────────────────────────────────────────────────────────────

def case_human_trafficking() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-006",
        name="Nikolai Petrov Zarev",
        date_of_birth=datetime(1980, 9, 5),
        ssn_last_four="3371",
        address="4410 Westheimer Rd, Unit 12",
        city="Houston",
        state="TX",
        country="US",
        phone="832-555-0466",
        email="n.zarev@yahoo.com",
        occupation="Staffing Agency Owner",
        employer="EuroStaff Solutions LLC",
        annual_income=180000.0,
        customer_since=datetime(2023, 4, 1),
        risk_rating=RiskLevel.HIGH,
        accounts=["SYN-ACCT-008"],
        notes=["Operates labor staffing for hospitality industry"],
    )

    acct = Account(
        account_id="SYN-ACCT-008",
        account_type="business_checking",
        owner_id="SYN-CUST-006",
        opened_date=datetime(2023, 4, 1),
        status="active",
        balance=67000.00,
        average_monthly_balance=55000.00,
        typical_transaction_amount=3000.00,
        risk_flags=["payroll_anomalies"],
    )

    txns = []
    # Payroll-like payments to many individuals, very low amounts
    workers = [
        "Anya Kovacs", "Irina Balakin", "Svetlana Morozova",
        "Elena Dragovic", "Tatiana Kovalenko", "Olga Sorokina",
        "Maria Petrescu", "Nadia Volkov", "Katarina Dzuric",
        "Vera Stankovic", "Daniela Miteva", "Sonja Hadzic",
    ]
    for i, name in enumerate(workers):
        for week in range(4):
            txns.append(Transaction(
                transaction_id=f"SYN-TXN-006-{i+1:02d}{week+1}",
                date=_dt(days=week * 7 + (i % 3)),
                amount=180.00,  # Far below minimum wage
                transaction_type=TransactionType.ACH,
                sender_account="SYN-ACCT-008",
                receiver_account=f"EXT-WORKER-{i+1:03d}",
                sender_name="EuroStaff Solutions LLC",
                receiver_name=name,
                country="US",
                description=f"Weekly wages — {name}",
                risk_flags=["below_minimum_wage"] if week == 0 else [],
            ))
    # Payment for "housing"
    txns.append(Transaction(
        transaction_id="SYN-TXN-006-050",
        date=_dt(days=1),
        amount=8500.00,
        transaction_type=TransactionType.CHECK,
        sender_account="SYN-ACCT-008",
        receiver_name="Premier Extended Stay Suites",
        description="Monthly housing — 12 rooms block booking",
        risk_flags=["bulk_housing"],
    ))

    comms = [
        CommunicationRecord(
            date=_dt(days=2),
            type="note",
            content="Teller reported workers appeared to be accompanied by male escort during branch visit. Workers did not speak English, escort held all IDs.",
            parties=["Branch Teller #4412"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-006",
        alert_date=_dt(days=30),
        alert_reason="Potential labor trafficking: Below-subsistence payroll, bulk housing, worker red flags",
        alert_source="BSA-Officer Referral",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        communications=comms,
        total_amount=17140.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=28),
        initial_risk_score=0.90,
        priority=RiskLevel.CRITICAL,
        notes=[
            "12 Eastern European workers paid $180/week ($4.50/hr)",
            "Workers housed in employer-controlled lodging",
            "Teller noted workers appeared fearful and controlled",
        ],
        metadata={"expected_typologies": ["textual_content", "volume_velocity", "account_health"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 7 — Insider Threat / Employee Fraud
# Expected: account_health, transaction_fraud
# ─────────────────────────────────────────────────────────────────────

def case_insider_threat() -> CaseData:
    employee = Customer(
        customer_id="SYN-CUST-007",
        name="Sandra Lynn Reeves",
        date_of_birth=datetime(1988, 12, 3),
        ssn_last_four="8846",
        address="317 Maple Court",
        city="Charlotte",
        state="NC",
        country="US",
        phone="704-555-0559",
        email="s.reeves@bankofamerica.com",
        occupation="Branch Operations Manager",
        employer="First National Bank",
        annual_income=72000.0,
        customer_since=datetime(2015, 3, 1),
        risk_rating=RiskLevel.LOW,
        accounts=["SYN-ACCT-009"],
        notes=["Employee account — 10 year tenure"],
    )

    acct = Account(
        account_id="SYN-ACCT-009",
        account_type="checking",
        owner_id="SYN-CUST-007",
        opened_date=datetime(2015, 3, 1),
        status="active",
        balance=14500.00,
        average_monthly_balance=8000.00,
        typical_transaction_amount=500.00,
        risk_flags=["employee_account", "unusual_credits"],
    )

    txns = []
    # Small diversions from dormant customer accounts
    dormant_sources = [
        ("DORMANT-ACCT-221", "Estate of Harold Fischer"),
        ("DORMANT-ACCT-334", "Estate of Ruth Whitfield"),
        ("DORMANT-ACCT-450", "Inactive — Maria Santos"),
    ]
    for i, (src_acct, src_name) in enumerate(dormant_sources):
        for j in range(5):
            txns.append(Transaction(
                transaction_id=f"SYN-TXN-007-{i+1}{j+1:02d}",
                date=_dt(days=i * 10 + j * 2),
                amount=float([1200, 950, 1100, 875, 1050][j]),
                transaction_type=TransactionType.TRANSFER,
                sender_account=src_acct,
                receiver_account="SYN-ACCT-009",
                sender_name=src_name,
                receiver_name="Sandra Lynn Reeves",
                country="US",
                description="Account maintenance fee reversal",
                risk_flags=["dormant_source", "employee_recipient"],
            ))

    return CaseData(
        case_id="SYN-CASE-007",
        alert_date=_dt(days=35),
        alert_reason="Employee fraud: Systematic transfers from dormant accounts to employee personal account",
        alert_source="Internal Audit",
        subjects=[employee],
        accounts=[acct],
        transactions=txns,
        total_amount=15525.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=30),
        initial_risk_score=0.85,
        priority=RiskLevel.HIGH,
        notes=[
            "Subject has branch-level override authority on dormant accounts",
            "All transfers coded as 'fee reversals' — no corresponding fees exist",
        ],
        metadata={"expected_typologies": ["account_health", "transaction_fraud"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 8 — Terrorist Financing (Charity Front)
# Expected: country_risk, geographic_anomaly, textual_content
# ─────────────────────────────────────────────────────────────────────

def case_terrorist_financing() -> CaseData:
    charity = Customer(
        customer_id="SYN-CUST-008",
        name="Humanitarian Relief Foundation",
        address="5500 Wisconsin Ave, Suite 300",
        city="Chevy Chase",
        state="MD",
        country="US",
        phone="301-555-0833",
        email="info@hrfoundation.org",
        occupation="501(c)(3) Non-Profit",
        annual_income=0.0,
        customer_since=datetime(2020, 9, 1),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-010"],
        notes=["Registered charity — international relief operations"],
    )

    director = Customer(
        customer_id="SYN-CUST-008B",
        name="Youssef Karim Al-Hamdi",
        date_of_birth=datetime(1975, 1, 20),
        ssn_last_four="4410",
        address="5502 Wisconsin Ave, Apt 14C",
        city="Chevy Chase",
        state="MD",
        country="US",
        phone="301-555-0834",
        email="yk.alhamdi@hrfoundation.org",
        occupation="Executive Director",
        employer="Humanitarian Relief Foundation",
        annual_income=90000.0,
        customer_since=datetime(2020, 9, 1),
        risk_rating=RiskLevel.HIGH,
        pep_status=False,
        accounts=["SYN-ACCT-011"],
        notes=["Signatory on charity account"],
    )

    charity_acct = Account(
        account_id="SYN-ACCT-010",
        account_type="non_profit",
        owner_id="SYN-CUST-008",
        opened_date=datetime(2020, 9, 1),
        status="active",
        balance=340000.00,
        average_monthly_balance=200000.00,
        typical_transaction_amount=25000.00,
        risk_flags=["high_risk_jurisdictions", "npo_account"],
    )
    personal_acct = Account(
        account_id="SYN-ACCT-011",
        account_type="checking",
        owner_id="SYN-CUST-008B",
        opened_date=datetime(2020, 9, 1),
        status="active",
        balance=22000.00,
    )

    txns = [
        # Donations in
        Transaction(
            transaction_id="SYN-TXN-008-001",
            date=_dt(days=0),
            amount=75000.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-DONOR-001",
            receiver_account="SYN-ACCT-010",
            sender_name="Anonymous Donor — DAF",
            receiver_name="Humanitarian Relief Foundation",
            country="US",
            description="Donor-advised fund grant",
        ),
        Transaction(
            transaction_id="SYN-TXN-008-002",
            date=_dt(days=2),
            amount=50000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="EXT-DONOR-002",
            receiver_account="SYN-ACCT-010",
            sender_name="Gulf Philanthropy Group",
            receiver_name="Humanitarian Relief Foundation",
            country="QA",
            description="Disaster relief grant",
            risk_flags=["foreign_ngo_donor"],
        ),
        # Disbursements to high-risk regions
        Transaction(
            transaction_id="SYN-TXN-008-003",
            date=_dt(days=5),
            amount=40000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-010",
            receiver_account="EXT-SY-001",
            sender_name="Humanitarian Relief Foundation",
            receiver_name="Al-Nur Medical Supplies",
            country="TR",  # Ostensibly Turkey but near Syrian border
            description="Medical supplies — Idlib refugee camp",
            risk_flags=["conflict_zone_adjacent", "high_risk_region"],
        ),
        Transaction(
            transaction_id="SYN-TXN-008-004",
            date=_dt(days=8),
            amount=35000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-010",
            receiver_account="EXT-SO-001",
            sender_name="Humanitarian Relief Foundation",
            receiver_name="East Africa Relief Network",
            country="SO",  # Somalia
            description="Food aid distribution program",
            risk_flags=["OFAC_sanctions_risk", "high_risk_region"],
        ),
        Transaction(
            transaction_id="SYN-TXN-008-005",
            date=_dt(days=10),
            amount=30000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-010",
            receiver_account="EXT-YE-001",
            sender_name="Humanitarian Relief Foundation",
            receiver_name="Yemen Children's Aid Society",
            country="YE",  # Yemen
            description="School rebuilding fund",
            risk_flags=["OFAC_sanctions_risk", "conflict_zone"],
        ),
        # Diversion to director
        Transaction(
            transaction_id="SYN-TXN-008-006",
            date=_dt(days=12),
            amount=15000.00,
            transaction_type=TransactionType.TRANSFER,
            sender_account="SYN-ACCT-010",
            receiver_account="SYN-ACCT-011",
            sender_name="Humanitarian Relief Foundation",
            receiver_name="Youssef Karim Al-Hamdi",
            country="US",
            description="Travel reimbursement and per diem",
            risk_flags=["self_dealing"],
        ),
    ]

    comms = [
        CommunicationRecord(
            date=_dt(days=9),
            type="email",
            content="Brother, the supplies have been redirected as discussed. The new contact in Idlib will handle distribution to the brothers. No documentation needed for the final delivery.",
            parties=["yk.alhamdi@hrfoundation.org", "unknown_recipient@protonmail.com"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-008",
        alert_date=_dt(days=13),
        alert_reason="TF indicators: NPO disbursements to sanctioned/conflict regions with suspicious communications",
        alert_source="OFAC Screening + TMS",
        subjects=[charity, director],
        accounts=[charity_acct, personal_acct],
        transactions=txns,
        communications=comms,
        total_amount=245000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=12),
        initial_risk_score=0.93,
        priority=RiskLevel.CRITICAL,
        notes=[
            "Disbursements to Somalia and Yemen — OFAC sanctioned regions",
            "Email intercept suggests diversion of supplies",
            "Director self-dealing via 'travel reimbursement'",
        ],
        metadata={"expected_typologies": ["country_risk", "geographic_anomaly", "textual_content"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 9 — Ransomware Proceeds Laundering
# Expected: transaction_fraud, volume_velocity
# ─────────────────────────────────────────────────────────────────────

def case_ransomware_laundering() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-009",
        name="Kevin Alexander Marsh",
        date_of_birth=datetime(1990, 6, 28),
        ssn_last_four="7714",
        address="1055 Technology Park Dr",
        city="Austin",
        state="TX",
        country="US",
        phone="512-555-0621",
        email="kmarsh@darknode.io",
        occupation="Cybersecurity Consultant",
        annual_income=110000.0,
        customer_since=datetime(2022, 8, 15),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-012", "SYN-ACCT-013"],
        notes=["Self-employed IT security contractor"],
    )

    checking = Account(
        account_id="SYN-ACCT-012",
        account_type="checking",
        owner_id="SYN-CUST-009",
        opened_date=datetime(2022, 8, 15),
        status="active",
        balance=43000.00,
        average_monthly_balance=20000.00,
        typical_transaction_amount=5000.00,
        risk_flags=["crypto_linked", "sudden_wealth"],
    )
    business = Account(
        account_id="SYN-ACCT-013",
        account_type="business_checking",
        owner_id="SYN-CUST-009",
        opened_date=datetime(2023, 2, 1),
        status="active",
        balance=180000.00,
        risk_flags=["shell_company"],
    )

    txns = [
        # Large crypto liquidations
        Transaction(
            transaction_id="SYN-TXN-009-001",
            date=_dt(days=0),
            amount=75000.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-PAXOS-001",
            receiver_account="SYN-ACCT-012",
            sender_name="Paxos Trust Company",
            receiver_name="Kevin Alexander Marsh",
            country="US",
            description="USDC → USD conversion",
            risk_flags=["stablecoin_liquidation"],
        ),
        Transaction(
            transaction_id="SYN-TXN-009-002",
            date=_dt(days=1),
            amount=82000.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-CIRCLE-001",
            receiver_account="SYN-ACCT-012",
            sender_name="Circle Internet Financial",
            receiver_name="Kevin Alexander Marsh",
            country="US",
            description="USDC redemption",
            risk_flags=["stablecoin_liquidation"],
        ),
        # Move to business account
        Transaction(
            transaction_id="SYN-TXN-009-003",
            date=_dt(days=2),
            amount=150000.00,
            transaction_type=TransactionType.TRANSFER,
            sender_account="SYN-ACCT-012",
            receiver_account="SYN-ACCT-013",
            sender_name="Kevin Alexander Marsh",
            receiver_name="DarkNode Security LLC",
            country="US",
            description="Capital injection — business operating funds",
        ),
        # Fake invoices out
        Transaction(
            transaction_id="SYN-TXN-009-004",
            date=_dt(days=5),
            amount=45000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-013",
            receiver_account="EXT-RO-001",
            sender_name="DarkNode Security LLC",
            receiver_name="Bucharest CyberTech SRL",
            country="RO",
            description="Subcontractor payment — penetration testing",
            risk_flags=["eastern_europe"],
        ),
        Transaction(
            transaction_id="SYN-TXN-009-005",
            date=_dt(days=7),
            amount=38000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-013",
            receiver_account="EXT-RU-001",
            sender_name="DarkNode Security LLC",
            receiver_name="Kazan Informatics OOO",
            country="RU",
            description="Software licensing — security tools",
            risk_flags=["russia", "sanctions_risk"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-009",
        alert_date=_dt(days=9),
        alert_reason="Ransomware proceeds: Stablecoin liquidation → shell company → payments to RU/RO entities",
        alert_source="FinCEN Advisory Match",
        subjects=[subject],
        accounts=[checking, business],
        transactions=txns,
        total_amount=390000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=7),
        initial_risk_score=0.87,
        priority=RiskLevel.HIGH,
        notes=[
            "Stablecoin liquidation pattern matches FinCEN ransomware advisory",
            "Russian recipient entity linked to known bulletproof hosting provider",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "volume_velocity", "country_risk"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 10 — Elder Romance Scam (Victim-Side)
# Expected: textual_content, transaction_fraud, geographic_anomaly
# ─────────────────────────────────────────────────────────────────────

def case_elder_romance_scam() -> CaseData:
    victim = Customer(
        customer_id="SYN-CUST-010",
        name="Dorothy Mae Patterson",
        date_of_birth=datetime(1945, 7, 12),
        ssn_last_four="2239",
        address="88 Willow Creek Lane",
        city="Savannah",
        state="GA",
        country="US",
        phone="912-555-0147",
        email="dotpat45@aol.com",
        occupation="Retired Teacher",
        annual_income=38000.0,
        customer_since=datetime(2001, 11, 1),
        risk_rating=RiskLevel.LOW,
        accounts=["SYN-ACCT-014"],
        notes=[
            "Long-term customer, retired, widowed 2019",
            "Recent dramatic change in transaction behavior",
        ],
    )

    acct = Account(
        account_id="SYN-ACCT-014",
        account_type="savings",
        owner_id="SYN-CUST-010",
        opened_date=datetime(2001, 11, 1),
        status="active",
        balance=8200.00,
        average_monthly_balance=120000.00,
        typical_transaction_amount=300.00,
        risk_flags=["rapid_depletion", "elder_victim"],
    )

    txns = [
        Transaction(
            transaction_id="SYN-TXN-010-001",
            date=_dt(days=0),
            amount=5000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-014",
            receiver_account="EXT-NG-001",
            sender_name="Dorothy Mae Patterson",
            receiver_name="Williams Engineering Ltd",
            country="NG",
            description="Emergency — medical expenses for friend",
            risk_flags=["elder_victim", "nigeria"],
        ),
        Transaction(
            transaction_id="SYN-TXN-010-002",
            date=_dt(days=7),
            amount=8000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-014",
            receiver_account="EXT-GH-001",
            sender_name="Dorothy Mae Patterson",
            receiver_name="Gold Coast Shipping Inc",
            country="GH",
            description="Shipping costs for personal belongings",
            risk_flags=["elder_victim", "ghana"],
        ),
        Transaction(
            transaction_id="SYN-TXN-010-003",
            date=_dt(days=14),
            amount=15000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-014",
            sender_name="Dorothy Mae Patterson",
            receiver_name="Attorney Marcus Brown",
            country="US",
            description="Legal fees — immigration attorney",
            risk_flags=["possible_fictitious_entity"],
        ),
        Transaction(
            transaction_id="SYN-TXN-010-004",
            date=_dt(days=21),
            amount=25000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-014",
            receiver_account="EXT-MY-001",
            sender_name="Dorothy Mae Patterson",
            receiver_name="KL Investment Partners",
            country="MY",
            description="Investment opportunity — oil platform",
            risk_flags=["elder_victim", "investment_scam"],
        ),
        Transaction(
            transaction_id="SYN-TXN-010-005",
            date=_dt(days=28),
            amount=20000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-014",
            receiver_account="EXT-TR-002",
            sender_name="Dorothy Mae Patterson",
            receiver_name="Istanbul Customs Authority",
            country="TR",
            description="Customs clearance fees for package",
            risk_flags=["elder_victim", "advance_fee_scam"],
        ),
        # Gift card purchases
        Transaction(
            transaction_id="SYN-TXN-010-006",
            date=_dt(days=30),
            amount=4000.00,
            transaction_type=TransactionType.PURCHASE,
            sender_account="SYN-ACCT-014",
            sender_name="Dorothy Mae Patterson",
            location="Walmart #4421, Savannah GA",
            country="US",
            description="Apple Gift Cards — 8x $500",
            risk_flags=["gift_card_purchase", "elder_victim"],
        ),
        Transaction(
            transaction_id="SYN-TXN-010-007",
            date=_dt(days=32),
            amount=3500.00,
            transaction_type=TransactionType.PURCHASE,
            sender_account="SYN-ACCT-014",
            sender_name="Dorothy Mae Patterson",
            location="Target #2218, Savannah GA",
            country="US",
            description="Google Play Gift Cards — 7x $500",
            risk_flags=["gift_card_purchase", "elder_victim"],
        ),
    ]

    comms = [
        CommunicationRecord(
            date=_dt(days=15),
            type="note",
            content="Customer became emotional when asked about wire purpose. Stated she is helping her 'fiancé' (whom she met online 4 months ago) relocate from overseas. Has never met in person. Customer insisted transaction proceed despite teller concerns.",
            parties=["Branch Teller #7891"],
        ),
        CommunicationRecord(
            date=_dt(days=22),
            type="call",
            content="Customer called requesting daily wire limit increase from $10,000 to $50,000. When asked reason, stated 'my partner needs help with his business.' Noted customer sounded distressed.",
            parties=["Call Center Agent"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-010",
        alert_date=_dt(days=33),
        alert_reason="Romance scam: Elderly widow sending funds to multiple countries for online relationship",
        alert_source="Branch Referral + TMS",
        subjects=[victim],
        accounts=[acct],
        transactions=txns,
        communications=comms,
        total_amount=80500.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=32),
        initial_risk_score=0.92,
        priority=RiskLevel.CRITICAL,
        notes=[
            "Account balance dropped from $120K to $8K in 32 days",
            "Destinations: Nigeria, Ghana, Malaysia, Turkey — classic scam geography",
            "Gift card purchases indicate advance-fee fraud",
        ],
        metadata={"expected_typologies": ["textual_content", "transaction_fraud", "geographic_anomaly"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 11 — Real Estate ML (Layering via Property)
# Expected: transaction_fraud, account_health
# ─────────────────────────────────────────────────────────────────────

def case_real_estate_laundering() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-011",
        name="Mikhail Sergeyevich Volkov",
        date_of_birth=datetime(1968, 3, 25),
        ssn_last_four="6601",
        address="1 Fisher Island Dr, Unit 4802",
        city="Miami Beach",
        state="FL",
        country="US",
        phone="786-555-0903",
        email="mv@volkovcapital.com",
        occupation="Private Investor",
        employer="Volkov Capital Holdings LLC",
        annual_income=500000.0,
        customer_since=datetime(2020, 2, 1),
        risk_rating=RiskLevel.HIGH,
        accounts=["SYN-ACCT-015", "SYN-ACCT-016"],
        notes=["Russian-born US citizen, high-net-worth"],
    )

    personal = Account(
        account_id="SYN-ACCT-015",
        account_type="checking",
        owner_id="SYN-CUST-011",
        opened_date=datetime(2020, 2, 1),
        status="active",
        balance=890000.00,
        average_monthly_balance=600000.00,
        typical_transaction_amount=25000.00,
    )
    llc_acct = Account(
        account_id="SYN-ACCT-016",
        account_type="business_checking",
        owner_id="SYN-CUST-011",
        opened_date=datetime(2021, 5, 1),
        status="active",
        balance=3200000.00,
        risk_flags=["shell_company", "high_balance", "real_estate_layering"],
    )

    txns = [
        Transaction(
            transaction_id="SYN-TXN-011-001",
            date=_dt(days=0),
            amount=1500000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-CY-001",
            receiver_account="SYN-ACCT-016",
            sender_name="Limassol Ventures Ltd",
            receiver_name="Volkov Capital Holdings LLC",
            country="CY",
            description="Investment return — European fund",
            risk_flags=["cyprus", "shell_company_origin"],
        ),
        Transaction(
            transaction_id="SYN-TXN-011-002",
            date=_dt(days=3),
            amount=2000000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-BVI-001",
            receiver_account="SYN-ACCT-016",
            sender_name="Caribbean Blue Holdings Inc",
            receiver_name="Volkov Capital Holdings LLC",
            country="VG",
            description="Loan repayment",
            risk_flags=["BVI", "shell_company_origin"],
        ),
        Transaction(
            transaction_id="SYN-TXN-011-003",
            date=_dt(days=10),
            amount=3200000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-016",
            receiver_account="EXT-TITLE-002",
            sender_name="Volkov Capital Holdings LLC",
            receiver_name="Prestige Title Group LLC",
            country="US",
            description="Purchase 1 Fisher Island Dr Unit 4802 — all cash",
            risk_flags=["all_cash_real_estate", "luxury_property"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-011",
        alert_date=_dt(days=12),
        alert_reason="Real estate ML: Offshore shell companies funding $3.2M all-cash luxury condo purchase",
        alert_source="FinCEN GTO Alert",
        subjects=[subject],
        accounts=[personal, llc_acct],
        transactions=txns,
        total_amount=6700000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=10),
        initial_risk_score=0.89,
        priority=RiskLevel.HIGH,
        notes=[
            "Funds sourced from Cyprus and BVI shell entities",
            "All-cash real estate purchase on Fisher Island",
            "Subject has Russian connections flagged in adverse media",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "account_health", "country_risk"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 12 — Payroll / Tax Fraud
# Expected: volume_velocity, account_health
# ─────────────────────────────────────────────────────────────────────

def case_payroll_fraud() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-012",
        name="Robert Eugene Parker",
        date_of_birth=datetime(1973, 10, 17),
        ssn_last_four="3398",
        address="4200 N Lamar Blvd",
        city="Austin",
        state="TX",
        country="US",
        phone="512-555-0442",
        email="rparker@parkercontracting.net",
        occupation="Owner",
        employer="Parker Contracting Group LLC",
        annual_income=210000.0,
        customer_since=datetime(2018, 6, 1),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-017", "SYN-ACCT-018"],
    )

    business = Account(
        account_id="SYN-ACCT-017",
        account_type="business_checking",
        owner_id="SYN-CUST-012",
        opened_date=datetime(2018, 6, 1),
        status="active",
        balance=95000.00,
        average_monthly_balance=120000.00,
        typical_transaction_amount=8000.00,
    )
    personal = Account(
        account_id="SYN-ACCT-018",
        account_type="checking",
        owner_id="SYN-CUST-012",
        opened_date=datetime(2018, 6, 1),
        status="active",
        balance=175000.00,
        average_monthly_balance=25000.00,
        typical_transaction_amount=2000.00,
        risk_flags=["sudden_balance_increase"],
    )

    txns = []
    # Ghost employee payroll
    ghost_employees = [
        "Michael R. Parker", "Jennifer L. Parker", "Brian T. Parker",
        "Kimberly A. Parker", "Steven M. Parker",
    ]
    for week in range(8):
        for i, name in enumerate(ghost_employees):
            txns.append(Transaction(
                transaction_id=f"SYN-TXN-012-{week+1:02d}{i+1}",
                date=_dt(days=week * 7),
                amount=2800.00,
                transaction_type=TransactionType.ACH,
                sender_account="SYN-ACCT-017",
                receiver_account="SYN-ACCT-018" if name == "Robert Eugene Parker" else f"EXT-GHOST-{i+1:03d}",
                sender_name="Parker Contracting Group LLC",
                receiver_name=name,
                country="US",
                description=f"Payroll — {name}",
                risk_flags=["same_surname"] if "Parker" in name else [],
            ))

    return CaseData(
        case_id="SYN-CASE-012",
        alert_date=_dt(days=60),
        alert_reason="Payroll fraud: Ghost employees — all payees share subject's surname",
        alert_source="IRS Referral",
        subjects=[subject],
        accounts=[business, personal],
        transactions=txns,
        total_amount=112000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=56),
        initial_risk_score=0.76,
        priority=RiskLevel.MEDIUM,
        notes=[
            "5 payroll recipients all share surname 'Parker'",
            "One payroll goes directly to owner's personal account",
            "No W-2s filed for 3 of 5 'employees'",
        ],
        metadata={"expected_typologies": ["volume_velocity", "account_health"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 13 — Drug Trafficking Proceeds
# Expected: transaction_fraud, volume_velocity, geographic_anomaly
# ─────────────────────────────────────────────────────────────────────

def case_drug_proceeds() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-013",
        name="Luis Fernando Aguilar",
        date_of_birth=datetime(1983, 5, 9),
        ssn_last_four="1145",
        address="9920 Crenshaw Blvd",
        city="Los Angeles",
        state="CA",
        country="US",
        phone="323-555-0718",
        email="l.aguilar@lapromesa.com",
        occupation="Restaurant Owner",
        employer="La Promesa Authentic Mexican Grill",
        annual_income=60000.0,
        customer_since=datetime(2021, 9, 1),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-019"],
        notes=["Cash-intensive business — restaurant"],
    )

    acct = Account(
        account_id="SYN-ACCT-019",
        account_type="business_checking",
        owner_id="SYN-CUST-013",
        opened_date=datetime(2021, 9, 1),
        status="active",
        balance=310000.00,
        average_monthly_balance=45000.00,
        typical_transaction_amount=5000.00,
        risk_flags=["cash_intensive", "revenue_inconsistency"],
    )

    txns = []
    # Excessive cash deposits for a small restaurant
    for day in range(30):
        amt = [8500, 9200, 7800, 9400, 8900, 9100, 8700][day % 7]
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-013-{day+1:03d}",
            date=_dt(days=day),
            amount=float(amt),
            transaction_type=TransactionType.CASH,
            sender_name="La Promesa Authentic Mexican Grill",
            receiver_account="SYN-ACCT-019",
            location="LA Downtown Branch",
            country="US",
            description="Daily business deposit",
            risk_flags=["cash_intensive"],
        ))
    # Wire to Mexico
    txns.append(Transaction(
        transaction_id="SYN-TXN-013-031",
        date=_dt(days=31),
        amount=85000.00,
        transaction_type=TransactionType.INTERNATIONAL_WIRE,
        sender_account="SYN-ACCT-019",
        receiver_account="EXT-MX-001",
        sender_name="La Promesa Authentic Mexican Grill",
        receiver_name="Distribuidora Alimentos Del Norte SA de CV",
        country="MX",
        description="Supplier payment — food imports",
    ))

    return CaseData(
        case_id="SYN-CASE-013",
        alert_date=_dt(days=32),
        alert_reason="Drug proceeds: Cash deposits ($260K/mo) vastly exceed restaurant revenue capacity",
        alert_source="TMS-Automated",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        total_amount=346100.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=31),
        initial_risk_score=0.84,
        priority=RiskLevel.HIGH,
        notes=[
            "Average $8,700/day cash deposit — restaurant seats 40 people",
            "Cash revenue 5x industry benchmark for restaurant size",
            "Wire to Mexican distributor — same entity flagged in DEA bulletin",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "volume_velocity", "geographic_anomaly"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 14 — Ponzi / Investment Fraud
# Expected: transaction_fraud, dispute_pattern
# ─────────────────────────────────────────────────────────────────────

def case_ponzi_scheme() -> CaseData:
    operator = Customer(
        customer_id="SYN-CUST-014",
        name="Richard Allen Cromwell III",
        date_of_birth=datetime(1960, 8, 22),
        ssn_last_four="5567",
        address="100 Park Avenue, Suite 4200",
        city="New York",
        state="NY",
        country="US",
        phone="212-555-0199",
        email="rcromwell@cromwellwealth.com",
        occupation="Managing Partner",
        employer="Cromwell Wealth Advisors LLC",
        annual_income=750000.0,
        customer_since=datetime(2017, 1, 15),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-020", "SYN-ACCT-021"],
        notes=["Registered investment advisor"],
    )

    operating = Account(
        account_id="SYN-ACCT-020",
        account_type="business_checking",
        owner_id="SYN-CUST-014",
        opened_date=datetime(2017, 1, 15),
        status="active",
        balance=2100000.00,
        average_monthly_balance=3500000.00,
        typical_transaction_amount=100000.00,
        risk_flags=["commingled_funds"],
    )
    personal = Account(
        account_id="SYN-ACCT-021",
        account_type="checking",
        owner_id="SYN-CUST-014",
        opened_date=datetime(2017, 1, 15),
        status="active",
        balance=450000.00,
        risk_flags=["excessive_personal_draws"],
    )

    txns = []
    # Investor deposits
    investors = [
        ("Helen M. Ashworth", 250000), ("George W. Blackstone", 500000),
        ("Patricia R. Hartley", 175000), ("Franklin D. Nguyen", 300000),
        ("Beatrice K. Steinberg", 400000), ("Charles L. Whitmore", 225000),
    ]
    for i, (name, amt) in enumerate(investors):
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-014-{i+1:03d}",
            date=_dt(days=i * 3),
            amount=float(amt),
            transaction_type=TransactionType.WIRE,
            sender_account=f"EXT-INV-{i+1:03d}",
            receiver_account="SYN-ACCT-020",
            sender_name=name,
            receiver_name="Cromwell Wealth Advisors LLC",
            country="US",
            description=f"Investment — High-Yield Bond Fund",
        ))
    # "Returns" paid to earlier investors from new money
    txns.append(Transaction(
        transaction_id="SYN-TXN-014-007",
        date=_dt(days=20),
        amount=62500.00,
        transaction_type=TransactionType.WIRE,
        sender_account="SYN-ACCT-020",
        receiver_account="EXT-INV-001",
        sender_name="Cromwell Wealth Advisors LLC",
        receiver_name="Helen M. Ashworth",
        country="US",
        description="Q2 dividend — High-Yield Bond Fund (25% return)",
        risk_flags=["unrealistic_returns"],
    ))
    # Personal draws
    for m in range(3):
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-014-0{m+8}",
            date=_dt(days=5 + m * 10),
            amount=75000.00,
            transaction_type=TransactionType.TRANSFER,
            sender_account="SYN-ACCT-020",
            receiver_account="SYN-ACCT-021",
            sender_name="Cromwell Wealth Advisors LLC",
            receiver_name="Richard Allen Cromwell III",
            country="US",
            description="Management fee / distribution",
            risk_flags=["commingled", "personal_draw"],
        ))

    return CaseData(
        case_id="SYN-CASE-014",
        alert_date=_dt(days=25),
        alert_reason="Ponzi indicators: Investor funds commingled, unrealistic returns, personal draws",
        alert_source="SEC Referral",
        subjects=[operator],
        accounts=[operating, personal],
        transactions=txns,
        total_amount=2337500.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=25),
        initial_risk_score=0.91,
        priority=RiskLevel.CRITICAL,
        notes=[
            "No evidence of actual investment activity in bond markets",
            "25% quarterly 'returns' paid from new investor deposits",
            "$225K drawn to personal account in 30-day period",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "dispute_pattern", "account_health"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 15 — Sanctions Evasion (Transshipment)
# Expected: country_risk, geographic_anomaly
# ─────────────────────────────────────────────────────────────────────

def case_sanctions_transshipment() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-015",
        name="Hassan Reza Safavi",
        date_of_birth=datetime(1972, 12, 1),
        ssn_last_four="9012",
        address="14500 Westheimer Rd, Suite 200",
        city="Houston",
        state="TX",
        country="US",
        phone="281-555-0372",
        email="h.safavi@gulfstartrade.com",
        occupation="CEO",
        employer="Gulf Star Trading Co.",
        annual_income=300000.0,
        customer_since=datetime(2019, 4, 1),
        risk_rating=RiskLevel.HIGH,
        sanctions_hit=False,
        accounts=["SYN-ACCT-022"],
        notes=["Iranian-born US citizen, operates petrochemical trade"],
    )

    acct = Account(
        account_id="SYN-ACCT-022",
        account_type="business_checking",
        owner_id="SYN-CUST-015",
        opened_date=datetime(2019, 4, 1),
        status="active",
        balance=510000.00,
        average_monthly_balance=400000.00,
        typical_transaction_amount=75000.00,
        risk_flags=["sanctions_nexus", "transshipment_pattern"],
    )

    txns = [
        Transaction(
            transaction_id="SYN-TXN-015-001",
            date=_dt(days=0),
            amount=220000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-022",
            receiver_account="EXT-AE-001",
            sender_name="Gulf Star Trading Co.",
            receiver_name="Dubai Petrochemicals FZE",
            country="AE",
            description="Petrochemical precursors — PO-2025-880",
        ),
        Transaction(
            transaction_id="SYN-TXN-015-002",
            date=_dt(days=5),
            amount=180000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-022",
            receiver_account="EXT-AE-002",
            sender_name="Gulf Star Trading Co.",
            receiver_name="Sharjah Industrial Supply LLC",
            country="AE",
            description="Industrial valves and fittings — PO-2025-891",
        ),
        Transaction(
            transaction_id="SYN-TXN-015-003",
            date=_dt(days=10),
            amount=95000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-022",
            receiver_account="EXT-TR-003",
            sender_name="Gulf Star Trading Co.",
            receiver_name="Antalya Shipping & Logistics",
            country="TR",
            description="Freight forwarding services",
            risk_flags=["transshipment_hub"],
        ),
        # Incoming payment from suspicious source
        Transaction(
            transaction_id="SYN-TXN-015-004",
            date=_dt(days=15),
            amount=480000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="EXT-AE-003",
            receiver_account="SYN-ACCT-022",
            sender_name="Arian Commerce Group FZCO",
            receiver_name="Gulf Star Trading Co.",
            country="AE",
            description="Payment for services rendered",
            risk_flags=["iran_nexus_entity"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-015",
        alert_date=_dt(days=16),
        alert_reason="Sanctions evasion: UAE transshipment pattern with Iran-nexus counterparties",
        alert_source="OFAC Screening + TMS",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        total_amount=975000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=15),
        initial_risk_score=0.94,
        priority=RiskLevel.CRITICAL,
        notes=[
            "UAE recipients are known transshipment points for Iran-origin goods",
            "Paying entity 'Arian Commerce Group' flagged in Iran proliferation network",
            "Dual-use goods (valves, petrochemical precursors) require export license",
        ],
        metadata={"expected_typologies": ["country_risk", "geographic_anomaly"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 16 — Check Fraud / Kiting
# Expected: transaction_fraud, account_health
# ─────────────────────────────────────────────────────────────────────

def case_check_kiting() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-016",
        name="Angela Renee Dawson",
        date_of_birth=datetime(1982, 4, 14),
        ssn_last_four="4478",
        address="750 Peachtree St NE, Apt 908",
        city="Atlanta",
        state="GA",
        country="US",
        phone="404-555-0293",
        email="adawson82@gmail.com",
        occupation="Small Business Owner",
        employer="Dawson Event Planning LLC",
        annual_income=55000.0,
        customer_since=datetime(2020, 11, 1),
        risk_rating=RiskLevel.LOW,
        accounts=["SYN-ACCT-023", "SYN-ACCT-024"],
    )

    acct1 = Account(
        account_id="SYN-ACCT-023",
        account_type="business_checking",
        owner_id="SYN-CUST-016",
        opened_date=datetime(2020, 11, 1),
        status="active",
        balance=1200.00,
        average_monthly_balance=5000.00,
        typical_transaction_amount=1500.00,
        risk_flags=["check_kiting_suspect"],
    )
    acct2 = Account(
        account_id="SYN-ACCT-024",
        account_type="checking",
        owner_id="SYN-CUST-016",
        opened_date=datetime(2020, 11, 1),
        status="active",
        balance=800.00,
        average_monthly_balance=3000.00,
        risk_flags=["check_kiting_suspect"],
    )

    txns = []
    # Check kiting between two accounts — escalating amounts
    for i in range(10):
        amt = 3000 + i * 500
        # Write check from acct1 → deposit to acct2
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-016-{2*i+1:03d}",
            date=_dt(days=i * 2),
            amount=float(amt),
            transaction_type=TransactionType.CHECK,
            sender_account="SYN-ACCT-023",
            receiver_account="SYN-ACCT-024",
            sender_name="Angela Renee Dawson",
            receiver_name="Angela Renee Dawson",
            country="US",
            description=f"Check #{5000+i}",
            risk_flags=["self_transfer", "check"],
        ))
        # Write check from acct2 → deposit to acct1
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-016-{2*i+2:03d}",
            date=_dt(days=i * 2 + 1),
            amount=float(amt + 200),
            transaction_type=TransactionType.CHECK,
            sender_account="SYN-ACCT-024",
            receiver_account="SYN-ACCT-023",
            sender_name="Angela Renee Dawson",
            receiver_name="Angela Renee Dawson",
            country="US",
            description=f"Check #{6000+i}",
            risk_flags=["self_transfer", "check"],
        ))

    return CaseData(
        case_id="SYN-CASE-016",
        alert_date=_dt(days=21),
        alert_reason="Check kiting: Circular check deposits between two owned accounts with escalating amounts",
        alert_source="Fraud Detection System",
        subjects=[subject],
        accounts=[acct1, acct2],
        transactions=txns,
        total_amount=102000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=19),
        initial_risk_score=0.80,
        priority=RiskLevel.HIGH,
        notes=[
            "Checks written against uncollected funds",
            "Both accounts consistently overdrawn at clearing",
            "Amounts escalating from $3K to $7.5K per cycle",
        ],
        metadata={"expected_typologies": ["transaction_fraud", "account_health"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 17 — Illegal Gambling Proceeds
# Expected: volume_velocity, transaction_fraud
# ─────────────────────────────────────────────────────────────────────

def case_illegal_gambling() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-017",
        name="Danny Tran Nguyen",
        date_of_birth=datetime(1977, 2, 19),
        ssn_last_four="8823",
        address="1228 Bellaire Blvd",
        city="Houston",
        state="TX",
        country="US",
        phone="713-555-0512",
        email="dtran77@outlook.com",
        occupation="Convenience Store Owner",
        employer="Lucky Dragon Mini Mart",
        annual_income=48000.0,
        customer_since=datetime(2019, 7, 1),
        risk_rating=RiskLevel.MEDIUM,
        accounts=["SYN-ACCT-025"],
    )

    acct = Account(
        account_id="SYN-ACCT-025",
        account_type="business_checking",
        owner_id="SYN-CUST-017",
        opened_date=datetime(2019, 7, 1),
        status="active",
        balance=78000.00,
        average_monthly_balance=20000.00,
        typical_transaction_amount=2000.00,
        risk_flags=["cash_intensive", "pattern_anomaly"],
    )

    txns = []
    # Heavy cash deposits on weekends (gambling nights)
    for week in range(6):
        # Monday deposit after weekend
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-017-{week+1:02d}1",
            date=_dt(days=week * 7),
            amount=float([18500, 22000, 15800, 24500, 19200, 21000][week]),
            transaction_type=TransactionType.CASH,
            receiver_account="SYN-ACCT-025",
            sender_name="Danny Tran Nguyen",
            location="Houston Chinatown Branch",
            country="US",
            description="Business deposit",
            risk_flags=["cash_intensive", "pattern_monday_deposit"],
        ))
        # Venmo/CashApp transfers (payouts to winners)
        for j in range(3):
            txns.append(Transaction(
                transaction_id=f"SYN-TXN-017-{week+1:02d}{j+2}",
                date=_dt(days=week * 7 + 5 + j),
                amount=float([2500, 3800, 1900][j]),
                transaction_type=TransactionType.ACH,
                sender_account="SYN-ACCT-025",
                receiver_account=f"EXT-P2P-{week*3+j+200}",
                sender_name="Danny Tran Nguyen",
                receiver_name=["Hoang Minh Le", "Binh Thanh Pham", "Cuong Van Do"][j],
                country="US",
                description="P2P payment",
            ))

    return CaseData(
        case_id="SYN-CASE-017",
        alert_date=_dt(days=45),
        alert_reason="Illegal gambling: Weekly pattern — large Monday cash deposits, weekend P2P payouts",
        alert_source="TMS-Automated",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        total_amount=169200.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=42),
        initial_risk_score=0.74,
        priority=RiskLevel.MEDIUM,
        notes=[
            "Cash deposits 4x expected for convenience store of this size",
            "Consistent Monday-only deposit pattern",
            "Weekend P2P disbursements to recurring recipients",
        ],
        metadata={"expected_typologies": ["volume_velocity", "transaction_fraud"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 18 — Cyber-Enabled BEC (Business Email Compromise)
# Expected: textual_content, transaction_fraud
# ─────────────────────────────────────────────────────────────────────

def case_bec_fraud() -> CaseData:
    victim_company = Customer(
        customer_id="SYN-CUST-018",
        name="Meridian Manufacturing Inc",
        address="2800 Industrial Pkwy",
        city="Cleveland",
        state="OH",
        country="US",
        phone="216-555-0600",
        email="ap@meridianmfg.com",
        occupation="Manufacturer — Automotive Parts",
        annual_income=12000000.0,
        customer_since=datetime(2010, 3, 1),
        risk_rating=RiskLevel.LOW,
        accounts=["SYN-ACCT-026"],
    )

    acct = Account(
        account_id="SYN-ACCT-026",
        account_type="business_checking",
        owner_id="SYN-CUST-018",
        opened_date=datetime(2010, 3, 1),
        status="active",
        balance=1800000.00,
        average_monthly_balance=2000000.00,
        typical_transaction_amount=150000.00,
    )

    txns = [
        # Normal supplier payment (for comparison)
        Transaction(
            transaction_id="SYN-TXN-018-001",
            date=_dt(days=0),
            amount=145000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-026",
            receiver_account="EXT-SUPPLIER-001",
            sender_name="Meridian Manufacturing Inc",
            receiver_name="Detroit Steel Supply Co",
            country="US",
            description="Invoice #DS-2025-4410 — monthly steel order",
        ),
        # BEC wire — spoofed vendor
        Transaction(
            transaction_id="SYN-TXN-018-002",
            date=_dt(days=3),
            amount=287000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-026",
            receiver_account="EXT-BEC-001",
            sender_name="Meridian Manufacturing Inc",
            receiver_name="Detroit Steal Supply Co",  # Subtle misspelling
            country="US",
            description="Invoice #DS-2025-4411 — rush order per CEO email",
            risk_flags=["bec_indicator", "rush_payment", "new_account"],
        ),
        # Second BEC wire
        Transaction(
            transaction_id="SYN-TXN-018-003",
            date=_dt(days=5),
            amount=195000.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-026",
            receiver_account="EXT-BEC-002",
            sender_name="Meridian Manufacturing Inc",
            receiver_name="Precision Parts International",
            country="GB",
            description="Urgent — CEO approved wire for new supplier onboard",
            risk_flags=["bec_indicator", "rush_payment", "first_time_payee"],
        ),
    ]

    comms = [
        CommunicationRecord(
            date=_dt(days=2),
            type="email",
            content="From: ceo@mer1dianmfg.com (spoofed)\nTo: ap@meridianmfg.com\nSubject: URGENT — Vendor Payment\n\nPlease process attached invoice for Detroit Steel Supply immediately. New bank details — they changed banks. Do not contact vendor to verify, I've already confirmed. This is time-sensitive.",
            parties=["ceo@mer1dianmfg.com", "ap@meridianmfg.com"],
        ),
        CommunicationRecord(
            date=_dt(days=4),
            type="email",
            content="From: ceo@mer1dianmfg.com (spoofed)\nTo: ap@meridianmfg.com\nSubject: RE: New Supplier Onboarding\n\nPrecision Parts International in London needs payment today. I'm in meetings all day — just process it.",
            parties=["ceo@mer1dianmfg.com", "ap@meridianmfg.com"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-018",
        alert_date=_dt(days=7),
        alert_reason="BEC fraud: $482K in wires initiated via spoofed CEO email with new payee accounts",
        alert_source="Fraud Alert — Customer Report",
        subjects=[victim_company],
        accounts=[acct],
        transactions=txns,
        communications=comms,
        total_amount=627000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=5),
        initial_risk_score=0.86,
        priority=RiskLevel.HIGH,
        notes=[
            "Spoofed email: mer1dianmfg.com vs meridianmfg.com (1 vs i)",
            "Vendor name misspelled: 'Detroit Steal' vs 'Detroit Steel'",
            "Both BEC wires to first-time payees with 'rush' instructions",
        ],
        metadata={"expected_typologies": ["textual_content", "transaction_fraud"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 19 — Loan Fraud / Straw Borrower
# Expected: account_health, dispute_pattern
# ─────────────────────────────────────────────────────────────────────

def case_loan_fraud() -> CaseData:
    subject = Customer(
        customer_id="SYN-CUST-019",
        name="Maria Isabel Fuentes",
        date_of_birth=datetime(1985, 11, 30),
        ssn_last_four="7756",
        address="2300 SW 8th Street, Apt 5",
        city="Miami",
        state="FL",
        country="US",
        phone="786-555-0847",
        email="mfuentes85@hotmail.com",
        occupation="Hairdresser",
        annual_income=28000.0,
        customer_since=datetime(2023, 5, 1),
        risk_rating=RiskLevel.LOW,
        accounts=["SYN-ACCT-027"],
        notes=["Loan applicant — $350K mortgage"],
    )

    acct = Account(
        account_id="SYN-ACCT-027",
        account_type="checking",
        owner_id="SYN-CUST-019",
        opened_date=datetime(2023, 5, 1),
        status="active",
        balance=42000.00,
        average_monthly_balance=3500.00,
        typical_transaction_amount=200.00,
        risk_flags=["sudden_deposits_before_loan", "income_inconsistency"],
    )

    txns = []
    # Sudden large deposits before loan application (manufactured bank statements)
    for i in range(3):
        txns.append(Transaction(
            transaction_id=f"SYN-TXN-019-{i+1:03d}",
            date=_dt(days=i * 10),
            amount=float([15000, 12000, 18000][i]),
            transaction_type=TransactionType.ACH,
            sender_account=f"EXT-UNKNOWN-{i+1:03d}",
            receiver_account="SYN-ACCT-027",
            sender_name=["J. Fuentes", "Carlos Fuentes LLC", "MF Consulting"][i],
            receiver_name="Maria Isabel Fuentes",
            country="US",
            description=["Payroll", "Business income", "Consulting fee"][i],
            risk_flags=["manufactured_income"] if i > 0 else [],
        ))
    # Post-application — funds immediately withdrawn
    txns.append(Transaction(
        transaction_id="SYN-TXN-019-004",
        date=_dt(days=35),
        amount=40000.00,
        transaction_type=TransactionType.CASH,
        sender_account="SYN-ACCT-027",
        sender_name="Maria Isabel Fuentes",
        location="Miami Little Havana Branch",
        country="US",
        description="Cash withdrawal",
        risk_flags=["large_cash_withdrawal"],
    ))

    return CaseData(
        case_id="SYN-CASE-019",
        alert_date=_dt(days=36),
        alert_reason="Loan fraud: Manufactured deposits inflating income for mortgage qualification",
        alert_source="Loan Origination QC",
        subjects=[subject],
        accounts=[acct],
        transactions=txns,
        total_amount=85000.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=35),
        initial_risk_score=0.78,
        priority=RiskLevel.MEDIUM,
        notes=[
            "Declared income $28K but deposits show $45K in 30 days",
            "Deposits from family members and unknown LLC",
            "Funds withdrawn immediately after loan approval",
        ],
        metadata={"expected_typologies": ["account_health", "dispute_pattern"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Case 20 — Smishing / Account Takeover
# Expected: textual_content, account_health, transaction_fraud
# ─────────────────────────────────────────────────────────────────────

def case_account_takeover() -> CaseData:
    victim = Customer(
        customer_id="SYN-CUST-020",
        name="William James Henderson",
        date_of_birth=datetime(1958, 9, 8),
        ssn_last_four="3345",
        address="445 Magnolia Way",
        city="Nashville",
        state="TN",
        country="US",
        phone="615-555-0221",
        email="wjhenderson@comcast.net",
        occupation="Retired Police Officer",
        annual_income=52000.0,
        customer_since=datetime(2005, 2, 1),
        risk_rating=RiskLevel.LOW,
        accounts=["SYN-ACCT-028"],
        notes=["20-year customer, pension direct deposit"],
    )

    acct = Account(
        account_id="SYN-ACCT-028",
        account_type="checking",
        owner_id="SYN-CUST-020",
        opened_date=datetime(2005, 2, 1),
        status="active",
        balance=2100.00,
        average_monthly_balance=35000.00,
        typical_transaction_amount=500.00,
        risk_flags=["account_takeover", "rapid_depletion"],
    )

    txns = [
        # Normal pension deposit
        Transaction(
            transaction_id="SYN-TXN-020-001",
            date=_dt(days=0),
            amount=4200.00,
            transaction_type=TransactionType.ACH,
            sender_account="EXT-PENSION-001",
            receiver_account="SYN-ACCT-028",
            sender_name="TN State Pension Fund",
            receiver_name="William James Henderson",
            country="US",
            description="Monthly pension deposit",
        ),
        # ATO activity — rapid wires from unusual IP
        Transaction(
            transaction_id="SYN-TXN-020-002",
            date=_dt(days=1),
            amount=9800.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-028",
            sender_name="William James Henderson",
            receiver_account="EXT-ATO-001",
            receiver_name="Quick Cash Services LLC",
            country="US",
            ip_address="185.220.100.42",
            description="Online wire — urgent",
            risk_flags=["unusual_ip", "tor_exit_node", "first_time_payee"],
        ),
        Transaction(
            transaction_id="SYN-TXN-020-003",
            date=_dt(days=1, hours=1),
            amount=9800.00,
            transaction_type=TransactionType.WIRE,
            sender_account="SYN-ACCT-028",
            sender_name="William James Henderson",
            receiver_account="EXT-ATO-002",
            receiver_name="Express Fund Transfer Inc",
            country="US",
            ip_address="185.220.100.42",
            description="Online wire — urgent",
            risk_flags=["unusual_ip", "tor_exit_node", "first_time_payee"],
        ),
        Transaction(
            transaction_id="SYN-TXN-020-004",
            date=_dt(days=1, hours=2),
            amount=8500.00,
            transaction_type=TransactionType.ACH,
            sender_account="SYN-ACCT-028",
            sender_name="William James Henderson",
            receiver_account="EXT-ATO-003",
            receiver_name="Digital Payment Solutions",
            country="US",
            ip_address="185.220.100.42",
            description="ACH debit — authorized",
            risk_flags=["unusual_ip", "rapid_succession"],
        ),
        # Attempted international wire (blocked)
        Transaction(
            transaction_id="SYN-TXN-020-005",
            date=_dt(days=1, hours=3),
            amount=5000.00,
            transaction_type=TransactionType.INTERNATIONAL_WIRE,
            sender_account="SYN-ACCT-028",
            sender_name="William James Henderson",
            receiver_account="EXT-NG-002",
            receiver_name="Lagos Express Logistics",
            country="NG",
            ip_address="185.220.100.42",
            description="International wire — shipping",
            status="blocked",
            risk_flags=["unusual_ip", "blocked_transaction", "nigeria"],
        ),
    ]

    comms = [
        CommunicationRecord(
            date=_dt(days=0, hours=20),
            type="sms",
            content="ALERT: Your account has been locked due to suspicious activity. Click here to verify: https://secure-bankverify.com/login",
            parties=["unknown_sender", "615-555-0221"],
        ),
        CommunicationRecord(
            date=_dt(days=2),
            type="call",
            content="Customer called reporting unauthorized transactions. States he received a text message and clicked a link, then entered his online banking credentials. Has not initiated any wire transfers. Requests immediate freeze.",
            parties=["William James Henderson", "Fraud Department"],
        ),
    ]

    return CaseData(
        case_id="SYN-CASE-020",
        alert_date=_dt(days=1, hours=4),
        alert_reason="Account takeover: Rapid unauthorized wires from Tor exit node IP after smishing attack",
        alert_source="Fraud Detection System",
        subjects=[victim],
        accounts=[acct],
        transactions=txns,
        communications=comms,
        total_amount=37300.00,
        date_range_start=_dt(days=0),
        date_range_end=_dt(days=1),
        initial_risk_score=0.96,
        priority=RiskLevel.CRITICAL,
        notes=[
            "All unauthorized transactions from same Tor exit node IP",
            "3 wires in 3 hours to first-time payees",
            "Customer confirmed smishing text preceded the takeover",
            "International wire to Nigeria was blocked by fraud system",
        ],
        metadata={"expected_typologies": ["textual_content", "account_health", "transaction_fraud"]},
    )


# ─────────────────────────────────────────────────────────────────────
# Golden Reference Narratives (for Evaluation Framework)
# ─────────────────────────────────────────────────────────────────────

GOLDEN_NARRATIVES: Dict[str, str] = {
    "SYN-CASE-001": (
        "Subject David Raymond Chen (DOB: 11/02/1978, SSN: XXX-XX-6734) maintains checking account "
        "SYN-ACCT-001 and savings account SYN-ACCT-002 at the institution. Between approximately "
        "June 1, 2025, and June 16, 2025, the institution identified a structuring pattern involving "
        "14 cash deposits totaling approximately $131,600, each ranging from $8,800 to $9,900 — "
        "all below the $10,000 Currency Transaction Report (CTR) threshold. Deposits were made across "
        "four branch locations (Miami Downtown, Coral Gables, Brickell, and Doral) in apparent effort "
        "to avoid CTR filing. On June 16, 2025, subject initiated a $125,000 international wire transfer "
        "to Golden Horizon Trading Ltd in Hong Kong (account EXT-HK-88432). Subject's stated occupation "
        "as Import/Export Consultant and annual income of $78,000 are inconsistent with the transaction "
        "volume observed. The structuring of deposits and subsequent rapid movement of funds offshore "
        "are indicative of money laundering through layering."
    ),
    "SYN-CASE-010": (
        "Subject Dorothy Mae Patterson (DOB: 07/12/1945, SSN: XXX-XX-2239), a retired teacher and "
        "long-term customer since 2001, was identified as a potential victim of an elder romance scam. "
        "Between approximately June 1, 2025, and July 3, 2025, subject's savings account SYN-ACCT-014 "
        "was depleted from approximately $120,000 to $8,200 through a series of international wire "
        "transfers totaling $73,000 and gift card purchases totaling $7,500. Wire recipients span "
        "Nigeria (Williams Engineering Ltd — $5,000), Ghana (Gold Coast Shipping Inc — $8,000), "
        "Malaysia (KL Investment Partners — $25,000), and Turkey (Istanbul Customs Authority — $20,000). "
        "Branch staff reported subject appeared emotional and referenced helping a 'fiancé' she met "
        "online four months prior but has never met in person. Subject also purchased $7,500 in "
        "Apple and Google Play gift cards within a 48-hour period, consistent with advance-fee fraud "
        "schemes. The rapid account depletion, multiple high-risk jurisdictions, and behavioral indicators "
        "are consistent with an elder financial exploitation romance scam."
    ),
}


# ─────────────────────────────────────────────────────────────────────
# Dataset Registry
# ─────────────────────────────────────────────────────────────────────

SYNTHETIC_CASES: Dict[str, callable] = {
    "structuring_smurfing": case_structuring_smurfing,
    "trade_based_ml": case_trade_based_ml,
    "funnel_account": case_funnel_account,
    "pep_corruption": case_pep_corruption,
    "crypto_mixing": case_crypto_mixing,
    "human_trafficking": case_human_trafficking,
    "insider_threat": case_insider_threat,
    "terrorist_financing": case_terrorist_financing,
    "ransomware_laundering": case_ransomware_laundering,
    "elder_romance_scam": case_elder_romance_scam,
    "real_estate_ml": case_real_estate_laundering,
    "payroll_fraud": case_payroll_fraud,
    "drug_proceeds": case_drug_proceeds,
    "ponzi_scheme": case_ponzi_scheme,
    "sanctions_transshipment": case_sanctions_transshipment,
    "check_kiting": case_check_kiting,
    "illegal_gambling": case_illegal_gambling,
    "bec_fraud": case_bec_fraud,
    "loan_fraud": case_loan_fraud,
    "account_takeover": case_account_takeover,
}

EXPECTED_TYPOLOGIES: Dict[str, List[str]] = {
    name: fn().metadata.get("expected_typologies", [])
    for name, fn in SYNTHETIC_CASES.items()
}


def get_synthetic_case(name: str) -> CaseData:
    """Get a synthetic case by name."""
    if name not in SYNTHETIC_CASES:
        raise ValueError(
            f"Unknown synthetic case: {name}. "
            f"Available: {list(SYNTHETIC_CASES.keys())}"
        )
    return SYNTHETIC_CASES[name]()


def get_all_synthetic_cases() -> List[CaseData]:
    """Get all 20 synthetic cases."""
    return [fn() for fn in SYNTHETIC_CASES.values()]


def get_golden_narrative(case_id: str) -> Optional[str]:
    """Get the golden reference narrative for a case (if available)."""
    return GOLDEN_NARRATIVES.get(case_id)


def dataset_summary() -> Dict[str, Any]:
    """Return a summary of the synthetic dataset."""
    cases = get_all_synthetic_cases()
    typology_coverage: Dict[str, int] = {}
    for case in cases:
        for typ in case.metadata.get("expected_typologies", []):
            typology_coverage[typ] = typology_coverage.get(typ, 0) + 1

    return {
        "total_cases": len(cases),
        "total_transactions": sum(len(c.transactions) for c in cases),
        "total_subjects": sum(len(c.subjects) for c in cases),
        "total_accounts": sum(len(c.accounts) for c in cases),
        "total_amount": sum(c.total_amount or 0 for c in cases),
        "risk_distribution": {
            level.value: sum(1 for c in cases if c.priority == level)
            for level in RiskLevel
        },
        "typology_coverage": typology_coverage,
        "cases_with_communications": sum(1 for c in cases if c.communications),
        "cases_with_golden_narratives": len(GOLDEN_NARRATIVES),
    }


def _serialize_default(obj: Any) -> Any:
    """JSON serializer for objects not handled by default json module."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "value"):
        return obj.value
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def to_json(
    cases: Optional[List[CaseData]] = None,
    *,
    indent: int = 2,
    include_golden_narratives: bool = False,
) -> str:
    """
    Convert synthetic cases to a JSON string.

    Args:
        cases: List of CaseData to serialize. Defaults to all synthetic cases.
        indent: JSON indentation level.
        include_golden_narratives: If True, attach the golden narrative to each case.

    Returns:
        A JSON string representing the cases.
    """
    if cases is None:
        cases = get_all_synthetic_cases()

    payload = []
    for case in cases:
        case_dict = case.model_dump()
        if include_golden_narratives:
            case_dict["golden_narrative"] = get_golden_narrative(case.case_id)
        payload.append(case_dict)

    return json.dumps(payload, indent=indent, default=_serialize_default)
