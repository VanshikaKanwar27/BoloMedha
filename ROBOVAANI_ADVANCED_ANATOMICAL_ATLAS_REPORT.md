# RoboVaani advanced anatomical atlas: implementation and verification

Date: 29 November 2026. Working copy: `C:\Users\vansh\Documents\Codex\robovaani-model-research`.

## Status and scope

The brain now has five selectable anatomical perspectives, three progressive label/interaction levels, local structure information, registered highlights, label visibility, zoom, and attributed PNG/SVG exports. There are **64 view-specific region annotations**, including repeated structures across perspectives; this is not a count of 64 distinct anatomical structures. Original normal-anatomy teaching, classifiers, Qwen, scientific verification, PDF/RAG, ray optics and other visual categories are retained.

This is an educational atlas prototype with engineering visual checks. It is **not medically certified, independently anatomist-approved, or a complete textbook atlas**. Some requested structures remain unsupported. New brain microphone acceptance remains open. Other organs were audited and preserved; their expansion is deferred until brain validation and appropriate additional assets are available.

## Root cause and architecture

The previous default brain was a seven-region NIH external illustration. The existing sagittal asset exposed a separate fixed list; there was no view/detail presentation policy. Its drawing and interaction vocabulary could only offer those registered locations. Adding speculative labels would not reveal hidden structures.

`anatomy_atlas.py` adds a readiness-filtered view registry, progressive part filtering, presentation-only specifications and queued navigation applied before Streamlit widget creation. The shared command context carries registered view/detail/label destinations and foreign-view suggestions. Commands never evaluate code or request Qwen geometry. Explicit lateral-and-sagittal comparisons retain both panels rather than being silently collapsed by the selector.

Stable element IDs use each part's position in the full registry, not its position in a filtered detail list. This fixes the risk of a detail change reusing an ID for another part. Label toggling keeps selection identity; view changes isolate selections. Manual and spoken/typed commands share the existing parser, eight-selection bound, geometry and downloads. A selected structure's local location, function and related structures appear below the diagram. The submitted solution remains unchanged and is labelled separately from the active diagram information.

Imported assets retain exact original bytes and SHA-256 provenance. Runtime validation checks allowed licenses, source URLs, path containment, original/derived integrity, SVG safety, finite bounded geometry and unique identifiers. External SVG resources, scripts and entity declarations are rejected. The superior raster is embedded as a bounded, verified local PNG; arbitrary embedded images are rejected. Cache identity incorporates registry, derived and original file bytes. No runtime asset downloads occur.

## Supported structures by view

Detail levels reveal **additional labels and selectable regions**, not new anatomical tissue or simulated segmentation. Internal structures are never added to external surface views. Halos mark approximate source-visible locations; they do not trace exact anatomical boundaries.

### Lateral view

- **Basic additions:** Cerebrum, Cerebellum, Brainstem.
- **Intermediate additions:** Frontal lobe, Parietal lobe, Temporal lobe, Occipital lobe.
- **Advanced additions:** Cerebral cortex, Precentral gyrus, Postcentral gyrus, Central sulcus, Lateral sulcus, Superior frontal gyrus, Middle frontal gyrus, Inferior frontal gyrus, Superior parietal lobule, Supramarginal gyrus, Angular gyrus, Superior temporal gyrus, Middle temporal gyrus, Inferior temporal gyrus.

21 registered view-specific locations. [Inspected PNG](01_educational_models/experiments/anatomical_atlas_20261129/lateral_checked.png) · [SVG](01_educational_models/experiments/anatomical_atlas_20261129/lateral_checked.svg).
### Midsagittal view

- **Basic additions:** Cerebrum, Cerebellum, Brainstem.
- **Intermediate additions:** Corpus callosum, Thalamus, Hypothalamus, Midbrain, Pons, Medulla oblongata, Spinal cord.
- **Advanced additions:** Pituitary gland, Cerebellar vermis.

