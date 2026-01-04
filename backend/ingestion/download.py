import sys
sys.path.insert(0, ".")

import os
import requests
import urllib.parse
from dotenv import load_dotenv
from tqdm import tqdm
import time

from backend.db.connection import SessionLocal
from backend.db.models import Hearings, Congresses

load_dotenv()

GOVINFO_API_KEY = os.getenv("GOVINFO_API_KEY")


def fetch_collection(start_date, page_size=100):
    """Fetch hearings directly from API"""
    base_url = "https://api.govinfo.gov/collections/CHRG"
    offset_mark = "*"
    
    while True:
        url = f"{base_url}/{start_date}?offsetMark={offset_mark}&pageSize={page_size}&api_key={GOVINFO_API_KEY}"
        response = requests.get(url, timeout=30)
        
        if response.status_code != 200:
            break
            
        data = response.json()
        packages = data.get("packages", [])
        
        if not packages:
            break
            
        for pkg in packages:
            yield pkg
        
        next_page = data.get("nextPage")
        if not next_page:
            break
        
        parsed = urllib.parse.urlparse(next_page)
        params = urllib.parse.parse_qs(parsed.query)
        offset_mark = params.get("offsetMark", [""])[0]
        
        if not offset_mark:
            break


def fetch_html(package_id):
    """Fetch the HTML transcript for a hearing"""
    url = f"https://api.govinfo.gov/packages/{package_id}/htm?api_key={GOVINFO_API_KEY}"
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            return response.text
        return None
    except Exception as e:
        print(f"Error fetching {package_id}: {e}")
        return None


def download_hearings(start_date="2023-01-01T00:00:00Z", limit=500):
    """Download congressional hearings metadata"""
    
    db = SessionLocal()
    
    print(f"Fetching hearings from {start_date}...")
    
    count = 0
    skipped = 0
    
    for hearing in tqdm(fetch_collection(start_date)):
        if count >= limit:
            break
        
        package_id = hearing.get("packageId")
        title = hearing.get("title")
        
        if not title or not package_id:
            skipped += 1
            continue
        
        existing = db.query(Hearings).filter(
            Hearings.govinfo_id == package_id
        ).first()
        
        if existing:
            continue
        
        chamber = None
        if "hhrg" in package_id.lower():
            chamber = "House"
        elif "shrg" in package_id.lower():
            chamber = "Senate"
        
        try:
            congress_num = int(package_id.split("-")[1][:3])
            congress = db.query(Congresses).filter(Congresses.number == congress_num).first()
        except:
            congress = None
        
        new_hearing = Hearings(
            govinfo_id=package_id,
            title=title,
            date=hearing.get("dateIssued"),
            chamber=chamber,
            congress_id=congress.id if congress else None,
            govinfo_url=hearing.get("packageLink"),
        )
        
        db.add(new_hearing)
        count += 1
        
        if count % 25 == 0:
            db.commit()
            print(f"Saved {count} hearings...")
    
    db.commit()
    db.close()
    print(f"Done! Downloaded {count} hearings, skipped {skipped}.")


def fetch_transcripts(limit=None):
    """Fetch HTML transcripts for hearings that don't have them"""
    
    db = SessionLocal()
    
    query = db.query(Hearings).filter(Hearings.raw_html == None)
    if limit:
        query = query.limit(limit)
    
    hearings = query.all()
    
    print(f"Fetching transcripts for {len(hearings)} hearings...")
    
    for hearing in tqdm(hearings):
        html = fetch_html(hearing.govinfo_id)
        
        if html:
            hearing.raw_html = html
            db.commit()
        
        time.sleep(0.3)
    
    db.close()
    print("Done fetching transcripts!")


if __name__ == "__main__":
    download_hearings(start_date="2023-01-01T00:00:00Z", limit=500)
    fetch_transcripts()