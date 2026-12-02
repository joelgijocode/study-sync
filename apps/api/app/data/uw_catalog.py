"""Initial UW course catalog (hand-curated; topics are typical course content, not official syllabi)."""

from __future__ import annotations

import re

UNIVERSITY = {
    "id": "uw",
    "name": "University of Washington",
    "short_name": "UW",
    "email_domain": "uw.edu",
    "timezone": "America/Los_Angeles",
}

COURSES: list[tuple[str, str, list[str]]] = [
    ("CSE 121", "Introduction to Computer Programming I",
     ["Variables and expressions", "Conditionals", "Loops", "Methods and parameters", "Arrays", "Debugging"]),
    ("CSE 122", "Introduction to Computer Programming II",
     ["ArrayLists", "File I/O", "Objects and classes", "Interfaces", "Maps and sets", "Stacks and queues"]),
    ("CSE 123", "Introduction to Computer Programming III",
     ["Recursion", "Linked lists", "Binary trees", "Inheritance", "Polymorphism", "Runtime analysis"]),
    ("CSE 154", "Web Programming",
     ["HTML and CSS", "JavaScript", "Fetch and APIs", "Node.js", "SQL databases", "Web security"]),
    ("CSE 163", "Intermediate Data Programming",
     ["Python data structures", "pandas", "Data visualization", "Machine learning basics", "Geospatial data",
      "Testing and debugging"]),
    ("CSE 311", "Foundations of Computing I",
     ["Propositional logic", "Proofs", "Induction", "Set theory", "Number theory", "Finite automata"]),
    ("CSE 373", "Data Structures and Algorithms",
     ["Asymptotic analysis", "Hash tables", "Trees and heaps", "Graphs", "Sorting", "Dynamic programming"]),
    ("INFO 200", "Intellectual Foundations of Informatics",
     ["Information models", "Classification", "User research", "Research methods", "Information ethics"]),
    ("INFO 201", "Technical Foundations of Informatics",
     ["R basics", "Data frames", "dplyr", "Data visualization", "Git and GitHub", "Web APIs"]),
    ("INFO 300", "Research Methods",
     ["Research questions", "Surveys", "Interviews", "Qualitative analysis", "Quantitative analysis"]),
    ("INFO 330", "Databases and Data Modeling",
     ["Relational model", "SQL queries", "Joins", "Normalization", "ER diagrams", "Indexes"]),
    ("INFO 340", "Client-Side Development",
     ["HTML and CSS", "JavaScript", "The DOM", "React components", "React state", "Accessibility"]),
    ("INFO 360", "Design Thinking",
     ["Problem framing", "Ideation", "Sketching", "Prototyping", "Usability testing"]),
    ("INFO 370", "Core Methods in Data Science",
     ["Exploratory analysis", "Probability", "Hypothesis testing", "Regression", "Classification models"]),
    ("INFO 380", "Product and Information Systems Management",
     ["Product strategy", "Requirements", "Roadmapping", "Metrics", "Agile processes"]),
    ("INFO 442", "Cooperative Software Development",
     ["Version control workflows", "Code review", "Testing", "Software architecture", "Team process"]),
    ("STAT 311", "Elements of Statistical Methods",
     ["Probability", "Distributions", "Confidence intervals", "Hypothesis testing", "Linear regression"]),
    ("MATH 124", "Calculus with Analytic Geometry I",
     ["Limits", "Derivatives", "Chain rule", "Related rates", "Optimization"]),
    ("MATH 125", "Calculus with Analytic Geometry II",
     ["Integrals", "Substitution", "Integration by parts", "Areas and volumes", "Differential equations"]),
    ("MATH 126", "Calculus with Analytic Geometry III",
     ["Taylor series", "Vectors", "Parametric curves", "Partial derivatives", "Multiple integrals"]),
    ("MATH 208", "Matrix Algebra with Applications",
     ["Linear systems", "Matrix operations", "Determinants", "Vector spaces", "Eigenvalues"]),
    ("ECON 200", "Introduction to Microeconomics",
     ["Supply and demand", "Elasticity", "Consumer choice", "Market structures", "Externalities"]),
    ("CHEM 142", "General Chemistry",
     ["Stoichiometry", "Gas laws", "Thermochemistry", "Atomic structure", "Chemical bonding"]),
    ("PSYCH 101", "Introduction to Psychology",
     ["Research methods", "Biological psychology", "Learning", "Memory", "Social psychology"]),
]


def slugify(text: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", text.lower())).strip("-")


def course_id(code: str) -> str:
    return f"{UNIVERSITY['id']}-{slugify(code)}"


def catalog_rows() -> tuple[list[dict], list[dict]]:
    courses, topics = [], []
    for code, title, topic_names in COURSES:
        cid = course_id(code)
        courses.append({"id": cid, "university_id": UNIVERSITY["id"], "code": code, "title": title,
                        "department": code.split()[0]})
        for pos, name in enumerate(topic_names):
            slug = slugify(name)
            topics.append({"id": f"{cid}:{slug}", "course_id": cid, "slug": slug, "name": name,
                           "position": pos})
    return courses, topics
