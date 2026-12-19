# 1. faza: Node pravi produkcijski build (statični HTML/JS/CSS u dist/)
FROM node:24-alpine AS build

WORKDIR /app

# Zavisnosti pre koda, da Docker kešira ovaj sloj dok se package*.json ne promeni
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Adresa Engine-a se "upeče" u JS pri build-u (Vite zameni import.meta.env.VITE_API_URL).
# Za pokretanje na više računara ovde ide adresa računara na kom radi Engine.
ARG VITE_API_URL=http://localhost:5000
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# 2. faza: nginx samo servira gotove fajlove; Node nije potreban u konačnoj slici
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
