FROM node:22-bookworm-slim AS build
WORKDIR /workspace/apps/web
COPY package*.json ./
RUN npm ci
COPY --from=kitchen_demo . /workspace/packages/kitchen-demo
COPY . .
ARG NEXT_PUBLIC_SITE_URL
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_MCP_URL
ARG NEXT_PUBLIC_CONTACT_EMAIL
ARG NEXT_PUBLIC_STREAM_URL
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-bookworm-slim
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:0.9.1 /lambda-adapter /opt/extensions/lambda-adapter
WORKDIR /opt/site
ENV NODE_ENV=production PORT=8080 HOSTNAME=0.0.0.0 NEXT_TELEMETRY_DISABLED=1
COPY --from=build /workspace/apps/web/.next/standalone ./
COPY --from=build /workspace/apps/web/.next/static ./.next/static
COPY --from=build /workspace/apps/web/public ./public
# Next's incremental cache needs a writable directory on Lambda.
CMD ["sh","-c","mkdir -p /tmp/site && cp -a /opt/site/. /tmp/site/ && exec node /tmp/site/server.js"]
