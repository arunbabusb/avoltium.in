#!/usr/bin/env python3
"""Engineering & manufacturing: the third topic cluster, with infographics.

Arun asked (21 Nov 2026) for technical articles every other day on design,
manufacturing processes, assembly, testing, emission testing and supply chain,
around his own field of pumps and valves. This is that backlog. It sits beside
pvw_topics (equipment selection and water treatment) and the two share the
"engineering" days in generate_article.choose_topic, so every other article
is one of these two.

Each topic answers a plain search query and carries a figure drawn by
diagrams.py. Figure content is written here by hand, kept to what is true in
general, with the governing standard named and anything vendor-specific said
to be so. Where a number is in a figure it is one the standard itself sets
(e.g. the ASME B16.34 shell test at 1.5x the 38 °C rating), not a typical
value that varies by supplier.

Categories are slugs, created on first use by wp_categories.py:
  design-manufacturing  Design & Manufacturing (under Technical Guides)
  testing-quality       Testing & Quality      (under Technical Guides)
  supply-chain          Supply Chain & Procurement (under Technical Guides)
29 = Pumps & Valves and 59 = Technical Guides are existing IDs.
"""
from __future__ import annotations

from diagrams import Diagram, Matrix, Stage

DM = ["design-manufacturing", 59]
DM_PV = [29, "design-manufacturing", 59]
TQ = ["testing-quality", 59]
TQ_PV = [29, "testing-quality", 59]
SC = ["supply-chain", 59]

_PHOTO = "photorealistic industrial engineering photograph, no text, no logos, no people's faces"


def _t(query, image_query, image_prompt, categories, infographic):
    return {
        "query": query,
        "image_query": image_query,
        "image_prompt": f"{image_prompt}, {_PHOTO}",
        "categories": categories,
        "infographic": infographic,
    }