12 registered view-specific locations. [Inspected PNG](01_educational_models/experiments/anatomical_atlas_20261129/sagittal_checked.png) · [SVG](01_educational_models/experiments/anatomical_atlas_20261129/sagittal_checked.svg).
### Coronal cross-section

- **Basic additions:** Cerebrum, Brainstem, Cerebellum.
- **Intermediate additions:** Corpus callosum, Thalamus, Pons, Medulla oblongata, Spinal cord.
- **Advanced additions:** Basal ganglia (lentiform region), Internal capsule, Lateral ventricle (image left), Lateral ventricle (image right), Third ventricle.

13 registered view-specific locations. [Inspected PNG](01_educational_models/experiments/anatomical_atlas_20261129/coronal_checked.png) · [SVG](01_educational_models/experiments/anatomical_atlas_20261129/coronal_checked.svg).
### Superior view

- **Basic additions:** Cerebral hemispheres, Longitudinal fissure.
- **Intermediate additions:** Frontal lobe, Parietal lobe, Occipital lobe.
- **Advanced additions:** Precentral gyrus, Central sulcus, Postcentral gyrus.

8 registered view-specific locations. [Inspected PNG](01_educational_models/experiments/anatomical_atlas_20261129/superior_checked.png) · [SVG](01_educational_models/experiments/anatomical_atlas_20261129/superior_checked.svg).
### Inferior view

- **Basic additions:** Frontal lobes, Pons, Medulla oblongata, Cerebellum.
- **Intermediate additions:** Temporal lobes, Spinal cord.
- **Advanced additions:** Olfactory bulbs, Optic chiasm, Optic nerves, Cerebellar vermis.

10 registered view-specific locations. [Inspected PNG](01_educational_models/experiments/anatomical_atlas_20261129/inferior_checked.png) · [SVG](01_educational_models/experiments/anatomical_atlas_20261129/inferior_checked.svg).

## Assets, provenance and licensing

