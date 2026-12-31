from pathlib import Path
import shutil
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase10_ui_20261201'
p=D/'01_educational_models/src/multimodal_ui.py'
shutil.copyfile(p,E/'baseline_src/multimodal_ui.py')
text=p.read_text('utf-8')
old="accept_multiple_files=True, key='pdf_files_'+str(st.session_state.get('pdf_upload_revision', 0)), disabled=not local)"
new="accept_multiple_files=True, key='pdf_files_'+str(st.session_state.get('pdf_upload_revision', 0)), max_upload_size=10, disabled=not local)"
assert old in text
p.write_text(text.replace(old,new,1),encoding='utf-8')
p=D/'tests/test_phase10_ui.py';text=p.read_text('utf-8')
text+='''

def test_native_pdf_picker_matches_existing_ten_mib_project_limit(configured_app):
 generate,loader=configured_app
 app=AppTest.from_file(str(APP)).run(timeout=40)
 assert not app.exception
 uploader=app.get('file_uploader')[0]
 assert uploader.proto.max_upload_size_mb==10
 assert app.button(key='load_pdfs').disabled
 generate.assert_not_called();loader.assert_not_called()
'''
p.write_text(text,encoding='utf-8')
p=Path(__file__).parent/'phase10_write_report.py';text=p.read_text('utf-8')
text=text.replace("'01_educational_models/src/multilingual/streamlit_ui.py'},changed", "'01_educational_models/src/multilingual/streamlit_ui.py','01_educational_models/src/multimodal_ui.py'},changed")
text=text.replace('The existing application still calls the same classification', 'The PDF picker now advertises/enforces a per-widget 10-MB limit matching the existing 10-MiB project restriction, replacing a misleading 200-MB native hint. Existing per-file/batch parsing limits remain unchanged; the global server upload configuration was not altered. The existing application still calls the same classification')
p.write_text(text,encoding='utf-8')
print('Aligned the native PDF picker limit with the existing project cap; added an application-level widget regression.')
