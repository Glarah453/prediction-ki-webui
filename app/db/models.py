from sqlalchemy import (
    Column, Integer, String, Boolean, Float,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="user")
    is_verified = Column(Boolean, default=False)
    verification_code = Column(String, nullable=True) 
    # valores posibles:
    # "user"
    # "admin"
    # "trainer"


class VOC(Base):
    __tablename__ = "vocs"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    smile = Column(String, nullable=False)
    source_pdb = Column(String, nullable=False)
    source_mol2 = Column(String, nullable=False)
    source_pdbqt = Column(String, nullable=False)


class Protein(Base):
    __tablename__ = "proteins"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    sequence = Column(String, nullable=False)
    source_pdb = Column(String, nullable=False)
    source_pdbqt = Column(String, nullable=False)
    # is_new = Column(Boolean, default=False)


class VOCFeatures(Base):
    __tablename__ = "voc_features"

    id = Column(Integer, primary_key=True)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: padelpy_v1_nozeros
    features = Column(JSONB, nullable=False)

    __table_args__ = (
        UniqueConstraint("voc_id", "feature_set", name="uq_voc_feature_set"),
    )

class VOCFeaturesMordred(Base):
    __tablename__ = "voc_features_mordred"

    id = Column(Integer, primary_key=True)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: padelpy_v1_nozeros
    features = Column(JSONB, nullable=False)

    __table_args__ = (
        UniqueConstraint("voc_id", "feature_set", name="uq_voc_feature_mordred_set"),
    )


class ProteinFeatures(Base):
    __tablename__ = "protein_features"

    id = Column(Integer, primary_key=True)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    features = Column(JSONB, nullable=False)

    __table_args__ = (
        UniqueConstraint("protein_id", "feature_set", name="uq_protein_feature_set"),
    )


class SminaTrainingPair(Base):
    __tablename__ = "smina_training_pairs"

    id = Column(Integer, primary_key=True)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    npn = Column(Integer, nullable=True)
    kd = Column(Integer, nullable=True)
    ic50 = Column(Integer, nullable=True)
    affinity = Column(Float, nullable=False)
    feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    features = Column(JSONB, nullable=False)


class TrainingPair(Base):
    __tablename__ = "training_pairs"

    id = Column(Integer, primary_key=True)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    npn = Column(Integer, nullable=True)
    kd = Column(Integer, nullable=True)
    ic50 = Column(Integer, nullable=True)
    affinity = Column(Float, nullable=False)


