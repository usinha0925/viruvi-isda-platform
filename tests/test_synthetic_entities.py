from sqlalchemy import create_engine

from viruvi_isda_generator.models import Base
from viruvi_isda_generator.synthetic_entities import (
    ENTITY_ALIASES,
    ENTITY_SEEDS,
    lei_checksum_valid,
    real_entity_for_synthetic_lei,
    seed_entity_crosswalk,
    synthetic_entity_for_real_lei,
    synthetic_legal_name,
    synthetic_lei_for,
)


def test_synthetic_identifiers_are_deterministic_and_not_valid_leis() -> None:
    for seed in ENTITY_SEEDS:
        synthetic_lei = synthetic_lei_for(seed.real_lei)
        assert synthetic_lei == synthetic_lei_for(seed.real_lei)
        assert len(synthetic_lei) == 20
        assert synthetic_lei.isalnum()
        assert not lei_checksum_valid(synthetic_lei)
        assert lei_checksum_valid(seed.real_lei)


def test_correlated_name_transformations_match_checked_aliases() -> None:
    assert [synthetic_legal_name(seed.real_legal_name) for seed in ENTITY_SEEDS] == [
        "Onyx Ridge Asset Management, Inc.",
        "Rampart Markets Americas LLC",
        "Cedarbridge Bank, National Association",
        "Auric Summit International",
        "Alpine Harbor Credit International",
        "Meridian Financial AG",
    ]
    assert {alias.name_check_status for alias in ENTITY_ALIASES} == {"NO_EXACT_MATCH"}


def test_crosswalk_is_persisted_idempotently_and_resolves_both_directions() -> None:
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        seed_entity_crosswalk(engine)
        seed_entity_crosswalk(engine)

        for alias in ENTITY_ALIASES:
            synthetic = synthetic_entity_for_real_lei(engine, alias.real_lei.lower())
            real = real_entity_for_synthetic_lei(engine, alias.synthetic_lei.lower())

            assert synthetic is not None
            assert synthetic.legal_name == alias.synthetic_legal_name
            assert synthetic.lei == alias.synthetic_lei
            assert real is not None
            assert real.lei == alias.real_lei
            assert real.legal_name == alias.real_legal_name
        assert synthetic_entity_for_real_lei(engine, "00000000000000000000") is None
        assert real_entity_for_synthetic_lei(engine, "00000000000000000000") is None
    finally:
        engine.dispose()
