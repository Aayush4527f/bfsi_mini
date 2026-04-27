"""
Dynamic Memory Management for Axiom.
Implements three memory layers:
1. Regulatory Memory - AML standards and guidelines
2. Historical Narrative Memory - Past SAR examples
3. Typology-Specific Memory - Crime pattern knowledge
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class MemoryEntry:
    """A single memory entry."""
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    relevance_score: float = 1.0


class RegulatoryMemory:
    """
    Stores regulatory guidelines and AML standards.
    Pre-loaded with FinCEN SAR requirements.
    """
    
    def __init__(self):
        self.entries: List[MemoryEntry] = []
        self._load_default_regulations()
    
    def _load_default_regulations(self) -> None:
        """Load default FinCEN SAR requirements."""
        regulations = [
            {
                "content": """SAR Narrative Requirements (FinCEN):
1. WHO: Identify all subjects involved in the suspicious activity
2. WHAT: Describe the suspicious activity in detail
3. WHEN: Provide specific dates and timeframes
4. WHERE: Include geographic locations and account details
5. WHY: Explain why the activity is suspicious
6. HOW: Describe the method or mechanism used""",
                "metadata": {"source": "FinCEN", "type": "narrative_structure"},
            },
            {
                "content": """SAR Filing Requirements:
- Must be filed within 30 calendar days of detection
- Extended to 60 days if subject is unidentified
- Immediate filing required for terrorist financing
- Electronic filing mandatory since July 1, 2012""",
                "metadata": {"source": "FinCEN", "type": "filing_requirements"},
            },
            {
                "content": """SAR Content Requirements:
1. Subject Details: Name, address, DOB, SSN, accounts
2. Suspicious Activity Description: Date range, classification code
3. Institution Information: Reporting FI details
4. Filer Contact Details: Compliance officer info
5. Narrative Explanation: Comprehensive account
6. Supporting Documentation: Transaction logs retained 5+ years""",
                "metadata": {"source": "FinCEN", "type": "content_requirements"},
            },
            {
                "content": """Key Compliance Guidelines:
- Do NOT tip off the subject about the SAR filing
- Maintain confidentiality of the SAR and investigation
- Document all investigative steps and rationale
- Ensure narrative is clear, factual, and legally compliant
- Avoid speculation; stick to observable facts""",
                "metadata": {"source": "AML Best Practices", "type": "compliance_guidelines"},
            },
        ]
        
        for reg in regulations:
            self.add(reg["content"], reg["metadata"])
    
    def add(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a regulatory entry."""
        self.entries.append(MemoryEntry(
            content=content,
            metadata=metadata or {},
        ))
    
    def get_all(self) -> List[str]:
        """Get all regulatory content."""
        return [entry.content for entry in self.entries]
    
    def search(self, query: str) -> List[MemoryEntry]:
        """Simple keyword search in regulations."""
        query_lower = query.lower()
        return [
            entry for entry in self.entries
            if query_lower in entry.content.lower()
        ]
    
    def get_by_type(self, reg_type: str) -> List[MemoryEntry]:
        """Get regulations by type."""
        return [
            entry for entry in self.entries
            if entry.metadata.get("type") == reg_type
        ]


