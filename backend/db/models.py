from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, 
    ForeignKey, Table
)
from sqlalchemy.orm import relationship
from backend.db.connection import Base


hearing_witnesses = Table(
    "hearing_witnesses",
    Base.metadata,
    Column("hearing_id", Integer, ForeignKey("hearings.id"), primary_key=True),
    Column("witness_id", Integer, ForeignKey("witnesses.id"), primary_key=True)
)


class Congresses(Base):
    __tablename__ = "congresses"
    id = Column(Integer, primary_key=True, index=True)
    number = Column(Integer, index=True, nullable=False)
    start_year = Column(Integer, index=True, nullable=False)
    end_year = Column(Integer, index=True, nullable=False)


class Committees(Base):
    __tablename__ = "committees"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    chamber = Column(String, index=True, nullable=False)
    code = Column(String, index=True, nullable=False, unique=True)


class Witnesses(Base):
    __tablename__ = "witnesses"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    title = Column(String, nullable=True)
    organization = Column(String, nullable=True)


class Hearings(Base):
    __tablename__ = "hearings"
    id = Column(Integer, primary_key=True, index=True)
    govinfo_id = Column(String, nullable=False, index=True, unique=True)
    title = Column(Text, nullable=False)
    date = Column(Date, nullable=True)
    congress_id = Column(Integer, ForeignKey("congresses.id"), nullable=True)
    committee_id = Column(Integer, ForeignKey("committees.id"), nullable=True)
    chamber = Column(String, nullable=True)
    govinfo_url = Column(Text, nullable=True)
    raw_html = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Chunks(Base):
    __tablename__ = "chunks"
    id = Column(Integer, primary_key=True, index=True)
    hearing_id = Column(Integer, ForeignKey("hearings.id"), index=True, nullable=False)
    speaker_name = Column(String, nullable=True)
    speaker_role = Column(String, nullable=True)
    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=True)
    pinecone_id = Column(String, unique=True, nullable=True)
    embedded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)