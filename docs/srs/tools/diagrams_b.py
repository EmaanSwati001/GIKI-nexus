"""GIKI Nexus UML diagrams 12 to 26."""

from umlkit import Diagram
from diagrams_a import named


def sequence(did, name, file_name, parts, msgs, width=None, frame=None, notes=()):
    """parts: list of labels. msgs: (from, to, label, kind) with kind call|ret|self|async."""
    gap = 190
    width = width or 60 + gap * len(parts)
    height = 120 + 38 * len(msgs) + 120
    d = Diagram(did, name, width, height)
    lls = []
    for i, p in enumerate(parts):
        x = 30 + i * gap
        lls.append(d.lifeline(x, 20, 160, 46, height - 40, p, underline=False))
    y = 100
    ys = []
    for f, t, label, kind in msgs:
        a, b = lls[f], lls[t]
        if kind == "self":
            d.connect(a, a, label, a_pt=(a.cx, y), b_pt=(a.cx, y + 16), points=[(a.cx + 40, y), (a.cx + 40, y + 16)],
                      end="filled", label_pos=(a.cx + 90, y - 2), size=11)
            y += 16
        else:
            end = "filled" if kind == "call" else "open"
            d.connect(a, b, label, a_pt=(a.cx, y), b_pt=(b.cx, y), end=end, dashed=(kind == "ret"),
                      label_pos=((a.cx + b.cx) / 2, y - 9), size=11)
        ys.append(y)
        y += 38
    if frame:
        tag, guard, i0, i1, split = frame[:5]
        x0 = lls[frame[5]].x - 10 if len(frame) > 5 else 20
        f = d.frame(x0, ys[i0] - 46, width - x0 - 20, ys[i1] - ys[i0] + 62, tag, guard=guard)
        if split is not None:
            d.hline(x0, ys[split] - 18, width - x0 - 20)
    for (nx, ny, nw, nh, txt) in notes:
        d.note(nx, ny, nw, nh, txt, size=11)
    return named(d, file_name)


def d12_seq_ask():
    parts = ["student : Student", "ui : AssistantPage", "api : /assistant/ask", "svc : AssistantService",
             "orch : Orchestrator", "agents : Academic/\nResearchAgent", "llm : LLMClient"]
    msgs = [
        (0, 1, "type question, press Ask", "call"),
        (1, 2, "POST {question, history}", "call"),
        (2, 3, "ask(question, history)", "call"),
        (3, 4, "route(question)", "call"),
        (4, 3, "type, codes, search terms", "ret"),
        (3, 5, "query(question, routing)", "call"),
        (5, 5, "prerequisite facts, shared-code notes, rank faculty", "self"),
        (5, 3, "verified facts, missing or uncertain", "ret"),
        (3, 6, "generate(system, grounded context)", "call"),
        (6, 3, "answer text or nothing", "ret"),
        (3, 3, "data-only answer if no LLM result", "self"),
        (3, 2, "answer, citations, CourseHub links", "ret"),
        (2, 1, "200 JSON", "ret"),
        (1, 0, "rendered answer with links", "ret"),
    ]
    return sequence("s12", "12 Ask the assistant (UC7, UC8)", "12-sequence-ask-assistant-uc7-uc8", parts, msgs,
                    frame=("opt", "LLM key configured", 8, 9, None, 3),
                    notes=[(1140, 640, 250, 70, "Agents run by question type: academic, research or both (hybrid).")])


