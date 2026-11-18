#!/usr/bin/env python3
"""Pumps, valves and water treatment: the second topic cluster, with infographics.

Avoltium covers Arun's whole field, not only electrolysers: pumps (lobe, AODD,
gear, screw, centrifugal, slurry), valves (relief, control, isolation) and
water treatment. From 19 Nov 2026 the daily generator alternates between the
hydrogen backlog in generate_article.TOPICS and this one (see
generate_article.pick_topic), so the site publishes about three of each a
week.

The topics span five angles an engineer searches from: design, manufacturing
and test, applications, project delivery, and products. Every one answers a
plain search query; none is news.

Every topic carries an infographic drawn by diagrams.py — a flow for a
process or procedure, a grid for a selection between alternatives. The
figure goes in the article body and doubles as the featured image when no
licensed photograph passes the vision check. Its content is written here, by
hand, and handed to the drafting model so the article's numbers agree with
the figure. Values are typical ranges with their basis; anything that varies
by vendor says so.

Categories (WordPress IDs, checked 12 Nov 2026): 29 = Pumps & Valves,
15 = Water Treatment, 59 = Technical Guides.
"""
from __future__ import annotations

from diagrams import Diagram, Matrix, Stage

PV = [29, 59]      # Pumps & Valves
WT = [15, 59]      # Water Treatment

_PHOTO = "photorealistic industrial engineering photograph, no text, no logos, no people's faces"


def _t(query, image_query, image_prompt, categories, infographic):
    return {
        "query": query,
        "image_query": image_query,
        "image_prompt": f"{image_prompt}, {_PHOTO}",
        "categories": categories,
        "infographic": infographic,
    }


# ── New topics ───────────────────────────────────────────────────────────────

