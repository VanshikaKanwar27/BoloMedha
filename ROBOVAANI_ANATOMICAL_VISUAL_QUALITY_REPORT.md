# RoboVaani anatomical visual quality correction

Date: 30 November 2026. Working repository: `C:\Users\vansh\Documents\Codex\robovaani-model-research`.

## Status: lateral visual awaiting user approval

The shaded NIH lateral illustration is restored and its labels/layout are redesigned. This is the first review gate requested by the user. The remaining four perspectives have **not** been upgraded or newly approved. Passing software tests does not establish anatomical quality. No textbook-quality, clinical or independent anatomical approval is claimed.

## Confirmed causes of regression

1. `anatomy_atlas.views()` unconditionally preferred `brain_lateral_atlas` when it existed. This prioritized a newer, flat NEUROtiker teaching schematic over the shaded NIAID medical illustration, without a visual quality criterion.
2. The generic renderer added 180 drawing units to old brain margins and used 8-unit anatomical labels. Uniformly spreading labels over the canvas produced long leaders and left the brain small within the centred Streamlit page.
3. Prior detail levels mostly filtered label/selection counts. Those controls did not create additional anatomical detail. Calling the small extra cortex target an advanced atlas was misleading.

## Corrected lateral presentation

- Default source: Ryan Kissinger, NIAID Visual & Medical Arts, [NIH BIOART-000060](https://bioart.niaid.nih.gov/bioart/60). The primary page identifies it as a public-domain vector illustration. Original anatomical paths, proportions, source shading and tissue colours are retained; no new anatomy or synthetic texture is created.
- New `brain_lateral_rendering.py` has a compact 1000 × 820 vector plate, 19-unit anatomical labels, consistent typography, nearby anchors, a source/credit footer, 1800-pixel PNG export and scalable SVG. Source geometry is uniformly scaled. Drawing width occupies about 68% of the plate instead of being surrounded by oversized generic margins.
- The eight supported regional labels are Cerebrum, Frontal lobe, Parietal lobe, Temporal lobe, Occipital lobe, Cerebellum, Brainstem and representative Cerebral cortex. These remain approximate location annotations, not segmented lobe or cortical boundaries.
- Selected regions use temporary contrasting outlines and 10% translucent fill, retaining the original shaded tissue. Clearing restores the exact unselected PNG bytes in regression checks.
- Basic provides the three major divisions and an orientation/relationships study panel. Intermediate adds the cerebral regions and regional relationships. **Advanced individually mapped sulci/gyri are unavailable on this source**; the UI and command policy disclose this rather than pretending that more labels supply advanced anatomy.
- A cortical landmark without a reliable mapping does not silently force a lower-quality surface image. The old schematic remains available only when explicitly requested as `Draw the brain lateral landmark schematic and highlight the central sulcus.` It is labelled as a simplified reference, outside the shaded atlas policy.
- The shared voice backend and confidence thresholds are unchanged. Frontal-lobe/cerebellum highlighting and clearing remain registered. Corpus-callosum/internal-capsule commands remain scoped to their existing appropriate section views. `Show advanced anatomy` is rejected on the restored lateral source and remains available on existing section contexts where registered. No new microphone success is claimed.

## Before and after

Rejected automatic default (actual previous renderer output):

![Flat schematic before](01_educational_models/experiments/anatomical_quality_20261130/brain_lateral_atlas_before.png)

Restored lateral plate (actual renderer export):

![Restored shaded plate](01_educational_models/experiments/anatomical_quality_20261130/lateral_intermediate.png)

Actual student Streamlit screenshot, not a mockup:

![Actual restored lateral view](01_educational_models/experiments/anatomical_quality_20261130/streamlit_review.jpg)

## Actual application inspection

The real student app was launched on loopback port 8522 using the existing runtime, active classifiers, local Qwen workflow and configured Vosk model directory. Question: **Draw the human brain and highlight the frontal lobe.** The visible classification was Biology / Neural Control and Coordination / Easy with 97.1% subject confidence; this is one observation, not an accuracy estimate.

The real app displayed the restored shaded illustration. Typed `Highlight the cerebellum` added a second visible outline alongside the frontal lobe; Clear highlights removed both. The visible answer text compared identically before and after these interactions. Existing AppTest also asserts exactly one classification and zero client generation calls during the local anatomy workflow and its interactions. The browser was not instrumented to count Ollama requests, so that call-count assertion is automated-test evidence, not a claimed live network measurement.

Actual browser captures:

| State | Screenshot |
|---|---|
| Intermediate, selected frontal lobe | [Single selection](01_educational_models/experiments/anatomical_quality_20261130/streamlit_single.jpg) |
| Frontal lobe and cerebellum | [Multiple selections](01_educational_models/experiments/anatomical_quality_20261130/streamlit_multiple.jpg) |
| Cleared selection | [Cleared](01_educational_models/experiments/anatomical_quality_20261130/streamlit_cleared.jpg) |
| Basic major divisions | [Basic](01_educational_models/experiments/anatomical_quality_20261130/streamlit_basic.jpg) |
| Actual SVG enlarged to 200%; HTML width confirmed 200% | [Zoom](01_educational_models/experiments/anatomical_quality_20261130/streamlit_zoom.jpg) |
| Intermediate, unselected approval view | [Review screenshot](01_educational_models/experiments/anatomical_quality_20261130/streamlit_review.jpg) |

The initial accessibility-only slider value change did not commit a Streamlit event. A normal keyboard slider action did commit it; the resulting SVG container width was read as 200% and the enlarged view was inspected. No zoom bug was inferred merely from the uncommitted automation value. Both download controls were visible; actual renderer PNG/SVG pairs were generated and inspected. Browser file-download transfer was not separately measured.

An earlier browser-control call stalled and expired before it captured the app. Reconnecting succeeded. No loading page or independent renderer preview is counted as a Streamlit screenshot. New real microphone tests were intentionally deferred while the visual-quality review is open.

## Asset audit and source decisions

| Asset | Source | License | Decision |
|---|---|---|---|
| brain | [Human brain: lateral view](https://bioart.niaid.nih.gov/bioart/60) | public-domain | Restored shaded default; regional mapping only |
| brain_lateral_atlas | [Brain lateral surface: lobes, sulci and gyri](https://commons.wikimedia.org/wiki/File:Gehirn,_lateral_-_Hauptgyri_%2B_Hauptsulci.svg) | CC-BY-SA-3.0 | Retained explicit schematic reference; not default |
| brain_sagittal | [Human brain: midsagittal section](https://commons.wikimedia.org/wiki/File:Brain_human_sagittal_section.svg) | CC-BY-2.5 | Audited only; quality correction deferred until lateral approval |
| brain_coronal | [Human brain: coronal reference section](https://commons.wikimedia.org/wiki/File:Brain_human_coronal_section.svg) | CC-BY-2.5 | Audited only; quality correction deferred until lateral approval |
| brain_superior | [Human brain: superior view](https://commons.wikimedia.org/wiki/File:Superior_View_of_the_Brain.jpg) | CC-BY-4.0 | Audited only; quality correction deferred until lateral approval |
| brain_inferior | [Human brain: inferior view](https://commons.wikimedia.org/wiki/File:Brain_human_normal_inferior_view_without_label.svg) | CC-BY-2.5 | Audited only; quality correction deferred until lateral approval |

The four non-lateral asset entries, original files and derived drawing files are unchanged from the start of this correction. Their existing controls remain, with an explicit quality-review-pending caption. Midsagittal and coronal drawings are stylized references; the superior image is a low-resolution labelled raster; inferior has more source-drawn detail but has not passed this new visual standard. They are not presented as newly corrected professional atlas views.

Additional sources investigated, not imported:

- [Servier brain illustration](https://smart.servier.com/smart_image/brain-overview/): the individual page states CC BY 4.0. No new asset was selected or downloaded; its exact detailed representation has not been approved as superior to the restored NIH source.
- [OpenStax CNS chapter](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-2-the-central-nervous-system): an educational reference for anatomy; no PDF ingestion or unverified figure reuse occurred.
- [Wikimedia Gray-derived lateral diagram](https://commons.wikimedia.org/wiki/File:Brain_diagram_without_text.svg): primary page identifies its historical source, derivative contributors and public-domain status. It is a landmark-reference candidate, not evidence of higher visual quality and was not imported.

No external downloads were needed for this first restoration. Future acquisition, if blocked, must identify an exact original-file link, filename, attribution and verified permission before requesting manual download. No asset was silently replaced with a poorer candidate to satisfy a view count.

## Quality standard and approval gate

The criterion is visible anatomical detail/proportion and usable teaching at actual application size: faithful source anatomy, shading/folds, correct perspective, readable labels, restrained leaders, preserved detail under highlights, clear limits and source provenance. New views require asset-specific license checks and verified visible anatomy. Quantity of labels, high pixel dimensions and software passes do not substitute for that review.

The first corrected lateral view is awaiting the user's visual approval. Its source is shaded educational artwork, not a photoreal scan or a fully segmented advanced cortical atlas. Individual sulci/gyri need an appropriate detailed source and reliable structure mappings. Elliptical location aids are explicitly approximate. Qualified anatomical review remains necessary. The other four view upgrades and their new screenshots are deliberately deferred by the user's first-view approval requirement.

## Automated regression evidence

Initial affected-suite run: **245 passed, 2 failed, 247 checks total**, 719.44 s. One failure was an outdated test branch expecting the old `licensed_detailed_illustration` quality name and consequently demanding an exposed diencephalon from the lateral schematic catalog. The branch now recognizes the shaded external source and continues asserting that no deep diencephalon is shown.

The other failure was an AppTest timeout at the zoom interaction with the existing 60-second limit. The timeout was not increased. A fresh targeted run passed **7/7** checks in **71.76 s**, including both prior failures and all five new quality checks. The timeout was not reproduced; its precise transient cause is unestablished. These runs overlap and must not be summed as unique passing tests. No unresolved test assertion remains in the affected set after the rerun. The earlier 1,447-test run belongs to the prior atlas version and is not claimed as a new full-suite result for this correction.

Coverage includes faithful source paths, shaded default selection, bounded/readable layout, temporary multiple highlights and exact clear restoration, correct geometry/export bounds, explicit missing-source behavior, unsupported advanced selection, appropriate view/alias handling, existing heart/anatomy/voice behavior, PDF workflow and ray optics. No educational accuracy percentage is inferred from software passes.

## Files changed and preservation

- `01_educational_models/src/visual_learning/anatomy.py`
- `01_educational_models/src/visual_learning/anatomy_assets/registry.json`
- `01_educational_models/src/visual_learning/anatomy_atlas.py`
- `01_educational_models/src/visual_learning/brain_lateral_rendering.py`
- `01_educational_models/src/visual_learning/detailed_anatomy.py`
- `01_educational_models/src/visual_learning/engine.py`
- `01_educational_models/src/visual_learning/streamlit_ui.py`
- `tests/test_anatomical_atlas.py`
- `tests/test_anatomical_quality.py`
- `tests/test_anatomy_ray_optics.py`
- `tests/test_multimodal.py`

Also added this requested root report and evidence under `01_educational_models/experiments/anatomical_quality_20261130/`. Core classifier, answer workflow, speech backend/facade and model/data assets were not edited. No writes targeted the protected OneDrive repository, no model training/downloads, commits, pushes, ZIPs or deployment occurred. Original asset files are retained. The unchanged core-source and four-view asset comparisons are recorded in `preservation.json`.

## Launch and review

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_robovaani.ps1 -Port 8522
```

If the demo is already running, open http://127.0.0.1:8522/ instead. Inspect the lateral illustration at normal size and using the existing fullscreen/zoom controls. Compare single/multiple/cleared outlines and attributed downloads. **Approve or request further changes to this first view before upgrading the remaining four.**
