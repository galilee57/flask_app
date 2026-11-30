# Préparer la recherche sémantique PRO sur Railway

La section PRO accueille un formulaire bilingue de recherche sémantique qui complète les filtres actuels. Le premier périmètre proposé affiche des extraits et des liens vers les fiches publiques. La génération de texte reste dans le RAG admin.

## 1. Corpus, pertinence et interface

- Dans `app/realizations/`, construire un index public séparé depuis les versions en vigueur des fiches FR/EN. Pour une entrée sans fiche détaillée, indexer uniquement les champs affichés sur sa carte. Exclure les sources Lab et les variantes inactives. Vérifier la fraîcheur de l’index avant de servir ses extraits.
- Réutiliser le classement par embeddings de `app/core/rag.py`. Étalonner le seuil de pertinence sur des recherches FR/EN et des entrées hors sujet, dont les questions de culture générale et les demandes adressées à un assistant. Renvoyer jusqu’à cinq extraits fidèles aux fiches ou un état sans résultat. La route publique a pour seule opération distante l’embedding de la requête.
- Limiter le corps et la longueur de la saisie avant admission. Soumettre en POST pour garder la saisie hors de l’URL. Rendre les extraits comme texte échappé. Ajouter le formulaire à `catalogue.html`, avec Tailwind v4, états localisés et réponses accessibles sur mobile.

## 2. Quotas et commandes admin

- Ajouter les modèles et une migration Alembic pour les compteurs, les IP bloquées et l’état global. Sur PostgreSQL, réserver le quota par transaction avant l’appel à l’API et compter aussi les appels qui échouent côté prestataire. Les limites initiales proposées sont de 5 recherches par minute et 20 par jour par IP, avec 200 appels par jour au total.
- Normaliser IPv4 et IPv6. Sur Railway, valider la frontière de confiance du proxy et la provenance de `X-Real-IP` sur staging avant d’y fonder le quota. Garder la recherche désactivée si l’identité réseau ou le contrôle d’admission est indisponible.
- Dans `app/core/admin.py`, ajouter une vue de suivi avec les nombres de recherches acceptées et refusées par IP. Réutiliser la session admin et le contrôle CSRF pour bloquer ou débloquer une IP et arrêter ou réactiver la recherche publique. L’arrêt global et le blocage s’appliquent aux nouvelles admissions. Le catalogue et le RAG privé restent accessibles selon leurs règles existantes.
- Conserver les compteurs par IP pendant 7 jours avec une purge planifiée. Conserver les blocages jusqu’à leur levée manuelle. Écarter le texte des recherches de la base et des journaux applicatifs.

## 3. Alerte admin et mail

- Dès un refus lié au quota individuel, afficher « Quota dépassé » sur la ligne de l’IP, avec l’heure du premier dépassement, le nombre de refus et l’action de blocage. Indiquer séparément l’épuisement du plafond global.
- Après 5 refus individuels sur 10 minutes glissantes, créer une notification dans une file persistante. Dédupliquer par IP et appliquer un délai de 24 heures après un envoi accepté. Ajouter un plafond global quotidien de notifications pour borner les envois si plusieurs IP dépassent leur quota.
- Traiter les envois hors du parcours public via une commande dédiée. Utiliser une API HTTPS de mail transactionnel avec une clé d’idempotence et des délais d’attente bornés. Conserver le statut de livraison ou d’échec dans l’admin. Le mail contient un lien vers l’admin et le nombre de refus, sans IP brute ni texte de requête.
- Configurer le prestataire, l’expéditeur vérifié et le destinataire via Railway. En l’absence de configuration, le tableau admin continue de fonctionner. Tester avec un prestataire simulé avant le premier envoi de staging.

## 4. Vérification et mise en service

- Tester les refus hors corpus, l’exclusion des sources privées, l’absence d’appel à la génération, les quotas concurrents sur PostgreSQL, la persistance des blocages et l’autorisation des actions admin.
- Tester l’alerte au premier refus, le passage du seuil de mail, la déduplication entre workers, le plafond global, la reprise après une erreur du prestataire et la purge des compteurs.
- Recompiler Tailwind avec `npm run build:css`, lancer Pytest et vérifier le parcours mobile et desktop en FR/EN.
- Passer par la branche `staging` documentée. Livrer la recherche publique désactivée, valider sur Railway la migration, l’index public, le proxy et les deux canaux d’alerte, puis activer la recherche depuis l’admin.

Références : [Réseau sortant Railway](https://docs.railway.com/networking/outbound-networking) et [en-têtes réseau Railway](https://docs.railway.com/networking/public-networking/specs-and-limits).
