FROM node:18-alpine
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci --silent || npm install --silent
COPY . .
ENV PORT=3000
EXPOSE 3000
CMD ["npm", "run", "dev"]