def d13_seq_profile_project():
    parts = ["student : Student", "ui : Create pages", "api : /teammates", "svc : TeammateService", "db : SQLite"]
    msgs = [
        (0, 1, "fill profile form, Publish Profile", "call"),
        (1, 2, "POST /profiles", "call"),
        (2, 3, "create_profile(data)", "call"),
        (3, 4, "insert student_profiles", "call"),
        (3, 2, "profile + ownership key", "ret"),
        (2, 1, "201 profile, key shown once", "ret"),
        (1, 1, "save key in this browser", "self"),
        (0, 1, "fill project form, Publish Project", "call"),
        (1, 2, "POST /projects + X-Ownership-Key", "call"),
        (2, 3, "create_project(data, key)", "call"),
        (3, 3, "check owner profile key or sign-in", "self"),
        (3, 4, "insert projects + lead member", "call"),
        (3, 2, "project + project key", "ret"),
        (2, 1, "201 project", "ret"),
    ]
    return sequence("s13", "13 Create profile and post project (UC11, UC13)", "13-sequence-create-profile-and-project-uc11-uc13",
                    parts, msgs, notes=[(780, 590, 200, 80, "Wrong or missing key: 403, nothing saved.")])


def d14_seq_interest():
    parts = ["applicant : Student", "api : /teammates", "svc : TeammateService", "db : SQLite", "owner : Project owner"]
    msgs = [
        (0, 1, "POST /projects/{id}/interest + key", "call"),
        (1, 2, "express_interest(pid, data, key)", "call"),
        (2, 2, "check key, project OPEN, not member", "self"),
        (2, 3, "insert PENDING + notification", "call"),
        (2, 1, "interest", "ret"),
        (1, 0, "201, email hidden", "ret"),
        (4, 1, "POST /interests/{id}/respond APPROVED", "call"),
        (1, 2, "respond_to_interest(id, APPROVED, key)", "call"),
        (2, 2, "check project key, still PENDING", "self"),
        (2, 3, "add member, spots - 1, notify", "call"),
        (2, 3, "close project + notify owner", "call"),
        (2, 1, "interest (APPROVED)", "ret"),
        (1, 4, "200 with applicant email", "ret"),
    ]
    return sequence("s14", "14 Express interest and respond (UC16, UC18)", "14-sequence-express-interest-and-respond-uc16-uc18",
                    parts, msgs, frame=("opt", "no spots left", 10, 10, None, 2))


def d15_seq_matches():
    parts = ["owner : Student", "ui : ProjectDetailPage", "api : /teammates", "svc : TeammateService", "match : MatchingEngine"]
    msgs = [
        (0, 1, "open project", "call"),
        (1, 2, "GET /projects/{id}/recommendations", "call"),
        (2, 3, "recommend_candidates_for_project(id)", "call"),
        (3, 3, "load active, listed profiles", "self"),
        (3, 4, "evaluate_candidate_for_project(p, prj)", "call"),
        (4, 4, "skills 35 + interests 25 + role 15 +\navailability 15 + experience 10", "self"),
        (4, 3, "score, breakdown, explanation", "ret"),
        (3, 3, "sort by score, keep top N", "self"),
        (3, 2, "recommendations", "ret"),
        (2, 1, "200 list (no emails, no keys)", "ret"),
        (1, 0, "ranked rows with reasons", "ret"),
    ]
    return sequence("s15", "15 View suggested matches (UC14, UC15)", "15-sequence-view-matches-uc14-uc15", parts, msgs,
                    frame=("loop", "for each candidate", 4, 6, None, 3))


def d16_seq_signin():
    parts = ["student : Student", "ui : GikiSignIn", "google : Google\nIdentity Services", "api : /auth/google", "auth : AuthModule"]
    msgs = [
        (0, 1, "press Sign in", "call"),
        (1, 2, "open Google sign-in", "call"),
        (2, 1, "ID token (credential)", "ret"),
        (1, 3, "POST {credential}", "call"),
        (3, 4, "verify_google_credential(cred)", "call"),
        (4, 2, "tokeninfo check", "call"),
        (2, 4, "aud, iss, email, hd", "ret"),
        (4, 4, "require verified @giki.edu.pk", "self"),
        (3, 4, "issue_session_token(email)", "call"),
        (4, 3, "signed token (7 days)", "ret"),
        (3, 1, "200 token", "ret"),
        (1, 1, "store token, load my profiles", "self"),
    ]
    return sequence("s16", "16 Sign in with GIKI account (UC21)", "16-sequence-sign-in-uc21", parts, msgs,
                    notes=[(780, 560, 200, 90, "Wrong domain, other app or unverified email: 401. Sign-in off: 503.")])


