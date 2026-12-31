# BoloMedha Phase 7E — Mentor demonstration

Run from the Documents working repository:

```powershell
.\start_bolomedha.ps1 -CheckOnly
.\start_bolomedha.ps1 -Port 8512
```

An occupied port is rejected. Open the existing page or choose a free port. The launcher uses the existing isolated runtime and approved local Vosk model; `-PythonPath` and `-VoskModelDir` support another already configured installation. It downloads nothing. First model loading and Qwen chapter review can take time.

Submit one question, then open **Voice and typed visual commands**. Keep recordings under 15 seconds; stop and click **Transcribe and apply**. The transcript, confidence score and command status must be inspected. A typed command demonstrates the same visual controls but does not establish microphone recognition.

| Subject | Question | Spoken command | Expected visible selection |
|---|---|---|---|
| Mathematics | Plot y=x^2-4 with roots and tangent at x=1. | Highlight the vertex. | Enlarged halo at (0,-4); roots remain -2 and 2; tangent y=2x-5. |
| Physics | Draw the parallel circuit of 6 ohm and 3 ohm resistors across a 12 V power supply. | Highlight resistor r one. | Contrasting R1 outline; 6 ohm branch, 2 A; equivalent resistance 2 ohm, total current 6 A. |
| Chemistry | Draw ethanol. | Highlight the hydroxyl group. | Validated oxygen-hydrogen group, stronger native molecular outline. |
| Biology | Draw the human nervous system. | Highlight the spinal cord. | Existing mapped spinal-cord region; no invented nerve pathways. |
| Computer Science | Visualize bubble sort for [5,2,8,1,3]. | Show the smallest element. | Initial frame: index 3, value 1. Move the slider and use the current frame's vocabulary. |
| Heart regression | Draw the human heart. | Highlight the mitral valve. | Original mapped mitral-valve region and its educational function. |

On the Mathematics visual, also record **Highlight the vertex and the roots**, **Remove the vertex highlight**, then **Clear highlights**. Verify the current selection and visible diagram each time. The original answer must remain unchanged.

For state isolation, switch to another subject and check the old targets are absent. For multiple panels, use **Active visual**; molecule IDs and anatomy structures belong to their own panel. Unsupported or ambiguous names must produce a notice rather than a guessed selection.

Download the selected PNG and SVG and inspect both. Use **Clear highlights** to restore the original appearance. Test silence and background noise separately; neither should execute a command. Recognition can reject accents/technical terms; type the command only as a clearly labelled fallback.

Static uploaded/generated images and PDF figures without registered geometry do not support object highlighting. Visual correctness does not certify classification or the whole generated answer. Check the universal-voice report for actual acceptance results; this guide's expected outcomes are not test evidence.
