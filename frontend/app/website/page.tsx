"use client";
import { Desk, EvidenceForm } from "../desk";
export default function WebsiteEvidence() {
  return (
    <Desk>
      <h1>Check a website</h1>
      <p>
        Start with a public page or <a href="/cases">open an existing case</a>{" "}
        and choose Website under Update evidence.
      </p>
      <div style={{ maxWidth: 740, marginTop: 28 }}>
        <EvidenceForm website />
      </div>
    </Desk>
  );
}
