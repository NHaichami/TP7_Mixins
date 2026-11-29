# TP7_Mixins
# Lab : Mixins en Python

## Objectif pédagogique

Découvrir les classes Mixins pour enrichir des classes principales avec des
comportements réutilisables (horodatage, validation, historique, journalisation,
sérialisation, export), sans hiérarchie de classes métier. Le lab illustre la
séparation des responsabilités, la modularité et la traçabilité.

## Structure du projet

```
lab_mixins/
├── document.py        # Exercice 1 : Horodatable, Validable, Serializable, Historisable, Document
├── test_document.py   # Exercice 1 : tests
├── contrat.py         # Exercice 2 : mixins métier, Contrat, Commande, Client
├── test_contrat.py    # Exercice 2 : tests
├── tache.py           # Exercice 3 : ValidationMixin, HistoriqueMixin, JournalisationMixin, Tâche
├── test_tache.py      # Exercice 3 : tests
└── README.md
```

## Prérequis

- Python 3.9 ou supérieur
- Aucune bibliothèque externe (modules standard uniquement)

## Principe d'un mixin

Un mixin est une petite classe qui apporte une capacité précise (journaliser,
valider, historiser...) et qui n'est pas destinée à être utilisée seule. La
classe métier la compose par héritage multiple, sans hiérarchie intermédiaire.

Les mixins qui ont besoin d'un `__init__` appellent `super().__init__(*args, **kwargs)`
(héritage coopératif) : chaque mixin initialise son propre état, quel que soit
l'ordre de composition.

## Exercice 1 : Horodatable et Validable

**Fichiers :** `document.py`, `test_document.py`

| Mixin          | Rôle                                                              |
|----------------|-------------------------------------------------------------------|
| `Horodatable`  | `horodatage()` affiche `[LOG] Action à <date>`                    |
| `Validable`    | `valider()` vérifie les champs fournis par `champs_obligatoires()`|
| `Serializable` | `to_json()` sérialise les champs de `champs_serialisables()`      |
| `Historisable` | `enregistrer_action()` et `historique` conservent les actions     |

`Document(Horodatable, Validable, Serializable, Historisable)` ajoute
`sauvegarder()`.

### Extensions réalisées

1. Mixin `Serializable` avec `to_json()`.
2. Mixin `Historisable` : historique des actions (date et libellé).
3. `Validable` et `Serializable` utilisent `abc.ABC` et `@abstractmethod` : la
   classe qui les compose doit déclarer ses champs, sinon l'instanciation
   échoue (`TypeError`).

### Exécution

```
python document.py
```

```
[LOG] Action à 2025-06-17 14:30:12.123456
Validation OK
Document 'Rapport' sauvegardé.
{"titre": "Rapport", "contenu": "Contenu important"}
2025-06-17 14:30:12.123789 - sauvegarde
```

## Exercice 2 : Contrat

**Fichiers :** `contrat.py`, `test_contrat.py`

| Mixin          | Rôle                                                                    |
|----------------|-------------------------------------------------------------------------|
| `Serializable` | `to_dict()`, `to_json()`, `from_json()` ; champs déclarés par la classe |
| `Historisable` | `historique` et `enregistrer_etat()` (copie profonde des champs métier) |
| `Journalisable`| `journaliser(message)` affiche `[Journal] <date>: <message>`            |
| `Horodatable`  | `horodater(operation)` conserve la date de chaque opération             |
| `ExportCsv`    | `to_csv()`                                                              |
| `ExportXml`    | `to_xml()`                                                              |

`ExportCsv` et `ExportXml` s'appuient sur `to_dict()` fourni par `Serializable`.

### Extensions réalisées

1. Mixin `Horodatable` pour dater les opérations.
2. Export CSV et XML par mixins (échappement géré par les modules `csv` et `xml.etree`).
3. Application à plusieurs classes métier : `Contrat`, `Commande`, `Client`.

### Corrections par rapport au code de l'énoncé

- Le JSON ne contient que les champs déclarés (`id`, `description`) : sérialiser
  `__dict__` inclurait `historique`, qui contient des `datetime` non sérialisables.
- Un état mémorisé exclut `historique` (sinon l'historique se contiendrait
  lui-même) et les attributs privés.

### Exécution

```
python contrat.py
```

```
[Journal] 2025-06-17 14:40:12.543210: Modification du contrat 1
{"id": 1, "description": "Révisé"}
1 état conservé : {'id': 1, 'description': 'Initial'}
id,description
1,Révisé
<contrat><id>1</id><description>Révisé</description></contrat>
...
```

## Exercice 3 : Gestion de tâches

**Fichiers :** `tache.py`, `test_tache.py`

| Mixin                | Rôle                                                                |
|----------------------|---------------------------------------------------------------------|
| `ValidationMixin`    | Le titre doit être un texte non vide ; la description doit être un texte |
| `HistoriqueMixin`    | Archive chaque version antérieure (`VersionDescription`, immuable)  |
| `JournalisationMixin`| Affiche une trace des actions avec `datetime.datetime.now()`        |

`Tâche(ValidationMixin, HistoriqueMixin, JournalisationMixin)` possède un
`titre`, une `description` et une `date_creation`.

| Méthode                    | Comportement                                                        |
|----------------------------|---------------------------------------------------------------------|
| création                   | Valide le titre, enregistre la date, journalise la création         |
| `titre = ...`              | Revalide le titre à chaque changement et journalise                 |
| `mettre_a_jour(description)` | Valide, archive l'ancienne description, met à jour, journalise    |
| `afficher_historique()`    | Affiche les anciennes versions (numéro, date, description)          |

### Exécution

```
python tache.py
```

```
[Journal] 2025-06-17 15:00:00.100000 : Création de la tâche « Préparer le rapport »
[Journal] 2025-06-17 15:00:00.100200 : Mise à jour de la description de « Préparer le rapport »
[Journal] 2025-06-17 15:00:00.100400 : Mise à jour de la description de « Préparer le rapport »
Historique de « Préparer le rapport » :
  v1 (2025-06-17 15:00:00) : Première version
  v2 (2025-06-17 15:00:00) : Version corrigée
```

## Tests

| Exercice | Commande                                |
|----------|-----------------------------------------|
| 1        | `python -m unittest test_document -v`   |
| 2        | `python -m unittest test_contrat -v`    |
| 3        | `python -m unittest test_tache -v`      |

Tous les tests d'un coup : `python -m unittest discover -p "test*.py" -v`

Les tests figent l'heure (`unittest.mock.patch`) pour comparer exactement les
sorties de l'énoncé. Ils couvrent : les cas nominaux, chaque erreur de
validation, l'état inchangé après une erreur, l'indépendance des historiques
entre instances, l'immutabilité des versions archivées, l'utilisation de chaque
mixin seul, la composition (`__bases__` et ordre de résolution des méthodes)
et le caractère abstrait des mixins `ABC`.

## Choix de conception

- Les noms de classes et de méthodes de l'énoncé sont conservés.
- Aucune hiérarchie de classes métier : chaque classe est composée uniquement
  de mixins, qui héritent directement de `object` (ou d'`ABC`).
- Les historiques sont exposés en lecture seule (tuples) ; l'état interne est
  privé (préfixe `_`).
- Les dates des journaux sont affichées dans leur format par défaut
  (`datetime.now()`) : elles changent à chaque exécution.
- Le titre d'une tâche est nettoyé (`strip`) avant d'être enregistré.
