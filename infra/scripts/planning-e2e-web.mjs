import { cp, mkdir, mkdtemp, symlink, writeFile } from "node:fs/promises";
import path from "node:path";
import { createRequire } from "node:module";
import { spawn } from "node:child_process";

const appDirectory = path.resolve(import.meta.dirname, "../../apps/web");
const require = createRequire(path.join(appDirectory, "package.json"));
const artifactsDirectory = path.resolve(appDirectory, "../../test-results");
await mkdir(artifactsDirectory, { recursive: true });
const snapshotDirectory = await mkdtemp(path.join(artifactsDirectory, "planning-e2e-app-"));
await Promise.all(
  ["src", "public", "package.json", "tsconfig.json", "postcss.config.mjs"].map((entry) =>
    cp(path.join(appDirectory, entry), path.join(snapshotDirectory, entry), { recursive: true }),
  ),
);
await symlink(
  path.join(appDirectory, "node_modules"),
  path.join(snapshotDirectory, "node_modules"),
  "junction",
);
await writeFile(
  path.join(snapshotDirectory, "next.config.mjs"),
  'export default { allowedDevOrigins: ["127.0.0.1"] };\n',
);
const child = spawn(
  process.execPath,
  [
    require.resolve("next/dist/bin/next"),
    "dev",
    snapshotDirectory,
    "--webpack",
    "--port",
    "3101",
    "--hostname",
    "127.0.0.1",
  ],
  { cwd: snapshotDirectory, stdio: "inherit", env: process.env },
);
child.on("exit", (code) => process.exit(code ?? 0));
process.on("SIGTERM", () => child.kill());
process.on("SIGINT", () => child.kill());
