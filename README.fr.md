# Apophis-Systems — Build 0.2

**Apophis-Systems** est la famille de référence. L’**Aether Core** commun relie l’ingestion des données, les preuves, la provenance, l’ontologie, la conformité des adaptateurs, la protection contre les rejeux, les niveaux de plausibilité, la gouvernance et l’audit. Quatre lignes de produits distinctes s’appuient dessus : **Nyx Intelligence**, **Aegis Assurance**, **Atlas Response** et **Hermes Markets**.

Le MVP local réunit les quatre artefacts Apophis fournis comme profils techniques et frontières d’intégration : CivilianSafetyPlattform (CSP), Command Center (ACSC), Green_Eye/GEIC et Apophis AI Toolbox v0.3.0, y compris Assurance Workbench et M54.

**Il s’agit d’un build d’intégration local exécutable, et non encore d’une plateforme cloud/edge européenne distribuée.** Le premier build démontre un Evidence Lab : un rapport CSP synthétique et un jeu de données Green_Eye synthétique sont contrôlés par l’adaptateur ACSC et le cœur invariant GEIC, puis importés dans la même instance de registre ACSC locale. Les deux restent classés `simulation`. Avec une donnée de capteur réelle et correctement marquée, l’adaptateur utilise `local_sensor`, toujours classé `unverified`. Un fichier d’assurance synthétique est évalué séparément avec la Toolbox Workbench.

[Deutsch](README.md) · [English](README.en.md) · **Français**

## Démarrage rapide (espace de travail Manus)

```bash
cd /home/ubuntu/work/apophis-systems
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
node --version  # Node.js >=18 pour le cœur GEIC
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.apophis_platform.cli status
.venv/bin/python -m src.apophis_platform.cli profiles
.venv/bin/python -m src.apophis_platform.cli demo --output build/demo
.venv/bin/python scripts/security_gate.py
go test ./...
```

`APOPHIS_WORKSPACE` peut pointer vers le dossier contenant `repos/`, `toolbox-v030/` et `zip/`. Sans cette variable, le dossier parent de travail est utilisé. La démonstration utilise uniquement des données d’exemple synthétiques, écrit dans un dossier nouveau ou vide et n’ouvre aucune connexion réseau.

## Ce qui est implémenté dans ce build

- Format de profils lisible par machine avec cinq profils produits configurables et une sémantique d’activation explicite.
- Registre lisible par machine de la famille Apophis-Systems, de l’Aether Core, de Nyx, Aegis, Atlas et Hermes ; toutes les lignes restent synthétiques par défaut et sans action externe.
- Copie du catalogue complet de 54 modules sous forme de registre de métadonnées/capacités ; les modules ne sont pas démarrés.
- Validation de l’intégrité du catalogue Toolbox : 54 entrées, identifiants uniques et modules déclarés comme composants isolés.
- Exécution locale des adaptateurs de rapport CSP et de preuve Green_Eye dans la même instance ACSC ; le fixture Green_Eye synthétique est également contrôlé par le véritable cœur invariant GEIC. Les registres et chaînes d’audit sont vérifiés.
- Export d’une petite projection d’ontologie `Source → Evidence → ReviewCase` avec type de source, provenance, statut et périmètre. Cette ontologie est un concept de la plateforme Apophis, pas un composant de produit Palantir.
- Utilisation intégrée de l’Assurance Workbench comme évaluateur local séparé. Seules les données de cas et de résultat sont évaluées ; aucun module Toolbox n’est appelé automatiquement.
- Tests fail-closed pour les règles de profils/catalogue et la séparation entre sources de simulation et capteurs.
- Chaîne de confiance locale dans `src/apophis_platform/assurance_hardening.py` : signatures de preuves Ed25519 avec identifiant/rotation/révocation de clé, recalcul complet des digests, protection contre les rejeux par nonce/séquence, limites JSON/chemins, validations uniques liées au payload et chaîne d’audit détectant les manipulations.
- File Go limitée : la surcharge est exposée par un signal visible de backpressure/rejet et ne bloque pas sans limite.

