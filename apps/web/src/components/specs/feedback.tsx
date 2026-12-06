"use client";
import { SITE_NAME } from "@/lib/site";
import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import { jsonHeaders } from "@/lib/json-headers";
type Props = {
  stack?: 1 | 2 | 3;
  record: string | null;
  clause: string | null;
  title: string;
  edition: string;
};
export function FeedbackForm({
  record,
  clause,
  title,
  edition,
  stack = 1,
}: Props) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [receipt, setReceipt] = useState("");
  const token = useRef("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const comment = String(form.get("comment") || "").trim();
    if (!comment) {
      setError("Write a comment before sending.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      token.current ||= crypto.randomUUID();
      const raw = JSON.stringify({
        stack,
        edition,
        record,
        clause,
        comment,
        token: token.current,
      });
      const res = await fetch("/api/spec-feedback", {
        method: "POST",
        headers: await jsonHeaders(raw),
        body: raw,
      });
      if (!res.ok) throw new Error();
      const data = await res.json();
      if (typeof data.receipt !== "string") throw new Error();
      setReceipt(data.receipt);
    } catch {
      setError(
        "We couldn’t confirm delivery. Your comment is still here. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }
  const scope = ["Stack " + stack, edition, record, clause].filter(Boolean).join(" · ");
  if (receipt)
    return (
      <section className="sp-form" role="status">
        <h2>Comment received</h2>
        <p>
          Your feedback has been saved for {SITE_NAME} review.
        </p>
        <p>{scope}</p>
        <p>
          Reference <code>{receipt}</code>
        </p>
        <Link href={stack === 2 ? "/specs" : "/specs/stack" + stack}>Return to specifications →</Link>
      </section>
    );
  return (
    <form className="sp-form" onSubmit={submit}>
      <div className="sp-note">
        <strong>{title}</strong>
        <p>{scope}</p>
      </div>
      <label htmlFor="comment">Your comment</label>
      <textarea
        id="comment"
        name="comment"
        maxLength={4000}
        required
        rows={7}
        aria-describedby="comment-help"
      />
      <p id="comment-help">
        Up to 4,000 characters. Comments go privately to {SITE_NAME} reviewers.
        Please leave out personal health information and private commercial
        terms.
      </p>
      <button className="sp-action" type="submit" disabled={busy}>
        {busy ? "Sending…" : "Send comment"}
      </button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

