FROM node:22-slim
WORKDIR /app
COPY package*.json .
RUN npm ci
COPY . .
RUN npm run build
USER node
CMD ["npm","start"]
