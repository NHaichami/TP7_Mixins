import io
import json
import unittest
from datetime import datetime
from unittest.mock import patch

from contrat import (
    Client,
    Commande,
    Contrat,
    Historisable,
    Journalisable,
    Serializable,
)

HEURE = datetime(2025, 6, 17, 14, 40, 12, 543210)


class TestAvecSortie(unittest.TestCase):
    """Capture la sortie standard et fige l'heure du module testé."""

    def setUp(self) -> None:
        self.sortie = io.StringIO()
        patcher_sortie = patch("sys.stdout", self.sortie)
        patcher_sortie.start()
        self.addCleanup(patcher_sortie.stop)

        patcher_temps = patch("contrat.datetime")
        faux_datetime = patcher_temps.start()
        self.addCleanup(patcher_temps.stop)
        faux_datetime.now.return_value = HEURE


class TestExempleEnonce(TestAvecSortie):
    def test_sortie_attendue(self) -> None:
        c = Contrat(1, "Initial")
        c.modifier("Révisé")
        print(c.to_json())
        self.assertEqual(
            self.sortie.getvalue(),
            "[Journal] 2025-06-17 14:40:12.543210: Modification du contrat 1\n"
            '{"id": 1, "description": "Révisé"}\n',
        )


class TestModifier(TestAvecSortie):
    def test_description_modifiee(self) -> None:
        c = Contrat(1, "Initial")
        c.modifier("Révisé")
        self.assertEqual(c.description, "Révisé")

    def test_description_invalide(self) -> None:
        c = Contrat(1, "Initial")
        for valeur in ("", "   ", None, 42):
            with self.subTest(valeur=valeur):
                with self.assertRaises(ValueError):
                    c.modifier(valeur)
        self.assertEqual(c.description, "Initial")
        self.assertEqual(c.historique, [])

    def test_operation_horodatee(self) -> None:
        c = Contrat(1, "Initial")
        c.modifier("Révisé")
        self.assertEqual(c.horodatages, (("modification", HEURE),))


class TestHistorique(TestAvecSortie):
    def test_historique_initial_vide(self) -> None:
        self.assertEqual(Contrat(1, "Initial").historique, [])

    def test_etat_precedent_conserve(self) -> None:
        c = Contrat(1, "Initial")
        c.modifier("Révisé")
        date, etat = c.historique[0]
        self.assertEqual(date, HEURE)
        self.assertEqual(etat, {"id": 1, "description": "Initial"})

    def test_un_etat_par_modification(self) -> None:
        c = Contrat(1, "V1")
        c.modifier("V2")
        c.modifier("V3")
        self.assertEqual([etat["description"] for _, etat in c.historique], ["V1", "V2"])

    def test_historiques_independants(self) -> None:
        a, b = Contrat(1, "A"), Contrat(2, "B")
        a.modifier("A2")
        self.assertEqual(len(a.historique), 1)
        self.assertEqual(b.historique, [])

    def test_copie_profonde_et_historique_exclu(self) -> None:
        class Panier(Historisable):
            def __init__(self) -> None:
                super().__init__()
                self.articles = ["a"]

        panier = Panier()
        panier.enregistrer_etat()
        panier.articles.append("b")
        self.assertEqual(panier.historique[0][1], {"articles": ["a"]})


class TestSerialisation(TestAvecSortie):
    def test_historique_exclu_du_json(self) -> None:
        c = Contrat(1, "Initial")
        c.modifier("Révisé")
        self.assertEqual(json.loads(c.to_json()), {"id": 1, "description": "Révisé"})

    def test_aller_retour(self) -> None:
        c = Contrat.from_json('{"id": 2, "description": "Rédigé"}')
        self.assertIsInstance(c, Contrat)
        self.assertEqual((c.id, c.description), (2, "Rédigé"))
        self.assertEqual(c.historique, [])

    def test_from_json_invalide(self) -> None:
        for texte in ("{pas du json", "[1, 2]", "42"):
            with self.subTest(texte=texte):
                with self.assertRaises(ValueError):
                    Contrat.from_json(texte)

    def test_from_json_champ_manquant_ou_inconnu(self) -> None:
        for texte in ('{"id": 1}', '{"id": 1, "description": "x", "extra": 0}'):
            with self.subTest(texte=texte):
                with self.assertRaises(TypeError):
                    Contrat.from_json(texte)

    def test_serializable_abstrait(self) -> None:
        with self.assertRaises(TypeError):
            Serializable()


class TestExports(TestAvecSortie):
    def test_csv(self) -> None:
        self.assertEqual(Contrat(1, "Révisé").to_csv(), "id,description\n1,Révisé\n")

    def test_csv_valeur_avec_virgule(self) -> None:
        self.assertEqual(Contrat(1, "a, b").to_csv(), 'id,description\n1,"a, b"\n')

    def test_xml(self) -> None:
        self.assertEqual(
            Contrat(1, "Révisé").to_xml(),
            "<contrat><id>1</id><description>Révisé</description></contrat>",
        )

    def test_xml_caracteres_speciaux_echappes(self) -> None:
        self.assertIn("a &lt; b &amp; c", Contrat(1, "a < b & c").to_xml())


class TestAutresClasses(TestAvecSortie):
    def test_commande(self) -> None:
        commande = Commande(7, "Clavier", 2)
        self.assertEqual(commande.to_json(), '{"id": 7, "produit": "Clavier", "quantite": 2}')
        commande.modifier(5)
        self.assertEqual(commande.quantite, 5)
        self.assertEqual(commande.historique[0][1]["quantite"], 2)
        self.assertIn("Modification de la commande 7", self.sortie.getvalue())

    def test_commande_quantite_invalide(self) -> None:
        commande = Commande(7, "Clavier", 2)
        for valeur in (0, -1, "3", True, 2.5):
            with self.subTest(valeur=valeur):
                with self.assertRaises(ValueError):
                    commande.modifier(valeur)
        self.assertEqual(commande.quantite, 2)

    def test_commande_aller_retour_et_exports(self) -> None:
        commande = Commande.from_json('{"id": 7, "produit": "Clavier", "quantite": 2}')
        self.assertEqual(commande.to_csv(), "id,produit,quantite\n7,Clavier,2\n")
        self.assertEqual(
            commande.to_xml(),
            "<commande><id>7</id><produit>Clavier</produit><quantite>2</quantite></commande>",
        )

    def test_client(self) -> None:
        client = Client(3, "Alice", "alice@example.com")
        client.modifier("alice@nouveau.com")
        self.assertEqual(client.email, "alice@nouveau.com")
        self.assertEqual(client.historique[0][1]["email"], "alice@example.com")
        self.assertIn("Modification du client 3", self.sortie.getvalue())

    def test_client_email_invalide(self) -> None:
        client = Client(3, "Alice", "alice@example.com")
        for valeur in ("pas-un-email", "", None):
            with self.subTest(valeur=valeur):
                with self.assertRaises(ValueError):
                    client.modifier(valeur)
        self.assertEqual(client.email, "alice@example.com")


class TestComposition(TestAvecSortie):
    def test_journalisable_seul(self) -> None:
        class Exemple(Journalisable):
            pass

        Exemple().journaliser("test")
        self.assertEqual(self.sortie.getvalue(), "[Journal] 2025-06-17 14:40:12.543210: test\n")

    def test_contrat_compose_de_mixins(self) -> None:
        for mixin in (Serializable, Historisable, Journalisable):
            self.assertTrue(issubclass(Contrat, mixin))


if __name__ == "__main__":
    unittest.main()