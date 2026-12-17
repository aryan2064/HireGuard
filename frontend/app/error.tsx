"use client";
export default function Error({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main>
      <section className="intro">
        <p className="eyebrow">WORKSPACE ERROR</p>
        <h1>
          We couldn’t load
          <br />
          this view.
        </h1>
        <p>
          The investigation data was not changed. Try rendering the view again.
        </p>
        <button onClick={() => reset()}>Retry view →</button>
      </section>
    </main>
  );
}
