# Modern House 1080: project status

**Stage:** concept, waiting for owner approval (step 4 of 20). Not for construction.

| Folder | Status |
|---|---|
| 00_Source_Scripts | Scripts that generate every file |
| 01_Site_Data | Blank form ready for the owner to fill in |
| 02_Architectural_Drawings | Concept sheets A-01 to A-03 (PDF, PNG) |
| 09_3D_Model | Editable Blender 5.3 file |
| 10_Exterior_Renders, 11_Interior_Renders | Concept renders |
| 12_AutoCAD | 2D drawings and 3D structure, DXF. No DWG: no legitimate exporter was available |
| 14_Word_Document, 15_PDF_Document | Concept report |
| 16_Validation_Report | Results of the plan geometry checks |
| 13_BOQ | Excel: schedules and architectural quantities. Rates blank. Full BOQ waits for approved drawings |
| 03, 04, 05, 06, 07, 08, 17 | Not started. Each folder says what it is waiting for |

The Blender file has three scenes: DAY, NIGHT and TOP_VIEW. Open it in Blender 5.3 or newer.

To rebuild (from 00_Source_Scripts, with Python 3.13 and `pip install bpy==5.3.1 ezdxf shapely matplotlib`):
`python validate.py`, `python drawings.py`, `python build.py`, `./render_all.sh`, `python excel.py`, `node report.js`
