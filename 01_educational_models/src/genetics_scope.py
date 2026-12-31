"""Applicability boundary for a single-offspring Mendelian reference."""
import re

def single_offspring_scope(question):
    q=question.casefold()
    probability=bool(re.search(r'probab|chance|likelihood',q))
    if probability and re.search(r'\bat least\b|\bat most\b|\bexactly\b|\bboth\b|\bnone\b|\bconditional\b|\bgiven that\b',q):return False
    count=r'(?:two|three|four|five|six|seven|eight|nine|ten|[2-9]|[1-9]\d{1,4})'
    group=bool(re.search(r'\b'+count+r'\s+(?:independent\s+)?(?:offspring|children|progeny|seeds?|plants?)\b',q))
    if group and (probability or re.search(r'\bhow many\b|\bnumber of\b|\bcount\b|\bout of\b',q)):return False
    if re.search(r'\bgiven that\b|\bconditional on\b',q):return False
    return True
