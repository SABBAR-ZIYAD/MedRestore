FROM eclipse-temurin:21.0.13.1_2-jre-ubi9-minimal@sha256:8ab387409bc527261162095ad1693b463c69380684645da5119d39ee32a36e94
WORKDIR /app
COPY target/restoration-service-0.1.0-SNAPSHOT.jar app.jar
USER 1001
EXPOSE 8083
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
