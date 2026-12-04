FROM eclipse-temurin:17-jre
COPY backend/target/app.jar /app.jar
USER 1000
ENTRYPOINT ["java", "-jar", "/app.jar"]
