from sqlalchemy import (
    Column, Integer, String, Boolean, Float,
    ForeignKey, UniqueConstraint, DateTime, CheckConstraint, Enum, Text,
)
from sqlalchemy.orm import relationship, DeclarativeBase
from sqlalchemy.dialects.postgresql import JSONB
from app.db.database import Base
from datetime import datetime
import pytz
import enum

chile_tz = pytz.timezone('America/Santiago')


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    # username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    photo_url = Column(String, nullable=False)
    # country = Column(String, nullable=False)
    # institute = Column(String, nullable=False)
    role = Column(String, default="user")
    is_verified = Column(Boolean, default=False)
    verification_code = Column(String, nullable=True) 
    code_expires_at  = Column(DateTime, nullable=True)  # ← nuevo
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)

    __table_args__ = (
        # CheckConstraint(role.in_(['user', 'trainer', 'admin']), name='check_roles_values'),
        CheckConstraint(role.in_(['user', 'admin']), name='check_roles_values'),
    )
    # valores posibles:
    # "user"
    # "admin"
    # "trainer"
    

class Sessions(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # access_token = Column(String, nullable=False)
    status = Column(String, default="activa")
    login_session = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    logout_session = Column(DateTime, nullable=True)

    # __table_args__ = (
    #     CheckConstraint(status.in_(['active', 'closed']), name='check_status_values'),
    # )
    # valores posibles:

class NewsCategory(str, enum.Enum):
    FONDECYT   = "fondecyt"
    LABORATORY = "laboratorio"
    GENERAL    = "general"
    AWARD      = "reconocimiento"
 
 
class News(Base):
    """Artículo de noticias institucional."""
 
    __tablename__ = "news"
 
    id  = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    slug = Column(String(280), unique=True, nullable=False, index=True)
    summary = Column(String(500), nullable=True)     # bajada corta
    body = Column(Text, nullable=False)            # HTML o Markdown
    category = Column(Enum(NewsCategory), default=NewsCategory.GENERAL, nullable=False)
    cover_image = Column(String(512), nullable=True)     # URL de imagen de portada
    is_published = Column(Boolean, default=False, nullable=False)
    is_featured  = Column(Boolean, default=False, nullable=False)  # aparece en destacados
    created_at  = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    updated_at = Column(DateTime, default=datetime.now(chile_tz), onupdate=datetime.now(chile_tz))
    published_at = Column(DateTime, nullable=True)
 
    # Relación con el autor (usuario admin)
    author_id   = Column(Integer, ForeignKey("users.id"), nullable=False)
    # author = relationship("User", back_populates="news")


# class ChangeDataModel(Base):
#     __tablename__ = "change_data_models"
#
#     id = Column(Integer, primary_key=True, index=True)
#     user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
#     model_name = Column(String, default="-")
#     # kd_npn = Column(String, default="-")
#     column_name = Column(String, default="-")
#     old_value = Column(Float, nullable=True)
#     new_value = Column(Float, nullable=True)
#     date_edit = Column(DateTime, nullable=True)
#     # is_new = Column(Boolean, default=False)    


class ChangeDataProtein(Base):
    # __tablename__ = "change_data_protein"
    __tablename__ = "change_data_proteins"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    # kd_npn = Column(String, default="-")
    column_name = Column(String, default="-")
    old_value = Column(Float, nullable=True)
    new_value = Column(Float, nullable=True)
    date_edit = Column(DateTime, nullable=True)
    # is_new = Column(Boolean, default=False)


class ChangeDataVOC(Base):
    __tablename__ = "change_data_vocs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    column_name = Column(String, default="-")
    old_value = Column(Float, nullable=True)
    new_value = Column(Float, nullable=True)
    date_edit = Column(DateTime, nullable=True)
    # is_new = Column(Boolean, default=False)
    
    # __table_args__ = (
    #     CheckConstraint(npn.in_(['-', 'Yes']), name='check_npn_values'),
    #     CheckConstraint(kd_npn.in_(['-', 'Yes']), name='check_kd_npn_values'),
    #     CheckConstraint(ic50.in_(['-', 'Yes']), name='check_ic50_values'),
    #     CheckConstraint(affinity.in_(['-', 'Yes']), name='check_affinity_values'),
    # )


    
class ChangeDataTrainingPairs(Base):
    __tablename__ = "change_data_training_pairs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    training_pair_id = Column(Integer, ForeignKey("training_pairs.id"), nullable=False)
    column_name = Column(String, default="-")
    old_value = Column(Float, nullable=True)
    new_value = Column(Float, nullable=True)
    date_edit = Column(DateTime, nullable=True)
    # is_new = Column(Boolean, default=False)
    
    # __table_args__ = (
    #     CheckConstraint(column_name.in_(['-', 'Yes']), name='check_column_name_values'),
    #     CheckConstraint(ic50.in_(['-', 'Yes']), name='check_ic50_values'),
    #     CheckConstraint(affinity.in_(['-', 'Yes']), name='check_affinity_values'),
    # )



class VOC(Base):
    __tablename__ = "vocs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    name = Column(String, unique=True, index=True)
    smile = Column(String, nullable=False)
    obps = Column(Integer, nullable=True)
    molecular_formula = Column(String, nullable=True)
    source_pdb = Column(String, nullable=False)
    source_mol2 = Column(String, nullable=False)
    source_pdbqt = Column(String, nullable=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)



class VOCiOBPdb(Base):
    __tablename__ = "vocs_iobpdb"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    name = Column(String, unique=True, index=True)
    smile = Column(String, nullable=False)
    cas_number = Column(String, nullable=False)
    obps = Column(Integer, nullable=False)
    molecular_formula = Column(String, nullable=False)
    dated_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)



