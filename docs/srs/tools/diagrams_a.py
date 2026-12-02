"""GIKI Nexus UML diagrams 01 to 11 (context, use case, activity, DFD, class, CRC, data, object, package, state)."""

from umlkit import Diagram


def named(d: Diagram, file_name: str) -> Diagram:
    d.name_file = file_name
    return d


# ---------------------------------------------------------------------------
# 01 Context model
# ---------------------------------------------------------------------------
def d01_context():
    d = Diagram("ctx", "01 Context model", 1180, 760)
    sysb = d.box(400, 250, 360, 230, "GIKI Nexus\nacademic discovery and teammate finder", stereo="system", bold=True, fill="#FFFFFF")
    # interfaces (small shaded rectangles on the system)
    d.box(392, 300, 16, 16, "", fill="#BFBFBF")
    d.box(392, 410, 16, 16, "", fill="#BFBFBF")
    d.box(752, 300, 16, 16, "", fill="#BFBFBF")
    d.box(752, 410, 16, 16, "", fill="#BFBFBF")
    d.box(472, 242, 16, 16, "", fill="#BFBFBF")
    d.box(672, 242, 16, 16, "", fill="#BFBFBF")
    d.box(572, 472, 16, 16, "", fill="#BFBFBF")

    stu = d.actor(110, 260, "Student")
    own = d.actor(110, 390, "Project owner\n(a student)")
    cur = d.actor(110, 560, "Data curator\n(project team)")

    llm = d.box(870, 230, 260, 80, "Gemini / Groq LLM API", stereo="system")
    goo = d.box(870, 400, 260, 80, "Google Identity Services\n(optional GIKI sign-in)", stereo="system")
    web = d.box(330, 40, 230, 80, "giki.edu.pk and the\n2025 Prospectus", stereo="system")
    ch = d.box(610, 40, 230, 80, "GIKI CourseHub", stereo="system")
    host = d.box(470, 610, 220, 80, "Host machine or Docker\ncontainer (Uvicorn)", stereo="system")

    d.connect(stu, sysb, "searches, questions,\nprofile, interest requests", a_side="right", b_pt=(400, 308), size=11)
    d.connect(own, sysb, "projects, accept or\nreject, team changes", a_side="right", b_pt=(400, 418), size=11)
    d.connect(cur, sysb, "pipeline runs,\ncuration fixes", a_side="right", b_pt=(400, 470), points=[(260, 600), (330, 470)], size=11)
    d.connect(sysb, llm, "question and grounded facts\n/ written answer", a_pt=(760, 308), b_side="left", size=11, end="open", start="open")
    d.connect(sysb, goo, "credential check\n(email, domain)", a_pt=(760, 418), b_side="left", size=11, end="open", start="open")
    d.connect(web, sysb, "scraped pages and\nprospectus text (offline)", a_side="bottom", b_pt=(480, 250), size=11)
    d.connect(sysb, ch, "links to notes and\npast papers", a_pt=(680, 250), b_side="bottom", size=11)
    d.connect(sysb, host, "runs on", a_pt=(580, 480), b_side="top", size=11)

    d.note(870, 560, 270, 130, "No superordinate or peer systems in release 1.0. The LLM is optional; without a key the assistant answers from the data only. giki.edu.pk is read offline by the fetch scripts, never at request time.", size=11)
    return named(d, "01-context-model-architectural-context")