## Modèle d’exploitation et limites d’action

Les profils déterminent les adaptateurs et fonctions locales disponibles. Chaque action de cette version est un import local, un contrôle ou un export de preuve. Les objets de validation/décision restent des propositions ou des entrées de revue (`operational_effect: none`). Aucun agent de modèle, aucune prévision live, aucun transfert d’alerte, aucune opération matérielle/hôte, aucun connecteur de production ni aucune route automatisée vers un effet externe n’est activé.

Toutes les capacités Toolbox sont visibles individuellement dans le catalogue mais sont par défaut en mode `catalog-only`. Une exécution future nécessite un adaptateur explicite par module avec schéma d’entrée/sortie, périmètre des droits, chemins autorisés, règles réseau et sous-processus, limites de ressources/délai, sémantique d’erreur et tests. M50 reste un évaluateur de scénarios, M51/M52 des bibliothèques de politiques et M54 une aide à la classification et aux écarts.

## Structure du dépôt

```text
config/profiles.json            Profils produits, sélection et niveaux d’activation
config/product-family-v1.json   Marque ombrelle, Aether Core et quatre lignes produit
config/ontology-model.json      Modèle d’objets et de relations Apophis
registry/toolbox-modules.json   Copie du catalogue complet de modules v0.3.0
src/apophis_platform/           Orchestration des profils, du catalogue et du laboratoire
schemas/                         Enveloppe de preuves interne à la plateforme
build/                           Rapports locaux reproductibles (générés)
```

## Limites par rapport aux systèmes de référence et aux objectifs européens

Palantir Foundry Ontology, Actions, AIP et Apollo servent de modèles de référence architecturaux : objets/liens sémantiques, changements contrôlés explicitement, flux IA avec évaluation/gouvernance et contrôle des versions/déploiements dans des environnements hétérogènes. Ce build ne revendique ni équivalence fonctionnelle ni relation produit avec Palantir.

La dimension européenne est traduite en exigences cibles vérifiables concernant des fournisseurs interchangeables, des contrats ouverts, le partage contrôlé des données, la sémantique, la portabilité et des profils edge/on-prem/disconnected. Le build ne revendique ni souveraineté européenne, ni conformité juridique, ni certification, ni conformité EUCS, ni appartenance à un espace de données. Les preuves opérationnelles, de propriété, juridiques, de sécurité et d’audit nécessaires manquent encore.

## Droits et licence

Les composants appartenant à Apophis sont couverts par la [licence du projet](LICENSE-APOPHIS-SYSTEMS-KAI-VALENTA.md) : la consultation est autorisée ; les copies et modifications internes nécessaires au développement non commercial d’Apophis sont expressément permises. La redistribution, la publication reproduite et l’utilisation commerciale nécessitent une autorisation écrite préalable. Les publications doivent mentionner « Apophis-Systems | Kai Valenta ». Les logiciels tiers, dépendances et marques tierces indépendantes restent soumis à leurs propres droits et licences.

## Vérification et limites

La suite locale couvre le code du build. Les tests upstream existants sont documentés séparément dans `../delivery/BUILD-STATUS.md` : les tests GEIC et adaptateurs ont réussi ; la suite ACSC complète comporte une erreur Showcase reproductible dans le commit de référence inchangé. Les rapports Toolbox documentent des tests isolés de modules et de Workbench, et non une exécution monolithique de la plateforme. Ce build ne constitue ni un audit de sécurité indépendant, ni une validation scientifique, ni un étalonnage de capteurs, ni un audit externe, ni une autorisation de production.

La suite de hardening constitue une démonstration synthétique locale des chemins logiciels implémentés. Le matériel cryptographique reste dans le processus et devra être remplacé par un processus KMS/HSM/de cycle de vie contrôlé pour une exploitation réelle. Les images Kubernetes/conteneurs restent partiellement un point de contrôle de release lorsqu’aucun digest OCI vérifié n’est disponible ; le matériel réel, les capteurs, HIL, SafeStop, le réseau et les tests cryptographiques indépendants ne font pas partie de ce dépôt.
