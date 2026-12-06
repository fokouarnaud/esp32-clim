"""US-H3.11 / US-H3.12 : tables Intervention et GesteJoue (PRD-8.8, modélisation logique des données)."""
import uuid

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from enquetes.models import GesteJoue, Intervention, Manche

pytestmark = pytest.mark.django_db


@pytest.fixture
def manche():
    u = get_user_model().objects.create_user("eleve", email="eleve@exemple.cm", password="givre-capillaire-2026")
    return Manche.objects.create(utilisateur=u, niveau_code="N1", graine=42, defaut_choisi="F1")


def test_une_intervention_a_un_uuid_et_demarre_en_autonome(manche):
    i = Intervention.objects.create(manche=manche)
    assert isinstance(i.id, uuid.UUID)
    assert i.difficulte == "autonome"
    assert i.debut is not None and i.fin is None
    assert i.etoiles is None and i.remise_en_service_ok is None


def test_une_seule_intervention_par_manche(manche):
    Intervention.objects.create(manche=manche)
    with pytest.raises(IntegrityError):
        Intervention.objects.create(manche=manche)


def test_la_manche_retrouve_son_intervention(manche):
    i = Intervention.objects.create(manche=manche, difficulte="guidee")
    assert manche.intervention == i


def test_les_gestes_joues_sont_ranges_par_rang(manche):
    i = Intervention.objects.create(manche=manche)
    GesteJoue.objects.create(intervention=i, rang=2, geste_code="RECUPERER_FLUIDE", accepte=True)
    GesteJoue.objects.create(intervention=i, rang=1, geste_code="RACCORDER_MANIFOLD", accepte=True)
    assert [g.geste_code for g in i.gestes.all()] == ["RACCORDER_MANIFOLD", "RECUPERER_FLUIDE"]
    assert all(g.ts is not None for g in i.gestes.all())


def test_un_rang_ne_sert_qu_une_fois(manche):
    i = Intervention.objects.create(manche=manche)
    GesteJoue.objects.create(intervention=i, rang=1, geste_code="RACCORDER_MANIFOLD", accepte=True)
    with pytest.raises(IntegrityError):
        GesteJoue.objects.create(intervention=i, rang=1, geste_code="RECUPERER_FLUIDE", accepte=False)


def test_supprimer_la_manche_supprime_intervention_et_gestes(manche):
    i = Intervention.objects.create(manche=manche)
    GesteJoue.objects.create(intervention=i, rang=1, geste_code="RACCORDER_MANIFOLD", accepte=True)
    manche.delete()
    assert not Intervention.objects.exists() and not GesteJoue.objects.exists()