class HistoricalNarrativeMemory:
    """
    Stores past SAR narratives for reference.
    Used to maintain consistency in narrative generation.
    """
    
    def __init__(self):
        self.narratives: List[MemoryEntry] = []
        self._load_sample_narratives()
    
    def _load_sample_narratives(self) -> None:
        """Load sample SAR narrative templates."""
        samples = [
            # ─────────────────────────────────────────────────────────────────
            # 1. TRANSACTION FRAUD (5 Templates)
            # ─────────────────────────────────────────────────────────────────
            {
                "content": """SAMPLE SAR NARRATIVE - Transaction Fraud (Template 1 - General):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date], SSN [XXX-XX-XXXX], is the account holder of [Account Number] at [Institution].

SUSPICIOUS ACTIVITY SUMMARY:
Between [Start Date] and [End Date], [Subject Name] conducted [X] transactions totaling approximately $[Amount]. These transactions exhibited the following suspicious patterns:

AUDIT TRAIL:
1. [Specific transaction details with dates, amounts, and parties]
2. [Additional transaction details]

RED FLAGS IDENTIFIED:
- [Red flag 1]
- [Red flag 2]

CONCLUSION:
Based on the above analysis, the activity appears consistent with transaction fraud. The institution is filing this SAR for suspicious activity regarding [reason].""",
                "metadata": {"typology": "transaction_fraud", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Transaction Fraud (Template 2 - High Velocity):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date], SSN [XXX-XX-XXXX], address [Address].

SUSPICIOUS ACTIVITY SUMMARY:
The customer's account [Account Number] exhibited a high velocity of transactions inconsistent with historical activity. From [Start Date] to [End Date], [X] transactions occurred totaling $[Amount].

AUDIT TRAIL:
- On [Date], [X] transfers were initiated to [Recipient] totaling $[Amount].
- On [Date], multiple small dollar transactions were observed at [Merchant/Location].
- The frequency of these transactions is [X]% higher than the customer's average.

RED FLAGS:
- Sudden spike in transaction volume.
- Multiple transactions to same recipient in short timeframe.

CONCLUSION:
Suspected transaction fraud due to unexplained high-velocity activity.""",
                "metadata": {"typology": "transaction_fraud", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Transaction Fraud (Template 3 - Structuring/Smurfing):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date], SSN [XXX-XX-XXXX].

SUSPICIOUS ACTIVITY SUMMARY:
And identification of potential structuring. [Subject Name] made [X] cash deposits totaling $[Amount] between [Start Date] and [End Date].

AUDIT TRAIL:
- Deposit of $[Amount] on [Date] at [Branch].
- Deposit of $[Amount] on [Date] at [Branch].
- All deposits were below the $10,000 CTR reporting threshold but aggregated to over $[Total].

RED FLAGS:
- Cash deposits consistently just below reporting thresholds.
- Activity inconsistent with customer's stated occupation [Occupation].

CONCLUSION:
Activity appears to be structuring to avoid CTR reporting requirements.""",
                "metadata": {"typology": "transaction_fraud", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Transaction Fraud (Template 4 - Bust-Out Scheme):

SUBJECT IDENTIFICATION:
[Subject Name], account [Account Number].

SUSPICIOUS ACTIVITY SUMMARY:
Potential credit card bust-out or synthetic identity fraud.

AUDIT TRAIL:
- Account opened on [Date].
- Immediate maxing out of credit line via cash advances and luxury purchases.
- Payments made via [Bank] on [Date] returned for insufficient funds (NSF).

RED FLAGS:
- Rapid utilization of full credit line.
- Payments returned NSF after credit limit restored.

CONCLUSION:
Suspected bust-out scheme involving credit utilization with no intent to repay.""",
                "metadata": {"typology": "transaction_fraud", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Transaction Fraud (Template 5 - Merchant Abuse):

SUBJECT IDENTIFICATION:
[Subject Name], merchant account [Account Number].

SUSPICIOUS ACTIVITY SUMMARY:
Excessive chargebacks and refund activity indicating potential merchant fraud.

AUDIT TRAIL:
- [X] chargebacks received in [Month], exceeding threshold by [X]%.
- High volume of refunds issued to same card numbers [Card Info].

RED FLAGS:
- High chargeback ratio.
- Refunds to cards without corresponding sales.

CONCLUSION:
Activity is consistent with merchant collision or refund fraud.""",
                "metadata": {"typology": "transaction_fraud", "type": "template"},
            },

            # ─────────────────────────────────────────────────────────────────
            # 2. ELDER EXPLOITATION (5 Templates)
            # ─────────────────────────────────────────────────────────────────
            {
                "content": """SAMPLE SAR NARRATIVE - Elder Exploitation (Template 1 - Relative/Caregiver):

SUBJECT IDENTIFICATION:
Victim: [Victim Name], Age [X].
Suspect: [Suspect Name], Relationship: [Relationship].

SUSPICIOUS ACTIVITY SUMMARY:
Possible financial exploitation of an elderly person by a relative/caregiver.

AUDIT TRAIL:
- [Suspect Name] was added as a signer on [Date].
- Since then, large withdrawals totaling $[Amount] have occurred.
- Checks written to "Cash" signed by [Suspect Name].

RED FLAGS:
- Unexplained large withdrawals after addition of new signer.
- Victim appears unaware of transactions.

CONCLUSION:
Suspected elder financial exploitation by family member/caregiver.""",
                "metadata": {"typology": "elder_exploitation", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Elder Exploitation (Template 2 - Romance/Scam Lottery):

SUBJECT IDENTIFICATION:
Victim: [Victim Name], Age [X].

SUSPICIOUS ACTIVITY SUMMARY:
Elderly customer appears to be a victim of a lottery or romance scam.

AUDIT TRAIL:
- Customer sent wires totaling $[Amount] to [Recipient] in [Jurisdiction].
- Customer stated funds were for "taxes" to claim a prize or to help a "friend" overseas.
- Transactions are inconsistent with historical spending.

RED FLAGS:
- Wires to high-risk jurisdictions.
- Customer provides scripted or confused explanation.

CONCLUSION:
Suspected victim of elder financial scam/exploitation.""",
                "metadata": {"typology": "elder_exploitation", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Elder Exploitation (Template 3 - Coercion):

SUBJECT IDENTIFICATION:
Victim: [Victim Name], Age [X].

SUSPICIOUS ACTIVITY SUMMARY:
Customer appeared distressed/coerced while conducting transactions.

AUDIT TRAIL:
- On [Date], customer withdrew $[Amount] in cash.
- Customer was accompanied by an unidentified individual who appeared to be directing the transaction.
- Customer was unable to answer basic questions about the purpose of funds.

RED FLAGS:
- Customer exhibited fear or distress.
- Third party interference in transaction.

CONCLUSION:
Suspected elder exploitation involving coercion.""",
                "metadata": {"typology": "elder_exploitation", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Elder Exploitation (Template 4 - Sudden Lifestyle Change):

SUBJECT IDENTIFICATION:
Victim: [Victim Name], Age [X].

SUSPICIOUS ACTIVITY SUMMARY:
Sudden depletion of life savings for unexplained purposes.

AUDIT TRAIL:
- Account balance dropped from $[Amount] to $[Amount] in [Number] months.
- High volume of debit card purchases at online retailers and electronics stores, inconsistent with prior history.

RED FLAGS:
- Rapid depletion of funds.
- Purchases inconsistent with customer profile (e.g., video games, trendy apparel).

CONCLUSION:
Activity suggests unauthorized use of funds or exploitation.""",
                "metadata": {"typology": "elder_exploitation", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Elder Exploitation (Template 5 - Real Estate/HELOC):

SUBJECT IDENTIFICATION:
Victim: [Victim Name], Age [X].

SUSPICIOUS ACTIVITY SUMMARY:
Unusual HELOC or mortgage activity.

AUDIT TRAIL:
- Large draw on HELOC for $[Amount] on [Date].
- Proceeds immediately transferred to account held by [Suspect Name].
- No apparent economic benefit to the elderly customer.

RED FLAGS:
- Transfer of loan proceeds to third party.
- Transaction initiated shortly after POA document recorded.

CONCLUSION:
Suspected elder exploitation involving real estate assets.""",
                "metadata": {"typology": "elder_exploitation", "type": "template"},
            },

            # ─────────────────────────────────────────────────────────────────
            # 3. MONEY MULE (5 Templates)
            # ─────────────────────────────────────────────────────────────────
            {
                "content": """SAMPLE SAR NARRATIVE - Money Mule (Template 1 - General Funnel):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date].

SUSPICIOUS ACTIVITY SUMMARY:
Account appears to be acting as a funnel for illicit funds (Money Mule).

AUDIT TRAIL:
- Account received [X] deposits totaling $[Amount] from multiple unrelated individuals via Zelle/Venmo.
- Funds were immediately withdrawn via cash or wire to [Recipient].
- Account creates a "pass-through" pattern with minimal end-of-day balance.

RED FLAGS:
- Rapid pass-through of funds.
- Unrelated third-party deposits followed by immediate withdrawal.

CONCLUSION:
Account activity is consistent with money mule indicators.""",
                "metadata": {"typology": "money_mule", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Money Mule (Template 2 - Crypto On-Ramp):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date].

SUSPICIOUS ACTIVITY SUMMARY:
Subject receives fiat funds and rapidly converts them to cryptocurrency.

AUDIT TRAIL:
- [X] deposits from state unemployment/benefits or unidentified sources.
- Funds immediately sent to crypto exchanges [Exchange Name].
- Total outflow to crypto: $[Amount].

RED FLAGS:
- Immediate dissipation of funds into crypto assets.
- Source of funds unclear or suspicious.

CONCLUSION:
Suspected money mule activity facilitating crypto laundering.""",
                "metadata": {"typology": "money_mule", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Money Mule (Template 3 - Work-from-Home Scam):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date].

SUSPICIOUS ACTIVITY SUMMARY:
Subject appears to be a victim/participant in a work-from-home scam acting as a mule.

AUDIT TRAIL:
- Subject deposited [X] checks totaling $[Amount] from [Company Name].
- Subject immediately wired portion of funds to "supplier" [Recipient] in [Country].
- Checks were later returned counterfeit/altered.

RED FLAGS:
- Deposit of third-party checks followed by outgoing wires.
- Pattern consistent with "mystery shopper" or "payment processor" scams.

CONCLUSION:
Subject appears to be acting as a money mule in a work-from-home scheme.""",
                "metadata": {"typology": "money_mule", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Money Mule (Template 4 - Student Account):

SUBJECT IDENTIFICATION:
[Subject Name], Student, DOB [Date].

SUSPICIOUS ACTIVITY SUMMARY:
Student account used for high-value commercial-like activity.

AUDIT TRAIL:
- Account received incoming wires from overseas totaling $[Amount].
- Funds withdrawn in cash at various ATMs in [City].
- Activity inconsistent with student profile.

RED FLAGS:
- High value transactions on student account.
- Unexplained overseas wires.

CONCLUSION:
Suspected money mule activity using student account.""",
                "metadata": {"typology": "money_mule", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Money Mule (Template 5 - P2P Layering):

SUBJECT IDENTIFICATION:
[Subject Name], DOB [Date].

SUSPICIOUS ACTIVITY SUMMARY:
Layering of funds through multiple P2P platforms.

AUDIT TRAIL:
- Inflows from CashApp and Venmo totaling $[Amount].
- Immediate outflows to PayPal and Zelle.
- No apparent consumption or personal spending.

RED FLAGS:
- Circular movement of funds between P2P platforms.
- Volume of activity exceeds normal P2P usage.

CONCLUSION:
Subject appears to be layering funds across P2P networks.""",
                "metadata": {"typology": "money_mule", "type": "template"},
            },

            # ─────────────────────────────────────────────────────────────────
            # 4. ROMANCE SCAM (5 Templates)
            # ─────────────────────────────────────────────────────────────────
            {
                "content": """SAMPLE SAR NARRATIVE - Romance Scam (Template 1 - Wire Fraud):

SUBJECT IDENTIFICATION:
[Subject Name], account holder.

SUSPICIOUS ACTIVITY SUMMARY:
Customer appears to be sending funds to a "fiancé" or "partner" they have never met in person.

AUDIT TRAIL:
- Customer initiated wires totaling $[Amount] to [Recipient] in [Jurisdiction].
- Stated purpose: "Medical emergency" or "Travel costs" for partner.
- Customer has been coached or is evasive when questioned.

RED FLAGS:
- Wires to high-risk jurisdictions.
- Typical romance scam stories (oil rig, military, etc.).

CONCLUSION:
Suspected victim of romance scam sending funds overseas.""",
                "metadata": {"typology": "romance_scam", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Romance Scam (Template 2 - Gift Cards):

SUBJECT IDENTIFICATION:
[Subject Name], account holder.

SUSPICIOUS ACTIVITY SUMMARY:
Unusual purchase of high-value gift cards.

AUDIT TRAIL:
- Customer purchased $[Amount] in gift cards (Apple, Google Play, Steam) at [Merchant].
- Customer admitted sending card images to an online friend/partner.
- Transactions deplete account balance significantly.

RED FLAGS:
- High volume gift card purchases.
- Indication of sharing codes with third party.

CONCLUSION:
Activity consistent with romance scam involving gift cards.""",
                "metadata": {"typology": "romance_scam", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Romance Scam (Template 3 - Mule for Lover):

SUBJECT IDENTIFICATION:
[Subject Name], account holder.

SUSPICIOUS ACTIVITY SUMMARY:
Romance victim acting as a money mule.

AUDIT TRAIL:
- Customer received funds from [Third Party] and forwarded them to [Recipient].
- Customer believes they are helping their "partner" move business funds.
- Incoming funds likely proceeds of fraud from other victims.

RED FLAGS:
- Acting as intermediary for third-party funds.
- "Romance" context provided by customer.

CONCLUSION:
Romance scam victim recruited as money mule.""",
                "metadata": {"typology": "romance_scam", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Romance Scam (Template 4 - Crypto Investment):

SUBJECT IDENTIFICATION:
[Subject Name], account holder.

SUSPICIOUS ACTIVITY SUMMARY:
Romance scam leading to fraudulent crypto investment (Pig Butchering).

AUDIT TRAIL:
- Customer guided by online partner to invest in specific crypto platform [Platform Name].
- Transferred $[Amount] to wallet address [Wallet Address].
- Platform appears to be fraudulent/unregulated.

RED FLAGS:
- Investment advice from online romantic interest.
- High-value transfers to unknown crypto wallets.

CONCLUSION:
Suspected "Pig Butchering" romance/investment scam.""",
                "metadata": {"typology": "romance_scam", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Romance Scam (Template 5 - Package Reshipping):

SUBJECT IDENTIFICATION:
[Subject Name], account holder.

SUSPICIOUS ACTIVITY SUMMARY:
Romance victim involved in merchandise reshipping.

AUDIT TRAIL:
- Customer purchasing electronics/goods using funds provided by "partner" or using own credit.
- Goods shipped to addresses in [Country/Location].
- Customer believes they are helping partner's logistics business.

RED FLAGS:
- Purchasing and reshipping goods at direction of online contact.
- Funds/Cards used may be stolen.

CONCLUSION:
Romance scam victim involved in shipping fraud.""",
                "metadata": {"typology": "romance_scam", "type": "template"},
            },

            # ─────────────────────────────────────────────────────────────────
            # 5. SANCTIONS EVASION (5 Templates)
            # ─────────────────────────────────────────────────────────────────
            {
                "content": """SAMPLE SAR NARRATIVE - Sanctions Evasion (Template 1 - General):

SUBJECT IDENTIFICATION:
[Subject Name/Entity], address [Address].

SUSPICIOUS ACTIVITY SUMMARY:
Transactions potentially violating OFAC sanctions programmes.

AUDIT TRAIL:
- Wire transfers totaling $[Amount] involving [Entity/Country] subject to sanctions.
- Transaction references contain keywords [Keywords] associated with sanctioned parties.
- Funds routed through intermediate jurisdiction [Jurisdiction] to disguise origin.

RED FLAGS:
- Nexus to sanctioned jurisdiction/entity.
- Stripping of wire information.

CONCLUSION:
Suspected attempt to evade OFAC sanctions.""",
                "metadata": {"typology": "sanctions_evasion", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Sanctions Evasion (Template 2 - Shell Companies):

SUBJECT IDENTIFICATION:
[Subject Entity], registered in [Jurisdiction].

SUSPICIOUS ACTIVITY SUMMARY:
Use of shell companies to obscure beneficial ownership linked to sanctioned individuals.

AUDIT TRAIL:
- [Subject Entity] received $[Amount] from [Source].
- Entity shares address/directors with [Sanctioned Entity].
- No apparent commercial purpose for transaction.

RED FLAGS:
- Linkage to sanctioned parties via shared identifiers.
- Shell company characteristics.

CONCLUSION:
Potential sanctions evasion via shell entity proxy.""",
                "metadata": {"typology": "sanctions_evasion", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Sanctions Evasion (Template 3 - Maritime/Trade):

SUBJECT IDENTIFICATION:
[Subject Entity], Shipping Company.

SUSPICIOUS ACTIVITY SUMMARY:
Trade finance activity involving vessels/ports in sanctioned regions.

AUDIT TRAIL:
- Letter of Credit for shipment of [Goods].
- Vessel [Vessel Name] tracking data shows loitering near [Sanctioned Port] or AIS disabled.
- Bill of Lading appears manipulated to hide true origin.

RED FLAGS:
- Deceptive shipping practices.
- Trade with high-risk jurisdiction.

CONCLUSION:
Suspected trade-based sanctions evasion.""",
                "metadata": {"typology": "sanctions_evasion", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Sanctions Evasion (Template 4 - Crypto):

SUBJECT IDENTIFICATION:
[Subject Name/Wallet].

SUSPICIOUS ACTIVITY SUMMARY:
Crypto transactions linked to sanctioned addresses.

AUDIT TRAIL:
- Wallet [Address] interacted with address [Sanctioned Address] on [Date].
- Flow of funds indicates attempt to bypass exchange controls.
- Use of mixer [Mixer Name] prior to interaction.

RED FLAGS:
- Direct/Indirect exposure to sanctioned crypto addresses.
- Mixing service usage.

CONCLUSION:
Crypto activity linked to sanctioned entity.""",
                "metadata": {"typology": "sanctions_evasion", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Sanctions Evasion (Template 5 - Family Circumvention):

SUBJECT IDENTIFICATION:
[Subject Name], Family member of [Sanctioned Individual].

SUSPICIOUS ACTIVITY SUMMARY:
Family member conducting transactions on behalf of sanctioned individual.

AUDIT TRAIL:
- [Subject Name] received transfer of assets from [Sanctioned Individual] just prior to designation.
- [Subject Name] continues to pay expenses for [Sanctioned Individual]'s property.
- Large living expense payments inconsistent with Subject’s income.

RED FLAGS:
- Asset flight pre-sanctions.
- Payments benefiting sanctioned party.

CONCLUSION:
Suspected circumnavigation of sanctions via family proxy.""",
                "metadata": {"typology": "sanctions_evasion", "type": "template"},
            },

            # ─────────────────────────────────────────────────────────────────
            # 6. CRYPTO LAYERING (5 Templates)
            # ─────────────────────────────────────────────────────────────────
            {
                "content": """SAMPLE SAR NARRATIVE - Crypto Layering (Template 1 - Chain Hopping):

SUBJECT IDENTIFICATION:
[Subject Name], Account [Account Number].

SUSPICIOUS ACTIVITY SUMMARY:
Complex crypto layering involving chain hopping.

AUDIT TRAIL:
- Subject converted BTC to ETH, then to Monero (XMR).
- Funds moved across multiple exchanges [Exchange 1, Exchange 2] in rapid succession.
- No apparent investment strategy; pattern indicates obfuscation.

RED FLAGS:
- Rapid conversion across assets.
- Use of privacy coins (XMR).

CONCLUSION:
Activity consistent with layering to obfuscate audit trail.""",
                "metadata": {"typology": "crypto_layering", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Crypto Layering (Template 2 - Peel Chain):

SUBJECT IDENTIFICATION:
[Subject Name/Wallet].

SUSPICIOUS ACTIVITY SUMMARY:
Peel chain pattern observed in transaction history.

AUDIT TRAIL:
- Large input transaction [TxID] split into small "peel" amounts sent to exchanges/services.
- Remaining change sent to new address.
- Repeated [X] times, reducing the main holding while liquidating small amounts.

RED FLAGS:
- Classic peel chain structuring.
- Interactions with darknet or high-risk services.

CONCLUSION:
Suspected value transfer and layering via peel chain.""",
                "metadata": {"typology": "crypto_layering", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Crypto Layering (Template 3 - NFT Wash Trading):

SUBJECT IDENTIFICATION:
[Subject Name], Account [Account Number].

SUSPICIOUS ACTIVITY SUMMARY:
Potential wash trading of NFTs to layer funds.

AUDIT TRAIL:
- Subject purchased NFT [ID] for [Amount].
- Sold NFT to [Wallet B] for [High Amount] shortly after.
- Analysis suggests Wallet B is funded/controlled by Subject.
- Proceeds cashed out to bank.

RED FLAGS:
- Artificial price inflation.
- Self-dealing/Wash trading.

CONCLUSION:
Use of NFT market to layer and legitimize illicit funds.""",
                "metadata": {"typology": "crypto_layering", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Crypto Layering (Template 4 - DeFi Pools):

SUBJECT IDENTIFICATION:
[Subject Name], Wallet [Address].

SUSPICIOUS ACTIVITY SUMMARY:
Layering via Decentralized Finance (DeFi) liquidity pools.

AUDIT TRAIL:
- Funds deposited into [DeFi Protocol] liquidity pool.
- Liquidity tokens withdrawn and used as collateral for loan in [Token B].
- Loan proceeds sent to centralized exchange.
- Creates complex trail difficult to trace.

RED FLAGS:
- Complexity without economic rationale.
- Use of DeFi to swap assets anonymously.

CONCLUSION:
DeFi usage consistent with layering techniques.""",
                "metadata": {"typology": "crypto_layering", "type": "template"},
            },
            {
                "content": """SAMPLE SAR NARRATIVE - Crypto Layering (Template 5 - Exchange Arbitrage):

SUBJECT IDENTIFICATION:
[Subject Name], Account [Account Number].

SUSPICIOUS ACTIVITY SUMMARY:
Cross-exchange movement appearing as arbitrage but functioning as layering.

AUDIT TRAIL:
- Simultaneous buy/sell orders on [Exchange A] and [Exchange B].
- Funds constantly moving between jurisdictions and exchanges.
- Total volume $[Amount] with negligible profit margin, suggesting movement is the goal, not profit.

RED FLAGS:
- High volume, low margin cycling.
- Movement to/from high-risk jurisdictions.

CONCLUSION:
Activity resembles layering disguised as arbitrage.""",
                "metadata": {"typology": "crypto_layering", "type": "template"},
            },
        ]
        
        for sample in samples:
            self.add(sample["content"], sample["metadata"])
    
    def add(self, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a historical narrative."""
        self.narratives.append(MemoryEntry(
            content=content,
            metadata=metadata or {},
        ))
    
    def get_by_typology(self, typology: str) -> List[MemoryEntry]:
        """Get narratives by crime typology."""
        return [
            entry for entry in self.narratives
            if entry.metadata.get("typology") == typology
        ]
    
    def get_templates(self) -> List[MemoryEntry]:
        """Get all narrative templates."""
        return [
            entry for entry in self.narratives
            if entry.metadata.get("type") == "template"
        ]


class TypologyMemory:
    """
    Stores typology-specific patterns and indicators.
    Used by specialized detection agents.
    """
    
    def __init__(self):
        self.patterns: Dict[str, List[MemoryEntry]] = {}
        self._load_default_patterns()
    
    def _load_default_patterns(self) -> None:
        """Load default crime typology patterns."""
        typology_data = {
            "transaction_fraud": [
                "Unusual transaction patterns inconsistent with customer profile",
                "Rapid succession of transactions just below reporting thresholds",
                "Transactions with high-risk merchants or categories",
                "Multiple failed transaction attempts followed by success",
                "Transactions from unusual geographic locations",
            ],
            "volume_velocity": [
                "High volume of transactions in short time period",
                "Transaction amounts significantly higher than historical average",
                "Multiple transactions to same recipient in rapid succession",
                "Unusual peaks in account activity",
            ],
            "country_risk": [
                "Transactions involving OFAC-sanctioned countries",
                "High-risk jurisdiction indicators",
                "Unusual cross-border transaction patterns",
                "Transactions with known high-risk regions",
            ],
            "elder_exploitation": [
                "Sudden change in banking patterns for elderly customer",
                "Large withdrawals inconsistent with account history",
                "New authorized signers or POA changes",
                "Customer appears confused or under duress",
                "Unusual interest in customer's finances by third party",
            ],
            "money_mule": [
                "Quick transfer of received funds to other accounts",
                "Multiple small deposits followed by large withdrawals",
                "Account used as pass-through with no economic purpose",
                "Newly opened account with immediate high activity",
            ],
            "account_takeover": [
                "Login from unusual device or location",
                "Changes to account contact information",
                "Unusual transaction patterns post-login change",
                "Multiple failed authentication attempts",
            ],
            "romance_scam": [
                "Transfers to individuals with no apparent connection to customer",
                "Purchase of gift cards followed by immediate sharing of codes",
                "Customer coaching or evasive answers regarding fund purpose",
                "Wires to high-risk jurisdictions compatible with scam centers",
                "Funds sent to 'fiancé' or 'partner' never met in person",
            ],
            "sanctions_evasion": [
                "Transactions involving entities in or near sanctioned jurisdictions",
                "Stripping of wire information to hide origin/destination",
                "Use of shell companies with opaque ownership structures",
                "Trade finance activity inconsistent with business line",
                "Payments to individuals linked to sanctioned entities",
            ],
            "crypto_layering": [
                "Rapid conversion between multiple cryptocurrencies (chain hopping)",
                "Use of mixers, tumblers, or privacy coins",
                "Peel chain transaction patterns (splitting large amounts)",
                "Transactions with high-risk exchanges or darknet markets",
                "DeFi liquidity pool interactions with no clear economic purpose",
            ],
        }
        
        for typology, patterns in typology_data.items():
            self.patterns[typology] = [
                MemoryEntry(content=pattern, metadata={"typology": typology})
                for pattern in patterns
            ]
    
    def get_patterns(self, typology: str) -> List[str]:
        """Get patterns for a specific typology."""
        entries = self.patterns.get(typology, [])
        return [entry.content for entry in entries]
    
    def add_pattern(self, typology: str, pattern: str) -> None:
        """Add a new pattern for a typology."""
        if typology not in self.patterns:
            self.patterns[typology] = []
        self.patterns[typology].append(
            MemoryEntry(content=pattern, metadata={"typology": typology})
        )
    
    def get_all_typologies(self) -> List[str]:
        """Get list of all known typologies."""
        return list(self.patterns.keys())


class MemoryManager:
    """
    Central manager for all memory systems.
    Provides unified access to regulatory, historical, and typology memory.
    """
    
    def __init__(self):
        self.regulatory = RegulatoryMemory()
        self.historical = HistoricalNarrativeMemory()
        self.typology = TypologyMemory()
    
    def get_context_for_typology(self, typology: str) -> Dict[str, Any]:
        """Get all relevant context for a given typology."""
        return {
            "regulations": self.regulatory.get_all(),
            "narrative_templates": [
                e.content for e in self.historical.get_by_typology(typology)
            ],
            "patterns": self.typology.get_patterns(typology),
        }
    
    def get_narrative_context(self) -> Dict[str, Any]:
        """Get context for narrative generation."""
        return {
            "regulations": self.regulatory.get_all(),
            "templates": [e.content for e in self.historical.get_templates()],
            "all_typologies": self.typology.get_all_typologies(),
        }
