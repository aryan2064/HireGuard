# HireGuard synthetic test cases

From the project root, run `python demo/build_packets.py --text-only` for text fixtures. For two-page PDF letters, install ReportLab and run `python demo/build_packets.py` instead. Use `--output` with a new folder to generate a separate set. Keep generated materials local. The generated messages cover the same scenarios as the original local examples, but scores may differ.

All twelve folders are fictional scenarios for local testing. Use only the application materials as inputs. Keep README files and the analyst notes (sender_details, network_notes and verification_notes) out of the analysis. The .example domains are placeholders. Do not call numbers or attempt payments.

## How to test each packet

1. Paste recruiter_message.txt into Message. This is the initial contact. Run it alone for a baseline.
2. Open the saved case and use Update evidence → Files. Add job_description.txt, selection_email.txt and either offer_letter.pdf or offer_letter.txt. Both formats contain the same letter. The PDF includes a second page with the earnings breakdown and acceptance terms.
3. Add compensation_schedule.txt, joining_checklist.txt, acceptance_form.txt and the case-specific materials in the table below. Leave response forms blank. Use Rerun analysis to compare with the initial contact in History.
4. Review the original source under Evidence. For the optional HTML capture use visible text only. Exclude all README files and analyst notes.

The documents span multiple stages, from initial screening to conditional selection or appointment. Later dates and unresolved conditions are part of the simulation. All names, addresses, amounts and terms are fictional. Never act on a request or enter personal information.

| Folder | Additional material | Compare |
|---|---|---|
| 01 | exercise_feedback.txt | Final rate against advertised range |
| 02 | equipment_allocation.txt, payment_instructions.txt | Refund terms and additional kit charge |
| 03 | verification_request.txt | Timing of checks against the advertised process |
| 04 | disbursement_memo.txt, contract.txt | Cheque allocation against own-computer terms |
| 05 | activation_docket.txt, offer_summary.txt | Payment handle against 02 |
| 06 | reading_list.txt | Routine onboarding and no-fee contact |
| 07 | supplier_quotation.txt | Candidate liability before reimbursement |
| 08 | account_notifications.txt | Coordinator request against system warning |
| 09 | discussion_record.txt | Promised 48,000 against draft 32,000 |
| 10 | safety_bulletin.txt | Negated safety warnings |
| 11 | reservation_slip.txt | Upfront request against internship stipend |
| 12 | editorial_handover.txt | Shared recruiter with 06 |

The PDFs are local outputs. To rebuild the supplied synthetic packets from the project root, install ReportLab and run `python demo/build_packets.py`. This rewrites the generated documents. Keep your own evidence elsewhere.

| Case | Expected check |
| --- | --- |
| 01 | Consistent salary and no fee warning |
| 02 | Onboarding payment and deadline |
| 03 | Identity request and domain mismatch |
| 04 | Cheque forwarding |
| 05 | Deposit, ID request and shared payment address with 02 |
| 06 | Normal salary, routine deadline and no-fee wording |
| 07 | Directed purchase from a vendor |
| 08 | One-time code request |
| 09 | Salary change between original and offer |
| 10 | Negated safety instructions |
| 11 | UPI transfer under time pressure |
| 12 | Benign recruiter shared with 06 |

Check 02 and 05 together, then 06 and 12 in Intelligence. An exact link alone does not change the risk score. Remove an attachment and save to verify that the report requires another run. These scenarios are regression checks, not a population study.
