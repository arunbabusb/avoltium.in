#!/usr/bin/env python3
"""AI for Engineering: the fourth topic cluster — practical AI guides for engineers.

Avoltium is positioned as an engineering and AI consultancy. Arun asked
(21 Nov 2026) for the AI side to be covered properly: AI guides, a weekly AI
news briefing (publish_briefing.py --beat ai) and free AI courses
(ai_courses.py). This is the guide backlog. Every topic is an evergreen
"how does it work / how do I use it" question, written for engineers who are
new to AI, with a figure drawn by diagrams.py.

Category 90 = AI for Engineering (existing ID).
"""
from __future__ import annotations

from diagrams import Diagram, Matrix, Stage

AI = [90]
_FLAT = "clean modern 3D illustration, engineering and technology theme, no text, no logos"


def _t(query, image_prompt, infographic):
    return {
        "query": query,
        "image_query": [],
        "image_prompt": f"{image_prompt}, {_FLAT}",
        "categories": AI,
        "infographic": infographic,
    }


AI_TOPICS = {
    "Large Language Models Explained for Engineers": _t(
        "how do large language models work",
        "abstract glowing network of tokens flowing into a transformer block beside an engineering blueprint",
        Diagram(
            title="What happens between your question and the answer",
            caption="A large language model predicts text one piece at a time.",
            stages=[
                Stage("Tokens", "Your words are split into\npieces, each a number"),
                Stage("Training", "Learned to predict the next\npiece across huge text sets"),
                Stage("Tuning", "Then taught to follow\ninstructions and refuse harm"),
                Stage("Context", "Your prompt and files fill\nits short-term memory"),
                Stage("Answer", "Written piece by piece;\nfluent is not the same as right"),
                Stage("Tools", "Calculators, search and code\ncut down on guessing"),
            ],
            footnote="A model can state a wrong number with confidence. Check every calculation and "
                     "every standard it quotes.",
        ),
    ),
    "Prompt Engineering for Engineers: A Practical Guide": _t(
        "prompt engineering for engineers",
        "engineer at a laptop with a structured prompt template floating beside a pump drawing",
        Diagram(
            title="Six parts of a prompt that gets usable answers",
            caption="Treat a prompt like a work instruction to a capable new colleague.",
            stages=[
                Stage("Role & goal", "Who the model should act as\nand what you need"),
                Stage("Context", "Data, units, the standard\nand your assumptions"),
                Stage("Format", "Table, steps, code\nand length"),
                Stage("Limits", "What not to do; say\n'not sure' when unsure"),
                Stage("Example", "One worked example\nof a good answer"),
                Stage("Check", "Verify numbers and\nsources yourself"),
            ],
            sequential=False,
            footnote="The same structure works in ChatGPT, Gemini, Claude and most other assistants.",
        ),
    ),
    "Machine Learning for Vibration Analysis of Rotating Equipment": _t(
        "machine learning vibration analysis",
        "industrial motor and pump with glowing vibration waveforms and a spectrum chart floating above",
        Diagram(
            title="From vibration signal to early warning",
            caption="Machine learning spots patterns a fixed alarm level misses.",
            stages=[
                Stage("Sensors", "Accelerometers on the\nbearing housings"),
                Stage("Features", "Overall level, peaks at 1× and 2×\nrunning speed, bearing bands"),
                Stage("Normal baseline", "Learn what healthy\nlooks like for each machine"),
                Stage("Model", "Anomaly detection first;\nfault classes when labelled"),
                Stage("Alert", "Score with a reason an\nengineer can check"),
                Stage("Feedback", "Confirmed faults become\nnew training labels"),
            ],
            footnote="A model trained on one machine rarely transfers as-is to another; plan to "
                     "retrain per machine type.",
        ),
    ),
    "Computer Vision for Weld and Casting Defect Inspection": _t(
        "ai weld defect detection",
        "digital radiograph of a weld with AI bounding boxes highlighting porosity on a monitor",
        Diagram(
            title="Building a vision system for defect inspection",
            caption="The model helps the inspector; it does not replace the acceptance standard.",
            stages=[
                Stage("Images", "Radiographs or photos taken\nthe same way every time"),
                Stage("Labels", "Defects marked by qualified\ninspectors, with types"),
                Stage("Training", "Detection model trained,\nwith held-out test images"),
                Stage("Validation", "Compared with inspectors\non new parts"),
                Stage("Deployment", "Model flags; the inspector\ndecides"),
                Stage("Monitoring", "Watch for drift when parts,\nfilms or lighting change"),
            ],
            footnote="Acceptance still follows the code (for example ASME Section V and the product "
                     "standard); record how the model was validated.",
        ),
    ),
    "Generative Design for Mechanical Parts: How It Works": _t(
        "generative design",
        "organic lattice-like generative design bracket beside a conventional machined bracket",
        Diagram(
            title="How generative design produces a part",
            caption="You define the problem; the software searches the shapes.",
            stages=[
                Stage("Design space", "Where material may go,\nand keep-out zones"),
                Stage("Loads", "Forces, supports\nand load cases"),
                Stage("Material & process", "Casting, machining or 3D\nprinting limits the shapes"),
                Stage("Goals", "Lowest mass, highest stiffness\nor lowest cost"),
                Stage("Options", "The solver produces\nmany candidate shapes"),
                Stage("Engineer checks", "FEA, manufacturability\nand cost decide"),
            ],
            footnote="Results are only valid for the loads you entered; a missed load case gives a "
                     "light part that fails.",
        ),
    ),
    "AI-Assisted FMEA: Faster DFMEA and PFMEA": _t(
        "ai fmea",
        "engineering team reviewing an FMEA worksheet on a large screen with AI suggestions highlighted",
        Diagram(
            title="Where AI helps in an FMEA",
            caption="AI drafts and recalls; the team judges and signs.",
            stages=[
                Stage("Structure", "System, subsystem\nand components"),
                Stage("Functions", "What each part must do,\nwith requirements"),
                Stage("Failures", "AI suggests modes from past\nFMEAs and field data"),
                Stage("Risk", "Team rates severity,\noccurrence, detection"),
                Stage("Actions", "AI proposes controls;\nowners and dates set"),
                Stage("Review", "Team checks every\nAI suggestion"),
            ],
            footnote="Steps follow the AIAG & VDA FMEA Handbook (2019). Keep confidential designs "
                     "out of public AI tools.",
        ),
    ),
    "RAG for Engineering Documents: Ask Your Manuals and Specs": _t(
        "retrieval augmented generation engineering",
        "stack of engineering manuals and specifications turning into glowing searchable data blocks",
        Diagram(
            title="How a RAG assistant answers from your documents",
            caption="Retrieval-augmented generation: look it up first, then write the answer.",
            stages=[
                Stage("Collect", "Manuals, specs and reports\nyou are allowed to use"),
                Stage("Chunk", "Split into short passages\nwith their source page"),
                Stage("Embed & index", "Each passage turned into\nnumbers for fast search"),
                Stage("Retrieve", "Find the passages\nclosest to the question"),
                Stage("Answer", "The model writes from those\npassages, with citations"),
                Stage("Verify", "Engineer opens the cited\npage before relying on it"),
            ],
            footnote="Standards are copyrighted: index only documents your licence allows, and keep "
                     "client documents private.",
        ),
    ),
    "Forecasting Spare Parts Demand with AI": _t(
        "spare parts demand forecasting",
        "warehouse shelves of pump spares with a glowing forecast curve overlay",
        Diagram(
            title="Forecasting spare parts demand",
            caption="Spares demand is lumpy; pick a method that suits it.",
            stages=[
                Stage("Data", "Usage history, failures\nand installed base"),
                Stage("Classify", "Fast or slow movers;\nsteady or intermittent"),
                Stage("Method", "Croston-type methods or ML\nfor intermittent demand"),
                Stage("Lead time", "Supplier lead time and\nits variation"),
                Stage("Stock level", "Safety stock for the\nservice level you need"),
                Stage("Review", "Compare forecast with\nactual every quarter"),
            ],
            footnote="For critical insurance spares, criticality decides the stock, not the "
                     "forecast.",
        ),
    ),
    "Anomaly Detection on Plant Data (SCADA and Historian)": _t(
        "anomaly detection scada data",
        "control room screens showing plant trends with one highlighted anomaly",
        Diagram(
            title="Finding anomalies in plant data",
            caption="Learn normal behaviour, then flag what does not fit.",
            stages=[
                Stage("Tags", "Pick process tags that\ndescribe one unit"),
                Stage("Clean", "Remove shutdowns, bad\nsensors and gaps"),
                Stage("Normal model", "Learn how the tags\nmove together"),
                Stage("Score", "Distance from normal,\nin real time"),
                Stage("Explain", "Show which tags\ndrove the alert"),
                Stage("Tune", "Cut false alarms with\noperator feedback"),
            ],
            footnote="Start with one well-instrumented unit; alarms nobody trusts are worse than "
                     "none.",
        ),
    ),
    "Physics-Informed Machine Learning Explained for Engineers": _t(
        "physics informed neural networks",
        "neural network diagram merged with a fluid flow simulation around a pump impeller",
        Matrix(
            title="Pure data, pure physics, or both?",
            caption="Physics-informed models use equations and data together.",
            columns=["Physics model", "Pure ML", "Physics-informed ML"],
            rows=[
                ("Needs", ["Equations and\nparameters", "Lots of data", "Equations and\nsome data"]),
                ("Extrapolates", ["Well, within\nits assumptions", "Poorly", "Better than\npure ML"]),
                ("Speed", ["Can be slow", "Fast once trained", "Fast once trained"]),
                ("Good for", ["Design, safety cases", "Pattern spotting", "Digital twins,\nsoft sensors"]),
            ],
            footnote="Check any data-driven model against first principles before using it outside "
                     "its training range.",
        ),
    ),
    "AI Agents for Engineering Workflows: What They Can Do": _t(
        "ai agents engineering",
        "AI assistant connected to CAD, spreadsheets and documents on an engineer's multi-screen desk",
        Diagram(
            title="How an AI agent works through a task",
            caption="An agent plans, uses tools and checks its own work, step by step.",
            stages=[
                Stage("Goal", "A clear task with\na definition of done"),
                Stage("Plan", "Breaks the task\ninto steps"),
                Stage("Tools", "Calculators, files, search\nor code it may use"),
                Stage("Act & observe", "Runs a step and\nreads the result"),
                Stage("Check", "Compares the result with\nthe goal and limits"),
                Stage("Hand back", "Engineer reviews before\nanything is released"),
            ],
            footnote="Give an agent the least access it needs, and keep a human sign-off on "
                     "anything that leaves the team.",
        ),
    ),
    "Writing an AI Use Policy for an Engineering Team": _t(
        "ai policy for engineering teams",
        "engineering team meeting with a policy document and AI assistant icons on a wall screen",
        Diagram(
            title="Six parts of an AI use policy",
            caption="Clear rules let the team use AI with confidence.",
            stages=[
                Stage("Data", "What may and may not go\ninto which AI tool"),
                Stage("Approved tools", "Which tools, which accounts,\nwhich settings"),
                Stage("Human review", "Who checks AI output\nbefore it is used"),
                Stage("Records", "Note where AI was used\nin a deliverable"),
                Stage("IP & clients", "Ownership, NDAs and what\nclients have agreed to"),
                Stage("Training", "Short training and\na named contact"),
            ],
            sequential=False,
            footnote="Frameworks such as the NIST AI Risk Management Framework and ISO/IEC 42001 "
                     "help structure the policy.",
        ),
    ),
}

