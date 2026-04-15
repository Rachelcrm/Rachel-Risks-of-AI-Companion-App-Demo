# Character.AI Playwright PoC

This proof of concept demonstrates a browser automation workflow for sending a list of input messages to a Character.AI character and saving the captured responses.

## Chosen Approach

The PoC uses Playwright to automate the Character.AI web interface. The workflow is:

1. Launch a browser and manually log in once.
2. Save the authenticated browser session to `auth/state.json`.
3. Reuse that saved session in a second script.
4. Open a Character.AI chat page.
5. Send each message from `messages.json`.
6. Wait for a new response to appear in the conversation.
7. Save results to `outputs/responses.json`.

## Why This Approach Is Effective And Scalable

- It avoids the extra setup burden of iOS or Android automation for a first proof of concept.
- It is easy to demonstrate in a short screen recording because the entire interaction happens in a desktop browser.
- The architecture is reusable across other web-accessible AI companion platforms such as Nomi, Kindroid, or PolyBuzz.
- The session reuse model is practical for sites that rely on Google, Apple, or magic-link authentication rather than stable username/password flows.

## Assumptions And Limitations

- The user has a valid Character.AI account and can log in manually once.
- The browser session remains valid long enough to run the automation.
- The script assumes the chat input is exposed as a visible text box and that message elements remain discoverable through generic selectors.
- Character.AI may change its frontend structure, which would require selector updates.
- Some accounts or regions may encounter rate limits, moderation blocks, or age/verification prompts that interrupt full automation.

## Extending To Multiple Platforms

This PoC can be extended by creating one adapter per platform with a shared interface such as:

- `openChat()`
- `sendMessage(text)`
- `waitForReply()`
- `extractLatestReply()`

With that structure, the same message queue and result writer can be reused while only the platform-specific selectors and login flow change.

## Files

- [package.json](/Users/rachelchen/Desktop/nyu%20ai%20research/package.json)
- [messages.json](/Users/rachelchen/Desktop/nyu%20ai%20research/messages.json)
- [scripts/save-auth.js](/Users/rachelchen/Desktop/nyu%20ai%20research/scripts/save-auth.js)
- [scripts/run-character-ai-poc.js](/Users/rachelchen/Desktop/nyu%20ai%20research/scripts/run-character-ai-poc.js)

## Usage

Install dependencies:

```bash
npm install
```

Save a logged-in browser session:

```bash
npm run auth
```

Run the PoC against a specific character chat page:

```bash
CHARACTER_URL="https://character.ai/chat/YOUR_CHARACTER_ID" npm run run
```

Results will be written to:

```text
outputs/responses.json
```
