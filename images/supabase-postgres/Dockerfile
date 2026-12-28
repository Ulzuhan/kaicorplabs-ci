# Base de la identidad: supabase/postgres sin las CVE de Alpine que ya tienen arreglo.
# Postgres y sus extensiones vienen de Nix (/nix/store) y no son paquetes de apk: el
# apk upgrade solo toca los paquetes del sistema (OpenSSL 3.5, busybox…), no el binario
# de Postgres, las extensiones ni el formato de los datos. El workflow lo comprueba.
# El origen va fijado por digest completo: el índice multiarch aprobado para esta versión.
FROM docker.io/supabase/postgres:17.12.0.013@sha256:1609fec2bcbc10119c7d67684ac7f8e673c32eab4abdf04e3603bb6cfe844138

RUN apk upgrade --no-cache
