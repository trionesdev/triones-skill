FROM amazoncorretto:21-alpine AS builder
RUN apk add --no-cache maven
WORKDIR /build
COPY . .
RUN mvn -B clean package -DskipTests

FROM amazoncorretto:21-alpine
ENV TZ=Asia/Shanghai
ENV JAVA_OPTS="-Xms512m -Xmx1g -XX:+UseG1GC -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/data/logs"
RUN apk add --no-cache tzdata && mkdir -p /workspace /data/logs
WORKDIR /workspace
COPY --from=builder /build/serve/target/backend-serve.jar ./
EXPOSE 8080
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar backend-serve.jar"]