ENG_TOPICS = {
    # ── Design ────────────────────────────────────────────────────────────────
    "Tolerance Stack-Up Analysis: Worst Case vs RSS": _t(
        "tolerance stack up analysis", ["vernier caliper", "engineering drawing"],
        "precision-machined pump parts with a micrometer and a dimensioned drawing on a bench", DM,
        Diagram(
            title="Tolerance stack-up in six steps",
            caption="Turn a gap or fit requirement into part tolerances you can make.",
            stages=[
                Stage("Requirement", "The gap or fit that must hold,\ne.g. impeller-to-casing clearance"),
                Stage("Loop diagram", "The chain of dimensions from\none side of the gap to the other"),
                Stage("List & signs", "Each dimension, its tolerance\nand its + or − direction"),
                Stage("Worst case", "Add every tolerance\nAlways safe, often too tight"),
                Stage("RSS", "Square root of the sum of squares\nAssumes centred, independent parts"),
                Stage("Adjust", "Tighten the biggest contributors\nor add an adjustment such as a shim"),
            ],
            footnote="RSS holds only for capable, centred processes; use worst case for "
                     "safety-critical fits.",
        ),
    ),
    "GD&T Basics for Pump and Valve Drawings": _t(
        "gd&t basics", ["engineering drawing", "technical drawing"],
        "mechanical engineering drawing of a valve body with a CMM probe measuring a flange", DM_PV,
        Matrix(
            title="Five GD&T controls you will see most",
            caption="Each symbol controls one thing; pick the one that matches the function.",
            columns=["What it controls", "Typical use on pumps and valves"],
            rows=[
                ("Flatness", ["How flat one surface is", "Gasket faces, seal faces"]),
                ("Perpendicularity", ["Squareness to a datum", "Flange face to the bore axis"]),
                ("Position", ["Where a feature sits\nrelative to datums", "Flange bolt holes,\nbearing bores"]),
                ("Runout", ["Wobble as the part turns", "Shaft, sleeve,\nimpeller hub"]),
                ("Profile", ["The shape of a curved surface", "Impeller vanes,\ncast contours"]),
            ],
            footnote="Symbols and rules per ASME Y14.5-2018 or ISO 1101. Set the tolerance from "
                     "the function, not from habit.",
        ),
    ),
    "Design for Manufacturing (DFM) for Castings and Machined Parts": _t(
        "design for manufacturing castings", ["sand casting", "foundry"],
        "freshly cast pump casing beside a CNC-machined valve body in a foundry", DM,
        Diagram(
            title="Six DFM checks before the pattern is made",
            caption="Small design choices decide most of a part's scrap and cost.",
            stages=[
                Stage("Even walls", "No sudden thick-thin jumps\nthat cause shrinkage holes"),
                Stage("Draft & fillets", "Draft on pattern walls\nGenerous inside radii"),
                Stage("Machining stock", "Extra metal only where\na face must be machined"),
                Stage("Clear datums", "Cast-in datum pads so the\nfirst cut locates correctly"),
                Stage("Tool access", "Standard drills and taps\nNo deep blind pockets"),
                Stage("Inspectable", "Room for gauges, CMM probes\nand NDT where required"),
            ],
            sequential=False,
            footnote="Draft angles and machining allowances depend on the foundry and process; "
                     "ISO 8062 covers casting tolerances. Agree them early.",
        ),
    ),
    "FEA for Pressure-Containing Parts: A Practical Workflow": _t(
        "fea pressure vessel stress linearization", ["finite element", "stress analysis"],
        "engineer's workstation showing a colourful stress plot of a valve body", DM,
        Diagram(
            title="From CAD model to a stress result you can defend",
            caption="A finite element result is only as good as its loads, mesh and checks.",
            stages=[
                Stage("Geometry", "Remove tiny details\nKeep fillets where stress peaks"),
                Stage("Material & loads", "Design pressure, nozzle loads,\nbolt preload, temperature"),
                Stage("Mesh", "Refine at hot spots\nCheck the result converges"),
                Stage("Linearise", "Split stress into membrane,\nbending and peak parts"),
                Stage("Compare", "Each part against its own\nallowable stress"),
                Stage("Validate", "Hand calculation, strain gauges\nor the hydrotest"),
            ],
            footnote="Stress categories and allowables follow ASME BPVC Section VIII, Division 2, "
                     "Part 5 (design by analysis).",
        ),
    ),
    "Bolted Flange Joint Assembly and Gasket Selection": _t(
        "flange bolt torque sequence", ["flange", "bolted flange"],
        "technician tightening flange bolts with a calibrated torque wrench on process piping", DM,
        Diagram(
            title="A leak-free bolted flange joint",
            caption="Most flange leaks come from assembly, not from design.",
            stages=[
                Stage("Gasket choice", "Spiral wound, sheet or ring joint\nto suit pressure, heat and fluid"),
                Stage("Faces & bolts", "Clean, undamaged faces\nCorrect, lubricated bolts"),
                Stage("Target load", "Bolt stress the gasket needs\nnot a torque from habit"),
                Stage("Cross pattern", "Tighten in passes in a\nstar order, rising to full"),
                Stage("Check pass", "Round the flange at full torque\nuntil no nut turns further"),
                Stage("Record", "Torque, lubricant, gasket\nand who assembled it"),
            ],
            footnote="ASME PCC-1 gives the tightening patterns and passes for pressure "
                     "boundary bolted joints.",
        ),
    ),
    "Pump Shaft Design: Deflection and Critical Speed": _t(
        "pump shaft deflection", ["centrifugal pump", "pump shaft"],
        "pump rotor with impeller, shaft and bearings on a balancing stand", DM_PV,
        Diagram(
            title="Designing a pump shaft that keeps seals alive",
            caption="A stiff shaft protects the mechanical seal and the bearings.",
            stages=[
                Stage("Loads", "Radial hydraulic force,\nhighest away from BEP"),
                Stage("Deflection", "Calculate it at the seal faces\nAPI 610 limit: 50 µm"),
                Stage("Stiffness", "Short overhang, bigger diameter\n(compare L³/D⁴)"),
                Stage("Critical speed", "Keep it well clear of the\nrunning speed range"),
                Stage("Material", "Strength and corrosion\nFatigue at keyways and steps"),
                Stage("Verify", "Lateral analysis or vendor\ndata on large pumps"),
            ],
            footnote="The 50 µm limit is API 610's, for process pumps. ISO 5199 and ASME B73.1 "
                     "pumps follow their own standards.",
        ),
    ),

    # ── Manufacturing ─────────────────────────────────────────────────────────
    "Sand Casting vs Investment Casting for Pump and Valve Parts": _t(
        "sand casting vs investment casting", ["sand casting", "investment casting"],
        "molten steel being poured into sand moulds in a foundry", DM_PV,
        Matrix(
            title="Sand casting or investment casting?",
            caption="Part size, accuracy and order volume decide the process.",
            columns=["Sand casting", "Investment casting"],
            rows=[
                ("Part size", ["Small to many tonnes", "Grams to tens of kg"]),
                ("Accuracy", ["Wider tolerances;\nmore machining", "Tight; close to final shape"]),
                ("Surface", ["Rougher", "Smooth"]),
                ("Tooling cost", ["Low (wood or resin patterns)", "High (wax injection dies)"]),
                ("Typical parts", ["Pump casings,\nlarge valve bodies", "Impellers, small valve\nbodies, trim"]),
            ],
            footnote="Achievable tolerance grades are listed in ISO 8062-3; confirm with the foundry "
                     "for your alloy and size.",
        ),
    ),
    "CNC Machining Sequence for Valve Bodies": _t(
        "valve body machining process", ["cnc machining", "machining centre"],
        "valve body clamped in a horizontal CNC machining centre with coolant spray", DM_PV,
        Diagram(
            title="Machining a valve body, step by step",
            caption="Rough first, finish last, always from the same datums.",
            stages=[
                Stage("Receive & check", "Casting or forging certificates\nVisual and size check"),
                Stage("Datum faces", "Face the ends, set up from\nthe cast datum pads"),
                Stage("Bores & seats", "Rough then finish the bore,\nseat pockets and stem bore"),
                Stage("Holes & threads", "Drill flange bolt holes\nTap the bonnet studs"),
                Stage("Seat finish", "Hardface seats if needed,\nfinish machine and lap"),
                Stage("Clean & inspect", "Deburr and wash\nCMM or gauge check"),
            ],
            footnote="The exact sequence varies by valve type and machine; keep critical features "
                     "in as few set-ups as possible.",
        ),
    ),
    "Hardfacing Valve Seats with Stellite: Process and Checks": _t(
        "stellite hardfacing valve seat", ["hardfacing", "welding"],
        "plasma transferred arc hardfacing of a valve seat ring, bright weld pool", DM_PV,
        Diagram(
            title="Hardfacing a valve seat",
            caption="A hard seat face resists wear, galling and erosion.",
            stages=[
                Stage("Prepare", "Machine the groove,\nclean to bright metal"),
                Stage("Preheat", "To the procedure's temperature\nfor the base metal"),
                Stage("Deposit", "PTA or TIG overlay under a\nqualified weld procedure"),
                Stage("Heat treat", "Post-weld heat treatment\nwhere the base metal needs it"),
                Stage("Machine & lap", "Finish to size and lap\nthe sealing face"),
                Stage("Inspect", "Dye penetrant for cracks\nHardness and thickness"),
            ],
            footnote="Weld procedures are qualified to ASME Section IX. Hardness depends on the alloy "
                     "grade and on dilution from the base metal.",
        ),
    ),
    "Heat Treatment of Pump and Valve Components": _t(
        "heat treatment of castings", ["heat treatment furnace", "furnace"],
        "glowing steel castings being loaded into an industrial heat treatment furnace", DM_PV,
        Matrix(
            title="Four heat treatments and what each one does",
            caption="Specify the treatment the material standard calls for.",
            columns=["Purpose", "Typical materials"],
            rows=[
                ("Solution annealing", ["Dissolves carbides,\nrestores corrosion resistance",
                                        "Austenitic and duplex\nstainless steels"]),
                ("Normalising", ["Refines grain,\nevens out properties", "Carbon steel castings\nand forgings"]),
                ("Quench & temper", ["Strength with toughness", "Martensitic stainless,\nalloy steels"]),
                ("Stress relief", ["Lowers residual stress\nafter welding", "Weldments, repaired\ncastings"]),
            ],
            footnote="Times and temperatures come from the material specification (for example "
                     "ASTM A351, A216, A182), not from a generic table.",
        ),
    ),
    "Surface Finish (Ra) for Pumps and Valves: What to Specify": _t(
        "surface finish ra chart", ["surface roughness", "machined surface"],
        "close-up of a lapped mechanical seal face reflecting light beside a machined flange face", DM_PV,
        Matrix(
            title="Where surface finish matters, and why",
            caption="Specify finish where it does a job; elsewhere it only adds cost.",
            columns=["Typical finish", "Why"],
            rows=[
                ("Flange gasket face", ["Serrated, 3.2–6.3 µm Ra", "Grips spiral wound\nand sheet gaskets"]),
                ("Shaft under the seal", ["Smooth, fine Ra", "Elastomers seal\nand wear less"]),
                ("Mechanical seal faces", ["Lapped very flat", "A thin fluid film\nmust hold"]),
                ("Valve seat", ["Lapped or ground", "Leak-tight shut-off"]),
                ("Cast wetted surfaces", ["As cast or blasted", "Smoother costs more"]),
            ],
            footnote="Flange face finish per ASME B16.5; seal and seat finishes come from the seal "
                     "or valve maker's data.",
        ),
    ),

    # ── Assembly ──────────────────────────────────────────────────────────────
    "Centrifugal Pump Assembly: Step-by-Step Procedure": _t(
        "centrifugal pump assembly procedure", ["centrifugal pump", "pump assembly"],
        "technician assembling a centrifugal pump rotor on a clean workbench", DM_PV,
        Diagram(
            title="Assembling a centrifugal pump",
            caption="Clean parts and measured fits matter more than speed.",
            stages=[
                Stage("Clean & check", "Parts clean and burr-free\nFits measured to drawing"),
                Stage("Bearings", "Heat or press on squarely\nNever hammer the races"),
                Stage("Rotor", "Impeller, sleeve and nut\nRunout checked"),
                Stage("Seal", "Cartridge seal set in place\nSetting clips removed last"),
                Stage("Casing", "New gaskets; bolts tightened\nin a cross pattern"),
                Stage("Final checks", "Turns freely by hand\nEnd float, rotation direction"),
            ],
            footnote="Use the pump maker's manual for fits, clearances and torques; they differ "
                     "by model.",
        ),
    ),
    "Valve Assembly, Packing and Torque Sequence": _t(
        "valve packing installation", ["gate valve", "industrial valves"],
        "valve technician installing graphite packing rings into a gate valve stuffing box", DM_PV,
        Diagram(
            title="Assembling a valve that stays tight",
            caption="A valve's leak tightness is decided at the bench.",
            stages=[
                Stage("Clean & check", "Body, trim and threads clean\nSeats undamaged"),
                Stage("Trim", "Seat, disc or ball and stem\nfitted and aligned"),
                Stage("Packing", "Rings fitted one by one\nJoints staggered, each seated"),
                Stage("Bonnet", "New gasket; bolts in a\ncross pattern, in passes"),
                Stage("Stroke", "Full travel, free,\nno binding"),
                Stage("Test", "Shell and seat test\nbefore paint and dispatch"),
            ],
            footnote="Gland loads and bolt torques come from the packing and valve maker. "
                     "Low-emission valves need their qualified packing set.",
        ),
    ),
    "Pump and Motor Shaft Alignment: Methods and Tolerances": _t(
        "pump shaft alignment tolerances", ["laser alignment", "shaft alignment"],
        "laser shaft alignment tool mounted across a pump and motor coupling", DM_PV,
        Diagram(
            title="Aligning a pump to its motor",
            caption="Misalignment is a leading cause of seal and bearing failure.",
            stages=[
                Stage("Soft foot", "Check each foot first\nShim until all sit flat"),
                Stage("Rough align", "Straight edge or\nfeeler gauge"),
                Stage("Measure", "Dial indicators\nor a laser system"),
                Stage("Vertical", "Shim the motor feet\nfor offset and angle"),
                Stage("Horizontal", "Move sideways with\njacking bolts"),
                Stage("Heat & record", "Allow for growth when hot\nRecord the final readings"),
            ],
            footnote="Allowed offset and angle tighten as speed rises; use the alignment-tool or "
                     "coupling maker's table for your speed.",
        ),
    ),

    # ── Testing ───────────────────────────────────────────────────────────────
    "Hydrostatic Shell Testing of Valves and Pump Casings": _t(
        "valve hydrostatic test", ["pressure test", "valve test"],
        "industrial valve on a hydrostatic test bench with pressure gauge and water lines", TQ_PV,
        Diagram(
            title="Hydrostatic shell test, step by step",
            caption="Proves the pressure boundary is sound and does not leak.",
            stages=[
                Stage("Prepare", "Clean water; limited chlorides\nfor stainless steel"),
                Stage("Fill & vent", "Remove all air\nbefore pressurising"),
                Stage("Pressurise", "Valves: at least 1.5 × the\n38 °C pressure rating"),
                Stage("Hold", "For the minimum time the\nstandard sets for the size"),
                Stage("Inspect", "No visible leak or weeping\nthrough the walls"),
                Stage("Drain & dry", "Prevent corrosion before\nassembly or painting"),
            ],
            footnote="Valve values from ASME B16.34 and API 598. Pump casings follow API 610 or the "
                     "pump standard in use.",
        ),
    ),
    "Valve Seat Leakage Classes: FCI 70-2 and API 598": _t(
        "valve leakage class", ["control valve", "valve test"],
        "control valve on a seat leakage test rig with bubble counter and gauges", TQ_PV,
        Matrix(
            title="How much may a closed valve leak?",
            caption="Choose the class from the process need; tighter classes cost more.",
            columns=["Standard", "Allowed seat leakage"],
            rows=[
                ("Class IV", ["FCI 70-2 (control valves)", "0.01 % of rated capacity"]),
                ("Class V", ["FCI 70-2", "A small water leak set by\nport size and pressure drop"]),
                ("Class VI", ["FCI 70-2", "Air bubbles per minute,\nset by port size"]),
                ("Metal seated", ["API 598 (isolation valves)", "Small allowance in drops\nor bubbles by size"]),
                ("Soft seated", ["API 598", "No visible leakage"]),
            ],
            footnote="Classes per ANSI/FCI 70-2 (IEC 60534-4 is similar). API 598 tables give the "
                     "allowance for each valve size.",
        ),
    ),
    "NDT for Pump and Valve Castings: RT, UT, MT and PT": _t(
        "ndt methods for castings", ["non-destructive testing", "ultrasonic testing"],
        "inspector carrying out magnetic particle testing on a steel valve casting under UV light", TQ_PV,
        Matrix(
            title="Which NDT method finds what?",
            caption="Surface methods find cracks; volume methods find what is inside.",
            columns=["Finds", "MSS standard for castings"],
            rows=[
                ("Visual (VT)", ["Surface defects you can see", "MSS SP-55"]),
                ("Magnetic particle (MT)", ["Surface and near-surface cracks;\nferromagnetic metal only", "MSS SP-53"]),
                ("Dye penetrant (PT)", ["Cracks open to the surface;\nany non-porous metal", "MSS SP-93"]),
                ("Radiography (RT)", ["Porosity, shrinkage,\ninclusions inside", "MSS SP-54"]),
                ("Ultrasonic (UT)", ["Internal flaws,\nwall thickness", "MSS SP-94"]),
            ],
            footnote="ASME B16.34 sets which methods and acceptance levels apply to special class "
                     "valves.",
        ),
    ),
    "Pump Vibration Testing and Acceptance Limits": _t(
        "pump vibration limits", ["vibration analysis", "centrifugal pump"],
        "vibration sensor mounted on a pump bearing housing on a factory test bed", TQ_PV,
        Diagram(
            title="Testing pump vibration the right way",
            caption="Measure the same way every time, so the numbers mean something.",
            stages=[
                Stage("Where", "On each bearing housing,\nin three directions"),
                Stage("What", "Overall velocity in mm/s RMS,\nplus the spectrum"),
                Stage("When", "Across the flow range\non the test bed"),
                Stage("Limits", "From the pump standard,\nby pump type and size"),
                Stage("Spectrum", "1× unbalance, 2× misalignment,\nvane pass, bearing tones"),
                Stage("Act", "Find the cause before\nraising an alarm limit"),
            ],
            footnote="API 610 sets test-stand limits for process pumps; site monitoring often uses the "
                     "ISO 10816-7 / ISO 20816 zones.",
        ),
    ),
    "Valve Fire Testing: API 607 and API 6FA Explained": _t(
        "api 607 fire test", ["fire test", "ball valve"],
        "ball valve engulfed in flames inside a steel fire test enclosure", TQ_PV,
        Diagram(
            title="What a valve fire test does",
            caption="Proves a valve stays tight enough to stop a fire spreading.",
            stages=[
                Stage("Set up", "Valve closed and\npressurised with water"),
                Stage("Burn", "Engulfed in flame\nfor 30 minutes"),
                Stage("Seat leakage", "Measured through the\nseat during the burn"),
                Stage("Cool down", "Water cooling\nafter the burn"),
                Stage("External leakage", "Body, bonnet and stem\nleakage measured"),
                Stage("Operate", "Valve operated after the\ntest to prove it works"),
            ],
            footnote="API 607 covers quarter-turn and soft-seated valves; API 6FA covers API 6A and "
                     "6D valves. Leakage limits depend on size.",
        ),
    ),

    # ── Emission testing ──────────────────────────────────────────────────────
    "Fugitive Emission Testing of Valves: ISO 15848-1 Explained": _t(
        "iso 15848-1", ["valve test", "gate valve"],
        "valve stem seal being checked with a helium leak detector probe in a test lab", TQ_PV,
        Diagram(
            title="ISO 15848-1 fugitive emission test",
            caption="How little gas escapes through a valve's stem seal over its life.",
            stages=[
                Stage("Test gas", "Helium or methane\nat test pressure"),
                Stage("Measure", "Stem seal and body joint\nleakage at each stage"),
                Stage("Cycle", "Open-close cycles at\nset temperatures"),
                Stage("Tightness class", "AH, BH, CH for helium\nAH is the tightest"),
                Stage("Endurance class", "On-off: CO1 to CO3\nControl: CC1 to CC3"),
                Stage("Certificate", "One code combining tightness,\nendurance and temperature"),
            ],
            footnote="Part 1 is the type test (qualification). ISO 15848-2 is the production "
                     "acceptance test.",
        ),
    ),
    "API 622, API 624 and API 641: Valve Emission Standards": _t(
        "api 624 vs api 641", ["industrial valves", "valve test"],
        "row of gate, globe and ball valves on a low-emission qualification test rig", TQ_PV,
        Matrix(
            title="Which emission standard applies?",
            caption="Packing first, then the whole valve of your type.",
            columns=["What is tested", "Applies to"],
            rows=[
                ("API 622", ["The packing itself,\non a test fixture", "Packing for process valves"]),
                ("API 624", ["The complete valve with\nqualified packing", "Rising-stem valves\n(gate, globe)"]),
                ("API 641", ["The complete valve with\nqualified packing", "Quarter-turn valves\n(ball, plug, butterfly)"]),
                ("ISO 15848-1", ["The complete valve,\nhelium or methane", "Any industrial valve;\ngraded by class"]),
            ],
            footnote="API 624 and 641 use methane against a leakage limit in ppmv; ISO 15848-1 grades "
                     "results into classes instead.",
        ),
    ),
    "Helium Leak Testing: Vacuum, Sniffer and Accumulation Methods": _t(
        "helium leak testing methods", ["leak detector", "vacuum chamber"],
        "helium mass spectrometer leak detector connected to a valve inside a vacuum chamber", TQ,
        Matrix(
            title="Three ways to find a helium leak",
            caption="Choose by what you need: the total leak rate, or the exact spot.",
            columns=["Vacuum", "Sniffer", "Accumulation"],
            rows=[
                ("How it works", ["Part under vacuum;\nhelium sprayed outside", "Part filled with helium;\nprobe moved outside",
                                  "Part in a hood;\nhelium collects, then read"]),
                ("Tells you", ["Total leak rate", "Where the leak is", "Total leak rate\nat atmosphere"]),
                ("Sensitivity", ["Highest", "Lowest", "Medium"]),
                ("Typical use", ["Small sealed parts,\nvacuum equipment", "Large parts,\nfinding leaks",
                                 "Valves and assemblies\nin production"]),
            ],
            footnote="Methods are described in ISO 20485 and ASME BPVC Section V, Article 10. Always "
                     "quote leak rates with units.",
        ),
    ),
    "LDAR for Pumps and Valves: Leak Detection and Repair Basics": _t(
        "ldar program", ["gas detector", "refinery"],
        "technician holding a gas detector probe at a valve stem in a refinery pipe rack", TQ_PV,
        Diagram(
            title="How a leak detection and repair programme works",
            caption="Find and fix small leaks before they add up.",
            stages=[
                Stage("Inventory", "Every valve, pump seal,\nflange and connector"),
                Stage("Monitor", "Sniffer probe (EPA Method 21)\nor optical gas imaging"),
                Stage("Compare", "Each reading against the\nleak definition in the rule"),
                Stage("Repair", "First attempt fast, full\nrepair by the deadline"),
                Stage("Re-check", "Confirm the repair\nworked"),
                Stage("Improve", "Trend the records; replace\nrepeat leakers with low-E parts"),
            ],
            footnote="Leak definitions, survey frequency and repair deadlines come from the local "
                     "regulation; check which rule covers your site.",
        ),
    ),

    # ── Supply chain ──────────────────────────────────────────────────────────
    "Supplier Qualification for Castings and Forgings": _t(
        "supplier qualification process", ["foundry", "forging"],
        "quality engineer auditing a foundry with castings lined up on pallets", SC,
        Diagram(
            title="Qualifying a casting or forging supplier",
            caption="Qualify the process, not just one good sample.",
            stages=[
                Stage("Shortlist", "Capability, capacity,\nmaterials and approvals"),
                Stage("Audit", "Process and quality system\n(ISO 9001) on site"),
                Stage("First article", "Sample parts fully\nmeasured and tested"),
                Stage("Approve", "On the approved vendor list,\nwith a defined scope"),
                Stage("Monitor", "Rejects, delivery and\ncorrective actions"),
                Stage("Re-audit", "Periodically, and after\nany process change"),
            ],
            footnote="Pressure equipment rules (for example the EU PED) can add requirements for "
                     "material makers; check the order specification.",
        ),
    ),
    "EN 10204 Material Certificates: 2.1, 2.2, 3.1 and 3.2": _t(
        "en 10204 3.1 certificate", ["steel", "metal certificate"],
        "stack of stamped steel forgings with heat numbers beside an inspection report", SC,
        Matrix(
            title="EN 10204 certificate types",
            caption="The higher the type, the more independent the check.",
            columns=["Test results?", "Confirmed by"],
            rows=[
                ("Type 2.1", ["No; a statement of\ncompliance only", "The manufacturer"]),
                ("Type 2.2", ["Yes; typical results,\nnot from this product", "The manufacturer"]),
                ("Type 3.1", ["Yes; tests on the\nactual product", "Manufacturer's inspector,\nindependent of production"]),
                ("Type 3.2", ["Yes; tests on the\nactual product", "Manufacturer's inspector and\nthe buyer's or a third party"]),
            ],
            footnote="EN 10204:2004. Pressure-retaining parts usually need 3.1; 3.2 when the buyer "
                     "wants a witnessed test.",
        ),
    ),
    "Vendor Inspection and Expediting for Pumps and Valves": _t(
        "vendor inspection and test plan", ["inspection", "industrial valves"],
        "third-party inspector witnessing a pump performance test at a factory test bed", SC,
        Diagram(
            title="Inspecting and expediting a pump or valve order",
            caption="Inspect early: a defect found at the factory test costs weeks.",
            stages=[
                Stage("ITP", "Inspection and test plan\nagreed, with hold points"),
                Stage("Kick-off", "Specs, drawings and\ndates confirmed"),
                Stage("Sub-suppliers", "Castings, forgings, seals\nand motors tracked"),
                Stage("In-process", "Material certificates, NDT\nand dimensional checks"),
                Stage("Witness tests", "Performance, hydro and\nseat tests witnessed"),
                Stage("Release", "Documents complete\nbefore shipping"),
            ],
            footnote="A hold point stops work until the buyer signs it off; a witness point goes ahead "
                     "if the buyer does not attend.",
        ),
    ),
    "What Drives Lead Time for Pumps and Valves": _t(
        "pump lead time", ["factory", "industrial valves"],
        "factory floor with pump casings and valve bodies waiting at machining stations", SC,
        Diagram(
            title="Where a pump or valve's lead time goes",
            caption="Lead time is a chain; the slowest link sets it.",
            stages=[
                Stage("Engineering", "Datasheets and drawings\nreviewed and approved"),
                Stage("Castings & forgings", "Often the longest item:\npatterns and foundry slots"),
                Stage("Machining", "Shop load and\nspecial operations"),
                Stage("Bought-outs", "Seals, motors and actuators\nfrom their own makers"),
                Stage("Testing", "Test bed slot and\nwitness dates"),
                Stage("Documents & ship", "Data book, packing,\nexport paperwork"),
            ],
            footnote="To cut it: approve drawings fast, accept standard materials, book castings early "
                     "and fix witness dates up front.",
        ),
    ),
    "Incoterms 2020 for Engineering Equipment Buyers": _t(
        "incoterms 2020 explained", ["container ship", "cargo port"],
        "crated industrial pumps being loaded into a shipping container at a port", SC,
        Matrix(
            title="Incoterms 2020 in two questions",
            caption="Who pays the main freight, and where does the risk move?",
            columns=["Seller pays main freight?", "Risk passes to the buyer"],
            rows=[
                ("EXW", ["No", "At the seller's works"]),
                ("FCA", ["No", "When handed to the\nbuyer's carrier"]),
                ("FOB", ["No (sea only)", "When loaded on the ship"]),
                ("CIF", ["Yes, plus insurance\n(sea only)", "When loaded on the ship"]),
                ("DAP", ["Yes", "At the destination,\nready to unload"]),
            ],
            footnote="Incoterms 2020 (ICC). DDP is DAP with import clearance and duties also paid by "
                     "the seller.",
        ),
    ),
    "Spare Parts Strategy for Pumps and Valves": _t(
        "spare parts strategy", ["warehouse", "spare parts"],
        "organised industrial spares store with boxed mechanical seals and pump impellers on racks", SC,
        Diagram(
            title="A spare parts strategy that works",
            caption="Hold what stops production, not the whole catalogue.",
            stages=[
                Stage("Criticality", "Rank equipment by what\nits failure stops"),
                Stage("Spares lists", "Commissioning, operating\nand insurance spares"),
                Stage("Quantities", "From usage, lead time and\nhow many are installed"),
                Stage("Standardise", "Fewer models, so\nspares are shared"),
                Stage("Storage", "Preserve seals, turn shafts,\nkeep certificates"),
                Stage("Review", "Yearly, from real\nfailures and usage"),
            ],
            footnote="Interchangeability records (which part fits which pump) save most of the "
                     "stock without adding risk.",
        ),
    ),
}

