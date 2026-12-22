import type { Page } from "@playwright/test";
import path from "node:path";

/**
 * Saves a named portfolio screenshot when E2E_SCREENSHOTS points to a directory (local only, never CI).
 * Without it this does nothing, so tests behave the same in CI.
 */
export async function evidence(page: Page, name: string): Promise<void> {
  const dir = process.env.E2E_SCREENSHOTS;
  if (!dir) return;
  await page.screenshot({ path: path.join(dir, `${name}.png`) });
}
