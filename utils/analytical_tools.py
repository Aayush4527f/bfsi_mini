"""
Analytical Tools for Axiom.

Supporting analytical tools that enhance investigative capabilities:
1. Risk Indicator Extraction Tool
2. External Intelligence Search Tool  
3. Account-Linking Analysis Tool
"""

from typing import Any, Dict, List, Optional, Set, Tuple
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import re

from data.schemas import CaseData, Transaction, Account, Customer, RiskLevel


@dataclass
class RiskIndicator:
    """A detected risk indicator."""
    category: str  # behavioral, transactional, geographic, temporal, relational
    indicator: str
    severity: str  # low, medium, high, critical
    evidence: str
    confidence: float = 0.0
    source_type: str = ""  # transaction, account, customer, communication


@dataclass
class AccountLink:
    """A link between two accounts or entities."""
    source_entity: str
    target_entity: str
    link_type: str  # direct_transfer, shared_owner, common_beneficiary, geographic
    strength: float = 0.0  # 0-1
    evidence: List[str] = field(default_factory=list)
    transaction_count: int = 0
    total_amount: float = 0.0


@dataclass
class NetworkAnalysis:
    """Result of account-linking analysis."""
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    edges: List[AccountLink] = field(default_factory=list)
    clusters: List[List[str]] = field(default_factory=list)
    hub_entities: List[str] = field(default_factory=list)  # High-connectivity nodes
    risk_score: float = 0.0
    summary: str = ""


