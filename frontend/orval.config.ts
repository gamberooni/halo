import { defineConfig } from "orval";

export default defineConfig({
  booking: {
    input: "http://localhost:8000/openapi.json",
    output: {
      target: "./src/api/generated/api.ts",
      client: "axios",
      headers: true,
      override: {
        mutator: {
          path: "./src/api/axios-instance.ts",
          name: "customInstance",
        },
      },
    },
  },
});
