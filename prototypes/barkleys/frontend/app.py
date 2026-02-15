"""
Streamlit Frontend - Main App Entry Point

Multi-page Streamlit application for the SAR Narrative Generator.
Handles authentication state and sidebar navigation.
"""
import streamlit as st
import httpx
import json

# ── Page Config ──
st.set_page_config(
    page_title="SAR Narrative Generator",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE = "http://localhost:8000"


def init_session_state():
    """Initialize session state variables."""
    defaults = {
        "authenticated": False,
        "token": None,
        "user": None,
        "current_page": "Dashboard",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def api_request(method: str, endpoint: str, data: dict = None, params: dict = None) -> dict:
    """Make an authenticated API request."""
    headers = {}
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    try:
        response = httpx.request(
            method=method,
            url=f"{API_BASE}{endpoint}",
            json=data,
            params=params,
            headers=headers,
            timeout=120,
        )
        if response.status_code == 401:
            st.session_state.authenticated = False
            st.session_state.token = None
            st.error("Session expired. Please log in again.")
            st.rerun()
        return response.json()
    except httpx.ConnectError:
        st.error("⚠️ Cannot connect to the API server. Make sure it's running on localhost:8000")
        return {"error": "Connection failed"}
    except Exception as e:
        st.error(f"API Error: {str(e)}")
        return {"error": str(e)}


def login_page():
    """Login form."""
    st.markdown("""
    <div style="text-align: center; padding: 2rem 0;">
        <h1>🛡️ SAR Narrative Generator</h1>
        <p style="color: gray; font-size: 1.1rem;">
            AI-Powered Suspicious Activity Report Generation with Audit Trail
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### Login")

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter username")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                if username and password:
                    result = api_request("POST", "/api/auth/login", {
                        "username": username,
                        "password": password,
                    })
                    if "access_token" in result:
                        st.session_state.authenticated = True
                        st.session_state.token = result["access_token"]
                        st.session_state.user = {
                            "id": result["user_id"],
                            "username": result["username"],
                            "role": result["role"],
                            "full_name": result["full_name"],
                        }
                        st.success(f"Welcome, {result['full_name']}!")
                        st.rerun()
                    else:
                        st.error(result.get("detail", "Login failed"))
                else:
                    st.warning("Enter both username and password")

        st.markdown("---")
        st.markdown("**Demo Credentials:**")
        demo_creds = {
            "admin / admin123": "Full access",
            "analyst1 / analyst123": "Analyst role",
            "senior_analyst / senior123": "Senior Analyst",
            "compliance_officer / officer123": "Compliance Officer",
            "auditor / auditor123": "Auditor (read-only)",
        }
        for cred, role in demo_creds.items():
            st.markdown(f"- `{cred}` — {role}")


def sidebar():
    """Sidebar navigation and user info."""
    with st.sidebar:
        st.markdown(f"### 🛡️ SAR Generator")
        st.markdown(f"**{st.session_state.user['full_name']}**")
        st.caption(f"Role: {st.session_state.user['role'].replace('_', ' ').title()}")
        st.divider()

        pages = [
            ("📊", "Dashboard"),
            ("📝", "SAR Generator"),
            ("📁", "Case Management"),
            ("🔍", "Audit Trail"),
            ("🔔", "Alerts"),
        ]

        for icon, page in pages:
            if st.button(f"{icon} {page}", use_container_width=True,
                        type="primary" if st.session_state.current_page == page else "secondary"):
                st.session_state.current_page = page
                st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.token = None
            st.session_state.user = None
            st.rerun()


# ════════════════════════════════════════════════════════════
# PAGE: Dashboard
# ════════════════════════════════════════════════════════════

def page_dashboard():
    st.title("📊 Dashboard")

    # Fetch data
    cases = api_request("GET", "/api/cases/")
    alerts = api_request("GET", "/api/alerts/")

    if "error" in cases:
        st.warning("Could not load dashboard data. Is the API running?")
        return

    cases_list = cases if isinstance(cases, list) else []

    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Cases", len(cases_list))
    with col2:
        active = sum(1 for c in cases_list if c["status"] not in ["filed", "closed"])
        st.metric("Active Cases", active)
    with col3:
        critical = sum(1 for c in cases_list if c["priority"] == "critical")
        st.metric("Critical Priority", critical, delta=None)
    with col4:
        alert_count = alerts.get("total", 0) if isinstance(alerts, dict) else 0
        st.metric("Active Alerts", alert_count)

    st.divider()

    # Cases overview
    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.subheader("Recent Cases")
        if cases_list:
            for case in cases_list[:5]:
                severity_colors = {
                    "critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"
                }
                icon = severity_colors.get(case.get("priority", "medium"), "⚪")
                with st.expander(f"{icon} {case['case_number']} — {case['title'][:80]}"):
                    c1, c2, c3 = st.columns(3)
                    c1.write(f"**Status:** {case['status'].replace('_', ' ').title()}")
                    c2.write(f"**Priority:** {case['priority'].upper()}")
                    c3.write(f"**Narratives:** {case.get('narrative_count', 0)}")
                    if case.get("filing_deadline"):
                        st.write(f"**Filing Deadline:** {case['filing_deadline'][:10]}")
        else:
            st.info("No cases found")

    with col_right:
        st.subheader("🔔 Recent Alerts")
        if isinstance(alerts, dict) and alerts.get("alerts"):
            for alert in alerts["alerts"][:5]:
                severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
                icon = severity_icon.get(alert.get("severity", "medium"), "⚪")
                st.markdown(f"{icon} **{alert['title']}**")
                st.caption(alert["message"][:100])
                st.markdown("---")
        else:
            st.info("No active alerts")


# ════════════════════════════════════════════════════════════
# PAGE: SAR Generator
# ════════════════════════════════════════════════════════════

def page_sar_generator():
    st.title("📝 SAR Narrative Generator")

    # Get cases
    cases = api_request("GET", "/api/cases/")
    cases_list = cases if isinstance(cases, list) else []

    if not cases_list:
        st.warning("No cases available for narrative generation.")
        return

    # Case selection
    case_options = {f"{c['case_number']} — {c['title'][:60]}": c for c in cases_list}
    selected_label = st.selectbox("Select Case", options=list(case_options.keys()))
    selected_case = case_options[selected_label]

    # Display case info
    case_details = api_request("GET", f"/api/cases/{selected_case['id']}")
    if "error" not in case_details:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("### Case Details")
            st.write(f"**Case Number:** {case_details['case_number']}")
            st.write(f"**Status:** {case_details['status'].replace('_', ' ').title()}")
            st.write(f"**Priority:** {case_details.get('priority', 'N/A').upper()}")
            if case_details.get("summary"):
                st.write(f"**Summary:** {case_details['summary']}")

        with col2:
            if case_details.get("customer"):
                st.markdown("### Customer Info")
                cust = case_details["customer"]
                st.write(f"**Name:** {cust.get('name', 'N/A')}")
                st.write(f"**Risk Rating:** {cust.get('risk_rating', 'N/A').upper()}")
                st.write(f"**Occupation:** {cust.get('occupation', 'N/A')}")
                if cust.get("is_pep"):
                    st.warning("⚠️ Politically Exposed Person (PEP)")

        # Alerts
        if case_details.get("alerts"):
            st.markdown("### Linked Alerts")
            for alert in case_details["alerts"]:
                severity_colors = {"critical": "red", "high": "orange", "medium": "yellow", "low": "green"}
                color = severity_colors.get(alert.get("severity", "medium"), "gray")
                st.markdown(
                    f"- **{alert['id']}** ({alert.get('severity', 'N/A').upper()}): {alert.get('description', 'N/A')}"
                )

    st.divider()

    # Generation controls
    st.markdown("### Generate Narrative")
    col1, col2 = st.columns(2)
    with col1:
        hosting_env = st.selectbox(
            "Hosting Environment",
            ["on-premises", "aws", "azure", "multi-cloud"],
            help="Controls environment-aware prompting in the narrative"
        )
    with col2:
        st.info(f"LLM Provider: Configured in backend settings")

    if st.button("🚀 Generate SAR Narrative", type="primary", use_container_width=True):
        with st.spinner("Generating narrative... This may take 1-2 minutes with local LLMs."):
            result = api_request("POST", "/api/sar/generate", {
                "case_id": selected_case["id"],
                "hosting_environment": hosting_env,
            })

        if "error" in result or "detail" in result:
            st.error(f"Generation failed: {result.get('detail', result.get('error', 'Unknown error'))}")
        else:
            st.success(
                f"✅ Narrative generated! Version: {result.get('version', 'N/A')} | "
                f"Time: {result.get('generation_time_seconds', 0):.1f}s | "
                f"Model: {result.get('model_used', 'N/A')}"
            )

            # ── Confidence Score & Bias Report ──
            confidence = result.get("confidence")
            bias_report = result.get("bias_report")

            if confidence or bias_report:
                st.markdown("---")
                conf_col, bias_col = st.columns(2)

                with conf_col:
                    st.markdown("#### 🎯 Confidence Score")
                    if confidence:
                        score = confidence.get("overall_score", 0)
                        risk_level = confidence.get("risk_level", "unknown")
                        color = {"low": "green", "medium": "orange", "high": "red"}.get(risk_level, "gray")
                        st.markdown(
                            f"<div style='text-align:center;padding:16px;border-radius:12px;"
                            f"background:linear-gradient(135deg,#1a1a2e,#16213e);border:2px solid {color}'>"
                            f"<span style='font-size:48px;font-weight:bold;color:{color}'>"
                            f"{score:.0%}</span><br>"
                            f"<span style='color:{color};font-size:14px'>Risk: {risk_level.upper()}</span>"
                            f"</div>",
                            unsafe_allow_html=True
                        )
                        # Factor breakdown
                        factors = confidence.get("factors", {})
                        if factors:
                            with st.expander("Factor Breakdown", expanded=False):
                                for factor, val in factors.items():
                                    label = factor.replace("_", " ").title()
                                    st.progress(min(val, 1.0), text=f"{label}: {val:.0%}")
                        # Recommendations
                        recommendations = confidence.get("recommendations", [])
                        if recommendations:
                            with st.expander("⚠️ Recommendations", expanded=True):
                                for rec in recommendations:
                                    st.warning(rec)
                    else:
                        st.info("Confidence data not available")

                with bias_col:
                    st.markdown("#### 🔍 Bias Detection")
                    if bias_report:
                        is_clean = bias_report.get("is_clean", True)
                        if is_clean:
                            st.markdown(
                                "<div style='text-align:center;padding:16px;border-radius:12px;"
                                "background:linear-gradient(135deg,#1a1a2e,#16213e);border:2px solid green'>"
                                "<span style='font-size:48px'>✅</span><br>"
                                "<span style='color:green;font-size:14px'>NO BIAS DETECTED</span>"
                                "</div>",
                                unsafe_allow_html=True
                            )
                        else:
                            flags = bias_report.get("flags", [])
                            st.markdown(
                                f"<div style='text-align:center;padding:16px;border-radius:12px;"
                                f"background:linear-gradient(135deg,#1a1a2e,#16213e);border:2px solid orange'>"
                                f"<span style='font-size:48px'>⚠️</span><br>"
                                f"<span style='color:orange;font-size:14px'>"
                                f"{len(flags)} BIAS FLAG(S) FOUND</span>"
                                f"</div>",
                                unsafe_allow_html=True
                            )
                            with st.expander("Bias Flags Detail", expanded=True):
                                for flag in flags:
                                    severity = flag.get("severity", "medium")
                                    icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(severity, "⚪")
                                    st.markdown(
                                        f"{icon} **{flag.get('category', 'Unknown')}** "
                                        f"(severity: {severity})\n\n"
                                        f"> {flag.get('description', '')}\n\n"
                                        f"Suggestion: _{flag.get('suggestion', 'Review manually')}_"
                                    )
                        assessment = bias_report.get("assessment", "")
                        if assessment:
                            st.caption(f"Assessment: {assessment}")
                    else:
                        st.info("Bias scan data not available")

                st.markdown("---")

            # Display narrative
            st.markdown("### Generated Narrative")
            narrative_text = result.get("narrative_text", "")

            # Editable text area
            edited_text = st.text_area(
                "Edit the narrative below (then click Save Edits):",
                value=narrative_text,
                height=500,
                key="narrative_editor"
            )

            # Action buttons
            col1, col2, col3 = st.columns(3)

            with col1:
                if st.button("💾 Save Edits", use_container_width=True):
                    if edited_text != narrative_text:
                        edit_summary = st.text_input("Edit summary:", "Manual edits by analyst")
                        save_result = api_request("PUT", "/api/sar/edit", {
                            "narrative_id": result["narrative_id"],
                            "updated_text": edited_text,
                            "edit_summary": edit_summary or "Manual edits",
                        })
                        if "error" not in save_result:
                            st.success("Edits saved successfully!")
                        else:
                            st.error(f"Save failed: {save_result}")
                    else:
                        st.info("No changes detected")

            with col2:
                if st.button("✅ Approve Narrative", use_container_width=True):
                    approve_result = api_request("POST", "/api/sar/approve", {
                        "narrative_id": result["narrative_id"],
                        "approval_notes": "Approved via UI",
                    })
                    if "error" not in approve_result and "detail" not in approve_result:
                        st.success("Narrative approved!")
                    else:
                        st.error(f"Approval failed: {approve_result.get('detail', 'Check permissions')}")

            with col3:
                if st.button("❌ Reject / Request Revision", use_container_width=True):
                    rejection = st.text_input("Rejection reason:")
                    if rejection:
                        reject_result = api_request("POST", "/api/sar/reject", {
                            "narrative_id": result["narrative_id"],
                            "rejection_reason": rejection,
                        })
                        if "error" not in reject_result:
                            st.info("Narrative sent back for revision")

            # Show sections breakdown
            sections = result.get("sections", {})
            if sections:
                st.divider()
                st.markdown("### Narrative Sections")
                for section_name, content in sections.items():
                    with st.expander(section_name.replace("_", " ").title()):
                        st.write(content)

            # ══════ Advanced Analysis Panels ══════
            st.divider()
            st.markdown("### 🔬 Advanced Analysis")

            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "🛡️ Sanctions", "🌐 Network", "📊 Typology Intel",
                "🔒 Integrity", "📋 Filing"
            ])

            # ── Sanctions Screening ──
            with tab1:
                sanctions = result.get("sanctions_screening")
                if sanctions:
                    status = sanctions.get("overall_status", "clear")
                    status_colors = {"clear": "green", "flagged": "orange", "blocked": "red"}
                    border_color = status_colors.get(status, "gray")
                    screening_status = status.upper()
                    total_screened = sanctions.get('total_screened', 0)
                    flags_count = sanctions.get('flags_count', 0)
                    st.markdown(
                        f"<div style='padding:12px;border-radius:8px;border:2px solid "
                        f"{border_color};text-align:center'>"
                        f"<b>Screening Status: {screening_status}</b><br>"
                        f"Entities screened: {total_screened} | "
                        f"Flags: {flags_count}</div>",
                        unsafe_allow_html=True
                    )
                    for r in sanctions.get("results", []):
                        if r.get("result") != "clear":
                            with st.expander(f"⚠️ {r.get('entity_screened', 'Unknown')} — {r.get('result', '')}"):
                                for m in r.get("matches", []):
                                    st.write(f"- **{m.get('matched_name')}** (score: {m.get('score')})")
                                    st.write(f"  Source: {m.get('source')} | Programs: {', '.join(m.get('sanctions_programs', []))}")
                                for rec in r.get("recommendations", []):
                                    st.info(rec)
                else:
                    st.info("Sanctions screening data not available")

            # ── Network Analysis ──
            with tab2:
                network = result.get("network_analysis")
                if network:
                    nc1, nc2, nc3, nc4 = st.columns(4)
                    nc1.metric("Nodes", network.get("total_nodes", 0))
                    nc2.metric("Edges", network.get("total_edges", 0))
                    nc3.metric("Clusters", network.get("clusters_found", 0))
                    nc4.metric("Density", f"{network.get('network_density', 0):.0%}")

                    hubs = network.get("hubs", [])
                    if hubs:
                        st.markdown("**Hub Entities (Potential Facilitators)**")
                        for hub in hubs:
                            st.warning(f"🔵 **{hub.get('label')}** — {hub.get('degree')} connections. {hub.get('risk_assessment', '')}")

                    flows = network.get("circular_flows", [])
                    if flows:
                        st.markdown("**Circular Money Flows Detected**")
                        for flow in flows:
                            st.error(f"🔄 {flow.get('description', '')}")

                    for rec in network.get("recommendations", []):
                        st.info(rec)
                else:
                    st.info("Network analysis data not available")

            # ── Typology Intelligence ──
            with tab3:
                typol = result.get("typology_intelligence")
                if typol:
                    st.metric("Overall Risk Score", f"{typol.get('overall_risk_score', 0):.0%}")

                    known = typol.get("known_typologies", [])
                    if known:
                        st.markdown("**Matched Typologies**")
                        for t in known[:5]:
                            st.progress(min(t.get("confidence", 0), 1.0),
                                         text=f"{t.get('typology_name', 'Unknown')}: "
                                              f"{t.get('confidence', 0):.0%} confidence")

                    geo = typol.get("geographic_risks", [])
                    if geo:
                        st.markdown("**Geographic Risks**")
                        for g in geo:
                            icon = "🔴" if g.get("risk_level") == "high" else "🟡"
                            st.write(f"{icon} **{g.get('country')}** — FATF: {g.get('fatf_status', 'N/A')}, Score: {g.get('risk_score', 0):.0%}")

                    anomalies = typol.get("temporal_anomalies", [])
                    if anomalies:
                        st.markdown("**Temporal Anomalies**")
                        for a in anomalies:
                            st.warning(f"⏱️ {a.get('description', '')}")

                    narrative = typol.get("risk_narrative", "")
                    if narrative:
                        st.caption(narrative)
                else:
                    st.info("Typology intelligence data not available")

            # ── Hash Integrity ──
            with tab4:
                integrity = result.get("hash_integrity")
                if integrity:
                    chain = integrity.get("chain_summary", {})
                    verif = integrity.get("verification", {})
                    status = verif.get("status", "unknown") if verif else "unknown"
                    color = "green" if status == "valid" else "red"
                    st.markdown(
                        f"<div style='padding:12px;border-radius:8px;border:2px solid {color};text-align:center'>"
                        f"<b>Chain Status: {status.upper()}</b><br>"
                        f"Blocks: {chain.get('total_blocks', 0)} | "
                        f"Genesis: {chain.get('genesis_hash', 'N/A')} | "
                        f"Latest: {chain.get('latest_hash', 'N/A')}</div>",
                        unsafe_allow_html=True
                    )
                    if verif:
                        for detail in verif.get("details", []):
                            if "VALID" in detail:
                                st.success(detail)
                            elif "tampered" in detail.lower() or "broken" in detail.lower():
                                st.error(detail)
                else:
                    st.info("Hash integrity data not available")

            # ── Regulatory Filing ──
            with tab5:
                filing = result.get("regulatory_filing")
                if filing:
                    fc1, fc2, fc3 = st.columns(3)
                    fc1.metric("Completeness", f"{filing.get('completeness_score', 0):.0%}")
                    fc2.metric("Days Remaining", filing.get("days_remaining", "N/A"))
                    fc3.metric("Status", filing.get("status", "unknown").replace("_", " ").title())

                    if filing.get("dual_filing_required"):
                        st.warning(f"⚠️ Dual filing required: {', '.join(filing.get('dual_filing_jurisdictions', []))}")

                    fields = filing.get("fields", [])
                    missing = [f for f in fields if f.get("is_required") and not f.get("is_filled")]
                    if missing:
                        st.error(f"Missing required fields: {', '.join(f.get('field_name', '') for f in missing)}")

                    if filing.get("document_xml"):
                        with st.expander("View XML Document"):
                            st.code(filing["document_xml"], language="xml")
                    if filing.get("document_json"):
                        with st.expander("View JSON Document"):
                            st.code(filing["document_json"], language="json")
                else:
                    st.info("Filing data not available")

            # ── Explainability Summary ──
            explain = result.get("explainability")
            if explain:
                st.divider()
                st.markdown("### 🧠 Explainability Report")
                if explain.get("plain_english_summary"):
                    st.markdown(explain["plain_english_summary"])

                key_findings = explain.get("key_findings", [])
                if key_findings:
                    with st.expander("Key Findings", expanded=True):
                        for finding in key_findings:
                            st.write(f"• {finding}")

                counterfactuals = explain.get("counterfactuals", [])
                if counterfactuals:
                    with st.expander("Counterfactual Analysis (What If?)"):
                        for cf in counterfactuals:
                            st.markdown(
                                f"**If {cf.get('data_point_changed')}** changed from "
                                f"`{cf.get('original_value')}` to `{cf.get('hypothetical_value')}`:\n"
                                f"- Typology impact: {cf.get('impact_on_typology')}\n"
                                f"- Risk impact: {cf.get('impact_on_risk_score')}\n"
                                f"- SAR still filed? {'Yes' if cf.get('would_sar_still_be_filed') else 'No'}"
                            )

    # Show existing narratives
    if case_details.get("narratives"):
        st.divider()
        st.markdown("### Existing Narrative Versions")
        for narr in case_details["narratives"]:
            col1, col2, col3, col4 = st.columns(4)
            col1.write(f"**v{narr['version']}**")
            col2.write(f"Status: {narr['status']}")
            col3.write(f"Created: {narr['created_at'][:16]}")
            if col4.button("View", key=f"view_{narr['id']}"):
                full_narr = api_request("GET", f"/api/sar/narrative/{narr['id']}")
                if "error" not in full_narr:
                    st.text_area(
                        f"Narrative v{narr['version']}",
                        value=full_narr.get("narrative_text", ""),
                        height=300,
                        key=f"text_{narr['id']}"
                    )


# ════════════════════════════════════════════════════════════
# PAGE: Case Management
# ════════════════════════════════════════════════════════════

def page_case_management():
    st.title("📁 Case Management")

    # Filters
    col1, col2 = st.columns(2)
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "new", "in_review", "draft_generated", "analyst_review", "approved", "filed", "closed"]
        )
    with col2:
        priority_filter = st.selectbox(
            "Filter by Priority",
            ["All", "critical", "high", "medium", "low"]
        )

    params = {}
    if status_filter != "All":
        params["status"] = status_filter
    if priority_filter != "All":
        params["priority"] = priority_filter

    cases = api_request("GET", "/api/cases/", params=params)
    cases_list = cases if isinstance(cases, list) else []

    if not cases_list:
        st.info("No cases match the selected filters.")
        return

    # Cases table
    for case in cases_list:
        severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
        icon = severity_icon.get(case.get("priority", "medium"), "⚪")

        with st.expander(f"{icon} {case['case_number']} — {case['title'][:80]}"):
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Status", case["status"].replace("_", " ").title())
            col2.metric("Priority", case.get("priority", "N/A").upper())
            col3.metric("Narratives", case.get("narrative_count", 0))
            col4.metric("Environment", case.get("hosting_environment", "N/A"))

            if case.get("filing_deadline"):
                st.write(f"**Filing Deadline:** {case['filing_deadline'][:10]}")

            # View full case details
            if st.button("View Details", key=f"detail_{case['id']}"):
                details = api_request("GET", f"/api/cases/{case['id']}")
                if "error" not in details:
                    st.json(details)

            # View transactions
            if st.button("View Transactions", key=f"txn_{case['id']}"):
                txns = api_request("GET", f"/api/cases/{case['id']}/transactions")
                if isinstance(txns, list):
                    st.dataframe(txns, use_container_width=True)
                elif isinstance(txns, dict) and "detail" in txns:
                    st.warning(txns["detail"])


# ════════════════════════════════════════════════════════════
# PAGE: Audit Trail
# ════════════════════════════════════════════════════════════

def page_audit_trail():
    st.title("🔍 Audit Trail")

    tab1, tab2, tab3 = st.tabs(["Case Reasoning Trail", "System Audit Logs", "Domain Access"])

    with tab1:
        st.markdown("### SAR Narrative Reasoning Trail")
        st.caption("Shows step-by-step WHY the AI generated each part of the narrative")

        # Select case
        cases = api_request("GET", "/api/cases/")
        cases_list = cases if isinstance(cases, list) else []

        if cases_list:
            case_options = {f"{c['case_number']} — {c['title'][:50]}": c for c in cases_list}
            selected = st.selectbox("Select Case", list(case_options.keys()), key="audit_case")
            selected_case = case_options[selected]

            if st.button("Load Audit Trail", key="load_trail"):
                trail = api_request("GET", f"/api/audit/trail/{selected_case['id']}")

                if isinstance(trail, dict) and trail.get("trail"):
                    st.success(f"Found {trail['total_steps']} reasoning steps")

                    for entry in trail["trail"]:
                        step_icon = {
                            "data_collection": "📥",
                            "pattern_analysis": "🔬",
                            "typology_matching": "🏷️",
                            "narrative_generation": "📝",
                            "audit_reasoning": "🧠",
                        }
                        icon = step_icon.get(entry["step_name"], "📌")

                        with st.expander(
                            f"{icon} Step {entry['step_number']}: {entry['step_name'].replace('_', ' ').title()}  "
                            f"(Confidence: {entry.get('confidence_score', 'N/A')})"
                        ):
                            st.write(f"**Description:** {entry['description']}")

                            if entry.get("data_points_used"):
                                st.markdown("**Data Points Used:**")
                                for dp in entry["data_points_used"]:
                                    st.markdown(f"- `{dp.get('type', '?')}` / `{dp.get('field', '?')}` = `{dp.get('value', '?')}`")

                            if entry.get("rules_matched"):
                                st.markdown("**Rules/Patterns Matched:**")
                                for rule in entry["rules_matched"]:
                                    st.markdown(f"- {rule.get('rule', '?')} (confidence: {rule.get('confidence', '?')})")

                            if entry.get("language_justification"):
                                st.markdown(f"**Language Justification:** {entry['language_justification']}")

                            if entry.get("reasoning_trace"):
                                with st.expander("Raw Reasoning Trace"):
                                    st.text(entry["reasoning_trace"][:1000])

                            col1, col2 = st.columns(2)
                            if entry.get("input_data"):
                                with col1:
                                    st.markdown("**Input:**")
                                    st.json(entry["input_data"])
                            if entry.get("output_data"):
                                with col2:
                                    st.markdown("**Output:**")
                                    st.json(entry["output_data"])
                else:
                    st.info("No audit trail entries found. Generate a narrative first.")

    with tab2:
        st.markdown("### System Audit Logs")
        summary = api_request("GET", "/api/audit/summary")
        if isinstance(summary, dict) and "error" not in summary and "detail" not in summary:
            col1, col2 = st.columns(2)
            col1.metric("Total Audit Logs", summary.get("total_audit_logs", 0))
            col2.metric("Total Trail Entries", summary.get("total_trail_entries", 0))

            if summary.get("actions"):
                st.markdown("**Action Breakdown:**")
                for action, count in summary["actions"].items():
                    st.write(f"- {action}: **{count}**")
        else:
            detail = summary.get("detail", "") if isinstance(summary, dict) else ""
            if "permission" in str(detail).lower() or "403" in str(detail):
                st.warning("Audit trail access requires appropriate permissions (Senior Analyst, Compliance Officer, or Auditor role)")
            else:
                st.info("No audit data available yet")

    with tab3:
        st.markdown("### Domain Access Monitoring")
        st.caption("Monitor for unauthorized cross-domain data access")

        domain = st.selectbox("Select Domain", ["customer", "transaction", "case", "audit"])

        if st.button("Load Domain Logs", key="domain_logs"):
            logs = api_request("GET", f"/api/audit/domain/{domain}")
            if isinstance(logs, dict) and logs.get("logs"):
                for log in logs["logs"]:
                    st.markdown(
                        f"- **{log['action']}** by user `{log.get('user_id', 'N/A')}` "
                        f"at {log.get('created_at', 'N/A')} — {log.get('description', '')}"
                    )
            else:
                st.info(f"No access logs for domain '{domain}'")


# ════════════════════════════════════════════════════════════
# PAGE: Alerts
# ════════════════════════════════════════════════════════════

def page_alerts():
    st.title("🔔 Alerts")

    include_dismissed = st.checkbox("Show dismissed alerts")

    alerts = api_request("GET", "/api/alerts/", params={"include_dismissed": include_dismissed})

    if isinstance(alerts, dict) and alerts.get("alerts"):
        st.write(f"**{alerts['total']} alert(s)**")

        for alert in alerts["alerts"]:
            severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
            icon = severity_icon.get(alert.get("severity", "medium"), "⚪")
            read_status = "📬" if not alert.get("is_read") else "📭"

            with st.expander(f"{icon} {read_status} {alert['title']}"):
                st.write(alert["message"])
                st.caption(f"Type: {alert['type']} | Created: {alert['created_at'][:16]}")

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Mark Read", key=f"read_{alert['id']}"):
                        api_request("POST", f"/api/alerts/{alert['id']}/read")
                        st.rerun()
                with col2:
                    if st.button("Dismiss", key=f"dismiss_{alert['id']}"):
                        api_request("POST", f"/api/alerts/{alert['id']}/dismiss")
                        st.rerun()
    else:
        st.info("No active alerts")

    st.divider()
    if st.button("🔄 Check Filing Deadlines"):
        result = api_request("POST", "/api/alerts/check-deadlines", params={"days": 14})
        if isinstance(result, dict):
            st.write(f"New alerts created: {result.get('new_alerts_created', 0)}")


# ════════════════════════════════════════════════════════════
# MAIN ROUTING
# ════════════════════════════════════════════════════════════

def main():
    init_session_state()

    if not st.session_state.authenticated:
        login_page()
    else:
        sidebar()

        page_map = {
            "Dashboard": page_dashboard,
            "SAR Generator": page_sar_generator,
            "Case Management": page_case_management,
            "Audit Trail": page_audit_trail,
            "Alerts": page_alerts,
        }

        page_fn = page_map.get(st.session_state.current_page, page_dashboard)
        page_fn()


if __name__ == "__main__":
    main()
