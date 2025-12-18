from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey
from app.db.database import Base

class Protein(Base):
    __tablename__ = "proteins"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    is_new = Column(Boolean, default=False)
    sequence_acid = Column(String, unique=True, index=True)
    source = Column(String)  # padelpy / pypro3 / experimental


class VOC(Base):
    __tablename__ = "vocs"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    smile = Column(String, unique=True, index=True)
    source = Column(String)  # padelpy / pypro3 / experimental


class DatasetPair(Base):
    __tablename__ = "dataset_pairs"

    id = Column(Integer, primary_key=True)
    protein_id = Column(Integer, ForeignKey("proteins.id"))
    voc_id = Column(Integer, ForeignKey("vocs.id"))
    ki_log = Column(Float)
    source = Column(String)  # padelpy / pypro3 / experimental
