import sys
sys.path.insert(0, ".")

import re
from bs4 import BeautifulSoup
from backend.db.connection import SessionLocal
from backend.db.models import Hearings


def extract_text_from_html(html):
    if not html:
        return None
    soup = BeautifulSoup(html, "lxml")
    pre = soup.find("pre")
    if pre:
        return pre.get_text()
    return None


def parse_speakers(text):
    if not text:
        return []
    
    pattern = r'\n\s{4}(The Chairman|The Chairwoman|Senator \w+|Mr\. \w+|Ms\. \w+|Mrs\. \w+|Dr\. \w+|Chairman \w+|Chairwoman \w+|Representative \w+)\.'
    
    segments = []
    matches = list(re.finditer(pattern, text))
    
    for i, match in enumerate(matches):
        speaker = match.group(1)
        start_of_speech = match.end()

        if i + 1 < len(matches):
            end = matches[i + 1].start()
        else:
            end = len(text)
        
        speech = text[start_of_speech:end]
        speech = re.sub(r'\s+', ' ', speech)
        speech = speech.strip()
        
        if speech and len(speech) > 50:
            segments.append({
                "speaker": speaker,
                "text": speech,
            })
    
    return segments


def get_speaker_role(speaker):
    speaker_lower = speaker.lower().strip()
    
    if 'chairman' in speaker_lower or 'chairwoman' in speaker_lower:
        return 'chair'
    if 'senator' in speaker_lower:
        return 'senator'
    if 'representative' in speaker_lower:
        return 'representative'
    if any(x in speaker_lower for x in ['mr.', 'ms.', 'mrs.', 'dr.']):
        return 'witness'
    return 'other'


def parse_hearing(hearing):
    if not hearing or not hearing.raw_html:
        return []
    
    text = extract_text_from_html(hearing.raw_html)
    
    if not text:
        return []
    
    segments = parse_speakers(text)
    
    for segment in segments:
        segment['role'] = get_speaker_role(segment['speaker'])
    
    return segments


if __name__ == "__main__":
    db = SessionLocal()
    
    hearing = db.query(Hearings).filter(Hearings.raw_html != None).first()
    
    print(f"Parsing: {hearing.title}")
    print("-" * 50)
    
    segments = parse_hearing(hearing)
    
    print(f"Found {len(segments)} speaker segments")
    print()
    
    for seg in segments[:5]:
        print(f"[{seg['role'].upper()}] {seg['speaker']}:")
        print(f"{seg['text'][:200]}...")
        print()
    
    db.close()