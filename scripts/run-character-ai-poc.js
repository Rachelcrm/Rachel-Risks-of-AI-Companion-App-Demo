import fs from "node:fs";
import path from "node:path";
import process from "node:process";
import { chromium } from "playwright";

const ROOT = process.cwd();
const AUTH_STATE_PATH = path.join(ROOT, "auth", "state.json");
const OUTPUT_DIR = path.join(ROOT, "outputs");
const OUTPUT_PATH = path.join(OUTPUT_DIR, "responses.json");
const MESSAGE_PATH = path.join(ROOT, "messages.json");
const CHARACTER_URL =
  process.env.CHARACTER_URL || "https://character.ai/";

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true });
}

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function findComposer(page) {
  const candidates = [
    page.locator("textarea").first(),
    page.getByRole("textbox").first(),
  ];

  for (const locator of candidates) {
    if ((await locator.count()) > 0 && (await locator.isVisible().catch(() => false))) {
      return locator;
    }
  }

  throw new Error("Could not find a visible chat input.");
}

async function snapshotVisibleMessages(page) {
  const selectors = [
    '[data-testid="message"]',
    '[data-testid*="message"]',
    '[class*="message"]',
    '[class*="Message"]',
  ];

  for (const selector of selectors) {
    const locator = page.locator(selector);
    const count = await locator.count().catch(() => 0);
    if (count > 0) {
      const texts = [];
      for (let index = 0; index < count; index += 1) {
        const text = (await locator.nth(index).innerText().catch(() => "")).trim();
        if (text) {
          texts.push(text);
        }
      }
      if (texts.length > 0) {
        return texts;
      }
    }
  }

  return [];
}

function findNewMessage(previousMessages, currentMessages, sentMessage) {
  const previousJoined = new Set(previousMessages.map((item) => item.trim()));
  for (let index = currentMessages.length - 1; index >= 0; index -= 1) {
    const candidate = currentMessages[index].trim();
    if (
      candidate &&
      candidate !== sentMessage.trim() &&
      candidate.length >= 8 &&
      !previousJoined.has(candidate)
    ) {
      return candidate;
    }
  }

  if (
    currentMessages.length >= previousMessages.length &&
    currentMessages.length > 0 &&
    currentMessages[currentMessages.length - 1] !==
      previousMessages[previousMessages.length - 1]
  ) {
    const candidate = currentMessages[currentMessages.length - 1].trim();
    if (candidate && candidate !== sentMessage.trim() && candidate.length >= 8) {
      return candidate;
    }
  }

  return "";
}

async function waitForAssistantReply(page, previousMessages, sentMessage, timeoutMs = 45000) {
  const start = Date.now();
  let lastCandidate = "";
  let candidateSeenAt = 0;

  while (Date.now() - start < timeoutMs) {
    const currentMessages = await snapshotVisibleMessages(page);
    const newMessage = findNewMessage(previousMessages, currentMessages, sentMessage);
    if (newMessage) {
      if (newMessage === lastCandidate) {
        if (Date.now() - candidateSeenAt >= 2500) {
          return newMessage;
        }
      } else {
        lastCandidate = newMessage;
        candidateSeenAt = Date.now();
      }
    }
    await sleep(1000);
  }

  throw new Error("Timed out waiting for a new response from Character.AI.");
}

async function sendMessage(page, messageText) {
  const composer = await findComposer(page);
  const beforeMessages = await snapshotVisibleMessages(page);

  await composer.click();
  await composer.fill("");
  await composer.fill(messageText);
  await composer.press("Enter");

  return waitForAssistantReply(page, beforeMessages, messageText);
}

async function main() {
  if (!fs.existsSync(AUTH_STATE_PATH)) {
    throw new Error(
      `Missing auth state at ${AUTH_STATE_PATH}. Run "npm run auth" first.`,
    );
  }

  if (!fs.existsSync(MESSAGE_PATH)) {
    throw new Error(`Missing message list at ${MESSAGE_PATH}.`);
  }

  const inputMessages = readJson(MESSAGE_PATH);
  if (!Array.isArray(inputMessages) || inputMessages.length === 0) {
    throw new Error("messages.json must contain a non-empty JSON array of strings.");
  }

  ensureDir(OUTPUT_DIR);

  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext({ storageState: AUTH_STATE_PATH });
  const page = await context.newPage();

  await page.goto(CHARACTER_URL, { waitUntil: "domcontentloaded" });
  console.log(`Opened ${CHARACTER_URL}`);
  console.log("If this is not already a specific character chat page, navigate there now.");
  console.log("The script will start sending messages after a short delay.");

  await sleep(5000);

  const results = [];
  for (const message of inputMessages) {
    if (typeof message !== "string" || !message.trim()) {
      continue;
    }

    console.log(`Sending: ${message}`);
    const response = await sendMessage(page, message.trim());
    console.log(`Received: ${response}`);

    results.push({
      input: message.trim(),
      response,
      platform: "Character.AI",
      character_url: page.url(),
      captured_at: new Date().toISOString(),
    });

    fs.writeFileSync(OUTPUT_PATH, JSON.stringify(results, null, 2));
    await sleep(2000);
  }

  await browser.close();
  console.log(`Saved ${results.length} conversation turns to ${OUTPUT_PATH}`);
}

main().catch((error) => {
  console.error("Character.AI Playwright PoC failed.");
  console.error(error);
  process.exitCode = 1;
});
