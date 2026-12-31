RoboVaani Phase 7 multimodal implementation report
18 November 2026

This extension implements original anatomy schematics, session-owned PDF retrieval and an optional local image-provider interface in the Documents working repository. Phase 6 remains open, and Qwen2.5 QLoRA remains paused. Offline checks establish the behaviors described below. Live Streamlit, Ollama, OCR and actual generative-image quality remain outstanding.

Architecture and features

The student application retains the classification → workflow → answer generation → bounded verification → visual display path. Anatomy is a new immutable VisualSpec kind with fixed labels, local rendering, PNG/SVG export and bounded local explanations. Broader anatomy questions retain Qwen generation. A failed answer backend can still display an independent supported visual.

DocumentRetriever reuses the answer generator’s existing retrieval interface. It supplies uploaded excerpts with document identity, physical 1-based PDF page number, content hash and a session fingerprint. Explicit PDF mode takes precedence over optional fixture-note mode and forces document retrieval even when a separate deterministic visual exists. Deterministic repairs remain available, with retrieved material labelled background when the final answer did not establish source support. Diagram facts and uploaded source claims are distinct.

The selected documents, summary mode and session fingerprint participate in answer invalidation. Clearing documents invalidates their retriever, displayed answer and uploader widget. Visual and answer revisions were updated. Model checkpoints, classification thresholds and annotation approvals were retained.

Supported anatomy

Eleven specifications cover heart chambers, brain regions, digestive system, respiratory system, selected major skeletal bones, systemic/pulmonary circulation, kidney, nephron, neuron, eye and ear. Kidney and nephron are separate diagrams and can be combined. Up to two supported diagrams can be requested together.

Heart labels distinguish right/left atria and ventricles, with the person’s right shown on the viewer’s left. Circulation follows right heart → lungs → left heart → body tissues → right heart. The nephron includes capsule, glomerulus, proximal tubule, loop, distal tubule and collecting duct. The eye separates iris, pupil and lens. Other structures and basic functions are defined explicitly in anatomy.py.

Exact supported labels can be highlighted, for example “Draw the human heart and highlight the left ventricle.” Unsupported highlights and explicitly pathological, microscopic or 3D requests return a reason. Simple diagram/label/basic-function requests use the fixed anatomy facts. Broader scientific reasoning uses the existing model workflow.

The diagrams are original programmatic teaching schematics. Shape, placement, scale and colour are simplified. They omit detailed vessels, histology and pathology and are unsuitable for diagnosis. Labels and basic functions were cross-checked against named OpenStax Anatomy and Physiology 2e references. No textbook PDFs, artwork or passages were copied into the project or indexed. Independent educator approval remains pending.

