import {
  FileSearch,
  MousePointerClick,
  ListChecks,
  LockKeyhole,
} from "lucide-react";
import Example from "./example";
import "./landing.css";

const steps = [
  [
    MousePointerClick,
    "Share what you received",
    "Paste a message, attach an offer letter or screenshot, or enter a public job link.",
  ],
  [
    FileSearch,
    "See what stands out",
    "Read the exact words that triggered a warning. Compare names, pay and contact details across your files.",
  ],
  [
    ListChecks,
    "Decide how to respond",
    "Use the suggested checks to follow up with the employer before sharing documents or sending money.",
  ],
] as const;

export default function Home() {
  return (
    <main className="landing">
      <section className="lead">
        <div className="pitch">
          <h1>
            Check the offer
            <br />
            before you reply.
          </h1>
          <p>
            Spot signs of a job scam in recruiter messages, offer letters and
            screenshots. See which words to question and why.
          </p>
          <div className="launch">
            <a className="primary" href="/workspace">
              Check an offer
            </a>
            <a href="/demo">Try a sample case</a>
          </div>
          <small>
            <LockKeyhole size={16} /> No account needed. Cases are saved
            locally.
          </small>
        </div>
        <Example />
      </section>
      <section id="how">
        <div>
          <h2>How it works</h2>
          <ol>
            {steps.map(([Icon, title, body]) => (
              <li key={title}>
                <Icon size={30} strokeWidth={1.7} />
                <h3>{title}</h3>
                <p>{body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>
      <footer>
        <strong>HireGuard</strong>
        <a href="/analytics">Model performance</a>
        <a href="/status">System status</a>
      </footer>
    </main>
  );
}
