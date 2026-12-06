"""Tests de l'extraction des données du jeu depuis le firmware et la simulation (US-H3.1)."""
import json
import tempfile
import unittest
from pathlib import Path

import extraire_catalogue as ex

DEPOT = Path(__file__).resolve().parents[3]

MATRICE_CPP = """
const Tendance kMatrice[NB_DEFAUTS][NB_GRANDEURS] = {
    /* F1 manque fluide    */ {B, B, H, B, B, H, B, N, H, N},
    /* F2 surcharge        */ {H, H, B, H, H, B, H, N, X, N},
};
"""

CATALOGUE_CPP = """
const Defaut kCatalogue[NB_DEFAUTS] = {
    {CodeDefaut::F1, "F1", "Manque de fluide / fuite", Gravite::ALERTE, false,
     "Fuite sur raccord.",
     "Froid insuffisant.",
     "Rechercher la fuite (detecteur, eau savonneuse), reparer, tirer au vide."},
    {CodeDefaut::F9, "F9", "Sous-tension", Gravite::CRITIQUE, false,
     "Reseau instable.", "Arret du froid.", "Verifier la tension."},
};
"""

EN_TETE = ("# cf-ddf csv v1\r\nt_s;ts_iso;mode;cmp_on;T_REF;T_LIQ;T_EVI;T_ASP;T_AMB;T_ACO;HR_LOC;P_HP;P_BP;"
           "I_CMP;I_VEV;U_SEC;PORTE;DEGIV;TSAT_EV;TSAT_CD;SH;SC;APP_CD;DT_REF;defaut_actif;etiquette;"
           "qualite_flags\r\n\r\n")


def ligne(t, mode, defaut="", p_bp="1.00", flags="OOOOOOOOOOOOOO", sh="8.00"):
    tsat_ev = "" if p_bp == "" else "-30.00"
    sh_txt = "" if p_bp == "" else sh
    return (f"{t};x;{mode};1;87.0;38.0;-29.0;-22.0;-18.0;30.0;60.0;18.0;{p_bp};3.00;0.30;220.0;0;0;"
            f"{tsat_ev};42.00;{sh_txt};4.00;12.00;45.00;{defaut};;{flags}\r\n\r\n")


class TestMatrice(unittest.TestCase):
    def test_lit_les_lignes_de_kMatrice_dans_l_ordre_des_grandeurs(self):
        m = ex.extraire_matrice(MATRICE_CPP)
        self.assertEqual(m["F1"], {"BP": "B", "HP": "B", "SH": "H", "SC": "B", "APP_CD": "B",
                                   "DT_REF": "H", "I_CMP": "B", "I_VEV": "N", "T_AMB": "H", "U_SEC": "N"})
        self.assertEqual(m["F2"]["T_AMB"], "X")

    def test_refuse_une_ligne_de_longueur_fausse(self):
        with self.assertRaises(ValueError):
            ex.extraire_matrice("kMatrice[NB_DEFAUTS][NB_GRANDEURS] = {\n /* F1 */ {B, B, H},\n};")

    def test_la_vraie_matrice_firmware_a_10_lignes_et_F6_conforme(self):
        texte = (DEPOT / ex.CHEMIN_MATRICE).read_text(encoding="utf-8")
        m = ex.extraire_matrice(texte)
        self.assertEqual(len(m), 10)
        self.assertEqual(m["F6"]["SC"], "H")
        self.assertEqual(m["F6"]["HP"], "X")
        self.assertTrue(all(t == "X" for t in m["F10"].values()))


class TestConstantesMoteur(unittest.TestCase):
    def test_lit_les_planchers_de_la_matrice_dans_l_ordre_des_grandeurs(self):
        texte = (DEPOT / ex.CHEMIN_MATRICE).read_text(encoding="utf-8")
        p = ex.extraire_planchers(texte)
        self.assertEqual(list(p), list(ex.GRANDEURS))
        self.assertEqual(p["I_CMP"], 0.05)
        self.assertEqual(p["DT_REF"], 2.0)
        self.assertEqual(p["U_SEC"], 5.0)

    def test_lit_une_constante_float_d_un_en_tete(self):
        texte = "struct P {\n  float kSigma = 3.0f;\n  float seuilScore = 0.85f;\n};"
        self.assertEqual(ex.extraire_float(texte, "kSigma"), 3.0)
        self.assertEqual(ex.extraire_float(texte, "seuilScore"), 0.85)

    def test_une_constante_absente_leve_une_erreur(self):
        with self.assertRaises(ValueError):
            ex.extraire_float("float a = 1.0f;", "kSigma")


