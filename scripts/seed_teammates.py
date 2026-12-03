"""
Seed script for GIKI Nexus Teammate Finder database.
Populates realistic student profiles and collaborative capstone/research projects.
"""

import sys
from pathlib import Path

# Allow running this script directly from any directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.database.session import SessionLocal, init_db
from datetime import datetime, timedelta, timezone
from backend.app.models.teammates import (
    StudentProfile,
    Project,
    ProjectMember,
    ProjectFeedPost,
    ProjectFeedReply,
    ProfileVisibility,
    ContactPreference,
    ProjectStatus,
    ProjectType,
    generate_ownership_key,
)

SAMPLE_PROFILES = [
    {
        "id": "std_ali_khan",
        "display_name": "Ali Khan",
        "email": "ali.khan.cs22@giki.edu.pk",
        "programme": "BS Computer Science",
        "academic_year": 3,
        "technical_skills": ["Python", "PyTorch", "FastAPI", "React", "Docker"],
        "research_interests": ["Deep Learning", "Computer Vision", "Autonomous Systems"],
        "preferred_domains": ["Artificial Intelligence", "Robotics"],
        "preferred_roles": ["ML Engineer", "Backend Developer"],
        "availability": "15 hrs/week",
        "previous_experience": "Built autonomous lane detection model for GIKI Robotics Club. Finalist at IEEE RoboQuest 2024.",
        "bio": "Junior CS student passionate about applied AI and computer vision. Looking to build an impactful capstone project.",
        "project_ideas": "Autonomous drone navigation for campus security and delivery.",
        "visibility": ProfileVisibility.PUBLIC,
        "contact_preference": ContactPreference.UPON_REQUEST,
    },
    {
        "id": "std_fatima_zahra",
        "display_name": "Fatima Zahra",
        "email": "fatima.z.ai23@giki.edu.pk",
        "programme": "BS Artificial Intelligence",
        "academic_year": 2,
        "technical_skills": ["Python", "TensorFlow", "Scikit-Learn", "SQL", "Data Analysis"],
        "research_interests": ["Natural Language Processing", "Healthcare AI", "Knowledge Graphs"],
        "preferred_domains": ["Bioinformatics", "Data Science"],
        "preferred_roles": ["Data Scientist", "NLP Researcher"],
        "availability": "10-12 hrs/week",
        "previous_experience": "Research intern at Data Science Lab, analyzed clinical datasets and published workshop paper.",
        "bio": "AI Sophomore interested in medical image segmentation and conversational agents for education.",
        "project_ideas": "Multilingual AI tutor for undergraduate STEM courses.",
        "visibility": ProfileVisibility.PUBLIC,
        "contact_preference": ContactPreference.OPEN,
    },
    {
        "id": "std_hamza_tariq",
        "display_name": "Hamza Tariq",
        "email": "hamza.t.ee21@giki.edu.pk",
        "programme": "BS Electrical Engineering",
        "academic_year": 4,
        "technical_skills": ["Embedded C", "C++", "ROS", "STM32", "PCB Design", "FPGA"],
        "research_interests": ["Embedded Systems", "Robotics", "IoT Hardware"],
        "preferred_domains": ["Robotics", "Hardware Engineering", "Cyber-Physical Systems"],
        "preferred_roles": ["Hardware Lead", "Embedded Systems Engineer"],
        "availability": "20 hrs/week",
        "previous_experience": "Team Lead for GIKI Shell Eco-marathon telemetry and motor control PCB design.",
        "bio": "Final year EE student specializing in autonomous vehicle hardware and real-time control loops.",
        "project_ideas": "Smart battery management system with IoT telemetry.",
        "visibility": ProfileVisibility.PUBLIC,
        "contact_preference": ContactPreference.UPON_REQUEST,
    },
    {
        "id": "std_sara_ahmed",
        "display_name": "Sara Ahmed",
        "email": "sara.ahmed.se22@giki.edu.pk",
        "programme": "BS Software Engineering",
        "academic_year": 3,
        "technical_skills": ["TypeScript", "Next.js", "Tailwind CSS", "Node.js", "GraphQL", "UI/UX Design"],
        "research_interests": ["Human-Computer Interaction", "Distributed Systems", "Web Performance"],
        "preferred_domains": ["Web Development", "Cloud Architecture", "Mobile Apps"],
        "preferred_roles": ["Frontend Lead", "Full-Stack Developer", "UI/UX Designer"],
        "availability": "12 hrs/week",
        "previous_experience": "Developed web portals for 3 GIKI annual student societies and GDSC hackathon winner.",
        "bio": "Full-stack enthusiast focused on clean software architecture and intuitive design systems.",
        "project_ideas": "Peer collaboration and course note verification platform.",
        "visibility": ProfileVisibility.PUBLIC,
        "contact_preference": ContactPreference.OPEN,
    },
    {
        "id": "std_bilal_hassan",
        "display_name": "Bilal Hassan",
        "email": "bilal.h.me22@giki.edu.pk",
        "programme": "BS Mechanical Engineering",
        "academic_year": 3,
        "technical_skills": ["SolidWorks", "ANSYS", "MATLAB", "Computational Fluid Dynamics", "CAD/CAM"],
        "research_interests": ["Aerodynamics", "Thermal Engineering", "Robotic Actuators"],
        "preferred_domains": ["Mechanical Design", "Renewable Energy", "Aerospace"],
        "preferred_roles": ["Mechanical Design Lead", "Simulation Engineer"],
        "availability": "15 hrs/week",
        "previous_experience": "Chassis and suspension design for GIKI Formula Student racecar team.",
        "bio": "Mechanical engineering junior passionate about structural analysis, robotic mechanisms, and energy harvesting.",
        "project_ideas": "Hybrid wind-solar microturbine for remote monitoring stations.",
        "visibility": ProfileVisibility.PUBLIC,
        "contact_preference": ContactPreference.UPON_REQUEST,
    },
    {
        "id": "std_zainab_rehman",
        "display_name": "Zainab Rehman",
        "email": "zainab.r.cys23@giki.edu.pk",
        "programme": "BS Cyber Security",
        "academic_year": 2,
        "technical_skills": ["Linux", "Python", "Network Security", "Cryptography", "Wireshark", "Penetration Testing"],
        "research_interests": ["Network Defense", "Zero-Knowledge Proofs", "Secure IoT"],
        "preferred_domains": ["Cyber Security", "Blockchain"],
        "preferred_roles": ["Security Analyst", "Penetration Tester"],
        "availability": "10 hrs/week",
        "previous_experience": "Active player on Hack The Box (Top 5% Pakistan), GIKI Cyber Security Society member.",
        "bio": "Cyber Security student passionate about ethical hacking, defensive security, and firmware auditing.",
        "project_ideas": "Automated vulnerability scanner for campus smart devices.",
        "visibility": ProfileVisibility.PUBLIC,
        "contact_preference": ContactPreference.UPON_REQUEST,
    },
]

