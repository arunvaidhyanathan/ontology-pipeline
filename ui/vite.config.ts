import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

// Reads the repo-root .env so the UI proxies to the same ports the services use.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, "..", "");
  const pipeline = env.PIPELINE_API_URL || "http://localhost:8001";
  const cases = env.CASE_SERVICE_URL || "http://localhost:8002";
  return {
    plugins: [react()],
    resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
    server: {
      port: 5173,
      proxy: {
        "/api/v1": pipeline,      // pipeline-api (Python): auth, ingest, graph, search, ontology
        "/api": cases,            // case-service (Spring Boot): cases, workflow, tasks
      },
    },
  };
});
