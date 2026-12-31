# RoboVaani: detailed anatomy development report

19 November 2026 · Working copy: `C:\Users\vansh\Documents\Codex\robovaani-model-research`

## Outcome and scope

The student application now renders locally stored, licensed vector illustrations for the **heart, nervous system and ear**, with supported structure highlights, basic functions, related structures, source credits, zoom controls and PNG/SVG exports. The heart was implemented and visually inspected first. The existing nine other anatomy schematics remain available with an explicit **SIMPLIFIED DIAGRAM** label. A detailed muscular-system diagram remains unsupported.

This is a partial completion of the requested anatomical coverage, not a claim that every listed system now has a detailed illustration or that medical educators have approved the output. Further Wikimedia downloads returned HTTP 429, including a bounded retry after a cooldown. Requests stopped rather than bypassing that restriction. No anatomical detail was invented to fill the gaps.

The original OneDrive repository was not an editing target. Classifier checkpoints, datasets, thresholds, Qwen/Ollama configuration, PDF workflow, optional RAG, chemistry, physics, mathematics and computer-science solvers were preserved. No training, QLoRA, deployment, commit or push was performed.

## 1. Root cause

`visual_learning/anatomy.py` stored eleven teaching layouts as fixed coordinates. `anatomy_rendering.py` drew Matplotlib ellipses, polygons and lines with numbered legends. There were no detailed anatomical assets or mappings for valves, great vessels or peripheral nerve anatomy. Thus, the original four heart chambers necessarily appeared as four ellipses inside a polygon: this was the available template, not a Qwen rendering or classification failure.

The original specifications remain the fallback. A new integrity-checked SVG layer supplies additional labels and regions without replacing the rest of the visual engine.

## 2. Detailed features implemented

- A local asset registry records source/author, license, source URL, download URL where available, reference URL, modification notice, original and sanitized hashes, scope, stable structure IDs, functions, related structures and approximate highlight regions.
- Original downloaded bytes are retained separately. Renderable copies remove editor metadata and retain English labels. Runtime never downloads anatomy resources.
- SVG validation rejects scripts, event handlers, foreign objects, external images/references, external CSS resources, entities and document declarations. License/provenance, hashes, structure identifiers, dimensions and highlight bounds are checked before use.
- Source labels, anatomical outlines, branching nerves and blood-path colours are retained. Highlights are translucent amber **region halos**, explicitly not tissue segmentation.
- A highlighted part no longer accidentally requests another organ panel: “nervous system, highlight brain” selects the brain within the nervous-system illustration.
- Anatomy facts used by bounded local explanations come from the same active label/function specification as the visual. Broader questions still use the existing model workflow. A visual does not certify classification or the entire answer.
- Asset-byte changes participate in visual selection/render cache keys; the visual and answer revisions were bumped. Missing/corrupt assets fall back only to available original schematics. Unsupported detailed highlights are declined. The nervous system has no invented fallback nerve network.
- An XML namespace interaction found during broad regression testing was corrected inside the new anatomy serializer. Anatomy no longer changes global XML namespace state, which had temporarily caused duplicate `xmlns` attributes in chemistry exports.

## 3. Sources, permissions and attribution

Licenses and creators were checked on Wikimedia file pages and the official image-metadata API on 19 November 2026. These licenses permit reuse and adaptation with attribution; the two ShareAlike illustrations retain their corresponding license on modified diagram exports. They have no noncommercial-only restriction. This does not grant rights to unrelated textbook material.