SAMPLE_PROJECTS = [
    {
        "id": "proj_campus_rover",
        "owner_id": "std_ali_khan",
        "title": "Autonomous Campus Security & Delivery Rover",
        "description": "Multi-disciplinary capstone project to build a four-wheel autonomous ground vehicle for autonomous perimeter mapping and package delivery across GIKI campus hills. Combines ROS2, SLAM, LiDAR obstacle avoidance, and computer vision object tracking.",
        "project_type": ProjectType.FYP,
        "details": {
            "is_idfyp": True,
            "hosting_unit": "FCSE",
            "supervisor_name": "Dr. Qadeer Ul Hasan",
            "co_supervisor_name": "Dr. Zaiwar Ali (FEE)",
            "fourth_member_approved": True,
            "fyp_stage": "Forming Team & Supervisor",
            "cep_attributes": [
                "Wide-ranging or conflicting technical, computing, or engineering issues",
                "High-level problem including many component parts or sub-problems",
            ],
            "sdg_goals": ["SDG 9: Industry, Innovation, and Infrastructure", "SDG 11: Sustainable Cities and Communities"],
        },
        "domains": ["Robotics", "Artificial Intelligence", "Embedded Systems"],
        "required_skills": ["ROS", "Python", "C++", "LiDAR", "SolidWorks"],
        "preferred_roles": ["Hardware Lead", "SLAM Algorithm Specialist", "Computer Vision Dev"],
        "additional_members_needed": 3,
        "status": ProjectStatus.OPEN,
    },
    {
        "id": "proj_giki_ai_tutor",
        "owner_id": "std_fatima_zahra",
        "title": "Explainable AI Course Companion & Knowledge Retrieval System",
        "description": "Building a Retrieval-Augmented Generation (RAG) platform grounded on GIKI course syllabi, verified lecture notes, and faculty research papers to give students accurate academic answers with citation links.",
        "project_type": ProjectType.RESEARCH,
        "details": {
            "faculty_advisor": "Dr. Ambreen Nazir",
            "research_domain": "Natural Language Processing & Agentic AI",
            "target_venue": "IEEE / ACL Student Research Workshop",
        },
        "domains": ["Artificial Intelligence", "Natural Language Processing", "Web Development"],
        "required_skills": ["Python", "FastAPI", "React", "Vector DB", "PyTorch"],
        "preferred_roles": ["Frontend Engineer", "Vector Database Lead", "ML Evaluation Specialist"],
        "additional_members_needed": 2,
        "status": ProjectStatus.OPEN,
    },
    {
        "id": "proj_smart_microgrid",
        "owner_id": "std_hamza_tariq",
        "title": "IoT-Enabled Campus Solar Microgrid Monitor & Load Balancer",
        "description": "Design of an intelligent energy management node that monitors rooftop solar panels on GIKI engineering blocks, forecasts power generation with edge ML, and dynamically sheds non-essential electrical loads during peak hours.",
        "project_type": ProjectType.FYP,
        "details": {
            "is_idfyp": False,
            "hosting_unit": "FEE",
            "supervisor_name": "Dr. Zaiwar Ali",
            "fourth_member_approved": False,
            "fyp_stage": "Presentation 1: Title Defense",
            "cep_attributes": [
                "Outside problems encompassed by standards and codes of practice",
                "High-level problem including many component parts or sub-problems",
            ],
            "sdg_goals": ["SDG 7: Affordable and Clean Energy", "SDG 13: Climate Action"],
        },
        "domains": ["Renewable Energy", "Embedded Systems", "IoT"],
        "required_skills": ["Embedded C", "STM32", "MQTT", "Python", "PCB Design"],
        "preferred_roles": ["Firmware Developer", "Dashboard Developer", "Power Electronics Engineer"],
        "additional_members_needed": 2,
        "status": ProjectStatus.OPEN,
    },
    {
        "id": "proj_secure_peer_vault",
        "owner_id": "std_zainab_rehman",
        "title": "Decentralized Academic Credential & Past Paper Verification Vault",
        "description": "A zero-knowledge cryptographic protocol for students to publish and verify academic solutions, course evaluations, and project milestones without revealing private student identities or leaking exam material.",
        "project_type": ProjectType.HACKATHON,
        "details": {
            "event_name": "Softec / Cyber Security Hackathon",
            "format": "In-Person",
            "prize_or_track": "Cyber Security & Web3 Track",
        },
        "domains": ["Cyber Security", "Cryptography", "Software Engineering"],
        "required_skills": ["Python", "Cryptography", "TypeScript", "Node.js"],
        "preferred_roles": ["Cryptographic Protocol Dev", "Full-Stack Dev"],
        "additional_members_needed": 2,
        "status": ProjectStatus.OPEN,
    },
]


