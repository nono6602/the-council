import http from "node:http";
import { readFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const runtimeRoot = path.dirname(fileURLToPath(import.meta.url));
const siteRoot = path.join(runtimeRoot, "site");
const backendHost = "127.0.0.1";
const backendPort = 8791;
const listenHost = "127.0.0.1";
const listenPort = 5173;

const contentTypes = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".ico": "image/x-icon",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".map": "application/json; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".ttf": "font/ttf",
  ".webp": "image/webp",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};

function proxyToBackend(request, response) {
  const upstream = http.request(
    {
      hostname: backendHost,
      port: backendPort,
      method: request.method,
      path: request.url,
      headers: {
        ...request.headers,
        host: `${backendHost}:${backendPort}`,
      },
    },
    (upstreamResponse) => {
      response.writeHead(
        upstreamResponse.statusCode ?? 502,
        upstreamResponse.headers,
      );
      upstreamResponse.pipe(response);
    },
  );

  upstream.on("error", (error) => {
    console.error(
      new Date().toISOString(),
      "backend proxy error",
      error?.message || error,
    );
    if (!response.headersSent) {
      response.writeHead(502, { "Content-Type": "application/json" });
    }
    response.end(
      JSON.stringify({
        detail: "THE COUNCIL backend is temporarily unavailable.",
      }),
    );
  });

  request.pipe(upstream);
}

async function serveStatic(request, response, url) {
  if (request.method !== "GET" && request.method !== "HEAD") {
    response.writeHead(405, { Allow: "GET, HEAD" });
    response.end("Method not allowed");
    return;
  }

  let pathname;
  try {
    pathname = decodeURIComponent(url.pathname);
  } catch {
    response.writeHead(400);
    response.end("Invalid URL");
    return;
  }

  const relativePath = pathname.replace(/^\/+/, "");
  let filePath = path.resolve(siteRoot, relativePath);
  const isInsideSite =
    filePath === siteRoot || filePath.startsWith(`${siteRoot}${path.sep}`);

  if (!isInsideSite) {
    response.writeHead(403);
    response.end("Forbidden");
    return;
  }

  try {
    const fileStat = await stat(filePath);
    if (fileStat.isDirectory()) {
      filePath = path.join(filePath, "index.html");
    }
  } catch {
    if (path.extname(pathname)) {
      response.writeHead(404);
      response.end("Not found");
      return;
    }
    filePath = path.join(siteRoot, "index.html");
  }

  try {
    const body = await readFile(filePath);
    const extension = path.extname(filePath).toLowerCase();
    response.writeHead(200, {
      "Content-Type": contentTypes[extension] || "application/octet-stream",
      "Content-Length": body.byteLength,
      "Cache-Control": extension === ".html" ? "no-cache" : "public, max-age=31536000, immutable",
    });
    if (request.method === "HEAD") {
      response.end();
    } else {
      response.end(body);
    }
  } catch (error) {
    console.error(
      new Date().toISOString(),
      "static file error",
      request.url,
      error?.message || error,
    );
    response.writeHead(404);
    response.end("Not found");
  }
}

const server = http.createServer((request, response) => {
  const url = new URL(request.url || "/", `http://${listenHost}:${listenPort}`);
  if (url.pathname === "/api" || url.pathname.startsWith("/api/")) {
    proxyToBackend(request, response);
    return;
  }
  void serveStatic(request, response, url);
});

server.on("error", (error) => {
  console.error(new Date().toISOString(), "server error", error);
  process.exit(1);
});

server.listen(listenPort, listenHost, () => {
  console.log(
    new Date().toISOString(),
    `THE COUNCIL local preview ready at http://${listenHost}:${listenPort}`,
  );
});

function shutdown() {
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 1500).unref();
}

process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);