class TestCatalogue(unittest.TestCase):
    def test_lit_code_libelle_gravite_et_textes(self):
        c = ex.extraire_catalogue_cpp(CATALOGUE_CPP)
        self.assertEqual([d["code"] for d in c], ["F1", "F9"])
        self.assertEqual(c[0]["libelle"], "Manque de fluide / fuite")
        self.assertEqual(c[0]["gravite"], "alerte")
        self.assertEqual(c[1]["gravite"], "critique")
        self.assertEqual(c[0]["causes"], "Fuite sur raccord.")

    def test_decoupe_l_action_en_etapes_comme_depannage_cpp(self):
        self.assertEqual(
            ex.decouper_actions("Rechercher la fuite (detecteur, eau savonneuse), reparer, tirer au vide."),
            ["Rechercher la fuite (detecteur, eau savonneuse)", "Reparer", "Tirer au vide"])

    def test_ne_coupe_pas_un_point_entre_parentheses(self):
        # US-H3.11 CA2 : la ponctuation entre parenthèses appartient à l'étape.
        self.assertEqual(ex.decouper_actions("Mesurer (env. 2 bar), recharger."),
                         ["Mesurer (env. 2 bar)", "Recharger"])

    def test_ecarte_les_morceaux_de_3_caracteres_ou_moins(self):
        self.assertEqual(ex.decouper_actions("Ok, verifier la tension."), ["Verifier la tension"])


class TestSeries(unittest.TestCase):
    def _fichier(self, contenu):
        d = tempfile.mkdtemp()
        p = Path(d) / "scenario_1.csv"
        p.write_bytes(contenu.encode("utf-8"))
        return p

    def test_garde_la_fenetre_du_defaut_confirme_et_ecarte_le_demarrage(self):
        p = self._fichier(EN_TETE + ligne(0, "demarrage") + ligne(10, "normal") + ligne(20, "normal", "F1"))
        s = ex.lire_serie(p, "F1")
        self.assertEqual([e["t"] for e in s["echantillons"]], [20])

    def test_normal_garde_tout_le_regime_normal(self):
        p = self._fichier(EN_TETE + ligne(0, "demarrage") + ligne(10, "normal") + ligne(20, "normal"))
        s = ex.lire_serie(p, "NORMAL")
        self.assertEqual([e["t"] for e in s["echantillons"]], [10, 20])

    def test_mappe_les_colonnes_csv_vers_les_grandeurs_de_la_matrice(self):
        p = self._fichier(EN_TETE + ligne(20, "normal", "F1"))
        e = ex.lire_serie(p, "F1")["echantillons"][0]
        self.assertEqual(e["g"]["BP"], -30.0)
        self.assertEqual(e["g"]["HP"], 42.0)
        self.assertEqual(e["v"]["I_CMP"], 3.0)
        self.assertEqual(e["g"]["I_CMP"], 3.0)  # sans courant nominal fourni : brut

    def test_le_courant_compresseur_est_normalise_comme_iCmpNorm(self):
        p = self._fichier(EN_TETE + ligne(20, "normal", "F1"))
        e = ex.lire_serie(p, "F1", courant_nominal=2.0)["echantillons"][0]
        self.assertEqual(e["v"]["I_CMP"], 3.0)
        self.assertEqual(e["g"]["I_CMP"], 1.5)
        self.assertEqual(e["v"]["P_BP"], 1.0)
        self.assertEqual(e["v"]["PORTE"], 0.0)

    def test_une_voie_invalide_vaut_null_jamais_zero(self):
        p = self._fichier(EN_TETE + ligne(20, "normal", "F10", p_bp="", flags="OOOOOOOOIOOOOO"))
        e = ex.lire_serie(p, "F10")["echantillons"][0]
        self.assertIsNone(e["v"]["P_BP"])
        self.assertIsNone(e["g"]["BP"])
        self.assertIsNone(e["g"]["SH"])
        self.assertEqual(e["invalides"], ["P_BP"])

    def test_reference_saine_moyenne_et_ecart_type_par_grandeur(self):
        p = self._fichier(EN_TETE + ligne(10, "normal", sh="6.00") + ligne(20, "normal", sh="10.00"))
        ref = ex.reference_saine(ex.lire_serie(p, "NORMAL"))
        self.assertAlmostEqual(ref["SH"]["moyenne"], 8.0)
        self.assertAlmostEqual(ref["SH"]["ecart_type"], 2.0)
        self.assertEqual(ref["SH"]["n"], 2)


class TestDiagnosticAttendu(unittest.TestCase):
    def test_retient_la_classe_confirmee_majoritaire_par_scenario(self):
        texte = ("scenario;graine;classe_confirmee;delai\n"
                 "F1;100;F1;600\nF1;101;F1;610\nF1;102;F6;700\nNORMAL;100;AUCUN;-1\n")
        self.assertEqual(ex.diagnostic_attendu(texte), {"F1": "F1", "NORMAL": "NORMAL"})


