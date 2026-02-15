// SAR Sentinel — Mock Data
// All demo data for the frontend (no backend connection)

// ═══════════════════════════════════════════════════
//  ANALYSTS
// ═══════════════════════════════════════════════════
export const ANALYSTS = [
  { id: 'usr-004', name: 'Priya Sharma', role: 'analyst', g2Score: 91, caseload: 3, maxLoad: 8, expertise: ['Structuring', 'Wire Fraud'] },
  { id: 'usr-006', name: 'Amit Reddy', role: 'analyst', g2Score: 87, caseload: 5, maxLoad: 8, expertise: ['Money Laundering', 'Smurfing'] },
  { id: 'usr-007', name: 'Neha Kapoor', role: 'analyst', g2Score: 84, caseload: 2, maxLoad: 8, expertise: ['Identity Fraud', 'Wire Fraud'] },
  { id: 'usr-008', name: 'Rohit Desai', role: 'analyst', g2Score: 82, caseload: 6, maxLoad: 8, expertise: ['Structuring', 'Smurfing'] },
  { id: 'usr-009', name: 'Kavya Nair', role: 'analyst', g2Score: 89, caseload: 4, maxLoad: 8, expertise: ['Money Laundering', 'Wire Fraud'] },
  { id: 'usr-003', name: 'Vikram Joshi', role: 'senior_analyst', g2Score: 93, caseload: 2, maxLoad: 5, expertise: ['All'] },
]

// ═══════════════════════════════════════════════════
//  ALERTS
// ═══════════════════════════════════════════════════
export const ALERTS = [
  { id: 'ALT-2024-0891', type: 'Structuring', severity: 'critical', customer: 'John Smith', customerId: 'CUST-4421', amount: '$47,500', date: '2024-12-15', status: 'unassigned', description: 'Multiple cash deposits below $10,000 threshold across 3 branches within 48 hours' },
  { id: 'ALT-2024-0892', type: 'Wire Fraud', severity: 'high', customer: 'Shell Corp LLC', customerId: 'CUST-5590', amount: '$125,000', date: '2024-12-14', status: 'unassigned', description: 'International wire to sanctioned jurisdiction with mismatched beneficiary details' },
  { id: 'ALT-2024-0893', type: 'Smurfing', severity: 'high', customer: 'Maria Rodriguez', customerId: 'CUST-3312', amount: '$29,800', date: '2024-12-13', status: 'assigned', assignedTo: 'usr-004', description: 'Pattern of deposits by multiple individuals into single account' },
  { id: 'ALT-2024-0894', type: 'Money Laundering', severity: 'critical', customer: 'Global Trade Inc', customerId: 'CUST-7781', amount: '$340,000', date: '2024-12-12', status: 'assigned', assignedTo: 'usr-006', description: 'Layered transactions through shell companies with no apparent business purpose' },
  { id: 'ALT-2024-0895', type: 'Identity Fraud', severity: 'medium', customer: 'Robert Chen', customerId: 'CUST-2245', amount: '$8,200', date: '2024-12-11', status: 'unassigned', description: 'Account opened with synthetic identity markers and immediate high-value activity' },
  { id: 'ALT-2024-0896', type: 'Structuring', severity: 'medium', customer: 'Apex Holdings', customerId: 'CUST-6634', amount: '$19,500', date: '2024-12-10', status: 'assigned', assignedTo: 'usr-007', description: 'Cash deposits just below reporting threshold at multiple locations' },
  { id: 'ALT-2024-0897', type: 'Wire Fraud', severity: 'low', customer: 'Daniel Park', customerId: 'CUST-1198', amount: '$5,400', date: '2024-12-09', status: 'unassigned', description: 'Domestic wire inconsistent with stated account purpose' },
]

