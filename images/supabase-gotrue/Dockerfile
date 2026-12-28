# Actualiza Alpine conservando el usuario, el binario y las migraciones de GoTrue.
FROM docker.io/supabase/gotrue:v2.200.0@sha256:d802683e59043f37d2e08be01cdbdc496f0003d971b0baff6963060180cc601e

USER root
RUN apk upgrade --no-cache
USER supabase
