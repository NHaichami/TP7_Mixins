"""Exercice 1 : enrichir une classe avec des mixins (horodatage, validation...)."""

import json
from abc import ABC, abstractmethod
from datetime import datetime


class Horodatable:
    """Mixin : affiche un message horodaté."""

    def horodatage(self) -> None:
        print(f"[LOG] Action à {datetime.now()}")


class Validable(ABC):
    """Mixin : vérifie que les champs obligatoires sont renseignés."""

    @abstractmethod
    def champs_obligatoires(self) -> tuple[str, ...]:
        """Retourne les noms des attributs qui ne doivent être ni absents ni vides."""

    def valider(self) -> None:
        for champ in self.champs_obligatoires():
            valeur = getattr(self, champ, None)
            if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
                raise ValueError(f"{champ.capitalize()} manquant")
        print("Validation OK")


class Serializable(ABC):
    """Mixin : convertit l'objet en JSON."""

    @abstractmethod
    def champs_serialisables(self) -> tuple[str, ...]:
        """Retourne les noms des attributs à inclure dans le JSON."""

    def to_json(self) -> str:
        donnees = {champ: getattr(self, champ) for champ in self.champs_serialisables()}
        return json.dumps(donnees, ensure_ascii=False)


class Historisable:
    """Mixin : conserve l'historique des actions effectuées."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._historique: list[tuple[datetime, str]] = []

    @property
    def historique(self) -> tuple[tuple[datetime, str], ...]:
        """Actions effectuées, de la plus ancienne à la plus récente (lecture seule)."""
        return tuple(self._historique)

    def enregistrer_action(self, action: str) -> None:
        self._historique.append((datetime.now(), action))


class Document(Horodatable, Validable, Serializable, Historisable):
    """Document composé de quatre mixins, sans hiérarchie de classes métier."""

    def __init__(self, titre: str, contenu: str) -> None:
        super().__init__()
        self.titre = titre
        self.contenu = contenu

    def champs_obligatoires(self) -> tuple[str, ...]:
        return ("titre",)

    def champs_serialisables(self) -> tuple[str, ...]:
        return ("titre", "contenu")

    def sauvegarder(self) -> None:
        self.horodatage()
        self.valider()
        print(f"Document '{self.titre}' sauvegardé.")
        self.enregistrer_action("sauvegarde")


def main() -> None:
    doc = Document("Rapport", "Contenu important")
    doc.sauvegarder()
    print(doc.to_json())
    for date, action in doc.historique:
        print(f"{date} - {action}")


if __name__ == "__main__":
    main()