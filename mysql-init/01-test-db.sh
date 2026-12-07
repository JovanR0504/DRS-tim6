#!/bin/sh
# Pokreće se SAMO pri prvom kreiranju MySQL volumena.
# Pravi posebnu bazu za automatske testove, da testovi ne brišu razvojne podatke.
mysql -u root -p"$MYSQL_ROOT_PASSWORD" <<SQL
CREATE DATABASE IF NOT EXISTS \`${MYSQL_DATABASE}_test\`;
GRANT ALL PRIVILEGES ON \`${MYSQL_DATABASE}_test\`.* TO '${MYSQL_USER}'@'%';
FLUSH PRIVILEGES;
SQL