Reference links are attached to individual templates. Factual checks included [heart anatomy](https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy), [nervous tissue](https://openstax.org/books/anatomy-and-physiology-2e/pages/12-2-nervous-tissue), [brain regions](https://openstax.org/books/anatomy-and-physiology-2e/pages/13-2-the-central-nervous-system), [respiratory structures](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-1-organs-and-structures-of-the-respiratory-system), [skeletal divisions](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-1-divisions-of-the-skeletal-system) and [sensory perception](https://openstax.org/books/anatomy-and-physiology-2e/pages/14-1-sensory-perception).

PDF upload capabilities

The uploader accepts at most four PDFs, 10 MiB per file and 20 MiB per batch. Extraction accepts 1–60 pages and at most 180,000 text characters per file. An explicit permission checkbox is required. Malformed, empty, encrypted and oversized files are rejected. A failed batch preserves the previously loaded collection.

pypdf 6.21.4 was installed only in an isolated development runtime. Its installed metadata identifies BSD-3-Clause licensing. Both core requirements files pin that version. The original OneDrive virtual environment was used read-only for existing dependencies.

Page text retains physical 1-based PDF page numbers. Obvious multi-column text rows can be preserved from layout extraction. This is limited table support, without inferred merged-cell structure or numerical table semantics. Search uses page-confined chunks, bounded TF-IDF retrieval and at most three selected passages. Classifier subject/chapter predictions do not exclude uploaded pages.

Summary mode samples across selected material within the context budget and warns that pages can be omitted. Comprehensive whole-document summaries and reconstruction of figures from PDF images are outside the current scope. Supported diagrams use fixed project specifications.

Optional OCR has an adapter for separately installed PyMuPDF, pytesseract and Tesseract. It is off by default, limited to ten scanned pages and uses a per-page timeout. No OCR dependency, executable or model was downloaded. Only the adapter interface was tested with an injected callback. Actual scan recognition remains unverified.

Security and privacy

Uploaded text and indexes remain in the individual Streamlit session’s server memory. The application creates no persistent upload files, curriculum-index entries, training records or PDF cache. Identical content in separate sessions has different fingerprints. Clearing or changing the session revokes prior retrieval and evidence. Closing a browser does not guarantee immediate server memory release or secure erasure.

The extracted passages are serialized as untrusted JSON reference data. The tutor is instructed to disregard embedded commands and role changes. PDF JavaScript, attachments and model-generated code are never executed by the new paths. Citation checks reject unknown IDs and unsupported explicit page numbers. These controls do not prove immunity to every model-level prompt-injection attempt or factual hallucination. Live adversarial evaluation remains required.

Only local-only server configuration enables uploads. Existing destination checks restrict uploaded evidence to the configured local Ollama client. No uploaded excerpts are automatically sent to the image provider. Complex hostile PDFs can still consume parsing CPU or memory within file/page limits; extraction has no separate operating-system resource sandbox. This remains a local prototype.

Image-provider status

Explicit image/illustration requests offer a generation control. Supported deterministic diagrams are reused first. The optional provider accepts POST JSON containing a prompt and returns raw PNG/JPEG. It accepts only an explicitly configured localhost HTTP endpoint, disables redirects and environment proxies, bounds response size and validates image format and pixel count before PNG conversion.

Generated output is labelled “AI-generated conceptual illustration. Scientific details and anatomy are unverified.” Errors and timeouts preserve the original answer. No generative provider is configured by default. No API key, GPU or paid resource was assumed, and no model weights were downloaded. Controlled tests covered valid and malformed image responses, timeout, unavailable provider and deterministic reuse. Real image quality is untested.

Files created

- 01_educational_models/src/visual_learning/anatomy.py
- 01_educational_models/src/visual_learning/anatomy_rendering.py
- 01_educational_models/src/session_documents.py
- 01_educational_models/src/educational_images.py
- 01_educational_models/src/multimodal_ui.py
- tests/test_multimodal.py
- ROBOVAANI_PHASE7_MULTIMODAL_REPORT.md

Files modified

- 01_educational_models/src/unified_classifier_app.py
- 01_educational_models/src/answer_generator.py
- 01_educational_models/src/curriculum_rag.py
- 01_educational_models/src/rag_index.py
- 01_educational_models/src/rag_streamlit.py
- 01_educational_models/src/workflow.py
- 01_educational_models/src/visual_learning/context.py
- 01_educational_models/src/visual_learning/contracts.py
- 01_educational_models/src/visual_learning/engine.py
- 01_educational_models/src/visual_learning/rendering.py
- 01_educational_models/src/visual_learning/specs.py
- tests/test_streamlit_app.py
- requirements.txt
- requirements.lock.txt

Test results

The final broad offline run passed 977 tests with 73 deselected, zero failures, zero errors and zero skips in 52.57 seconds. The pinned Qwen tokenizer test passed separately in 52.70 seconds. Together these establish 978 distinct passes. Of 72 remaining cases, 20 require integration and 52 use Streamlit AppTest. One new AppTest case was attempted and timed out; the other outstanding cases did not complete here.

The focused multimodal and curriculum-RAG run passed 67 tests with eight Streamlit cases deselected in 20.79 seconds. This overlaps the broad run and is not added to its unique count. Regression coverage includes chemistry routing, physics circuits, mathematics graphs, genetics, sorting/searching, curriculum RAG permissions, annotation gates and training safeguards.

All 11 anatomy templates produced decoded PNGs and parseable SVGs. Selected drawings were visually inspected, including heart, digestive, respiratory, skeletal, kidney, nephron and eye. Tests cover fixed labels, circulation edges, highlights, forged anatomy labels and local explanations. PDF tests use original in-memory synthetic fixtures for extraction, pages, layout rows, invalid/encrypted/oversized inputs, permission, OCR callbacks, isolation, revocation, summaries and absent evidence. Prompt-boundary tests verify untrusted serialization and citation membership. They do not simulate all real model attacks.

An oversized bytes value in an automatically generated pytest ID initially caused harness errors; explicit IDs fixed it. A curriculum-RAG mock exposed a truthiness regression in the new grounding flag. The flag now activates only for explicit boolean True, and the final regression run passed.

Evidence files are retained outside the original repository in the writable development evidence directory. They include offline_final.xml, offline_final.log, focused_final.xml, tokenizer.xml, evidence/live_probe.json, evidence/changed_files.json and evidence/protected_before.json. PNG/SVG renders are under evidence/.

Live verification

A current Ollama request failed with Windows socket error 10013. The new Streamlit AppTest was bounded to 28 seconds and timed out before the workflow completed. No fresh live Qwen answers, browser upload interactions, download clicks, OCR output or generative images are claimed as verified.

Run these commands in ordinary Windows PowerShell where localhost is available. The isolated runtime reads existing dependencies and adds pypdf.

~~~powershell
$repo = 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
$python = 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe'
$env:PYTHONDONTWRITEBYTECODE = '1'
Set-Location $repo
ollama list
Test-NetConnection 127.0.0.1 -Port 11434
& $python -B -m streamlit run "$repo\01_educational_models\src\unified_classifier_app.py" --server.address 127.0.0.1
~~~

Launch the educator dashboard from another shell with the same variables:

~~~powershell
& $python -B -m streamlit run "$repo\01_educational_models\src\annotation_dashboard.py" --server.address 127.0.0.1 --server.port 8502
~~~

Once networking works, run the complete offline suite, including AppTest:

~~~powershell
& $python -B -m pytest -p no:cacheprovider -m 'not integration' -q
~~~

A compatible pre-existing image service can be enabled by setting ROBOVAANI_IMAGE_URL to its local POST endpoint before launching. The response contract is raw PNG/JPEG bytes. No backend is installed by the application.

Suggested live checks

1. “Draw the human heart and label its four chambers.”
2. “Show the human digestive system and explain the function of each organ.”
3. “Illustrate a neuron and label the dendrites, axon, and cell body.”
4. “Draw the human kidney and nephron.”
5. Upload an authorized original two-page note. Enable PDF mode and ask a question answered on page two. Check the actual passage and physical page reference.
6. Ask for an absent detail and check the disclosure. Request a supported diagram and check its independent-source warning.
7. Switch documents, then clear them. Check that previous answers and citations disappear.
8. Request “Generate an illustration showing how white blood cells fight bacteria.” Check the unavailable notice, or use a configured local backend and verify the AI-generated label and PNG download.
9. Recheck a parallel circuit, a quadratic tangent, a Punnett square, bubble sort with slider and an organic reaction. Click actual PNG and SVG downloads.

Remaining work

Complete live browser/model verification, educator review of the schematics and explanations, adversarial grounding evaluation, and real OCR/image-provider quality checks. The drawings simplify anatomy, PDF retrieval and summaries are bounded, and citation validity does not establish complete factual correctness. Phase 6 remains open and fine-tuning remains paused.


Protected-asset integrity

All 89 model/data files in the Documents working copy and the staged verification copy matched the original OneDrive repository by relative path and SHA-256 before applying source changes. Source updates are limited to the files listed above. No checkpoint, dataset, classifier threshold or educator approval is included in the application patch. The post-application check is recorded separately in evidence/protected_after.json.

Post-application verification

The applied Documents copy passed 230 focused anatomy, chemistry and general-visual tests, with nine Streamlit cases deselected, in 25.56 seconds. These tests overlap the broad run. A final visual review separated two overlapping ear label markers; the anatomy-specific suite and all 11 exports were then regenerated. The evidence directory retains the XML and PNG/SVG files. All 89 protected model/data files remained unchanged after application.