# ---------------------------------------------------------------------------
# 02 Use case
# ---------------------------------------------------------------------------
def d02_usecase():
    d = Diagram("uc", "02 Use case", 1200, 1180)
    boundary = d.box(250, 20, 690, 1140, "GIKI Nexus", valign="top", bold=True, back=True, fill="none")
    col1, col2 = 280, 620
    W, H = 290, 44
    ucs = {}
    left = [
        ("UC1", "Search the catalogue\n(F3)"), ("UC2", "Browse courses and\nprerequisites (F3)"),
        ("UC3", "Browse programs and\nroadmaps (F3)"), ("UC4", "View faculty profile and\npublications (F4)"),
        ("UC5", "Explore research areas\n(F4)"), ("UC6", "Explore the knowledge\ngraph (F13)"),
        ("UC7", "Ask the academic\nassistant (F5)"), ("UC9", "Find CourseHub\nresources (F7)"),
        ("UC10", "Save items in\nMy Space (F18)"), ("UC20", "View notifications\n(F16)"),
        ("UC21", "Sign in with GIKI\naccount (F17)"),
    ]
    right = [
        ("UC8", "Ground the answer and\nflag gaps (F6)"),
        ("UC11", "Create a teammate\nprofile (F8)"), ("UC12", "Manage own profile\n(F8, F11)"),
        ("UC13", "Post a project\n(F9)"), ("UC14", "View suggested\nmatches (F9)"),
        ("UC15", "Explain a match\n(F10)"), ("UC16", "Express interest in\na project (F11)"),
        ("UC17", "Withdraw interest\n(F11)"), ("UC18", "Respond to interest\nrequests (F11)"),
        ("UC19", "Manage team\nmembership (F11)"),
        ("UC22", "Rebuild the dataset\n(F1, F15)"), ("UC23", "Review the curation\nqueue (F15)"),
    ]
    y = 60
    for code, name in left:
        ucs[code] = d.usecase(col1, y, W, H, f"{code} {name}", size=11)
        y += 74 if code != "UC7" else 74
    y = 60
    for code, name in right:
        ucs[code] = d.usecase(col2, y, W, H, f"{code} {name}", size=11)
        y += 86

    stu = d.actor(110, 360, "Student")
    own = d.actor(110, 760, "Project owner")
    cur = d.actor(1060, 1020, "Data curator")
    llm = d.actor(1060, 470, "LLM service", stereo="system")
    goo = d.actor(110, 1010, "Google sign-in", stereo="system")

    for c in ["UC1", "UC2", "UC3", "UC4", "UC5", "UC6", "UC7", "UC9", "UC10", "UC20", "UC21"]:
        d.connect(stu, ucs[c], end="none")
    for c in ["UC11", "UC12", "UC13", "UC14", "UC16", "UC17"]:
        d.connect(stu, ucs[c], end="none", points=[(230, ucs[c].cy)] if False else None)
    for c in ["UC18", "UC19"]:
        d.connect(own, ucs[c], end="none")
    d.connect(own, stu, "", end="triangle", a_side="top", b_side="bottom")
    d.connect(cur, ucs["UC22"], end="none")
    d.connect(cur, ucs["UC23"], end="none")
    d.connect(llm, ucs["UC7"], end="none", points=[(1000, 500), (1000, 548)])
    d.connect(goo, ucs["UC21"], end="none")
    d.connect(ucs["UC7"], ucs["UC8"], "«include»", dashed=True, end="open")
    d.connect(ucs["UC14"], ucs["UC15"], "«include»", dashed=True, end="open", a_side="bottom", b_side="top")
    d.note(960, 60, 220, 120, "UC8 and UC15 have no actor: grounding and match explanations run inside GIKI Nexus, and actors sit outside the system.", size=11)
    d.note(960, 640, 220, 130, "Project owner is a student who posted a project, so it inherits every Student use case and adds UC18 and UC19.", size=11)
    return named(d, "02-use-case")


# ---------------------------------------------------------------------------
# 03 Activity with swimlanes: teammate workflow
# ---------------------------------------------------------------------------
def d03_activity():
    d = Diagram("act", "03 Teammate workflow (swimlanes)", 1180, 1180)
    lanes = [("Student (applicant)", 20, 360), ("GIKI Nexus", 380, 400), ("Project owner", 780, 380)]
    for name, x, w in lanes:
        d.lane(x, 20, w, 1140, name)
    A = lambda x, y, t, w=230: d.rbox(x, y, w, 46, t, size=11, arc=30)
    s0 = d.initial(190, 60)
    a1 = A(85, 100, "Create profile (skills,\ninterests, visibility)")
    a2 = A(465, 100, "Store profile, issue\nownership key")
    a3 = A(85, 190, "Open a project and\nview suggested matches")
    a4 = A(465, 190, "Score candidates with\nthe five matching rules")
    a5 = A(465, 270, "Show ranked suggestions\nwith reasons")
    dec1 = d.diamond(185, 360, label="")
    a6 = A(85, 430, "Express interest\n(role, message)")
    a7 = A(465, 430, "Check profile key or\nsign-in, project is open")
    a8 = A(465, 510, "Save request as PENDING,\nnotify the owner")
    a9 = A(865, 510, "Review the request")
    dec2 = d.diamond(965, 600)
    a10 = A(465, 680, "Set APPROVED, add member,\nreduce open spots")
    a11 = A(465, 760, "Share contact emails with\nboth sides, notify applicant")
    dec3 = d.diamond(565, 850)
    a12 = A(465, 930, "Close recruitment and\nnotify the owner")
    a13 = A(865, 680, "Decline")
    a14 = A(465, 1010, "Set REJECTED,\nnotify applicant")
    a15 = A(85, 600, "Withdraw while pending")
    a16 = A(465, 600, "Set WITHDRAWN,\nnotify the owner", w=230)
    end1 = d.final(970, 1100)
    end2 = d.final(190, 1100)

    c = d.connect
    c(s0, a1); c(a1, a2, a_side="right", b_side="left"); c(a2, a3, points=[(580, 170), (200, 170)], a_side="bottom", b_side="top")
    c(a3, a4, a_side="right", b_side="left"); c(a4, a5); c(a5, dec1, points=[(580, 340), (203, 340)], a_side="bottom", b_side="top")
    c(dec1, a6, "[wants to join]", a_side="bottom", b_side="top")
    c(dec1, end2, "[no match fits]", a_side="left", points=[(60, 378), (60, 1113)], b_side="left")
    c(a6, a7, a_side="right", b_side="left"); c(a7, a8)
    c(a8, a9, a_side="right", b_side="left")
    c(a8, a15, "[applicant changes\nmind]", a_side="left", points=[(400, 533), (400, 623)], b_side="right", label_pos=(330, 575))
    c(a15, a16, a_side="right", b_side="left")
    c(a16, end2, a_side="bottom", points=[(580, 650), (580, 650)] and [(520, 660), (330, 1113)], b_side="right")
    c(a9, dec2)
    c(dec2, a10, "[accept]", a_side="left", points=[(700, 618), (700, 703)], b_side="right")
    c(dec2, a13, "[decline]", a_side="bottom", b_side="top")
    c(a10, a11); c(a11, dec3)
    c(dec3, a12, "[no spots left]", a_side="bottom", b_side="top")
    c(dec3, end1, "[spots left]", a_side="right", points=[(980, 868)], b_side="top")
    c(a12, end1, a_side="right", points=[(970, 953)], b_side="top")
    c(a13, a14, a_side="bottom", points=[(980, 1033)], b_side="right")
    c(a14, end1, a_side="right", points=[(940, 1033), (940, 1113)], b_side="left")
    return named(d, "03-activity-teammate-workflow-swimlanes")


