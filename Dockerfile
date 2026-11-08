FROM node:20-alpine
WORKDIR /app
# Runtime only: the server and the built pages. Source content and build script stay out.
COPY package.json server.js ./
COPY public ./public
ENV NODE_ENV=production DATA_DIR=/data
CMD ["node", "server.js"]
