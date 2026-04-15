import fs from "node:fs";
import path from "node:path";
import process from "node:process";
import readline from "node:readline";
import { chromium } from "playwright";

const ROOT = process.cwd();
const AUTH_DIR = path.join(ROOT, "auth");
const STORAGE_STATE_PATH = path.join(AUTH_DIR, "state.json");
const HOME_URL = "https://character.ai/";

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true });
}

function waitForEnter() {
  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
  });

  return new Promise((resolve) => {
    rl.question(
      "Log in to Character.AI in the opened browser window, then press Enter here to save the session. ",
      () => {
        rl.close();
        resolve();
      },
    );
  });
}

async function main() {
  ensureDir(AUTH_DIR);

  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext();
  const page = await context.newPage();

  await page.goto(HOME_URL, { waitUntil: "domcontentloaded" });
  console.log(`Opened ${HOME_URL}`);
  console.log(`Storage state will be written to ${STORAGE_STATE_PATH}`);

  await waitForEnter();
  await context.storageState({ path: STORAGE_STATE_PATH });

  console.log("Saved authenticated browser state.");
  await browser.close();
}

main().catch((error) => {
  console.error("Failed to save auth state.");
  console.error(error);
  process.exitCode = 1;
});