# ---------------------------------------------------------------------------
# 04 Data-flow model drawn as an activity diagram (two flows that change data)
# ---------------------------------------------------------------------------
def d04_dataflow():
    d = Diagram("dfm", "04 Data-flow model (activity form)", 1240, 900)
    d.text(20, 10, 600, 24, "Flow A: rebuilding the dataset (UC22)", bold=True, align="left")
    O = lambda x, y, t, w=170: d.box(x, y, w, 50, t, size=11)
    P = lambda x, y, t, w=170: d.rbox(x, y, w, 50, t, size=11, arc=30)
    S = lambda x, y, t, w=180: d.box(x, y, w, 50, t, stereo="datastore", size=11)
    i1 = d.initial(30, 84)
    raw = S(80, 70, "Seed dataset\n(GIKI_Nexus_dataset/out)")
    sup = S(80, 170, "supplement.json\n(fetch + build scripts)")
    p1 = P(320, 70, "Load and merge\nsupplement")
    o1 = O(320, 170, "raw records +\nfilled gaps")
    p2 = P(560, 70, "Clean and normalise\n(codes, credits, text)")
    p3 = P(560, 170, "Map units, resolve\nprerequisites, dedupe")
    o2 = O(800, 70, "cleaned entities")
    p4 = P(800, 170, "Validate and build\ncuration queue")
    st1 = S(1030, 70, "Processed datasets\n(data/processed)", w=190)
    st2 = S(1030, 170, "Curation queue\n(needs_review.json)", w=190)
    f1 = d.final(1110, 260)
    c = d.connect
    c(i1, raw, a_side="right", b_side="left")
    c(raw, p1, a_side="right", b_side="left"); c(sup, p1, a_side="right", b_side="left")
    c(p1, o1); c(o1, p2, a_side="right", points=[(520, 195), (520, 95)], b_side="left")
    c(p2, p3); c(p3, o2, a_side="right", points=[(760, 195), (760, 95)], b_side="left")
    c(o2, p4); c(p4, st1, a_side="right", points=[(1000, 195), (1000, 95)], b_side="left"); c(p4, st2, a_side="right", b_side="left")
    c(st2, f1, a_side="bottom", b_side="top")

    d.text(20, 360, 600, 24, "Flow B: answering a question (UC7, UC8)", bold=True, align="left")
    i2 = d.initial(30, 434)
    q = O(80, 420, "question +\nrecent history")
    r = P(320, 420, "Route the question\n(Orchestrator)")
    rt = O(320, 520, "question type +\ncodes + search terms")
    ac = P(560, 420, "Query courses, programs,\nprerequisites, CourseHub")
    rs = P(560, 520, "Query faculty, research\nareas, publications")
    gr = O(800, 470, "verified facts +\nmissing / uncertain")
    sy = P(800, 600, "Compose answer\n(LLM or data-only)")
    st3 = S(560, 640, "Processed datasets\nand knowledge graph", w=190)
    ans = O(1030, 600, "answer + citations\n+ CourseHub links", w=190)
    f2 = d.final(1110, 720)
    llm = d.box(800, 740, 170, 50, "LLM API", stereo="external", size=11)
    c(i2, q, a_side="right", b_side="left"); c(q, r, a_side="right", b_side="left"); c(r, rt)
    c(rt, ac, a_side="right", points=[(520, 545), (520, 445)], b_side="left")
    c(rt, rs, a_side="right", b_side="left")
    c(st3, ac, dashed=True, a_side="top", points=[(540, 640), (540, 470)], b_side="bottom", b_t=0.1)
    c(st3, rs, dashed=True, a_side="top", b_side="bottom")
    c(ac, gr, a_side="right", points=[(780, 445), (780, 480)], b_side="left", b_t=0.2)
    c(rs, gr, a_side="right", points=[(780, 545), (780, 510)], b_side="left", b_t=0.8)
    c(gr, sy); c(sy, ans, a_side="right", b_side="left"); c(ans, f2, a_side="bottom", b_side="top")
    c(sy, llm, "optional", a_side="bottom", b_side="top", dashed=True, start="open")
    d.note(80, 760, 400, 90, "Only Flow A writes the academic data. Teammate data (profiles, projects, requests, notifications) is written by the API to SQLite and is shown in Figure 7 and Figure 8.", size=11)
    return named(d, "04-data-flow-model-activity-form")


