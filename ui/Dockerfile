FROM docker.io/library/node:22-slim AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Unprivileged nginx (port 8080) runs under OpenShift's random UID.
FROM docker.io/nginxinc/nginx-unprivileged:1.29-alpine
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /src/dist /usr/share/nginx/html
ENV PIPELINE_API_URL=http://pipeline-api:8001 CASE_SERVICE_URL=http://case-service:8002
EXPOSE 8080