SAMPLE_FEED_POSTS = [
    {
        "id": "post_rover_idfyp",
        "author_profile_id": "std_ali_khan",
        "project_id": "proj_campus_rover",
        "project_type": ProjectType.FYP,
        "post_kind": "RECRUITING",
        "content": (
            "Putting together an IDFYP team for an Autonomous Campus Delivery & Security Rover! "
            "We already have coordinator pre-clearance for a 4-member cross-discipline group (FCSE + FEE + FME). "
            "Looking for someone comfortable with ROS2 / SLAM or SolidWorks chassis design before 6th-semester registration closes."
        ),
        "tags": ["IDFYP", "ROS2", "Robotics", "ComputerVision"],
        "likes_count": 14,
        "hours_ago": 3,
    },
    {
        "id": "post_rag_research",
        "author_profile_id": "std_fatima_zahra",
        "project_id": "proj_giki_ai_tutor",
        "project_type": ProjectType.RESEARCH,
        "post_kind": "MILESTONE",
        "content": (
            "Just finished benchmarking hybrid retrieval on GIKI course syllabi + research abstracts for our NLP research paper! "
            "Reranking bumped citation precision by ~18%. Looking for one more teammate interested in RAG evaluation & React dashboards."
        ),
        "tags": ["NLP", "RAG", "ResearchPaper", "FCSE"],
        "likes_count": 11,
        "hours_ago": 7,
    },
    {
        "id": "post_microgrid_fyp",
        "author_profile_id": "std_hamza_tariq",
        "project_id": "proj_smart_microgrid",
        "project_type": ProjectType.FYP,
        "post_kind": "PITCH",
        "content": (
            "Title Defense prep for our FEE FYP: building an edge-ML solar microgrid monitor & dynamic load balancer for campus blocks. "
            "Need an embedded/STM32 firmware dev and someone to build the live telemetry dashboard."
        ),
        "tags": ["FEE", "FYP", "Embedded", "SmartGrid", "SDG7"],
        "likes_count": 9,
        "hours_ago": 15,
    },
    {
        "id": "post_softec_hack",
        "author_profile_id": "std_zainab_rehman",
        "project_id": "proj_secure_peer_vault",
        "project_type": ProjectType.HACKATHON,
        "post_kind": "RECRUITING",
        "content": (
            "Forming a fast-moving squad for the upcoming Security & Web3 Hackathon track! "
            "We're building a zero-knowledge academic credential & past-paper verification vault. "
            "Need a TypeScript/React frontend builder who loves shipping in 48-hour sprints."
        ),
        "tags": ["Hackathon", "CyberSecurity", "ZeroKnowledge", "TypeScript"],
        "likes_count": 17,
        "hours_ago": 24,
    },
    {
        "id": "post_cs222_course",
        "author_profile_id": "std_sara_ahmed",
        "project_id": None,
        "project_type": ProjectType.COURSE,
        "post_kind": "SHOWCASE",
        "content": (
            "Built an interactive A* and Dijkstra pathfinding visualizer over the GIKI campus map for our Data Structures (CS222) semester project! "
            "Happy to share the graph JSON layout if anyone else is working on campus-routing projects."
        ),
        "tags": ["CS222", "DataStructures", "OpenSource", "Visualization"],
        "likes_count": 21,
        "hours_ago": 36,
    },
    {
        "id": "post_cfd_question",
        "author_profile_id": "std_bilal_hassan",
        "project_id": None,
        "project_type": ProjectType.GENERAL,
        "post_kind": "QUESTION",
        "content": (
            "Anyone in FME or FCSE experimenting with Physics-Informed Neural Networks (PINNs) for airflow/thermal simulations? "
            "Would love to brainstorm combining ANSYS CFD meshes with PyTorch surrogate models."
        ),
        "tags": ["CFD", "FME", "PINNs", "Simulation"],
        "likes_count": 8,
        "hours_ago": 48,
    },
]

