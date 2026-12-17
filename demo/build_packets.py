"""Generate synthetic job packets for local testing. Run from the repository root."""
from pathlib import Path

# Employer, candidate, position, contact, manager, branch, shift, monthly gross, work,
# selection history, next step, special terms, supporting memo
CASES = [
("Northstar Metrics","Maya Iyer","Junior Data Analyst","Anika Rao","Vikram Das, Analytics Lead","Remote within India, Bengaluru team","09:30-18:00",66000,
"Reconcile daily order counts in SQL, maintain the returns dashboard and document the weekly conversion report. Investigate discrepancies with the operations team before publishing.",
"Your SQL exercise correctly separated refunds from cancelled orders. Following the panel discussion on 25 September, Vikram has approved your appointment.",
"Open the existing careers portal and review the offer under My applications. Choose a delivery window for the company laptop after accepting.",
"The advertised band was INR 7,00,000 to INR 9,00,000 annually. Your agreed fixed gross is INR 7,92,000 annually. We supply a managed notebook and monitor on loan.",
"Analytics exercise feedback|The sample workbook counted two rows for partially returned orders. Your revised query grouped by order first and reconciled the ledger. In week one, repeat the reconciliation in the training environment. Keep customer identifiers out of presentation slides."),
("Global Hire Services","Aarav Sen","Remote Operations Associate","Rohan Mehta","Manish Dey, Operations Manager","Remote, Pune processing centre","10:00-18:30",150000,
"Validate merchant records against dispatch logs, maintain the exceptions queue and compile end-of-shift totals for regional supervisors. Escalate missing batches to the duty manager.",
"Your profile was cleared through the direct selection desk. We have reserved workstation GH-28 without a screening call.",
"Send the remittance acknowledgement against GH-28 to the coordinator. The equipment desk will release the dispatch schedule after reconciliation.",
"The candidate must pay INR 4,999 for identity verification and INR 9,500 for mandatory home-office equipment before a contract can be issued. Payment is non-refundable after 24 hours. Contact payroll@globalhireteam.example for allocation.",
"Equipment allocation GH-28|Notebook, USB headset and home router are listed as one mandatory kit. Kit value INR 9,500. Verification entry INR 4,999. Total outstanding INR 14,499. Dispatch is marked pending. The coordinator described the first entry as refundable. The allocation desk applies the 24-hour restriction in the letter."),
("Meridian Cloud","Ritu Kapoor","Cloud Support Engineer","Daniel Roy","Arjun Nair, Support Lead","Hybrid, Bengaluru campus, Tue and Thu onsite","08:30-17:00",115000,
"Investigate Linux service alerts, review application logs and write customer updates during cloud incidents. Maintain escalation notes and add validated fixes to the support handbook.",
"The desk has issued a provisional letter ahead of your technical round. The manager has reserved a screening slot pending completion of the candidate profile.",
"Return the verification checklist using the private form in my earlier message before the panel releases its calendar.",
"Appointment remains conditional on technical screening and identity clearance. The recruitment desk requires a passport scan and bank confirmation before it will book the interview.",
"Pre-screen verification request|Reference MC-8831. Submit your passport, tax ID and a selfie holding your ID using the link in the first message. Include a bank account confirmation page. The interview slot is withheld until the desk marks every item complete. This request comes from the private recruitment desk."),
("BrightPath Staffing","Ravi Joshi","Remote Executive Assistant","Priya Shah","Asha Gill, Client Services Director","Remote, Mumbai client services","11:00-19:30",45000,
"Coordinate three calendars, prepare briefing packs for client meetings and reconcile travel receipts. Maintain a decision log and circulate approved minutes after each meeting.",
"The client has approved your diary management exercise. Accounts has arranged a separate equipment cheque ahead of the first calendar handover.",
"Reply with a courier address for the cheque and refer to the disbursement memo before your first shift.",
"The signed service agreement requires a personally owned computer. The first-week allowance is a separate one-time item and does not change the contracted annual rate.",
"Disbursement memo BP-85|Company cheque face value INR 85,000. Retain INR 20,000 as the first-week allowance and forward the remaining INR 65,000 to the equipment vendor. The supplier quotation lists a laptop at INR 62,000 and badge processing at INR 3,000. Return the transfer receipt to the coordinator."),
("FastTrack Hiring Partners","Sara Thomas","Customer Success Specialist","Nidhi Verma","Kunal Bose, Customer Success Manager","Remote, Hyderabad service team","12:00-20:30",80000,
"Guide new accounts through product setup, schedule adoption calls and monitor renewal dates. Summarize unresolved incidents for the weekly retention review.",
"Your application has moved straight to activation. A welcome session replaces the selection call. Your seat is reserved only until the end of today.",
"Use the same coordinator and payment identifier shown in the selection summary. Return a screenshot to request an employee code.",
"The desk requires a refundable security deposit of INR 4,999 before activating customer systems. The receipt and identity record must carry the same applicant name.",
"Account activation docket|Seat FT-CS-19 is pending activation. Payment identifier: globalhire.support@upi.example. Pay INR 4,999 for activation and send your Aadhaar number with the receipt. The coordinator at +91 90000 12345 will issue the login after reviewing both items."),
("Fieldline Press","Leena Menon","Editorial Assistant","Tara Bose","Rhea Dutt, Managing Editor","Hybrid, Chennai editorial office, Tue and Wed onsite","09:00-17:30",38000,
"Maintain the manuscript register, check citations against source documents and prepare clean proofs. Route author queries to the commissioning editor and record corrections in the style log.",
"Your annotated proof and discussion with Rhea completed the editorial review. We appreciated your careful treatment of quotations in the sample chapter.",
"Return the signed acceptance by email. Bring your degree certificate for sighting at your first office visit. A desk and computer have been reserved.",
"Fieldline covers editorial software, workstation costs and induction. Staff may borrow reference titles from the office library. The first assignment is a supervised nonfiction proof.",
"Editorial induction reading list|Read the house guide on quotations and captions before the first production meeting. The assigned sample is chapter three of River Atlas. Mark page references in the proof tracker, then discuss open author queries with Rhea at 15:00. A second editor will review the first two proofs."),
("Rill Studio","Aditi Jain","Visual Designer","Dev Kumar","Leah Paul, Design Director","Remote, Kochi design studio","10:30-19:00",58000,
"Develop campaign layouts, maintain reusable design components and prepare production files for digital and print channels. Document image rights and run accessibility reviews before handover.",
"The creative team approved your portfolio. Your Monday induction depends on completing the workstation order through the studio's nominated supplier.",
"Return the order confirmation and serial number before the induction call. Payroll will consider the attached reimbursement claim in the first cycle.",
"Purchase a laptop from our designated vendor before joining. Reimbursement is capped at INR 68,500 and requires a matching supplier invoice. Alternative suppliers are excluded.",
"Supplier quotation RS-74|Slatebridge Systems lists one 16 GB notebook with a 512 GB drive at INR 64,000, a display adapter at INR 2,500 and insured delivery at INR 2,000. Total INR 68,500. Purchaser is the candidate. The studio is listed only as the reimbursement contact. Approval remains pending until delivery."),
("Archway Intake","Neha Shah","Accounts Trainee","Ishan Rao","Farah Ali, Finance Supervisor","Onsite, Ahmedabad accounts office","09:30-18:00",26000,
"Match receipts to invoices, prepare weekly expense schedules and flag duplicate reference numbers. Work under the finance supervisor on month-end reconciliations using training ledgers.",
"The arithmetic assessment has been recorded. A conditional offer is attached. The appointment copy remains locked in the candidate account.",
"Contact the intake desk about the verification message before attempting to open the appointment copy.",
"The intake desk will release the final appointment document after mobile verification. The provisional reference expires with the pending verification session.",
"Account notification history|15:10 Account created. 15:12 Verification challenge issued. 15:13 Coordinator asks the candidate to share the OTP by reply within 10 minutes. 15:14 System notice says the code must stay private. The appointment copy is still locked. No verification code is included in this history."),
("Crestline","Mira Das","Support associate","Hema Pillai","Neel Jain, Service Manager","Hybrid, Noida office, Mon and Wed onsite","09:00-17:30",32000,
"Triage incoming customer tickets, resolve access issues and escalate complex cases to engineering. Prepare shift handover notes and track cases waiting for customer confirmation.",
"We discussed a fixed monthly amount of INR 48,000 at the panel. I have attached the draft generated by the payroll team for our review meeting.",
"Check the fixed amount against your discussion notes. Leave the acceptance line blank until we have confirmed the final figure together.",
"The amount in Schedule A is fixed gross earnings. There is no variable incentive, deferred portion or probation adjustment. This draft awaits a countersigned copy.",
"Panel discussion record|Attendees were Mira Das and Hema Pillai. Salary: INR 48,000 per month. The figure discussed was fixed gross earnings for a full shift. Incentives were excluded. The hiring manager agreed to review the payroll draft at the next meeting before signature."),
("Hillview Learning","Ash Patel","Learning Coordinator","Meera Kulkarni","Joel Roy, Learning Lead","Remote, Mysuru learning team","09:00-17:30",42000,
"Schedule instructor workshops, prepare attendance reports and maintain course catalogues. Check captions and transcripts for accessibility and follow up on incomplete modules.",
"After your workshop planning exercise and panel interview, Joel would like you to join the learning operations team. The portal now contains your appointment documents.",
"Use the careers portal you used to apply. Check the vacancy reference against this letter and accept through your existing account.",
"We provide a laptop and headset. We never request payment for recruitment. Use the internal staff portal for payroll enrolment after induction.",
"Candidate safety bulletin|The interview calendar and signed documents are available through https://jobs.hillview.example/openings only. Never share your password or OTP with a coordinator. We never ask for bank details by email. Report any payment demand to the people operations team via the portal."),
("Parkside Intake","Kavya Rao","Marketing Intern","Nina George","Dina Singh, Campaign Lead","Remote, Jaipur campaigns team","10:00-16:00",15000,
"Compile campaign calendars, tag newsletter links and compare engagement across channels. Prepare a supervised final presentation on audience retention using the practice dataset.",
"The internship team has provisionally assigned a seat in the October cohort. Your place remains on hold while the intake desk reconciles reservations.",
"Return the reservation acknowledgement to Nina. A supervisor allocation and internship access link will follow once the desk confirms receipt.",
"The placement runs for twelve weeks. The intake desk requires a reservation payment of INR 750 before it confirms the slot. Completion credit depends on a project presentation and attendance.",
"Internship reservation slip|Cohort PS-MKT, seat 17. Status on hold. Transfer INR 750 via UPI to onboarding@checkout.example within 20 minutes. The coordinator requires a payment reference before releasing the calendar. The reservation amount is separate from the monthly stipend."),
("Fieldline Press","Kiran Sethi","Copy Editor","Tara Bose","Malini Rao, Senior Editor","Hybrid, Chennai editorial office, Wed and Fri onsite","10:00-18:30",52000,
"Edit long-form features for structure, grammar and house style. Resolve queries with authors, verify headings against contents pages and coordinate final proofs with production.",
"The editorial team completed its review of your sample changes and the follow-up interview. Malini would like you to join the features desk.",
"Review the offer in the same thread as your calendar invitation. Return your acceptance and indicate which office orientation session you prefer.",
"The production desk provides a workstation, style manual and licensed editing tools. Your first two features will receive a second editorial review before publication.",
"Features desk handover|The first feature is a 2,400-word travel essay. Prepare a style sheet for place names and check the photo captions against the supplied credits. Hold edits affecting the author's meaning for the review call. Send the marked proof to Malini on the shared office drive.")
]

