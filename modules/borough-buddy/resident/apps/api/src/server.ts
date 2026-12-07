import "dotenv/config";
import { access } from "node:fs/promises";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import cors from "@fastify/cors";
import staticFiles from "@fastify/static";
import Fastify from "fastify";
import { fromNodeHeaders } from "better-auth/node";
import { apiPool, closePools } from "@boroughbuddy/db";
import { v7 } from "uuid";
import { auth, authBaseURL, clientOrigin } from "./auth.js";
import { registerRoutes } from "./routes.js";

const port = Number(process.env.PORT ?? process.env.API_PORT ?? 4000);
const host = process.env.API_HOST ?? "0.0.0.0";

const app = Fastify({
  logger: {
    level: process.env.NODE_ENV === "production" ? "info" : "debug",
    redact: {
      paths: [
        "req.headers.authorization",
        "req.headers.cookie",
        "req.body",
        "req.query",
      ],
      censor: "[redacted]",
    },
  },
  genReqId: () => v7(),
  requestIdHeader: false,
  disableRequestLogging: true,
});

await app.register(cors, {
  origin: clientOrigin,
  credentials: true,
  methods: ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
  allowedHeaders: ["Content-Type", "Authorization", "X-Requested-With"],
});

app.addHook("onResponse", async (request, reply) => {
  request.log.info(
    { route: request.routeOptions.url, statusCode: reply.statusCode },
    "Request completed",
  );
});

app.get("/health", async () => ({ status: "ok" }));

app.route({
  method: ["GET", "POST"],
  url: "/api/auth/*",
  async handler(request, reply) {
    try {
      const url = new URL(authBaseURL);
      const requestTarget = new URL(request.url, url);
      url.pathname = requestTarget.pathname;
      url.search = requestTarget.search;
      const headers = fromNodeHeaders(request.headers);
      const req = new Request(url.toString(), {
        method: request.method,
        headers,
        ...(request.body === undefined
          ? {}
          : { body: JSON.stringify(request.body) }),
      });
      const response = await auth.handler(req);
      reply.status(response.status);
      response.headers.forEach((value, key) => {
        if (key.toLowerCase() !== "set-cookie") reply.header(key, value);
      });
      const cookies = response.headers.getSetCookie();
      if (cookies.length > 0) reply.header("set-cookie", cookies);
      return reply.send(Buffer.from(await response.arrayBuffer()));
    } catch {
      request.log.error(
        { code: "AUTH_FAILURE" },
        "Authentication request failed",
      );
      return reply.code(500).type("application/problem+json").send({
        type: "about:blank",
        title: "Authentication request failed",
        status: 500,
        code: "AUTH_FAILURE",
      });
    }
  },
});

registerRoutes(app);

if (process.env.BOROUGH_BUDDY_SERVE_WEB === "true") {
  const root = process.env.BOROUGH_BUDDY_WEB_ROOT
    ? resolve(process.env.BOROUGH_BUDDY_WEB_ROOT)
    : fileURLToPath(new URL("../../mobile/dist", import.meta.url));
  await access(join(root, "index.html"));
  await app.register(staticFiles, { root, cacheControl: false });
  app.setNotFoundHandler((request, reply) => {
    const path = request.url.split("?")[0] ?? "";
    const isPage =
      /^\/(?:welcome|onboarding|groups|messages|notifications|profile|events\/[\w-]+)\/?$/.test(
        path,
      );
    if (isPage && (request.method === "GET" || request.method === "HEAD")) {
      return reply.header("cache-control", "no-cache").sendFile("index.html");
    }
    return reply.code(404).type("application/problem+json").send({
      type: "about:blank",
      title: "Not found",
      status: 404,
    });
  });
}

app.setErrorHandler((error, request, reply) => {
  const statusCode =
    typeof error === "object" &&
    error !== null &&
    "statusCode" in error &&
    typeof error.statusCode === "number"
      ? error.statusCode
      : undefined;
  const status = statusCode && statusCode < 500 ? statusCode : 500;
  const code = status === 500 ? "INTERNAL_ERROR" : "REQUEST_ERROR";
  request.log.error({ code, statusCode: status }, "Request failed");
  return reply
    .code(status)
    .type("application/problem+json")
    .send({
      type: "about:blank",
      title:
        status === 500
          ? "Something went wrong"
          : "Request could not be completed",
      status,
      code,
    });
});

try {
  await apiPool.query("select 1");
  await app.listen({ port, host });
  app.log.info({ host, port }, "Borough Buddy API listening");
} catch {
  app.log.error({ code: "API_START_FAILED" }, "API failed to start");
  await closePools();
  process.exitCode = 1;
}

const shutdown = async () => {
  await app.close();
  await closePools();
};
process.once("SIGINT", () => void shutdown());
process.once("SIGTERM", () => void shutdown());