// ═══════════════════════════════════════════════════
//  CASES
// ═══════════════════════════════════════════════════
export const CASES = [
  {
    id: 'SAR-2024-847392',
    alertId: 'ALT-2024-0891',
    typology: 'Structuring',
    status: 'in-review',
    priority: 'critical',
    assignedTo: 'usr-004',
    assignedName: 'Priya Sharma',
    createdAt: '2024-12-15T10:30:00Z',
    updatedAt: '2024-12-16T14:22:00Z',
    pipelineStep: 4,
    g1Score: 87,
    g2Score: null,
    customer: {
      name: 'John Smith',
      id: 'CUST-4421',
      dob: '1978-03-14',
      ssn: '***-**-4421',
      address: '1247 Oak Avenue, Suite 301, Chicago, IL 60601',
      phone: '(312) 555-0147',
      email: 'j.smith@email.com',
      occupation: 'Self-employed — Import/Export',
      accountOpenDate: '2019-06-12',
      riskRating: 'High',
    },
    kyc: {
      idType: 'US Passport',
      idNumber: 'P****421',
      verifiedDate: '2019-06-12',
      pepStatus: 'No',
      sanctionsHit: 'No',
      adverseMedia: 'None',
      lastReview: '2024-06-15',
    },
    transactions: [
      { id: 'TXN-001', date: '2024-12-15', type: 'Cash Deposit', amount: '$9,500', branch: 'Chicago Main', flag: 'Below CTR threshold' },
      { id: 'TXN-002', date: '2024-12-15', type: 'Cash Deposit', amount: '$9,800', branch: 'Chicago West', flag: 'Below CTR threshold' },
      { id: 'TXN-003', date: '2024-12-14', type: 'Cash Deposit', amount: '$9,200', branch: 'Chicago South', flag: 'Below CTR threshold' },
      { id: 'TXN-004', date: '2024-12-14', type: 'Cash Deposit', amount: '$9,700', branch: 'Chicago Main', flag: 'Below CTR threshold' },
      { id: 'TXN-005', date: '2024-12-13', type: 'Wire Transfer', amount: '$18,000', branch: 'Online', flag: 'International wire to high-risk jurisdiction' },
      { id: 'TXN-006', date: '2024-12-10', type: 'Cash Deposit', amount: '$9,300', branch: 'Chicago West', flag: 'Below CTR threshold' },
    ],
    narrative: {
      sections: [
        { title: 'Subject Information', content: 'The subject, John Smith (DOB: 03/14/1978, SSN: ***-**-4421), maintains a personal checking account (opened: 06/12/2019) at the institution. The subject is self-employed in the import/export business and resides at 1247 Oak Avenue, Suite 301, Chicago, IL 60601.' },
        { title: 'Suspicious Activity Summary', content: 'Between December 10, 2024 and December 15, 2024, the subject conducted six (6) cash deposits totaling $47,500 across three branch locations (Chicago Main, Chicago West, Chicago South). Each individual deposit was structured below the $10,000 Currency Transaction Report (CTR) threshold, ranging from $9,200 to $9,800. The deposits occurred within a concentrated 5-day period, suggesting a deliberate pattern to avoid CTR filing requirements.' },
        { title: 'Transaction Pattern Analysis', content: 'Analysis reveals a clear structuring pattern. The subject made multiple visits to different branches on the same day, each time depositing amounts just below the $10,000 CTR threshold. On December 15, two deposits of $9,500 and $9,800 were made at Chicago Main and Chicago West branches, respectively, within a 3-hour window. This pattern was repeated on December 14 with deposits of $9,200 and $9,700.' },
        { title: 'Typology Match', content: 'The observed transaction pattern is consistent with FinCEN Advisory FIN-2024-A001: "Structuring Cash Deposits to Evade CTR Reporting." Key indicators include: (1) multiple deposits at or near the $10,000 threshold, (2) use of multiple branch locations, (3) compressed timeframe, and (4) deposits inconsistent with the subject\'s stated business profile.' },
        { title: 'International Wire Activity', content: 'Of particular concern, on December 13, 2024, the subject initiated an international wire transfer of $18,000 to a high-risk jurisdiction. The stated purpose was "business supplies payment," however, the beneficiary entity could not be verified through standard due diligence channels. This wire, combined with the structured deposits, suggests the subject may be layering funds prior to international transfer.' },
        { title: 'Risk Assessment', content: 'The subject is assessed as HIGH RISK based on: (1) clear structuring behavior, (2) multiple branch usage pattern, (3) international wire to high-risk jurisdiction, (4) unverifiable beneficiary entity, and (5) transaction volume inconsistent with stated occupation. The aggregate activity exhibits hallmarks of deliberate evasion of BSA/AML reporting requirements.' },
        { title: 'Regulatory References', content: '31 U.S.C. § 5324 (Structuring), 31 CFR § 1010.314 (CTR Requirements), BSA/AML Examination Manual Section - Structuring, FinCEN Advisory FIN-2024-A001.' },
        { title: 'Recommended Actions', content: 'Based on the analysis, it is recommended that: (1) This SAR be filed with FinCEN within the regulatory timeframe, (2) Enhanced monitoring be applied to all accounts associated with the subject, (3) The case be referred for further investigation into the international wire activity, and (4) A 90-day lookback review be conducted for additional suspicious patterns.' },
      ],
      wordCount: 1847,
      completeness: 92,
    },
    g1Grading: {
      overall: 87,
      dimensions: [
        { name: 'Completeness', score: 92, detail: 'All 8 required sections present' },
        { name: 'Accuracy', score: 85, detail: 'Data points verified against source' },
        { name: 'Regulatory', score: 90, detail: 'Proper citations and references' },
        { name: 'Clarity', score: 88, detail: 'Clear, professional language' },
        { name: 'Bias Check', score: 82, detail: 'Minor demographic mention flagged' },
      ],
    },
    auditTrail: [
      { step: 1, name: 'Alert Intake', timestamp: '2024-12-15T10:30:00Z', duration: '1.2s', status: 'completed', dataPoints: 12, details: 'Ingested alert ALT-2024-0891. Source: Transaction Monitoring System. Severity: Critical. Extracted customer ID, flagged transactions, and alert metadata.' },
      { step: 2, name: 'Investigation', timestamp: '2024-12-15T10:30:02Z', duration: '3.8s', status: 'completed', dataPoints: 47, details: 'Collected customer profile (CUST-4421), KYC records, 6 flagged transactions totaling $47,500. Analyzed temporal patterns: 5-day window, 3 branches. Identified structuring pattern with 94% confidence. Cross-referenced with OFAC/SDN lists — no hits.' },
      { step: 3, name: 'Narrative Draft', timestamp: '2024-12-15T10:30:06Z', duration: '8.2s', status: 'completed', dataPoints: 8, details: 'Generated narrative using Llama 3.1 (8B). 8 sections produced. 1,847 words. Template fallback not triggered. All citations linked to source data. RAG context included 3 similar historical SARs.' },
      { step: 4, name: 'G1 Grading', timestamp: '2024-12-15T10:30:14Z', duration: '4.1s', status: 'completed', dataPoints: 5, details: 'Automated quality grading. Overall: 87/100. Completeness: 92, Accuracy: 85, Regulatory: 90, Clarity: 88, Bias: 82. One flag: minor demographic reference in Section 1 could be revised for neutrality.' },
      { step: 5, name: 'G2 Grading', timestamp: null, duration: null, status: 'pending', dataPoints: 0, details: 'Awaiting human reviewer assessment. Assigned to: Priya Sharma (Analyst).' },
    ],
  },
  {
    id: 'SAR-2024-847393',
    alertId: 'ALT-2024-0894',
    typology: 'Money Laundering',
    status: 'draft',
    priority: 'critical',
    assignedTo: 'usr-006',
    assignedName: 'Amit Reddy',
    createdAt: '2024-12-12T09:15:00Z',
    updatedAt: '2024-12-14T11:05:00Z',
    pipelineStep: 3,
    g1Score: null,
    g2Score: null,
    customer: { name: 'Global Trade Inc', id: 'CUST-7781' },
  },
  {
    id: 'SAR-2024-847394',
    alertId: 'ALT-2024-0893',
    typology: 'Smurfing',
    status: 'approved',
    priority: 'high',
    assignedTo: 'usr-004',
    assignedName: 'Priya Sharma',
    createdAt: '2024-12-13T14:00:00Z',
    updatedAt: '2024-12-15T16:30:00Z',
    pipelineStep: 5,
    g1Score: 91,
    g2Score: 88,
    customer: { name: 'Maria Rodriguez', id: 'CUST-3312' },
  },
  {
    id: 'SAR-2024-847395',
    alertId: 'ALT-2024-0896',
    typology: 'Structuring',
    status: 'filed',
    priority: 'medium',
    assignedTo: 'usr-007',
    assignedName: 'Neha Kapoor',
    createdAt: '2024-12-10T08:45:00Z',
    updatedAt: '2024-12-13T09:00:00Z',
    pipelineStep: 5,
    g1Score: 94,
    g2Score: 92,
    customer: { name: 'Apex Holdings', id: 'CUST-6634' },
  },
]

