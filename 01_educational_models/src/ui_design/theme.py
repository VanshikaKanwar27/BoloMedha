"""Scoped design tokens. No model settings, external fonts or JS dependencies."""
from pathlib import Path
import base64

THEMES={
 'Light':dict(bg='#faf7f1',surface='#ffffff',sidebar='#f1edf8',text='#24233e',muted='#5c5c73',border='#d7d3e1',accent='#46337f',on_accent='#ffffff',lavender='#eee8fa',teal='#12685f',code='#f5f3fa'),
 'Dark':dict(bg='#111423',surface='#1b2033',sidebar='#181b2f',text='#f2f0fa',muted='#bcc0d4',border='#454b66',accent='#cbb9ff',on_accent='#21183d',lavender='#302747',teal='#8bd8ca',code='#262b41'),
}

def contrast(a,b):
 def luminance(color):
  values=[int(color[i:i+2],16)/255 for i in (1,3,5)]
  v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in values]
  return sum(x*w for x,w in zip(v,(.2126,.7152,.0722)))
 a,b=sorted((luminance(a),luminance(b)))
 return (b+.05)/(a+.05)

def apply_theme(st,theme='Light'):
 colors=THEMES.get(theme,THEMES['Light'])
 variables=';'.join('--bm-'+k+':'+v for k,v in colors.items())
 mark=base64.b64encode((Path(__file__).parent/'brand_mark.svg').read_bytes()).decode()
 css=(Path(__file__).parent/'styles.css').read_text('utf-8')
 st.html('<style>:root{'+variables+';color-scheme:'+('dark' if theme=='Dark' else 'light')+';--bm-logo:url("data:image/svg+xml;base64,'+mark+'")}</style><style>'+css+'</style>')
