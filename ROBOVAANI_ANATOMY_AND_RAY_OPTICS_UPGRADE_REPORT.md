# RoboVaani anatomy and ray-optics upgrade

Implementation started 28 November 2026; final review 29 November 2026. Working repository: `C:\Users\vansh\Documents\Codex\robovaani-model-research`.

## Assessment and scope

The reported convex-lens failure is corrected by a deterministic ideal-optics solver, local renderer and bounded answer contract. Detailed lateral and midsagittal brain illustrations replace the normal brain schematic when their integrity checks pass. Seven further anatomy/cell illustrations are implemented. Existing classifiers, Qwen2.5, Vosk, RAG, PDF workflow, original 16 visual categories and launcher remain in place; ray optics adds category 17.

This is development work for independent review, not a release, medical validation, educator approval or a classifier-accuracy improvement. No training, model installation, publishing, commits or pushes occurred. The protected OneDrive repository was never an edit target.

## 1. Existing limitations and reproduced causes

The preserved pre-change source reproduces the exact prompt: “Draw a ray diagram of image formation through a convex lens with the object beyond 2F.” Its result is `unsupported`, with no validated template. The original engine had no lens/mirror kind, parser, renderer or registered ray geometry. Classification was therefore not the cause of the missing visual. This reproduction does not re-evaluate historical classification metrics.

The original brain rendered four schematic regions: cerebrum, diencephalon, brainstem and cerebellum. Its generic primitive renderer could not provide detailed cortical anatomy or a valid exposed deep-structure view. The new implementation uses licensed drawings and view-specific registered locations, not generated anatomy.

Existing categories audited: function graphs; resistor circuits; Ohm plots; motion plots; reaction energy; stoichiometry; balanced chemical equations; periodic trends; Punnett squares; information flow; anatomy; sorting; binary search; flowcharts; molecules; organic reactions. General force, wave, magnetic-field, arbitrary geometry, arbitrary reaction and ungrounded raster/PDF-object interaction templates remain unsupported. No new claims are made for those categories.

## 2. Anatomy implementation and scientific scope

Default brain requests select the external lateral view. Initial requests for visible internal targets such as thalamus select the midsagittal view unless the user explicitly requests lateral only. Explicit lateral-plus-sagittal requests offer two active visual panels. A lateral-only thalamus request is rejected; voice commands never invent or switch to a hidden structure.

Lateral targets: cerebrum, frontal/parietal/temporal/occipital lobes, cerebellum and exposed inferior brainstem. Midsagittal targets: cerebrum, corpus callosum, thalamic region, hypothalamus, midbrain, pons, medulla oblongata, spinal cord, cerebellum and brainstem. These cover 14 distinct named structures across the two views. The central small feature in the sagittal source is the interthalamic adhesion; the teaching notes explicitly distinguish it from the whole thalamus.

Further implemented views: digestive system, respiratory system, eye section, anterior skeleton, nephron/collecting system, illustrative animal cell and photosynthetic plant cell. Highlight targets are limited to inspected, visible source locations. Skeleton paired-bone targets identify a stated representative side/region. The animal-cell illustration includes a flagellum, which is not typical of most human somatic cells; the plant-cell illustration is photosynthetic, and not every plant cell contains chloroplasts.

Region halos are approximate locations, not tissue segmentation or precise anatomical boundaries. This qualification remains in technical metadata/captions. Functions, locations and related structures stay in the educational explanation. The final review removed new renderer terminology from teaching notes after existing regressions caught it.

## 3. Asset permissions and integrity