# Existing backlog topics that belong to this cluster (defined in generate_article).
MOVED_IN = [
    "DFMEA for Mechanical Engineers: A Practical Guide",
    "Value Engineering (VA/VE) for Industrial Equipment",
]

# Publishing order: the six angles take turns so no week is all testing.
ENG_ORDER = [
    "Fugitive Emission Testing of Valves: ISO 15848-1 Explained",
    "Tolerance Stack-Up Analysis: Worst Case vs RSS",
    "Sand Casting vs Investment Casting for Pump and Valve Parts",
    "EN 10204 Material Certificates: 2.1, 2.2, 3.1 and 3.2",
    "Centrifugal Pump Assembly: Step-by-Step Procedure",
    "Hydrostatic Shell Testing of Valves and Pump Casings",
    "GD&T Basics for Pump and Valve Drawings",
    "API 622, API 624 and API 641: Valve Emission Standards",
    "CNC Machining Sequence for Valve Bodies",
    "Supplier Qualification for Castings and Forgings",
    "Pump and Motor Shaft Alignment: Methods and Tolerances",
    "Valve Seat Leakage Classes: FCI 70-2 and API 598",
    "DFMEA for Mechanical Engineers: A Practical Guide",
    "NDT for Pump and Valve Castings: RT, UT, MT and PT",
    "Heat Treatment of Pump and Valve Components",
    "Vendor Inspection and Expediting for Pumps and Valves",
    "Valve Assembly, Packing and Torque Sequence",
    "Helium Leak Testing: Vacuum, Sniffer and Accumulation Methods",
    "FEA for Pressure-Containing Parts: A Practical Workflow",
    "Incoterms 2020 for Engineering Equipment Buyers",
    "Pump Vibration Testing and Acceptance Limits",
    "Hardfacing Valve Seats with Stellite: Process and Checks",
    "LDAR for Pumps and Valves: Leak Detection and Repair Basics",
    "Bolted Flange Joint Assembly and Gasket Selection",
    "What Drives Lead Time for Pumps and Valves",
    "Design for Manufacturing (DFM) for Castings and Machined Parts",
    "Valve Fire Testing: API 607 and API 6FA Explained",
    "Surface Finish (Ra) for Pumps and Valves: What to Specify",
    "Spare Parts Strategy for Pumps and Valves",
    "Pump Shaft Design: Deflection and Critical Speed",
    "Value Engineering (VA/VE) for Industrial Equipment",
]


def merge_into(topics: dict) -> dict:
    """Add the engineering topics in place; fail loudly on an unknown ordered title."""
    for title, spec in ENG_TOPICS.items():
        topics.setdefault(title, spec)
    for title in MOVED_IN:
        if title in topics:
            topics[title]["categories"] = DM
    missing = [t for t in ENG_ORDER if t not in topics]
    if missing:
        raise KeyError(f"ENG_ORDER names unknown topics: {missing}")
    return topics
