# Base de la identidad: supabase/postgres sin las CVE de Alpine que ya tienen arreglo.
# Postgres y sus extensiones vienen de Nix (/nix/store) y no son paquetes de apk: el
# apk upgrade solo toca los paquetes del sistema (OpenSSL 3.5, busybox…), no el binario
# de Postgres, las extensiones ni el formato de los datos. El workflow lo comprueba.
# El origen va fijado por digest completo: el índice que corre en producción.
FROM docker.io/supabase/postgres:17.12.0.005@sha256:df59ef0172dec80053ea186542ba12c8719bb5ca38abbecffd6b7cd6b4075994

RUN apk upgrade --no-cache
