"""
Official GIKI Final Year Design Project (FYDP / FYP) Handbook Rules & Compliance Engine.

Grounded directly in:
  Faculty of Computer Sciences and Engineering (FCSE), GIK Institute
  Final Year Design Project Handbook (2023-2024)
"""

from typing import Any, Dict, List, Optional


CEP_ATTRIBUTES: List[str] = [
    "Wide-ranging or conflicting technical, computing, or engineering issues",
    "No obvious solution; requires abstract thinking and originality in analysis",
    "Involves infrequently encountered issues",
    "Outside problems encompassed by standards and codes of practice",
    "Diverse groups of stakeholders with widely varying needs",
    "High-level problem including many component parts or sub-problems",
]

UN_SDGS: List[Dict[str, Any]] = [
    {"id": 1, "label": "SDG 1: No Poverty"},
    {"id": 2, "label": "SDG 2: Zero Hunger"},
    {"id": 3, "label": "SDG 3: Good Health and Wellbeing"},
    {"id": 4, "label": "SDG 4: Quality Education"},
    {"id": 5, "label": "SDG 5: Gender Equality"},
    {"id": 6, "label": "SDG 6: Clean Water and Sanitation"},
    {"id": 7, "label": "SDG 7: Affordable and Clean Energy"},
    {"id": 8, "label": "SDG 8: Decent Work and Economic Growth"},
    {"id": 9, "label": "SDG 9: Industry, Innovation, and Infrastructure"},
    {"id": 10, "label": "SDG 10: Reduced Inequalities"},
    {"id": 11, "label": "SDG 11: Sustainable Cities and Communities"},
    {"id": 12, "label": "SDG 12: Responsible Consumption and Production"},
    {"id": 13, "label": "SDG 13: Climate Action"},
    {"id": 14, "label": "SDG 14: Life Below Water"},
    {"id": 15, "label": "SDG 15: Life on Land"},
    {"id": 16, "label": "SDG 16: Peace, Justice, and Strong Institutions"},
    {"id": 17, "label": "SDG 17: Partnerships for the Goals"},
]

FYP_STAGES: List[str] = [
    "Forming Team & Supervisor",
    "Presentation 1: Title Defense",
    "Presentation 2: Project Specification & Design",
    "Presentation 3: Prototype & Poster",
    "Presentation 4: Final Defense & Report",
]

FYP_HANDBOOK_RULES: Dict[str, Any] = {
    "source": "GIKI FCSE Final Year Design Project Handbook (2023-2024)",
    "credit_hours": 6,
    "semesters": "7th and 8th semesters (registered within first two weeks of 6th semester)",
    "registration_office": "PA to Dean FCSE office (Annex A: FYP Registration Form)",
    "team_size": {
        "standard_max": 3,
        "absolute_max": 4,
        "fourth_member_rule": "A 4th member requires prior approval from the FYP Coordinator (Annex A).",
    },
    "plagiarism_max_similarity_pct": 19,
    "plagiarism_rule": "Submitted FYP reports are checked for plagiarism by the FYP coordinator; similarity index must be strictly less than 19% (HEC guidelines).",
    "presentation_timing": {
        "presentation_minutes": 15,
        "uninterrupted_minutes": 10,
        "qa_minutes": 10,
        "supervisor_clarification_minutes": 2,
    },
    "assessments": [
        {
            "stage": "Presentation 1",
            "title": "Title Defense",
            "deliverable": "FYP Registration / Proposal Form (Annex A)",
            "weight_pct": 5,
            "marks": 25,
            "plos": ["PLO 1", "PLO 2", "PLO 8", "PLO 12"],
        },
        {
            "stage": "Presentation 2",
            "title": "Project Specification and Design",
            "deliverable": "Project Specification Document (SRS)",
            "weight_pct": 15,
            "marks": 30,
            "plos": ["PLO 3", "PLO 4"],
        },
        {
            "stage": "Presentation 3",
            "title": "Prototype and Poster Presentation",
            "deliverable": "Working Prototype & Printed Poster (34\" x 46\")",
            "weight_pct": 25,
            "marks": 30,
            "plos": ["PLO 5", "PLO 10", "PLO 11"],
        },
        {
            "stage": "Presentation 4",
            "title": "Final Defense",
            "deliverable": "Fully functional / complete project (+ hardware if any)",
            "weight_pct": 35,
            "marks": 20,
            "plos": ["PLO 10", "PLO 11"],
        },
        {
            "stage": "Report Evaluation",
            "title": "Project Report Evaluation",
            "deliverable": "6-chapter Final Project Report (< 19% similarity)",
            "weight_pct": 10,
            "marks": 10,
            "plos": ["PLO 8"],
        },
        {
            "stage": "Individual Assessment",
            "title": "Individual Assessment",
            "deliverable": "Participation, role justification, and compatibility with members",
            "weight_pct": 10,
            "marks": 10,
            "plos": ["PLO 9"],
        },
    ],
    "evaluator_weights": {
        "supervisor_pct": 25,
        "co_supervisor_pct": 15,
        "panel_remainder_with_cosup_pct": 60,
        "panel_remainder_without_cosup_pct": 75,
    },
    "idfyp_policies": [
        "Prospective participants must secure endorsements from relevant Deans or Heads of Departments.",
        "Primary supervision is undertaken by the faculty member who proposes the project topic.",
        "Faculty members from other enrolled disciplines may serve as co-supervisors.",
        "Assessment is conducted by the hosting faculty/program (aligned with 12 PLOs), with 50% contribution from both primary supervisor and co-supervisor.",
    ],
    "poster_guidelines": [
        "Board size: 34\" x 46\" display board.",
        "Header: GIK logo, Institute name, department name, and project title.",
        "Footer: Name of supervisors and list of group members (Reg. No. and names).",
        "Content: Less text and more pictorial representation (diagrams, architecture, technology logos).",
    ],
    "cep_attributes": CEP_ATTRIBUTES,
    "sdgs": UN_SDGS,
    "fyp_stages": FYP_STAGES,
}