// ═══════════════════════════════════════════════════
//  DASHBOARD STATS
// ═══════════════════════════════════════════════════
export const DASHBOARD_STATS = {
  admin: {
    totalCases: 23,
    pendingReview: 8,
    criticalAlerts: 5,
    filedThisMonth: 12,
    avgProcessingTime: '4.2 hrs',
    complianceRate: '96%',
  },
  analyst: {
    myCases: 3,
    pendingAction: 2,
    completedThisWeek: 4,
    avgG1Score: 88,
  },
}

// ═══════════════════════════════════════════════════
//  ANALYTICS DATA
// ═══════════════════════════════════════════════════
export const ANALYTICS = {
  casesByStatus: [
    { name: 'Draft', value: 5, fill: '#a0a0a0' },
    { name: 'In Review', value: 8, fill: '#f59e0b' },
    { name: 'Approved', value: 6, fill: '#22c55e' },
    { name: 'Filed', value: 12, fill: '#8b5cf6' },
    { name: 'Rejected', value: 2, fill: '#ef4444' },
  ],
  casesByTypology: [
    { name: 'Structuring', count: 9 },
    { name: 'Wire Fraud', count: 7 },
    { name: 'Money Laundering', count: 5 },
    { name: 'Smurfing', count: 4 },
    { name: 'Identity Fraud', count: 3 },
    { name: 'Other', count: 2 },
  ],
  monthlyTrend: [
    { month: 'Jul', filed: 8, alerts: 22 },
    { month: 'Aug', filed: 11, alerts: 28 },
    { month: 'Sep', filed: 9, alerts: 25 },
    { month: 'Oct', filed: 14, alerts: 31 },
    { month: 'Nov', filed: 10, alerts: 27 },
    { month: 'Dec', filed: 12, alerts: 35 },
  ],
  analystPerformance: [
    { name: 'Vikram J.', score: 93, cases: 14 },
    { name: 'Priya S.', score: 91, cases: 18 },
    { name: 'Kavya N.', score: 89, cases: 16 },
    { name: 'Amit R.', score: 87, cases: 20 },
    { name: 'Neha K.', score: 84, cases: 12 },
    { name: 'Rohit D.', score: 82, cases: 15 },
  ],
}