NEW_TOPICS = {
    # Design ------------------------------------------------------------------
    "Centrifugal Pump Selection: A Step-by-Step Guide": _t(
        "centrifugal pump selection", ["centrifugal pump"],
        "end-suction centrifugal pump on a baseplate with motor", PV,
        Diagram(
            title="Selecting a centrifugal pump in six steps",
            caption="Work from the duty to the driver; each step can send you back a step.",
            stages=[
                Stage("Duty point", "Rated, normal and minimum flow\nTotal differential head"),
                Stage("Fluid data", "SG, viscosity, temperature\nVapour pressure, solids"),
                Stage("NPSH check", "NPSHa from the suction side\nmust exceed NPSHr + margin"),
                Stage("Pump & curve", "Rated point near BEP\nStable, rising curve to shut-off"),
                Stage("Materials & seal", "Wetted parts for the fluid\nSeal arrangement and flush"),
                Stage("Driver & control", "Motor sized to end of curve\nVFD if flow varies"),
            ],
            footnote="ANSI/HI 9.6.3 defines preferred and allowable operating regions around "
                     "BEP; running far left or right of BEP shortens seal and bearing life.",
        ),
    ),
    "Pump System Curve and Operating Point Explained": _t(
        "pump system curve", ["centrifugal pump", "pumping station"],
        "pumping station with pumps, headers and pressure gauges", PV,
        Diagram(
            title="Where a pump actually operates",
            caption="The operating point is where the pump curve meets the system curve.",
            stages=[
                Stage("Static head", "Elevation + pressure difference\nIndependent of flow"),
                Stage("Friction head", "Pipe, fittings, valves\nRises roughly with flow²"),
                Stage("System curve", "H = H(static) + k·Q²\nOne curve per valve setting"),
                Stage("Pump curve", "Head falls as flow rises\nFrom vendor test data"),
                Stage("Operating point", "Intersection of the two\nMove it by throttle, speed or trim"),
            ],
            footnote="Two pumps in parallel do not double the flow on a friction-dominated "
                     "system: the new operating point sits further up the system curve.",
        ),
    ),
    "Pump Affinity Laws Explained with Examples": _t(
        "pump affinity laws", ["centrifugal pump"],
        "centrifugal pump driven by a motor with a variable frequency drive cabinet", PV,
        Matrix(
            title="Pump affinity laws at a glance",
            caption="How flow, head and power scale with speed (N) or impeller diameter (D).",
            columns=["Change speed (N)", "Trim impeller (D)"],
            rows=[
                ("Flow", ["Q ∝ N", "Q ∝ D (approximate)"]),
                ("Head", ["H ∝ N²", "H ∝ D² (approximate)"]),
                ("Power", ["P ∝ N³", "P ∝ D³ (approximate)"]),
                ("Example", ["80% speed: 80% flow,\n64% head, 51% power", "Small trims only;\nconfirm with vendor curve"]),
                ("Holds best", ["Same pump, friction-only system", "Trims within ~10% of full diameter"]),
            ],
            footnote="With high static head the operating point does not follow an affinity "
                     "curve, so real savings are smaller than the cube law suggests.",
        ),
    ),
    "Control Valve Sizing: Cv Calculation Explained": _t(
        "control valve sizing", ["control valve"],
        "globe control valve with pneumatic actuator and positioner on process piping", PV,
        Diagram(
            title="Sizing a liquid control valve",
            caption="Cv = Q·√(SG/ΔP), with Q in US gpm and ΔP in psi; IEC 60534-2-1 for the full method.",
            stages=[
                Stage("Process data", "Min, normal, max flow\nP1, P2, SG, temperature"),
                Stage("Required Cv", "At each flow case\nfrom the sizing equation"),
                Stage("Choked flow?", "Check FL and vapour pressure\nCavitation or flashing"),
                Stage("Pick the size", "Max Cv at ~80-90% travel\nMin flow above ~10-20%"),
                Stage("Characteristic", "Equal % for most loops\nLinear where ΔP is constant"),
                Stage("Noise & velocity", "Outlet velocity limits\nTrim for cavitation service"),
            ],
            footnote="Travel targets are common practice, not a standard; follow the valve "
                     "vendor's sizing software for the final selection.",
        ),
    ),
    "Water Hammer in Pipelines: Causes and Prevention": _t(
        "water hammer", ["water pipeline", "pipeline"],
        "large steel water pipeline with valves and surge vessel at a pumping station", PV,
        Diagram(
            title="Water hammer: from cause to cure",
            caption="A sudden change in velocity sends a pressure wave along the pipe.",
            stages=[
                Stage("Cause", "Fast valve closure\nPump trip, check valve slam"),
                Stage("Pressure rise", "Joukowsky: ΔP = ρ·a·Δv\na ≈ 1,000-1,400 m/s in steel"),
                Stage("Critical time", "Closure faster than 2L/a\ngives the full surge"),
                Stage("Damage", "Burst pipe, failed supports\nColumn separation"),
                Stage("Prevention", "Slow valve closure, surge vessel\nNon-slam checks, VFD ramps"),
            ],
            footnote="Example: stopping 2 m/s of water with a = 1,200 m/s gives about "
                     "24 bar of surge on top of the operating pressure.",
        ),
    ),
    "Check Valve Types and How to Select One": _t(
        "check valve types", ["check valve", "industrial valves"],
        "swing check valve and dual-plate check valve on a workshop bench", PV,
        Matrix(
            title="Choosing a check valve",
            caption="Closing speed against reverse flow matters most on pump discharge lines.",
            columns=["Swing", "Lift / piston", "Dual-plate", "Nozzle (axial)"],
            rows=[
                ("Closing speed", ["Slow; slam risk\non pump trip", "Moderate", "Fast", "Fastest;\nnon-slam"]),
                ("Pressure drop", ["Low", "High", "Moderate", "Low"]),
                ("Orientation", ["Horizontal or\nvertical up-flow", "Per design", "Horizontal or\nvertical", "Any"]),
                ("Typical use", ["Low-velocity\nwater lines", "Small bore,\nhigh pressure", "General water\nand process", "Surge-critical\npump discharge"]),
            ],
            footnote="Check the valve's dynamic closing characteristic against the system's "
                     "deceleration, not only its size and pressure class.",
        ),
    ),
    "Pump Materials of Construction for Corrosive Fluids": _t(
        "pump material selection", ["centrifugal pump", "chemical pump"],
        "stainless steel chemical process pump in a chemical plant", PV,
        Matrix(
            title="Pump wetted-part materials compared",
            caption="A first screen only; confirm with corrosion data at the actual concentration and temperature.",
            columns=["Cast iron", "316 stainless", "Duplex stainless", "PP / PVDF"],
            rows=[
                ("Typical fluids", ["Clean water,\nmild liquids", "Many chemicals,\nfood, pharma", "Seawater, brines,\nchlorides", "Acids, alkalis,\nhypochlorite"]),
                ("Chloride resistance", ["Poor", "Limited", "Good", "Excellent"]),
                ("Temperature", ["High", "High", "High", "PP ≈ 80 °C\nPVDF ≈ 100-120 °C"]),
                ("Relative cost", ["Lowest", "Medium", "Higher", "Medium"]),
            ],
            footnote="Plastic limits fall further with pressure; check the pump maker's "
                     "pressure-temperature rating for the exact material.",
        ),
    ),
    "ASME B16.34 Valve Pressure Classes Explained": _t(
        "valve pressure class", ["industrial valves", "gate valve"],
        "flanged steel gate valves with class markings on the body", PV,
        Diagram(
            title="Reading a valve pressure class",
            caption="A class is a pressure-temperature rating for a material group, not a fixed pressure.",
            stages=[
                Stage("Class", "150, 300, 600, 900\n1500, 2500, 4500"),
                Stage("Material group", "e.g. 1.1 carbon steel (WCB)\n2.2 type 316 stainless"),
                Stage("Rating table", "Allowable pressure falls\nas temperature rises"),
                Stage("Design case", "Read at design temperature\nCompare with design pressure"),
                Stage("Flanges & bolting", "ASME B16.5 for the joints\nGaskets to the same rating"),
            ],
            footnote="Example: Class 150, Group 1.1 is about 19.6 bar at 38 °C and much less "
                     "at 300 °C — always read the table at temperature.",
        ),
    ),

    # Manufacturing and test ---------------------------------------------------
    "How Centrifugal Pumps Are Made: From Casting to Test": _t(
        "pump manufacturing process", ["foundry", "cnc machining"],
        "pump casing castings and impellers on a foundry floor", PV,
        Diagram(
            title="How a centrifugal pump is made",
            caption="From pattern to performance certificate.",
            stages=[
                Stage("Casting", "Casing and impeller\nSand or investment cast"),
                Stage("Machining", "CNC: fits, flanges\nBearing housings"),
                Stage("Balancing", "Impeller / rotor to\nISO 21940-11 grade"),
                Stage("Assembly", "Shaft, bearings, seal\nClearances and alignment"),
                Stage("Hydrostatic test", "Casing pressure test\ntypically 1.5 × MAWP"),
                Stage("Performance test", "ISO 9906 or HI 14.6\nHead, flow, power, NPSH"),
            ],
            footnote="The inspection and test plan (ITP) fixes which of these steps the buyer "
                     "witnesses and which documents come with the pump.",
        ),
    ),
    "Pump Performance Testing to ISO 9906 Explained": _t(
        "iso 9906 pump test", ["pump test", "centrifugal pump"],
        "pump on a factory test bed with flow meter, pressure transmitters and control panel", PV,
        Diagram(
            title="A pump performance test, step by step",
            caption="ISO 9906:2012 sets the method and the acceptance tolerances by grade.",
            stages=[
                Stage("Test set-up", "Calibrated flow, pressure\nspeed and power"),
                Stage("Test points", "Shut-off to beyond the\nguarantee point"),
                Stage("Correct to speed", "Affinity laws to\nrated speed"),
                Stage("Acceptance", "Tolerance band by grade\n1U, 1E, 1B, 2B, 2U, 3B"),
                Stage("NPSH test", "Optional; NPSH3 at\n3% head drop"),
                Stage("Certificate", "Curves, readings\nand instrument records"),
            ],
            footnote="Agree the acceptance grade in the purchase order; a tighter grade costs "
                     "more test time and is not needed for every service.",
        ),
    ),
    "API 598 Valve Inspection and Pressure Testing": _t(
        "api 598", ["industrial valves", "valve testing"],
        "valve pressure test bench with gauges and a clamped gate valve", PV,
        Diagram(
            title="API 598 pressure tests in order",
            caption="Shell first, then the closure (seat) tests; test pressures are set by the rating at 38 °C.",
            stages=[
                Stage("Shell test", "Hydrostatic, body and bonnet\n1.5 × rated pressure"),
                Stage("Backseat test", "Where the design\nhas a backseat"),
                Stage("Low-pressure closure", "Gas at about\n4-7 bar (60-100 psig)"),
                Stage("High-pressure closure", "Liquid at\n1.1 × rated pressure"),
                Stage("Leakage check", "Against the API 598\nallowable for size and type"),
            ],
            footnote="Which closure tests apply depends on valve type and size; the purchase "
                     "specification can add tests beyond API 598.",
        ),
    ),
    "Cast vs Forged Valve Bodies: Which to Specify": _t(
        "cast vs forged valves", ["industrial valves", "forging"],
        "forged steel small-bore valves beside a cast steel gate valve", PV,
        Matrix(
            title="Cast or forged valve body?",
            caption="Both are sound when made and inspected to specification; they suit different sizes and duties.",
            columns=["Cast", "Forged"],
            rows=[
                ("Process", ["Molten metal poured\ninto a mould", "Solid billet hot-formed\nunder pressure"]),
                ("Internal soundness", ["Porosity or shrinkage possible;\nRT can be specified", "Dense grain,\nfewer internal defects"]),
                ("Size range", ["All sizes; economic\nfor large valves", "Mostly small bore\n(API 602 up to NPS 4)"]),
                ("Typical materials", ["ASTM A216 WCB\nA351 CF8M", "ASTM A105\nA182 F316"]),
                ("Typical duty", ["General process,\nlarge lines", "High pressure, small\nbore, critical service"]),
            ],
            footnote="RT = radiographic testing. Specify casting quality levels (e.g. MSS SP-54) "
                     "where internal defects would matter.",
        ),
    ),
    "Impeller Balancing Grades (ISO 21940-11) Explained": _t(
        "impeller balancing", ["impeller", "centrifugal pump"],
        "pump impeller mounted on a dynamic balancing machine", PV,
        Diagram(
            title="Balancing a pump impeller",
            caption="Permissible residual unbalance: U = 9549 × G × m / n (g·mm, with m in kg and n in rpm).",
            stages=[
                Stage("Why balance", "Unbalance drives vibration\nbearing and seal wear"),
                Stage("Choose grade", "G6.3 general pumps\nG2.5 high speed / API 610"),
                Stage("Residual limit", "From grade, rotor mass\nand service speed"),
                Stage("One or two planes", "Narrow impeller: one plane\nWide rotor: two planes"),
                Stage("Verify", "Record residual unbalance\nCheck vibration on test"),
            ],
            footnote="Example: a 10 kg impeller at 2,950 rpm to G6.3 may keep about "
                     "204 g·mm of residual unbalance.",
        ),
    ),

    # Applications --------------------------------------------------------------
    "Slurry Pump Selection for Mining and Minerals": _t(
        "slurry pump selection", ["slurry pump", "mineral processing"],
        "heavy-duty rubber-lined slurry pumps in a mineral processing plant", PV,
        Diagram(
            title="Selecting a slurry pump",
            caption="Solids change the duty, the speed and the materials.",
            stages=[
                Stage("Slurry data", "SG, % solids by weight\nd50 / d85 particle size"),
                Stage("Derated duty", "Head and efficiency\nratios for solids (HR, ER)"),
                Stage("Speed", "Keep it low:\nwear rises steeply with speed"),
                Stage("Wear materials", "High-chrome iron: coarse\nRubber: fine particles"),
                Stage("Shaft sealing", "Gland with flush, expeller\nor slurry mechanical seal"),
                Stage("Pipeline check", "Velocity above\ndeposition velocity"),
            ],
            footnote="Derating factors come from the pump maker's correlations for the "
                     "particle size and concentration; agree them before quoting duty.",
        ),
    ),
    "Sludge Pumps in Wastewater Treatment: Selection Guide": _t(
        "sludge pump", ["sewage treatment plant", "progressive cavity pump"],
        "progressive cavity sludge pumps in a wastewater treatment plant", PV,
        Matrix(
            title="Pumps for wastewater sludge",
            caption="Thicker sludge pushes the choice towards positive displacement.",
            columns=["Progressive cavity", "Rotary lobe", "Vortex centrifugal", "AODD"],
            rows=[
                ("Sludge", ["Thick and\ndewatered", "Thickened", "Thin sludge,\nraw sewage", "Thin to medium,\ntransfer"]),
                ("Flow", ["Steady, high\npressure possible", "Steady,\nmoderate pressure", "Varies with\nsystem head", "Pulsating"]),
                ("Wear parts", ["Stator and rotor", "Lobes and seals", "Low; open\npassage", "Diaphragms\nand balls"]),
                ("Dry running", ["No: burns\nthe stator", "Limited", "No", "Yes"]),
            ],
            footnote="Add dry-run and over-pressure protection for any positive displacement "
                     "pump; a closed valve downstream will otherwise burst something.",
        ),
    ),
    "High-Pressure Pumps for Reverse Osmosis Plants": _t(
        "ro high pressure pump", ["reverse osmosis plant"],
        "seawater reverse osmosis plant with high-pressure pumps and membrane racks", WT,
        Matrix(
            title="High-pressure pumps for RO",
            caption="Seawater RO feed is typically 55-70 bar; brackish water roughly 10-20 bar.",
            columns=["Multistage centrifugal", "Axial piston", "Plunger"],
            rows=[
                ("Plant size", ["Medium to large", "Small to medium", "Small"]),
                ("Efficiency", ["High at BEP,\nfalls off-design", "High and flat\nacross speed", "High"]),
                ("Flow behaviour", ["Follows the\nsystem curve", "Near-constant\nflow per rpm", "Near-constant,\npulsating"]),
                ("Needs", ["VFD or throttle,\nNPSH margin", "Relief valve,\nfine feed filtration", "Dampener,\nrelief valve"]),
            ],
            footnote="An energy recovery device on the brine stream returns much of its "
                     "pressure energy and shapes the pump choice as much as the membranes do.",
        ),
    ),
    "Chemical Dosing Pump Selection for Water Treatment": _t(
        "dosing pump selection", ["dosing pump", "water treatment plant"],
        "diaphragm chemical dosing pumps on a skid with calibration columns", WT,
        Diagram(
            title="Specifying a chemical dosing pump",
            caption="Dose (L/h) = dose (mg/L) × water flow (m³/h) ÷ solution strength (g/L).",
            stages=[
                Stage("Dose rate", "From dose, plant flow\nand solution strength"),
                Stage("Pump type", "Solenoid or motor diaphragm\nPeristaltic for gassing liquids"),
                Stage("Turndown", "Stroke length × frequency\nor speed"),
                Stage("Materials", "PVDF, PTFE for hypochlorite\nand acids; check chart"),
                Stage("Accessories", "Calibration pot, back-pressure\nand relief valves"),
                Stage("Control", "4-20 mA or pulse from\nflowmeter or analyser"),
            ],
            footnote="Size the pump so the normal dose sits mid-range, leaving turndown for "
                     "low plant flow and headroom for a stronger dose.",
        ),
    ),
    "Hygienic Pumps and Valves for Food and Pharma": _t(
        "hygienic pump", ["dairy plant", "stainless steel pipe"],
        "polished stainless steel hygienic pumps and valves in a dairy processing plant", PV,
        Diagram(
            title="What makes a pump or valve hygienic",
            caption="Cleanability is designed in; it cannot be added at site.",
            stages=[
                Stage("Standards", "EHEDG, 3-A Sanitary\nASME BPE for bioprocess"),
                Stage("Materials & finish", "316L, compliant elastomers\nRa ≤ 0.8 µm typical"),
                Stage("No dead zones", "Crevice-free, self-draining\nNo dead legs"),
                Stage("Pump types", "Centrifugal for thin liquids\nLobe for viscous, gentle duty"),
                Stage("Valves", "Diaphragm valves in pharma\nMix-proof in food"),
                Stage("CIP / SIP", "Cleanable in place\nRated for steam sterilising"),
            ],
            footnote="Pharma and biotech often specify finer finishes and electropolishing "
                     "under ASME BPE; follow the user's requirement specification.",
        ),
    ),
    "Valves Used in Water Treatment Plants: Duty by Duty": _t(
        "valves used in water treatment plant", ["water treatment plant", "butterfly valve"],
        "actuated butterfly valves on filter gallery pipework in a water treatment plant", WT,
        Diagram(
            title="Valves through a water treatment plant",
            caption="Each duty favours a different valve type.",
            stages=[
                Stage("Intake", "Penstocks, sluice gates\nKnife gate valves"),
                Stage("Pumping", "Non-slam check valves\nIsolating gate or butterfly"),
                Stage("Filtration", "Actuated butterfly valves\nfor backwash sequences"),
                Stage("Chemicals", "Diaphragm and ball valves\nin PVC, PP or PVDF"),
                Stage("Distribution", "Gate valves, air valves\nPressure-reducing valves"),
            ],
            footnote="Drinking-water contact materials need local approval (e.g. WRAS in the "
                     "UK, NSF/ANSI 61 in the US).",
        ),
    ),
    "Lobe Pumps: How They Work and Where to Use Them": _t(
        "lobe pump", ["lobe pump", "gear pump"],
        "stainless steel rotary lobe pump with open front cover showing the rotors", PV,
        Diagram(
            title="Rotary lobe pumps at a glance",
            caption="Two timed rotors carry liquid around the casing without touching each other.",
            stages=[
                Stage("Principle", "Rotors timed by gears\nNo lobe-to-lobe contact"),
                Stage("Handles", "Viscous, shear-sensitive\nSoft solids"),
                Stage("Hygiene", "CIP / SIP versions for\nfood, dairy, pharma"),
                Stage("Limits", "Slip rises at low viscosity\nand high pressure"),
                Stage("Protect", "Relief valve;\nnever close the discharge"),
            ],
            sequential=False,
            footnote="Abrasive slurries wear the rotors and casing and open up clearances; "
                     "consider other pump types for them.",
        ),
    ),
    "AODD Pumps: Working Principle, Sizing and Uses": _t(
        "aodd pump", ["diaphragm pump"],
        "air-operated double diaphragm pump with air line and suction hose", PV,
        Diagram(
            title="How an air-operated double diaphragm pump works",
            caption="Compressed air drives two diaphragms joined by a shaft; check balls set the flow direction.",
            stages=[
                Stage("Air in", "Air valve feeds\none air chamber"),
                Stage("Stroke 1", "Diaphragm pushes liquid out;\nopposite side fills"),
                Stage("Shift", "Air valve reverses\nat end of stroke"),
                Stage("Stroke 2", "The two sides\nswap roles"),
                Stage("Sizing", "From the curve: flow vs\nair pressure and consumption"),
            ],
            footnote="Discharge pressure cannot exceed the air supply pressure. AODD pumps "
                     "self-prime, run dry and can be dead-headed without damage.",
        ),
    ),

    # Water treatment -----------------------------------------------------------
    "Effluent Treatment Plant (ETP) Design Basics": _t(
        "effluent treatment plant design", ["wastewater treatment plant", "sewage treatment plant"],
        "industrial effluent treatment plant with clarifier and aeration tanks", WT,
        Diagram(
            title="Effluent treatment plant: the usual train",
            caption="Design starts from measured effluent data and the discharge limits.",
            stages=[
                Stage("Characterise", "Flow, BOD, COD, TSS\npH, oil, toxics; peaks"),
                Stage("Equalise", "Balancing tank\npH neutralisation"),
                Stage("Primary", "Screens, oil removal\nCoagulation, clarifier or DAF"),
                Stage("Secondary", "Biological treatment\nASP, MBBR or SBR"),
                Stage("Tertiary", "Filtration, disinfection\nRO for reuse"),
                Stage("Sludge", "Thickening, dewatering\nDisposal route"),
            ],
            footnote="Discharge limits come from the local regulator's consent conditions; "
                     "they decide how far down this train the plant must go.",
        ),
    ),
    "Zero Liquid Discharge (ZLD) Systems Explained": _t(
        "zero liquid discharge", ["evaporator", "water treatment plant"],
        "zero liquid discharge plant with evaporator and crystalliser towers", WT,
        Diagram(
            title="How a zero liquid discharge system works",
            caption="Membranes recover most of the water; thermal stages finish the job.",
            stages=[
                Stage("Pre-treatment", "Softening, silica\nand hardness control"),
                Stage("RO concentration", "Most water recovered\nas permeate"),
                Stage("Brine concentrator", "MVR evaporator or\nhigh-recovery membranes"),
                Stage("Crystalliser", "Remaining water\nevaporated to solids"),
                Stage("Outputs", "Water back to process\nSalt cake to disposal"),
            ],
            footnote="Thermal stages dominate the energy bill, so every extra percent of "
                     "membrane recovery upstream cuts the operating cost.",
        ),
    ),
    "Sewage Treatment Plant Process: Stage by Stage": _t(
        "sewage treatment plant process", ["sewage treatment plant"],
        "municipal sewage treatment plant aeration basins from above", WT,
        Diagram(
            title="Sewage treatment plant, stage by stage",
            caption="From raw sewage to treated water and stabilised sludge.",
            stages=[
                Stage("Preliminary", "Screens and\ngrit removal"),
                Stage("Primary", "Settling tanks\nremove settleable solids"),
                Stage("Secondary", "Aeration and biology\nSecondary clarifier"),
                Stage("Tertiary", "Filtration\nChlorine or UV"),
                Stage("Sludge", "Thickening, digestion\nDewatering"),
            ],
            footnote="Compact plants (MBBR, SBR, MBR) merge some of these stages, but the "
                     "same jobs still have to be done.",
        ),
    ),
    "Ultrafiltration vs Reverse Osmosis: Selection Guide": _t(
        "ultrafiltration vs reverse osmosis", ["reverse osmosis plant", "water treatment plant"],
        "ultrafiltration membrane modules and reverse osmosis pressure vessels in a plant", WT,
        Matrix(
            title="Ultrafiltration or reverse osmosis?",
            caption="They remove different things, so they are usually partners rather than rivals.",
            columns=["Ultrafiltration (UF)", "Reverse osmosis (RO)"],
            rows=[
                ("Removes", ["Suspended solids, colloids,\nbacteria, most viruses", "Dissolved salts (~95-99%)\nand most organics"]),
                ("Pore size", ["≈ 0.01-0.1 µm", "Non-porous\n(dense membrane)"]),
                ("Pressure", ["Low (≈ 0.2-2 bar TMP)", "10-20 bar brackish\n55-70 bar seawater"]),
                ("Recovery", ["High, ≈ 90-95%", "≈ 50-75% brackish\n≈ 35-50% seawater"]),
                ("Typical role", ["Surface water, RO\npre-treatment", "Desalination,\ndemineralisation"]),
            ],
            footnote="Figures are typical design ranges; the membrane maker's projection "
                     "software sets the real numbers for a given feed water.",
        ),
    ),
    "Cooling Tower Water Treatment Basics": _t(
        "cooling tower water treatment", ["cooling tower"],
        "industrial cooling towers with chemical dosing skid", WT,
        Diagram(
            title="Treating cooling tower water",
            caption="Blowdown B = E ÷ (CoC − 1), with E the evaporation rate (drift ignored).",
            stages=[
                Stage("Make-up water", "Hardness, alkalinity\nsilica, chlorides"),
                Stage("Cycles (CoC)", "Make-up vs blowdown\nconductivity, typically 3-6"),
                Stage("Scale control", "Inhibitors, pH control\nor softening"),
                Stage("Corrosion control", "Inhibitors\nCorrosion coupons"),
                Stage("Biocontrol", "Oxidising biocide\nLegionella management"),
                Stage("Blowdown", "Holds dissolved solids\nat the chosen cycles"),
            ],
            footnote="Raising cycles saves water and chemicals until scaling or silica limits "
                     "are reached; the make-up analysis sets that ceiling.",
        ),
    ),

    # Project management ---------------------------------------------------------
    "How to Write a Pump Datasheet and Specification": _t(
        "pump datasheet", ["centrifugal pump"],
        "engineer's desk with pump datasheet, curves and a pump in the background", PV,
        Diagram(
            title="What a pump datasheet must say",
            caption="A vendor can only quote what the datasheet states.",
            stages=[
                Stage("Service & fluid", "Fluid, SG, viscosity\nTemperature, vapour pressure"),
                Stage("Duty", "Rated and minimum flow\nHead, NPSHa"),
                Stage("Standards", "API 610, ISO 5199\nor ISO 2858"),
                Stage("Construction", "Materials, seal plan\nBearings, baseplate"),
                Stage("Driver & site", "Motor, power supply\nHazardous area class"),
                Stage("Inspection & test", "Hydro, performance, NPSH\nWitness points, documents"),
            ],
            footnote="State what is fixed and what the vendor may offer as an alternative; "
                     "silence invites the cheapest interpretation.",
        ),
    ),
    "Pump and Valve Procurement: From Enquiry to FAT": _t(
        "pump procurement", ["industrial valves", "centrifugal pump"],
        "factory acceptance test of a pump skid with inspectors and test bench", PV,
        Diagram(
            title="Buying pumps and valves for a project",
            caption="The steps between a datasheet and a commissioned machine.",
            stages=[
                Stage("Specify", "Datasheets, standards\nScope of supply"),
                Stage("Enquire", "RFQ to qualified vendors\nSame basis for all"),
                Stage("Evaluate", "Technical bid evaluation\nthen commercial"),
                Stage("Order", "PO and kick-off\nDocument schedule"),
                Stage("Inspect & FAT", "Hold points in the ITP\nWitnessed tests"),
                Stage("Deliver & SAT", "Site checks, spares\nCommissioning support"),
            ],
            footnote="Most delays trace back to late vendor documents; tie milestone "
                     "payments to approved drawings, not only to delivery.",
        ),
    ),
    "Water Treatment Plant Project Lifecycle (EPC)": _t(
        "water treatment plant project", ["water treatment plant"],
        "water treatment plant under construction with tanks and pipe racks", WT,
        Diagram(
            title="Life of a water treatment plant project",
            caption="Each phase fixes decisions the next one builds on.",
            stages=[
                Stage("Feasibility", "Water analysis, capacity\nSite and options"),
                Stage("Basic / FEED", "Process design, PFDs\nMass balance, estimate"),
                Stage("Detailed design", "P&IDs, layouts\nDatasheets, civil"),
                Stage("Procure & build", "Equipment, installation\nMechanical completion"),
                Stage("Commission", "Loop checks, trials\nPerformance test"),
                Stage("Handover & O&M", "Training, manuals\nOperation contract"),
            ],
            footnote="The raw-water analysis drives the whole design; a single unrepresentative "
                     "sample can mis-size every stage that follows.",
        ),
    ),
    "Pump Installation and Commissioning Checklist": _t(
        "pump commissioning checklist", ["centrifugal pump"],
        "technician aligning a pump and motor coupling with a laser alignment tool", PV,
        Diagram(
            title="Installing and commissioning a pump",
            caption="Most early failures start before the first start.",
            stages=[
                Stage("Foundation", "Level baseplate\nGrout fully cured"),
                Stage("Piping", "No strain on nozzles\nSupports, straight suction"),
                Stage("Alignment", "Laser align after\npiping is connected"),
                Stage("Pre-start", "Lubrication, seal flush\nRotation check uncoupled"),
                Stage("First run", "Prime; follow vendor\nstart-up procedure"),
                Stage("Baseline", "Duty vs curve\nVibration and temperature"),
            ],
            footnote="Never start a positive displacement pump against a closed valve; "
                     "centrifugal pumps follow the vendor's discharge-valve instruction.",
        ),
    ),

    # Products -------------------------------------------------------------------
    "VFDs for Pumps: When Variable Speed Saves Energy": _t(
        "vfd for pumps", ["variable frequency drive", "centrifugal pump"],
        "variable frequency drive panels beside pumps in a plant room", PV,
        Matrix(
            title="Three ways to cut a pump's flow",
            caption="Speed control saves the most energy on friction-dominated systems.",
            columns=["Throttling valve", "Bypass / recirculation", "VFD speed control"],
            rows=[
                ("How", ["Adds pressure drop\nacross a valve", "Returns excess flow\nto suction", "Slows the pump"]),
                ("Energy at part flow", ["Wasted across\nthe valve", "Wasted in the\nrecirculated flow", "Lowest; power falls\nsteeply with speed"]),
                ("Best fit", ["Small, constant-\nspeed pumps", "Minimum-flow\nprotection", "Variable demand,\nfriction systems"]),
                ("Watch", ["Simple and cheap", "Liquid heats up\nat low flow", "Harmonics, minimum\nspeed vs static head"]),
            ],
            footnote="Savings shrink as static head rises; check the system curve before "
                     "counting on the cube law.",
        ),
    ),
    "API 682 Mechanical Seal Plans Explained": _t(
        "api 682 seal plans", ["mechanical seal", "centrifugal pump"],
        "process pump with mechanical seal support system and barrier fluid reservoir", PV,
        Matrix(
            title="Four common API 682 seal plans",
            caption="The piping plan around the seal is as important as the seal itself.",
            columns=["Plan 11", "Plan 23", "Plan 53A", "Plan 54"],
            rows=[
                ("What it does", ["Recirculates from\ndischarge to seal", "Closed loop through\na cooler", "Pressurised barrier\nreservoir (gas)", "Barrier from external\npressurised system"]),
                ("Arrangement", ["Single (1)", "Single (1)", "Dual pressurised (3)", "Dual pressurised (3)"]),
                ("Typical service", ["Clean, general\nduty", "Hot water,\nboiler feed", "Hazardous,\nvolatile", "Critical, high\nheat load"]),
            ],
            footnote="API 682 also covers seal categories and types; pick the arrangement from "
                     "the hazard first, then the plan that keeps the faces in good condition.",
        ),
    ),
    "Magnetic Drive Pumps: Uses and Limits": _t(
        "magnetic drive pump", ["chemical pump", "centrifugal pump"],
        "sealless magnetic drive chemical pump in a chemical plant", PV,
        Matrix(
            title="Magnetic drive or sealed pump?",
            caption="A mag-drive removes the shaft seal, and with it the main leak path.",
            columns=["Magnetic drive (sealless)", "Mechanical-seal pump"],
            rows=[
                ("Leak path", ["None; containment shell", "Seal faces;\nemissions possible"]),
                ("Best for", ["Toxic, hazardous,\ncorrosive, costly fluids", "Wide range,\nincluding solids"]),
                ("Solids / dry run", ["Poor; product-\nlubricated bearings", "Better;\nseal-dependent"]),
                ("Efficiency", ["Lower with metal shells\n(eddy-current losses)", "Higher"]),
                ("Failure modes", ["Decoupling, bearing wear,\noverheating at low flow", "Seal wear and\nleakage"]),
            ],
            footnote="Protect mag-drive pumps with dry-run and low-flow monitoring; most "
                     "failures come from running without liquid.",
        ),
    ),
    "Smart Valve Positioners Explained": _t(
        "smart valve positioner", ["control valve"],
        "digital valve positioner mounted on a control valve actuator", PV,
        Diagram(
            title="How a smart valve positioner works",
            caption="A closed loop that holds the valve where the control system asks.",
            stages=[
                Stage("Setpoint", "4-20 mA, HART\nor fieldbus"),
                Stage("Position sensing", "Non-contact\ntravel sensor"),
                Stage("Control", "Microprocessor drives\nI/P or piezo valve"),
                Stage("Actuator", "Air moves the stem\nuntil error is zero"),
                Stage("Diagnostics", "Friction, valve signature\nPartial stroke testing"),
            ],
            footnote="Diagnostics are only useful if someone reviews them; route alerts into "
                     "the maintenance system, not just the positioner's memory.",
        ),
    ),
}