# Existing backlog topics that belong to this cluster (defined in generate_article).
MOVED_IN = [
    "Predictive Maintenance for Pumps Using AI",
    "Digital Twins for Electrolyser Plants",
    "AI-Assisted Design Review for Mechanical Engineers",
]

AI_ORDER = [
    "Large Language Models Explained for Engineers",
    "Prompt Engineering for Engineers: A Practical Guide",
    "Predictive Maintenance for Pumps Using AI",
    "RAG for Engineering Documents: Ask Your Manuals and Specs",
    "Machine Learning for Vibration Analysis of Rotating Equipment",
    "AI-Assisted FMEA: Faster DFMEA and PFMEA",
    "Computer Vision for Weld and Casting Defect Inspection",
    "AI Agents for Engineering Workflows: What They Can Do",
    "Generative Design for Mechanical Parts: How It Works",
    "Anomaly Detection on Plant Data (SCADA and Historian)",
    "Writing an AI Use Policy for an Engineering Team",
    "Digital Twins for Electrolyser Plants",
    "Forecasting Spare Parts Demand with AI",
    "Physics-Informed Machine Learning Explained for Engineers",
    "AI-Assisted Design Review for Mechanical Engineers",
]


def merge_into(topics: dict) -> dict:
    """Add the AI guide topics in place; fail loudly on an unknown ordered title."""
    for title, spec in AI_TOPICS.items():
        topics.setdefault(title, spec)
    missing = [t for t in AI_ORDER if t not in topics]
    if missing:
        raise KeyError(f"AI_ORDER names unknown topics: {missing}")
    return topics