# ---------------------------------------------------------------------------
# 05 Domain model (analysis classes)
# ---------------------------------------------------------------------------
def d05_domain():
    d = Diagram("dom", "05 Domain model", 1320, 980)
    cb = d.classbox
    unit = cb(40, 40, "AcademicUnit", ["id : String", "name : String", "short : String", "type : UnitType", "description : String"])
    fac = cb(40, 300, "FacultyMember", ["id : String", "name : String", "designation : String", "status : FacultyStatus",
                                         "research_interests : String[*]", "verified : Boolean", "profile_url : URL"])
    pub = cb(40, 640, "Publication", ["id : String", "citation : String", "year : Integer [0..1]", "doi : String [0..1]", "type : PubType"])
    area = cb(400, 40, "ResearchArea", ["id : String", "label : String", "faculty_count : Integer"])
    course = cb(400, 300, "Course", ["code : String", "name : String", "credits : String [0..1]", "credit_hours : Integer [0..1]",
                                      "description : String [0..1]", "level : CourseLevel", "is_lab : Boolean"],
                ["prerequisiteChain() : Course[*]"])
    prog = cb(400, 640, "Program", ["id : String", "name : String", "level : DegreeLevel", "description : String [0..1]"])
    res = cb(760, 40, "CourseHubResource", ["id : String", "code : String", "program_name : String", "coursehub_url : URL"])
    prof = cb(760, 300, "StudentProfile", ["id : String", "display_name : String", "programme : String", "academic_year : 1..4",
                                           "technical_skills : String[*]", "visibility : Visibility", "contact_preference : ContactPref"],
              ["publicName() : String"])
    proj = cb(760, 640, "Project", ["id : String", "title : String", "required_skills : String[*]",
                                     "additional_members_needed : 0..10", "status : ProjectStatus"])
    intr = cb(1080, 640, "InterestRequest", ["id : String", "proposed_role : String [0..1]", "message : String [0..1]",
                                               "status : InterestStatus"])
    note = cb(1080, 300, "Notification", ["id : String", "kind : NotificationKind", "message : String", "is_read : Boolean"])
    for e in [
        (fac, unit, "belongs to", "1..*", "1..2", "top", "bottom"),
        (fac, pub, "authored", "1", "0..*", "bottom", "top"),
        (fac, area, "researches", "0..*", "0..*", "right", "left"),
        (course, unit, "offered by", "0..*", "1", "left", "right"),
        (prog, course, "contains", "0..*", "0..*", "top", "bottom"),
        (res, course, "links to", "0..*", "0..1", "bottom", "right"),
        (prof, proj, "owns", "1", "0..*", "bottom", "top"),
        (proj, intr, "receives", "1", "0..*", "right", "left"),
        (prof, intr, "sends", "1", "0..*", "right", "top"),
        (note, prof, "addressed to", "0..*", "1", "left", "right"),
    ]:
        a, b, lbl, ma, mb, sa, sb = e
        d.connect(a, b, lbl, end="none", a_side=sa, b_side=sb, src_label=ma, dst_label=mb)
    d.connect(course, course, "requires", end="open", a_side="right", a_t=0.3, b_side="right", b_t=0.6,
              points=[(course.x + course.w + 40, course.y + course.h * 0.3), (course.x + course.w + 40, course.y + course.h * 0.6)],
              src_label="0..*", dst_label="0..*")
    d.connect(proj, prof, "member", end="none", a_side="left", a_t=0.25, b_side="bottom", b_t=0.2,
              points=[(730, 660), (790, 620)] and [(740, 670), (740, 600), (800, 600)], src_label="0..*", dst_label="1..*")
    d.note(1080, 60, 230, 150, "Academic classes are read-only in the app and come from the data pipeline. Teammate classes are stored in SQLite. Enumerations are listed in Section 7.3.", size=11)
    return named(d, "05-class-domain-model")


