"""Tools & Standards: articles on the tools from Arun's profile that had none.

Arun asked (12-13 Dec 2026) for the "Tools, standards and methods" on his
profile to become subjects for Avoltium content. tools_subjects.py files
posts under them; this is the backlog that gives the empty subjects their
first articles: SolidWorks, AutoCAD, Autodesk Inventor, CFD, hydraulic
calculations, SAP ERP, PLM/PDM, ISO 9001, CMMI, ASME codes and API 520/521.
(GD&T and FEA already have topics in eng_topics.py.)

These join the engineering group in generate_article.choose_topic as their
own cluster ("tools"), taking turns with pumps/valves/water and
design-manufacturing-testing. Figure content is general and names the
governing standard; product features are described as they generally work,
not version by version.
"""
from __future__ import annotations

from diagrams import Diagram, Matrix, Stage

CAD = ["tools-standards", "cad-design-software", 59]
SIM = ["tools-standards", "simulation-calculations", 59]
SIM_PV = [29, "tools-standards", "simulation-calculations", 59]
ERP = ["tools-standards", "erp-plm", 59]
STD = ["tools-standards", "codes-standards", 59]
STD_PV = [29, "tools-standards", "codes-standards", 59]

_PHOTO = "photorealistic industrial engineering photograph, no text, no logos, no people's faces"


def _t(query, image_query, image_prompt, categories, infographic):
    return {
        "query": query,
        "image_query": image_query,
        "image_prompt": f"{image_prompt}, {_PHOTO}",
        "categories": categories,
        "infographic": infographic,
    }


