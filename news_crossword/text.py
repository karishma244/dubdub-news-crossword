"""Conservative English sentence segmentation for source-grounded clue contexts."""
import re

_DOT='\ue000'
_ABBREVIATIONS=re.compile(r'\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|No|vs|etc)\.',re.I)

def split_sentences(text):
    """Keep initials, abbreviations and decimal points inside their sentences."""
    protected=_ABBREVIATIONS.sub(lambda m:m.group().replace('.',_DOT),text)
    protected=re.sub(r'\b(?:[A-Za-z]\.){2,}',lambda m:m.group().replace('.',_DOT),protected)
    protected=re.sub(r'\b[A-Z]\.(?=\s+[A-Z][a-z])',lambda m:m.group().replace('.',_DOT),protected)
    protected=re.sub(r'(?<=\d)\.(?=\d)',_DOT,protected)
    parts=re.split(r'(?<=[.!?])\s+|(?<=[.!?]["”’\'])\s+',protected)
    return [part.replace(_DOT,'.').strip() for part in parts if part.strip()]