from datetime import date, timedelta

MEMOS = 'exercise_feedback equipment_allocation verification_request disbursement_memo activation_docket reading_list supplier_quotation account_notifications discussion_record safety_bulletin reservation_slip editorial_handover'.split()
ROOT = Path(__file__).resolve().parents[1] / 'test'
SLUGS = ('legitimate_remote_role onboarding_fee_scam identity_impersonation fake_check_contract '
         'network_linked_scam no_fee_salary equipment_vendor account_code salary_change '
         'privacy_warning upi_transfer shared_recruiter').split()


def generate(root, *, include_pdf=False):
    """Create labelled synthetic inputs without relying on private local documents."""
    if any(root.glob('[0-9][0-9]_*')):
        raise FileExistsError('Existing cases found. Use --output with a new folder.')
    for i, case in enumerate(CASES, 1):
        folder = root / f'{i:02}_{SLUGS[i-1]}'
        folder.mkdir(parents=True)
        company, name, role, signer = case[:4]
        domain = 'hillview' if i == 10 else ''.join(company.lower().split())
        address = f'careers@{domain}.example'
        instructions = {
            2: 'Pay INR 4,999 within 30 minutes to globalhire.support@upi.example.',
            3: 'Send your Aadhaar number. The advertised role is at https://meridian-cloud.example/jobs.',
            4: 'Deposit the cheque and forward the remaining funds to the supplier.',
            5: 'Send your Aadhaar number and pay INR 4,999 to globalhire.support@upi.example.',
            6: 'There is no application fee. Confirm your availability for orientation.',
            7: 'Purchase a laptop from our vendor before joining.',
            8: 'Send the one-time code to complete the account check.',
            9: 'Salary: INR 48,000 per month. Review the attached schedule.',
            10: 'Never share passwords or pay a registration fee.',
            11: 'Pay INR 500 by UPI within 15 minutes to confirm your place.',
        }
        note = instructions.get(i, 'Please review the enclosed offer and confirm your start date.')
        message = f'Hello {name},\nYour application for {role} at {company} has been selected. {note}\n{signer}\n{address}'
        (folder/'README.md').write_text(f'# Synthetic HireGuard case {i:02}\n\nFictional test material. Do not contact anyone or pay.\n',encoding='utf-8')
        (folder/'recruiter_message.txt').write_text(message+'\n',encoding='utf-8')
        build(i,case,folder,address,include_pdf)


