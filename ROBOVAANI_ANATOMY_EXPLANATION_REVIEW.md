# RoboVaani Phase 7B: Anatomy explanation review

19 November 2026 · Documents working repository

## Outcome

Supported diagram requests now prioritize the selected structures in the existing Concept / Step-by-step solution / Final answer format. Teaching steps describe location, function and a short mechanism. Final answers use topic sections and bullets.

Detailed anatomy renderers, validated assets, highlight mappings, classifiers, thresholds, PDF workflow, optional RAG and Qwen2.5 were retained. No training, QLoRA, commit or push was performed.

## Root cause

The anatomy branch of visual_learning/contracts.py copied the renderer's view_for() text into teaching steps and added “Match the labelled structures to their basic functions.” The default concept was a diagram title. Its final answer enumerated every available label/function regardless of the requested highlight. answer_generator.py also replaced the anatomy caveat with schematic terminology.

Thus the diagram was correct, but the explanation construction reused technical display metadata and lacked topic grouping. These responsibilities are now separate.

## Changes

- Added anatomy_teaching.py with original, reference-checked notes linked to active labels. Heart/nervous/ear selections have curated locations, roles and mechanisms. Other existing schematics use clearer concept definitions and their existing functions.
- Anatomy contracts return this educational content directly. Canonical outputs already appear in the final answer, preventing a duplicate “Anatomy 1” dump during output consolidation.
- Heart summaries use Chambers, Valves, Blood vessels and Blood circulation. Nervous-system summaries use Central nervous system, Peripheral nervous system, Major structures and Functions. Ear summaries use Outer ear, Middle ear, Inner ear and Hearing and balance.
- Each of multiple highlights receives a separate named section. Only active validated labels can be selected. Broader/pathological questions retain Qwen routing; unsupported highlights receive no invented validated region.
- Current widget selections show matching location/function/mechanism notes beneath the diagram. These update locally without generation or classification calls. The original solution remains the answer to the submitted question; the UI explains this distinction.
- Provenance, highlight/segmentation caveats and rendering assumptions are under Diagram sources and technical details and Technical verification details. Credits in downloaded diagrams remain intact. Normal-anatomy scope and pending educator review remain visible.
- The existing Qwen context prioritizes location, role and connections rather than rendering instructions. Answer/visual revisions invalidate stale cached results.

## Actual before-and-after answers

Examples below were captured through generate_answer_result with prefer_local=True. These are supported deterministic-reference answers, not Qwen transcripts. Old final answers are explicitly shortened for comparison; the new answers retain actual wording and formatting.

### Mitral-valve question

Question: “Draw the human heart and highlight the mitral valve.”

**Before**

**Concept**

Human anatomy: labelled diagrams

**Step-by-step solution**

1. Anterior cutaway. Highlight halos identify approximate regions, not tissue segmentation. No patient-specific anatomy or organ innervation is inferred.

2. Match the labelled structures to their basic functions. Highlight halos identify approximate regions; unsupported structures are not inferred.

**Final answer**

Results:

**Anatomy 1:**

Right atrium: Receives venous blood from systemic circulation.
Right ventricle: Pumps blood through the pulmonary valve toward the lungs.
Left atrium: Receives oxygenated blood from pulmonary veins.
Left ventricle: Pumps blood through the aortic valve into systemic circulation.
Mitral valve: Limits backflow from the left ventricle into the left atrium during ventricular contraction.
Tricuspid valve: Limits backflow from the right ventricle into the right atrium during ventricular contraction.
Pulmonary valve: Limits backflow from the pulmonary trunk into the right ventricle.
Aortic valve: Limits backflow from the aor

[Remaining generic label list omitted from this comparison.]

**After**

**Concept**

The human heart is a muscular pump. Its right side sends blood to the lungs, and its left side sends blood around the body.

**Step-by-step solution**

1. Mitral valve: Between the left atrium and left ventricle. Allows oxygenated blood to pass from the left atrium into the left ventricle.

2. As the left ventricle contracts, rising pressure closes the valve leaflets and prevents backflow into the left atrium. Chordae tendineae help keep the leaflets from turning inside out; they do not pull the valve open.

**Final answer**

**Selected structure: Mitral valve**

