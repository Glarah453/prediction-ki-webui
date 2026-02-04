from sqlalchemy import (
    Column, Integer, String, Boolean, Float,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from app.db.database import Base


class VOC(Base):
    __tablename__ = "vocs"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    smile = Column(String, nullable=False)


class Protein(Base):
    __tablename__ = "proteins"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    npn = Column(Integer, nullable=True)
    kd = Column(Integer, nullable=True)
    sequence = Column(String, nullable=False)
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

# class SminaFeatures(Base):
#     __tablename__ = "protein_features"
#
#     id = Column(Integer, primary_key=True)
#     protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
#     voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
#     feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
#     features = Column(JSONB, nullable=False)
#
#     __table_args__ = (
#         UniqueConstraint("protein_id", "feature_set", name="uq_protein_feature_set"),
#     )


class SminaTrainingPair(Base):
    __tablename__ = "smina_training_pairs"

    id = Column(Integer, primary_key=True)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    affinity = Column(Float, nullable=False)
    feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    features = Column(JSONB, nullable=False)


class TrainingPair(Base):
    __tablename__ = "training_pairs"

    id = Column(Integer, primary_key=True)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    affinity = Column(Float, nullable=False)


# class TrainingPair2(Base):
#     __tablename__ = "training_pairs2"
#
#     id = Column(Integer, primary_key=True)
#     voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
#     protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
#     affinity = Column(Float, nullable=False)
#     npn = Column(Integer, nullable=True)
#     kd = Column(Integer, nullable=True)



# class Protein(Base):
#     __tablename__ = "proteins"
#
#     id = Column(Integer, primary_key=True)
#     name = Column(String, unique=True, index=True)
#     is_new = Column(Boolean, default=False)
#     sequence_acid = Column(String, unique=True, index=True)
#     source = Column(String)  # padelpy / pypro3 / experimental
#
#
# class VOC(Base):
#     __tablename__ = "vocs"
#
#     id = Column(Integer, primary_key=True)
#     name = Column(String, unique=True, index=True)
#     smile = Column(String, unique=True, index=True)
#     source = Column(String)  # padelpy / pypro3 / experimental


# class DatasetPair(Base):
#     __tablename__ = "dataset_pairs"
#
#     id = Column(Integer, primary_key=True)
#     protein_id = Column(Integer, ForeignKey("proteins.id"))
#     voc_id = Column(Integer, ForeignKey("vocs.id"))
#     ki_log = Column(Float)
#     source = Column(String)  # padelpy / pypro3 / experimental