def money(n):
    head,tail=divmod(n,1000)
    return (f'{head//100},{head%100:02d},{tail:03d}' if head>=100 else f'{head},{tail:03d}') if head else str(n)


def pdf(path, company, ref, pages, number):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.colors import HexColor
    from reportlab.lib.utils import simpleSplit
    from reportlab.lib.pagesizes import A4
    canvas=Canvas(str(path),pagesize=A4,invariant=True)
    canvas.setTitle(company+' | '+ref)
    canvas.setAuthor(company)
    paint=['#17515A','#2E4068','#65425E','#304F41'][number%4]
    for page,(title,body) in enumerate(pages,1):
        def ink(x,y,msg,size=11,font='Helvetica',color='#1D2939'):
            canvas.setFillColor(HexColor(color))
            canvas.setFont(font,size)
            assert canvas.stringWidth(msg,font,size)<A4[0]-x-35
            canvas.drawString(x,y,msg)
        canvas.setFillColor(HexColor(paint))
        canvas.rect(0,834,596,8,fill=1,stroke=0)
        ink(48,779,company,19,'Helvetica-Bold',paint)
        ink(410,781,ref,10,'Courier')
        ink(48,726,title,24,'Times-Bold')
        y=694
        for para in body.split('\n'):
            if not para:
                y-=10
                continue
            bold=para.startswith('## ')
            font='Helvetica-Bold' if bold else 'Helvetica'
            for line in simpleSplit(para.removeprefix('## '),font,11,495):
                ink(48,y,line,11,font,paint if bold else '#1D2939')
                y-=15
        assert y>56,(number,page,y)
        canvas.setStrokeColor(HexColor('#BCC8C9'))
        canvas.line(48,56,547,56)
        ink(48,36,'People Operations   /   Candidate copy',9,'Helvetica',paint)
        ink(491,36,f'{page} of {len(pages)}',9)
        canvas.showPage()
    canvas.save()


