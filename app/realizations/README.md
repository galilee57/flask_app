# Projets et réalisations

La page publique `/pro` présente le profil professionnel. Le catalogue complet est accessible à `/realizations/?view=all`. Les anciennes pages par domaine redirigent vers `/pro`.

- `routes.py` : routes et contrôle d’accès.
- `content.py` : lecture des sources Markdown et préparation des sections.
- `templates/realizations/` : catalogue, études et composants.
- `static/` : médias et JavaScript de cette nouvelle version.

Conformément au socle commun du portfolio, les sources FR/EN restent sous `app/main/content/docs/realizations/`, les fiches d’information sous `app/main/content/docs/projects/realizations.*.md` et les styles Tailwind sous `app/main/styles/projects/realizations.css`, importés dans le bundle partagé. Consulter le README des sources pour les modifier.