def d17_comm():
    d = Diagram("com", "17 Respond to interest (UC18)", 1100, 560)
    cb = lambda x, y, n: d.box(x, y, 200, 46, n, underline=True)
    own = d.actor(50, 220, "owner : Student")
    api = cb(230, 230, "api : TeammateRoutes")
    svc = cb(520, 230, "svc : TeammateService")
    db = cb(820, 80, "db : Session")
    match = cb(820, 230, "auth : AuthModule")
    note = cb(820, 400, "n : Notification")
    c = d.connect
    c(own, api, "1: respond(id, APPROVED, key) →", end="none", a_side="right", b_side="left")
    c(api, svc, "1.1: respond_to_interest(...) →", end="none", a_side="right", b_side="left")
    c(svc, match, "1.1.1: user_owns_email(owner) →", end="none", a_side="right", b_side="left")
    c(svc, db, "1.1.2: add member, update status →", end="none", a_side="top", points=[(620, 103)], b_side="left")
    c(svc, note, "1.1.3: create INTEREST_APPROVED →", end="none", a_side="bottom", points=[(620, 423)], b_side="left")
    d.note(230, 400, 300, 100, "Same interaction as the second half of Figure 20, drawn to show which objects are linked.", size=11)
    return named(d, "17-communication-respond-to-interest-uc18")


def d18_overview():
    d = Diagram("iov", "18 Teammate interaction overview", 900, 980)
    R = lambda y, t: d.frame(250, y, 400, 70, "ref", guard="") if False else d.box(250, y, 400, 64, t, size=11)
    s = d.initial(440, 30)
    r1 = d.frame(250, 80, 400, 70, "ref")
    d.text(260, 104, 380, 40, "Create profile and post project (Figure 19)", size=11)
    r2 = d.frame(250, 200, 400, 70, "ref")
    d.text(260, 224, 380, 40, "View suggested matches (Figure 21)", size=11)
    dec = d.diamond(432, 310)
    r3 = d.frame(250, 390, 400, 70, "ref")
    d.text(260, 414, 380, 40, "Express interest and respond (Figure 20)", size=11)
    dec2 = d.diamond(432, 500)
    r4 = d.frame(500, 600, 360, 70, "ref")
    d.text(510, 624, 340, 40, "Withdraw (UC17)", size=11)
    r5 = d.frame(40, 600, 380, 70, "ref")
    d.text(50, 624, 360, 40, "Manage team: remove or leave (UC19)", size=11)
    f = d.final(437, 800)
    c = d.connect
    c(s, r1, b_side="top"); c(r1, r2, a_side="bottom", b_side="top"); c(r2, dec, a_side="bottom", b_side="top")
    c(dec, r3, "[a project fits]", a_side="bottom", b_side="top")
    c(dec, f, "[nothing fits]", a_side="right", points=[(880, 328), (880, 813)], b_side="right")
    c(r3, dec2, a_side="bottom", b_side="top")
    c(dec2, r5, "[approved]", a_side="left", points=[(230, 518)], b_side="top")
    c(dec2, r4, "[still pending]", a_side="right", points=[(680, 518)], b_side="top")
    c(dec2, f, "[rejected]", a_side="bottom", b_side="top")
    c(r5, f, a_side="bottom", points=[(230, 813)], b_side="left")
    c(r4, f, a_side="bottom", points=[(680, 760), (450, 760)], b_side="top")
    return named(d, "18-interaction-overview-teammate-workflow")


