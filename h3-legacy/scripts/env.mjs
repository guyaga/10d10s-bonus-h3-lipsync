// Shared helpers: API keys from the environment or a .env file in the current folder, and tool locations.
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

export function key(name) {
  if (process.env[name]) return process.env[name];
  for (const f of [path.join(process.cwd(), ".env"), path.join(os.homedir(), ".h3-lipsync", ".env")]) {
    if (!fs.existsSync(f)) continue;
    const m = fs.readFileSync(f, "utf8").match(new RegExp(`^\\s*${name}\\s*=\\s*(\\S+)`, "m"));
    if (m) return m[1].replace(/^["']|["']$/g, "");
  }
  throw new Error(`${name} is not set (env var or .env in ${process.cwd()} or ~/.h3-lipsync/.env)`);
}

export const HOME = process.env.H3LS_HOME || path.join(os.homedir(), ".h3-lipsync");
export const VENV_PY = process.platform === "win32" ? path.join(HOME, "venv", "Scripts", "python.exe") : path.join(HOME, "venv", "bin", "python");
export const SCRIPTS = path.dirname(fileURLToPath(import.meta.url));
