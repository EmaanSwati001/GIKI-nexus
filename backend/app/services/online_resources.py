"""
Curated & dynamic online course / YouTube learning resource recommender
for GIKI Nexus AI Academic Assistant.

Pairs GIKI-specific catalog & research results with widely recognized online
courses (Coursera, MIT OCW, Stanford, edX, fast.ai, freeCodeCamp) and popular
YouTube lecture series/channels.
"""

from dataclasses import dataclass
from typing import Dict, List
from urllib.parse import quote_plus


@dataclass(frozen=True)
class OnlineResource:
    title: str
    provider: str
    kind: str  # "YouTube" | "Online Course" | "OpenCourseWare"
    url: str
    note: str = ""

    def to_dict(self) -> Dict[str, str]:
        return {
            "title": self.title,
            "provider": self.provider,
            "kind": self.kind,
            "url": self.url,
            "note": self.note,
        }


def _yt_search(query: str) -> str:
    return f"https://www.youtube.com/results?search_query={quote_plus(query)}"


def _coursera_search(query: str) -> str:
    return f"https://www.coursera.org/search?query={quote_plus(query)}"


def _ocw_search(query: str) -> str:
    return f"https://ocw.mit.edu/search/?q={quote_plus(query)}"


# Each entry maps topic keywords/aliases to well-known, high-signal resources.
_CURATED_CATALOG: List[Dict[str, object]] = [
    {
        "keywords": {"nlp", "natural language processing", "llm", "large language", "agentic", "transformers", "text mining"},
        "topic": "Natural Language Processing & LLMs",
        "resources": [
            OnlineResource(
                title="Stanford CS224N: Natural Language Processing with Deep Learning",
                provider="Stanford Online (YouTube)",
                kind="YouTube",
                url=_yt_search("Stanford CS224N Natural Language Processing with Deep Learning"),
                note="Gold-standard university lecture series covering word embeddings, transformers, and LLMs",
            ),
            OnlineResource(
                title="Natural Language Processing Specialization",
                provider="DeepLearning.AI on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/specializations/natural-language-processing",
                note="Hands-on sequence covering classification, sequence models, attention, and transformers",
            ),
            OnlineResource(
                title="Hugging Face NLP & LLM Course",
                provider="Hugging Face",
                kind="Online Course",
                url="https://huggingface.co/learn/nlp-course",
                note="Practical open-source guide to Transformers, fine-tuning, and modern NLP pipelines",
            ),
            OnlineResource(
                title="Let's Build GPT / Neural Networks: Zero to Hero",
                provider="Andrej Karpathy (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@AndrejKarpathy",
                note="Deep intuitive walkthroughs building neural networks and GPT from scratch",
            ),
        ],
    },
    {
        "keywords": {"machine learning", "ml", "supervised learning", "scikit", "regression", "classification"},
        "topic": "Machine Learning",
        "resources": [
            OnlineResource(
                title="Machine Learning Specialization (Andrew Ng)",
                provider="DeepLearning.AI & Stanford on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/specializations/machine-learning-introduction",
                note="Most popular foundational ML course covering supervised/unsupervised learning and best practices",
            ),
            OnlineResource(
                title="StatQuest with Josh Starmer — Machine Learning Playlist",
                provider="StatQuest (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@statquest",
                note="Clear visual explanations of ML algorithms, trees, SVMs, PCA, and statistics",
            ),
            OnlineResource(
                title="Stanford CS229: Machine Learning",
                provider="Stanford Online (YouTube)",
                kind="YouTube",
                url=_yt_search("Stanford CS229 Machine Learning"),
                note="Rigorous university-level mathematical treatment of machine learning",
            ),
            OnlineResource(
                title="Kaggle Learn: Intro & Intermediate Machine Learning",
                provider="Kaggle",
                kind="Online Course",
                url="https://www.kaggle.com/learn",
                note="Interactive micro-courses with hands-on Python notebooks",
            ),
        ],
    },
    {
        "keywords": {"deep learning", "dl", "neural network", "neural networks", "pytorch", "tensorflow"},
        "topic": "Deep Learning",
        "resources": [
            OnlineResource(
                title="Deep Learning Specialization",
                provider="DeepLearning.AI on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/specializations/deep-learning",
                note="Foundational series on neural networks, CNNs, RNNs, and sequence models",
            ),
            OnlineResource(
                title="3Blue1Brown — Neural Networks Series",
                provider="3Blue1Brown (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@3blue1brown",
                note="Best visual intuition for backpropagation, gradient descent, and attention",
            ),
            OnlineResource(
                title="Practical Deep Learning for Coders",
                provider="fast.ai",
                kind="Online Course",
                url="https://course.fast.ai/",
                note="Top-down, code-first course using PyTorch for real-world models",
            ),
            OnlineResource(
                title="MIT 6.S191: Introduction to Deep Learning",
                provider="MIT (YouTube)",
                kind="YouTube",
                url=_yt_search("MIT 6.S191 Introduction to Deep Learning"),
                note="Fast-paced modern deep learning bootcamp updated yearly",
            ),
        ],
    },
    {
        "keywords": {"computer vision", "cv", "image processing", "object detection", "cnn"},
        "topic": "Computer Vision",
        "resources": [
            OnlineResource(
                title="Stanford CS231n: Deep Learning for Computer Vision",
                provider="Stanford Online (YouTube)",
                kind="YouTube",
                url=_yt_search("Stanford CS231n Deep Learning for Computer Vision"),
                note="Classic university course covering CNNs, object detection, and segmentation",
            ),
            OnlineResource(
                title="First Principles of Computer Vision",
                provider="Columbia University / Shree Nayar (YouTube)",
                kind="YouTube",
                url=_yt_search("First Principles of Computer Vision Shree Nayar"),
                note="Comprehensive fundamentals from image formation and features to 3D vision",
            ),
            OnlineResource(
                title="Computer Vision & Image Processing",
                provider="Coursera",
                kind="Online Course",
                url=_coursera_search("computer vision"),
                note="Structured specialization tracks with OpenCV and PyTorch labs",
            ),
        ],
    },
    {
        "keywords": {"artificial intelligence", "ai", "reinforcement learning", "search algorithms", "expert systems"},
        "topic": "Artificial Intelligence",
        "resources": [
            OnlineResource(
                title="CS50's Introduction to Artificial Intelligence with Python",
                provider="Harvard (edX / YouTube)",
                kind="Online Course",
                url="https://cs50.harvard.edu/ai/",
                note="Hands-on projects in search, knowledge representation, optimization, and ML",
            ),
            OnlineResource(
                title="AI For Everyone / Generative AI for Everyone",
                provider="DeepLearning.AI on Coursera",
                kind="Online Course",
                url=_coursera_search("Artificial Intelligence DeepLearning.AI"),
                note="Accessible conceptual overview and modern AI workflows",
            ),
            OnlineResource(
                title="David Silver: Reinforcement Learning Course",
                provider="DeepMind / UCL (YouTube)",
                kind="YouTube",
                url=_yt_search("David Silver Reinforcement Learning"),
                note="Landmark lecture series on MDPs, Q-learning, and policy gradients",
            ),
        ],
    },
    {
        "keywords": {"data structures", "algorithms", "dsa", "algorithm", "competitive programming"},
        "topic": "Data Structures & Algorithms",
        "resources": [
            OnlineResource(
                title="MIT 6.006: Introduction to Algorithms",
                provider="MIT OpenCourseWare (YouTube)",
                kind="OpenCourseWare",
                url=_yt_search("MIT 6.006 Introduction to Algorithms"),
                note="University-level coverage of trees, graphs, hashing, and dynamic programming",
            ),
            OnlineResource(
                title="Algorithms Playlist",
                provider="Abdul Bari (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@abdul_bari",
                note="Widely loved step-by-step whiteboard explanations of sorting, graphs, and DP",
            ),
            OnlineResource(
                title="Algorithms, Part I & II (Robert Sedgewick)",
                provider="Princeton University on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/learn/algorithms-part1",
                note="Classic rigorous course with practical coding assignments",
            ),
            OnlineResource(
                title="NeetCode — Data Structures & Coding Interview Roadmap",
                provider="NeetCode (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@NeetCode",
                note="Pattern-based problem solving for trees, graphs, and dynamic programming",
            ),
        ],
    },
    {
        "keywords": {"database", "databases", "dbms", "sql", "relational"},
        "topic": "Databases & SQL",
        "resources": [
            OnlineResource(
                title="CMU 15-445: Database Systems (Andy Pavlo)",
                provider="Carnegie Mellon (YouTube)",
                kind="YouTube",
                url=_yt_search("CMU 15-445 Database Systems"),
                note="Top university course on storage engines, indexing, transactions, and query planning",
            ),
            OnlineResource(
                title="SQL & Relational Databases Full Course",
                provider="freeCodeCamp (YouTube)",
                kind="YouTube",
                url=_yt_search("freeCodeCamp SQL Full Course"),
                note="Practical end-to-end SQL tutorial for beginners and projects",
            ),
            OnlineResource(
                title="Databases and SQL for Data Science / Meta Database Engineer",
                provider="Coursera",
                kind="Online Course",
                url=_coursera_search("databases SQL"),
                note="Hands-on schema design, normalization, and SQL querying",
            ),
        ],
    },
    {
        "keywords": {"operating systems", "os", "concurrency", "threads", "kernel"},
        "topic": "Operating Systems",
        "resources": [
            OnlineResource(
                title="Operating Systems Full Course",
                provider="Neso Academy / Gate Smashers (YouTube)",
                kind="YouTube",
                url=_yt_search("Neso Academy Operating Systems"),
                note="Clear conceptual walkthroughs of scheduling, deadlocks, memory, and paging",
            ),
            OnlineResource(
                title="MIT 6.828 / 6.S081: Operating System Engineering",
                provider="MIT OpenCourseWare",
                kind="OpenCourseWare",
                url=_ocw_search("Operating System Engineering"),
                note="Deep systems course built around xv6 kernel labs",
            ),
            OnlineResource(
                title="Operating Systems and You",
                provider="Coursera",
                kind="Online Course",
                url=_coursera_search("Operating Systems"),
                note="Practical OS administration, processes, and file systems",
            ),
        ],
    },
    {
        "keywords": {"computer networks", "networking", "cn", "tcp", "routing"},
        "topic": "Computer Networks",
        "resources": [
            OnlineResource(
                title="Computer Networking Complete Course",
                provider="Neso Academy / Kunal Kushwaha (YouTube)",
                kind="YouTube",
                url=_yt_search("Computer Networking Full Course"),
                note="Covers OSI/TCP-IP layers, subnetting, DNS, HTTP, and routing protocols",
            ),
            OnlineResource(
                title="Stanford CS144: Introduction to Computer Networking",
                provider="Stanford / YouTube",
                kind="YouTube",
                url=_yt_search("Stanford CS144 Computer Networking"),
                note="Rigorous protocol design and packet-level networking concepts",
            ),
            OnlineResource(
                title="The Bits and Bytes of Computer Networking",
                provider="Google on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/learn/computer-networking",
                note="Structured introduction to networking layers and troubleshooting",
            ),
        ],
    },
    {
        "keywords": {"robotics", "autonomous", "ros", "kinematics", "control systems", "control"},
        "topic": "Robotics & Control Systems",
        "resources": [
            OnlineResource(
                title="Control Bootcamp & Modern Control",
                provider="Steve Brunton (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@Eigensteve",
                note="Intuitive university-level lectures on PID, state-space, LQR, and dynamical systems",
            ),
            OnlineResource(
                title="Modern Robotics: Mechanics, Planning, and Control",
                provider="Northwestern University on Coursera / YouTube",
                kind="Online Course",
                url="https://www.coursera.org/specializations/modernrobotics",
                note="Complete specialization covering kinematics, dynamics, motion planning, and control",
            ),
            OnlineResource(
                title="ROS2 & Robotics Tutorials",
                provider="Articulated Robotics (YouTube)",
                kind="YouTube",
                url=_yt_search("Articulated Robotics ROS2"),
                note="Practical simulation, URDF, SLAM, and navigation stack tutorials",
            ),
        ],
    },
    {
        "keywords": {"thermodynamics", "heat transfer", "fluid", "cfd", "computational fluid dynamics", "mechanics"},
        "topic": "Thermodynamics, Fluid Mechanics & CFD",
        "resources": [
            OnlineResource(
                title="Fluid Mechanics & CFD Lecture Series",
                provider="Steve Brunton / Fluid Mechanics 101 (YouTube)",
                kind="YouTube",
                url=_yt_search("Fluid Mechanics 101 CFD"),
                note="Visual, engineering-focused breakdowns of Navier-Stokes, turbulence, and meshing",
            ),
            OnlineResource(
                title="MIT OpenCourseWare: Thermodynamics & Fluid Mechanics",
                provider="MIT OCW",
                kind="OpenCourseWare",
                url=_ocw_search("Thermodynamics Fluid Mechanics"),
                note="Full MIT undergraduate lecture notes, problem sets, and exams",
            ),
            OnlineResource(
                title="Engineering Thermodynamics & Heat Transfer",
                provider="Coursera / NPTEL (YouTube)",
                kind="YouTube",
                url=_yt_search("Engineering Thermodynamics full lecture series"),
                note="Step-by-step derivations, cycles, and worked engineering problems",
            ),
        ],
    },
    {
        "keywords": {"digital logic", "dld", "vlsi", "fpga", "embedded", "signal processing", "dsp", "iot", "circuits"},
        "topic": "Digital Systems, Embedded & Signal Processing",
        "resources": [
            OnlineResource(
                title="Digital Electronics & Signal Processing",
                provider="Neso Academy (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@nesoacademy",
                note="Clear modular playlists for DLD, Signals & Systems, and Microprocessors",
            ),
            OnlineResource(
                title="MIT 6.002 / Circuits & Electronics",
                provider="MIT OpenCourseWare",
                kind="OpenCourseWare",
                url=_ocw_search("Circuits and Electronics"),
                note="Classic foundational electrical engineering curriculum",
            ),
            OnlineResource(
                title="DSP & Embedded Systems Courses",
                provider="Coursera",
                kind="Online Course",
                url=_coursera_search("digital signal processing embedded systems"),
                note="Applied filtering, Fourier analysis, and microcontroller labs",
            ),
        ],
    },
    {
        "keywords": {"oop", "object oriented", "programming", "python", "c++", "software engineering", "web", "java"},
        "topic": "Programming & Software Engineering",
        "resources": [
            OnlineResource(
                title="Harvard CS50x: Introduction to Computer Science",
                provider="Harvard (edX / YouTube)",
                kind="Online Course",
                url="https://cs50.harvard.edu/x/",
                note="World-renowned intro covering C, Python, SQL, and web fundamentals",
            ),
            OnlineResource(
                title="Object-Oriented Programming & C++ / Python Playlists",
                provider="freeCodeCamp / CodeWithHarry / Cherno (YouTube)",
                kind="YouTube",
                url=_yt_search("Object Oriented Programming full course"),
                note="Project-based tutorials covering classes, inheritance, design patterns, and clean code",
            ),
            OnlineResource(
                title="Software Design and Architecture Specialization",
                provider="University of Alberta on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/specializations/software-design-architecture",
                note="Design patterns, UML, and maintainable software architecture",
            ),
        ],
    },
    {
        "keywords": {"linear algebra", "calculus", "probability", "statistics", "differential equations", "mathematics"},
        "topic": "Mathematics & Statistics",
        "resources": [
            OnlineResource(
                title="Essence of Linear Algebra & Essence of Calculus",
                provider="3Blue1Brown (YouTube)",
                kind="YouTube",
                url="https://www.youtube.com/@3blue1brown",
                note="Geometric intuition for vectors, matrices, eigenvalues, and derivatives",
            ),
            OnlineResource(
                title="MIT 18.06: Linear Algebra (Gilbert Strang)",
                provider="MIT OpenCourseWare (YouTube)",
                kind="OpenCourseWare",
                url=_yt_search("MIT 18.06 Gilbert Strang Linear Algebra"),
                note="Iconic university lecture series on linear algebra",
            ),
            OnlineResource(
                title="Mathematics for Machine Learning and Data Science",
                provider="DeepLearning.AI on Coursera",
                kind="Online Course",
                url="https://www.coursera.org/specializations/mathematics-for-machine-learning-and-data-science",
                note="Applied linear algebra, calculus, and probability for computing",
            ),
        ],
    },
]


