from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from app.db.session import Base
from app.db.models.base_mixin import UUIDMixin, TimestampMixin


class BioavailabilityStudy(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "bioavailability_studies"

    study_title = Column(String(255), nullable=False)
    authors = Column(String(255), nullable=False)
    publication_year = Column(Integer, nullable=False)
    journal_or_publisher = Column(String(255), nullable=False)
    doi_or_url = Column(String(255), nullable=True)
    evidence_type = Column(String(64), nullable=False)  # human_trial, stable_isotope, in_vitro, systematic_review
    study_population = Column(String(128), nullable=False)
    nutrient_studied = Column(String(64), nullable=False)
    enhancer_or_inhibitor = Column(String(32), nullable=False)  # enhancer, inhibitor, baseline
    reported_absorption_range = Column(String(64), nullable=False)
    key_findings = Column(Text, nullable=False)
    methodological_limitations = Column(Text, nullable=False)
    data_quality_status = Column(String(64), default="VERIFIED_PRIMARY", nullable=False)


class FoodFortificationStandard(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "food_fortification_standards"

    food_vehicle = Column(String(64), nullable=False, index=True)
    regulation_reference = Column(String(128), nullable=False)
    nutrient = Column(String(64), nullable=False, index=True)
    fortificant_compound = Column(String(128), nullable=False)
    minimum_level = Column(Numeric(10, 2), nullable=False)
    maximum_level = Column(Numeric(10, 2), nullable=False)
    unit = Column(String(32), nullable=False)
    status = Column(String(64), default="MANDATORY_OR_VOLUNTARY_GAZETTE", nullable=False)


class ValidationProtocol(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "validation_protocols"

    test_type = Column(String(64), nullable=False, index=True)  # nutrient_assay, microbial_safety, sensory_evaluation, shelf_life_stability
    formulation_id = Column(UUID(as_uuid=True), ForeignKey("product_formulations.id", ondelete="CASCADE"), nullable=True)
    sample_batch_id = Column(String(64), nullable=True)
    testing_facility = Column(String(255), nullable=True)
    test_date = Column(Date, nullable=True)
    protocol_standard = Column(String(128), nullable=False)
    parameters_tested = Column(JSONB, default=dict, nullable=False)
    hedonic_scale_scores = Column(JSONB, nullable=True)
    shelf_life_days_accelerated = Column(Integer, nullable=True)
    water_activity_aw = Column(Numeric(4, 3), nullable=True)
    approval_status = Column(String(64), default="PENDING_LAB_SUBMISSION", nullable=False)
    notes = Column(Text, nullable=True)

