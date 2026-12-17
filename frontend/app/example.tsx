"use client";
import { useState } from "react";
import { ChevronLeft, ChevronRight, Flag, Paperclip } from "lucide-react";

const examples = [
  [
    "Offer of employment",
    "Please send a ",
    "refundable deposit of ₹4,999",
    " to arrange delivery of your work laptop.",
    "Upfront payment",
    "Check equipment policies directly with the employer.",
  ],
  [
    "Joining formalities",
    "Confirm your bank details ",
    "within two hours",
    " or we will reassign your position.",
    "Pressure to act",
    "Take time to verify the sender before sharing details.",
  ],
  [
    "Interview invitation",
    "To complete your interview, ",
    "switch to Telegram",
    " and message the hiring manager.",
    "Change of channel",
    "Confirm the interview through an official company email.",
  ],
];
export default function Example() {
  const [index, setIndex] = useState(0);
  const [subject, start, phrase, end, flag, hint] = examples[index];
  return (
    <figure className="sample" aria-label="Synthetic recruiter messages">
      <div className="illustration" aria-live="polite" aria-atomic="true">
        <div className="folder">
          <span>Sample offer</span>
        </div>
        <div className="letter" key={index}>
          <div>
            <b>{subject}</b>
            <Paperclip size={21} />
          </div>
          <p>Hi Ananya,</p>
          <p>
            {start}
            <mark>{phrase}</mark>
            {end}
          </p>
          <p>
            Regards,
            <br />
            Hiring team
          </p>
        </div>
        <svg
          className="inkline"
          viewBox="0 0 82 108"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M8 6c90 8 83 89 19 92m10-13L22 98l18 7"
            stroke="currentColor"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <div className="annotation">
          <Flag fill="currentColor" size={20} />
          <div>
            <strong>{flag}</strong>
            <p>{hint}</p>
          </div>
        </div>
      </div>
      <figcaption>
        <button
          aria-label="Previous example"
          onClick={() => setIndex((index + 2) % 3)}
        >
          <ChevronLeft />
        </button>
        <span>Example {index + 1} of 3</span>
        <button
          aria-label="Next example"
          onClick={() => setIndex((index + 1) % 3)}
        >
          <ChevronRight />
        </button>
      </figcaption>
    </figure>
  );
}