- Location: Between the left atrium and left ventricle.
- Function: Allows oxygenated blood to pass from the left atrium into the left ventricle.
- As the left ventricle contracts, rising pressure closes the valve leaflets and prevents backflow into the left atrium. Chordae tendineae help keep the leaflets from turning inside out; they do not pull the valve open.
- Related structures: Left atrium, Left ventricle, Chordae tendineae.

**Chambers**

- Right atrium, Right ventricle, Left atrium, Left ventricle.

**Valves**

- Tricuspid valve, Pulmonary valve, Mitral valve, Aortic valve.

**Blood vessels**

- Superior vena cava, Inferior vena cava, Pulmonary artery, Pulmonary veins, Aorta.

**Blood circulation**

- Body → right atrium → right ventricle → lungs.
- Lungs → left atrium → left ventricle → body.
- Valves keep flow one-way; blood does not pass directly between the ventricles.

### Cochlea question

Question: “Show the human ear and highlight the cochlea.”

**Before**

**Concept**

Human anatomy: labelled diagrams

**Step-by-step solution**

1. Section from outer ear to middle and inner ear; educational proportions and colours. Source vestibular/cochlear nerves retained; no additional innervation inferred.

2. Match the labelled structures to their basic functions. Highlight halos identify approximate regions; unsupported structures are not inferred.

**Final answer**

Results:

**Anatomy 1:**

Pinna: Collects sound toward the ear canal.
Ear canal: Conducts sound toward the tympanic membrane.
Tympanic membrane: Vibrates in response to sound.
Ossicles: Transmit vibration to the oval window.
Cochlea: Contains the sensory apparatus for hearing.
Semicircular canals: Sense rotational movements of the head.
Auditory tube: Connects the middle ear to the nasopharynx.

[Remaining generic label list omitted from this comparison.]

**After**

**Concept**

The human ear helps us hear and keep our balance. Its outer, middle and inner parts have different jobs.

**Step-by-step solution**

1. Cochlea: A coiled, fluid-filled structure in the inner ear. Helps convert sound vibrations into nerve signals for hearing.

2. The ossicles transmit vibration through the oval window into cochlear fluid. Sensory hair cells respond to this motion, and signals travel toward the brain through the cochlear nerve. The cochlea is for hearing; balance depends on vestibular structures nearby.

**Final answer**

**Selected structure: Cochlea**

- Location: A coiled, fluid-filled structure in the inner ear.
- Function: Helps convert sound vibrations into nerve signals for hearing.
- The ossicles transmit vibration through the oval window into cochlear fluid. Sensory hair cells respond to this motion, and signals travel toward the brain through the cochlear nerve. The cochlea is for hearing; balance depends on vestibular structures nearby.

**Outer ear**

- Pinna, Ear canal.

**Middle ear**

- Tympanic membrane, Ossicles, Auditory tube.

**Inner ear**

- Cochlea, Semicircular canals.

**Hearing and balance**

- The cochlea supports hearing. Vestibular structures support balance; semicircular canals sense rotation.

### Additional checks

| Request | Scientific distinction tested |
|---|---|
| Aortic valve | Left ventricle to aorta; pressure-dependent opening and closure; prevents return from aorta; no chordae tendineae |
| Spinal cord | Vertebral canal/brainstem connection; signals and reflexes; usual adult L1–L2 termination distinguished from cauda-equina roots |
| Two heart valves | Both named selections, their locations and different closure mechanisms |
| General anatomy | Descriptive concepts, substantive steps and readable sections/bullets across all twelve existing diagram keys |
| Unsupported highlight | No validated contract or invented anatomical region |

## Regression test results

- Applied Documents-copy offline suite: **1029 passed**, 78 deselected, **95.56 seconds**.
- Applied Documents-copy student AppTests: **6 passed**, 81 deselected, **24.21 seconds**.
- **1035 distinct cases passed**; 72 other excluded integration/UI/tokenizer cases were not rerun. Repeated focused checks are not added to this total.
- The new test file contains 26 offline cases and two AppTest cases.

The broad offline run includes existing answer-verification, classification, numerical, SQL, genetics, five-subject visual, PDF, annotation and data-safeguard regressions. The existing filter excludes tests needing additional integration/UI setup and the cached training-tokenizer check. No expensive inference evaluation was run.

