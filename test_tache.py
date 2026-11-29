import dataclasses
import io
import unittest
from datetime import datetime
from unittest.mock import patch

from tache import HistoriqueMixin, JournalisationMixin, Tâche, ValidationMixin

HEURE = datetime(2025, 6, 17, 14, 30, 12, 123456)


class TestAvecSortie(unittest.TestCase):
    """Capture la sortie standard et fige l'heure du module testé."""

    def setUp(self) -> None:
        self.sortie = io.StringIO()
        patcher_sortie = patch("sys.stdout", self.sortie)
        patcher_sortie.start()
        self.addCleanup(patcher_sortie.stop)

        patcher_temps = patch("tache.datetime")
        faux_module = patcher_temps.start()
        self.addCleanup(patcher_temps.stop)
        faux_module.datetime.now.return_value = HEURE

    def vider_sortie(self) -> None:
        self.sortie.truncate(0)
        self.sortie.seek(0)


class TestCreation(TestAvecSortie):
    def test_champs(self) -> None:
        tache = Tâche("Rapport", "Brouillon")
        self.assertEqual(tache.titre, "Rapport")
        self.assertEqual(tache.description, "Brouillon")
        self.assertEqual(tache.date_creation, HEURE)

    def test_description_par_defaut(self) -> None:
        self.assertEqual(Tâche("Rapport").description, "")

    def test_creation_journalisee(self) -> None:
        Tâche("Rapport")
        self.assertEqual(
            self.sortie.getvalue(),
            "[Journal] 2025-06-17 14:30:12.123456 : Création de la tâche « Rapport »\n",
        )

    def test_titre_invalide(self) -> None:
        for titre in ("", "   ", None, 123):
            with self.subTest(titre=titre):
                with self.assertRaises(ValueError):
                    Tâche(titre)
        self.assertEqual(self.sortie.getvalue(), "")

    def test_description_invalide(self) -> None:
        for description in (None, 42, ["texte"]):
            with self.subTest(description=description):
                with self.assertRaises(TypeError):
                    Tâche("Rapport", description)

    def test_titre_nettoye(self) -> None:
        self.assertEqual(Tâche("  Rapport  ").titre, "Rapport")


class TestTitre(TestAvecSortie):
    def test_modification_valide(self) -> None:
        tache = Tâche("Rapport")
        self.vider_sortie()
        tache.titre = "Rapport final"
        self.assertEqual(tache.titre, "Rapport final")
        self.assertIn("« Rapport » -> « Rapport final »", self.sortie.getvalue())

    def test_modification_invalide(self) -> None:
        tache = Tâche("Rapport")
        for titre in ("", "  ", None):
            with self.subTest(titre=titre):
                with self.assertRaises(ValueError):
                    tache.titre = titre
        self.assertEqual(tache.titre, "Rapport")


class TestMiseAJour(TestAvecSortie):
    def test_description_mise_a_jour(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("V2")
        self.assertEqual(tache.description, "V2")

    def test_ancienne_version_archivee(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("V2")
        self.assertEqual(len(tache.historique), 1)
        self.assertEqual(tache.historique[0].description, "V1")
        self.assertEqual(tache.historique[0].date_archivage, HEURE)

    def test_versions_dans_lordre(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("V2")
        tache.mettre_a_jour("V3")
        self.assertEqual([v.description for v in tache.historique], ["V1", "V2"])
        self.assertEqual(tache.description, "V3")

    def test_operation_journalisee(self) -> None:
        tache = Tâche("Rapport", "V1")
        self.vider_sortie()
        tache.mettre_a_jour("V2")
        self.assertEqual(
            self.sortie.getvalue(),
            "[Journal] 2025-06-17 14:30:12.123456 : Mise à jour de la description de « Rapport »\n",
        )

    def test_description_invalide_sans_effet(self) -> None:
        tache = Tâche("Rapport", "V1")
        self.vider_sortie()
        with self.assertRaises(TypeError):
            tache.mettre_a_jour(None)
        self.assertEqual(tache.description, "V1")
        self.assertEqual(tache.historique, ())
        self.assertEqual(self.sortie.getvalue(), "")

    def test_description_vide_acceptee(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("")
        self.assertEqual(tache.description, "")

    def test_date_creation_inchangee(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("V2")
        self.assertEqual(tache.date_creation, HEURE)

    def test_historiques_independants(self) -> None:
        a, b = Tâche("A", "a1"), Tâche("B", "b1")
        a.mettre_a_jour("a2")
        self.assertEqual(len(a.historique), 1)
        self.assertEqual(len(b.historique), 0)


class TestAffichageHistorique(TestAvecSortie):
    def test_historique_vide(self) -> None:
        tache = Tâche("Rapport")
        self.vider_sortie()
        tache.afficher_historique()
        self.assertEqual(self.sortie.getvalue(), "Aucune version antérieure pour « Rapport ».\n")

    def test_historique_avec_versions(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("V2")
        tache.mettre_a_jour("V3")
        self.vider_sortie()
        tache.afficher_historique()
        self.assertEqual(
            self.sortie.getvalue(),
            "Historique de « Rapport » :\n"
            "  v1 (2025-06-17 14:30:12) : V1\n"
            "  v2 (2025-06-17 14:30:12) : V2\n",
        )


class TestEncapsulation(TestAvecSortie):
    def test_historique_en_lecture_seule(self) -> None:
        self.assertIsInstance(Tâche("Rapport").historique, tuple)

    def test_version_immuable(self) -> None:
        tache = Tâche("Rapport", "V1")
        tache.mettre_a_jour("V2")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            tache.historique[0].description = "modifié"

    def test_description_et_date_en_lecture_seule(self) -> None:
        tache = Tâche("Rapport")
        with self.assertRaises(AttributeError):
            tache.description = "contournement"
        with self.assertRaises(AttributeError):
            tache.date_creation = HEURE


class TestComposition(TestAvecSortie):
    def test_uniquement_des_mixins(self) -> None:
        self.assertEqual(Tâche.__bases__, (ValidationMixin, HistoriqueMixin, JournalisationMixin))
        self.assertEqual(
            Tâche.__mro__,
            (Tâche, ValidationMixin, HistoriqueMixin, JournalisationMixin, object),
        )

    def test_journalisation_seule(self) -> None:
        JournalisationMixin().journaliser("test")
        self.assertEqual(self.sortie.getvalue(), "[Journal] 2025-06-17 14:30:12.123456 : test\n")

    def test_validation_seule(self) -> None:
        self.assertEqual(ValidationMixin.valider_titre(" a "), "a")
        with self.assertRaises(ValueError):
            ValidationMixin.valider_titre("")

    def test_historique_seul_copie_profonde(self) -> None:
        mixin = HistoriqueMixin()
        liste = ["a"]
        mixin.archiver_version(liste)
        liste.append("b")
        self.assertEqual(mixin.historique[0].description, ["a"])


if __name__ == "__main__":
    unittest.main()