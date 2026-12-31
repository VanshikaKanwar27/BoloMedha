"""Failure-isolated, cached visual section. Does not alter the answer workflow."""
import hashlib
import re
import streamlit as st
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
        revision=VISUAL_REVISION + HIGHLIGHT_REVISION + (cache_revision() if detect(question) else '')
        result=_build(question,revision)
        reference=answer.get('visual_reference',{})
        if reference.get('question_sha256')==hashlib.sha256(question.strip().encode()).hexdigest():
            from .engine import VisualResult
            result=VisualResult('ready',result.requested,VisualSpec.from_json(reference['spec']))
        if result.status=='not_needed': return
        st.subheader('Visual Explanation')
        if result.spec is None:
            st.info('Visual unavailable: '+result.reason)
            st.caption('Voice interaction requires a supported visual with registered geometry; no image regions are guessed.')
            return
        spec=result.spec
        if answer.get('status') in ('out_of_scope','insufficient_information'):
            st.warning('The answer reports missing context or a declined request. This independent diagram covers only the explicit validated inputs; it does not resolve the original answer notice.')
        from .rendering import frame_count
        frames=frame_count(spec)
        key=hashlib.sha256((question+VISUAL_REVISION).encode()).hexdigest()[:16]
        label='Search comparison / terminal frame' if spec.kind=='binary_search' else 'Visual frame (input = 0)'
        frame=st.slider(label,0,frames-1,0,key='visual_frame_'+key) if frames>1 else 0
        context=_context(spec.to_json(),frame,revision)
        initial=tuple(e.id for e in context.elements if spec.kind=='anatomy' and e.name in spec.data['highlights'])
        from .visual_interaction_ui import controls as command_controls
        interaction=command_controls(context,key+'_'+revision[-12:],st,initial)
        rendered=_render(spec.to_json(),frame,revision,tuple(sorted(interaction['selected'])))
        st.image(rendered.png,caption=spec.title,width='stretch')
        if spec.kind=='anatomy':
            for diagram, facts in rendered.facts.items():
                if facts.get('quality')=='simplified_schematic':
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
                        st.caption(credit['changes'])
        zoom_key='anatomy_zoom_'+key if spec.kind=='anatomy' else 'visual_zoom_'+key
        if interaction['reset_zoom']:st.session_state[zoom_key]=100
        with st.expander('Zoomable anatomy SVG' if spec.kind=='anatomy' else 'Zoomable visual SVG',expanded=bool(interaction['zoom'])):
            zoom=st.slider('Diagram zoom (%)',100,250,100,25,key=zoom_key)
            from .interaction_rendering import focused_svg
            svg=focused_svg(rendered,context,interaction['zoom']).decode('utf-8')
            svg=re.sub(r'<\?xml[^>]*\?>|<!DOCTYPE[^>]*>', '',svg)
            st.iframe(f'<style>svg{{width:100%;height:auto}}</style><div style="height:650px;overflow:auto;background:white"><div style="width:{zoom}%;min-width:600px">'+svg+'</div></div>',height=680,alt='Zoomable validated visual with registered element highlights')
            st.caption('Zoom affects this view only. Downloads retain the complete highlighted diagram and its attribution.')
        if spec.kind!='anatomy': st.write(spec.caption)
        st.caption('Visual calculated independently from question inputs; it does not certify the generated answer or classifier prediction.')
        if answer.get('status')=='uncertain' or answer.get('verification',{}).get('status')=='failed':
            st.warning('The draft answer needs review. This independent visual does not resolve all failed answer checks.')
        if spec.kind!='anatomy':
            for assumption in spec.assumptions: st.caption(assumption)
            for source in spec.sources: st.markdown(f'[Structured data source]({source})')
        left,right=st.columns(2)
        left.download_button('Download visual PNG',rendered.png,file_name='robovaani_'+spec.kind+'.png',mime='image/png',key='visual_png_'+key)
        right.download_button('Download visual SVG',rendered.svg,file_name='robovaani_'+spec.kind+'.svg',mime='image/svg+xml',key='visual_svg_'+key)
    except Exception:
        st.info('Visual unavailable: rendering or validation failed. Your original explanation and answer are unchanged.')
