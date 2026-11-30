FROM docker.io/library/maven:3-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -q -B dependency:go-offline
COPY src ./src
RUN mvn -q -B -DskipTests package

FROM docker.io/library/eclipse-temurin:25-jre
WORKDIR /app
COPY --from=build /src/target/case-service.jar app.jar
# OpenShift runs with a random UID in group 0
RUN chgrp -R 0 /app && chmod -R g=u /app
USER 1001
EXPOSE 8002
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "/app/app.jar"]