class Protein(Base):
    __tablename__ = "proteins"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    name = Column(String, unique=True, index=True)
    # kd_npn = Column(Float, nullable=True)
    sequence = Column(String, nullable=False)
    binding_protein_type = Column(String, nullable=True)
    source_paper = Column(String, nullable=True)
    binding_assay = Column(String, nullable=True)
    binding_value_units = Column(String, nullable=True)
    species = Column(String, nullable=True)
    aa_sequence_signal_peptide = Column(String, nullable=True)
    cystine_count = Column(Integer, nullable=True)
    assession_number_id = Column(String, nullable=True)
    unitprot_id = Column(String, nullable=True)
    source_pdb = Column(String, nullable=False)
    source_pdbqt = Column(String, nullable=False)
    is_new = Column(Boolean, default=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)


class VOCFeatures(Base):
    __tablename__ = "voc_features"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: padelpy_v1_nozeros
    features = Column(JSONB, nullable=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("voc_id", "feature_set", name="uq_voc_feature_set"),
    )

class VOCFeaturesMordred(Base):
    __tablename__ = "voc_features_mordred"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: padelpy_v1_nozeros
    features = Column(JSONB, nullable=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("voc_id", "feature_set", name="uq_voc_feature_mordred_set"),
    )


class ProteinFeatures(Base):
    __tablename__ = "protein_features"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    features = Column(JSONB, nullable=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("protein_id", "feature_set", name="uq_protein_feature_set"),
    )


class TrainingPair(Base):
    __tablename__ = "training_pairs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    # npn_concentration = Column(Float, nullable=True)
    ic50 = Column(Float, nullable=True)
    affinity = Column(Float, nullable=False)
    version_set = Column(String, default="v1", nullable=False)  # ej: pypro3_v1_nozeros
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)


class SminaTrainingPair(Base):
    __tablename__ = "smina_training_pairs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), default=1, nullable=False)
    training_pair_id = Column(Integer, ForeignKey("training_pairs.id"), nullable=False)
    voc_id = Column(Integer, ForeignKey("vocs.id"), nullable=False)
    protein_id = Column(Integer, ForeignKey("proteins.id"), nullable=False)
    feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    features = Column(JSONB, nullable=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)



class SminaDescriptorsPair(Base):
    __tablename__ = "smina_descriptors_pairs"

    id = Column(Integer, primary_key=True)
    voc_name = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    protein_name = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    feature_set = Column(String, nullable=False)  # ej: pypro3_v1_nozeros
    features = Column(JSONB, nullable=False)
    created_it = Column(DateTime, default=datetime.now(chile_tz), nullable=False)
    last_edit = Column(DateTime, nullable=True)