def validate_fyp_team_capacity(
    current_member_count: int,
    additional_members_needed: int,
    details: Optional[Dict[str, Any]],
) -> None:
    """
    Enforce GIKI FYP Handbook (Annex A) group size limits:
      - Standard maximum: 3 members
      - 4th member permitted only with prior FYP Coordinator approval
      - Never more than 4 members
    Raises ValueError if violated.
    """
    info = details or {}
    fourth_approved = bool(info.get("fourth_member_approved"))
    planned_total = max(current_member_count, 1) + max(0, int(additional_members_needed))

    if current_member_count > 4 or planned_total > 4:
        raise ValueError(
            "Per GIKI FYP Handbook (Annex A), an FYP group cannot exceed 4 members total "
            f"(current + open spots = {planned_total})."
        )
    if (current_member_count == 4 or planned_total == 4) and not fourth_approved:
        raise ValueError(
            "Per GIKI FYP Handbook (Annex A), adding a 4th member to an FYP group requires "
            "prior approval from the FYP Coordinator. Enable coordinator approval or keep the team to 3 members."
        )


def evaluate_fyp_compliance(
    current_member_count: int,
    additional_members_needed: int,
    details: Optional[Dict[str, Any]],
    member_years: Optional[List[int]] = None,
    member_programmes: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Return a live compliance checklist for an FYP project against GIKI FYP Handbook rules.
    """
    info = details or {}
    planned_total = max(current_member_count, 1) + max(0, int(additional_members_needed))
    fourth_approved = bool(info.get("fourth_member_approved"))
    is_idfyp = bool(info.get("is_idfyp"))
    supervisor = (info.get("supervisor_name") or "").strip()
    co_supervisor = (info.get("co_supervisor_name") or "").strip()
    cep_list = [c for c in (info.get("cep_attributes") or []) if isinstance(c, str) and c.strip()]
    sdg_list = [s for s in (info.get("sdg_goals") or []) if isinstance(s, str) and s.strip()]
    hosting_unit = (info.get("hosting_unit") or "").strip()

    checks: List[Dict[str, str]] = []

    # 1. Team size check
    if planned_total <= 3:
        checks.append({
            "key": "team_size",
            "label": "Group Size (Max 3 standard / 4 with coordinator approval)",
            "status": "pass",
            "detail": f"{current_member_count} joined + {additional_members_needed} open ({planned_total} planned total, within standard 3-member cap).",
        })
    elif planned_total == 4 and fourth_approved:
        checks.append({
            "key": "team_size",
            "label": "Group Size (4th Member Approval)",
            "status": "pass",
            "detail": "4 members planned with prior FYP Coordinator approval noted (Annex A).",
        })
    else:
        checks.append({
            "key": "team_size",
            "label": "Group Size Limit",
            "status": "fail",
            "detail": f"{planned_total} planned members exceeds standard 3-member cap without FYP Coordinator approval.",
        })

    # 2. Supervisor check
    if supervisor:
        sup_detail = f"Supervisor: {supervisor}"
        if co_supervisor:
            sup_detail += f" · Co-supervisor: {co_supervisor}"
        checks.append({
            "key": "supervisor",
            "label": "Faculty Supervisor",
            "status": "pass",
            "detail": sup_detail,
        })
    else:
        checks.append({
            "key": "supervisor",
            "label": "Faculty Supervisor",
            "status": "warn",
            "detail": "No supervisor assigned yet. Finalize a faculty supervisor before 6th-semester registration.",
        })

    # 3. IDFYP cross-department / co-supervisor check
    if is_idfyp:
        distinct_progs = {p.strip().lower() for p in (member_programmes or []) if p}
        if co_supervisor:
            checks.append({
                "key": "idfyp",
                "label": "Inter-Disciplinary FYP (IDFYP)",
                "status": "pass",
                "detail": (
                    f"IDFYP active (hosting unit: {hosting_unit or 'TBD'}, co-supervisor: {co_supervisor}). "
                    "Remember Dean/HoD endorsements & 50% primary/co-supervisor assessment weight."
                ),
            })
        else:
            checks.append({
                "key": "idfyp",
                "label": "Inter-Disciplinary FYP (IDFYP)",
                "status": "warn",
                "detail": (
                    f"IDFYP marked ({len(distinct_progs)} programme(s) represented) — add a co-supervisor from the "
                    "partnering discipline and secure Dean/HoD endorsements."
                ),
            })

    # 4. CEP attribute check
    if cep_list:
        checks.append({
            "key": "cep",
            "label": "Complex Engineering/Computing Problem (CEP)",
            "status": "pass",
            "detail": f"{len(cep_list)} CEP attribute(s) mapped for Title Defense (Annex A / PLO 1-2).",
        })
    else:
        checks.append({
            "key": "cep",
            "label": "Complex Engineering/Computing Problem (CEP)",
            "status": "warn",
            "detail": "Select at least 1 CEP attribute required for FYP registration & Title Defense.",
        })

    # 5. UN SDG mapping check
    if sdg_list:
        checks.append({
            "key": "sdg",
            "label": "UN SDG Alignment",
            "status": "pass",
            "detail": f"Mapped to {len(sdg_list)} UN SDG(s): {', '.join(sdg_list[:3])}{'…' if len(sdg_list) > 3 else ''}.",
        })
    else:
        checks.append({
            "key": "sdg",
            "label": "UN SDG Alignment",
            "status": "warn",
            "detail": "Map relevant UN SDGs (Annex A) to address societal/environmental impact.",
        })

    # 6. Academic year eligibility check (6th sem = Year 3, 7th/8th = Year 4)
    years = [y for y in (member_years or []) if isinstance(y, int)]
    junior_members = [y for y in years if y < 3]
    if junior_members:
        checks.append({
            "key": "eligibility",
            "label": "Academic Year Eligibility",
            "status": "warn",
            "detail": "FYP registration occurs in 6th semester (Year 3) for 7th–8th semester execution (Year 4). Team includes Year 1–2 student(s).",
        })
    elif years:
        checks.append({
            "key": "eligibility",
            "label": "Academic Year Eligibility",
            "status": "pass",
            "detail": "Team members meet senior-year (Year 3/4) FYP registration eligibility.",
        })

    has_fail = any(c["status"] == "fail" for c in checks)
    has_warn = any(c["status"] == "warn" for c in checks)
    overall = "non_compliant" if has_fail else ("needs_attention" if has_warn else "compliant")

    return {
        "overall_status": overall,
        "planned_team_size": planned_total,
        "max_team_size": 4 if fourth_approved else 3,
        "checks": checks,
    }