def d19_timing():
    d = Diagram("tim", "19 Interest i1 and project p1 over time", 1100, 520)
    d.frame(20, 20, 1060, 470, "sd timing")
    d.text(40, 60, 200, 20, "i1 : InterestRequest", bold=True, align="left", size=11)
    states = ["WITHDRAWN", "REJECTED", "APPROVED", "PENDING", "(none)"]
    y0 = 80
    for k, st in enumerate(states):
        d.text(40, y0 + k * 30, 120, 20, st, align="left", size=11)
    d.text(40, 260, 200, 20, "p1 : Project", bold=True, align="left", size=11)
    for k, st in enumerate(["CLOSED", "OPEN"]):
        d.text(40, 280 + k * 30, 120, 20, st, align="left", size=11)
    d.hline(170, 250, 880)
    d.hline(170, 350, 880)
    anchor = d.box(170, 80, 1, 1, "", fill="none")
    end = d.box(1050, 80, 1, 1, "", fill="none")
    # i1 line: none -> pending at t1 -> approved at t2
    yv = lambda st: y0 + states.index(st) * 30 + 10
    pts = [(170, yv("(none)")), (330, yv("(none)")), (330, yv("PENDING")), (640, yv("PENDING")), (640, yv("APPROVED"))]
    d.connect(anchor, end, "", a_pt=pts[0], b_pt=(1050, yv("APPROVED")), points=pts[1:], end="none")
    a2 = d.box(170, 300, 1, 1, "", fill="none")
    e2 = d.box(1050, 300, 1, 1, "", fill="none")
    d.connect(a2, e2, "", a_pt=(170, 320), b_pt=(1050, 290), points=[(640, 320), (640, 290)], end="none")
    for x, t in [(330, "t1 express interest"), (640, "t2 approve (last spot)")]:
        d.text(x - 70, 380, 140, 30, t, size=11)
    d.text(170, 430, 880, 40, "Order of events is illustrative. Release 1.0 sets no time limits on how long a request can stay pending.", size=11, italic=True)
    return named(d, "19-timing-interest-and-project")


def d20_component():
    d = Diagram("cmp", "20 Component diagram", 1240, 720)
    C = lambda x, y, w, h, n, st="component": d.component(x, y, w, h, n, stereo=st, size=11)
    spa = C(40, 280, 220, 90, "Web frontend\n(React SPA)")
    api = C(400, 280, 220, 90, "FastAPI application")
    tm = C(760, 60, 220, 80, "Teammate Finder", "subsystem")
    ac = C(760, 200, 220, 80, "Academic discovery", "subsystem")
    asst = C(760, 340, 220, 80, "Academic assistant", "subsystem")
    au = C(760, 480, 220, 80, "Auth and rate limiting", "subsystem")
    db = d.cylinder(1060, 60, 150, 80, "SQLite\nteammates.db")
    ds = d.cylinder(1060, 200, 150, 80, "Processed\nJSON datasets")
    llm = C(1040, 340, 190, 80, "LLM API\n(Gemini, Groq)", "external")
    goo = C(1040, 480, 190, 80, "Google Identity\nServices", "external")
    pipe = C(400, 520, 220, 80, "Data pipeline\n(CLI scripts)")
    lp = d.lollipop(375, 318)
    d.text(330, 296, 110, 20, "REST /api/v1", size=11)
    c = d.connect
    c(spa, lp, end="none", a_side="right", b_side="left")
    c(lp, api, end="none", a_side="right", b_side="left")
    for s in (tm, ac, asst, au):
        c(api, s, "«use»", dashed=True, a_side="right", b_side="left", size=10)
    c(tm, db, dashed=True, a_side="right", b_side="left"); c(ac, ds, dashed=True, a_side="right", b_side="left")
    c(asst, llm, dashed=True, a_side="right", b_side="left"); c(au, goo, dashed=True, a_side="right", b_side="left")
    c(asst, ac, "«use»", dashed=True, a_side="top", b_side="bottom", size=10)
    c(pipe, ds, "writes", dashed=True, a_side="right", points=[(1135, 560)] and [(700, 560), (700, 640), (1135, 640)], b_side="bottom")
    return named(d, "20-component")


