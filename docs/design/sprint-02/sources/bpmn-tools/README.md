# BPMN generation and local verification

The canonical deliverables are the seven `.bpmn` files in `../bpmn/`, with SVG and PNG views in `../../diagrams/bpmn/`. The generation script is a reproducible snapshot of the P00.04 conceptual models and uses the same geometry for BPMN DI and the local SVG renderer; it **overwrites** those 21 files if run, so use a copy when experimenting. Direct edits in bpmn.io will not automatically update the generation script. For subsequent edits, use the BPMN source as authority and re-export from your BPMN editor.

Python dependencies: `lxml`, `cairosvg`, `Pillow`. From this directory:

```bash
python validate_bpmn.py
# Only to regenerate the P00.04 snapshot in a disposable copy:
python generate_bpmn.py
python validate_bpmn.py
```

The validator checks references, node/flow ownership, reachability, conditions, event/message linkage, complete DI, geometry and rendered artifact integrity; it is not an OMG XSD or bpmn.io engine validator. For the remaining gate, visit https://demo.bpmn.io/ in a connected browser, open each `.bpmn` via the open-file control, verify participant names, event icons and all visible paths at zoom, and record any import warnings/errors. Do not upload real patient data; these diagrams contain only conceptual workflow labels. Do not mark the editor gate passed until actual imports are confirmed.
