---
title: Projets & réalisations
---

## Relier mes compétences à des réalisations concrètes

La première version de cette page, publiée en 2025, donnait un aperçu de mes projets. Elle manquait toutefois de précision pour comprendre mon rôle, les compétences mobilisées et les résultats obtenus. En consultant d’autres portfolios, j’ai choisi de documenter chaque projet dans une fiche pour mieux rendre compte de la diversité de mes expériences. Le menu de filtres permet désormais de retrouver les projets qui vous intéressent.

## Documenter les projets en préservant leur confidentialité

J’ai utilisé Codex et, pour mes données professionnelles, Copilot, afin de faire le bilan de mes projets à partir des documents que j’avais réunis au fil du temps. Ces sources comprenaient des documents de suivi, des courriels et des échanges Teams. Avant publication, il fallait anonymiser les projets et les sources pour préserver la confidentialité des informations.

J’ai développé un agent doté de trois compétences (*skills*) et des outils nécessaires pour les mettre en œuvre.

1. Collecter les informations à partir des sources dont la lecture est autorisée.
2. Anonymiser les informations recueillies.
3. Rédiger chaque fiche selon une structure commune et l’enregistrer en Markdown à l’aide d’un modèle.

Cette première passe a produit une centaine de fiches synthétiques. Je les ai relues une à une et enrichies avec l’aide de ChatGPT. La démarche rappelle, par analogie, le *pooling* dans un réseau neuronal convolutif (CNN). La première passe réduit le volume d’information et fait ressortir les éléments essentiels. La relecture leur redonne du contexte et du détail.

## Interroger le portfolio avec un agent IA

Je voulais aussi montrer concrètement comment je conçois un agent IA. J’ai donc mis en place un système de génération augmentée par la recherche (RAG). Lorsqu’une question est posée, le système recherche les passages pertinents dans les fiches et les fournit au modèle pour qu’il puisse s’appuyer sur ces éléments dans sa réponse.

J’ai testé le modèle LFM3 quantifié sur 4 bits, qui occupe environ 1 Go. Il convenait à cet usage sur mon ordinateur, mais les essais chez l’hébergeur ont révélé des temps de réponse élevés, des réponses irrégulières et des plantages fréquents. J’ai retenu l’API OpenAI pour la version en ligne.

Pour limiter les usages abusifs, j’ai mis en place un plafond de requêtes ainsi que des commandes pour bloquer des adresses IP ou désactiver le service en ligne.

## Adapter ma candidature à un métier ou à une offre

Je développe trois autres fonctions pour évaluer l’adéquation de mon profil avec un métier, analyser sa correspondance avec une offre précise et préparer un CV ciblé qui met en avant les projets les plus pertinents pour cette offre. Ces fonctions resteront sur mon ordinateur afin que je garde la maîtrise de l’utilisation de mes fiches.

Des plateformes comme l’Apec et LinkedIn proposent déjà des outils de ce type. Leurs analyses peuvent rester générales lorsque le CV en ligne résume déjà fortement le parcours. En partant des fiches détaillées, je cherche à mieux expliquer en quoi une expérience répond aux attentes d’un poste.
