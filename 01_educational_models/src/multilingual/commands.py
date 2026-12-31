"""Curated multilingual aliases delegate to the existing exact canonical parser."""
import re,unicodedata

# These names refer to registered elements, never to inferred locations. Missing
# or duplicate canonical names are rejected by the existing active-view parser.
ALIASES={
 'nucleus':('केंद्रक','केन्द्रक','kendrak'),
 'left ventricle':('बाएँ निलय','बायाँ निलय','बाएं निलय','baayein nilay','baya nilay'),
 'right ventricle':('दायाँ निलय','दाएँ निलय','daaya nilay'),
 'left atrium':('बायाँ आलिंद','बाएँ आलिंद'),
 'right atrium':('दायाँ आलिंद','दाएँ आलिंद'),
 'mitral valve':('माइट्रल वाल्व','माइट्रल कपाट'),
 'aorta':('महाधमनी','mahadhamani'),
 'cerebellum':('अनुमस्तिष्क','anumastishk'),
 'cerebrum':('प्रमस्तिष्क','pramastishk'),
 'spinal cord':('मेरुरज्जु','मेरुदंड की रज्जु','merurajju'),
 'brainstem':('मस्तिष्क स्तंभ',),
 'hippocampus':('हिप्पोकैम्पस',),
 'corpus callosum':('कॉर्पस कैलोसम',),
 'hypothalamus':('हाइपोथैलेमस',),
 'pituitary gland':('पीयूष ग्रंथि',),
 'pons':('पॉन्स',),
 'cochlea':('कॉक्लिया',),
 'chloroplast':('हरितलवक','haritlavak'),
 'cell membrane':('कोशिका झिल्ली',),
 'oxygen atom':('ऑक्सीजन परमाणु','oxygen parmanu'),
 'carbon atom':('कार्बन परमाणु','carbon parmanu'),
 'hydroxyl group':('हाइड्रॉक्सिल समूह','hydroxyl samooh'),
 'double bond':('द्वि बंध','दोहरा बंध','double bandh'),
 'benzene ring':('बेंजीन वलय',),
 'reactants':('अभिकारक','abhikarak'),
 'products':('उत्पाद','utpaad'),
 'battery':('बैटरी',),
 'resistor r1':('प्रतिरोधक r1','resistor r one'),
 'resistor r2':('प्रतिरोधक r2','resistor r two'),
 'vertex':('शीर्ष','sheersh'),
 'roots':('मूल','शून्यक','mool'),
 'x axis':('x अक्ष','एक्स अक्ष','x aksh'),
 'y axis':('y अक्ष','वाई अक्ष','y aksh'),
 'origin':('मूलबिंदु','moolbindu'),
 'image':('प्रतिबिंब','pratibimb'),
 'smallest element':('सबसे छोटा तत्व','sabse chhota element'),
 'start node':('प्रारंभ नोड',),
 'end node':('अंत नोड',),
}

def canonical_command(text):
    """Return None for ordinary English; never fuzzy-match or infer a target."""
    if not isinstance(text,str) or len(text)>256 or re.search(r'[\x00-\x1f<>;{}]',text):return None
    value=unicodedata.normalize('NFC',text).casefold().strip().rstrip('.!?।').strip()
    if re.fullmatch(r'(?:सभी|सारे|saare|sabhi)\s+(?:हाइलाइट|हाइलाइट्स|highlights?)\s+(?:हटाओ|हटाएँ|hatao)',value):return 'Clear highlights'
    if re.fullmatch(r'(?:चित्र|visual|diagram)\s+(?:रीसेट करो|reset karo)',value):return 'Reset visual'
    value=re.sub(r'^(?:कृपया|please)\s+','',value)
    patterns=(
        ('highlight',r'(.+?)\s*(?:को|ko|पर|par)?\s+(?:हाइलाइट|highlight|सेलेक्ट|select|circle)\s*(?:करो|करें|karo|karein)'),
        ('highlight',r'(.+?)\s+(?:दिखाओ|दिखाएँ|dikhao|dikhaiye)'),
        ('zoom into',r'(.+?)\s*(?:को|ko|पर|par)?\s+(?:ज़ूम|जूम|zoom)\s*(?:करो|करें|karo|karein)'),
        ('explain',r'(.+?)\s*(?:को|ko)?\s+(?:समझाओ|samjhao)'),
        ('remove',r'(.+?)\s*(?:का|ka|से|se)?\s+(?:हाइलाइट|highlight)\s+(?:हटाओ|hatao)'),
        ('highlight',r'(?:हाइलाइट|highlight)\s+(?:करो|karo)\s+(.+)'),
    )
    for action,pattern in patterns:
        match=re.fullmatch(pattern,value)
        if match:
            target=re.sub(r'\s+(?:को|ko|पर|par|का|ka|से|se)$','',match[1].strip())
            parts=re.split(r'\s+(?:और|aur|and)\s+|\s*[,&]\s*',target)
            translated=[]
            reverse={a:english for english,aliases in ALIASES.items() for a in aliases}
            for part in parts:
                if not part:return None
                translated.append(reverse.get(part,part))
            return action+' '+' and '.join(translated)
    # An English verb with a Hindi target is also supported.
    match=re.fullmatch(r'(highlight|show|circle|select|remove|explain|zoom into) (.+)',value)
    if match:
        parts=re.split(r'\s+(?:और|aur|and)\s+|\s*,\s*',match[2])
        reverse={a:english for english,aliases in ALIASES.items() for a in aliases}
        if any(p in reverse for p in parts):return match[1]+' '+' and '.join(reverse.get(p,p) for p in parts)
    return None
