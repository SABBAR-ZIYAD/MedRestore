FROM maven:3.9.11-eclipse-temurin-21@sha256:6fdc855a6ed81d288ca7ca37ac6ff5e9308b612485c0801d70b25a858c83d237 AS build
WORKDIR /workspace
COPY pom.xml ./
COPY services/identity-service/pom.xml services/identity-service/pom.xml
COPY services/asset-service/pom.xml services/asset-service/pom.xml
COPY services/restoration-service/pom.xml services/restoration-service/pom.xml
COPY infrastructure/discovery-server/pom.xml infrastructure/discovery-server/pom.xml
COPY infrastructure/config-server/pom.xml infrastructure/config-server/pom.xml
COPY gateway/pom.xml gateway/pom.xml
COPY services/identity-service/src services/identity-service/src
COPY services/asset-service/src services/asset-service/src
COPY services/restoration-service/src services/restoration-service/src
COPY infrastructure/discovery-server/src infrastructure/discovery-server/src
COPY infrastructure/config-server/src infrastructure/config-server/src
COPY gateway/src gateway/src
RUN mvn -B -ntp package -Dmaven.test.skip=true

FROM eclipse-temurin:21.0.13.1_2-jre-ubi9-minimal@sha256:8ab387409bc527261162095ad1693b463c69380684645da5119d39ee32a36e94
WORKDIR /app
COPY --from=build /workspace/services/restoration-service/target/restoration-service-0.1.0-SNAPSHOT.jar app.jar
USER 1001
EXPOSE 8083
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
