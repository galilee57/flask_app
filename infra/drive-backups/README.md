# Archives PostgreSQL sur Google Drive

Railway lance le conteneur à 02 h 15 UTC. Le service existant
`postgres-pythonanywhere-backups` conserve son nom pour la migration.
Depuis le checkout GitHub staging validé et lié au projet Railway, publier
uniquement ce répertoire avec
`railway up infra/drive-backups --path-as-root --service postgres-pythonanywhere-backups`.
Ne jamais joindre un fichier de configuration rclone au contexte Docker.

Conserver HUB_DATABASE_URL et PORTFOLIO_DATABASE_URL. DRIVE_TOKEN contient
le JSON OAuth de rclone avec refresh_token, obtenu avec le client intégré
et la portée drive.file. Le transmettre par stdin à Railway, jamais dans Git.
Utiliser le même client et le même compte pour retrouver les dossiers.
Le service ne lit plus PYTHONANYWHERE_API_TOKEN.

Vérifier deux lignes « verified » par exécution. Chaque archive est relue
avec pg_restore puis téléchargée et comparée par SHA-256. Chaque base est comparée à sa dernière archive via le SQL produit par pg_restore avec une clé restrict fixe. Les versions identiques consécutives sont ignorées, sans limite de nombre. En cas d’échec de lecture de la copie précédente, une nouvelle copie est privilégiée.
Pour tester une restauration, télécharger le dump depuis database-backups
et lancer pg_restore PostgreSQL 18 avec --exit-on-error --no-owner --no-acl
-d base_de_test fichier.dump sur une base vide isolée.