def d21_composite():
    d = Diagram("cs", "21 Composite structure", 1100, 640)
    outer = d.box(120, 40, 860, 560, "FastAPI application", stereo="component", valign="top", bold=True, back=True)
    pin = d.port(112, 300)
    pout = d.port(972, 200)
    pout2 = d.port(972, 420)
    d.text(20, 270, 100, 20, "http :REST", size=11)
    d.text(985, 175, 110, 20, "llm :HTTPS", size=11)
    d.text(985, 395, 110, 20, "google :HTTPS", size=11)
    P = lambda x, y, t: d.box(x, y, 210, 56, t, size=11)
    rl = P(160, 290, "limiter : RateLimitMiddleware [1]")
    rt = P(420, 290, "routes : Router [4]")
    ts = P(700, 100, "teammates : TeammateService [1]")
    me = P(700, 200, "matching : MatchingEngine [1]")
    asv = P(700, 300, "assistant : AssistantService [1]")
    au = P(700, 410, "auth : AuthModule [1]")
    repo = P(420, 480, "repo : AcademicRepository [1]")
    gr = P(700, 510, "graph : AcademicGraphService [1]")
    c = d.connect
    c(pin, rl, end="none", a_side="right", b_side="left"); c(rl, rt, end="none", a_side="right", b_side="left")
    for x in (ts, asv, au):
        c(rt, x, end="none", a_side="right", b_side="left")
    c(ts, me, end="none", a_side="bottom", b_side="top"); c(asv, repo, end="none", a_side="left", a_t=0.8, b_side="top")
    c(asv, gr, end="none", a_side="bottom", points=[(940, 356), (940, 538)], b_side="right")
    c(gr, repo, end="none", a_side="left", b_side="right")
    c(asv, pout, end="none", a_side="right", points=[(960, 328), (960, 206)], b_side="left")
    c(au, pout2, end="none", a_side="right", b_side="left")
    return named(d, "21-composite-structure")


def d22_deploy():
    d = Diagram("dep", "22 Deployment diagram", 1240, 700)
    dev = d.cube(40, 200, 300, 200, "«device»\nStudent laptop or phone\n\n«execution environment»\nWeb browser\n\n«artifact» frontend bundle (JS, CSS)", size=11)
    srv = d.cube(450, 120, 360, 400, "«device» Host machine\n{os = macOS, Linux or Windows}\n\n«execution environment»\nDocker container (optional)\n{image = python:3.12-slim}\n\n«execution environment» Uvicorn\n{runtime = Python 3.12+}\n\n«artifact» backend.app (FastAPI)\n«artifact» frontend/dist\n«artifact» data/processed/*.json\n«artifact» teammates.db (SQLite)", size=11)
    llm = d.cube(920, 80, 280, 110, "«device» Google or Groq cloud\n\n«execution environment»\nGemini / Groq LLM API", size=11)
    goo = d.cube(920, 260, 280, 110, "«device» Google cloud\n\n«execution environment»\nGoogle Identity Services", size=11)
    ci = d.cube(920, 450, 280, 110, "«device» GitHub cloud\n\n«execution environment»\nGitHub Actions (CI)", size=11)
    c = d.connect
    c(dev, srv, "HTTP / campus LAN\nor Internet", end="none", a_side="right", b_side="left")
    c(srv, llm, "HTTPS / Internet", end="none", a_side="right", a_t=0.15, b_side="left")
    c(srv, goo, "HTTPS / Internet", end="none", a_side="right", a_t=0.4, b_side="left")
    c(dev, goo, "HTTPS (sign-in button)", end="none", a_side="top", points=[(190, 60), (880, 60), (880, 315)], b_side="left", b_t=0.5) if False else None
    c(ci, srv, "git push → tests, build", end="none", a_side="left", b_side="right", b_t=0.85, dashed=True)
    return named(d, "22-deployment")