def recommend_online_resources(
    question: str,
    search_terms: List[str],
    matched_courses: List[Dict] | None = None,
    matched_areas: List[Dict] | None = None,
    limit: int = 4,
) -> Dict[str, object]:
    """
    Return curated popular online courses & YouTube resources matching the query,
    falling back to clean YouTube / Coursera / MIT OCW search links for niche topics.
    """
    text_parts = [question.lower(), " ".join(search_terms).lower()]
    for c in (matched_courses or [])[:3]:
        text_parts.append((c.get("name") or c.get("title") or "").lower())
    for ra in (matched_areas or [])[:3]:
        text_parts.append((ra.get("label") or "").lower())
    combined = " ".join(text_parts)

    scored_buckets: List[tuple[int, Dict[str, object]]] = []
    for bucket in _CURATED_CATALOG:
        kws = bucket["keywords"]
        hits = sum(1 for kw in kws if kw in combined)
        if hits > 0:
            # Prefer exact multi-word phrase matches over short acronyms
            bonus = sum(2 for kw in kws if " " in kw and kw in combined)
            scored_buckets.append((hits + bonus, bucket))

    scored_buckets.sort(key=lambda pair: -pair[0])

    selected: List[Dict[str, str]] = []
    seen_titles = set()
    matched_topics: List[str] = []
    for _, bucket in scored_buckets[:2]:
        matched_topics.append(str(bucket["topic"]))
        for res in bucket["resources"]:  # type: ignore[index]
            if res.title not in seen_titles:
                seen_titles.add(res.title)
                selected.append(res.to_dict())
            if len(selected) >= limit:
                break
        if len(selected) >= limit:
            break

    if not selected:
        # Clean topic fallback using meaningful search terms
        topic_label = " ".join(
            t for t in search_terms if len(t) >= 3
        ).strip() or question.strip()
        if len(topic_label) > 60:
            topic_label = topic_label[:60].rsplit(" ", 1)[0]
        matched_topics.append(topic_label.title())
        selected = [
            OnlineResource(
                title=f"YouTube Courses & Lectures: {topic_label}",
                provider="YouTube",
                kind="YouTube",
                url=_yt_search(f"{topic_label} full course lectures"),
                note="Video playlists and university lecture series",
            ).to_dict(),
            OnlineResource(
                title=f"Coursera Specializations: {topic_label}",
                provider="Coursera",
                kind="Online Course",
                url=_coursera_search(topic_label),
                note="Structured university and industry courses",
            ).to_dict(),
            OnlineResource(
                title=f"MIT OpenCourseWare: {topic_label}",
                provider="MIT OCW",
                kind="OpenCourseWare",
                url=_ocw_search(topic_label),
                note="Free MIT syllabi, lecture notes, and video lectures",
            ).to_dict(),
        ]

    return {
        "topics": matched_topics,
        "resources": selected[:limit],
    }
