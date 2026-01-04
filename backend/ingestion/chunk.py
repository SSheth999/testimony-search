import sys
sys.path.insert(0, ".")

from langchain_text_splitters import RecursiveCharacterTextSplitter
from tqdm import tqdm

from backend.db.connection import SessionLocal
from backend.db.models import Hearings, Chunks
from backend.ingestion.parse import parse_hearing


def chunk_segments(segments, chunk_size=500, chunk_overlap=50):
    if not segments:
        return []
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    chunks = []
    
    for segment in segments:
        if not isinstance(segment, dict):
            continue
        
        text = segment.get('text', '')
        speaker = segment.get('speaker', 'Unknown')
        role = segment.get('role', 'other')
        
        if not text:
            continue
        
        if len(text) <= chunk_size:
            chunks.append({
                'speaker': speaker,
                'role': role,
                'text': text
            })
        else:
            split_texts = splitter.split_text(text)
            for split_text in split_texts:
                chunks.append({
                    'speaker': speaker,
                    'role': role,
                    'text': split_text
                })
    
    return chunks


def process_hearing(hearing, db):
    segments = parse_hearing(hearing)
    
    if not segments:
        return 0
    
    chunks = chunk_segments(segments)
    
    if not chunks:
        return 0
    
    for i, chunk in enumerate(chunks):
        new_chunk = Chunks(
            hearing_id=hearing.id,
            speaker_name=chunk['speaker'],
            speaker_role=chunk['role'],
            chunk_index=i,
            text=chunk['text'],
            token_count=len(chunk['text'].split())
        )
        db.add(new_chunk)
    
    return len(chunks)


def process_all_hearings():
    db = SessionLocal()
    
    hearings = db.query(Hearings).filter(Hearings.raw_html != None).all()
    
    hearings_with_chunks = db.query(Chunks.hearing_id).distinct().all()
    hearings_with_chunks = {h[0] for h in hearings_with_chunks}
    
    hearings_to_process = [h for h in hearings if h.id not in hearings_with_chunks]
    
    print(f"Processing {len(hearings_to_process)} hearings...")
    
    total_chunks = 0
    errors = 0
    
    for hearing in tqdm(hearings_to_process):
        try:
            num_chunks = process_hearing(hearing, db)
            total_chunks += num_chunks
            db.commit()
        except Exception as e:
            errors += 1
            db.rollback()
    
    db.close()
    print(f"Done! Created {total_chunks} chunks. Errors: {errors}")


if __name__ == "__main__":
    process_all_hearings()