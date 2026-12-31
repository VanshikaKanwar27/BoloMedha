"""Native accessible UI controls; never performs classification or inference."""
from pathlib import Path
import base64,html
from workflow import reset_workflow

SUBJECT_CARDS={
 'Mathematics':('∑','Patterns, proofs & possibilities',('Plot y = x² − 4 and explain its vertex and roots.','Solve x^2-5*x+6=0 and explain the factorization.')),
 'Physics':('φ','Discover how the world works',('Draw a convex lens ray diagram with the object beyond 2F.','Draw the parallel circuit of 6 ohm and 3 ohm resistors across a 12 V power supply.')),
 'Chemistry':('⌬','Explore matter & molecules',('Show the molecular structure of ethanol.','Explain why K stays constant when pressure changes at constant temperature.')),
 'Biology':('✧','Look closer at living systems',('Show a detailed anatomical diagram of the human brain.','Draw the human heart and highlight the mitral valve.')),
 'Computer Science':('{ }','Think in steps, build ideas',('Visualize bubble sort for [5, 3, 8, 1, 2].','Visualize binary search for 7 in [1, 3, 5, 7, 9].')),
}

def prefill(state,question):
 reset_workflow(state)
 state['question_input']=question
 state.pop('bm_regenerate_requested',None)

def remember(state,question):
 if not isinstance(question,str) or len(question)>4000 or not question.strip():return
 recent=[x for x in state.get('bm_recent_prompts',[]) if x!=question]
 state['bm_recent_prompts']=[question,*recent][:8]

def regenerate(state):
 question=state.get('question_input','')
 reset_workflow(state)
 state['question_input']=question
 state['bm_regenerate_requested']=True
 state['bm_replay_context']=True

def sidebar(st):
 with st.sidebar:
  mark=base64.b64encode((Path(__file__).parent/'brand_mark.svg').read_bytes()).decode()
  st.html('<div class="bm-mini-brand"><img alt="" src="data:image/svg+xml;base64,'+mark+'">BoloMedha</div>')
  st.caption('Speak. Explore. Understand.')
  st.radio('Appearance',('Light','Dark'),horizontal=True,key='bm_theme',help='Change the interface colours. Your question and answer stay the same.')
  st.divider()
  st.caption('English tutoring · Hindi & Hinglish text experimental')

def recent_prompts(st):
 with st.sidebar:
  with st.expander('Recent prompts · this session'):
   st.caption('Session only. Responses may be lost on disconnect or restart; save an explanation to keep it.')
   recent=st.session_state.get('bm_recent_prompts',[])
   if not recent:st.caption('Questions you submit appear here for this session. Selecting one lets you ask it again; it does not restore an old answer.')
   for i,q in enumerate(recent):
    label=' '.join(q.split())
    st.button(label[:65]+('…' if len(label)>65 else ''),key='bm_recent_'+str(i),help='Edit this previous prompt without generating an answer.',on_click=prefill,args=(st.session_state,q),use_container_width=True)
   if recent:st.button('Clear recent prompts',key='bm_clear_recent',on_click=lambda:st.session_state.pop('bm_recent_prompts',None))


def identity(st,name,description,subjects,tagline):
 st.title(name)
 st.markdown(f'**{description}**')
 st.caption(subjects)

def learning_workspace(st,busy=False):
 with st.container(key='bm_intro'):
  st.html('<p class="bm-eyebrow">LEARNING, AT YOUR PACE</p>')
  st.header('Let curiosity lead the way.')
  st.write('Ask a question. Follow the reasoning. Explore it visually.')
  st.html('<div class="bm-feature-row"><span class="bm-feature">Five subjects</span><span class="bm-feature">Interactive visuals</span><span class="bm-feature">Your language preferences</span></div>')
 st.subheader('Where shall we begin?')
 st.caption('Choose a subject for question ideas. Your question automatically receives an explanation and an interactive visual where supported.')
 st.caption('Ask about any topic, combine subjects, or request an example in your own words.')


def suggestions(st,subject,busy=False,prefix='practice'):
 if subject not in SUBJECT_CARDS:return
 for i,q in enumerate(SUBJECT_CARDS[subject][2]):
  st.button(q,key='bm_suggest_'+prefix+'_'+subject+'_'+str(i),disabled=busy,use_container_width=True,on_click=prefill,args=(st.session_state,q),help='Place this example in the question box. Nothing is generated until you submit.')

def reading_steps(st,steps):
 """Show one steady, readable set of answer steps."""
 from math_rendering import render_math
 if not steps:return
 st.markdown('**Steps**')
 for i,step in enumerate(steps,1):
  st.markdown(f'**{i}.**')
  # The UI owns numbering; remove a duplicate prefix supplied by the model.
  clean_step=re.sub(r'^\\s*\\d+[.)]\\s*','',str(step),count=1)
  render_math(clean_step,st)

def explanation_copy(answer):
 from answer_quality import answer_markdown
 return '**Answer status:** '+answer.get('status','uncertain').replace('_',' ')+'\n\n'+answer_markdown(answer)+'\n\nChecks cover supported expressions/facts, not the complete explanation. Educator review may be needed.'

def answer_tools(st,answer,busy=False):
 with st.expander('Copy or save this explanation'):
  text=explanation_copy(answer)
  # Native code-block copy is keyboard accessible; no clipboard JavaScript.
  st.code(text,language='markdown',wrap_lines=True)
  st.download_button('Save explanation (.md)',text,file_name='BoloMedha_explanation.md',mime='text/markdown',key='bm_download_answer')
  st.caption('Your saved copy keeps the original answer and uncertainty notes.')
 st.button('Regenerate this answer',key='bm_regenerate',disabled=busy,help='Run the same confirmed question through the existing workflow again. This can take time and does not guarantee a better answer.',on_click=regenerate,args=(st.session_state,))

def footer(st):
 st.divider()
 st.caption('BoloMedha · Speak. Explore. Understand.')
 st.caption('AI explanations can contain mistakes. Checks cover supported calculations and facts, not every statement. Ask a teacher when you are unsure.')