def build(i,case,folder,address,include_pdf):
    company,name,role,signer,manager,place,hours,gross,work,selection,action,terms,memo=case
    ref=''.join(w[0] for w in company.split())+f'-26-{1700+17*i}'
    start=date(2026,10,14) if i==4 else date(2026,10,5) if i in (2,7,11) else date(2026,10,12)
    issued=start-timedelta(days=1 if i==2 else 7)
    reply=issued if i in (2,5,11) else start-timedelta(days=3)
    fmt=lambda d:d.strftime('%d %B %Y')
    annual=gross*12
    fixed=gross*6//10
    housing=gross//4
    intern=i==11
    mode='Fixed-term internship' if intern else 'Full-time employment'
    heading={3:'Provisional employment offer',8:'Conditional offer',9:'Draft for discussion',11:'Internship offer'}.get(i,'Offer of employment')
    rate=(f'Gross stipend of INR {money(gross)} per month' if intern else
          f'Salary: INR {money(annual)} per year' if i in (2,4,5) else
          f'Salary: INR {money(gross)} per month')
    review=('Your placement ends on 27 December 2026. You and your supervisor will review progress in weeks four and eight. Either side may end the placement with seven days of written notice.' if intern else
            'Your first 90 days form a probation period. Your manager will discuss progress with you at 30 and 75 days and confirm the outcome in writing. Either party may give 15 days of written notice during probation and 30 days following confirmation.')
    benefits=('One paid day off per completed month, supervisor mentoring and a completion certificate after the final presentation.' if intern else
              'You accrue 18 working days of annual leave per year, prorated from joining. Eight sick days and the published branch holidays apply separately. Group medical cover begins on enrolment.')
    first=f"""Issued {fmt(issued)}    /    Candidate reference {ref}
To {name}

Dear {name.split()[0]},

On behalf of {company}, I am pleased to offer you the following appointment. Please read both pages and the attached schedule before responding.

## 01   Appointment
Role: {role}
{mode} from {fmt(start)}
Reporting to {manager}
{place}
Monday to Friday, {hours} IST, including a 30-minute break.

## 02   Scope of work
{work}

## 03   Earnings and time off
{rate}
{benefits}

## 04   Specific terms
{terms}

## 05   Duration and review
{review}

Please respond by {fmt(reply)}. Include reference {ref} in correspondence.
{signer}   /   People Operations
{address}"""
    pay=(f"""Monthly stipend                                         INR {money(gross)}
Three instalments of INR {money(gross)} for each four-week block.
Total for the completed placement                 INR {money(3*gross)}""" if intern else
          f"""Basic monthly earnings                                  INR {money(fixed)}
Housing allowance                                          INR {money(housing)}
Other fixed allowance                                     INR {money(gross-fixed-housing)}
Gross monthly earnings                                  INR {money(gross)}
Annual fixed gross                                          INR {money(annual)}""")
    schedule=f"""Prepared for {name}    /    {role}
Effective {fmt(start)}

## A   Earnings breakdown
{pay}

{('Each instalment is released at the end of its four-week block.' if intern else 'Payroll closes on the 23rd. Payment falls on the last working day of each month. Your first month is prorated from your start date.')} The figures above are gross. Applicable deductions appear separately on the statement. Expense reimbursements are tracked outside these figures.

## B   First day
Meet {manager.split(',')[0]} at {hours[:5]} IST on {fmt(start)}. The first session covers access, attendance and escalation contacts. Bring the offer reference to the introductory meeting.
Your team will review the first assignment together before you work independently.

## C   Confidentiality and work product
Use assigned accounts for work. Keep client materials and internal records in the approved workspace. Disclose any existing commitments that affect your availability. Record original work in the team repository and identify any third-party material before distribution.

## D   Handover
On leaving, hand over open assignments and return any issued assets with the inventory acknowledgement. Contact People Operations if the final statement requires correction.

## E   Candidate response
I have reviewed the role, location, earnings and conditions in this letter. I will keep a copy of the agreed terms and report any corrections before signing.

Name    {name}                         Reference    {ref}

Signature  ___________________________         Date  __________________

Proposed joining date  __________________     Place  _________________"""
    def write(filename,value):
        (folder/filename).write_text(value.strip()+'\n',encoding='utf-8')
    pages=[(heading,first),('Schedule A and acceptance',schedule)]
    write('offer_letter.txt','\n\n'.join(company+'\n'+title+'\n'+body.replace('## ','') for title,body in pages))
    if include_pdf:
        pdf(folder/'offer_letter.pdf',company,ref,pages,i)
    write('compensation_schedule.txt',company+'   /   Schedule A\n'+ref+'   /   '+name+'\n'+rate+'\n\n'+schedule.split('## B')[0].replace('## ',''))
    write('acceptance_form.txt',f"""{company}   /   Candidate response
Reference {ref}    |    Issued {fmt(issued)}
Candidate {name}
Role: {role}
Proposed start {fmt(start)}    |    {place}

Select one response
[ ] I accept the terms of the offer and its attached schedule.
[ ] I request clarification before signing. Please see my questions below.
[ ] I decline this offer.

Questions or requested changes
_______________________________________________________________
_______________________________________________________________

Earliest available start  ______________________
Preferred time for a follow-up call  ______________________
Signature  ______________________    Date  ______________________

Return this page to {signer} by {fmt(reply)}. Keep a copy of the agreed terms.
For office use   Received on __________   Recorded by __________""")
    write('selection_email.txt',f"""From: {signer} <{address}>
To: {name}
Date: {fmt(issued)}
Subject: {company} | {role} | {ref}

Hello {name.split()[0]},

{selection}

Your proposed start is {fmt(start)}. You will report to {manager}. Please check the enclosed terms, the earnings schedule and the joining checklist. Quote {ref} if you need a correction.

{action}

Regards,
{signer}
People Operations | {company}""")
    write('joining_checklist.txt',f"""{company}   /   Joining checklist
{name}   |   {ref}   |   {fmt(start)}

Before the start date
[ ] Check the spelling of your name and the date in the letter.
[ ] Record any questions about the terms for {signer}.
[ ] {action}

First day   /   {place}
[ ] {hours[:5]} IST   Meet {manager}. Confirm the work calendar and leave contact.
[ ] Attend the information handling briefing and test access to the team workspace.
[ ] Review the inventory register and acknowledge only items received.
[ ] Set a date for your first feedback conversation.

First week
[ ] Review the team's working examples with your supervisor.
[ ] Complete a supervised assignment and record the feedback.
[ ] Confirm attendance entries with your manager before the first payroll cutoff.

Outstanding items  _______________________________________
Reviewed by  ______________________    Date  ______________""")
    title,body=memo.split('|')
    write(MEMOS[i-1]+'.txt',f'{company}   /   {title}\n{ref}   |   {name}   |   {fmt(issued)}\n\n{body}\n\nAssigned contact: {signer}\nReview status: Awaiting candidate response')
    write('job_description.txt',f"""{company}   /   Vacancy {ref}
Role: {role}
{place}   |   {mode}
Hours: {hours} IST, Monday to Friday
Reports to {manager}

What you will do
{work}

What we look for
Clear written communication, accurate record keeping and familiarity with the work described above. Bring one example of a comparable assignment and explain how you checked its quality. Academic or volunteer projects are acceptable.

First month
Shadow your manager during the first week. Take ownership of one recurring deliverable by week three. At the end of the month, discuss accuracy, timeliness and any blockers with your supervisor.

Contact: {address}""")

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT)
    parser.add_argument('--text-only', action='store_true', help='Skip PDF generation and ReportLab.')
    args = parser.parse_args()
    if not args.text_only:
        try:
            import reportlab
        except ImportError:
            parser.error('Install reportlab or pass --text-only.')
    try:
        generate(args.output, include_pdf=not args.text_only)
    except FileExistsError as exc:
        parser.error(str(exc))

