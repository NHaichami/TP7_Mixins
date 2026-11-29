"""Exercice 3 : gestion de tâches composée de trois mixins (validation, historique, journal)."""

import copy
import datetime
from dataclasses import dataclass


@dataclass(frozen=True)
class VersionDescription:
    """Version antérieure d'une description, avec sa date d'archivage."""

    description: str
    date_archivage: datetime.datetime


class ValidationMixin:
    """Mixin : règles de validation d'une tâche."""

    @staticmethod
    def valider_titre(titre: object) -> str:
        """Retourne le titre sans espaces superflus ; ValueError s'il est absent ou vide."""
        if not isinstance(titre, str) or not titre.strip():
            raise ValueError("Le titre est obligatoire et ne peut pas être vide.")
        return titre.strip()

    @staticmethod
    def valider_description(description: object) -> str:
        """Retourne la description ; TypeError si ce n'est pas du texte."""
        if not isinstance(description, str):
            raise TypeError("La description doit être une chaîne de caractères.")
        return description


class HistoriqueMixin:
    """Mixin : conserve chaque version antérieure d'une valeur."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._historique: list[VersionDescription] = []

    @property
    def historique(self) -> tuple[VersionDescription, ...]:
        """Versions archivées, de la plus ancienne à la plus récente (lecture seule)."""
        return tuple(self._historique)

    def archiver_version(self, description: str) -> None:
        # deepcopy : la version archivée reste intacte même si l'original est mutable.
        self._historique.append(
            VersionDescription(copy.deepcopy(description), datetime.datetime.now())
        )


class JournalisationMixin:
    """Mixin : affiche une trace des actions dans la console."""

    def journaliser(self, action: str) -> None:
        print(f"[Journal] {datetime.datetime.now()} : {action}")


class Tâche(ValidationMixin, HistoriqueMixin, JournalisationMixin):
    """Tâche professionnelle composée de trois mixins, sans hiérarchie de classes métier."""

    def __init__(self, titre: str, description: str = "") -> None:
        super().__init__()
        self._titre = self.valider_titre(titre)
        self._description = self.valider_description(description)
        self._date_creation = datetime.datetime.now()
        self.journaliser(f"Création de la tâche « {self._titre} »")

    @property
    def titre(self) -> str:
        return self._titre

    @titre.setter
    def titre(self, nouveau_titre: str) -> None:
        ancien_titre = self._titre
        self._titre = self.valider_titre(nouveau_titre)
        self.journaliser(f"Titre modifié : « {ancien_titre} » -> « {self._titre} »")

    @property
    def description(self) -> str:
        """Description actuelle (modifiable uniquement via `mettre_a_jour`)."""
        return self._description

    @property
    def date_creation(self) -> datetime.datetime:
        return self._date_creation

    def mettre_a_jour(self, description: str) -> None:
        """Remplace la description, archive l'ancienne version et journalise l'opération."""
        nouvelle_description = self.valider_description(description)
        self.archiver_version(self._description)
        self._description = nouvelle_description
        self.journaliser(f"Mise à jour de la description de « {self._titre} »")

    def afficher_historique(self) -> None:
        """Affiche les anciennes versions de la description."""
        if not self.historique:
            print(f"Aucune version antérieure pour « {self._titre} ».")
            return
        print(f"Historique de « {self._titre} » :")
        for numero, version in enumerate(self.historique, start=1):
            date = f"{version.date_archivage:%Y-%m-%d %H:%M:%S}"
            print(f"  v{numero} ({date}) : {version.description}")


def main() -> None:
    tache = Tâche("Préparer le rapport", "Première version")
    tache.mettre_a_jour("Version corrigée")
    tache.mettre_a_jour("Version finale")
    tache.afficher_historique()


if __name__ == "__main__":
    main()