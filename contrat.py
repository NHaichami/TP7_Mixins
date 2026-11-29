"""Exercice 2 : mixins métier (sérialisation, historique, journal, export...)."""

import copy
import csv
import io
import json
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from datetime import datetime


class Serializable(ABC):
    """Mixin : conversion en dictionnaire, en JSON, et reconstruction depuis un JSON."""

    @abstractmethod
    def champs_serialisables(self) -> tuple[str, ...]:
        """Retourne les noms des attributs à sérialiser (dans l'ordre)."""

    def to_dict(self) -> dict:
        return {champ: getattr(self, champ) for champ in self.champs_serialisables()}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str: str):
        """Reconstruit un objet depuis un JSON (ValueError si ce n'est pas un objet JSON)."""
        donnees = json.loads(json_str)
        if not isinstance(donnees, dict):
            raise ValueError("Le JSON doit représenter un objet.")
        return cls(**donnees)


class Historisable:
    """Mixin : conserve les états successifs de l'objet."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.historique: list[tuple[datetime, dict]] = []

    def enregistrer_etat(self) -> None:
        """Mémorise une copie des champs métier (hors historique et attributs privés)."""
        etat = {
            nom: valeur
            for nom, valeur in vars(self).items()
            if nom != "historique" and not nom.startswith("_")
        }
        self.historique.append((datetime.now(), copy.deepcopy(etat)))


class Journalisable:
    """Mixin : affiche un message de journal horodaté."""

    def journaliser(self, message: str) -> None:
        print(f"[Journal] {datetime.now()}: {message}")


class Horodatable:
    """Mixin : conserve la date de chaque opération effectuée."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._horodatages: list[tuple[str, datetime]] = []

    @property
    def horodatages(self) -> tuple[tuple[str, datetime], ...]:
        return tuple(self._horodatages)

    def horodater(self, operation: str) -> datetime:
        moment = datetime.now()
        self._horodatages.append((operation, moment))
        return moment


class ExportCsv:
    """Mixin : export CSV (nécessite `to_dict()`, fourni par Serializable)."""

    def to_csv(self) -> str:
        donnees = self.to_dict()
        tampon = io.StringIO()
        ecrivain = csv.writer(tampon, lineterminator="\n")
        ecrivain.writerow(donnees.keys())
        ecrivain.writerow(donnees.values())
        return tampon.getvalue()


class ExportXml:
    """Mixin : export XML (nécessite `to_dict()`, fourni par Serializable)."""

    def to_xml(self) -> str:
        racine = ET.Element(type(self).__name__.lower())
        for nom, valeur in self.to_dict().items():
            ET.SubElement(racine, nom).text = str(valeur)
        return ET.tostring(racine, encoding="unicode")


class Contrat(Serializable, Historisable, Journalisable, Horodatable, ExportCsv, ExportXml):
    """Contrat composé de mixins ; seuls `id` et `description` sont sérialisés."""

    def __init__(self, id: int, description: str) -> None:
        super().__init__()
        self.id = id
        self.description = description

    def champs_serialisables(self) -> tuple[str, ...]:
        return ("id", "description")

    def modifier(self, nouvelle_desc: str) -> None:
        if not isinstance(nouvelle_desc, str) or not nouvelle_desc.strip():
            raise ValueError("La description doit être un texte non vide.")
        self.journaliser(f"Modification du contrat {self.id}")
        self.horodater("modification")
        self.enregistrer_etat()
        self.description = nouvelle_desc


class Commande(Serializable, Historisable, Journalisable, ExportCsv, ExportXml):
    """Commande : mêmes capacités, autre domaine métier."""

    def __init__(self, id: int, produit: str, quantite: int) -> None:
        super().__init__()
        self.id = id
        self.produit = produit
        self.quantite = quantite

    def champs_serialisables(self) -> tuple[str, ...]:
        return ("id", "produit", "quantite")

    def modifier(self, nouvelle_quantite: int) -> None:
        if (
            isinstance(nouvelle_quantite, bool)
            or not isinstance(nouvelle_quantite, int)
            or nouvelle_quantite <= 0
        ):
            raise ValueError("La quantité doit être un entier strictement positif.")
        self.journaliser(f"Modification de la commande {self.id}")
        self.enregistrer_etat()
        self.quantite = nouvelle_quantite


class Client(Serializable, Historisable, Journalisable, ExportCsv, ExportXml):
    """Client : mêmes capacités, autre domaine métier."""

    def __init__(self, id: int, nom: str, email: str) -> None:
        super().__init__()
        self.id = id
        self.nom = nom
        self.email = email

    def champs_serialisables(self) -> tuple[str, ...]:
        return ("id", "nom", "email")

    def modifier(self, nouvel_email: str) -> None:
        if not isinstance(nouvel_email, str) or "@" not in nouvel_email:
            raise ValueError("Adresse e-mail invalide.")
        self.journaliser(f"Modification du client {self.id}")
        self.enregistrer_etat()
        self.email = nouvel_email


def main() -> None:
    c = Contrat(1, "Initial")
    c.modifier("Révisé")
    print(c.to_json())

    print(f"{len(c.historique)} état conservé : {c.historique[0][1]}")
    print(c.to_csv(), end="")
    print(c.to_xml())

    commande = Commande(7, "Clavier", 2)
    commande.modifier(5)
    print(commande.to_json())

    client = Client(3, "Alice", "alice@example.com")
    client.modifier("alice@nouveau.com")
    print(client.to_json())


if __name__ == "__main__":
    main()