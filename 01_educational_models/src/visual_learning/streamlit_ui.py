"""Failure-isolated, cached visual section. Does not alter the answer workflow."""
import hashlib
import re
import os
import streamlit as st
from branding import BRAND_REVISION, download_name, display_credit
from .engine import build_visual, VISUAL_REVISION
from .specs import VisualSpec
from .highlight_style import HIGHLIGHT_REVISION


@st.cache_data(show_spinner=False,max_entries=64)
def _build(question,revision):
    return build_visual(question)


@st.cache_data(show_spinner=False,max_entries=128)
def _render(serialized,frame,revision,selected=()):
    from .interaction_rendering import render_interactive
    return render_interactive(VisualSpec.from_json(serialized),frame,selected)


@st.cache_data(show_spinner=False,max_entries=128)
def _context(serialized,frame,revision):
    from .visual_elements import build_context
    return build_context(VisualSpec.from_json(serialized),frame)


def show_visual_explanation(question,answer):
    try:
        from .anatomy import detect, parts_for
        from .detailed_anatomy import cache_revision
        interaction_revision=VISUAL_REVISION + HIGHLIGHT_REVISION + (cache_revision() if detect(question) else '')
        revision=interaction_revision + BRAND_REVISION
        from beta_security import beta_enabled
        private=beta_enabled()
        try:
            result=(_build.__wrapped__ if private else _build)(question,revision)
        except Exception:
            from .engine import VisualResult
            result=VisualResult('unsupported',False,reason='No specialist diagram could be selected.')
        reference=answer.get('visual_reference',{})
        if reference.get('question_sha256')==hashlib.sha256(question.strip().encode()).hexdigest():
            from .engine import VisualResult
            result=VisualResult('ready',result.requested,VisualSpec.from_json(reference['spec']))
        if result.spec is None and answer.get('status') == 'ok' and answer.get('learning_plot'):
            from .grounded_plot import show_grounded_plot
            show_grounded_plot(answer['learning_plot'])
            return
        if result.spec is None and answer.get('status') == 'ok':
            if answer.get('relationship_diagram'):
                from .relationship_diagram import show_diagram
                show_diagram(answer['relationship_diagram'])
            else:
                st.info('No supported specialist or source-matched relationship diagram is available for this answer.')
            return
        if result.status=='not_needed': return
        st.subheader('Visual Explanation')
        if result.spec is None:
            st.info('Visual unavailable: '+result.reason)
            st.caption('Voice interaction requires a supported visual with registered geometry; no image regions are guessed.')
            return
        spec=result.spec
        key=hashlib.sha256((question+VISUAL_REVISION).encode()).hexdigest()[:16]
        from .anatomy_atlas import controls as atlas_controls
        spec,atlas_key=atlas_controls(spec,key,st)
        if answer.get('status') in ('out_of_scope','insufficient_information'):
            st.warning('The answer reports missing context or a declined request. This independent diagram covers only the explicit validated inputs; it does not resolve the original answer notice.')
        from .rendering import frame_count
        frames=frame_count(spec)
        key=hashlib.sha256((question+VISUAL_REVISION).encode()).hexdigest()[:16]
        label='Search comparison / terminal frame' if spec.kind in ('binary_search','linear_search') else 'Visual frame (input = 0)'
        frame_key='visual_frame_'+key
        pending=st.session_state.pop(frame_key+'_pending',None)
        if pending is not None:st.session_state[frame_key]=max(0,min(frames-1,pending))
        if frames>1:
            back,forward=st.columns(2)
            if back.button('Previous step',key=frame_key+'_back'):
                st.session_state[frame_key]=max(0,st.session_state.get(frame_key,0)-1)
            if forward.button('Next step',key=frame_key+'_forward'):
                st.session_state[frame_key]=min(frames-1,st.session_state.get(frame_key,0)+1)
        frame=st.slider(label,0,frames-1,key=frame_key) if frames>1 else 0
        context=(_context.__wrapped__ if private else _context)(spec.to_json(),frame,revision)
        initial=tuple(e.id for e in context.elements if spec.kind=='anatomy' and e.name in spec.data['highlights'])
        image_slot=st.empty()
        from .visual_interaction_ui import controls as command_controls
        interaction=command_controls(context,key+'_'+interaction_revision[-12:],st,initial)
        if frames>1 and interaction.get('frame_action'):
            action=interaction['frame_action']
            st.session_state[frame_key+'_pending']=0 if action=='first_frame' else frame+(1 if action=='next_frame' else -1)
            st.rerun()
        if atlas_key and interaction.get('navigation'):
            st.session_state[atlas_key+'_pending']=interaction['navigation']
            st.rerun()
        rendered=(_render.__wrapped__ if private else _render)(spec.to_json(),frame,revision,tuple(sorted(interaction['selected'])))
        image_slot.image(rendered.png,caption=spec.title,width='stretch')
        if spec.kind=='anatomy':
            for diagram, facts in rendered.facts.items():
                if facts.get('quality')=='simplified_reference_illustration':
                    st.info('Explicitly requested simplified landmark reference. This is not the shaded atlas illustration or advanced tissue segmentation.')
                elif facts.get('quality')=='simplified_schematic':
                    st.info('Simplified diagram: a detailed approved asset/renderer is unavailable for '+diagram+'.')
            from .anatomy_teaching import selection_notes
            data=spec.data;data['highlights']=list(dict.fromkeys(e.name for e in context.elements if e.id in interaction['selected']))
            note_spec=VisualSpec.create(spec.kind,spec.title,spec.caption,data,assumptions=spec.assumptions,sources=spec.sources)
            notes=selection_notes(note_spec)
            if notes:
                st.markdown('**About the selected structures**')
                st.caption('These notes follow your current diagram selection. The solution above answers your submitted question.')
                for note in notes:
                    st.write(note['label']+': '+note['location']+' '+note['function'])
                    if note['explanation']: st.write(note['explanation'])
                    if note['related']: st.caption('Related structures: '+', '.join(note['related']))
            with st.expander('Diagram sources and technical details'):
                st.write(spec.caption)
                for assumption in spec.assumptions: st.caption(assumption)
                for source in spec.sources: st.markdown(f'[Diagram reference]({source})')
                for facts in rendered.facts.values():
                    credit=facts.get('attribution')
                    if credit:
                        st.markdown(f"Illustration: [{credit['title']}]({credit['source_url']}) — {credit['author']} — [{credit['license']}]({credit['license_url']}).")
                        st.caption(display_credit(credit['changes']))
        zoom_key='anatomy_zoom_'+key if spec.kind=='anatomy' else 'visual_zoom_'+key
        if interaction['reset_zoom']:st.session_state[zoom_key]=100
        with st.expander('Zoomable anatomy SVG' if spec.kind=='anatomy' else 'Zoomable visual SVG',expanded=bool(interaction['zoom'])):
            zoom=st.slider('Diagram zoom (%)',100,250,100,25,key=zoom_key)
            from .interaction_rendering import focused_svg
            svg=focused_svg(rendered,context,interaction['zoom']).decode('utf-8')
            svg=re.sub(r'<\?xml[^>]*\?>|<!DOCTYPE[^>]*>', '',svg)
            st.iframe(f'<style>svg{{width:100%;height:auto}}</style><div style="height:650px;overflow:auto;background:white"><div style="width:{zoom}%;min-width:600px">'+svg+'</div></div>',height=680,alt='Zoomable validated visual with registered element highlights')
            st.caption('Zoom affects this view only. Downloads retain the complete highlighted diagram and its attribution.')
        if spec.kind=='sorting':
            from .algorithm_lessons import SORT_NOTES
            with st.expander('How the sort works'):
                explanation,pseudocode,work,space=SORT_NOTES[spec.data['algorithm']]
                st.write(explanation)
                st.code(pseudocode,language='text')
                st.caption('Time '+work+' · Auxiliary space '+space+' (excluding stored teaching frames).')
        if spec.kind in ('binary_search','linear_search'):
            with st.expander('How the search works'):
                st.write('Binary search compares the middle value and discards the half that cannot contain the target.' if spec.kind=='binary_search' else 'Linear search compares values in order until it finds the target or reaches the end.')
                st.code('lo, hi = 0, len(a) - 1\nwhile lo <= hi:\n    mid = (lo + hi) // 2\n    if a[mid] == target: return mid\n    if a[mid] < target: lo = mid + 1\n    else: hi = mid - 1\nreturn -1' if spec.kind=='binary_search' else 'for i in range(len(a)):\n    if a[i] == target: return i\nreturn -1',language='python')
                st.caption('Worst-case time O(log n), auxiliary space O(1).' if spec.kind=='binary_search' else 'Worst-case time O(n), auxiliary space O(1).')
                state=rendered.facts.get('current',{})
                st.write('Current comparison',state)
        if spec.kind!='anatomy':
            with st.expander('Diagram explanation and assumptions'):
                st.write(spec.caption)
                for assumption in spec.assumptions:st.caption(assumption)
        from app_security import public_demo_enabled
        if not public_demo_enabled():
            with st.expander('Developer details · visual checks'):
                st.caption('Visual calculated independently from question inputs; it does not certify the generated answer or classifier prediction.')
        if answer.get('status')=='uncertain' or answer.get('verification',{}).get('status')=='failed':
            st.warning('The draft answer needs review. This independent visual does not resolve all failed answer checks.')
        if spec.kind!='anatomy':
            for source in spec.sources: st.markdown(f'[Structured data source]({source})')
        left,right=st.columns(2)
        left.download_button('Download visual PNG',rendered.png,file_name=download_name(spec.kind,'png'),mime='image/png',key='visual_png_'+key)
        right.download_button('Download visual SVG',rendered.svg,file_name=download_name(spec.kind,'svg'),mime='image/svg+xml',key='visual_svg_'+key)
    except Exception:
        st.info('Visual unavailable: rendering or validation failed. Your original explanation and answer are unchanged.')
