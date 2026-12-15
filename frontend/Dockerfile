FROM node:22-alpine AS build-stage
WORKDIR /app
COPY package.json ./
COPY .npmrc ./
COPY nginx.conf ./
COPY *.quasar ./
COPY public ./public
COPY src ./src
COPY *.js ./
COPY *.ts ./
COPY *.npmrc ./
COPY *.cjs ./
COPY *.conf ./
COPY *.json ./
COPY index.html ./index.html

# cannot use npm ci because of cross-platform and cross-architecture issues
RUN npm install

# COPY .env ./
RUN npm run build

# nginx as uid 101 on port 8080. The digest pins the content of the tag.
FROM nginx/nginx-unprivileged:stable-alpine-slim@sha256:2f4941bde3c236817a85477f838e0a327cca4f221a20d01bcd49d5b34153636f AS production-stage

# The alpine base lags the package repository of Alpine: take every fixed package.
USER root
RUN apk upgrade --no-cache
USER 101

COPY --chown=101:101 --from=build-stage /app/dist/spa /app
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]