# ---------------------------------------------------------------------------
# 06 Design classes (services)
# ---------------------------------------------------------------------------
def d06_design():
    d = Diagram("des", "06 Design class diagram", 1400, 1000)
    cb = d.classbox
    routes = cb(40, 40, "TeammateRoutes", ["- service : TeammateService"],
                ["+ create_profile(data) : ProfilePrivate", "+ express_interest(id, data, key) : Interest",
                 "+ respond_to_interest(id, action, key) : Interest", "+ remove_member(pid, sid, key) : Project"], stereo="router")
    svc = cb(40, 330, "TeammateService", [],
             ["+ create_profile(db, data) : StudentProfile", "+ create_project(db, data, key) : Project",
              "+ express_interest(db, pid, data, key) : Interest", "+ respond_to_interest(db, id, status, key) : Interest",
              "+ withdraw_interest(db, id, key) : Interest", "+ remove_member(db, pid, sid, key) : Project",
              "+ list_notifications(db, sid, key) : dict", "- _require_profile_ownership(p, key)",
              "- _require_project_ownership(p, key)", "- _notify(db, sid, kind, msg)"])
    match = cb(40, 720, "MatchingEngine", ["+ SKILL_WEIGHT = 35", "+ INTEREST_WEIGHT = 25", "+ ROLE_WEIGHT = 15",
                                            "+ AVAILABILITY_WEIGHT = 15", "+ EXPERIENCE_WEIGHT = 10"],
               ["+ evaluate_candidate_for_project(p, prj)", "+ evaluate_project_for_student(p, prj)"])
    auth = cb(520, 40, "AuthModule", ["- _current_user : ContextVar"],
              ["+ verify_google_credential(cred) : (email, name)", "+ issue_session_token(email, name)",
               "+ verify_session_token(token) : AuthUser", "+ user_owns_email(email) : Boolean"], stereo="module")
    err = cb(520, 330, "OwnershipError", [], [], italic=False, hide_empty=True)
    perm = cb(560, 430, "PermissionError", [], [], italic=True, hide_empty=True)
    db = cb(520, 560, "Session", ["SQLite via SQLAlchemy"], [], stereo="database")
    asst = cb(900, 40, "AcademicAssistantService", ["- llm : UnifiedLLMClient"],
              ["+ ask(question, history) : dict", "- _deterministic_grounded_response(...)", "- _synthesize_with_llm(...)"])
    orch = cb(900, 260, "Orchestrator", [], ["+ route(question, use_llm) : dict"])
    acad = cb(900, 380, "AcademicAgent", [], ["+ query(question, routing) : dict", "- _prerequisite_fact(course) : String",
                                               "- _shared_code_note(code, course) : String"])
    resa = cb(900, 520, "ResearchAgent", [], ["+ query(question, routing) : dict", "- _relevance(faculty, ...) : Integer"])
    llm = cb(900, 660, "UnifiedLLMClient", ["- provider : String"], ["+ generate(system, user, role) : LLMResult [0..1]", "+ status() : dict"])
    repo = cb(520, 720, "AcademicRepository", ["- courses, faculty, programs, ..."],
              ["+ load_datasets()", "+ get_course(code) : Course [0..1]", "+ search_academic(q, limit) : list"])
    graph = cb(900, 820, "AcademicGraphService", ["- graph : networkx.DiGraph"],
               ["+ build_graph(repo)", "+ get_course_prerequisites(code) : dict", "+ get_entity_subgraph(type, id, depth)"])
    c = d.connect
    c(routes, svc, "«use»", dashed=True, a_side="bottom", b_side="top")
    c(svc, match, "«use»", dashed=True, a_side="bottom", b_side="top")
    c(svc, auth, "«use»", dashed=True, a_side="right", a_t=0.1, points=[(470, 360), (470, 150)], b_side="left")
    c(svc, err, "«throw»", dashed=True, a_side="right", a_t=0.35, b_side="left")
    c(err, perm, end="triangle", a_side="bottom", b_side="top", a_t=0.6)
    c(svc, db, "«use»", dashed=True, a_side="right", a_t=0.8, b_side="left")
    c(asst, orch, a_side="bottom", a_t=0.2, b_side="top", b_t=0.2, src_label="1", dst_label="1")
    c(asst, acad, a_side="left", a_t=0.8, points=[(870, 160), (870, 420)], b_side="left", b_t=0.3, src_label="1", dst_label="1")
    c(asst, resa, a_side="left", a_t=0.95, points=[(860, 175), (860, 560)], b_side="left", b_t=0.3, src_label="1", dst_label="1")
    c(asst, llm, a_side="right", points=[(1300, 100), (1300, 690)], b_side="right", src_label="1", dst_label="1")
    c(acad, repo, "«use»", dashed=True, a_side="left", a_t=0.8, points=[(840, 450), (840, 760)], b_side="right")
    c(resa, repo, dashed=True, a_side="left", a_t=0.8, points=[(850, 580)], b_side="right", b_t=0.6, end="open")
    c(acad, graph, "«use»", dashed=True, a_side="right", points=[(1260, 420), (1260, 860)], b_side="right")
    c(graph, repo, "«use»", dashed=True, a_side="left", b_side="right", b_t=0.9)
    return named(d, "06-class-design-services")