| View | Author and original source | Selected license | Representation |
|---|---|---|---|
| Lateral view | [NEUROtiker](https://commons.wikimedia.org/wiki/File:Gehirn,_lateral_-_Hauptgyri_%2B_Hauptsulci.svg) | CC-BY-SA-3.0 | SVG anatomical paths |
| Midsagittal view | [Patrick J. Lynch, medical illustrator; C. Carl Jaffe, MD](https://commons.wikimedia.org/wiki/File:Brain_human_sagittal_section.svg) | CC-BY-2.5 | SVG anatomical paths |
| Coronal cross-section | [Patrick J. Lynch, medical illustrator; C. Carl Jaffe, MD](https://commons.wikimedia.org/wiki/File:Brain_human_coronal_section.svg) | CC-BY-2.5 | SVG anatomical paths |
| Superior view | [DanielDonnellyButte; derivative work Chiara Mazzasette](https://commons.wikimedia.org/wiki/File:Superior_View_of_the_Brain.jpg) | CC-BY-4.0 | Raster base; permanent source labels |
| Inferior view | [Patrick J. Lynch, medical illustrator; C. Carl Jaffe, MD; derivative contributors Beao and Was a bee](https://commons.wikimedia.org/wiki/File:Brain_human_normal_inferior_view_without_label.svg) | CC-BY-2.5 | SVG anatomical paths |

The four new originals were supplied by the user from Downloads and visually checked against their public source pages. The coronal, lateral and superior identities were also compared with available primary-page checksums during intake. All four local original SHA-256 values, derived hashes and source-marker metadata are in the registry and evidence inventory. The earlier temporary coronal preview is retained as historical source material, but the active coronal drawing now uses the original vector SVG.

The lateral derivative preserves NEUROtiker's anatomical paths/lobe fills, removes only the original opaque numeral/letter paths, and adds local label columns. Its derivative remains CC BY-SA 3.0. Inferior adaptation removes source blank callout boxes/leaders while retaining the original anatomy and source-drawn nerves. Coronal paths are uniformly scaled; no new anatomy is drawn. The superior JPEG is converted to PNG and embedded without inventing resolution or anatomy. Attribution, license links, source URLs and modification notices travel with exports and appear in technical details.

The superior source is only **521 × 457 pixels** and has permanent source labels. Hiding labels hides RoboVaani's additional layer, not those pixels. Its SVG remains a raster-containing SVG. Zoom cannot recover absent detail. A better licensed vector superior asset is still needed.

Original, concise local teaching facts were checked against the source's numbered landmarks and [OpenStax central nervous system reference](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-2-the-central-nervous-system) and [pituitary/hypothalamus reference](https://openstax.org/books/anatomy-and-physiology-2e/pages/17-3-the-pituitary-gland-and-hypothalamus). No textbook passages or PDFs were ingested. The unlabeled section assets have engineering-localized annotations, not author-provided segmentation. Qualified review of those mappings remains required.

## Commands and speech limitations

- `Show the sagittal view`, `Show the coronal view`, `Show the superior view`, `Show the inferior view`, `Show the lateral view`.
- `Show basic anatomy`, `Show intermediate anatomy`, `Show advanced anatomy`, `Hide labels`, `Show labels`.
- `Highlight the pituitary gland`, `Highlight the pons and pituitary gland`, `Remove the pons highlight`, `Explain the hypothalamus`, `Zoom into the pituitary gland`, `Clear all highlights`, `Reset visual`.
- On the lateral advanced view: `Highlight the central sulcus`; on inferior advanced: `Highlight the optic chiasm`; on coronal advanced: `Highlight the internal capsule`. These exact typed commands are supported. Their speech availability depends on the existing recognizer vocabulary.

Foreign-view or hidden-tier requests receive a registered view/detail suggestion, not an invented highlight. Unknown structures are rejected. The existing Vosk backend, minimum score 0.75, unknown-token rejection, 15-second/512-KiB limits and in-memory local audio processing are unchanged. No new speech model was downloaded. The actual existing Vosk model was loaded to check vocabulary; that is **not microphone transcription**. Missing words include `sulcus`, `chiasm`, `precentral`, `postcentral`, `vermis` and others listed in the inventory. Complete unsupported phrases are excluded; words are never silently substituted. Typed/manual controls remain available for these regions.

## Automated verification

| Run | Actual result |
|---|---|
| Broad offline suite (`-m "not integration"`) | 1447 passed, 0 failed, 0 errors, 0 skipped; 987.90 s |
| Fresh-process atlas and affected comparison/fallback checks | 33 passed, 0 failed, 0 errors, 0 skipped; 199.07 s |
| Two selected existing local-model integration tests | 2 passed, 0 failed, 0 errors, 0 skipped; 78.48 s |

The broad run excludes the existing 20 integration cases. It ran during staged integration; after the final label-margin, location-aid and two-panel refinements, the fresh-process 33-check run verified the affected final implementation. The separately selected tests, when completed, cover installed classifiers with the real local review service and deterministic fallback with a refused service connection. The 16-question live evaluation fixture was not rerun. Do not add the selected/focused counts to the broad count as unique tests: the runs overlap. Logs and JUnit evidence are retained in `01_educational_models/experiments/anatomical_atlas_20261129/`.

Coverage includes all five view/detail combinations; valid geometry; all selected targets in exports; clear restoring original pixels; source integrity/attribution; embedded-image rejection; unknown/foreign structures; aliases; multiple selections/removal; labels retaining selections; view/tier isolation; explicit two-panel preservation; and actual student AppTest widgets. The AppTest replaces classifiers and the Qwen client with controlled test doubles and asserts one classification and zero generation calls during its local reference answer and all subsequent interactions. It is not real model inference or real speech.

The prior intermediate run had 168 passes and four failures. Three arose from applying the imported-SVG validator to existing Matplotlib RDF metadata, and one from a cached specification in a mocked unavailable-asset test. Tests now apply the strict validator at its intended imported-asset boundary and reset that simulated cache. Runtime SVG protection was not relaxed for those failures. A subsequent visual inspection adjusted source-groove halos and balanced external label columns.

## Actual rendered and live evidence

Fifteen view/detail presentations were rendered; the five final highlighted advanced PNG/SVG pairs were inspected for readability, visible highlights and source alignment. Inspection corrected cramped sagittal labels and surface-groove locations. Automated tests do not establish clinical or independent anatomical correctness.

The actual student browser workflow on port 8520 answered **Draw the human brain and highlight the pituitary gland.** It reported Biology / Neural Control and Coordination / Easy / 98.5% subject confidence. The focused explanation correctly separates anterior/posterior pituitary functions and identifies hypothalamic production of posterior-pituitary hormones. The selected gland and associated note appeared in the midsagittal viewer; both download controls were present.

Reported stage timings: subject 1.163 s; chapter 23.753 s; difficulty 23.115 s; bounded local anatomy answer 0.699 s. The answer-generation stage used the deterministic anatomy contract; this is not a Qwen educational-accuracy result. Chapter and difficulty review latency remain material and were not tuned in this task. Rendering times for the five final views are recorded individually in `atlas_inventory.json`; these are one-machine measurements under concurrent testing, not latency guarantees.

The refreshed final-build browser also successfully applied the typed command **Show the coronal view**. It displayed Coronal cross-section with an empty selection, preserving the original pituitary solution byte-for-byte as read from the visible answer text. The server health endpoint returned HTTP 200 / ok. A temporary refused connection during development-server restart was resolved by opening a fresh demo tab; the application was not altered to bypass it. The current ready panel is Coronal / Advanced with the microphone recorder enabled.

**New real microphone results: pending.** Previous successful heart recordings remain historical Phase 7D evidence and are not reused as proof of new brain navigation or technical-term recognition. No simulated or synthesized audio is counted as a microphone success. A brief browser response timeout during development was investigated without inventing a voice result. A registry update invalidated an intermediate unsubmitted typed command as designed; the student solution was preserved.

## Other-organ audit

| Existing visual | Registered structures | Current basis and extension status |
|---|---:|---|
| Heart | 15 | Existing licensed illustration; no new multi-view asset approved |
| Digestive | 8 | Existing licensed illustration; no new multi-view asset approved |
| Respiratory | 8 | Existing licensed illustration; no new multi-view asset approved |
| Skeletal | 8 | Existing licensed illustration; no new multi-view asset approved |
| Circulatory | 4 | Simplified schematic; no new multi-view asset approved |
| Kidney | 4 | Simplified schematic; no new multi-view asset approved |
| Nephron | 6 | Existing licensed illustration; no new multi-view asset approved |
| Neuron | 6 | Simplified schematic; no new multi-view asset approved |
| Eye | 7 | Existing licensed illustration; no new multi-view asset approved |
| Ear | 7 | Existing licensed illustration; no new multi-view asset approved |
| Nervous | 7 | Existing licensed illustration; no new multi-view asset approved |
| Animal cell | 7 | Existing licensed illustration; no new multi-view asset approved |
| Plant cell | 8 | Existing licensed illustration; no new multi-view asset approved |
| Muscular system | 0 | No approved detailed local asset; explicitly unsupported |

Heart valves/flow, ear, nervous system, eye, nephron, cells and the other existing views remain available through their existing controls. No additional organ views, innervation, muscle pathways or guessed region boundaries were introduced. Kidney, circulation and neuron schematic limitations remain explicit. Future multi-view extensions require a licensed appropriate source, visible structures with documented mappings, visual inspection and qualified review.

## Preservation and exact files

The protected original OneDrive repository was not written. The existing 136-file preservation baseline has 135 unchanged files and the authorized anatomy registry extension; there are 0 unexpected protected changes. Active checkpoints, datasets, classifier implementation, production thresholds, Qwen settings, Vosk backend and its facade are unchanged. No training, additional model downloads, paid APIs, commits, pushes or release artifacts were introduced. The project still has its existing 17 visual kinds (the previous 16 plus ray optics); atlas views are anatomy presentations, not new unrelated visual kinds.

Modified/added implementation, tests and root report (relative to the working repository):

- `01_educational_models/src/visual_learning/anatomy.py`
- `01_educational_models/src/visual_learning/anatomy_assets/brain.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain_coronal.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain_inferior.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain_lateral_atlas.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain_sagittal.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain_superior.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain_coronal.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain_coronal_preview.webp`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain_inferior.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain_lateral_atlas.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain_superior.jpg`
- `01_educational_models/src/visual_learning/anatomy_assets/registry.json`
- `01_educational_models/src/visual_learning/anatomy_atlas.py`
- `01_educational_models/src/visual_learning/anatomy_rendering.py`
- `01_educational_models/src/visual_learning/anatomy_teaching.py`
- `01_educational_models/src/visual_learning/contracts.py`
- `01_educational_models/src/visual_learning/detailed_anatomy.py`
- `01_educational_models/src/visual_learning/engine.py`
- `01_educational_models/src/visual_learning/interaction_types.py`
- `01_educational_models/src/visual_learning/specs.py`
- `01_educational_models/src/visual_learning/streamlit_ui.py`
- `01_educational_models/src/visual_learning/visual_commands.py`
- `01_educational_models/src/visual_learning/visual_elements.py`
- `01_educational_models/src/visual_learning/visual_interaction_ui.py`
- `ROBOVAANI_ADVANCED_ANATOMICAL_ATLAS_REPORT.md`
- `tests/test_anatomical_atlas.py`
- `tests/test_multimodal.py`

Generated evidence files under `01_educational_models/experiments/anatomical_atlas_20261129/` contain source intake/hashes, inventory, preservation checks, test logs/JUnit/commands, live observations and five inspected PNG/SVG pairs. The originals in the anatomy asset directory are retained with license/source metadata; no protected model or dataset is copied into the evidence folder.

## Launch and verification

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_robovaani.ps1 -CheckOnly
.\start_robovaani.ps1 -Port 8520
```

If the demo is already listening, open [the existing student demo](http://127.0.0.1:8520/) instead of starting another server. The launcher uses the configured isolated Python runtime and existing local Vosk directory; it installs/downloads nothing. Keep Ollama running for the unchanged classification-review workflow.

1. Ask the pituitary question above. Confirm the gland is in the sagittal section, not pasted onto an external view.
2. Use Advanced detail, select Pituitary gland and Pons, remove Pons, then clear. Toggle added labels and zoom; compare PNG/SVG downloads.
3. Type `Show the coronal view`, then `Highlight the internal capsule`. Confirm the original pituitary solution remains above while the selected-structure panel follows the current diagram.
4. Visit Lateral and Superior for pre/postcentral gyri and central sulcus; visit Inferior for optic structures. Check the superior raster disclosure.
5. In Voice and typed visual commands, record a short genuine command such as `Highlight the hypothalamus` on sagittal Advanced. Stop within 15 seconds, choose Transcribe and apply, retain the transcript/score/status, and verify the selection/answer. Repeat real voice view switching and clearing; test silence/noise without lowering the threshold. Unsupported vocabulary must stay rejected.

## Remaining acceptance work

- Qualified review of anatomical mappings and functions, especially the stylized coronal overview and approximate halos. No exact segmentation or clinical accuracy claim is made.
- Real microphone tests for the new brain controls, including navigation, multiple selections, clearing and rejection. Previous Phase 7E five-subject microphone closure is still pending independently.
- Reliable local assets/mappings for hippocampus, amygdala, pineal gland, fourth ventricle, individual basal nuclei, and additional cerebellar subdivisions. These are not silently highlighted elsewhere.
- A higher-resolution, preferably vector superior asset; source labels presently cannot all be hidden.
- Existing small Vosk vocabulary gaps and substantial classifier review latency. No threshold/model change was made to mask them.
- Additional organs only after brain review. This report does not close those unsupported anatomical capabilities.