SAMPLE_FEED_REPLIES = [
    {
        "id": "rep_rover_1",
        "post_id": "post_rover_idfyp",
        "author_profile_id": "std_bilal_hassan",
        "content": "I've been designing suspension & chassis assemblies in SolidWorks for Formula Student — happy to help on the mechanical side if IDFYP needs an FME member!",
        "hours_ago": 2,
    },
    {
        "id": "rep_rover_2",
        "post_id": "post_rover_idfyp",
        "author_profile_id": "std_ali_khan",
        "content": "Awesome! Send an interest request on the Autonomous Rover project page so we can review roles and coordinate Dean/HoD endorsements.",
        "hours_ago": 1,
    },
    {
        "id": "rep_cs222_1",
        "post_id": "post_cs222_course",
        "author_profile_id": "std_fatima_zahra",
        "content": "This looks super clean — campus graph routing would pair really well with a conversational campus guide!",
        "hours_ago": 28,
    },
]


def _seed_feed_posts(db):
    if db.query(ProjectFeedPost).count() > 0:
        return
    now = datetime.now(timezone.utc)
    valid_profiles = {p.id for p in db.query(StudentProfile.id).all()}
    valid_projects = {p.id for p in db.query(Project.id).all()}
    added_posts = 0
    for item in SAMPLE_FEED_POSTS:
        if item["author_profile_id"] not in valid_profiles:
            continue
        proj_id = item["project_id"] if item["project_id"] in valid_projects else None
        created = now - timedelta(hours=item["hours_ago"])
        db.add(
            ProjectFeedPost(
                id=item["id"],
                author_profile_id=item["author_profile_id"],
                project_id=proj_id,
                project_type=item["project_type"],
                post_kind=item["post_kind"],
                content=item["content"],
                tags=item["tags"],
                likes_count=item["likes_count"],
                created_at=created,
                updated_at=created,
            )
        )
        added_posts += 1
    db.flush()
    for rep in SAMPLE_FEED_REPLIES:
        if rep["author_profile_id"] not in valid_profiles:
            continue
        created = now - timedelta(hours=rep["hours_ago"])
        db.add(
            ProjectFeedReply(
                id=rep["id"],
                post_id=rep["post_id"],
                author_profile_id=rep["author_profile_id"],
                content=rep["content"],
                created_at=created,
            )
        )
    if added_posts:
        db.commit()


