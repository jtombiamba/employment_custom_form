const MAILHOG_API = "http://localhost:8025/api/v2/messages";

interface MailHogAddress {
  Mailbox?: string;
  Domain?: string;
}

interface MailHogMessage {
  To: MailHogAddress[];
  From: MailHogAddress;
  Subject: string;
  Content: {
    Headers: Record<string, string[]>;
    Body: string;
  };
}

interface MailHogResponse {
  total: number;
  items: MailHogMessage[];
}

function formatAddress(address: MailHogAddress | undefined): string {
  if (!address) return "";
  return `${address.Mailbox ?? ""}@${address.Domain ?? ""}`;
}

/**
 * Poll the MailHog JSON API until the invitation email for the given
 * interviewee arrives, then extract the magic-link token from its body.
 *
 * The invitation link has the shape:
 *   http://localhost:3000/forms/t/{token}
 */
export async function getMagicToken(
  intervieweeEmail: string,
  timeoutMs = 20_000,
): Promise<string> {
  const started = Date.now();
  let lastError: unknown = null;

  while (Date.now() - started < timeoutMs) {
    try {
      const response = await fetch(MAILHOG_API);
      if (!response.ok) {
        throw new Error(`MailHog API responded ${response.status}`);
      }
      const data = (await response.json()) as MailHogResponse;
      const items = data.items ?? [];

      // Newest first
      const message = [...items]
        .reverse()
        .find((m) =>
          (m.To ?? []).some(
            (to) =>
              formatAddress(to).toLowerCase() === intervieweeEmail.toLowerCase(),
          ),
        );

      if (message) {
        const token = extractToken(message.Content.Body);
        if (token) return token;
      }
    } catch (err) {
      lastError = err;
    }

    await new Promise((resolve) => setTimeout(resolve, 1000));
  }

  throw new Error(
    `Timed out waiting for invitation email to ${intervieweeEmail}` +
      (lastError ? ` (last error: ${String(lastError)})` : ""),
  );
}

function extractToken(body: string): string | null {
  const match = body.match(/\/forms\/t\/([A-Za-z0-9_-]+)/);
  return match ? match[1] : null;
}