| View | Registered structures | Author | License | Provenance |
|---|---:|---|---|---|
| brain | 7 | Ryan Kissinger, NIAID Visual & Medical Arts | [public-domain](https://creativecommons.org/publicdomain/mark/1.0/) | [Source](https://bioart.niaid.nih.gov/bioart/60) |
| brain_sagittal | 10 | Patrick J. Lynch, medical illustrator; C. Carl Jaffe, MD | [CC-BY-2.5](https://creativecommons.org/licenses/by/2.5/) | [Source](https://commons.wikimedia.org/wiki/File:Brain_human_sagittal_section.svg) |
| digestive | 8 | Mariana Ruiz Villarreal (LadyofHats) | [public-domain](https://creativecommons.org/publicdomain/mark/1.0/) | [Source](https://commons.wikimedia.org/wiki/File:Digestive_system_diagram_en.svg) |
| respiratory | 8 | Mariana Ruiz Villarreal (LadyofHats), Jmarchn | [public-domain](https://creativecommons.org/publicdomain/mark/1.0/) | [Source](https://commons.wikimedia.org/wiki/File:Respiratory_system_complete_en.svg) |
| eye | 7 | Rhcastilhos and Jmarchn | [CC-BY-SA-3.0](https://creativecommons.org/licenses/by-sa/3.0/) | [Source](https://commons.wikimedia.org/wiki/File:Schematic_diagram_of_the_human_eye_en.svg) |
| skeletal | 8 | Mariana Ruiz Villarreal (LadyofHats) | [public-domain](https://creativecommons.org/publicdomain/mark/1.0/) | [Source](https://commons.wikimedia.org/wiki/File:Human_skeleton_front_en.svg) |
| nephron | 6 | Burton Radons | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [Source](https://commons.wikimedia.org/wiki/File:Nephron_illustration.svg) |
| animal_cell | 7 | Mariana Ruiz Villarreal (LadyofHats) | [public-domain](https://creativecommons.org/publicdomain/mark/1.0/) | [Source](https://commons.wikimedia.org/wiki/File:Animal_cell_structure_en.svg) |
| plant_cell | 8 | Mariana Ruiz Villarreal (LadyofHats) | [public-domain](https://creativecommons.org/publicdomain/mark/1.0/) | [Source](https://commons.wikimedia.org/wiki/File:Plant_cell_structure-en.svg) |

The NIH lateral-brain item explicitly identifies its public-domain status. Commons item-specific author/license statements were checked before ingestion. Original source SVGs, SHA-256 hashes, derived drawing hashes, source links, changes and attribution are retained locally in `visual_learning/anatomy_assets/registry.json` and `originals/`. Derived eye artwork remains CC BY-SA 3.0. Credits travel with PNG and SVG exports. Cell and organ functions are original concise teaching notes; no NCERT textbook PDF or passage was ingested.

Approved derivatives remove editor metadata, retain the anatomical drawing, select English/default SVG language branches, and add location halos/credits. Eye margins were expanded to avoid clipped source labels; the footer is painted separately so source shapes cannot obscure credits. The numbered nephron source gains an authored structure-name legend. SVG validation continues to reject scripts, external resources, embedded images and event handlers; only required standard pattern/lighting primitives were added to the safe tag set. There are no runtime asset downloads.

Kidney limitation: the inspected [NIH kidney illustration](https://bioart.niaid.nih.gov/bioart/229) shows the exterior and was unsuitable for replacing the existing section. A [CC BY-SA kidney-section source](https://commons.wikimedia.org/wiki/File:KidneyStructures_PioM.svg) was identified, but its direct download returned HTTP 403 and browser acquisition stalled. It was not bundled or represented as implemented. Kidney, circulation and neuron retain explicitly labelled simplified diagrams. Existing detailed heart, nervous-system and ear drawings, originals and registry entries are unchanged.

## 4. Deterministic optical mathematics

One common real-is-positive optical convention is used: real object distance `d_o > 0`; `f > 0` for convex lenses/concave mirrors; `f < 0` for concave lenses/convex mirrors; `d_i > 0` real and `d_i < 0` virtual. `1/f = 1/d_o + 1/d_i`; `m = -d_i/d_o = h_i/h_o`. Spatial diagram coordinates are separately stated: object `x=-d_o`; lens image `x=d_i`; mirror image `x=-d_i`. This is not presented as an NCERT Cartesian-sign convention.

Calculations determine signed distances, height, nature, orientation and relative size before drawing. Each finite outgoing ray is checked against the calculated image intersection. Real rays are solid; virtual backward extensions are dashed and have no physical propagation arrows. A thin-lens centre ray is undeviated; a mirror pole ray reflects at equal angles and is not an undeviated ray through the mirror. Focal-associated rules are specific to lenses versus mirrors.

At `d_o=f` for a converging element, the reciprocal image distance is zero: outgoing rays are parallel and no finite image arrow, magnification or fabricated intersection is provided. The inversion/enlargement description is qualified as the real-image limit approached from outside F. Infinity-object examples use an on-axis point-object/parallel-bundle limit; they do not predict an extended distant scene.

Reference facts were checked against [OpenStax thin lenses](https://openstax.org/books/university-physics-volume-3/pages/2-4-thin-lenses) and [spherical mirrors](https://openstax.org/books/college-physics-2e/pages/25-7-image-formation-by-mirrors). The ray coordinates and artwork are independently implemented; no textbook diagram or PDF was copied.

## 5. Supported cases and illustrative inputs

All four families support a real object at infinity, beyond 2|F|, at 2|F|, between |F| and 2|F|, at |F| and inside |F|, plus bounded numerical distances with cm/mm/m conversion. For diverging elements, “at |F|” describes the real object's distance magnitude; it does not mean placing a real object behind a convex mirror. Concave lenses and convex mirrors produce virtual diminished images for finite real objects. Concave mirrors produce a virtual enlarged image when the object is inside their real focus.

Convex-lens results:

| Object | Image | Nature/orientation/size |
|---|---|---|
| Infinity | Real focus | Highly diminished point-image limit |
| Beyond 2F | Between F and 2F, opposite side | Real, inverted, diminished |
| At 2F | Opposite 2F | Real, inverted, same size |
| Between F and 2F | Beyond opposite 2F | Real, inverted, enlarged |
| At F | Infinity | Parallel outgoing rays; finite image/magnification absent |
| Between F and lens | Object side, beyond object | Virtual, upright, enlarged |

Missing numeric distances are illustrated only when the requested position category constrains the example. Default scale `|f|=10 cm` and category-consistent distances/heights are explicitly marked illustrative in the spec, worked steps, final answer and plot caption. Numerical object distance without focal length, conflicting categories, invalid signs, unsupported systems and missing object position are rejected. A new preflight prevents incomplete supported instance requests from reaching Qwen as complete problems; broad concepts retain Qwen routing.

## 6. Answer correction and bounded verification

The reported beyond-2F case now states “between F and 2F, opposite side; real, inverted, diminished.” The labelled illustrative example uses `f=10 cm`, `d_o=30 cm`, `d_i=15 cm`, `m=-0.5`, `h_o=1.5 cm`, `h_i=-0.75 cm`. The third principal ray passes through the optical centre without deviation under the ideal thin-lens approximation.

Validated facts and principal-ray rules enter the existing generation context. Explicit closed diagram tasks use the local answer contract in the student app. Forced-Qwen diagnostics retain at most one bounded deterministic correction. Both output slots and worked optics steps must agree with the closed contract, so correct final numbers cannot conceal contradictory ray rules. Unverified broader explanations retain the existing limited-verification disclosures. Strict canonical comparison can replace a scientifically acceptable paraphrase; this favors a bounded, inspectable teaching answer over open-ended variation.

The answer-result revision was bumped to invalidate old answers while preserving classification. Visual revision and anatomy-byte hashes refresh visuals/interaction contexts. No production classification policy or threshold changed.

## 7. Voice, highlighting and exports

The existing shared `VisualInteractionContext`, command parser, Vosk adapter and Streamlit controls are reused. New ray targets expose actual registered artists: optical element, object/image when finite, principal axis, optical centre or mirror pole, foci, double-focus/curvature markers, individual incident/outgoing rays and virtual extensions when present. There is no guessed geometry or generated command execution.

Commands include `Highlight the lens`, `Highlight the image`, `Highlight the right focal point`, `Highlight the central ray`, `Highlight the principal axis`, multiple selections, removal, clearing, explanation and measured-region zoom. Generic “focus” is rejected when two lens foci are available. At F there is no finite image target; at object infinity there is no finite object arrow target. All incoming infinity-bundle rays are parallel, so an unqualified parallel-ray command is ambiguous there.

Anatomy examples: `Highlight the cerebellum`, `Highlight the frontal lobe`, `Highlight the thalamus` in the sagittal view, `Remove the cerebellum highlight`, `Clear all highlights`. Voice/typed commands act only on the selected panel, retain question/answer/classification, and update full PNG/SVG exports. Existing strong halos, outlines and contrasting ray strokes are reused. Clearing restores original pixels in automated comparisons.

No speech code, confidence threshold or model weights changed. Registry-derived speech tests are simulated/synthetic, not real microphone evidence. New brain/optics vocabulary has not been microphone-verified. Phase 7E microphone acceptance remains open; earlier heart evidence is historical and is not reused as a new brain/optics test.

## 8. Test evidence

Final complete offline suite: **1411 passed**, 0 failures, 0 errors; **20 integration tests deselected**; pytest execution approximately 309.07 seconds. The separate final focused anatomy/optics/teaching/PDF group passed **128** tests. Six further missing-input/concept-routing cases passed separately and are included in the final full suite. The new test module has 69 parametrized cases; other existing parameter inventories also expanded.

Two existing live integration tests were explicitly enabled: installed subject/chapter models and real answer generation. **2 passed**, with 17 other tests in that file deselected. The remaining large live-workflow/recovery integration group was not run; the offline result must not be described as executing those 20 tests.

Before correction, the first full run recorded 1395 passes and 10 failures. These exposed renderer-language leakage, the missing sagittal alias/closed-answer routing, and an old test that required a deep diencephalon label on the lateral surface. The teaching and routing bugs were fixed. The old assertion was updated to require visible lateral lobes and explicitly exclude the hidden diencephalon. A later broad run was stopped to add the optical missing-input gate; it is not counted as a pass. Initial failing and final evidence are retained.

Coverage includes all four optical families × six object categories, equations/magnification/ray intersections, infinity and virtual cases, source integrity/attribution/IDs, view selection/hidden structures, command aliases/ambiguity/multiple/removal/clearing, measured highlight regions, SVG zoom, PNG/SVG exports, actual student-app reruns, existing heart support and the original five-subject regressions. Asset/render tests do not certify anatomical accuracy or educator-reviewed answer accuracy.

## 9. Real local inference

Same active `qwen2.5:3b`, digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`; temperature 0, seed 42, context 4096, answer limit 900 tokens. No inference configuration changes. Direct tests supplied subject hints; app tests used actual active classifier checkpoints.

| Test | Observed seconds | Answer / review Qwen calls | Final status / verification | Actual classification (subject/chapter/difficulty) |
|---|---:|---:|---|---|
| qwen / lens | 89.62 | 1 / 0 | ok / passed_limited | Supplied hint / Not evaluated / Not evaluated |
| qwen / mirror | 62.56 | 1 / 0 | ok / passed_limited | Supplied hint / Not evaluated / Not evaluated |
| qwen / brain | 74.16 | 1 / 0 | ok / passed_limited | Supplied hint / Not evaluated / Not evaluated |
| app / lens | 95.44 | 0 / 2 | ok / passed_limited | Physics / Ray Optics / Moderate |
| app / brain | 55.30 | 0 / 2 | ok / passed_limited | Biology / Neural Control and Coordination / Moderate |

The real lens draft incorrectly located the image between the focal point and object; the bounded replacement gives the correct opposite-side F–2F result. The convex-mirror draft described physical reflection through a virtual focus; the replacement distinguishes dashed backward construction. The brain draft placed the thalamus in the midbrain and cerebellum above it; the bounded reference replaces the full explanation with diencephalon location and view-consistent structure notes. These are three development examples, not a model-accuracy study.

Both actual student `AppTest` workflows displayed an image and two download controls with no application exceptions. Selecting and clearing added **zero** Qwen calls and preserved the answer. This is real local model/application execution in headless Streamlit, not a physical-browser microphone recording. Before the sagittal closed-contract fix the same brain app smoke took 136.06 seconds; afterward it took 55.30 seconds and needed no answer-generation call. Different cache/load/concurrent-test conditions prevent a causal speedup claim.

## 10. Visual inspection, preservation and overhead

The actual source and rendered brain views were inspected, followed by lateral/sagittal highlights and representative real/virtual/infinity lens/mirror PNGs. Eye credit clipping and a cortical label endpoint were corrected during inspection. Render evidence lists local timings and export sizes; those are machine-specific observations. Nine new source/derived SVG pairs add approximately 5.30 MiB, without a new Python dependency, embedding model, service or speech model.

The historical 136-item preservation manifest was rechecked: 135 unchanged, one authorized anatomy-registry extension, zero unexpected changes. Heart/nervous/ear registry entries compare equal and their original/derived bytes are unchanged. Classifier, Qwen client, speech, RAG and PDF source changes were not introduced by this task; prior Phase 8A improvements remain intact. No historical accuracy figure was recalculated or changed.

Before:

![Original brain schematic](01_educational_models/experiments/anatomy_optics_20261128/inspection/brain_before.png)

After:

![Licensed lateral brain with selected regions](01_educational_models/experiments/anatomy_optics_20261128/inspection/brain_highlighted.png)

![Licensed sagittal brain with selected deep regions](01_educational_models/experiments/anatomy_optics_20261128/inspection/brain_sagittal_highlighted.png)

![Deterministic beyond-2F ray construction](01_educational_models/experiments/anatomy_optics_20261128/inspection/convex_lens_beyond_2F.png)

## 11. Exact modified and added files

- `01_educational_models/src/workflow.py`
- `01_educational_models/src/visual_learning/anatomy.py`
- `01_educational_models/src/visual_learning/anatomy_teaching.py`
- `01_educational_models/src/visual_learning/context.py`
- `01_educational_models/src/visual_learning/contracts.py`
- `01_educational_models/src/visual_learning/detailed_anatomy.py`
- `01_educational_models/src/visual_learning/engine.py`
- `01_educational_models/src/visual_learning/ray_optics.py`
- `01_educational_models/src/visual_learning/ray_optics_rendering.py`
- `01_educational_models/src/visual_learning/rendering.py`
- `01_educational_models/src/visual_learning/specs.py`
- `01_educational_models/src/visual_learning/visual_elements.py`
- `01_educational_models/src/visual_learning/anatomy_assets/animal_cell_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/brain_sagittal.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/digestive_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/eye_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/nephron_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/plant_cell_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/registry.json`
- `01_educational_models/src/visual_learning/anatomy_assets/respiratory_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/skeletal_detailed.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/animal_cell_source.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/brain_sagittal.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/digestive_source.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/eye_source.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/nephron_source.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/plant_cell_source.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/respiratory_source.svg`
- `01_educational_models/src/visual_learning/anatomy_assets/originals/skeletal_source.svg`
- `tests/test_universal_visual_commands.py`
- `tests/test_anatomy_ray_optics.py`
- `tests/test_multimodal.py`

Also added this report and reproducibility/test/render artifacts in `01_educational_models/experiments/anatomy_optics_20261128/`. No ZIP, release package or new handover folder was created.

## 12. Launch and mentor verification

The existing launcher `-CheckOnly` succeeded: configured Python and Vosk model found, required dependencies present, no downloads. In PowerShell:

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_robovaani.ps1 -CheckOnly
.\start_robovaani.ps1 -Port 8521
```

Then open `http://127.0.0.1:8521/`. This is a launch instruction, not a claim that a server remains running after review.

| Mentor question | Expected result / command |
|---|---|
| Draw the human brain and highlight the frontal lobe. | Detailed lateral view; try `Highlight the cerebellum`, remove it, then clear. |
| Draw the human brain lateral and sagittal views. | Select sagittal active panel; `Highlight the thalamus and hypothalamus`. On lateral, thalamus must be rejected. |
| Draw a ray diagram of image formation through a convex lens with the object beyond 2F. | Real/inverted/diminished image between opposite F and 2F; explicitly illustrative values. `Highlight the image and central ray`. |
| Draw a convex lens ray diagram with the object at F. | Parallel outgoing rays and no finite image target. |
| Draw a concave lens with the object beyond 2F. | Virtual/upright/diminished image, dashed extensions; `Highlight the virtual ray extensions`. |
| Draw a concave mirror with the object between F and the mirror. | Virtual enlarged image behind mirror. |
| Show the digestive system and highlight the stomach. | Licensed digestive illustration and relevant function. |
| Show the respiratory system and highlight the trachea. | Licensed respiratory illustration; enlarged alveolar inset clearly qualified. |
| Draw the human eye and highlight the lens. | Detailed eye section with readable attribution/downloads. |
| Draw the human kidney and nephron. | Explicitly simplified kidney plus detailed nephron/collecting-system view. |
| Show the animal cell and highlight the nucleus. | Licensed cell illustration with cell-type qualification. |
| Show the plant cell and highlight the chloroplast. | Photosynthetic cell example; not all plant cells have chloroplasts. |

For every demonstration, try multiple selections, remove one, clear, zoom, download PNG/SVG, and confirm the original answer remains unchanged. Use typed commands first; microphone tests require an actual recording, recognized transcript/status and visible correct selection. Preserve the existing 15-second/512-KiB speech limits and confidence checks.

## 13. Remaining limitations and next review

- Anatomy source/region inspection is engineering review, not independent educator or medical certification. Request anatomical review of labelled locations, particularly deep brain regions and grouped bone targets.
- Kidney section upgrade is incomplete due unsuitable/acquisition-blocked assets; circulation/neuron remain simplified. No muscular-system, arbitrary organ, disease or histology artwork is claimed.
- Optics uses a single ideal thin lens or paraxial spherical mirror, real objects, one case per request and an on-axis infinity limit. Thick/compound systems, virtual objects, finite apertures, aberrations, wave effects and extended infinity scenes are unsupported. Extreme near-focal scales may be visually crowded and are not optical-design simulations.
- Closed answers are deliberately bounded; arbitrary extra tasks or unrecognized scientific explanations can remain unreliable. The preserved Qwen model still produced serious errors in the recorded drafts. `passed_limited` does not mean every educational claim is verified.
- Existing source-label classifier metrics remain historical/provisional, with uncalibrated confidence and sparse verified educational labels. No routing/classification accuracy gain is asserted.
- New technical vocabulary requires real microphone verification. Silent/background-noise rejection and prior heart behavior have automated regressions; no new physical-microphone success is claimed and Phase 7E remains open.

Stop for independent review. No automatic training, candidate promotion, publication or deployment is authorized by this report.
