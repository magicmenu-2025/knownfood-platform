FROM node:22-alpine AS deps
WORKDIR /web
RUN npm install --global pnpm@10.34.9
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

FROM deps AS build
# Only public defaults may be used in client bundles. ECS supplies server configuration at runtime.
ARG NEXT_PUBLIC_LIBREKITCHEN_API_URL
ARG NEXT_PUBLIC_LIBREKITCHEN_WS_URL
ARG NEXT_PUBLIC_KNOWNFOOD_API_URL
ARG NEXT_PUBLIC_MOCK_MODE
ENV NEXT_TELEMETRY_DISABLED=1
COPY . .
RUN pnpm build

FROM node:22-alpine AS runner
WORKDIR /web
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /web/.next/standalone ./
COPY --from=build --chown=node:node /web/.next/static ./.next/static
COPY --from=build --chown=node:node /web/public ./public
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s CMD node -e "fetch('http://127.0.0.1:3000/api/health').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"
CMD ["sh", "-c", "HOSTNAME=0.0.0.0 exec node server.js"]