# ---------------------------------------------------------------------------
# 07 CRC cards
# ---------------------------------------------------------------------------
def d07_crc():
    d = Diagram("crc", "07 CRC cards", 1200, 900)
    cards = [
        ("TeammateService", ["Create and update profiles and projects", "Check profile and project keys or sign-in",
                             "Run the interest workflow", "Add and remove team members", "Write notifications"],
         ["StudentProfile", "Project", "InterestRequest", "Notification", "MatchingEngine", "AuthModule"]),
        ("MatchingEngine", ["Score a candidate against a project", "Score a project for a student",
                            "Explain each score in words", "Skip unlisted and inactive profiles"], ["StudentProfile", "Project"]),
        ("AcademicAssistantService", ["Run the question workflow", "Merge facts from both agents",
                                      "Fall back to a data-only answer", "Return citations and links"],
         ["Orchestrator", "AcademicAgent", "ResearchAgent", "UnifiedLLMClient"]),
        ("Orchestrator", ["Classify a question as academic, research or hybrid", "Pull out course codes and search terms"],
         ["UnifiedLLMClient (only for unclear questions)"]),
        ("AcademicAgent", ["Find courses, programs, prerequisites", "Flag shared course codes and missing data",
                           "Find CourseHub links"], ["AcademicRepository", "AcademicGraphService"]),
        ("ResearchAgent", ["Find and rank faculty by topic", "Find research areas and publications",
                           "Flag unverified profiles"], ["AcademicRepository"]),
        ("DataPipeline", ["Merge the supplement", "Clean, validate and dedupe records", "Write processed data and curation queue"],
         ["Seed dataset", "supplement.json"]),
        ("AuthModule", ["Verify Google credentials on the GIKI domain", "Issue and check signed sessions",
                        "Tell services who is signed in"], ["Google Identity Services"]),
    ]
    x0, y0, w, gap = 30, 30, 270, 20
    for i, (name, resp, col) in enumerate(cards):
        col_i, row_i = i % 4, i // 4
        d.crc(x0 + col_i * (w + gap), y0 + row_i * 420, w, name, resp, col)
    return named(d, "07-crc-cards")