def seed():
    init_db()
    db = SessionLocal()
    try:
        # Check if already seeded
        existing_count = db.query(StudentProfile).count()
        if existing_count > 0:
            # Backfill project_type/details on untouched default sample projects after upgrade
            sample_by_id = {p["id"]: p for p in SAMPLE_PROJECTS}
            updated_samples = 0
            for proj in db.query(Project).filter(Project.id.in_(list(sample_by_id.keys()))).all():
                if proj.project_type == ProjectType.GENERAL and not proj.details:
                    s = sample_by_id[proj.id]
                    proj.project_type = s["project_type"]
                    proj.details = s["details"]
                    updated_samples += 1
            if updated_samples:
                db.commit()
            _seed_feed_posts(db)
            print(f"Teammates DB already has {existing_count} student profiles.")
            return

        print("Seeding student profiles...")
        profiles_map = {}
        for pdata in SAMPLE_PROFILES:
            profile = StudentProfile(
                id=pdata["id"],
                display_name=pdata["display_name"],
                email=pdata["email"],
                programme=pdata["programme"],
                academic_year=pdata["academic_year"],
                technical_skills=pdata["technical_skills"],
                research_interests=pdata["research_interests"],
                preferred_domains=pdata["preferred_domains"],
                preferred_roles=pdata["preferred_roles"],
                availability=pdata["availability"],
                previous_experience=pdata.get("previous_experience"),
                bio=pdata.get("bio"),
                project_ideas=pdata.get("project_ideas"),
                visibility=pdata["visibility"],
                contact_preference=pdata["contact_preference"],
                is_active=True,
                ownership_key=generate_ownership_key(),
            )
            db.add(profile)
            profiles_map[pdata["id"]] = profile

        db.commit()

        print("Seeding projects...")
        for proj_data in SAMPLE_PROJECTS:
            project = Project(
                id=proj_data["id"],
                owner_id=proj_data["owner_id"],
                title=proj_data["title"],
                description=proj_data["description"],
                project_type=proj_data.get("project_type", ProjectType.GENERAL),
                details=proj_data.get("details", {}),
                domains=proj_data["domains"],
                required_skills=proj_data["required_skills"],
                preferred_roles=proj_data["preferred_roles"],
                additional_members_needed=proj_data["additional_members_needed"],
                status=proj_data["status"],
                ownership_key=generate_ownership_key(),
            )
            db.add(project)

            # Add owner as initial project member
            member = ProjectMember(
                project_id=proj_data["id"],
                profile_id=proj_data["owner_id"],
                role="Project Lead / Creator",
            )
            db.add(member)

        db.commit()
        _seed_feed_posts(db)
        print(f"Successfully seeded {len(SAMPLE_PROFILES)} profiles and {len(SAMPLE_PROJECTS)} projects into teammates.db!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