def d23_profile():
    d = Diagram("prf", "23 Profile", 1100, 520)
    d.box(20, 20, 1060, 480, "GIKI Nexus profile", stereo="profile", valign="top", bold=True, back=True, fill="none")
    M = lambda x, y, t: d.box(x, y, 170, 50, t, stereo="metaclass", size=11)
    S = lambda x, y, t, tags: d.box(x, y, 200, 70, t + "\n" + tags, stereo="stereotype", size=11)
    mc = M(80, 380, "Class")
    mo = M(460, 380, "Operation")
    mp = M(820, 380, "Component")
    s1 = S(40, 110, "sourced", "{source_url : URL}")
    s2 = S(270, 110, "datastore", "")
    s3 = S(460, 110, "ownerOnly", "{key : profile | project}")
    s4 = S(700, 110, "external", "{vendor : String}")
    s5 = S(920, 220, "subsystem", "")
    c = d.connect
    for s, m in ((s1, mc), (s2, mc), (s3, mo), (s4, mp), (s5, mp)):
        c(s, m, end="filled_triangle", a_side="bottom", b_side="top")
    return named(d, "23-profile-giki-nexus-stereotypes")


def d24_erd():
    d = Diagram("erd", "24 ERD (crow's foot)", 1240, 760)
    E = lambda x, y, n, rows: d.classbox(x, y, n, rows, [], hide_empty=True)
    sp = E(40, 60, "STUDENT_PROFILE", ["PK profile_id", "display_name", "email", "programme", "academic_year", "visibility", "is_active"])
    pj = E(460, 60, "PROJECT", ["PK project_id", "FK owner_id", "title", "required_skills", "spots_open", "status"])
    pm = E(460, 360, "PROJECT_MEMBER", ["PK member_id", "FK project_id", "FK profile_id", "role", "joined_at"])
    it = E(40, 360, "INTEREST_REQUEST", ["PK interest_id", "FK project_id", "FK profile_id", "proposed_role", "status"])
    nt = E(40, 600, "NOTIFICATION", ["PK notification_id", "FK profile_id", "kind", "is_read"])
    co = E(880, 60, "COURSE", ["PK course_code", "FK unit_id", "name", "credits", "level"])
    un = E(880, 330, "ACADEMIC_UNIT", ["PK unit_id", "name", "short", "type"])
    fa = E(880, 530, "FACULTY_MEMBER", ["PK faculty_id", "name", "designation", "verified"])
    c = d.connect
    c(sp, pj, "owns", start="one", end="zero_many", a_side="right", a_t=0.2, b_side="left", b_t=0.2)
    c(pj, pm, "has", start="one", end="one_many", a_side="bottom", b_side="top")
    c(sp, pm, "joins as", start="one", end="zero_many", a_side="right", a_t=0.8, b_side="left", b_t=0.5)
    c(pj, it, "receives", start="one", end="zero_many", a_side="left", a_t=0.9, points=[(400, 220), (400, 420), (300, 420)] and [(420, 230), (420, 400)], b_side="right", b_t=0.3)
    c(sp, it, "sends", start="one", end="zero_many", a_side="bottom", b_side="top")
    c(sp, nt, "receives", start="one", end="zero_many", a_side="left", a_t=0.9, points=[(20, 215), (20, 640)], b_side="left", b_t=0.3)
    c(un, co, "offers", start="one", end="zero_many", a_side="top", b_side="bottom")
    c(un, fa, "employs", start="one_many", end="one_many", a_side="bottom", b_side="top")
    c(co, co, "requires", start="zero_many", end="zero_many", a_side="right", a_t=0.3, b_side="right", b_t=0.7,
      points=[(1160, co.y + co.h * 0.3), (1160, co.y + co.h * 0.7)])
    d.note(460, 600, 330, 110, "Teammate entities live in SQLite. Academic entities are JSON records; their links are kept by the pipeline, which checks every foreign key (DR-2).", size=11)
    return named(d, "24-er-diagram-crows-foot")