# ---------------------------------------------------------------------------
# 08 Data model: class diagram used as a semantic data model (SQLite + datasets)
# ---------------------------------------------------------------------------
def d08_datamodel():
    d = Diagram("dm", "08 Data model", 1320, 900)
    cb = d.classbox
    d.text(20, 10, 640, 24, "Teammate data (SQLite, data/teammates.db)", bold=True, align="left")
    sp = cb(30, 50, "student_profiles", ["id : String {PK}", "display_name : String {length <= 100}", "email : String",
                                         "programme : String", "academic_year : Integer {1..4}", "technical_skills : JSON",
                                         "visibility : Enum", "contact_preference : Enum", "is_active : Boolean",
                                         "ownership_key : String {hidden}", "created_at, updated_at : DateTime"], hide_empty=True)
    pj = cb(360, 50, "projects", ["id : String {PK}", "owner_id : String {FK student_profiles.id}", "title : String {length <= 150}",
                                   "description : Text", "required_skills : JSON", "additional_members_needed : Integer {0..10}",
                                   "status : Enum", "ownership_key : String {hidden}"], hide_empty=True)
    pm = cb(360, 330, "project_members", ["id : Integer {PK}", "project_id : String {FK}", "profile_id : String {FK}",
                                          "role : String", "joined_at : DateTime"], hide_empty=True)
    pi = cb(30, 420, "project_interests", ["id : String {PK}", "project_id : String {FK}", "profile_id : String {FK}",
                                           "proposed_role : String", "message : Text", "status : Enum"], hide_empty=True)
    nt = cb(30, 640, "notifications", ["id : String {PK}", "profile_id : String {FK}", "kind : Enum", "message : Text",
                                       "project_id, interest_id : String {FK} [0..1]", "is_read : Boolean"], hide_empty=True)
    c = d.connect
    c(sp, pj, "owns", end="none", a_side="right", a_t=0.15, b_side="left", b_t=0.15, src_label="1", dst_label="0..*")
    c(pj, pm, "", start="filled_diamond", end="none", a_side="bottom", b_side="top", src_label="1", dst_label="1..*")
    c(sp, pm, "member", end="none", a_side="right", a_t=0.8, b_side="left", b_t=0.5, src_label="1", dst_label="0..*")
    c(pj, pi, "", start="filled_diamond", end="none", a_side="left", a_t=0.9, points=[(320, 290), (320, 460)], b_side="right", b_t=0.2,
      src_label="1", dst_label="0..*")
    c(sp, pi, "sends", end="none", a_side="bottom", a_t=0.3, b_side="top", b_t=0.3, src_label="1", dst_label="0..*")
    c(sp, nt, "", start="filled_diamond", end="none", a_side="left", a_t=0.9, points=[(15, 300), (15, 680)], b_side="left", b_t=0.2,
      src_label="1", dst_label="0..*")

    d.text(720, 10, 600, 24, "Academic data (JSON files, data/processed)", bold=True, align="left")
    un = cb(720, 50, "units.json", ["id : String {PK}", "name, short, type : String", "parent : String [0..1]", "description, website"], hide_empty=True)
    fa = cb(1010, 50, "faculty.json", ["id : String {PK}", "name, designation", "units : String[*] {FK}", "research_interests",
                                       "verified : Boolean", "provenance"], hide_empty=True)
    co = cb(720, 300, "courses.json", ["code : String {PK, unique}", "name, credits, level", "unit : String {FK}",
                                       "prerequisites : String[*]", "description_source"], hide_empty=True)
    pr = cb(1010, 300, "programs.json", ["id : String {PK}", "name, level : String", "unit : String {FK}", "description"], hide_empty=True)
    pb = cb(1010, 520, "publications.json", ["id : String {PK}", "faculty_id : String {FK}", "citation : String", "year, doi"], hide_empty=True)
    ra = cb(720, 520, "research_areas.json", ["id : String {PK}", "label : String", "faculty_ids : String[*] {FK}"], hide_empty=True)
    chr_ = cb(720, 700, "coursehub_resources.json", ["id : String {PK}", "nexus_course_code : String {FK} [0..1]", "coursehub_url : URL"], hide_empty=True)
    c(fa, un, "belongs to", end="none", a_side="left", b_side="right", src_label="1..*", dst_label="1..2")
    c(co, un, "offered by", end="none", a_side="top", b_side="bottom", src_label="0..*", dst_label="1")
    c(pr, co, "contains", end="none", a_side="left", b_side="right", src_label="0..*", dst_label="0..*")
    c(pb, fa, "authored by", end="none", a_side="top", points=[(1250, 500), (1250, 250)], b_side="bottom", b_t=0.7, src_label="0..*", dst_label="1")
    c(ra, fa, "researched by", end="none", a_side="right", a_t=0.3, points=[(980, 550), (980, 230)], b_side="left", b_t=0.9, src_label="0..*", dst_label="0..*")
    c(chr_, co, "links to", end="none", a_side="top", points=[(700, 700), (700, 380)], b_side="left", src_label="0..*", dst_label="0..1")
    return named(d, "08-data-model-stores")


# ---------------------------------------------------------------------------
# 09 Object diagram: a project after one approval
# ---------------------------------------------------------------------------
def d09_object():
    d = Diagram("obj", "09 Project after one approval", 1100, 640)
    cb = lambda x, y, n, slots: d.classbox(x, y, n, slots, [], underline=True, hide_empty=True)
    owner = cb(40, 40, "s1 : StudentProfile", ["display_name = \"Zainab Rehman\"", "programme = \"BS Cyber Security\"",
                                                 "visibility = PUBLIC", "contact_preference = UPON_REQUEST"])
    appl = cb(40, 330, "s2 : StudentProfile", ["display_name = \"Sara Ahmed\"", "programme = \"BS Software Engineering\"",
                                                 "technical_skills = [TypeScript, Node.js]"])
    p = cb(430, 40, "p1 : Project", ["title = \"Credential Verification Vault\"", "required_skills = [Python, TypeScript]",
                                     "additional_members_needed = 1", "status = OPEN"])
    m1 = cb(430, 270, "m1 : ProjectMember", ["role = \"Project Lead\""])
    m2 = cb(430, 400, "m2 : ProjectMember", ["role = \"Full-Stack Dev\""])
    i1 = cb(800, 270, "i1 : InterestRequest", ["proposed_role = \"Full-Stack Dev\"", "status = APPROVED"])
    n1 = cb(800, 450, "n1 : Notification", ["kind = INTEREST_APPROVED", "is_read = false"])
    c = d.connect
    c(owner, p, "owns", end="none", a_side="right", b_side="left")
    c(p, m1, end="none", a_side="bottom", b_side="top")
    c(m1, m2, end="none", a_side="bottom", b_side="top", a_t=0.2, b_t=0.2) if False else None
    c(p, m2, end="none", a_side="left", a_t=0.9, points=[(400, 140), (400, 430)], b_side="left")
    c(owner, m1, end="none", a_side="bottom", a_t=0.8, points=[(270, 300)], b_side="left")
    c(appl, m2, end="none", a_side="right", b_side="left", b_t=0.7)
    c(i1, p, end="none", a_side="top", points=[(900, 80)], b_side="right")
    c(appl, i1, end="none", a_side="right", a_t=0.2, points=[(380, 360), (380, 520), (760, 520), (760, 300)], b_side="left") if False else c(appl, i1, end="none", a_side="bottom", points=[(140, 560), (780, 560), (780, 320)], b_side="left", b_t=0.8)
    c(n1, appl, end="none", a_side="bottom", points=[(900, 590), (100, 590)], b_side="bottom", b_t=0.3)
    d.note(800, 40, 260, 160, "Snapshot right after the owner approves i1: s2 is now a member (m2), open spots fell from 2 to 1, and both sides can see each other's email because i1 is APPROVED.", size=11)
    return named(d, "09-object-project-after-approval")


