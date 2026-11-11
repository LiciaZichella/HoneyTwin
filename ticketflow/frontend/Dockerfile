# 1) compilazione dell'app React
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=http://localhost:3000
ENV VITE_API_URL=$VITE_API_URL
ARG VITE_SCUDO_URL=
ENV VITE_SCUDO_URL=$VITE_SCUDO_URL
RUN npm run build

# 2) file statici serviti da nginx, con il rimando a index.html per React Router
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
