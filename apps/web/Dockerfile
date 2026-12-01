FROM node:22-bookworm-slim AS build
WORKDIR /site
COPY package*.json ./
RUN npm ci
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-bookworm-slim
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:0.9.1 /lambda-adapter /opt/extensions/lambda-adapter
WORKDIR /opt/site
ENV NODE_ENV=production PORT=8080 HOSTNAME=0.0.0.0 NEXT_TELEMETRY_DISABLED=1
COPY --from=build /site/.next/standalone ./
COPY --from=build /site/.next/static ./.next/static
COPY --from=build /site/public ./public
# Next's incremental cache needs a writable directory on Lambda.
CMD ["sh","-c","mkdir -p /tmp/site && cp -a /opt/site/. /tmp/site/ && exec node /tmp/site/server.js"]
