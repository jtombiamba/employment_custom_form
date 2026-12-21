# Stage 1: Create the data directory with the correct ownership for the
# tempo runtime user (10001) so named volumes are writable.
FROM busybox:1.36 AS dirbuilder
RUN mkdir -p /var/tempo && \
    chown -R 10001:10001 /var/tempo && \
    chmod 0700 /var/tempo

FROM grafana/tempo:3.0.3

COPY --from=dirbuilder --chown=10001:10001 /var/tempo /var/tempo
COPY tempo-config.yml /etc/tempo/tempo-config.yml

EXPOSE 4317 4318
