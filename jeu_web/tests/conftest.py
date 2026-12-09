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


@pytest.fixture(autouse=True)
def _jeux_tous_ouverts(settings):
    """G44 : les tests d'un jeu le jouent sans la progression ; test_catalogue_progressif rallume la règle."""
    settings.JEUX_PROGRESSIFS = False
