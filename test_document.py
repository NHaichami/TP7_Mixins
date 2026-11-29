import io
import json
import unittest
from datetime import datetime
from unittest.mock import patch

from document import Document, Historisable, Horodatable, Serializable, Validable

HEURE = datetime(2025, 6, 17, 14, 30, 12, 123456)


class TestAvecSortie(unittest.TestCase):
    """Capture la sortie standard et fige l'heure du module testé."""

    def setUp(self) -> None:
        self.sortie = io.StringIO()
        patcher_sortie = patch("sys.stdout", self.sortie)
        patcher_sortie.start()
        self.addCleanup(patcher_sortie.stop)

        patcher_temps = patch("document.datetime")
        faux_datetime = patcher_temps.start()
        self.addCleanup(patcher_temps.stop)
        faux_datetime.now.return_value = HEURE


class TestSauvegarde(TestAvecSortie):
    def test_sortie_attendue(self) -> None:
        Document("Rapport", "Contenu important").sauvegarder()
        self.assertEqual(
            self.sortie.getvalue(),
            "[LOG] Action à 2025-06-17 14:30:12.123456\n"
            "Validation OK\n"
            "Document 'Rapport' sauvegardé.\n",
        )

    def test_titre_invalide(self) -> None:
        for titre in ("", "   ", None):
            with self.subTest(titre=titre):
                with self.assertRaises(ValueError) as contexte:
                    Document(titre, "contenu").sauvegarder()
                self.assertEqual(str(contexte.exception), "Titre manquant")
        self.assertNotIn("sauvegardé", self.sortie.getvalue())

    def test_contenu_vide_accepte(self) -> None:
        Document("Rapport", "").sauvegarder()
        self.assertIn("Document 'Rapport' sauvegardé.", self.sortie.getvalue())


class TestSerializable(TestAvecSortie):
    def test_to_json(self) -> None:
        self.assertEqual(
            Document("Rapport", "Contenu important").to_json(),
            '{"titre": "Rapport", "contenu": "Contenu important"}',
        )

    def test_accents_conserves(self) -> None:
        texte = Document("Résumé", "Café").to_json()
        self.assertEqual(json.loads(texte), {"titre": "Résumé", "contenu": "Café"})
        self.assertIn("Résumé", texte)


class TestHistorisable(TestAvecSortie):
    def test_historique_initial_vide(self) -> None:
        self.assertEqual(Document("Rapport", "x").historique, ())

    def test_action_enregistree(self) -> None:
        doc = Document("Rapport", "x")
        doc.sauvegarder()
        self.assertEqual(doc.historique, ((HEURE, "sauvegarde"),))

    def test_echec_non_enregistre(self) -> None:
        doc = Document("", "x")
        with self.assertRaises(ValueError):
            doc.sauvegarder()
        self.assertEqual(doc.historique, ())

    def test_historique_en_lecture_seule(self) -> None:
        self.assertIsInstance(Document("Rapport", "x").historique, tuple)

    def test_historiques_independants(self) -> None:
        premier, second = Document("A", "x"), Document("B", "y")
        premier.sauvegarder()
        self.assertEqual(len(premier.historique), 1)
        self.assertEqual(len(second.historique), 0)


class TestMixinsSeuls(TestAvecSortie):
    def test_horodatable_seul(self) -> None:
        class Exemple(Horodatable):
            pass

        Exemple().horodatage()
        self.assertEqual(self.sortie.getvalue(), "[LOG] Action à 2025-06-17 14:30:12.123456\n")

    def test_validable_seul(self) -> None:
        class Fiche(Validable):
            def __init__(self, nom: str) -> None:
                self.nom = nom

            def champs_obligatoires(self) -> tuple[str, ...]:
                return ("nom",)

        Fiche("Alice").valider()
        with self.assertRaises(ValueError) as contexte:
            Fiche("").valider()
        self.assertEqual(str(contexte.exception), "Nom manquant")


class TestComposition(unittest.TestCase):
    def test_document_compose_uniquement_de_mixins(self) -> None:
        self.assertEqual(Document.__bases__, (Horodatable, Validable, Serializable, Historisable))

    def test_mixins_abstraits_non_instanciables(self) -> None:
        for classe in (Validable, Serializable):
            with self.subTest(classe=classe.__name__):
                with self.assertRaises(TypeError):
                    classe()

    def test_sous_classe_incomplete(self) -> None:
        class Incomplet(Validable):
            pass

        with self.assertRaises(TypeError):
            Incomplet()


if __name__ == "__main__":
    unittest.main()