class RiskIndicatorExtractor:
    """
    Risk Indicator Extraction Tool.
    
    Automatically scans structured and unstructured data to proactively
    identify and extract critical risk indicators, streamlining subsequent
    investigative efforts and enhancing narrative precision.
    """
    
    # Behavioral indicators
    BEHAVIORAL_PATTERNS = {
        "structuring": {
            "description": "Transactions structured to avoid reporting thresholds",
            "threshold_amounts": [9000, 9500, 9900, 9999],
        },
        "smurfing": {
            "description": "Multiple small deposits from different sources",
        },
        "rapid_movement": {
            "description": "Funds rapidly moved through account",
        },
        "dormant_activation": {
            "description": "Dormant account suddenly activated",
        },
    }
    
    # Suspicious text patterns in descriptions
    SUSPICIOUS_TEXT_PATTERNS = [
        (r"(?i)\b(?:investment|opportunity|guaranteed|returns)\b", "investment_scam", "medium"),
        (r"(?i)\b(?:emergency|hospital|accident|bail|jail)\b", "urgency_exploitation", "high"),
        (r"(?i)\b(?:lottery|inheritance|prince|winner)\b", "advance_fee_fraud", "high"),
        (r"(?i)\b(?:offshore|tax[-\s]?free|untraceable|anonymous)\b", "concealment", "high"),
        (r"(?i)\b(?:crypto|bitcoin|ethereum|wallet)\b", "crypto_activity", "medium"),
        (r"(?i)\b(?:gift[-\s]?card|prepaid|money[-\s]?order)\b", "prepaid_instruments", "medium"),
    ]
    
    def extract_all(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract all risk indicators from case data."""
        indicators = []
        
        indicators.extend(self._extract_transaction_indicators(case_data))
        indicators.extend(self._extract_behavioral_indicators(case_data))
        indicators.extend(self._extract_geographic_indicators(case_data))
        indicators.extend(self._extract_temporal_indicators(case_data))
        indicators.extend(self._extract_textual_indicators(case_data))
        indicators.extend(self._extract_customer_indicators(case_data))
        indicators.extend(self._extract_account_indicators(case_data))
        
        # Deduplicate and sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        indicators.sort(key=lambda x: severity_order.get(x.severity, 4))
        
        return indicators
    
    def _extract_transaction_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract indicators from transaction patterns."""
        indicators = []
        
        if not case_data.transactions:
            return indicators
        
        amounts = [t.amount for t in case_data.transactions]
        
        # Check for structuring (amounts just below thresholds)
        threshold = 10000
        near_threshold = [a for a in amounts if threshold * 0.9 <= a < threshold]
        if len(near_threshold) >= 3:
            indicators.append(RiskIndicator(
                category="transactional",
                indicator="Potential structuring detected",
                severity="high",
                evidence=f"{len(near_threshold)} transactions between ${threshold*0.9:,.0f} and ${threshold:,.0f}",
                confidence=min(0.5 + len(near_threshold) * 0.1, 0.95),
                source_type="transaction",
            ))
        
        # Check for round amounts
        round_amounts = [a for a in amounts if a == round(a, -2) and a >= 1000]
        if len(round_amounts) >= 5:
            indicators.append(RiskIndicator(
                category="transactional",
                indicator="Unusual concentration of round-number transactions",
                severity="medium",
                evidence=f"{len(round_amounts)} round-number transactions detected",
                confidence=0.6,
                source_type="transaction",
            ))
        
        # Check for rapid fund movement
        for i in range(len(case_data.transactions) - 1):
            t1 = case_data.transactions[i]
            t2 = case_data.transactions[i + 1]
            time_diff = abs((t2.date - t1.date).total_seconds())
            
            if time_diff < 86400 and t1.amount > 5000 and t2.amount > 5000:  # Within 24h
                if (t1.sender_account and t2.sender_account and 
                    t1.receiver_account == t2.sender_account):
                    indicators.append(RiskIndicator(
                        category="behavioral",
                        indicator="Rapid fund pass-through detected",
                        severity="high",
                        evidence=f"${t1.amount:,.2f} received then ${t2.amount:,.2f} sent within {time_diff/3600:.1f} hours",
                        confidence=0.8,
                        source_type="transaction",
                    ))
        
        # Aggregate risk flags from transactions
        all_flags = Counter()
        for txn in case_data.transactions:
            for flag in txn.risk_flags:
                all_flags[flag] += 1
        
        for flag, count in all_flags.items():
            if count >= 2:
                indicators.append(RiskIndicator(
                    category="transactional",
                    indicator=f"Repeated risk flag: {flag}",
                    severity="medium" if count < 5 else "high",
                    evidence=f"Flag '{flag}' detected in {count} transactions",
                    confidence=min(0.5 + count * 0.05, 0.9),
                    source_type="transaction",
                ))
        
        return indicators
    
    def _extract_behavioral_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract behavioral pattern indicators."""
        indicators = []
        
        if not case_data.transactions:
            return indicators
        
        # Check for account imbalance (much more going out than expected)
        for acct in case_data.accounts:
            if acct.average_monthly_balance and acct.balance is not None:
                if acct.balance < acct.average_monthly_balance * 0.2:
                    indicators.append(RiskIndicator(
                        category="behavioral",
                        indicator="Significant account balance decline",
                        severity="high",
                        evidence=f"Account {acct.account_id}: balance ${acct.balance:,.2f} vs avg ${acct.average_monthly_balance:,.2f}",
                        confidence=0.75,
                        source_type="account",
                    ))
        
            # Check if transaction amounts deviate from typical
            if acct.typical_transaction_amount:
                large_txns = [
                    t for t in case_data.transactions
                    if t.amount > acct.typical_transaction_amount * 5
                    and (t.sender_account == acct.account_id or t.receiver_account == acct.account_id)
                ]
                if large_txns:
                    indicators.append(RiskIndicator(
                        category="behavioral",
                        indicator="Transactions significantly exceed typical amounts",
                        severity="high",
                        evidence=f"{len(large_txns)} transactions exceed 5x typical amount (${acct.typical_transaction_amount:,.2f})",
                        confidence=0.8,
                        source_type="transaction",
                    ))
        
        return indicators
    
    def _extract_geographic_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract geographic risk indicators."""
        indicators = []
        
        HIGH_RISK_JURISDICTIONS = {"NK", "IR", "SY", "CU", "RU", "BY", "MM", "VE", "AF", "YE", "LY", "SO"}
        TAX_HAVENS = {"KY", "VG", "PA", "CH", "LU", "BZ", "SC"}
        
        countries = set()
        for txn in case_data.transactions:
            if txn.country:
                countries.add(txn.country)
        
        for country in countries:
            if country in HIGH_RISK_JURISDICTIONS:
                indicators.append(RiskIndicator(
                    category="geographic",
                    indicator=f"Transaction involving sanctioned/high-risk jurisdiction: {country}",
                    severity="critical",
                    evidence=f"Country '{country}' is on the high-risk jurisdictions list",
                    confidence=0.95,
                    source_type="transaction",
                ))
            elif country in TAX_HAVENS:
                indicators.append(RiskIndicator(
                    category="geographic",
                    indicator=f"Transaction involving tax haven: {country}",
                    severity="high",
                    evidence=f"Country '{country}' is a known tax haven jurisdiction",
                    confidence=0.85,
                    source_type="transaction",
                ))
        
        # Check for geographic inconsistency with subject
        subject_locations = set()
        for subj in case_data.subjects:
            if subj.state:
                subject_locations.add(subj.state)
            if subj.city:
                subject_locations.add(subj.city)
        
        txn_locations = set()
        for txn in case_data.transactions:
            if txn.location:
                txn_locations.add(txn.location)
        
        if subject_locations and txn_locations:
            unexpected = txn_locations - subject_locations
            if unexpected:
                indicators.append(RiskIndicator(
                    category="geographic",
                    indicator="Transactions from unexpected locations",
                    severity="medium",
                    evidence=f"Subject location(s): {subject_locations}. Unexpected txn location(s): {unexpected}",
                    confidence=0.65,
                    source_type="transaction",
                ))
        
        return indicators
    
    def _extract_temporal_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract temporal pattern indicators."""
        indicators = []
        
        if not case_data.transactions:
            return indicators
        
        # Check for burst activity
        daily_counts: Dict[str, int] = defaultdict(int)
        for txn in case_data.transactions:
            day = txn.date.strftime('%Y-%m-%d')
            daily_counts[day] += 1
        
        for day, count in daily_counts.items():
            if count >= 5:
                indicators.append(RiskIndicator(
                    category="temporal",
                    indicator=f"Burst activity: {count} transactions on {day}",
                    severity="high" if count >= 10 else "medium",
                    evidence=f"{count} transactions concentrated on a single day",
                    confidence=0.7,
                    source_type="transaction",
                ))
        
        # Check for off-hours activity
        off_hours_count = sum(
            1 for t in case_data.transactions
            if t.date.hour < 6 or t.date.hour > 22
        )
        if off_hours_count >= 3:
            indicators.append(RiskIndicator(
                category="temporal",
                indicator="Multiple transactions during off-hours",
                severity="medium",
                evidence=f"{off_hours_count} transactions between 10 PM and 6 AM",
                confidence=0.6,
                source_type="transaction",
            ))
        
        return indicators
    
    def _extract_textual_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract indicators from text content."""
        indicators = []
        
        # Scan transaction descriptions
        for txn in case_data.transactions:
            if txn.description:
                for pattern, indicator_name, severity in self.SUSPICIOUS_TEXT_PATTERNS:
                    if re.search(pattern, txn.description):
                        indicators.append(RiskIndicator(
                            category="textual",
                            indicator=f"Suspicious language ({indicator_name})",
                            severity=severity,
                            evidence=f"Transaction {txn.transaction_id}: '{txn.description}'",
                            confidence=0.7,
                            source_type="transaction",
                        ))
        
        # Scan communications
        for comm in case_data.communications:
            for pattern, indicator_name, severity in self.SUSPICIOUS_TEXT_PATTERNS:
                if re.search(pattern, comm.content):
                    indicators.append(RiskIndicator(
                        category="textual",
                        indicator=f"Suspicious language in communication ({indicator_name})",
                        severity=severity,
                        evidence=f"Communication dated {comm.date}: '{comm.content[:100]}...'",
                        confidence=0.65,
                        source_type="communication",
                    ))
        
        return indicators
    
    def _extract_customer_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract indicators from customer profiles."""
        indicators = []
        
        for subj in case_data.subjects:
            if subj.sanctions_hit:
                indicators.append(RiskIndicator(
                    category="relational",
                    indicator=f"Sanctions list match: {subj.name}",
                    severity="critical",
                    evidence=f"Subject {subj.name} has a sanctions list hit",
                    confidence=0.95,
                    source_type="customer",
                ))
            
            if subj.pep_status:
                indicators.append(RiskIndicator(
                    category="relational",
                    indicator=f"Politically Exposed Person: {subj.name}",
                    severity="high",
                    evidence=f"Subject {subj.name} identified as PEP",
                    confidence=0.9,
                    source_type="customer",
                ))
            
            if subj.adverse_media:
                indicators.append(RiskIndicator(
                    category="relational",
                    indicator=f"Adverse media coverage: {subj.name}",
                    severity="medium",
                    evidence=f"Negative media found for {subj.name}",
                    confidence=0.7,
                    source_type="customer",
                ))
            
            # Check for recent customer relationship
            if subj.customer_since:
                days_as_customer = (datetime.now() - subj.customer_since).days
                if days_as_customer < 90:
                    indicators.append(RiskIndicator(
                        category="behavioral",
                        indicator=f"New customer with suspicious activity: {subj.name}",
                        severity="medium",
                        evidence=f"Customer since {subj.customer_since.strftime('%Y-%m-%d')} ({days_as_customer} days)",
                        confidence=0.6,
                        source_type="customer",
                    ))
        
        return indicators
    
    def _extract_account_indicators(self, case_data: CaseData) -> List[RiskIndicator]:
        """Extract indicators from account data."""
        indicators = []
        
        for acct in case_data.accounts:
            for flag in acct.risk_flags:
                indicators.append(RiskIndicator(
                    category="account",
                    indicator=f"Account risk flag: {flag}",
                    severity="medium",
                    evidence=f"Account {acct.account_id} flagged: {flag}",
                    confidence=0.7,
                    source_type="account",
                ))
        
        return indicators


class AccountLinkingAnalyzer:
    """
    Account-Linking Analysis Tool.
    
    Systematically identifies hidden relationships and interconnected patterns
    among accounts, entities, and subjects. Highlights complex networks of
    suspicious activity to support uncovering organized financial crime schemes.
    """
    
    def analyze(self, case_data: CaseData) -> NetworkAnalysis:
        """Perform full network analysis on case data."""
        nodes = self._build_nodes(case_data)
        edges = self._build_edges(case_data)
        clusters = self._find_clusters(nodes, edges)
        hubs = self._find_hubs(edges)
        risk_score = self._calculate_network_risk(edges, clusters)
        
        return NetworkAnalysis(
            nodes=nodes,
            edges=edges,
            clusters=clusters,
            hub_entities=hubs,
            risk_score=risk_score,
            summary=self._generate_summary(nodes, edges, clusters, hubs),
        )
    
    def _build_nodes(self, case_data: CaseData) -> List[Dict[str, Any]]:
        """Build network nodes from case data."""
        nodes = []
        
        # Subject nodes
        for subj in case_data.subjects:
            nodes.append({
                "id": subj.customer_id,
                "label": subj.name,
                "type": "subject",
                "risk_rating": subj.risk_rating.value,
            })
        
        # Account nodes
        for acct in case_data.accounts:
            nodes.append({
                "id": acct.account_id,
                "label": f"{acct.account_type} ({acct.account_id})",
                "type": "account",
                "risk_flags": acct.risk_flags,
            })
        
        # External entity nodes (from transactions)
        external_entities = set()
        for txn in case_data.transactions:
            if txn.receiver_name and not any(
                s.name == txn.receiver_name for s in case_data.subjects
            ):
                external_entities.add(txn.receiver_name)
            if txn.sender_name and not any(
                s.name == txn.sender_name for s in case_data.subjects
            ):
                external_entities.add(txn.sender_name)
        
        for entity in external_entities:
            nodes.append({
                "id": f"EXT-{entity}",
                "label": entity,
                "type": "external",
            })
        
        return nodes
    
    def _build_edges(self, case_data: CaseData) -> List[AccountLink]:
        """Build edges from transaction flows."""
        edge_map: Dict[Tuple[str, str], AccountLink] = {}
        
        for txn in case_data.transactions:
            source = txn.sender_account or txn.sender_name or "Unknown"
            target = txn.receiver_account or txn.receiver_name or "Unknown"
            
            if source == "Unknown" or target == "Unknown":
                continue
            
            key = (source, target)
            if key not in edge_map:
                edge_map[key] = AccountLink(
                    source_entity=source,
                    target_entity=target,
                    link_type="direct_transfer",
                    evidence=[],
                )
            
            link = edge_map[key]
            link.transaction_count += 1
            link.total_amount += txn.amount
            link.evidence.append(
                f"{txn.date.strftime('%Y-%m-%d')}: ${txn.amount:,.2f} ({txn.transaction_type.value})"
            )
        
        # Calculate strength based on transaction count and amount
        if edge_map:
            max_count = max(e.transaction_count for e in edge_map.values())
            max_amount = max(e.total_amount for e in edge_map.values())
            
            for link in edge_map.values():
                count_score = link.transaction_count / max_count if max_count > 0 else 0
                amount_score = link.total_amount / max_amount if max_amount > 0 else 0
                link.strength = (count_score + amount_score) / 2
        
        # Add ownership links
        for subj in case_data.subjects:
            for acct_id in subj.accounts:
                edge_map[("OWN", f"{subj.customer_id}-{acct_id}")] = AccountLink(
                    source_entity=subj.customer_id,
                    target_entity=acct_id,
                    link_type="shared_owner",
                    strength=1.0,
                    evidence=[f"{subj.name} owns account {acct_id}"],
                    transaction_count=0,
                )
        
        return list(edge_map.values())
    
    def _find_clusters(
        self, nodes: List[Dict], edges: List[AccountLink]
    ) -> List[List[str]]:
        """Find clusters of connected entities using simple BFS."""
        # Build adjacency list
        adj: Dict[str, Set[str]] = defaultdict(set)
        for edge in edges:
            adj[edge.source_entity].add(edge.target_entity)
            adj[edge.target_entity].add(edge.source_entity)
        
        visited = set()
        clusters = []
        
        for node in adj:
            if node not in visited:
                cluster = []
                queue = [node]
                while queue:
                    current = queue.pop(0)
                    if current not in visited:
                        visited.add(current)
                        cluster.append(current)
                        queue.extend(adj[current] - visited)
                if len(cluster) > 1:
                    clusters.append(cluster)
        
        return clusters
    
    def _find_hubs(self, edges: List[AccountLink]) -> List[str]:
        """Find hub entities with high connectivity."""
        connectivity: Counter = Counter()
        for edge in edges:
            connectivity[edge.source_entity] += 1
            connectivity[edge.target_entity] += 1
        
        # Return entities with above-average connectivity
        if not connectivity:
            return []
        
        avg_connections = sum(connectivity.values()) / len(connectivity)
        return [
            entity for entity, count in connectivity.most_common()
            if count > avg_connections
        ]
    
    def _calculate_network_risk(
        self, edges: List[AccountLink], clusters: List[List[str]]
    ) -> float:
        """Calculate overall network risk score."""
        score = 0.3  # baseline
        
        # More edges = more complex network
        if len(edges) > 5:
            score += 0.1
        if len(edges) > 10:
            score += 0.1
        
        # Multiple clusters suggest organized activity
        if len(clusters) > 1:
            score += 0.15
        
        # High-value transfers
        total_flow = sum(e.total_amount for e in edges)
        if total_flow > 50000:
            score += 0.1
        if total_flow > 100000:
            score += 0.1
        
        return min(score, 1.0)
    
    def _generate_summary(
        self,
        nodes: List[Dict],
        edges: List[AccountLink],
        clusters: List[List[str]],
        hubs: List[str],
    ) -> str:
        """Generate a text summary of the network analysis."""
        lines = [
            f"Network Analysis Summary:",
            f"- Entities: {len(nodes)} ({sum(1 for n in nodes if n['type'] == 'subject')} subjects, "
            f"{sum(1 for n in nodes if n['type'] == 'account')} accounts, "
            f"{sum(1 for n in nodes if n['type'] == 'external')} external)",
            f"- Connections: {len(edges)}",
            f"- Clusters: {len(clusters)}",
        ]
        
        if hubs:
            lines.append(f"- Hub entities: {', '.join(hubs)}")
        
        total_flow = sum(e.total_amount for e in edges if e.link_type == "direct_transfer")
        if total_flow > 0:
            lines.append(f"- Total fund flow: ${total_flow:,.2f}")
        
        return "\n".join(lines)