class TestConstruction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donnees = ex.construire(DEPOT)

    def test_le_catalogue_genere_a_les_10_defauts_avec_matrice_et_actions(self):
        cat = self.donnees["catalogue"]
        self.assertEqual([d["code"] for d in cat["defauts"]], [f"F{k}" for k in range(1, 11)])
        f1 = cat["defauts"][0]
        self.assertEqual(f1["symptomes"]["SC"], "B")
        self.assertIn("Tirer au vide", f1["actions_depannage"])
        self.assertEqual(cat["grandeurs"], list(ex.GRANDEURS))

    def test_les_11_series_ont_un_diagnostic_attendu_egal_au_scenario(self):
        series = self.donnees["series"]["series"]
        self.assertEqual([s["scenario_code"] for s in series],
                         ["NORMAL"] + [f"F{k}" for k in range(1, 11)])
        for s in series:
            self.assertEqual(s["diagnostic_attendu"], s["scenario_code"])
            self.assertGreater(len(s["lignes"]), 10)

    def test_les_series_sont_tabulaires_avec_colonnes_partagees(self):
        s = self.donnees["series"]
        self.assertEqual(s["colonnes"], ["t", *ex.VOIES, *(f"g.{g}" for g in ex.GRANDEURS), "invalides"])
        f10 = s["series"][-1]
        ligne = f10["lignes"][0]
        self.assertEqual(len(ligne), len(s["colonnes"]))
        i_pbp = s["colonnes"].index("P_BP")
        self.assertIsNone(ligne[i_pbp])
        self.assertEqual(ligne[-1], ["P_BP"])

    def test_le_catalogue_porte_les_constantes_du_moteur_firmware(self):
        m = self.donnees["catalogue"]["moteur"]
        self.assertEqual(m["k_sigma"], 3.0)
        self.assertEqual(m["seuil_score"], 0.85)
        self.assertEqual(m["courant_nominal_a"], 3.0)
        self.assertEqual(m["planchers"]["I_CMP"], 0.05)

    def test_la_reference_saine_du_courant_est_normalisee_autour_de_1(self):
        ref = self.donnees["series"]["reference_saine"]["I_CMP"]
        self.assertAlmostEqual(ref["moyenne"], 1.0, places=2)

    def test_la_reference_saine_vient_de_la_serie_normal(self):
        ref = self.donnees["series"]["reference_saine"]
        self.assertEqual(set(ref), set(ex.GRANDEURS))
        self.assertLess(ref["BP"]["moyenne"], -20)

    def test_les_series_tiennent_dans_le_budget_du_fichier_unique(self):
        # NJ1 : jeu entier ≤ 2 Mo ; les séries n'en prennent pas plus de 600 Ko.
        d = Path(tempfile.mkdtemp())
        ex.ecrire(self.donnees, d)
        self.assertLessEqual((d / "series.json").stat().st_size, 600_000)

    def test_verifier_echoue_si_le_json_est_perime_puis_reussit_apres_ecriture(self):
        d = Path(tempfile.mkdtemp())
        self.assertFalse(ex.verifier(self.donnees, d))
        ex.ecrire(self.donnees, d)
        self.assertTrue(ex.verifier(self.donnees, d))
        cat = json.loads((d / "catalogue.json").read_text(encoding="utf-8"))
        cat["defauts"][0]["symptomes"]["SC"] = "H"
        (d / "catalogue.json").write_text(json.dumps(cat), encoding="utf-8")
        self.assertFalse(ex.verifier(self.donnees, d))


class TestTableSaturation(unittest.TestCase):
    """N0 (G22) : la table R404A montrée à l'élève est celle du firmware (tables_fluides.h), jamais recopiée."""

    def test_la_table_r404a_est_lue_dans_le_firmware(self):
        texte = (DEPOT / ex.CHEMIN_TABLES).read_text(encoding="utf-8")
        t = ex.extraire_table_saturation(texte, "R404A", (DEPOT / ex.CHEMIN_THERMO).read_text(encoding="utf-8"))
        self.assertEqual(t["fluide"], "R404A")
        self.assertEqual((t["t_min_c"], t["pas_c"]), (-50.0, 5.0))
        self.assertEqual(len(t["rosee_abs_bar"]), 24)
        self.assertEqual(len(t["bulle_abs_bar"]), 24)
        self.assertAlmostEqual(t["rosee_abs_bar"][4], 2.02234)  # -30 °C
        self.assertAlmostEqual(t["bulle_abs_bar"][0], 0.84236)  # -50 °C
        self.assertAlmostEqual(t["p_atm_bar"], 1.01325)

    def test_l_appli_pt_propose_tous_les_fluides_du_firmware(self):
        """G23 : l'élève choisit le fluide dans l'appli P/T ; la liste est celle de TABLES (tables_fluides.h)."""
        cat = ex.construire(DEPOT)["catalogue"]
        self.assertEqual(list(cat["fluides_pt"]), ["R404A", "R507A", "R22", "R134a", "R290", "R407C"])
        self.assertEqual(cat["fluides_pt"]["R404A"], cat["table_saturation"])
        self.assertAlmostEqual(cat["fluides_pt"]["R134a"]["bulle_abs_bar"][0], ex.extraire_table_saturation(
            (DEPOT / ex.CHEMIN_TABLES).read_text(encoding="utf-8"), "R134a",
            (DEPOT / ex.CHEMIN_THERMO).read_text(encoding="utf-8"))["bulle_abs_bar"][0])

    def test_le_catalogue_genere_porte_la_table(self):
        cat = ex.construire(DEPOT)["catalogue"]
        self.assertEqual(cat["table_saturation"]["fluide"], "R404A")
        self.assertIn(ex.CHEMIN_TABLES, cat["source"])


if __name__ == "__main__":
    unittest.main()