def d25_arch():
    d = Diagram("arc", "25 Three-tier architecture", 1100, 720)
    T = lambda y, h, t: d.box(40, y, 1020, h, t, valign="top", bold=True, back=True, fill="#F7F7F7")
    T(30, 170, "Tier 1: presentation (browser)")
    T(230, 300, "Tier 2: application (FastAPI on Uvicorn)")
    T(560, 140, "Tier 3: data and external services")
    B = lambda x, y, w, t: d.box(x, y, w, 50, t, size=11)
    p1 = B(80, 70, 300, "Pages: catalogue, teammates,\nassistant, My Space")
    p2 = B(420, 70, 280, "Contexts: Auth, Saved\nhooks: useUnits, usePaged")
    p3 = B(740, 70, 280, "API client (fetch, Bearer token,\nX-Ownership-Key)")
    l1 = B(80, 270, 940, "Middleware: CORS, rate limiting, session loading")
    l2 = B(80, 340, 940, "Routes: /academic, /teammates, /assistant, /auth (validation with Pydantic)")
    l3 = B(80, 410, 940, "Services: TeammateService, MatchingEngine, AcademicAssistantService (Orchestrator, agents)")
    l4 = B(80, 470, 940, "Access: AcademicRepository, AcademicGraphService (networkx), SQLAlchemy session, LLM client")
    s1 = B(80, 600, 220, "SQLite teammates.db")
    s2 = B(330, 600, 220, "Processed JSON datasets")
    s3 = B(580, 600, 200, "LLM API (optional)")
    s4 = B(810, 600, 210, "Google sign-in (optional)")
    c = d.connect
    c(p3, l1, "HTTP / JSON", a_side="bottom", b_side="top", b_t=0.81)
    c(l1, l2, a_side="bottom", b_side="top"); c(l2, l3, a_side="bottom", b_side="top"); c(l3, l4, a_side="bottom", b_side="top")
    for s, t in ((s1, 0.1), (s2, 0.36), (s3, 0.62), (s4, 0.88)):
        c(l4, s, a_side="bottom", a_t=t, b_side="top")
    return named(d, "25-architecture-three-tier")


def d26_dfd0():
    d = Diagram("dfd", "26 Level 0 DFD", 1200, 760)
    p = d.usecase(470, 280, 260, 200, "0\nGIKI Nexus", bold=True)
    E = lambda x, y, t: d.box(x, y, 200, 70, t, bold=True)
    stu = E(40, 120, "Student")
    own = E(40, 560, "Project owner")
    cur = E(500, 640, "Data curator")
    llm = E(960, 120, "LLM service")
    goo = E(960, 560, "Google sign-in")
    src = E(500, 40, "giki.edu.pk and\nprospectus")
    c = d.connect
    c(stu, p, "search terms, questions,\nprofile, interest", a_side="right", a_t=0.3, b_side="left", b_t=0.3, size=10)
    c(p, stu, "results, answers, matches,\nnotifications", a_side="left", a_t=0.45, b_side="bottom", b_t=0.7, size=10, points=[(300, 380), (180, 380)])
    c(own, p, "projects, decisions,\nteam changes", a_side="right", b_side="left", b_t=0.7, size=10)
    c(p, own, "requests, suggested\nteammates, emails", a_side="bottom", a_t=0.2, points=[(470, 600)] and [(450, 520), (300, 520)], b_side="top", b_t=0.8, size=10)
    c(cur, p, "pipeline runs,\nfixes", a_side="top", b_side="bottom", size=10)
    c(p, llm, "question + grounded facts", a_side="right", a_t=0.3, b_side="left", size=10)
    c(llm, p, "answer text", a_side="bottom", points=[(1060, 330)], b_side="right", b_t=0.5, size=10)
    c(p, goo, "credential", a_side="right", a_t=0.85, b_side="left", size=10)
    c(goo, p, "verified email", a_side="top", points=[(1060, 470)], b_side="right", b_t=0.75, size=10)
    c(src, p, "pages and text (offline)", a_side="bottom", b_side="top", size=10)
    return named(d, "26-dfd-level-0-context")


ALL_B = [d12_seq_ask, d13_seq_profile_project, d14_seq_interest, d15_seq_matches, d16_seq_signin, d17_comm,
         d18_overview, d19_timing, d20_component, d21_composite, d22_deploy, d23_profile, d24_erd, d25_arch, d26_dfd0]