| Asset | Creator credit retained | License | Source |
|---|---|---|---|
| Heart diagram-en | ZooFari | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | [File page](https://commons.wikimedia.org/wiki/File:Heart_diagram-en.svg) |
| Nervous system diagram-en | Medium69; Jmarchn | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [File page](https://commons.wikimedia.org/wiki/File:Nervous_system_diagram-en.svg) |
| Anatomy of the Human Ear | Lars Chittka; Axel Brockmann | [CC BY 2.5](https://creativecommons.org/licenses/by/2.5/) | [File page](https://commons.wikimedia.org/wiki/File:Anatomy_of_the_Human_Ear.svg) |

Visible credits and license/source URLs accompany both downloadable formats; SVG metadata also preserves provenance and changes. The registry and `source_metadata.json` retain evidence. Anatomical functions/relationships were cross-checked against [OpenStax heart anatomy](https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy), [central nervous system](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-2-the-central-nervous-system), [peripheral nervous system](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-4-the-peripheral-nervous-system) and [sensory perception](https://openstax.org/books/anatomy-and-physiology-2e/pages/14-1-sensory-perception). No textbook PDFs were ingested or redistributed.

Other evaluated candidates included LadyofHats digestive, respiratory, skeletal, circulatory and neuron illustrations, Patrick J. Lynch’s sagittal brain illustration, and nephron material. Metadata checks are not equivalent to approval of a downloaded/rendered asset. Those illustrations are not bundled or activated because acquisition/render/region review was incomplete. Missing filenames/provenance were not treated as permission.

## 4. Supported coverage

| System | Current diagram | Interactive structure coverage |
|---|---|---|
| Heart | Detailed anterior cutaway | Four chambers; tricuspid, mitral, pulmonary and aortic valves; aorta; superior/inferior vena cava; pulmonary artery and veins; interventricular septum; chordae tendineae |
| Nervous system | Detailed body illustration with source nerve branches | Brain, cerebrum, cerebellum, brainstem, spinal cord, brachial plexus, sciatic nerve |
| Ear | Detailed section | Pinna, ear canal, tympanic membrane, ossicles, cochlea, semicircular canals, auditory tube |
| Brain | Original explicitly simplified cutaway | Existing four major-region labels |
| Digestive, respiratory, skeletal, circulatory systems | Original explicitly simplified layouts | Existing fixed labels/functions |
| Kidney, nephron | Original explicitly simplified diagrams; may be combined | Existing kidney/nephron labels; no detailed renal microanatomy claim |
| Eye, neuron | Original explicitly simplified diagrams | Existing fixed labels/functions |
| Muscular system | Unsupported | No local detailed asset or invented muscle/nerve pathways |

The heart source distinguishes the ventricular septum but does **not** clearly depict an interatrial septum suitable for a supported highlight. That requested structure is explicitly declined. Blood-flow direction is supplied in an arrow-separated guide beneath the illustration, including pulmonary arteries/veins and all four valves; no speculative arrows are drawn through tissue. Blue denotes relatively lower oxygen content, including pulmonary arteries; blood itself is not blue.

The nervous-system illustration retains its central/peripheral relationships and source branches. The spinal-cord region ends at the source’s upper-lumbar cord termination; the lower roots are not labelled as spinal cord. No new organ innervation is inferred. The ear source’s vestibular/cochlear nerves remain visible, while unsupported nerve highlights are not offered.

## 5. Interaction and Streamlit integration

The existing **Visual Explanation** section displays PNG first, followed by structure selection (up to eight), function and related-structure notes, provenance and assumptions. The expandable SVG view has 100–250% zoom and scrolling. The selected structure changes the diagram and downloads without another model call. Download controls retain PNG/SVG MIME types. A rendering failure preserves the original answer and displays an unavailable notice.

Supported prompts:

1. `Draw the human heart and highlight the mitral valve.`
2. `Show the human nervous system and highlight the spinal cord.`
3. `Show the human ear and highlight the cochlea.`
4. `Draw the human kidney and nephron.` — explicitly simplified fallback.
5. `Draw the human heart and highlight the interatrial septum.` — unavailable region; no guessed highlight.

“Highlight the nephron” inside a detailed kidney is not yet supported. Use the separate labelled nephron schematic; this is a remaining gap in the requested kidney example.

## 6. Actual visual inspection and evidence

The source and exported heart diagrams were opened and inspected before extending to the nervous system and ear. Subsequent inspection covered the four valve regions, blood-path colours, flow guide, spinal-cord extent, peripheral nerve diagram, ear/cochlea highlight, source labels, white background, legibility and attribution. A sciatic-nerve halo position was corrected against the source leader endpoint. Region halos intentionally include some adjacent anatomy and are not precise anatomical masks.

Before:

![Original four-chamber schematic](C:/Users/vansh/Documents/Codex/robovaani-model-research/reports/detailed_anatomy_evidence/heart_before.png)

After:

![Detailed heart with mitral-valve region](C:/Users/vansh/Documents/Codex/robovaani-model-research/reports/detailed_anatomy_evidence/heart_after.png)

![Detailed nervous system with spinal-cord region](C:/Users/vansh/Documents/Codex/robovaani-model-research/reports/detailed_anatomy_evidence/nervous_after.png)

![Detailed ear with cochlea region](C:/Users/vansh/Documents/Codex/robovaani-model-research/reports/detailed_anatomy_evidence/ear_after.png)

Additional valve/nerve-region and fallback PNGs, actual SVG exports and measurements are in `reports/detailed_anatomy_evidence/`. This inspection supports a substantial visual-detail improvement; it is not independent medical/educator certification or an unrestricted “textbook-quality” claim.

## 7. Tests and results

The final offline run passed **1,003 tests**, with **76 deselected**, in **76.22 seconds**. A separate cached pinned-tokenizer check passed **1 test** in **95.11 seconds**. Three detailed-anatomy Streamlit application interaction tests passed in **11.81 seconds**; the existing multimodal student-app test separately passed in **10.05 seconds**. These are **1,008 distinct passing tests**, not a claim that every collected test was run. The 71 other deselected integration/UI checks were not rerun. Final applied-copy evidence is recorded separately below.

Coverage includes asset hashes/licenses, labels and stable IDs, highlight mapping, heart flow order, PNG/SVG parsing, rejection of active/external SVG content, asset-change cache invalidation, unsupported structures, fallback behavior, combined-diagram identifiers, chemistry namespace isolation and malformed specification types. Existing answer, classification, annotation, PDF and five-subject visual regressions are included in the offline suite. The new anatomy file contains 25 offline tests and three AppTest cases.

After applying the 19 implementation files, the four student-app cases were repeated in the actual Documents working copy: **4 passed, 55 deselected in 14.68 seconds**. These repeats do not add to the 1,008 distinct total. The copied source/assets match the tested hashes.

Actual Streamlit AppTest exercises the student application with simulated classification and real bounded local anatomy answers, checks all three detailed diagrams, changes the highlighted structure and zoom, and confirms both download controls and SVG content. It does not measure real classifier accuracy, invoke Qwen for these bounded requests, or constitute a browser screenshot/download-click test.

Early restricted app attempts timed out. An initial elevated attempt also lacked the staging copy’s loopback server configuration, so access stopped before the uploader. Copying the existing nonsecret `.streamlit/config.toml` into staging resolved this test setup issue; production access checks were not changed. The older multimodal app check subsequently passed. An incorrect test assertion for a component type was corrected to check the actual iframe representation.

## 8. Runtime and preservation

`resvg-py==0.5.0` is the only new dependency. It was installed in the existing isolated development runtime, not the original OneDrive environment. Core requirements and the requirements lock list pin it. If it is absent, the existing schematics remain available and the new nervous-system drawing reports unavailable.

The three source/renderable pairs plus registry occupy approximately 1.62 MiB. Individual PNG/SVG sizes and measured build/render times are in `render_evidence.json`; these single-pass measurements ran alongside tests and are not a controlled speed benchmark. Rendering is cached with source fingerprints and remains within the existing rendering lock. No model-loading or generation configuration changed.

Post-application SHA-256 comparison confirmed **89 working-copy model/data files unchanged** and **251 original OneDrive model/data/source files unchanged**. The original virtual environment was used read-only for existing dependencies with bytecode writing disabled. The preserved-file manifest is retained with the evidence.

## 9. Files changed

Source files under `01_educational_models/src/`:

- `visual_learning/anatomy.py`
- `visual_learning/anatomy_rendering.py`
- `visual_learning/detailed_anatomy.py` (new)
- `visual_learning/context.py`
- `visual_learning/contracts.py`
- `visual_learning/engine.py`
- `visual_learning/streamlit_ui.py`
- `workflow.py` (answer revision only)

Other implementation files:

- `visual_learning/anatomy_assets/registry.json` under the source directory, three sanitized SVGs and three preserved originals.
- `tests/test_detailed_anatomy.py` (new).
- `tests/test_multimodal.py` (active detailed-label assertion plus preservation of original fallback labels).
- `requirements.txt` and `requirements.lock.txt`.

This report and supporting evidence are additional review artifacts. `source_changes.json` lists exact relative paths, before hashes and final hashes. No protected training/model/data path is in the write manifest.

## 10. Manual Streamlit verification

From Windows PowerShell, use the existing isolated runtime that now includes the renderer:

```powershell
$repo = 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
$python = 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe'
Set-Location -LiteralPath $repo
& $python -B -m streamlit run "$repo\01_educational_models\src\unified_classifier_app.py" --server.address 127.0.0.1
```

Submit the five prompts above. Check the initial requested highlight; select a second supported structure; change zoom; inspect source credits; download and open both formats. Compare anatomy regions against the named references. Confirm unsupported regions show a clear notice and the kidney remains explicitly simplified. Restart the server after dependency/source updates so imported modules refresh.

## Remaining limitations and next work

1. Obtain the remaining licensed illustrations after the download restriction is resolved, then inspect them and map only visually/reference-supported regions. Do not label unreviewed downloads as activated assets.
2. Obtain a suitable atrial-septum view and detailed kidney/nephron/muscular assets before claiming those requirements complete.
3. Have a Biology educator review the diagrams, halo positions, functions and terminology. This implementation does not manufacture approval.
4. Perform human browser inspection of zoom/panning and actual downloaded-file opening. Static export inspection and AppTest interactions cover different aspects.
5. Highlights use exact curated structure names and region halos. Free-form synonyms, 3D, histology, pathology, full organ innervation and patient-specific anatomy remain unsupported.

The project remains open for independent review and mentor-directed development.
