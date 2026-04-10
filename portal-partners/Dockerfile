# Etapa 1: Construcción
FROM node:18-alpine AS builder

WORKDIR /app

# Copiar archivos de dependencias
COPY package*.json ./
RUN npm ci

# Copiar el resto del código y construir la app
COPY . .
RUN npm run build

# Etapa 2: Servidor Web Ligero
FROM nginx:alpine

# Copiar la build de React al directorio de nginx
COPY --from=builder /app/dist /usr/share/nginx/html

# (Opcional) Copiar configuración personalizada para SPA routing (redireccionar al index.html)
# Vite genera apps SPA, necesitamos que nginx siempre sirva index.html para rutas que no sean archivos fisicos.
RUN echo 'server { \
    listen 3000; \
    location / { \
        root /usr/share/nginx/html; \
        index index.html index.htm; \
        try_files $uri $uri/ /index.html; \
    } \
}' > /etc/nginx/conf.d/default.conf

# Exponer el puerto 3000 como se solicitó
EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
