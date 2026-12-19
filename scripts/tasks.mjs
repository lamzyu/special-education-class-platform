import { closeSync, openSync } from "node:fs";
import { join } from "node:path";
import { pnpm, python, root, run } from "./process.mjs";

const migrate = [
  "--package",
  "classroom-api",
  "alembic",
  "-c",
  join(root, "backend/alembic.ini"),
  "upgrade",
  "head",
];
async function generateTypes(schema, output) {
  // The CLI's file resolver fails on percent-encoded Windows project paths.
  const input = openSync(join(root, "contracts/generated", schema), "r");
  try {
    await pnpm(["exec", "openapi-typescript", "-o", join(root, "frontend/src/api/generated", output)], {
      stdio: [input, "inherit", "inherit"],
    });
  } finally {
    closeSync(input);
  }
}

const tasks = {
  "db:up": () =>
    run("docker", [
      "compose",
      "--project-name",
      "classroom_handoff_20261114",
      "--env-file",
      join(root, ".env"),
      "-f",
      join(root, "infra/compose.dev.yml"),
      "up",
      "-d",
      "--wait",
    ]),
  "db:migrate": () => python(migrate),
  "db:seed": () =>
    python([
      "--package",
      "classroom-api",
      "python",
      "-m",
      "classroom_api.seed",
    ]),
  "demo:lesson": () =>
    python([
      "--package",
      "classroom-api",
      "python",
      "-m",
      "classroom_api.demo",
    ]),
  "dev:api": () =>
    python([
      "--package",
      "classroom-api",
      "uvicorn",
      "classroom_api.main:create_app",
      "--factory",
      "--host",
      "127.0.0.1",
      "--port",
      "8000",
    ]),
  "dev:agent": () =>
    python([
      "--package",
      "classroom-agent",
      "uvicorn",
      "classroom_agent.main:create_app",
      "--factory",
      "--host",
      "127.0.0.1",
      "--port",
      "8001",
    ]),
  "dev:web": () => pnpm(["--filter", "classroom-web", "dev"]),
  "contracts:generate": async () => {
    await python(["python", "scripts/export_contracts.py"]);
    await generateTypes("openapi.json", "schema.d.ts");
    await generateTypes("planned.openapi.json", "planned.d.ts");
  },
  "contracts:check": () => python(["python", "scripts/check_contracts.py"]),
  check: async () => {
    await python(["ruff", "check", "."]);
    await python(["python", "scripts/check_boundaries.py"]);
    await pnpm(["--filter", "classroom-web", "typecheck"]);
    await run(process.execPath, [
      "--test",
      join(root, "frontend/tests/authoring.test.mjs"),
    ]);
    await tasks["contracts:check"]();
    await python(["python", "scripts/check_fixtures.py"]);
    await python(["python", "scripts/prepare_test_db.py"]);
    await python(["pytest", "-q"]);
    await pnpm(["--filter", "classroom-web", "build"]);
  },
};
try {
  const task = tasks[process.argv[2]];
  if (!task) throw new Error(`未知任务：${process.argv[2]}`);
  await task();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
