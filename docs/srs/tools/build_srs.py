"""Builds docs/srs/GIKI-Nexus-SRS-v1.0.docx. Run from the repo root: python3 docs/srs/tools/build_srs.py"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
UML = ROOT / "uml" / "png"
SCREENS = ROOT / "screens"
OUT = ROOT / "GIKI-Nexus-SRS-v1.0.docx"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Inches(1))
sec.top_margin, sec.bottom_margin = Inches(0.9), Inches(0.9)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(11.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.1
for lvl, size in ((1, 16), (2, 13), (3, 12)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Times New Roman"
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = RGBColor(0, 0, 0)
    h.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
    h.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True

FIG = [0]
TAB = [0]


def field(paragraph, instr):
    r = paragraph.add_run()
    a = OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"), "begin")
    b = OxmlElement("w:instrText"); b.set(qn("xml:space"), "preserve"); b.text = instr
    c = OxmlElement("w:fldChar"); c.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    d = OxmlElement("w:fldChar"); d.set(qn("w:fldCharType"), "end")
    for el in (a, b, c, t, d):
        r._r.append(el)


def H(text, level=1):
    return doc.add_heading(text, level=level)


def P(text, bold_prefix=None, italic=False, align=None, size=None):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    r = p.add_run(text)
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def numbered(items):
    for i, it in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.add_run(f"{i}. ").bold = False
        p.add_run(it)


def shade(cell, color="D9D9D9"):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color)
    tcPr.append(s)


def set_widths(t, widths):
    t.autofit = False
    grid = t._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[i] * 1440)))
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)


def table(caption, headers, rows, widths=None, size=10):
    TAB[0] += 1
    cp = doc.add_paragraph()
    cp.add_run(f"Table {TAB[0]}: {caption}").bold = True
    cp.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        shade(c)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            lines = str(v).split("\n")
            for j, ln in enumerate(lines):
                para = cells[i].paragraphs[0] if j == 0 else cells[i].add_paragraph()
                para.paragraph_format.space_after = Pt(0)
                rr = para.add_run(ln); rr.font.size = Pt(size)
    if widths:
        set_widths(t, widths)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return TAB[0]


def figure(path, caption, width=6.2):
    FIG[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.add_run(f"Figure {FIG[0]}: {caption}").bold = True
    return FIG[0]


def u(name):
    return UML / f"{name}.png"


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# header and footer
hp = sec.header.paragraphs[0]
hp.text = "Software Requirements Specification | GIKI Nexus"
hp.runs[0].font.size = Pt(9)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
fp.add_run("Page ").font.size = Pt(9)
field(fp, "PAGE")

# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
for t, sz, b in [("Ghulam Ishaq Khan Institute of Engineering Sciences and Technology", 14, True),
                 ("Faculty of Computer Science and Engineering", 12, False),
                 ("CS325 Software Engineering", 12, False), ("BS Artificial Intelligence, 5th Semester", 12, False),
                 ("", 12, False), ("Software Requirements Specification", 22, True),
                 ("GIKI Nexus: An Agentic Knowledge Graph for Academic, Research and Project-Team Discovery", 15, True),
                 ("Release 1.0", 12, False), ("", 12, False), ("Group No: 13", 12, True)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(t); r.font.size = Pt(sz); r.bold = b
t = doc.add_table(rows=2, cols=3); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, h in enumerate(["Registration No.", "Student Name", "Role in Team"]):
    t.rows[0].cells[i].text = h; t.rows[0].cells[i].paragraphs[0].runs[0].bold = True; shade(t.rows[0].cells[i])
for i, v in enumerate(["2024156", "Emaan Swati", "Team Lead and sole team member"]):
    t.rows[1].cells[i].text = v
for t_, b in [("", False), ("Submitted to: Mr. Israr Ahmed", True), ("Version: 1.0", False), ("Submission Date: 6 December 2026", False)]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(t_); r.bold = b
page_break()

H("Revision History", 1)
t = doc.add_table(rows=1, cols=4); t.style = "Table Grid"
for i, h in enumerate(["Version", "Date", "Description of Change", "Author"]):
    t.rows[0].cells[i].text = h; t.rows[0].cells[i].paragraphs[0].runs[0].bold = True; shade(t.rows[0].cells[i])
for row in [("1.0", "11 October 2026", "Feasibility report (D1)", "Emaan Swati"),
            ("1.0", "22 October 2026", "Project Scope Document (D2)", "Emaan Swati"),
            ("1.0", "6 December 2026", "First complete SRS for release 1.0 (D3), with the full UML set", "Emaan Swati")]:
    cells = t.add_row().cells
    for i, v in enumerate(row):
        cells[i].text = v
H("Table of Contents", 1)
p = doc.add_paragraph()
field(p, 'TOC \\o "1-2" \\h \\z \\u')
P("(If the contents list looks empty, right click it in Word and choose Update Field.)", italic=True, size=9)
page_break()

# ---------------------------------------------------------------------------
# 1 Introduction
# ---------------------------------------------------------------------------
H("1. Introduction")
H("1.1 Purpose of this Document", 2)
P("This Software Requirements Specification (SRS) sets out what GIKI Nexus has to do and how well it has to do it. GIKI Nexus is a web application that connects GIKI's courses, programs, faculty, research and CourseHub resources in one place, and it also lets students find teammates for their projects. It is my semester project for CS325 Software Engineering and this SRS is deliverable D3 in the Project Scope Document [6].")
P("The features agreed in the Scope Document (F1 to F15) are broken down here into numbered requirements that can each be tested. On top of those come the use case descriptions, the data definitions and the analysis and design models. Release 1.0 is the version that will be demonstrated at the end of the semester and it is the one described here. Some things were built differently from what the Scope Document planned, and a few things were added on top of it. Rather than hide that, Section 2.9 lists every difference as a change request so the instructor can approve or reject each one.")
H("1.2 Intended Audience and Reading Suggestions", 2)
P("Not everyone needs to read the whole document.")
bullets([
    "The course instructor will probably read Sections 2, 4 and 6 to judge whether the requirements are complete and testable, Section 2.9 for the changes from the Scope Document and Section 10 to see how each requirement is checked.",
    "I use Sections 4, 5 and 7 as the working list while building and testing.",
    "Anyone who maintains GIKI Nexus later should start with Section 2 for the overall picture, then Section 8 and 9 for the models and Section 11 for the changes that are already expected.",
    "Students or faculty who are asked to review the system only need Sections 2.3, 2.4 and 5, which describe what each user can do in plain terms.",
])
H("1.3 Product Scope", 2)
P("Right now a student who wants to know about a subject has to jump between the faculty pages on giki.edu.pk, the prospectus PDF, Google Scholar and CourseHub, and then connect it all in their head. Which professor works on NLP, which course needs which other course first, where the past papers for it are. None of these places link to each other. Forming a group for an FYP or a course project is similar, most people ask friends or post in class groups and hope someone with the right skills answers.")
P("GIKI Nexus puts the academic side in one connected place. Courses, programs, departments, faculty, research areas, publications and CourseHub links are all linked in a knowledge graph, and a student can browse it, search it or just ask a question in plain English to an assistant that only answers from the data and says clearly when something is missing. The second half is a teammate finder where students make a voluntary profile, post projects, see suggested teammates with a reason for each suggestion and send interest requests. Contact details are only shared once both sides agree.")
P("What I expect to gain is fairly simple. Students should spend less time cross referencing sources, it should be easier to see who researches what, and group formation should not depend only on who you already know. These are still hypotheses though, the Scope Document [6, Sec. 2.1] says they have to be checked with real students, which is what the feedback in Section 10 is for.")
P("The Scope Document [6, Sec. 4.3] also lists twelve things release 1.0 will not do. The rest of this SRS only refers to them by code so Table 1 repeats them in short.")
table("Items outside the scope of release 1.0", ["ID", "Not included", "Why it is left out"], [
    ("X1", "Guaranteed complete coverage of every GIKI course, person and paper", "It is a prototype. The dataset ended up much bigger than planned (CR-003) but nothing promises it is complete."),
    ("X2", "Automatic group assignment or guaranteed compatibility", "Students decide who they work with. A match score is only a suggestion."),
    ("X3", "Machine learning ranking, personality analysis or team performance prediction", "Simple explainable rules are easier to build and to check (F9, F10)."),
    ("X4", "Chat, video calls, in-app messaging or contact details shown by default", "Privacy and moderation work beyond an MVP. Emails are shared only after approval."),
    ("X5", "Native mobile or desktop app", "The web app works on phone screens."),
    ("X6", "A large autonomous multi-agent platform or open web browsing", "The assistant follows a fixed, bounded workflow with two agents."),
    ("X7", "Training a language model or guaranteeing zero hallucinations", "An existing LLM API is used and its output is limited to the grounded data."),
    ("X8", "Redistributing papers, notes or slides", "Only metadata and links are stored."),
    ("X9", "Events, societies, scholarships, hostel services, campus navigation", "Possible future work."),
    ("X10", "Official GIKI single sign-on or an official launch", "No institutional integration. The optional Google sign-in (F17) is not institutional SSO."),
    ("X11", "Production service levels or support after the semester", "It is an academic prototype."),
    ("X12", "A full analytics dashboard or admin role system", "Data is maintained through scripts (F15)."),
], widths=[0.5, 2.6, 3.1])
H("1.4 Definitions, Acronyms and Abbreviations", 2)
table("Terms used in this document", ["Term", "Meaning in this document"], [
    ("Knowledge graph", "The graph of academic entities (units, courses, faculty, programs, research areas, publications, CourseHub resources) and the relationships between them. Built in memory with networkx."),
    ("Academic assistant", "The question answering feature (F5). An orchestrator routes a question to an academic agent and a research agent and the answer is built only from what they find."),
    ("Grounded answer", "An answer whose facts all come from GIKI Nexus data, split into verified information and missing or uncertain information."),
    ("Teammate profile", "A voluntary student profile with skills, interests, preferred roles and availability."),
    ("Project owner", "The student who posted a project. They review interest requests and manage the team."),
    ("Interest request", "A request from a student to join a project. It is PENDING until the owner approves or rejects it or the student withdraws it."),
    ("Ownership key", "A random 128-bit key given once when a profile or project is created. It proves who owns that record. Signing in with a GIKI account (F17) can be used instead."),
    ("Supplement", "Extra data taken from giki.edu.pk pages and the 2025 prospectus that fills gaps in the seed dataset. It never overwrites a value."),
    ("Curation queue", "The list of records the pipeline flags for a human to check (needs_review.json)."),
    ("CourseHub", "GIKI CourseHub, a separate student-run site with notes and past papers. GIKI Nexus only links to it."),
    ("LLM", "Large Language Model. Here Google Gemini, with Groq as a fallback."),
    ("API", "Application Programming Interface, here the REST endpoints under /api/v1."),
    ("CI", "Continuous Integration, the GitHub Actions pipeline that runs the tests on every push."),
    ("CRC", "Class-Responsibility-Collaborator cards [1]."),
    ("DFD", "Data-flow diagram."),
    ("MoSCoW", "Priority scheme with the levels Must, Should, Could and Won't."),
    ("SRS, UML, TBD", "Software Requirements Specification, Unified Modeling Language, To be decided."),
], widths=[1.6, 4.6])
H("1.5 Document Conventions", 2)
P("A requirement uses \"shall\" when it is mandatory. \"Should\" and \"may\" only appear in explanations, never inside a requirement. Every requirement has an identifier that will stay the same in later documents:")
bullets([
    "FR-n.m is functional requirement m of feature Fn. For example FR-11.3 is the third requirement under F11.",
    "NFR-xx-n is a non-functional requirement, the letters give its group, like SEC for security.",
    "UCn is a use case and the numbers match the use case diagram in Figure 3.",
    "BR-n is a business rule, DR-n a data requirement and CR-nnn a change request.",
])
P("Every requirement also has a priority from the Scope Document's MoSCoW ranking. Must means release 1.0 cannot be accepted without it, Should means it is expected but the release could go ahead without it and Could means it is added if time allows. Status names are written the way they appear in the code, for example PENDING and APPROVED. Figures and tables are numbered through the whole document and the diagram notation follows Pressman and Maxim [1] and Sommerville [2], with Appendix B giving the source for each diagram type.")
H("1.6 References", 2)
P("The full list is at the end. The structure mixes the IEEE SRS template [3] with Sommerville's requirements document structure [2] and ISO/IEC/IEEE 29148 [4]. Facts about GIKI Nexus itself come from the Feasibility Report [5], the Project Scope Document [6] and the source code [7].")

# ---------------------------------------------------------------------------
# 2 Overall description
# ---------------------------------------------------------------------------
H("2. Overall Description")
H("2.1 Product Perspective", 2)
P("GIKI Nexus is a new, self-contained product. It does not replace any GIKI system and it does not exchange data with one at run time. The academic data was collected offline from giki.edu.pk, the 2025 Undergraduate Prospectus and a CourseHub snapshot, cleaned by a data pipeline and stored as JSON files. Teammate data is stored in a small SQLite database. Figure 1 shows the people who use it and the outside systems it depends on.")
figure(u("01-context-model-architectural-context"), "Context model of GIKI Nexus, showing actors and the systems it depends on")
P("The context model follows Pressman [1, Sec. 13.6.1] and Sommerville [2, Sec. 5.1]. There are no superordinate or peer systems. The LLM API and Google sign-in are both optional, if they are not configured the assistant answers from the data alone and the sign-in button simply does not appear.")
P("Inside, GIKI Nexus uses a three-tier client-server architecture [2, Sec. 17.3.3] and each tier is layered [1, Sec. 13.3.1]. Figure 2 shows the tiers. I went with this mostly because it is the normal shape for a web app and FastAPI can serve both the API and the built React pages from one process, so running the whole thing is one command.")
figure(u("25-architecture-three-tier"), "High-level architecture of GIKI Nexus: three-tier client-server", width=6.0)
bullets([
    ("Tier 1, presentation. ", "React pages in the browser. They reach the server only through one API client."),
    ("Tier 2, application. ", "The FastAPI app. Every rule lives here, the matching rules, the interest workflow, the ownership checks and the assistant workflow."),
    ("Tier 3, data. ", "The processed JSON datasets, the SQLite database and the optional LLM and Google services."),
])
H("2.2 Current Process and Its Problems", 2)
P("The Feasibility Report [5, Sec. 2] describes how students do this today. Each of the problems below shaped a group of requirements.")
table("Problems with the current process and the requirements that address them", ["Problem today", "Where this SRS deals with it"], [
    ("Information is spread over giki.edu.pk, the prospectus, research sites and CourseHub.", "One catalogue with search (F3), research discovery (F4) and CourseHub links (F7)."),
    ("Relationships between courses, people and topics are not shown anywhere.", "The knowledge graph (F2), prerequisite chains (FR-3.4) and the graph view (F13)."),
    ("Working out who researches a topic means reading many profiles.", "Research areas linked to faculty, and the assistant ranks faculty by topic (F4, F5)."),
    ("Finding teammates depends on who you already know.", "Teammate profiles, projects and explainable matches (F8 to F10)."),
    ("Sharing contact details in class groups is public.", "Interest requests where emails are shared only after approval (F11)."),
    ("Information gets out of date.", "A repeatable data pipeline with provenance and a curation queue (F1, F15)."),
], widths=[3.0, 3.2])
H("2.3 Product Functions", 2)
P("The main functions, grouped by feature, are:")
numbered([
    "Import, clean and validate the academic dataset and keep its sources (F1, F15).",
    "Link the academic entities in a knowledge graph (F2) and let users explore it visually (F13).",
    "Search and browse courses, programs, departments and faculty (F3).",
    "Show research areas, the faculty working on each and their publications (F4).",
    "Answer questions in plain English with sources and clear gaps (F5, F6).",
    "Link courses to their CourseHub notes and past papers (F7).",
    "Let students make a teammate profile and post projects (F8).",
    "Suggest teammates and projects with a reason for each suggestion (F9, F10).",
    "Handle interest requests, team membership and privacy (F11).",
    "Notify people when something changes, let them sign in with a GIKI account and save items (F16 to F18).",
])
P("Figure 3 shows these functions as use cases. The detailed descriptions are in Section 5.")
figure(u("02-use-case"), "Use case diagram for release 1.0 (UC1 to UC23)", width=6.1)
P("A few modelling choices need explaining. UC7 always includes UC8, since every answer gets grounded, and UC14 always includes UC15. UC8 and UC15 have no actor because they run inside GIKI Nexus and Pressman is clear that actors sit outside the system [1, App. 1]. Project owner is drawn as a specialisation of Student since a project owner is just a student who posted a project. Sommerville warns that generalisation can confuse readers [2, p. 146] so the note on the diagram spells it out.")
H("2.4 User Classes and Characteristics", 2)
table("User classes", ["User class", "Who they are", "Characteristics that matter"], [
    ("Student", "Any GIKI student. The primary user.", "Comfortable with web apps, mostly on a laptop or phone. Uses the catalogue without signing in. Uses the teammate finder now and then, mostly around group formation time. Most important class."),
    ("Project owner", "A student who posted a project.", "Needs to review requests quickly and see who fits. Sees applicant emails only after approving them."),
    ("Data curator", "The project team (me). Not an end-user role.", "Runs the fetch, build and pipeline scripts, reads the curation queue and fixes data. Has no screen in the app."),
    ("Faculty and researchers", "Optional reviewers.", "Care that their information is accurate and sourced. Direct use is optional [6, Sec. 3]."),
], widths=[1.3, 1.8, 3.1])
H("2.5 Operating Environment", 2)
bullets([
    "Client: any current Chrome, Edge, Firefox or Safari on desktop or mobile, with JavaScript on. Screen widths from 360 pixels.",
    "Server: Python 3.12 or newer with FastAPI and Uvicorn on macOS, Linux or Windows, or the provided Docker image.",
    "Data: JSON files in data/processed, built from GIKI_Nexus_dataset, and SQLite in data/teammates.db. Both are created automatically on first start.",
    "Main libraries: FastAPI, Pydantic 2, SQLAlchemy 2, networkx, httpx, React 18, TypeScript, Vite, Tailwind CSS.",
    "Optional services: Google Gemini or Groq for the assistant, Google Identity Services for sign-in.",
    "Development and CI: GitHub and GitHub Actions, Playwright for browser tests.",
])
H("2.6 Design and Implementation Constraints", 2)
P("Unless stated otherwise these come from the Scope Document [6, Sec. 7].")
numbered([
    "There is no budget. Everything runs on free tiers and open-source software.",
    "One person does all the development, testing and documentation within the semester.",
    "Only data that is public, reasonably verifiable and allowed to be used can be included. Nothing is invented to fill a gap (the zero-invention rule).",
    "The core graph queries and the matching shall work without the LLM.",
    "API keys stay on the server, only in environment variables, and never in the repository.",
    "Teammate profiles are voluntary and store only the fields matching needs.",
    "Copyright is respected, only metadata and links are stored for papers and CourseHub material.",
    "There is no access to GIKI's identity systems, so ownership keys are the default way to prove who owns a record.",
])
H("2.7 User Documentation", 2)
bullets([
    "a README with setup, run, test and Docker instructions;",
    "a .env.example file that explains every setting;",
    "short help text in the app, like the note on the create forms that explains the ownership key;",
    "the API reference that FastAPI generates at /docs.",
])
H("2.8 Assumptions and Dependencies", 2)
P("Assumptions. If any of these turn out wrong some requirements will have to change.")
bullets(["A1. Users have a browser and an internet or campus connection.",
         "A2. The public data on giki.edu.pk and in the prospectus is mostly correct at the time it was collected.",
         "A3. Students who make a profile give honest skills and interests.",
         "A4. Students keep their ownership key or sign in with their GIKI account.",
         "A5. GIKI Nexus is evaluated by demonstration with seeded and volunteer data, not live use across campus."])
P("Dependencies.")
bullets(["D1. giki.edu.pk stays reachable when the data is refreshed.",
         "D2. A Gemini or Groq key and quota for the LLM part of the assistant.",
         "D3. A Google OAuth client ID if sign-in is turned on.",
         "D4. GitHub and GitHub Actions for code and CI.",
         "D5. Feedback from the instructor and a few students in time for the next deliverable."])
H("2.9 Changes from the Scope Document", 2)
P("Section 11 of the Scope Document [6] says any change has to be recorded and assessed. These are the differences between what was planned and what was built. Each one is recorded here for the instructor's approval and none of them removes a Must feature.")
table("Change requests recorded with this SRS", ["ID", "Change", "Reason and impact", "Status"], [
    ("CR-002", "Graph stored in memory with networkx instead of Neo4j (F2).", "The data fits in memory and networkx needs no server or setup, which matters with one developer. The graph code sits behind one service class so moving to Neo4j later stays local.", "Proposed"),
    ("CR-003", "Dataset grown from about 8 faculty and 10 to 15 courses to the full public catalogue: 181 faculty, 994 courses, 36 programs, 3,017 publications (F1, F2).", "The scraper and pipeline made it cheap. X1 still holds, nothing is promised to be complete and every value keeps its source.", "Proposed"),
    ("CR-004", "Extra interest workflow steps: withdraw, remove or leave a team, auto-close when full (F11), and in-app notifications (F16).", "Students asked what happens after a request. Adds endpoints and one table, no change to deliverables.", "Proposed"),
    ("CR-005", "Optional Google sign-in limited to @giki.edu.pk (F17).", "Losing an ownership key locks a student out. It is off by default and is not institutional SSO, so X10 still holds.", "Proposed"),
    ("CR-006", "My Space (saved items, recent pages) and one global search (F18), plus rate limiting.", "Usability and abuse protection. No scope items removed.", "Proposed"),
    ("CR-007", "Expanded document retrieval (F14) deferred.", "It is a Should. The grounded data already answers the prepared questions and time went into the Must features.", "Proposed"),
], widths=[0.6, 2.0, 2.9, 0.7], size=9)

# ---------------------------------------------------------------------------
# 3 External interfaces
# ---------------------------------------------------------------------------
H("3. External Interface Requirements")
H("3.1 User Interfaces", 2)
P("Every page shares one layout. A slim top bar has the GIKI Nexus name, links to Courses, Programs, Faculty, Research, Departments, Teammates and Assistant, one search box (also opened with Ctrl K or the slash key), a My Space link with an unread badge and the sign-in button when sign-in is turned on. On narrow screens the links fold into a menu. Lists are shown as rows you can scan, and detail pages start with the title and a strip of key facts.")
table("General user interface requirements", ["ID", "Requirement", "Priority"], [
    ("UI-1", "Every page shall show the same top bar with the main sections and the global search.", "Must"),
    ("UI-2", "Lists shall be paginated with a Show more control and shall show how many results there are.", "Must"),
    ("UI-3", "Department codes shall be shown with their names, never only raw ids like dche.", "Should"),
    ("UI-4", "When data fails to load the page shall show an error message with a way to retry.", "Should"),
    ("UI-5", "Forms shall mark required fields and show the server's validation message when a submission is refused.", "Must"),
    ("UI-6", "Owner-only actions (edit, approve, remove) shall only be shown when the user has the key or is signed in as the owner. The server still checks every action.", "Must"),
    ("UI-7", "Status shall be shown in words, not only as a colour.", "Should"),
], widths=[0.6, 4.9, 0.7])
figure(SCREENS / "home.png", "Home page on a desktop screen", width=5.8)
figure(SCREENS / "course.png", "Course page with key facts and prerequisites", width=5.8)
figure(SCREENS / "project.png", "Project page with the team and suggested teammates", width=5.8)
H("3.2 Hardware Interfaces", 2)
P("GIKI Nexus has no direct hardware interfaces. It runs in a browser on the user's own device and on whatever machine hosts the server. No camera, location or other sensors are used.")
H("3.3 Software Interfaces", 2)
table("Software interfaces", ["System", "How GIKI Nexus uses it", "Data exchanged"], [
    ("SQLite (via SQLAlchemy)", "Stores teammate data. Tables are created and missing ones added on startup.", "Profiles, projects, members, interest requests, notifications."),
    ("Processed JSON datasets", "Loaded into memory at startup and rebuilt when the source files change.", "Units, faculty, courses, programs, research areas, publications, CourseHub links."),
    ("Google Gemini / Groq API", "Optional. Classifies unclear questions and writes the final answer from grounded facts. Gemini first, Groq as fallback.", "Question, short history and grounded facts out; answer text in. The key never leaves the server."),
    ("Google Identity Services", "Optional sign-in. The token is checked with Google's tokeninfo endpoint.", "ID token in; email, name and domain back."),
    ("GitHub Actions", "Runs backend tests, data validation, the frontend build and browser tests.", "Code in, pass or fail out."),
], widths=[1.5, 2.6, 2.1])
H("3.4 Communication Interfaces", 2)
P("The browser talks to the server only through the REST API under /api/v1, with JSON bodies. Owner actions send the key in an X-Ownership-Key header, or a session token in an Authorization: Bearer header when signed in. Errors come back as a JSON object with a detail field. In deployment the traffic should go over HTTPS, which the host or a reverse proxy provides.")
table("Main REST API endpoints in release 1.0", ["Method", "Endpoint", "Purpose"], [
    ("GET", "/units, /faculty, /courses, /programs, /research-areas, /publications", "Lists with filters and paging (F3, F4)."),
    ("GET", "/courses/{code}, /courses/{code}/related, /courses/{code}/prerequisites", "Course details, prerequisite chain and links (F3)."),
    ("GET", "/search?q=", "Search across all academic entities (F3)."),
    ("GET", "/graph/stats, /graph/entity/{type}/{id}", "Graph statistics and a neighbourhood for the graph view (F2, F13)."),
    ("GET", "/coursehub/resources, /courses/{code}/resources", "CourseHub links (F7)."),
    ("POST", "/assistant/ask; GET /assistant/status", "Ask a question; check if the LLM is configured (F5, F6)."),
    ("POST, PUT, PATCH, DELETE", "/teammates/profiles[/{id}][/visibility|/deactivate]", "Create and manage profiles (F8)."),
    ("POST, PUT, DELETE", "/teammates/projects[/{id}][/close]", "Create and manage projects (F8)."),
    ("GET", "/teammates/projects/{id}/recommendations, /profiles/{id}/recommendations", "Suggested teammates and projects (F9, F10)."),
    ("POST", "/teammates/projects/{id}/interest, /interests/{id}/respond, /interests/{id}/withdraw", "Interest workflow (F11)."),
    ("DELETE", "/teammates/projects/{id}/members/{profile_id}", "Remove a member or leave a team (F11)."),
    ("GET, POST", "/teammates/profiles/{id}/notifications[/read]", "Notifications (F16)."),
    ("GET, POST", "/auth/config, /auth/google, /auth/me", "Optional GIKI sign-in (F17)."),
], widths=[1.0, 3.2, 2.0], size=9)
table("HTTP status codes the API uses", ["Code", "Meaning", "Typical cause"], [
    ("200, 201", "Success", "201 when a profile, project or request is created."),
    ("400", "Bad request", "Invalid value, a response to a request that is not PENDING, recruitment closed."),
    ("401", "Unauthorised", "Bad Google token, or sign-in required for profile creation when that setting is on."),
    ("403", "Forbidden", "Missing or wrong ownership key, or signed in as someone else."),
    ("404", "Not found", "Unknown course, profile, project or request."),
    ("422", "Unprocessable", "The request body failed validation."),
    ("429", "Too many requests", "Rate limit reached. A Retry-After header says how long to wait."),
    ("503", "Unavailable", "Sign-in was used while it is turned off."),
], widths=[0.8, 1.3, 4.1])

# ---------------------------------------------------------------------------
# 4 Functional requirements
# ---------------------------------------------------------------------------
H("4. Functional Requirements")
P("Functional requirements are listed by feature in the same order as the Scope Document, since the features already describe what the user is trying to get done [1, Ch. 8]. Each subsection gives a short description, a stimulus and response sequence and then the numbered requirements. F12 (testing and feedback) is not a function of the software, it is covered in Section 10, and F14 is deferred (CR-007).")


def feature(code, title, priority, desc, stim, reqs):
    H(f"4.{feature.n} {code}: {title}", 2)
    feature.n += 1
    P(f"Priority: {priority}. {desc}")
    if stim:
        P("Stimulus and response:")
        numbered(stim)
    table(f"Functional requirements for {code}", ["ID", "Requirement", "Priority"], reqs, widths=[0.75, 4.75, 0.7])


feature.n = 1
feature("F1", "Data Audit and Import", "Must", "The seed dataset and the supplement are cleaned, checked and loaded. Raw files are never changed.",
        ["The data curator runs the fetch and build scripts, or simply starts the server.", "The pipeline merges the supplement, cleans, validates and writes the processed files and the curation queue.", "On startup the server loads the processed data and rebuilds it if any source file changed."],
        [("FR-1.1", "The system shall build the processed datasets from GIKI_Nexus_dataset/out (or data/raw if present) without changing the source files.", "Must"),
         ("FR-1.2", "The system shall rebuild the processed datasets on startup if they are missing or if the source files have changed since the last build.", "Must"),
         ("FR-1.3", "The pipeline shall normalise text, course codes and credit strings, remove duplicate publications per author and resolve duplicate ids.", "Must"),
         ("FR-1.4", "The pipeline shall fill only empty fields from the supplement and shall never overwrite an existing value.", "Must"),
         ("FR-1.5", "Every value added by the supplement shall record its source URL or prospectus page.", "Must"),
         ("FR-1.6", "Where sources disagree (for example one course code with two names) the supplement shall list a conflict instead of choosing a value.", "Must"),
         ("FR-1.7", "The pipeline shall validate the processed data (required fields, unique ids, foreign keys) and report errors and warnings.", "Must")])
feature("F2", "Academic Knowledge Graph", "Must", "Units, faculty, courses, programs, research areas, publications and CourseHub links become nodes with typed relationships.",
        None,
        [("FR-2.1", "The system shall build a directed graph at startup with nine node types and ten relationship types (Section 7).", "Must"),
         ("FR-2.2", "Each course shall be linked to its unit, its prerequisites, the programs that contain it and its CourseHub resources.", "Must"),
         ("FR-2.3", "Each faculty member shall be linked to their units, research areas and publications.", "Must"),
         ("FR-2.4", "The system shall return graph statistics (node and edge counts by type).", "Should"),
         ("FR-2.5", "Records without reliable evidence shall keep verified = false and shall not be shown as verified.", "Must")])
feature("F3", "Academic Information Search", "Must", "Students search and browse courses, programs, departments and faculty.",
        ["The student types in the global search or opens a list.", "The system returns matching items grouped by type, or the filtered list.", "The student opens an item to see its details."],
        [("FR-3.1", "The system shall search courses, faculty, research areas, programs and departments by code, name or topic and group the results by type.", "Must"),
         ("FR-3.2", "The course list shall filter by department, level (undergraduate or graduate) and type (lecture or lab) and search by code, title or description.", "Must"),
         ("FR-3.3", "The system shall show a course's credits, department, level, description and source, or say plainly that no description is published.", "Must"),
         ("FR-3.4", "The system shall show a course's direct prerequisites, its full prerequisite chain, the courses that require it and any prerequisite codes missing from the catalogue.", "Must"),
         ("FR-3.5", "The system shall list programs grouped into BS, MS and PhD and show a BS program's roadmap by semester with credit totals.", "Must"),
         ("FR-3.6", "For an MS or PhD program the system shall show its specializations and the department's graduate courses.", "Should"),
         ("FR-3.7", "An empty search shall show a clear message rather than an empty page.", "Must")])
feature("F4", "Research Discovery", "Must", "Faculty research interests and publications are shown with their source.", None,
        [("FR-4.1", "The system shall list research areas with how many faculty work on each, most researched first.", "Must"),
         ("FR-4.2", "Choosing a research area shall list the faculty who work on it.", "Must"),
         ("FR-4.3", "A faculty page shall show designation, departments, contact details, research areas, qualifications and publications newest first.", "Must"),
         ("FR-4.4", "A faculty page shall link to the person's profile on giki.edu.pk.", "Must"),
         ("FR-4.5", "Profiles that are incomplete on giki.edu.pk shall be marked as incomplete.", "Must")])
feature("F5", "Natural-Language Academic Query Workflow", "Must", "A student asks a question and the orchestrator routes it to the academic agent, the research agent or both.",
        ["The student types a question and presses Ask.", "The orchestrator classifies it as academic, research or hybrid and pulls out course codes and topics.", "The agents query the data and the system composes an answer, with the LLM if one is configured."],
        [("FR-5.1", "The system shall accept questions of 2 to 1,000 characters with up to the recent chat history.", "Must"),
         ("FR-5.2", "The orchestrator shall classify each question as academic, research or hybrid and extract course codes and search terms, expanding common acronyms such as NLP and ML.", "Must"),
         ("FR-5.3", "The academic agent shall return the matching courses, their prerequisites as a direct statement, programs and CourseHub links.", "Must"),
         ("FR-5.4", "The research agent shall rank faculty by how well their research interests match the topic.", "Must"),
         ("FR-5.5", "If an LLM key is configured the system shall ask the LLM to write the answer only from the grounded facts; otherwise it shall return a data-only answer.", "Must"),
         ("FR-5.6", "The system shall show which mode answered (LLM or data only).", "Should")])
feature("F6", "Source-Based Answers and Uncertainty Handling", "Must", "Answers keep verified facts apart from gaps.", None,
        [("FR-6.1", "Every answer shall separate verified information from missing or uncertain information.", "Must"),
         ("FR-6.2", "The system shall flag course codes that are used by more than one course and say which course the answer refers to.", "Must"),
         ("FR-6.3", "The system shall say when no records match instead of inventing an answer.", "Must"),
         ("FR-6.4", "The system shall state that teaching assignments are not public when a question asks who teaches a course.", "Must"),
         ("FR-6.5", "Answers shall include links to the GIKI Nexus pages they used.", "Must")])
feature("F7", "CourseHub Resource Links", "Must", "Courses link to their pages on CourseHub.", None,
        [("FR-7.1", "A course page shall list the CourseHub pages for that course, with the program and any alternate code.", "Must"),
         ("FR-7.2", "The system shall let users search CourseHub entries by topic, code or acronym.", "Should"),
         ("FR-7.3", "The system shall store only links and metadata, never CourseHub files.", "Must")])
feature("F8", "Student Teammate Profile and Projects", "Must", "Students describe themselves voluntarily and post projects.",
        ["The student fills the profile form and publishes it.", "The system stores it and shows the ownership key once, and saves it in the browser.", "The student later posts a project using that profile."],
        [("FR-8.1", "The system shall let a student create a profile with display name (2 to 100 characters), email, programme, year 1 to 4, skills, interests, preferred roles, availability and optional bio.", "Must"),
         ("FR-8.2", "The system shall give each new profile and project a random 128-bit ownership key, shown once in the creation response only.", "Must"),
         ("FR-8.3", "The system shall let the owner update, change visibility (PUBLIC, ANONYMOUS, UNLISTED), deactivate or delete their profile.", "Must"),
         ("FR-8.4", "The system shall let a student post a project with a title (3 to 150 characters), description, skills, roles and 1 to 10 open spots, as long as they prove they own the named profile.", "Must"),
         ("FR-8.5", "The project owner shall be added as the first team member.", "Must"),
         ("FR-8.6", "Public views shall never show a profile's email or ownership key, and anonymous profiles shall hide the name.", "Must")])
feature("F9", "Rule-Based Teammate Matching", "Must", "Suggestions come from fixed, documented rules and not from the LLM.", None,
        [("FR-9.1", "The system shall score a candidate for a project out of 100: skills 35, interests and domains 25, role 15, availability 15, experience 10.", "Must"),
         ("FR-9.2", "Skills, domains and roles shall be compared after normalising case and common aliases (for example ML and machine learning).", "Must"),
         ("FR-9.3", "The system shall skip unlisted and inactive profiles and the project's existing members.", "Must"),
         ("FR-9.4", "The system shall rank candidates by score and return at most the requested number (default 20).", "Must"),
         ("FR-9.5", "The system shall also suggest open projects to a student using the same rules.", "Should"),
         ("FR-9.6", "Matching shall work with no LLM configured.", "Must")])
feature("F10", "Match Explanations", "Must", "Every suggestion comes with its reason.", None,
        [("FR-10.1", "Each suggestion shall include a plain-language explanation of why it was made.", "Must"),
         ("FR-10.2", "Each suggestion shall list the shared skills and interests and the missing project skills the candidate covers.", "Must"),
         ("FR-10.3", "The score breakdown per rule shall be available in the API response.", "Should")])
feature("F11", "Interest Requests, Team Membership and Privacy", "Must", "Students ask to join, owners decide, and contact details stay private until both agree.",
        ["The student presses Express Interest and confirms with their profile key or sign-in.", "The system saves a PENDING request and notifies the owner.", "The owner approves or rejects. On approval the student joins the team and both see each other's email."],
        [("FR-11.1", "A student shall be able to send an interest request only for their own profile and only to an OPEN project they are not already in.", "Must"),
         ("FR-11.2", "The owner shall be able to approve or reject only a PENDING request, and only with the project key or as the signed-in owner.", "Must"),
         ("FR-11.3", "Approving shall add the student as a member and reduce the open spots by one. When no spots are left the project shall close automatically.", "Must"),
         ("FR-11.4", "Emails shall be shared with both sides only after approval, and not at all if the person turned contact sharing off.", "Must"),
         ("FR-11.5", "A student shall be able to withdraw their own PENDING request.", "Should"),
         ("FR-11.6", "The owner shall be able to remove a member and a member shall be able to leave. The owner cannot be removed and each removal frees one spot.", "Should"),
         ("FR-11.7", "The owner shall be able to edit or close the project.", "Must")])
feature("F13", "Interactive Graph Visualisation", "Could", "Users can explore the neighbourhood of any course, faculty member or program.", None,
        [("FR-13.1", "The system shall draw the nodes and edges within one or two hops of a chosen entity.", "Could"),
         ("FR-13.2", "Clicking a node shall re-centre the graph on it and show its details.", "Could")])
feature("F15", "Basic Administrative Data Maintenance", "Should", "Data is fixed through scripts and a review list, not a dashboard (X12).", None,
        [("FR-15.1", "The pipeline shall write a curation queue that lists records needing review with a reason and status.", "Should"),
         ("FR-15.2", "The fetch script shall respect robots.txt, wait one second between requests and cache pages so builds can rerun offline.", "Should"),
         ("FR-15.3", "Old test profiles shall be removable by their owner or by the curator through the database.", "Should")])
feature("F16", "In-App Notifications (CR-004)", "Should", "People hear about changes that concern them.", None,
        [("FR-16.1", "The system shall notify the owner when a request arrives or is withdrawn, when a member leaves and when the project fills up.", "Should"),
         ("FR-16.2", "The system shall notify the applicant when approved, rejected or removed.", "Should"),
         ("FR-16.3", "Notifications shall be readable only by the profile's owner and can be marked as read; the top bar shall show the unread count.", "Should")])
feature("F17", "Optional GIKI Sign-in (CR-005)", "Could", "Students can sign in with Google instead of keeping keys.", None,
        [("FR-17.1", "Sign-in shall only be offered when a Google client ID is configured.", "Could"),
         ("FR-17.2", "The system shall accept only verified Google accounts on giki.edu.pk issued for this app's client ID.", "Could"),
         ("FR-17.3", "A signed-in user shall be able to act on profiles whose email matches theirs without an ownership key.", "Could"),
         ("FR-17.4", "Sessions shall be signed tokens that expire after 7 days by default.", "Could")])
feature("F18", "My Space and Global Search (CR-006)", "Could", "Saved items and one search across the site.", None,
        [("FR-18.1", "Users shall be able to save courses, faculty, projects and programs and see recently viewed pages in My Space.", "Could"),
         ("FR-18.2", "My Space shall list the ownership keys saved in this browser and the notifications for those profiles.", "Could"),
         ("FR-18.3", "The global search shall open from any page with Ctrl K or the slash key.", "Could")])

# ---------------------------------------------------------------------------
# 5 Use cases
# ---------------------------------------------------------------------------
H("5. Use Case Descriptions")
P("Both course books say the written description of a use case matters more than the oval on the diagram [1, App. 1], [2, Sec. 5.2.1]. Table below lists all 23 use cases and the tables after it describe the main ones in Pressman's template [1, Ch. 8], trimmed a bit.")
table("All use cases", ["Use case", "Actor", "Feature"], [
    ("UC1 Search the catalogue", "Student", "F3"), ("UC2 Browse courses and prerequisites", "Student", "F3"),
    ("UC3 Browse programs and roadmaps", "Student", "F3"), ("UC4 View faculty profile and publications", "Student", "F4"),
    ("UC5 Explore research areas", "Student", "F4"), ("UC6 Explore the knowledge graph", "Student", "F13"),
    ("UC7 Ask the academic assistant", "Student, LLM service", "F5"), ("UC8 Ground the answer and flag gaps", "none (included)", "F6"),
    ("UC9 Find CourseHub resources", "Student", "F7"), ("UC10 Save items in My Space", "Student", "F18"),
    ("UC11 Create a teammate profile", "Student", "F8"), ("UC12 Manage own profile", "Student", "F8, F11"),
    ("UC13 Post a project", "Student", "F8"), ("UC14 View suggested matches", "Student", "F9"),
    ("UC15 Explain a match", "none (included)", "F10"), ("UC16 Express interest in a project", "Student", "F11"),
    ("UC17 Withdraw interest", "Student", "F11"), ("UC18 Respond to interest requests", "Project owner", "F11"),
    ("UC19 Manage team membership", "Project owner, Student", "F11"), ("UC20 View notifications", "Student", "F16"),
    ("UC21 Sign in with GIKI account", "Student, Google sign-in", "F17"), ("UC22 Rebuild the dataset", "Data curator", "F1, F15"),
    ("UC23 Review the curation queue", "Data curator", "F15"),
], widths=[3.2, 2.0, 1.0], size=9.5)


def usecase(code, name, actor, goal, pre, trigger, main, exc, result):
    table(f"{code} {name}", ["Use case", f"{code} {name}"], [
        ("Primary actor", actor), ("Goal", goal), ("Preconditions", pre), ("Trigger", trigger),
        ("Main scenario", "\n".join(f"{i}. {s}" for i, s in enumerate(main, 1))), ("Exceptions", "\n".join(exc)), ("Result", result)],
        widths=[1.4, 4.8])


usecase("UC2", "Browse courses and prerequisites (F3)", "Student", "Find a course and see what it needs first.", "None, no sign-in needed.",
        "The student opens Courses or a course link.",
        ["The student filters by department, level or type, or types a code or topic.", "The system shows matching courses as rows with code, name, credits and department.",
         "The student opens a course.", "The system shows the key facts, description, prerequisites, full chain, the courses that need it, programs and CourseHub links."],
        ["2a. Nothing matches: the system says so and suggests clearing a filter.", "4a. No description published: the page says so instead of leaving a gap.",
         "4b. A prerequisite code is not in the catalogue: it is listed as missing."], "The student knows what the course is and what to take first.")
usecase("UC7", "Ask the academic assistant, including UC8 (F5, F6)", "Student; LLM service (secondary)", "Get a sourced answer to a question in plain English.",
        "None.", "The student types a question on the Assistant page or follows an example link.",
        ["The student asks a question.", "The orchestrator decides if it is academic, research or both.", "The agents query courses, programs, faculty and research.",
         "UC8 splits the results into verified facts and gaps and flags shared course codes.", "If an LLM is configured it writes the answer from those facts, otherwise a data-only answer is built.",
         "The system shows the answer with links to the pages it used."],
        ["3a. Nothing found: the answer says no matching records exist.", "5a. The LLM fails or is not set: the data-only answer is shown.", "1a. Too many questions in a minute: 429, try again shortly."],
        "The student has an answer and knows what is verified and what is not.")
usecase("UC11", "Create a teammate profile (F8)", "Student", "Become discoverable to project teams.", "The student is not already listed, or wants another profile.",
        "The student presses Create a profile.",
        ["The student fills name, email, programme, year, skills, interests, roles, availability and visibility.", "The system validates and saves the profile.",
         "The system shows the ownership key once and saves it in the browser.", "The student lands on their profile page."],
        ["2a. A field is invalid: the form shows the server's message, nothing is saved.", "2b. Sign-in is required by the settings and the student is not signed in: 401."],
        "A profile exists and the student can manage it with the key or by signing in.")
usecase("UC13", "Post a project (F8)", "Student", "Find teammates for a project.", "The student has a profile.", "The student presses Post a project.",
        ["The student picks their profile and fills title, description, skills, roles and number of spots.", "The system checks the profile key or sign-in.",
         "The system saves the project as OPEN with the student as lead, and shows the project key once."],
        ["2a. Wrong or missing key: 403, nothing saved.", "1a. Too short title or description: the form shows the message."], "An OPEN project is listed under Teammates.")
usecase("UC14", "View suggested matches, including UC15 (F9, F10)", "Student (project owner)", "See which students fit the project.", "The project is OPEN.",
        "The owner opens their project.", ["The system scores every listed, active profile with the five rules.", "UC15 writes the reason for each score.",
         "The system shows the candidates ranked, with the reason and the missing skills they bring."],
        ["1a. No profiles qualify: the page says no one matches yet."], "The owner can open promising profiles.")
usecase("UC16", "Express interest in a project (F11)", "Student", "Ask to join a project.", "The project is OPEN and the student has a profile.",
        "The student presses Express Interest.", ["The student picks their profile and adds a role and message.", "The system checks the key or sign-in, that the project is open and the student is not a member or already waiting.",
                                                   "The system saves a PENDING request and notifies the owner."],
        ["2a. Wrong key: 403.", "2b. Already requested or already a member, or project closed: 400 with the reason."], "A PENDING request waits for the owner.")
usecase("UC18", "Respond to interest requests (F11)", "Project owner", "Accept or decline a request.", "The owner has the project key or is signed in as the owner.",
        "The owner opens Manage this project.", ["The system lists the requests.", "The owner approves or rejects a PENDING request.",
                                                  "On approval the system adds the member, reduces the spots, shares emails and notifies the applicant.", "If no spots are left the project closes and the owner is notified."],
        ["2a. The request is not PENDING any more: 400.", "2b. Wrong key: 403.", "2c. Approving when the project is closed: 400."], "The request is decided and the team is up to date.")
usecase("UC21", "Sign in with GIKI account (F17)", "Student; Google sign-in (secondary)", "Manage own records without keys.", "Sign-in is configured.",
        "The student presses Sign in.", ["Google returns an ID token.", "The system checks it with Google and requires a verified giki.edu.pk email.", "The system returns a signed session valid for 7 days.", "The app loads the student's profiles."],
        ["2a. Other domain, other app or unverified email: 401.", "1a. Sign-in turned off: the button is not shown, a direct call gets 503."], "The student is signed in.")
usecase("UC22", "Rebuild the dataset (F1, F15)", "Data curator", "Refresh or extend the academic data.", "The scripts and Python are installed.",
        "New pages or prospectus are available, or data needs fixing.", ["The curator runs the fetch script (polite, cached).", "The curator runs the supplement builder.", "The pipeline cleans, merges, validates and writes the data and curation queue.", "The server rebuilds on its next start."],
        ["1a. giki.edu.pk unreachable: cached pages are kept and the run can be repeated later.", "3a. Validation errors: they are reported and the curator fixes them."], "Processed data is up to date with its sources.")

# ---------------------------------------------------------------------------
# 6 NFRs
# ---------------------------------------------------------------------------
H("6. Non-Functional Requirements")
H("6.1 How the Requirements Are Grouped", 2)
P("Sommerville splits non-functional requirements into product, organisational and external ones [2, Sec. 4.1.2]. Sections 6.2 to 6.7 are product requirements and Section 6.8 covers the other two. Every requirement has a number or a clear pass or fail check, and the last column says how it is verified: test (T), demonstration (D), inspection (I) or analysis (A). Numbers marked target have not been measured yet.")


def nfr(title, caption, rows):
    H(title, 2)
    table(caption, ["ID", "Requirement", "Priority", "Verify"], rows, widths=[0.95, 4.2, 0.65, 0.55], size=9.5)


nfr("6.2 Performance and Capacity", "Performance and capacity requirements", [
    ("NFR-PER-1", "95% of catalogue API requests shall answer within 1 second on the demo machine with 20 users at once. Target.", "Should", "A"),
    ("NFR-PER-2", "The server shall start and load all datasets and the graph within 10 seconds.", "Should", "T"),
    ("NFR-PER-3", "A data-only assistant answer shall return within 2 seconds; an LLM answer within 20 seconds or fall back.", "Should", "T"),
    ("NFR-PER-4", "Lists shall page results (50 per page by default) instead of sending the whole catalogue.", "Must", "I"),
    ("NFR-PER-5", "The system shall handle the full catalogue (994 courses, 181 faculty, 3,017 publications) with no code changes.", "Must", "T")])
nfr("6.3 Security and Privacy", "Security and privacy requirements", [
    ("NFR-SEC-1", "Every owner action shall require the right ownership key or the signed-in owner, checked on the server.", "Must", "T"),
    ("NFR-SEC-2", "Ownership keys shall be 128-bit random values compared in constant time, and shall never appear in public responses or logs.", "Must", "T, I"),
    ("NFR-SEC-3", "Emails shall never appear in public profile, list or recommendation responses.", "Must", "T"),
    ("NFR-SEC-4", "API keys and the session secret shall come only from environment variables and shall not be in Git history.", "Must", "I"),
    ("NFR-SEC-5", "Per IP, the system shall limit the assistant to 15, sign-in to 10 and teammate writes to 40 requests per minute and answer 429 above that.", "Should", "T"),
    ("NFR-SEC-6", "Session tokens shall be signed with HMAC-SHA256 and rejected if changed or expired.", "Must", "T"),
    ("NFR-SEC-7", "The system shall store only the profile fields needed for matching and no registration numbers.", "Must", "I"),
    ("NFR-SEC-8", "The browser tests and CI shall run without any LLM key.", "Should", "I")])
nfr("6.4 Reliability and Data Integrity", "Reliability requirements", [
    ("NFR-REL-1", "A refused action (400, 403) shall leave stored data exactly as it was.", "Must", "T"),
    ("NFR-REL-2", "The assistant shall still answer from the data if the LLM fails or times out.", "Must", "T"),
    ("NFR-REL-3", "The pipeline shall never change the source dataset files.", "Must", "T"),
    ("NFR-REL-4", "A database from an older version shall be upgraded on startup by adding missing tables, with no data lost.", "Should", "T")])
nfr("6.5 Usability and Accessibility", "Usability requirements", [
    ("NFR-USE-1", "A first-time student shall find a course's prerequisites within 1 minute without help. Target, checked in the feedback session.", "Should", "D"),
    ("NFR-USE-2", "Pages shall work at 360 pixels wide with no sideways scrolling.", "Must", "D"),
    ("NFR-USE-3", "All functions shall be usable with the keyboard and every control shall have a text label.", "Should", "I"),
    ("NFR-USE-4", "Body text shall be at least 12px and status shall never rely only on colour.", "Should", "I")])
nfr("6.6 Maintainability and Portability", "Maintainability and portability requirements", [
    ("NFR-MNT-1", "CI shall run the backend tests, data validation, the frontend build and the browser tests on every push to main.", "Must", "I"),
    ("NFR-MNT-2", "Business rules shall live only in the server services, never only in the browser.", "Must", "I"),
    ("NFR-MNT-3", "The graph store shall be behind one service class so it can be swapped for Neo4j (CR-002).", "Should", "I"),
    ("NFR-POR-1", "The system shall run on macOS, Linux and Windows and in the provided Docker image.", "Should", "D")])
nfr("6.7 Data Accuracy and Ethics", "Data accuracy requirements", [
    ("NFR-ACC-1", "No academic value shall be invented. Missing data shall be shown as missing.", "Must", "T"),
    ("NFR-ACC-2", "Every value added by the supplement shall carry its source, and LLM help in extraction shall only be accepted when the text is rebuilt from exact source spans.", "Must", "T"),
    ("NFR-ACC-3", "The app shall not present itself as an official GIKI service.", "Must", "I")])
nfr("6.8 Organisational and External Requirements", "Organisational and external requirements", [
    ("NFR-ORG-1", "The project shall use no paid services in its default setup.", "Must", "I"),
    ("NFR-ORG-2", "The fetch script shall respect robots.txt and wait between requests.", "Must", "I"),
    ("NFR-EXT-1", "Only metadata and links shall be stored for papers and CourseHub material.", "Must", "I"),
    ("NFR-EXT-2", "LLM providers shall be used within their terms and quotas.", "Must", "I")])
H("6.9 Relative Priority of Quality Attributes", 2)
P("When two quality attributes pull in different directions this order settles it, most important first:")
numbered(["Data accuracy. A wrong fact shown as verified does more damage than anything else, so the zero-invention rule wins.",
          "Privacy and security. Keys, hidden emails and server checks come before convenience.",
          "Reliability. The assistant falls back to data-only answers rather than failing.",
          "Usability. It only helps if students actually use it.",
          "Maintainability, then performance, then portability."])

# ---------------------------------------------------------------------------
# 7 Data
# ---------------------------------------------------------------------------
H("7. Data Requirements")
H("7.1 Data Model", 2)
P("GIKI Nexus keeps two kinds of data. Academic data is a set of JSON files rebuilt by the pipeline and loaded into memory. Teammate data is in SQLite. Sommerville shows a UML class diagram without operations can be used as a semantic data model [2, Sec. 5.3.1], so that is what Figure 7 uses, and Figure 8 shows the same model in crow's foot notation because most people know databases through ER diagrams.")
figure(u("08-data-model-stores"), "Data model of the teammate tables and the academic datasets", width=6.3)
figure(u("24-er-diagram-crows-foot"), "Entity-relationship diagram of GIKI Nexus in crow's foot notation", width=6.0)
P("A profile owns zero or more projects. Members and interest requests belong to a project and are shown as composition, since they mean nothing without it. Notifications belong to a profile. The academic data has no foreign keys in a database sense so the pipeline checks every link (DR-2).")
H("7.2 Data Dictionary", 2)
table("Main fields of a student profile (student_profiles)", ["Field", "Type and limits", "Notes"], [
    ("id", "String, std_ + 12 hex", "Primary key."), ("display_name", "2 to 100 characters", "Hidden when visibility is ANONYMOUS."),
    ("email", "String", "Private, shared only after approval."), ("programme, academic_year", "String; 1 to 4", "Used in matching."),
    ("technical_skills, research_interests, preferred_domains, preferred_roles", "JSON lists of text", "Compared after normalisation."),
    ("availability", "Text, for example 10-15 hrs/week", "Scored out of 15."), ("visibility", "PUBLIC, ANONYMOUS, UNLISTED", "UNLISTED never appears in matching."),
    ("contact_preference", "UPON_REQUEST, OPEN, DISABLED", "DISABLED never shares email."), ("ownership_key", "32 hex characters", "Never returned after creation."),
], widths=[2.2, 1.9, 2.1], size=9.5)
table("Main fields of a project and an interest request", ["Field", "Type and limits", "Notes"], [
    ("projects.title", "3 to 150 characters", ""), ("projects.additional_members_needed", "0 to 10", "Falls by one on each approval."),
    ("projects.status", "OPEN, CLOSED, COMPLETED", "Closes automatically at 0 spots."), ("project_interests.status", "PENDING, APPROVED, REJECTED, WITHDRAWN", "Only PENDING can change."),
    ("notifications.kind", "INTEREST_RECEIVED, INTEREST_APPROVED, INTEREST_REJECTED, INTEREST_WITHDRAWN, MEMBER_REMOVED, MEMBER_LEFT, PROJECT_FILLED", ""),
], widths=[2.2, 2.5, 1.5], size=9.5)
H("7.3 Allowed Values", 2)
table("Enumerated values", ["Enumeration", "Values"], [
    ("Course level", "undergraduate, graduate"), ("Degree level", "BS, MS, PhD"), ("Unit type", "faculty, department"),
    ("Faculty status", "active, on_leave, on_study_leave"), ("Publication type", "journal, conference, book_or_chapter, patent, unspecified"),
    ("Question type", "academic, research, hybrid"), ("Profile visibility, contact preference, project status, interest status, notification kind", "See Table 43 and 44."),
], widths=[2.6, 3.6])
H("7.4 Business Rules", 2)
table("Business rules", ["ID", "Rule"], [
    ("BR-1", "Only the owner of a profile (key or sign-in) can act as that profile, including sending interest requests."),
    ("BR-2", "Only the owner of a project can approve, reject, edit, close or remove members."),
    ("BR-3", "A decision on an interest request is final. Only PENDING requests can be approved, rejected or withdrawn."),
    ("BR-4", "A student cannot have two open requests for the same project or request a project they are in."),
    ("BR-5", "Emails are shared only between the two sides of an approved request."),
    ("BR-6", "The project owner cannot be removed from their own project."),
    ("BR-7", "A course's unit comes from the prospectus where stated, otherwise from its code prefix, and the source is recorded."),
    ("BR-8", "A supplement value never overwrites an existing value."),
], widths=[0.7, 5.5])
H("7.5 Data Requirements", 2)
table("Data requirements", ["ID", "Requirement"], [
    ("DR-1", "Every academic record shall keep its source (URL, prospectus page or CourseHub)."),
    ("DR-2", "The pipeline shall check that every unit, faculty and course reference points to an existing record."),
    ("DR-3", "Raw and seed files shall not be modified by any script."),
    ("DR-4", "Times shall be stored in UTC."),
], widths=[0.7, 5.5])

# ---------------------------------------------------------------------------
# 8 Models
# ---------------------------------------------------------------------------
H("8. System Models")
P("Pressman treats the requirements model as scenario-based, class-based, behavioural and flow-oriented views [1, Ch. 9 to 11] and Sommerville splits it in a similar way [2, Ch. 5], so this section follows the same grouping. Every diagram was checked against the code on main and the editable draw.io files come with this document (Appendix B).")
H("8.1 Scenario-Based Models", 2)
P("The use case diagram (Figure 3) and Section 5 are the main scenario models. Figure 9 is an activity diagram of the teammate workflow with one swimlane per role and one for the system [1, Sec. 9.3.2], and Figure 10 is an interaction overview that ties the sequence diagrams together.")
figure(u("03-activity-teammate-workflow-swimlanes"), "Activity diagram of the teammate workflow with swimlanes", width=6.0)
figure(u("18-interaction-overview-teammate-workflow"), "Interaction overview of the teammate workflow", width=5.0)
H("8.2 Flow-Oriented Models", 2)
P("Figure 11 is the level 0 DFD, with GIKI Nexus as one process and the people and systems around it as external entities. Figure 12 opens it up the way Sommerville does, as an activity diagram with object nodes [2, Sec. 5.4.1], for the two flows that matter most: rebuilding the dataset and answering a question.")
figure(u("26-dfd-level-0-context"), "Level 0 data-flow diagram (context level)", width=6.0)
figure(u("04-data-flow-model-activity-form"), "Data flows inside process 0, drawn as an activity diagram with object nodes", width=6.3)
H("8.3 Class-Based Models", 2)
P("Figure 13 is the domain model. Associations rather than attributes link the classes when the other class matters [1, App. 1]. Before writing the services I used CRC cards (Figure 14) to make sure each responsibility had one owner. Figure 15 groups the classes into analysis packages and Figure 16 is an object diagram of a project right after one approval.")
figure(u("05-class-domain-model"), "Analysis class diagram (domain model)", width=6.3)
figure(u("07-crc-cards"), "CRC cards for the main classes", width=6.3)
figure(u("10-package-analysis-packages"), "Analysis package diagram", width=5.8)
figure(u("09-object-project-after-approval"), "Object diagram of a project after one approval", width=5.8)
H("8.4 Behavioural Models", 2)
P("Figure 17 is the state machine for an interest request. It has no final state because a rejected or withdrawn student can send a fresh request. Table below is the states and stimuli table Sommerville recommends next to it [2, Sec. 5.4.2].")
figure(u("11-state-machine-interest-request"), "State machine diagram for an interest request", width=6.0)
table("Allowed status changes of an interest request", ["From", "Event", "To", "Who"], [
    ("(none)", "express interest", "PENDING", "Applicant"), ("PENDING", "approve", "APPROVED", "Project owner"),
    ("PENDING", "reject", "REJECTED", "Project owner"), ("PENDING", "withdraw", "WITHDRAWN", "Applicant"),
    ("APPROVED, REJECTED, WITHDRAWN", "any", "refused, 400", "Anyone"),
], widths=[1.9, 1.4, 1.4, 1.5])
P("Figures 18 to 22 are the sequence diagrams for the main use cases, Figure 23 shows the respond step again as a communication diagram and Figure 24 is a timing diagram of one request and its project.")
figure(u("12-sequence-ask-assistant-uc7-uc8"), "Sequence diagram: ask the assistant (UC7, UC8)", width=6.3)
figure(u("13-sequence-create-profile-and-project-uc11-uc13"), "Sequence diagram: create profile and post project (UC11, UC13)", width=6.0)
figure(u("14-sequence-express-interest-and-respond-uc16-uc18"), "Sequence diagram: express interest and respond (UC16, UC18)", width=6.0)
figure(u("15-sequence-view-matches-uc14-uc15"), "Sequence diagram: view suggested matches (UC14, UC15)", width=6.0)
figure(u("16-sequence-sign-in-uc21"), "Sequence diagram: sign in with GIKI account (UC21)", width=6.0)
figure(u("17-communication-respond-to-interest-uc18"), "Communication diagram: respond to interest (UC18)", width=6.0)
figure(u("19-timing-interest-and-project"), "Timing diagram of interest i1 and project p1", width=6.0)

# ---------------------------------------------------------------------------
# 9 Design views
# ---------------------------------------------------------------------------
H("9. Architectural and Design Views")
P("Strictly speaking these belong in the design package (D5). They are kept here because they show how the constraints in Section 2.6 are met, and the full UML set was prepared with this SRS. They may still be refined in D5.")
figure(u("06-class-design-services"), "Design class diagram of the server services", width=6.3)
P("Route handlers call the services, which do every check. OwnershipError is a PermissionError and the routes turn it into 403 in one place.")
figure(u("20-component"), "Component diagram", width=6.2)
figure(u("21-composite-structure"), "Composite structure of the FastAPI application", width=6.0)
figure(u("22-deployment"), "Deployment diagram", width=6.2)
figure(u("23-profile-giki-nexus-stereotypes"), "Profile diagram of the stereotypes used in the models", width=6.0)

# ---------------------------------------------------------------------------
# 10 Verification
# ---------------------------------------------------------------------------
H("10. Verification and Traceability")
H("10.1 Acceptance Criteria", 2)
P("These are taken from Section 6 of the Scope Document [6] and tied to the requirements they cover. F12 (testing and feedback) is delivered through this section and the test report (D10).")
table("Acceptance criteria for release 1.0", ["Feature", "Acceptance criterion", "Requirements"], [
    ("Data audit (D4)", "Data dictionary lists available and missing fields; imported records checked for duplicates, ids and sources.", "FR-1.x, DR-1, DR-2"),
    ("Knowledge graph", "Sample courses and faculty imported, key relationships queryable, unverified records not shown as verified.", "FR-2.x"),
    ("Academic search", "Prepared searches return relevant results; empty searches show a message.", "FR-3.x"),
    ("Research discovery", "Research interests and publications shown with source links; gaps marked.", "FR-4.x"),
    ("Agentic query", "At least five prepared questions answered with supported results, failure and empty cases handled, nothing invented.", "FR-5.x, FR-6.x"),
    ("CourseHub", "At least one CourseHub link shown for a matching course.", "FR-7.1"),
    ("Teammate profile", "Profile created, updated and removed; visibility respected.", "FR-8.x"),
    ("Matching", "Matches follow the documented rules with explanations; no-match handled.", "FR-9.x, FR-10.x"),
    ("Interest and privacy", "Interest sent; contact details not shown before approval.", "FR-11.x, NFR-SEC-3"),
    ("Integrated prototype", "Documented start steps work; both workflows demonstrated end to end.", "NFR-MNT-1, NFR-POR-1"),
], widths=[1.3, 3.5, 1.4], size=9.5)
H("10.2 Traceability Matrix", 2)
table("Requirements traceability matrix", ["Feature", "Requirements", "Use cases", "Models", "Verification"], [
    ("F1, F15", "FR-1.x, FR-15.x", "UC22, UC23", "Fig. 12", "Pipeline and supplement tests, CI validation step"),
    ("F2", "FR-2.x", "UC6", "Fig. 13, 7", "Graph count tests"),
    ("F3", "FR-3.x", "UC1 to UC3", "Fig. 3", "Academic API tests, browser test for CS222"),
    ("F4", "FR-4.x", "UC4, UC5", "Fig. 13", "Repository and API tests"),
    ("F5, F6", "FR-5.x, FR-6.x", "UC7, UC8", "Fig. 18, 12", "Assistant tests, browser test"),
    ("F7", "FR-7.x", "UC9", "Fig. 13", "API tests"),
    ("F8", "FR-8.x", "UC11 to UC13", "Fig. 19", "Teammate API and workflow tests"),
    ("F9, F10", "FR-9.x, FR-10.x", "UC14, UC15", "Fig. 21", "Matching tests"),
    ("F11", "FR-11.x", "UC16 to UC19", "Fig. 17, 20, 23", "Workflow tests, browser full-flow test"),
    ("F16 to F18", "FR-16.x to FR-18.x", "UC10, UC20, UC21", "Fig. 22", "Notification and sign-in tests"),
], widths=[0.8, 1.3, 1.1, 1.0, 2.0], size=9)
P("At the time of writing 164 automated backend tests and 7 browser tests pass on main.")

# ---------------------------------------------------------------------------
# 11 Evolution, appendices, references
# ---------------------------------------------------------------------------
H("11. System Evolution")
P("Sommerville's structure includes a section on expected changes so designers avoid choices that make them hard [2, Sec. 4.4]. These are already expected after release 1.0, none of them is in the current scope.")
numbered(["Document retrieval (F14). A small vector store over selected papers and syllabi so the assistant can quote text, not just metadata.",
          "Neo4j. If the graph grows or needs richer queries, the graph service can be moved to Neo4j (CR-002).",
          "Real institutional sign-in, if GIKI ever gives access, replacing ownership keys.",
          "More course descriptions. 412 of 994 courses still have none because giki.edu.pk does not publish them; departments could be asked directly.",
          "Teaching assignments from CourseHub's database, which would add who teaches which course.",
          "Email notifications, once there is a mail service that fits the zero budget."])
H("Appendix A: Open Issues (To Be Determined List)", 1)
table("Open issues at the time of writing", ["ID", "Issue", "Status"], [
    ("OI-1", "Ownership keys can be lost; sign-in fixes this but needs a Google client ID.", "Accepted for the demo."),
    ("OI-2", "Performance targets (NFR-PER-1, NFR-PER-3) not measured yet.", "For the test report (D10)."),
    ("OI-3", "Student feedback session not run yet (NFR-USE-1).", "Planned before the final demo."),
    ("OI-4", "Graduate courses mostly have titles only.", "giki.edu.pk does not publish them."),
    ("OI-5", "21 source conflicts (for example CS221 with two names) need a department's answer.", "Listed in supplement.json."),
    ("OI-6", "The instructor's surname is Ahmed in the Scope Document and Khan in another course document.", "To confirm."),
], widths=[0.6, 3.9, 1.7])
H("Appendix B: Diagram Files and Notation Sources", 1)
P("All 26 diagrams were drawn as draw.io files with stock UML shapes, so every box and label can be edited. The files come with this SRS: one .drawio file per diagram, a combined file with one page per diagram (GIKI-Nexus-UML-all.drawio) and PNG and SVG exports.")
table("Notation sources for each diagram type", ["Diagram type", "Notation source"], [
    ("Context model", "Sommerville [2], Sec. 5.1; Pressman [1], Sec. 13.6.1"),
    ("Use case", "Pressman [1], App. 1; Sommerville [2], Sec. 5.2.1"),
    ("Activity with swimlanes", "Pressman [1], Sec. 9.3.2 and App. 1"),
    ("Level 0 DFD, data flow as activity diagram", "Pressman [1], Sec. 9.1.4; Sommerville [2], Sec. 5.4.1"),
    ("Class diagrams and data model", "Pressman [1], App. 1; Sommerville [2], Sec. 5.3"),
    ("ERD (crow's foot)", "Pressman [1], Sec. 9.1.4; crow's foot ends are the common Information Engineering form"),
    ("CRC cards, packages", "Pressman [1], Sec. 10.4 and 10.6"),
    ("State machine", "Pressman [1], App. 1 and Sec. 11.3; Sommerville [2], Sec. 5.4.2"),
    ("Sequence, communication", "Pressman [1], App. 1; Sommerville [2], Sec. 5.2.2"),
    ("Component, deployment", "Pressman [1], Sec. 14.2.2 and App. 1"),
    ("Object, interaction overview, timing, composite structure, profile", "Not in either book; standard UML 2 notation [8]"),
], widths=[2.4, 3.8])
H("References", 1)
for r in ["[1] R. S. Pressman and B. R. Maxim, Software Engineering: A Practitioner's Approach, 8th ed. New York, NY, USA: McGraw-Hill Education, 2015.",
          "[2] I. Sommerville, Software Engineering, 10th ed., Global ed. Harlow, U.K.: Pearson, 2016.",
          "[3] IEEE Recommended Practice for Software Requirements Specifications, IEEE Std 830-1998, 1998.",
          "[4] Systems and Software Engineering: Life Cycle Processes, Requirements Engineering, ISO/IEC/IEEE 29148:2018, 2018.",
          "[5] E. Swati, \"GIKI Nexus: An Agentic Knowledge Graph for Academic, Research, and Project-Team Discovery, Feasibility Report,\" version 1.0, GIKI, 11 Oct. 2026.",
          "[6] E. Swati, \"GIKI Nexus: Project Scope Document,\" version 1.0, GIKI, 22 Oct. 2026.",
          "[7] E. Swati, \"GIKI Nexus,\" GitHub repository, 2026. [Online]. Available: https://github.com/EmaanSwati001/GIKI-nexus",
          "[8] Object Management Group, OMG Unified Modeling Language, version 2.5.1, Dec. 2017. [Online]. Available: https://www.omg.org/spec/UML/2.5.1",
          "[9] Ghulam Ishaq Khan Institute, \"Undergraduate Prospectus 2025.\" [Online]. Available: https://giki.edu.pk. Accessed: Dec. 2026.",
          "[10] GIKI CourseHub. [Online]. Available: https://www.gikicoursehub.app. Accessed: Dec. 2026."]:
    P(r, size=10.5)

# Word should refresh the contents list when the file opens
settings = doc.settings.element
uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true"); settings.append(uf)
doc.save(OUT)
print("saved", OUT, "figures", FIG[0], "tables", TAB[0])
