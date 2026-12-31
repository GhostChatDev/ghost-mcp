import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
export const HUB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
export const temp = () => fs.mkdtempSync(path.join(os.tmpdir(), "ghost-test-"));
