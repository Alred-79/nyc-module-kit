import nodemailer from "nodemailer";

const host = process.env.SMTP_HOST ?? "localhost";
const port = Number(process.env.SMTP_PORT ?? 1025);
const secure = process.env.SMTP_SECURE === "true";
const from =
  process.env.EMAIL_FROM ??
  process.env.SMTP_FROM ??
  "Borough Buddy <hello@boroughbuddy.local>";
const resendKey = process.env.RESEND_API_KEY;
const smtpUser = process.env.SMTP_USER;
const smtpPassword = process.env.SMTP_PASSWORD;

const transport = nodemailer.createTransport({
  host,
  port,
  secure,
  requireTLS: process.env.NODE_ENV === "production" && !secure,
  ...(smtpUser && smtpPassword
    ? { auth: { user: smtpUser, pass: smtpPassword } }
    : {}),
});

export async function sendSignInCode(
  email: string,
  code: string,
): Promise<void> {
  const message = {
    from,
    to: email,
    subject: "Your Borough Buddy sign-in code",
    text:
      "Your sign-in code is " +
      code +
      ". It expires in 5 minutes. If you did not request it, you can ignore this email.",
    html:
      '<p>Your Borough Buddy sign-in code is:</p><p style="font-size:28px;font-weight:700;letter-spacing:8px">' +
      code +
      "</p><p>It expires in 5 minutes. If you did not request it, you can ignore this email.</p>",
  };
  if (resendKey) {
    const response = await fetch("https://api.resend.com/emails", {
      method: "POST",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
      headers: {
        Authorization: `Bearer ${resendKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ ...message, to: [email] }),
    });
    if (!response.ok) throw new Error("email_delivery_failed");
    return;
  }
  await transport.sendMail(message);
}