# ---------------------------------------------------------------------------
# 10 Analysis packages
# ---------------------------------------------------------------------------
def d10_packages():
    d = Diagram("pkg", "10 Analysis packages", 1180, 760)
    p_ui = d.package(40, 40, 330, 220, "Frontend (React)", "+ Pages (catalogue, teammates, assistant)\n+ Contexts (Auth, Saved)\n+ API client\n- Components (layout, ui)")
    p_api = d.package(430, 40, 320, 220, "API routes", "+ academic\n+ teammates\n+ assistant\n+ auth")
    p_core = d.package(810, 40, 330, 220, "Core", "+ config\n+ auth (sessions, Google)\n+ rate limiting")
    p_svc = d.package(430, 320, 320, 200, "Services", "+ TeammateService\n+ MatchingEngine\n+ AcademicAssistantService\n- UnifiedLLMClient")
    p_dom = d.package(40, 320, 330, 200, "Domain models", "+ StudentProfile, Project\n+ InterestRequest, Notification\n+ Pydantic schemas")
    p_data = d.package(810, 320, 330, 200, "Academic data", "+ AcademicRepository\n+ AcademicGraphService\n- JSON datasets")
    p_pipe = d.package(430, 570, 320, 160, "Data processing", "+ DataPipeline\n+ cleaner, validator\n+ supplement merge")
    c = d.connect
    c(p_ui, p_api, "«access» HTTP", dashed=True, a_side="right", b_side="left")
    c(p_api, p_core, "«import»", dashed=True, a_side="right", b_side="left")
    c(p_api, p_svc, "«import»", dashed=True, a_side="bottom", b_side="top")
    c(p_svc, p_dom, "«import»", dashed=True, a_side="left", b_side="right")
    c(p_svc, p_data, "«import»", dashed=True, a_side="right", b_side="left")
    c(p_svc, p_core, "«import»", dashed=True, a_side="right", a_t=0.1, points=[(975, 340)] and [(780, 330), (780, 280), (975, 280)], b_side="bottom")
    c(p_pipe, p_data, "«import»", dashed=True, a_side="right", points=[(975, 650)], b_side="bottom")
    return named(d, "10-package-analysis-packages")


# ---------------------------------------------------------------------------
# 11 State machine: interest request
# ---------------------------------------------------------------------------
def d11_state():
    d = Diagram("st", "11 Interest request status", 1120, 640)
    S = lambda x, y, name, act: d.add("rounded", x, y, 230, 70, f"{name}\n{act}", bold=True, size=11, arc=20)
    s0 = d.initial(60, 254)
    pend = S(160, 230, "PENDING", "entry / notify project owner")
    appr = S(560, 60, "APPROVED", "entry / add member, share emails, notify applicant")
    rej = S(560, 230, "REJECTED", "entry / notify applicant")
    wd = S(560, 400, "WITHDRAWN", "entry / notify project owner")
    c = d.connect
    c(s0, pend, "express interest [project OPEN,\napplicant key or sign-in]", a_side="right", b_side="left", label_pos=(110, 200))
    c(pend, appr, "approve [project key or\nowner sign-in, spots > 0]", a_side="right", a_t=0.2, points=[(470, 244), (470, 95)], b_side="left")
    c(pend, rej, "reject [project key or\nowner sign-in]", a_side="right", b_side="left")
    c(pend, wd, "withdraw [applicant key\nor sign-in]", a_side="right", a_t=0.8, points=[(470, 286), (470, 435)], b_side="left")
    d.note(840, 60, 260, 150, "No final state. A rejected or withdrawn applicant can send a new request, which starts a new PENDING record. Any other event in a state is refused with 400 (or 403 for a wrong key).", size=11)
    d.note(840, 260, 260, 150, "When APPROVED drops open spots to 0 the project itself moves OPEN → CLOSED and the owner is notified (PROJECT_FILLED).", size=11)
    return named(d, "11-state-machine-interest-request")


ALL_A = [d01_context, d02_usecase, d03_activity, d04_dataflow, d05_domain, d06_design, d07_crc, d08_datamodel,
         d09_object, d10_packages, d11_state]