# ── Infographics for pumps/valves/water topics already in the backlog ────────

EXISTING_INFOGRAPHICS = {
    "NPSH Explained: How to Avoid Pump Cavitation": Diagram(
        title="NPSH: keeping a pump out of cavitation",
        caption="NPSHa = suction pressure head + static head − vapour pressure head − suction losses.",
        stages=[
            Stage("NPSH available", "Set by the suction system\nCalculate at max flow"),
            Stage("NPSH required", "From the vendor curve\nNPSH3: 3% head drop"),
            Stage("Margin", "NPSHa above NPSHr\nwith margin (ANSI/HI 9.6.1)"),
            Stage("If short", "Raise the tank, bigger suction\nCooler liquid, lower speed"),
        ],
        footnote="NPSH3 is the point where cavitation already costs 3% of head; margin is "
                 "what keeps the pump clear of damage, not just of performance loss.",
    ),
    "Valve Selection Guide: Gate, Globe, Ball, Butterfly": Matrix(
        title="Gate, globe, ball or butterfly?",
        caption="Start from the function: isolate, or regulate.",
        columns=["Gate", "Globe", "Ball", "Butterfly"],
        rows=[
            ("Main job", ["Isolation", "Throttling", "Isolation,\nquick shut-off", "Isolation and\nthrottling, large lines"]),
            ("Open pressure drop", ["Very low", "High", "Very low\n(full bore)", "Low"]),
            ("Throttling", ["Poor", "Good", "Poor (V-port\nversions better)", "Moderate"]),
            ("Operation", ["Multi-turn,\nslow", "Multi-turn", "Quarter-turn", "Quarter-turn"]),
            ("Size & weight", ["Heavy when large", "Heavy", "Heavy when large", "Compact, light"]),
        ],
        footnote="Pressure class, materials and end connections come after the type; see "
                 "ASME B16.34 for ratings.",
    ),
    "Positive Displacement vs Centrifugal Pumps": Matrix(
        title="Centrifugal or positive displacement?",
        caption="The two families behave in opposite ways when the system changes.",
        columns=["Centrifugal", "Positive displacement"],
        rows=[
            ("Flow vs pressure", ["Flow changes with\nsystem head", "Near-constant flow\nat a given speed"]),
            ("Viscosity", ["Efficiency falls fast\nas viscosity rises", "Handles high viscosity\nwell"]),
            ("Flow control", ["Throttle valve or VFD", "Speed control;\nnever throttle discharge"]),
            ("Over-pressure", ["Limited by\nshut-off head", "Needs a relief valve"]),
            ("Typical use", ["Water, thin liquids,\nhigh flow", "Viscous, metering,\nshear-sensitive"]),
        ],
        footnote="Lobe, gear, screw, progressive cavity, diaphragm and piston pumps are all "
                 "positive displacement; each has its own limits on solids and pressure.",
    ),
    "Pressure Relief Valve Sizing (API 520) Explained": Diagram(
        title="Sizing a pressure relief valve",
        caption="API 521 finds the governing case; API 520 Part I sizes the orifice.",
        stages=[
            Stage("Scenarios", "Blocked outlet, fire,\ncontrol valve failure"),
            Stage("Relief rate", "Per scenario;\nthe largest governs"),
            Stage("Relieving pressure", "Set + overpressure: 10%\n16% multiple, 21% fire"),
            Stage("Required area", "API 520 equations\nwith Kd, Kb, Kc"),
            Stage("Orifice", "Next larger API 526\nletter (D to T)"),
            Stage("Installation", "Inlet loss < 3% of set\nCheck back pressure"),
        ],
        footnote="Liquid, vapour, steam and two-phase relief use different equations; "
                 "two-phase cases need the API 520 Annex methods or specialist software.",
    ),
    "Mechanical Seal Selection for Process Pumps": Diagram(
        title="Selecting a mechanical seal",
        caption="Following the API 682 logic: hazard first, then the hardware.",
        stages=[
            Stage("Fluid & conditions", "Pressure, temperature\nSolids, vapour margin"),
            Stage("Arrangement", "1 single, 2 dual unpressurised\n3 dual pressurised"),
            Stage("Seal type", "Pusher or bellows\nCartridge design"),
            Stage("Face materials", "Carbon vs SiC; SiC vs SiC\nfor abrasive duty"),
            Stage("Elastomers", "FKM, EPDM, FFKM\nby chemistry and heat"),
            Stage("Flush plan", "API plan to keep the\nfaces cool and clean"),
        ],
        footnote="A seal fails at the faces, but the cause is usually the environment around "
                 "them: dry running, flashing or solids in the seal chamber.",
    ),
    "RO Sizing for Electrolyser Feedwater: Worked Example": Diagram(
        title="Sizing an RO unit, step by step",
        caption="Membrane area = permeate flow ÷ design flux; feed flow = permeate ÷ recovery.",
        stages=[
            Stage("Permeate demand", "Water for the stack\nplus downstream losses"),
            Stage("Recovery", "Set by feed chemistry\noften 50-75% brackish"),
            Stage("Feed flow", "Permeate ÷ recovery\nPlus concentrate stream"),
            Stage("Design flux", "From feed water type\ntypically 15-25 L/m²·h"),
            Stage("Elements", "Area ÷ area per element\n(≈ 37 m² for 8-inch)"),
            Stage("Pump", "Feed pressure from\nprojection software"),
        ],
        footnote="Use the membrane maker's projection software for the final array; the "
                 "hand method is for budgeting and checking.",
    ),
    "Control Valve Selection for Hydrogen Service": Diagram(
        title="Control valves for hydrogen service",
        caption="Small molecules and embrittlement make sealing and materials the hard part.",
        stages=[
            Stage("Duty", "Cv at min / normal / max\nPressure drop, noise"),
            Stage("Body & trim", "Globe for fine throttling\nTrim for gas velocity"),
            Stage("Materials", "Austenitic stainless (316L)\nAvoid high-strength steels"),
            Stage("Stem sealing", "Low-emission packing\nor bellows; ISO 15848-1"),
            Stage("Seat tightness", "Leakage class per\nIEC 60534-4 / FCI 70-2"),
            Stage("Actuator", "Fail-safe action\nEx-rated positioner"),
        ],
        footnote="Hydrogen material rules depend on pressure and temperature; follow ASME "
                 "B31.12 or the project's hydrogen materials specification.",
    ),
    "Predictive Maintenance for Pumps Using AI": Diagram(
        title="Predictive maintenance for pumps",
        caption="From a sensor reading to a planned repair.",
        stages=[
            Stage("Sensors", "Vibration, bearing temp\nPressure, motor current"),
            Stage("Data", "Sampling and storage\nEdge or historian"),
            Stage("Features", "Vibration per ISO 20816\nSpectra, efficiency drift"),
            Stage("Models", "Anomaly detection\nRemaining useful life"),
            Stage("Action", "Work order and\nplanned stop"),
        ],
        footnote="Models need labelled failures to learn from; start with condition limits "
                 "and add machine learning as the failure history grows.",
    ),
}


