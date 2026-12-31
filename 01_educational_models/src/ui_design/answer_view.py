"""Concise presentation from validated optical facts; original answers stay intact."""
def learning_view(answer):
    if not answer.get('visual_validation',{}).get('valid'):return answer
    from visual_learning.specs import VisualSpec
    try:
        spec=VisualSpec.from_json(answer.get('visual_reference',{})['spec'])
        if spec.kind!='ray_optics':return answer
        from visual_learning.ray_optics import solve,FAMILIES
        d=spec.data;f=solve(d);lens='lens' in d['family']
        concept=FAMILIES[d['family']][0]+(' bends light to form an image.' if lens else ' reflects light to form an image.')
        if f['image_at_infinity']:
            final='The image is at infinity: the outgoing rays are parallel, so they do not meet at a finite distance.'
        else:
            final=(f"**Position:** {f['position']}, {f['side']}.\n\n"
                   f"**Image:** {f['nature']}, {f['orientation']}, {f['size']}.")
            if not any(k in d['illustrative'] for k in ('focal_length','object_distance')) and not f['object_at_infinity']:
                final+=f"\n\n**Image distance:** {f['image_distance']:.8g} cm. **Magnification:** {f['magnification']:.8g}."
        if d['illustrative']:final+='\n\nThe diagram uses illustrative values, not additional measurements supplied in your question.'
        # Full steps, sign convention and original numerical example remain in
        # the original English calculation, never substituted in verification.
        return dict(answer,concept=concept,final_answer=final,steps=[],
                    uncertainty=answer.get('uncertainty',''),student_summary=True)
    except (KeyError,ValueError,TypeError):return answer


def optical_hindi(answer, source):
    """Curated labels for computed optical facts, never a general translation.

    Unknown facts, uncertain drafts or extra reference material keep the normal
    guarded translation path. Numerical/citation signatures must still match.
    """
    short=learning_view(answer)
    if not short.get('student_summary') or answer.get('status')!='ok':return None
    if any(answer.get(k) for k in ('reference_notes','verified_reference','rejected_draft')):return None
    from visual_learning.specs import VisualSpec
    from visual_learning.ray_optics import solve
    from multilingual.text import signature
    d=VisualSpec.from_json(answer['visual_reference']['spec']).data;f=solve(d)
    names={'convex_lens':'उत्तल लेंस','concave_lens':'अवतल लेंस','concave_mirror':'अवतल दर्पण','convex_mirror':'उत्तल दर्पण'}
    positions={'at F':'F पर','at 2F':'2F पर','between F and 2F':'F और 2F के बीच','beyond 2F':'2F से परे',
               'between F and the optical element':'F और लेंस या दर्पण के बीच','behind the mirror':'दर्पण के पीछे'}
    sides={'opposite side of the lens':'लेंस की दूसरी ओर','object side of the lens':'लेंस की उसी ओर जहाँ वस्तु है',
           'in front of the mirror':'दर्पण के सामने','behind the mirror':'दर्पण के पीछे'}
    nature={'real':'वास्तविक','virtual':'आभासी'}
    direction={'inverted':'उल्टा','upright':'सीधा','point-image limit':'बिंदु-जैसा प्रतिबिंब (point-image limit)'}
    size={'diminished':'छोटा','enlarged':'बड़ा','same size':'वस्तु के समान आकार का','highly diminished point-image limit':'बहुत छोटा, बिंदु-जैसा (point-image limit)'}
    intro=names[d['family']]+(' प्रकाश को मोड़कर प्रतिबिंब बनाता है।' if 'lens' in d['family'] else ' प्रकाश को परावर्तित करके प्रतिबिंब बनाता है।')
    if f['image_at_infinity']:
        final='प्रतिबिंब अनंत पर है। निकलने वाली किरणें समानांतर हैं, इसलिए वे किसी सीमित दूरी पर नहीं मिलतीं।'
    else:
        try:
            final=(f"**स्थान:** {positions[f['position']]}, {sides[f['side']]}।\n\n"
                   f"**प्रकृति:** {nature[f['nature']]}। **दिशा:** {direction[f['orientation']]}। **आकार:** {size[f['size']]}।")
        except KeyError:return None
        if not any(k in d['illustrative'] for k in ('focal_length','object_distance')) and not f['object_at_infinity']:
            final+=f"\n\n**प्रतिबिंब दूरी:** {f['image_distance']:.8g} cm. **आवर्धन:** {f['magnification']:.8g}."
    if d['illustrative']:final+='\n\nचित्र के उदाहरणात्मक मान आपकी ओर से दिए गए अतिरिक्त माप नहीं हैं।'
    text='### समझें\n\n'+intro+'\n\n### मुख्य उत्तर\n\n'+final+'\n\nयह आदर्श प्रकाशिकी मॉडल पर आधारित है। मूल गणना और उसकी सीमाएँ नीचे उपलब्ध हैं।'
    if signature(source)!=signature(text):return None
    return dict(text=text,target='hi',seconds=0.,verified=False,method='curated Hindi optical labels from validated calculations')


def explanation_source(answer):
    """Omit the empty steps heading when the concise view has no worked steps."""
    from answer_quality import answer_markdown
    view=learning_view(answer)
    text=answer_markdown(view)
    if not view.get('steps'):text=text.replace('### Step-by-step solution\n\n\n\n','',1)
    return text
