"""
Seed Data Script
Populates the database with realistic sample data for demonstration.
Includes customers, accounts, transactions, alerts, and sample cases.
"""
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from database.connection import get_db_session, init_db
from database.models import (
    User, UserRole, Customer, CustomerKYC, Account, Transaction,
    TransactionAlert, SARCase, SARCaseAlert, AlertSeverity, AlertStatus,
    CaseStatus, SystemAlert
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_database():
    """Insert all sample data."""
    init_db()

    with get_db_session() as db:
        # Check if already seeded
        if db.query(User).first():
            print("Database already seeded. Skipping.")
            return

        # ============ USERS ============
        users = [
            User(
                id="usr-001", username="admin",
                email="admin@barkley.com",
                hashed_password=pwd_context.hash("admin123"),
                full_name="System Administrator",
                role=UserRole.ADMIN,
                department="IT",
                allowed_domains=["customer", "transaction", "case", "audit"]
            ),
            User(
                id="usr-002", username="analyst1",
                email="ravi.kumar@barkley.com",
                hashed_password=pwd_context.hash("analyst123"),
                full_name="Ravi Kumar",
                role=UserRole.ANALYST,
                department="Compliance",
                allowed_domains=["case", "transaction"]
            ),
            User(
                id="usr-003", username="senior_analyst",
                email="priya.sharma@barkley.com",
                hashed_password=pwd_context.hash("senior123"),
                full_name="Priya Sharma",
                role=UserRole.SENIOR_ANALYST,
                department="Compliance",
                allowed_domains=["customer", "transaction", "case"]
            ),
            User(
                id="usr-004", username="compliance_officer",
                email="amit.patel@barkley.com",
                hashed_password=pwd_context.hash("officer123"),
                full_name="Amit Patel",
                role=UserRole.COMPLIANCE_OFFICER,
                department="Compliance",
                allowed_domains=["customer", "transaction", "case", "audit"]
            ),
            User(
                id="usr-005", username="auditor",
                email="neha.gupta@barkley.com",
                hashed_password=pwd_context.hash("auditor123"),
                full_name="Neha Gupta",
                role=UserRole.AUDITOR,
                department="Internal Audit",
                allowed_domains=["audit", "case"]
            ),
        ]
        db.add_all(users)
        db.flush()

        # ============ CUSTOMERS ============
        customers = [
            Customer(
                id="cust-001", customer_id="CUST-2024-0001",
                first_name="Rajesh", last_name="Mehta",
                date_of_birth="1978-03-15", nationality="Indian",
                occupation="Import/Export Business Owner",
                risk_rating="high", is_pep=False,
                customer_since=datetime(2019, 6, 1, tzinfo=timezone.utc)
            ),
            Customer(
                id="cust-002", customer_id="CUST-2024-0002",
                first_name="Sunita", last_name="Agarwal",
                date_of_birth="1985-07-22", nationality="Indian",
                occupation="Real Estate Developer",
                risk_rating="high", is_pep=False,
                customer_since=datetime(2020, 1, 15, tzinfo=timezone.utc)
            ),
            Customer(
                id="cust-003", customer_id="CUST-2024-0003",
                first_name="Mohammed", last_name="Khan",
                date_of_birth="1990-11-08", nationality="Indian",
                occupation="Software Consultant",
                risk_rating="medium", is_pep=False,
                customer_since=datetime(2021, 3, 10, tzinfo=timezone.utc)
            ),
            Customer(
                id="cust-004", customer_id="CUST-2024-0004",
                first_name="Deepak", last_name="Joshi",
                date_of_birth="1975-01-30", nationality="Indian",
                occupation="Retired Government Official",
                risk_rating="high", is_pep=True,
                customer_since=datetime(2018, 9, 5, tzinfo=timezone.utc)
            ),
        ]
        db.add_all(customers)
        db.flush()

        # ============ KYC ============
        kyc_records = [
            CustomerKYC(
                customer_id="cust-001",
                id_type="PAN Card", id_number="ABCPM1234F",
                id_expiry=None,
                address="42 MG Road, Andheri West, Mumbai 400053",
                phone="+91-9876543210",
                email="rajesh.mehta@email.com",
                source_of_funds="Business Income - Import/Export",
                expected_activity="Monthly turnover ₹10-15 lakhs, international wire transfers",
                kyc_status="verified",
                last_review_date=datetime(2024, 6, 15, tzinfo=timezone.utc),
                adverse_media_hits=2,
                sanctions_match=False,
                notes="Two adverse media hits related to associate company under ED investigation"
            ),
            CustomerKYC(
                customer_id="cust-002",
                id_type="Aadhaar", id_number="9876-5432-1098",
                address="Plot 15, Banjara Hills, Hyderabad 500034",
                phone="+91-9123456780",
                email="sunita.a@realestate.com",
                source_of_funds="Real Estate Development Income",
                expected_activity="High-value property transactions, ₹50L-2Cr range",
                kyc_status="verified",
                last_review_date=datetime(2024, 3, 20, tzinfo=timezone.utc),
                adverse_media_hits=0,
                sanctions_match=False
            ),
            CustomerKYC(
                customer_id="cust-003",
                id_type="Passport", id_number="L1234567",
                id_expiry="2029-08-15",
                address="Flat 302, Whitefield, Bangalore 560066",
                phone="+91-9988776655",
                email="m.khan@techconsult.com",
                source_of_funds="Freelance Software Consulting",
                expected_activity="Monthly income ₹3-5 lakhs, occasional international receipts",
                kyc_status="verified",
                last_review_date=datetime(2024, 9, 1, tzinfo=timezone.utc),
                adverse_media_hits=0,
                sanctions_match=False
            ),
            CustomerKYC(
                customer_id="cust-004",
                id_type="PAN Card", id_number="DEFPJ5678K",
                address="Government Colony, Sector 15, Chandigarh 160015",
                phone="+91-9812345670",
                email="deepak.joshi@email.com",
                source_of_funds="Pension, Investments",
                expected_activity="Pension credits, FD transactions, ₹2-3 lakhs/month",
                kyc_status="verified",
                last_review_date=datetime(2024, 7, 10, tzinfo=timezone.utc),
                adverse_media_hits=1,
                sanctions_match=False,
                notes="PEP - Former Joint Secretary, Ministry of Commerce. Adverse media: named in RTI queries."
            ),
        ]
        db.add_all(kyc_records)
        db.flush()

        # ============ ACCOUNTS ============
        accounts = [
            Account(id="acc-001", account_number="ACC-1001-SAV",
                    customer_id="cust-001", account_type="savings",
                    currency="INR", balance=2345000.00, branch="Mumbai-Andheri"),
            Account(id="acc-002", account_number="ACC-1001-CUR",
                    customer_id="cust-001", account_type="current",
                    currency="INR", balance=8750000.00, branch="Mumbai-Andheri"),
            Account(id="acc-003", account_number="ACC-2001-SAV",
                    customer_id="cust-002", account_type="savings",
                    currency="INR", balance=15600000.00, branch="Hyderabad-BanjaraHills"),
            Account(id="acc-004", account_number="ACC-2001-CUR",
                    customer_id="cust-002", account_type="current",
                    currency="INR", balance=45000000.00, branch="Hyderabad-BanjaraHills"),
            Account(id="acc-005", account_number="ACC-3001-SAV",
                    customer_id="cust-003", account_type="savings",
                    currency="INR", balance=890000.00, branch="Bangalore-Whitefield"),
            Account(id="acc-006", account_number="ACC-4001-SAV",
                    customer_id="cust-004", account_type="savings",
                    currency="INR", balance=5600000.00, branch="Chandigarh-Sec15"),
            Account(id="acc-007", account_number="ACC-4001-FD",
                    customer_id="cust-004", account_type="fixed_deposit",
                    currency="INR", balance=20000000.00, branch="Chandigarh-Sec15"),
        ]
        db.add_all(accounts)
        db.flush()

        # ============ TRANSACTIONS (for Case 1 - Rajesh Mehta) ============
        base_date = datetime(2025, 12, 1, tzinfo=timezone.utc)
        transactions = []

        # Scenario: 47 inward remittances totaling ₹50 lakhs in one week
        for i in range(47):
            txn = Transaction(
                id=f"txn-{100+i:03d}",
                transaction_ref=f"TXN-2025-{100+i:04d}",
                receiver_account_id="acc-002",
                amount=round(5000000 / 47 + (i % 5) * 1000, 2),  # ~₹1.06L each, varied
                currency="INR",
                transaction_type="neft",
                transaction_date=base_date + timedelta(hours=i * 3.5),
                description=f"Payment for services - Inv#{2000+i}",
                counterparty_name=f"Entity-{i+1} Traders",
                counterparty_account=f"CPTY-{9000+i}",
                counterparty_bank="Various Banks",
                counterparty_country="India",
                is_international=False,
                risk_score=0.7 + (i % 3) * 0.1
            )
            transactions.append(txn)

        # The outward international wire transfer
        txn_outward = Transaction(
            id="txn-200",
            transaction_ref="TXN-2025-0200",
            sender_account_id="acc-002",
            amount=4800000.00,
            currency="INR",
            transaction_type="wire_international",
            transaction_date=base_date + timedelta(days=8),
            description="Trade payment - Dubai Import Co.",
            counterparty_name="Gulf Trading FZE",
            counterparty_account="AE070331234567890123456",
            counterparty_bank="Emirates NBD",
            counterparty_country="UAE",
            is_international=True,
            risk_score=0.95
        )
        transactions.append(txn_outward)

        # Scenario 2: Sunita Agarwal - Structuring cash deposits
        for i in range(12):
            txn = Transaction(
                id=f"txn-{300+i:03d}",
                transaction_ref=f"TXN-2025-{300+i:04d}",
                receiver_account_id="acc-003",
                amount=490000.00 + (i % 3) * 5000,  # Just under ₹5L reporting threshold
                currency="INR",
                transaction_type="cash_deposit",
                transaction_date=base_date + timedelta(days=i * 2),
                description="Cash deposit",
                risk_score=0.85
            )
            transactions.append(txn)

        # Scenario 3: Mohammed Khan - Unusual crypto-related activity
        crypto_txns = [
            Transaction(
                id="txn-400",
                transaction_ref="TXN-2025-0400",
                receiver_account_id="acc-005",
                amount=2500000.00,
                currency="INR",
                transaction_type="neft",
                transaction_date=base_date + timedelta(days=2),
                description="Investment return",
                counterparty_name="CryptoVault Exchange LLP",
                counterparty_account="CRYPT-8899",
                counterparty_bank="Payment Gateway Bank",
                counterparty_country="India",
                risk_score=0.88
            ),
            Transaction(
                id="txn-401",
                transaction_ref="TXN-2025-0401",
                sender_account_id="acc-005",
                amount=2400000.00,
                currency="INR",
                transaction_type="wire_international",
                transaction_date=base_date + timedelta(days=3),
                description="Software licensing payment",
                counterparty_name="TechShell Corp",
                counterparty_account="SG1234567890",
                counterparty_bank="DBS Bank",
                counterparty_country="Singapore",
                is_international=True,
                risk_score=0.91
            ),
        ]
        transactions.extend(crypto_txns)

        # Scenario 4: Deepak Joshi (PEP) - Unusual wealth accumulation
        for i in range(6):
            txn = Transaction(
                id=f"txn-{500+i:03d}",
                transaction_ref=f"TXN-2025-{500+i:04d}",
                receiver_account_id="acc-006",
                amount=1500000.00 + i * 200000,
                currency="INR",
                transaction_type="neft",
                transaction_date=base_date + timedelta(days=i * 5),
                description=f"Consultancy fee payment - Project P{i+1}",
                counterparty_name=f"Infrastructure Corp-{i+1}",
                counterparty_account=f"INFRA-{7000+i}",
                counterparty_bank="Various",
                counterparty_country="India",
                risk_score=0.82
            )
            transactions.append(txn)

        db.add_all(transactions)
        db.flush()

        # ============ TRANSACTION ALERTS ============
        alerts = [
            # Case 1 alerts
            TransactionAlert(
                id="alert-001", alert_id="ALT-2025-001",
                customer_id="cust-001",
                alert_type="rapid_fund_aggregation",
                rule_name="Multiple inward remittances from disparate sources",
                rule_id="RULE-RF-001",
                severity=AlertSeverity.HIGH,
                status=AlertStatus.INVESTIGATING,
                description="47 inward transfers from unique accounts totaling ₹50L within 7 days",
                details={
                    "total_amount": 5000000,
                    "unique_senders": 47,
                    "period_days": 7,
                    "threshold_exceeded": "rapid_accumulation"
                }
            ),
            TransactionAlert(
                id="alert-002", alert_id="ALT-2025-002",
                transaction_id="txn-200",
                customer_id="cust-001",
                alert_type="immediate_offshore_transfer",
                rule_name="Rapid movement to high-risk jurisdiction",
                rule_id="RULE-HRJ-001",
                severity=AlertSeverity.CRITICAL,
                status=AlertStatus.INVESTIGATING,
                description="₹48L transferred to UAE immediately after accumulation from 47 sources",
                details={
                    "destination_country": "UAE",
                    "amount": 4800000,
                    "days_after_accumulation": 1,
                    "risk_jurisdiction": True
                }
            ),
            # Case 2 alerts
            TransactionAlert(
                id="alert-003", alert_id="ALT-2025-003",
                customer_id="cust-002",
                alert_type="structuring",
                rule_name="Cash deposits structured below reporting threshold",
                rule_id="RULE-STR-001",
                severity=AlertSeverity.HIGH,
                status=AlertStatus.NEW,
                description="12 cash deposits just below ₹5L threshold over 24 days",
                details={
                    "total_amount": 5940000,
                    "deposit_count": 12,
                    "avg_amount": 495000,
                    "reporting_threshold": 500000,
                    "period_days": 24
                }
            ),
            # Case 3 alerts
            TransactionAlert(
                id="alert-004", alert_id="ALT-2025-004",
                customer_id="cust-003",
                alert_type="layering",
                rule_name="Rapid pass-through with crypto nexus",
                rule_id="RULE-LAY-001",
                severity=AlertSeverity.HIGH,
                status=AlertStatus.NEW,
                description="₹25L received from crypto exchange, ₹24L wired internationally within 24 hours",
                details={
                    "inbound_amount": 2500000,
                    "outbound_amount": 2400000,
                    "retention_percent": 4,
                    "crypto_nexus": True,
                    "destination": "Singapore"
                }
            ),
            # Case 4 alerts
            TransactionAlert(
                id="alert-005", alert_id="ALT-2025-005",
                customer_id="cust-004",
                alert_type="pep_unusual_wealth",
                rule_name="PEP receiving funds inconsistent with known income",
                rule_id="RULE-PEP-001",
                severity=AlertSeverity.CRITICAL,
                status=AlertStatus.NEW,
                description="Retired PEP received ₹1.2Cr in 'consultancy fees' from infrastructure companies",
                details={
                    "total_amount": 12000000,
                    "declared_income": "Pension ~₹80K/month",
                    "source_type": "Infrastructure companies",
                    "pep_status": True,
                    "income_mismatch_ratio": 15
                }
            ),
        ]
        db.add_all(alerts)
        db.flush()

        # ============ SAR CASES ============
        cases = [
            SARCase(
                id="case-001",
                case_number="SAR-2025-0001",
                title="Suspected Layering - Rajesh Mehta: 47-source fund aggregation with immediate offshore transfer",
                status=CaseStatus.NEW,
                priority=AlertSeverity.CRITICAL,
                customer_id="cust-001",
                assigned_analyst_id="usr-002",
                summary="Customer received ₹50L from 47 different accounts in 7 days, then transferred ₹48L to UAE.",
                filing_deadline=datetime(2026, 3, 1, tzinfo=timezone.utc),
                hosting_environment="on-premises",
                case_data_snapshot={
                    "customer_name": "Rajesh Mehta",
                    "customer_id": "CUST-2024-0001",
                    "risk_rating": "high",
                    "occupation": "Import/Export Business Owner",
                    "alert_count": 2,
                    "total_suspicious_amount": 5000000,
                    "key_patterns": [
                        "47 unique inward sources in 7 days",
                        "Immediate offshore transfer post-aggregation",
                        "UAE destination (higher-risk jurisdiction)",
                        "Invoices appear generic/templated"
                    ]
                }
            ),
            SARCase(
                id="case-002",
                case_number="SAR-2025-0002",
                title="Suspected Structuring - Sunita Agarwal: Cash deposits below reporting threshold",
                status=CaseStatus.NEW,
                priority=AlertSeverity.HIGH,
                customer_id="cust-002",
                assigned_analyst_id="usr-003",
                summary="12 cash deposits just below ₹5L over 24 days totaling ₹59.4L.",
                filing_deadline=datetime(2026, 3, 15, tzinfo=timezone.utc),
                hosting_environment="aws"
            ),
            SARCase(
                id="case-003",
                case_number="SAR-2025-0003",
                title="Suspected Layering - Mohammed Khan: Crypto-linked rapid pass-through",
                status=CaseStatus.NEW,
                priority=AlertSeverity.HIGH,
                customer_id="cust-003",
                assigned_analyst_id="usr-002",
                summary="₹25L from crypto exchange immediately wired to Singapore entity.",
                filing_deadline=datetime(2026, 3, 10, tzinfo=timezone.utc),
                hosting_environment="multi-cloud"
            ),
            SARCase(
                id="case-004",
                case_number="SAR-2025-0004",
                title="PEP Unusual Wealth - Deepak Joshi: Consultancy fees inconsistent with income",
                status=CaseStatus.NEW,
                priority=AlertSeverity.CRITICAL,
                customer_id="cust-004",
                assigned_analyst_id="usr-003",
                summary="Retired PEP received ₹1.2Cr from infrastructure companies as 'consultancy fees'.",
                filing_deadline=datetime(2026, 2, 28, tzinfo=timezone.utc),
                hosting_environment="on-premises"
            ),
        ]
        db.add_all(cases)
        db.flush()

        # ============ CASE-ALERT LINKS ============
        case_alert_links = [
            SARCaseAlert(case_id="case-001", alert_id="alert-001"),
            SARCaseAlert(case_id="case-001", alert_id="alert-002"),
            SARCaseAlert(case_id="case-002", alert_id="alert-003"),
            SARCaseAlert(case_id="case-003", alert_id="alert-004"),
            SARCaseAlert(case_id="case-004", alert_id="alert-005"),
        ]
        db.add_all(case_alert_links)
        db.flush()

        # ============ SYSTEM ALERTS ============
        system_alerts = [
            SystemAlert(
                alert_type="deadline_approaching",
                severity=AlertSeverity.HIGH,
                title="SAR Filing Deadline - SAR-2025-0004",
                message="Case SAR-2025-0004 (PEP Deepak Joshi) filing deadline is Feb 28, 2026. 19 days remaining.",
                related_case_id="case-004",
                target_role=UserRole.COMPLIANCE_OFFICER
            ),
            SystemAlert(
                alert_type="high_risk_case",
                severity=AlertSeverity.CRITICAL,
                title="Critical Case Requires Immediate Attention",
                message="SAR-2025-0001 involves ₹50L aggregation from 47 sources with offshore transfer. Priority: CRITICAL.",
                related_case_id="case-001",
                target_role=UserRole.SENIOR_ANALYST
            ),
            SystemAlert(
                alert_type="new_alerts_batch",
                severity=AlertSeverity.MEDIUM,
                title="3 New Transaction Alerts Pending Review",
                message="New alerts ALT-2025-003, ALT-2025-004, ALT-2025-005 require triage.",
                target_role=UserRole.ANALYST
            ),
        ]
        db.add_all(system_alerts)

        db.commit()
        print("✅ Database seeded successfully with sample data.")
        print(f"   - {len(users)} users")
        print(f"   - {len(customers)} customers with KYC")
        print(f"   - {len(accounts)} accounts")
        print(f"   - {len(transactions)} transactions")
        print(f"   - {len(alerts)} transaction alerts")
        print(f"   - {len(cases)} SAR cases")
        print(f"   - {len(system_alerts)} system alerts")


if __name__ == "__main__":
    seed_database()