# Publishing order for the pumps, valves and water cluster. Mixes the five
# angles and leads with the searches engineers make most often. Titles from
# generate_article.TOPICS appear here by name and move into this cluster.
PVW_ORDER = [
    "NPSH Explained: How to Avoid Pump Cavitation",
    "Centrifugal Pump Selection: A Step-by-Step Guide",
    "Valve Selection Guide: Gate, Globe, Ball, Butterfly",
    "Effluent Treatment Plant (ETP) Design Basics",
    "Positive Displacement vs Centrifugal Pumps",
    "Control Valve Sizing: Cv Calculation Explained",
    "How to Write a Pump Datasheet and Specification",
    "RO Sizing for Electrolyser Feedwater: Worked Example",
    "How Centrifugal Pumps Are Made: From Casting to Test",
    "Mechanical Seal Selection for Process Pumps",
    "Zero Liquid Discharge (ZLD) Systems Explained",
    "Pump Affinity Laws Explained with Examples",
    "Check Valve Types and How to Select One",
    "Slurry Pump Selection for Mining and Minerals",
    "VFDs for Pumps: When Variable Speed Saves Energy",
    "Pressure Relief Valve Sizing (API 520) Explained",
    "Sewage Treatment Plant Process: Stage by Stage",
    "Pump System Curve and Operating Point Explained",
    "Pump and Valve Procurement: From Enquiry to FAT",
    "Pump Performance Testing to ISO 9906 Explained",
    "AODD Pumps: Working Principle, Sizing and Uses",
    "Ultrafiltration vs Reverse Osmosis: Selection Guide",
    "Water Hammer in Pipelines: Causes and Prevention",
    "API 598 Valve Inspection and Pressure Testing",
    "Lobe Pumps: How They Work and Where to Use Them",
    "API 682 Mechanical Seal Plans Explained",
    "Water Treatment Plant Project Lifecycle (EPC)",
    "Pump Materials of Construction for Corrosive Fluids",
    "Chemical Dosing Pump Selection for Water Treatment",
    "Cooling Tower Water Treatment Basics",
    "Pump Installation and Commissioning Checklist",
    "ASME B16.34 Valve Pressure Classes Explained",
    "Sludge Pumps in Wastewater Treatment: Selection Guide",
    "Magnetic Drive Pumps: Uses and Limits",
    "Cast vs Forged Valve Bodies: Which to Specify",
    "High-Pressure Pumps for Reverse Osmosis Plants",
    "Hygienic Pumps and Valves for Food and Pharma",
    "Valves Used in Water Treatment Plants: Duty by Duty",
    "Smart Valve Positioners Explained",
    "Impeller Balancing Grades (ISO 21940-11) Explained",
    "Control Valve Selection for Hydrogen Service",
    "Predictive Maintenance for Pumps Using AI",
    "DFMEA for Mechanical Engineers: A Practical Guide",
    "Value Engineering (VA/VE) for Industrial Equipment",
]


def merge_into(topics: dict) -> dict:
    """Add the new topics and attach infographics to existing ones, in place.

    Raises if PVW_ORDER names a title that exists nowhere, so a typo fails the
    run loudly instead of silently dropping a topic from the schedule.
    """
    for title, spec in NEW_TOPICS.items():
        topics.setdefault(title, spec)
    for title, fig in EXISTING_INFOGRAPHICS.items():
        if title in topics:
            topics[title].setdefault("infographic", fig)
    missing = [t for t in PVW_ORDER if t not in topics]
    if missing:
        raise KeyError(f"PVW_ORDER names unknown topics: {missing}")
    return topics


def cluster_of(title: str) -> str:
    """'pvw' for pumps/valves/water topics, 'hydrogen' for everything else."""
    return "pvw" if title in PVW_ORDER else "hydrogen"
