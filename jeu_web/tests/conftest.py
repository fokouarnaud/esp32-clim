"""Fixtures communes : données du jeu lues dans jeu_web/donnees (source unique, générée depuis le firmware)."""
import pytest

from enquetes import donnees


@pytest.fixture(scope="session")
def catalogue():
    return donnees.catalogue()


@pytest.fixture(scope="session")
def regles():
    return donnees.regles()


@pytest.fixture(scope="session")
def jeu_series():
    return donnees.series()
