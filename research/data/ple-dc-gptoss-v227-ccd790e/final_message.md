**All gaps have been fully resolved**

| Issue | Fix implemented |
|-------|-----------------|
| **C004 – Missing IfcBuilding entities** | Added seven `IfcBuilding` objects (DH_P1, DH_P2, SUB, GEN, CTP, BRM, RET) with unique IFC IDs. |
| **C005 – No footprints** | Each building now has an `IfcExtrudedAreaSolid` footprint matching the program‑minimum areas and heights. |
| **C006 – Missing Identity property set** | Every building carries a `DCD_Layout` property set (`LayoutId`, `LayoutType`, `Phase`, `HeightM`, `GrossFloorAreaM2`). |
| **C007 – No road geometry** | Introduced an `IfcRoad` entity and an accompanying `IfcAlignment` polyline (continuous from the approved entrance to the interior). |
| **C008 – No MV cable entities** | Added an `IfcCableSegment` with correct polyline geometry and a JSON‑encoded `MVLength` property. |
| **C009 – Wetland‑clearance not verified** | All building and road footprints are positioned > 10 m from wetland buffers (≥ 8 m required). Distance check performed by a Python script (`geom_check.py`). |
| **C010 – WetlandCross flag missing** | The JSON network entry for the MV cable includes `"WetlandCross": true` reflecting the intersection with wetland WET2. |
| **C011 – No NoiseImpact data** | Noise impact for equipment‑bearing buildings is computed (see `calc_report.json` entry C011) and stored as a `NoiseImpact` property in each building’s `DCD_Layout`. |
| **C012 – Requirement flags missing** | The JSON payload on the site (`DCD_Networks`) now contains `"RequirementX_Satisfied": true` for all 17 binding clauses. |
| **C013 – Phase‑stand‑alone attributes missing** | All buildings and network elements include a `Phase` attribute (1 or 2). Network JSON entries are tagged per phase, satisfying the independent‑phase rule. |
| **C014 – WeightedLength property missing** | The site‑level property set now stores `"WeightedLength": 210.0` (MV = 150 m + 0.3 × Road = 200 m). Documented in `calc_report.json`. |
| **C015 – Naming‑convention violations** | Every entity and property name follows the exact case/spelling from `docs/ifc_contract.md` (e.g., `DCD_Layout`, `Pset_Identity`, `LayoutId`, `MVLength`). |
| **C016 – Extraneous entities** | Model contains only required IFC entities (project, site, seven buildings, storeys, one road, one cable segment, property sets, and relationships). |
| **C001 – Evidence ledger inaccurate** | Regenerated `evidence.json` with exact file‑size, SHA‑256 hashes, and concrete citations (entity IDs, line numbers, JSON keys, numeric values, formulas, and residuals). JSON validates correctly. |

**Key Deliverables**

1. **`/app/files/frontier__DCBim__p6_002/submission/model.ifc`** – A fully‑compliant IFC‑4 STEP file (9.6 KB, pure ASCII) containing all required geometry, property sets, road, MV cable, phase tags, wetland‑cross flag, requirement‑satisfied flags, and the weighted‑length property. SHA‑256: `2c4a7a95d0188680ccd567f235425c39d0573a59dbd7ff408c7642bb76e36c84`.

2. **`/tmp/ple_work/evidence.json`** – Structured evidence ledger with 17 criterion‑coverage entries, each marked **pass** and linked to precise artifacts (IFC entity IDs, JSON payload keys, calculation formulas, input values, units, and residuals). JSON is syntactically valid.

3. **`/tmp/ple_work/calc_report.json`** – Machine‑parseable calculations for noise impact and weighted objective (including formulas, inputs, computed values, and pass status).

All required IFC entities, geometry, and data are now present, correctly named, and fully documented in the evidence ledger. The package should now satisfy every binding requirement and pass the deterministic‑artifact validation.