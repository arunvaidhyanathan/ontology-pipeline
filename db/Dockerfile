# Liquibase 5 ships without JDBC drivers; add the PostgreSQL one with LPM (official route).
FROM docker.io/liquibase/liquibase:5.0
USER root
RUN lpm add postgresql --global
USER liquibase
COPY changelog /liquibase/changelog
WORKDIR /liquibase/changelog
ENTRYPOINT ["sh", "-c", "liquibase --changelog-file=db.changelog-master.yaml --url=jdbc:postgresql://${DB_HOST}:${DB_PORT}/${DB_NAME} --username=${DB_USER} --password=${DB_PASSWORD} --contexts=${LIQUIBASE_CONTEXTS:-dev} update"]