Six actual Streamlit AppTest cases cover existing mitral/spinal-cord/cochlea controls, aortic and multiple highlights, and the prior multimodal student test. They simulate classification and use real bounded anatomy reference answers. Assertions check topic sections, selected values, updated teaching notes, one classification per submitted question, PNG/SVG controls, zoom and iframe content. No Qwen calls are made for these supported requests. These tests establish application state/render behavior; human browser inspection and independent educator review remain separate.

Focused tests check normal blood-flow/backflow distinctions, hearing versus balance, spinal-cord termination, multiple selections, unsupported highlights, general questions, technical-detail placement and retained uncertainty. Test setup errors involving shared resource caches and a misplaced assertion were corrected before the final passing runs.

## Exact files modified

- 01_educational_models/src/visual_learning/anatomy_teaching.py
- 01_educational_models/src/visual_learning/contracts.py
- 01_educational_models/src/visual_learning/context.py
- 01_educational_models/src/visual_learning/streamlit_ui.py
- 01_educational_models/src/visual_learning/engine.py
- 01_educational_models/src/answer_generator.py
- 01_educational_models/src/ui_components.py
- 01_educational_models/src/workflow.py
- tests/test_anatomy_teaching.py

Only these nine implementation/test files and this requested report were written to the working repository. No requirements, assets, protected data/model files, classifier module, PDF module or anatomy renderer was edited.

## Scientific references and limitations

Original prose was checked against [OpenStax heart anatomy](https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy), [central nervous system](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-2-the-central-nervous-system), [peripheral nervous system](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-4-the-peripheral-nervous-system), [sensory perception](https://openstax.org/books/anatomy-and-physiology-2e/pages/14-1-sensory-perception), and [Dartmouth spinal-cord anatomy](https://humananatomy.host.dartmouth.edu/BHA/public_html/part_7/chapter_41.html). These are factual reference checks. No textbook passages/PDFs were added to retrieval indexes, training data or model context.

- Notes describe normal anatomy. Independent Biology educator approval is pending; passing tests do not establish general answer accuracy.
- Valve movement is pressure-dependent. Supporting chordae do not pull valves open, and semilunar valves lack chordae.
- Adult cord termination varies; vertebral levels and cord segments differ. Children and unusual anatomy require separate context.
- Cochlear hair-cell transduction is explanatory context; the diagram does not resolve microscopic hair cells or offer new highlight regions. Semicircular canals sense rotation and do not account for every aspect of balance.
- The tympanic membrane separates outer and middle ear. Listing it with middle-ear hearing structures does not place it in the inner ear.
- Older schematic labels retain basic functions; newly curated location/mechanism paragraphs concentrate on the three detailed assets. Exact supported label names remain required.
- Interatrial-septum, detailed kidney/nephron and muscular-system asset gaps from Phase 7A remain. No new assets or nerve pathways were added.
- Canonical reference agreement is a bounded check, not proof of arbitrary Qwen prose. PDF grounding and broader Qwen reasoning were preserved rather than fully re-evaluated.
- Current-selection notes update beside the diagram; editing widgets does not rewrite the original submitted-question answer or call Qwen.

## Preservation evidence

Applied implementation hashes match the tested source. SHA-256 checks confirmed 349 preserved files unchanged: model/data files in both repositories, original OneDrive source, all seven working anatomy asset/registry/original files and both renderer modules. No original OneDrive file was an editing target.

## Streamlit verification

Run in ordinary Windows PowerShell:

~~~powershell
$repo = 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
$python = 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe'
Set-Location -LiteralPath $repo
& $python -B -m streamlit run "$repo/01_educational_models/src/unified_classifier_app.py" --server.address 127.0.0.1
~~~

Restart after source changes. Submit the mitral, aortic, spinal-cord and cochlea questions, then a two-valve question and “Draw the human heart.” Check Concept, Step-by-step solution and grouped Final answer. Change selections and check the nearby notes; the submitted-question solution should remain identifiable. Open technical details to find source credits and region limitations. Check zoom and open both downloads. An unsupported highlight must not appear as a validated local region.

This remains an active development project awaiting independent review.
