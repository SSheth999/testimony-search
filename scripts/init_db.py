import sys
sys.path.insert(0, ".")

from backend.db.connection import engine, Base
from backend.db.models import Congresses, Committees, Witnesses, Hearings, Chunks


def init_database():
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Done! Tables created:")
    for table in Base.metadata.tables:
        print(f"  - {table}")


def seed_congresses():
    from backend.db.connection import SessionLocal
    
    db = SessionLocal()
    
    if db.query(Congresses).first():
        print("Congresses already seeded, skipping...")
        db.close()
        return
    
    congresses = [
        Congresses(number=118, start_year=2023, end_year=2024),
        Congresses(number=117, start_year=2021, end_year=2022),
        Congresses(number=116, start_year=2019, end_year=2020),
    ]
    
    db.add_all(congresses)
    db.commit()
    print("Seeded congress data")
    db.close()


def seed_committees():
    from backend.db.connection import SessionLocal
    
    db = SessionLocal()
    
    if db.query(Committees).first():
        print("Committees already seeded, skipping...")
        db.close()
        return
    
    committees = [
        Committees(name="Senate Judiciary Committee", chamber="Senate", code="SJUD"),
        Committees(name="House Judiciary Committee", chamber="House", code="HJUD"),
        Committees(name="Senate Banking Committee", chamber="Senate", code="SBNK"),
        Committees(name="House Financial Services Committee", chamber="House", code="HFIN"),
        Committees(name="Senate Commerce Committee", chamber="Senate", code="SCOM"),
        Committees(name="House Energy and Commerce Committee", chamber="House", code="HENG"),
    ]
    
    db.add_all(committees)
    db.commit()
    print("Seeded committee data")
    db.close()


if __name__ == "__main__":
    init_database()
    seed_congresses()
    seed_committees()
    print("\nDatabase initialization complete!")