TOOLS_TOPICS = {
    "SolidWorks vs Autodesk Inventor vs AutoCAD for Pump and Valve Design": _t(
        "solidworks vs inventor vs autocad", ["cad software", "engineering workstation"],
        "engineer's dual-monitor workstation showing a 3D valve model and a 2D drawing", CAD,
        Matrix(
            title="Which CAD tool for which job",
            caption="Most equipment makers use a 3D tool for parts and assemblies and 2D for layouts.",
            columns=["Best at", "Watch out for"],
            rows=[
                ("SolidWorks", ["Parametric parts, assemblies,\nsheet metal and drawings", "Large assemblies need\ngood data management"]),
                ("Autodesk Inventor", ["Parametric 3D with strong\nAutodesk (DWG) links", "Fewer third-party add-ins\nin some industries"]),
                ("AutoCAD", ["2D drawings, P&IDs,\nplant and site layouts", "Not parametric 3D;\nchanges are manual"]),
            ],
            footnote="Choose by what your customers and suppliers exchange (STEP, DWG, native files) "
                     "and by the PDM system you will run, not by feature lists.",
        ),
    ),
    "SolidWorks Workflow for a Valve Body: Sketch to Released Drawing": _t(
        "solidworks valve body modelling workflow", ["3d cad model", "valve body"],
        "3D CAD model of a cast valve body on screen beside the machined part", CAD,
        Diagram(
            title="From first sketch to a drawing the shop can build",
            caption="Model the way the part is made: cast shape first, then machining.",
            stages=[
                Stage("Design intent", "Datums, key dimensions\nand what may change later"),
                Stage("Cast body", "Base sketches, draft\nand fillets as cast"),
                Stage("Machining", "Bores, faces and drillings\nas separate features"),
                Stage("Configurations", "Pressure classes or end\nconnections from one model"),
                Stage("Drawing", "Views, GD&T to ASME Y14.5\nor ISO 1101, notes"),
                Stage("Release", "Check, approve and revise\nin PDM, not in folders"),
            ],
            footnote="Feature order matters: a model built in machining order is easier to "
                     "change and to turn into a casting drawing.",
        ),
    ),
    "AutoCAD for Mechanical Engineers: 2D Drawings Shops Can Build": _t(
        "autocad mechanical drawing standards", ["technical drawing", "autocad"],
        "2D mechanical drawing of a pump baseplate printed on a workshop table", CAD,
        Diagram(
            title="Six habits of a clean AutoCAD drawing",
            caption="A drawing is a contract with the shop: make it unambiguous.",
            stages=[
                Stage("Template", "Company title block, layers,\ntext and dimension styles"),
                Stage("Layers", "Outline, hidden, centre,\ndimensions on their own layers"),
                Stage("Blocks", "Reuse standard parts\nand symbols as blocks"),
                Stage("Dimensions", "From datums, once each,\nwith tolerances where needed"),
                Stage("Notes", "Material, finish, standards\nand general tolerances"),
                Stage("Revision", "Revision table and clouds\nfor every change"),
            ],
            sequential=False,
            footnote="General tolerances are commonly given by ISO 2768 (metric) or by the "
                     "company's own standard; say which on the drawing.",
        ),
    ),
    "CFD for Pumps and Valves: A Practical Workflow": _t(
        "cfd pump valve simulation workflow", ["computational fluid dynamics", "flow simulation"],
        "engineer's screen showing a colourful CFD flow plot through a control valve", SIM_PV,
        Diagram(
            title="A CFD study you can trust",
            caption="Most CFD errors come from the set-up, not the solver.",
            stages=[
                Stage("Question", "What number do you need?\nPressure drop, Cv, head, forces"),
                Stage("Geometry", "Fluid volume only, with\nenough pipe up and downstream"),
                Stage("Mesh", "Finer at walls and gaps;\ncheck a mesh-independence run"),
                Stage("Physics", "Fluid, turbulence model,\ncavitation if it can occur"),
                Stage("Boundaries", "Inlet and outlet conditions\nthat match the real system"),
                Stage("Validate", "Compare with a test,\nhand calculation or catalogue"),
            ],
            footnote="Valve flow coefficient tests follow IEC 60534-2-3 or ANSI/ISA-75.02; "
                     "pump performance tests ISO 9906. Use them to check CFD results.",
        ),
    ),
    "Hydraulic Calculations for Pump Systems: From Head Loss to Duty Point": _t(
        "pump system hydraulic calculation head loss duty point", ["pump system", "piping"],
        "industrial pump skid with pressure gauges and pipework in a plant room", SIM_PV,
        Diagram(
            title="Six steps to a pump's duty point",
            caption="The pump runs where its curve crosses the system curve.",
            stages=[
                Stage("Flow", "Design flow, plus normal\nand minimum cases"),
                Stage("Static head", "Height difference and\npressure difference to overcome"),
                Stage("Friction", "Pipe losses (Darcy-Weisbach)\nplus fittings and valves"),
                Stage("System curve", "Static head plus friction,\nwhich grows with flow squared"),
                Stage("Duty point", "Where the system curve\ncrosses the pump curve"),
                Stage("Check NPSH", "NPSH available must exceed\nrequired, with margin"),
            ],
            footnote="See the Pump Power, NPSH and Pipe Pressure Drop calculators on this site to "
                     "work each step.",
        ),
    ),
    "SAP ERP for Engineers: Material Masters, BOMs and Engineering Changes": _t(
        "sap erp for engineers bom material master", ["erp system", "manufacturing planning"],
        "factory office screen showing a bill of materials beside assembled pumps", ERP,
        Diagram(
            title="How a design becomes something the factory can buy and build",
            caption="Engineering owns the data; ERP turns it into orders and stock.",
            stages=[
                Stage("Material master", "One record per part:\nnumber, unit, material, type"),
                Stage("BOM", "Parts and quantities\nthat make an assembly"),
                Stage("Routing", "Operations, work centres\nand times to make it"),
                Stage("Change", "Engineering change number\nwith an effective date"),
                Stage("Planning", "MRP turns orders into\npurchase and work orders"),
                Stage("Feedback", "Shop and quality data\nback to engineering"),
            ],
            footnote="Terms here follow common SAP usage (material master, BOM, routing, ECN); "
                     "exact transactions and fields vary by company set-up.",
        ),
    ),
    "PLM vs PDM: Managing Engineering Data, Revisions and Releases": _t(
        "plm vs pdm engineering data management", ["engineering data", "product lifecycle"],
        "engineering team reviewing a 3D assembly on a large screen in a meeting room", ERP,
        Matrix(
            title="PDM and PLM: what each one is for",
            caption="PDM looks after CAD files; PLM looks after the product's whole life.",
            columns=["PDM", "PLM"],
            rows=[
                ("Main users", ["Design engineers", "Engineering, quality,\npurchasing, service"]),
                ("Holds", ["CAD models, drawings,\nversions and check-in/out", "Parts, BOMs, changes,\nrequirements, documents"]),
                ("Typical job", ["Stop two people editing\nthe same file", "Run change orders\nacross departments"]),
                ("Links to", ["CAD tools", "PDM, ERP and\nquality systems"]),
            ],
            footnote="Many companies start with PDM and add PLM change control when more "
                     "departments need the same engineering data.",
        ),
    ),
    "ISO 9001 for Engineering Teams: What It Asks For in Practice": _t(
        "iso 9001 engineering design control", ["quality management", "audit"],
        "quality engineer reviewing a design review checklist in a manufacturing office", STD,
        Diagram(
            title="ISO 9001 in an engineering department",
            caption="The standard asks for control and evidence, not for paperwork for its own sake.",
            stages=[
                Stage("Inputs", "Requirements, standards\nand customer specs, recorded"),
                Stage("Plan", "Stages, reviews and\nwho approves what"),
                Stage("Reviews", "Design reviews with\nrecorded actions"),
                Stage("Verify", "Calculations, tests and\nchecks against the inputs"),
                Stage("Changes", "Controlled, reviewed\nand traceable"),
                Stage("Improve", "Audits, nonconformities\nand corrective actions"),
            ],
            footnote="Design and development controls are in clause 8.3 of ISO 9001:2015; "
                     "check the current edition for your certification.",
        ),
    ),
    "CMMI Level 3 for Engineering Organisations, Explained": _t(
        "cmmi level 3 explained", ["process improvement", "engineering management"],
        "engineering managers at a whiteboard mapping a process in an office", STD,
        Diagram(
            title="From Level 2 to Level 3 in plain words",
            caption="Level 2 manages each project; Level 3 runs every project the same defined way.",
            stages=[
                Stage("Level 2", "Each project plans, tracks\nand controls its own work"),
                Stage("Standard process", "One documented way of working\nfor the organisation"),
                Stage("Tailoring", "Rules for adapting it\nto each project"),
                Stage("Training", "People trained in the\nprocess they follow"),
                Stage("Measures", "Shared data on effort,\nquality and schedule"),
                Stage("Appraisal", "An authorised appraisal\nconfirms the level"),
            ],
            footnote="CMMI is published by the CMMI Institute (ISACA); practice areas and "
                     "appraisal rules change between versions, so check the current model.",
        ),
    ),
    "ASME Codes Engineers Meet Most: B31.3, BPVC Section VIII, B16.34 and B16.5": _t(
        "asme b31.3 bpvc section viii b16.34 b16.5", ["pressure vessel", "piping flange"],
        "process plant pipework with flanged valves and a pressure vessel", STD_PV,
        Matrix(
            title="Four ASME codes and what they cover",
            caption="Know which code governs before you design, buy or test.",
            columns=["Covers", "You use it to"],
            rows=[
                ("B31.3", ["Process piping", "Design, materials and\ntesting of plant piping"]),
                ("BPVC Section VIII", ["Pressure vessels", "Design, fabrication and\ninspection of vessels"]),
                ("B16.34", ["Flanged, threaded and\nwelding-end valves", "Pressure-temperature ratings,\nshell tests"]),
                ("B16.5", ["Pipe flanges and\nflanged fittings (NPS ½–24)", "Flange dimensions and\nratings by class"]),
            ],
            footnote="Editions are revised regularly; the contract or jurisdiction says which "
                     "edition applies.",
        ),
    ),
    "API 520 and API 521: Relief Valve Sizing and Relief Scenarios": _t(
        "api 520 api 521 relief valve sizing", ["pressure relief valve", "safety valve"],
        "pressure relief valve installed on top of a process vessel in a plant", STD_PV,
        Diagram(
            title="From relief scenario to an installed relief valve",
            caption="API 521 asks what can go wrong; API 520 sizes and installs the valve.",
            stages=[
                Stage("Scenarios", "Blocked outlet, fire, control\nfailure... (API 521)"),
                Stage("Relief load", "The largest credible flow\nthe valve must pass"),
                Stage("Set pressure", "At or below the equipment's\nmaximum allowable pressure"),
                Stage("Size", "Orifice area from the\nAPI 520 Part I equations"),
                Stage("Install", "Inlet and outlet piping,\nback pressure (API 520 Part II)"),
                Stage("Disposal", "Where the relief goes:\nflare, vent or drain (API 521)"),
            ],
            footnote="Sizing equations and allowable overpressure depend on the scenario and the "
                     "governing pressure code; follow the current editions.",
        ),
    ),
}

TOOLS_ORDER = list(TOOLS_TOPICS)


def merge_into(topics: dict) -> dict:
    """Add the tools topics in place; an existing title keeps its own spec."""
    for title, spec in TOOLS_TOPICS.items():
        topics.setdefault(title, spec)
    return topics
