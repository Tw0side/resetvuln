"""Seed accounts and handbook content for the Harborline training portal.

All names, addresses, and procedures are fictional.
"""

from __future__ import annotations

SEED_USERS = [
    {
        "email": "maya.chen@harborline.example",
        "display_name": "Maya Chen",
        "role": "Operations Lead",
        "team": "Regional Dispatch",
        "location": "Portland, OR",
        "employee_id": "HL-0417",
        "joined": "March 2023",
        "initials": "MC",
        "password": "Harborline!2026",
    },
    {
        "email": "daniel.okafor@harborline.example",
        "display_name": "Daniel Okafor",
        "role": "Billing Analyst",
        "team": "Revenue Operations",
        "location": "Tacoma, WA",
        "employee_id": "HL-0288",
        "joined": "August 2022",
        "initials": "DO",
        "password": "FieldOps!2026",
    },
]

SEED_ARTICLES = [
    {
        "title": "Handling delayed freight claims",
        "category": "Customer care",
        "summary": (
            "How to open, document, and escalate a delay claim when a scheduled "
            "delivery misses its committed window."
        ),
        "owner": "Priya Raman",
        "updated_at": "Nov 18, 2026",
        "read_time": "5 min read",
        "body": (
            "A freight claim starts the moment a shipment misses its committed delivery "
            "window by more than two hours, or when a customer tells us it has not arrived. "
            "Open the claim in the customer record before promising a credit or a new ETA. "
            "Claims opened more than 24 hours after the missed window are harder to recover, "
            "so treat the first report as the start of the clock.\n\n"
            "Confirm the trailer and pro number in the transportation management system, then "
            "check the latest scan event. If the scan history stops at a yard, contact that "
            "facility's dock lead directly and note the name of the person you spoke with. If "
            "the trailer is moving, share the current ETA and the reason for the delay in the "
            "claim notes. Do not guess an arrival time when dispatch has not confirmed one.\n\n"
            "Attach the bill of lading, the scan history export, and a short summary of what the "
            "customer was told. For temperature-sensitive freight, include the reefer download "
            "as well. A complete packet usually resolves within one business day. An incomplete "
            "packet comes back to the regional queue and restarts the review clock.\n\n"
            "Escalate to the regional operations lead when the delay is longer than 12 hours, "
            "the customer is a contracted priority account, or the load contains medical or "
            "live-goods freight. In the escalation note, state what has already been offered "
            "and what decision you need. Keep the customer updated at least every four hours "
            "until the shipment is delivered or the claim is closed."
        ),
    },
    {
        "title": "Opening a depot at a partner site",
        "category": "Field operations",
        "summary": (
            "Site readiness checklist for launching a third-party cross-dock without "
            "disrupting live routes."
        ),
        "owner": "Marcus Bell",
        "updated_at": "Oct 27, 2026",
        "read_time": "6 min read",
        "body": (
            "A partner depot is ready to open only when the physical space, the technology, "
            "and the people on both sides have been checked against the same checklist. Start "
            "planning at least three weeks before the first trailer is scheduled to arrive. "
            "Rushing the opening usually shows up later as mis-scanned freight and missed "
            "pickups.\n\n"
            "Walk the site with the partner's dock supervisor. Confirm trailer parking, dock "
            "height, lighting, restroom access, and a secure cage for high-value freight. "
            "Photograph the dock doors and label the photos with their door numbers. Agree on "
            "who cleans the dock, who supplies pallets, and how damaged freight is segregated "
            "before the first delivery day.\n\n"
            "Install or verify the handheld access point, label printer, and backup scanner. "
            "Run a test load through every status change: arrived, unloaded, staged, and "
            "departed. Print one label from each printer and confirm the barcodes scan. Record "
            "the partner's after-hours contact and add it to the dispatch coverage sheet.\n\n"
            "Schedule a soft launch with no customer freight for the first four hours. Use that "
            "window to fix layout problems and to train the partner team on our scan rules. "
            "The regional lead signs off on the opening checklist only after the test load has "
            "moved end to end and the exception process has been walked through with the dock "
            "team."
        ),
    },
    {
        "title": "Cold-chain exception checklist",
        "category": "Safety",
        "summary": (
            "Immediate steps when a temperature-controlled load drifts outside its "
            "allowed range."
        ),
        "owner": "Elena Vasquez",
        "updated_at": "Nov 6, 2026",
        "read_time": "4 min read",
        "body": (
            "Treat any temperature excursion as a real event until the data says otherwise. "
            "Note the time you first saw the alert, the trailer or container number, and the "
            "product's allowed range from the bill of lading. Do not open a refrigerated "
            "trailer to check the product; use the reefer control panel and the download.\n\n"
            "Call the facility's on-call cold-chain contact within 15 minutes. If the load is "
            "at a partner site, ask the dock lead to read the set point and the return air "
            "temperature directly from the unit. Write both numbers down, along with the name "
            "of the person who read them.\n\n"
            "Download the reefer log and attach it to the shipment record. Mark the load as "
            "held and place a physical hold tag on the trailer door. Do not release the freight "
            "to the customer or move it to a staging lane until the quality team responds.\n\n"
            "If the excursion involves a pharmaceutical or food-grade load, notify the customer "
            "service lead and the safety manager immediately. Keep the trailer powered and "
            "closed until you receive written disposition instructions. The quality team will "
            "decide whether the load can be released, salvaged, or must be destroyed."
        ),
    },
    {
        "title": "Fuel surcharge adjustments",
        "category": "Billing",
        "summary": (
            "When to apply a mid-month fuel surcharge and how to document the change for "
            "customers."
        ),
        "owner": "Daniel Okafor",
        "updated_at": "Sep 29, 2026",
        "read_time": "3 min read",
        "body": (
            "Fuel surcharges follow the contracted index, not the price on the sign at the "
            "nearest truck stop. Check the customer's rate agreement for the index name, the "
            "lag period, and the minimum charge. If the agreement is silent on any of those "
            "three points, do not adjust the surcharge until Revenue Operations confirms the "
            "contract language.\n\n"
            "Mid-month adjustments are allowed only when the contract has a fuel trigger "
            "clause. Calculate the new percentage using the published index for the agreed "
            "week, then round to one decimal place. Record the index value, the effective "
            "date, and the contract section in the billing note.\n\n"
            "Send the customer notice at least five business days before the change takes "
            "effect. The notice should show the old surcharge, the new surcharge, the index "
            "value used, and the first invoice date affected. Keep the approval email attached "
            "to the customer's billing record."
        ),
    },
    {
        "title": "Escalating a missing pallet",
        "category": "Customer care",
        "summary": (
            "A 30-minute triage process for shipments that arrive short or lose a pallet "
            "in transit."
        ),
        "owner": "Priya Raman",
        "updated_at": "Oct 14, 2026",
        "read_time": "4 min read",
        "body": (
            "When a customer reports a missing pallet, first confirm whether the shipment "
            "was delivered short or whether the pallet was left off the delivery receipt. "
            "Ask for the signed delivery receipt and a photo of the freight as it was "
            "received. A receipt signed clean is not proof that every pallet arrived.\n\n"
            "Compare the piece count on the bill of lading with the count recorded at each "
            "scan point. Most missing-pallet cases are found at the origin dock or at the "
            "final cross-dock. Call the last scan location within 30 minutes and ask for a "
            "physical check of the staged lanes before opening a formal claim.\n\n"
            "If the pallet is not found the same day, open an overage, shortage, and damage "
            "case and send the customer a case number. Include the pallet dimensions, the "
            "commodity, and the shipping label number. Do not promise replacement freight "
            "until the claims team has confirmed whether the piece is covered.\n\n"
            "Update the customer at the end of each business day while the case is open. "
            "Escalate to the regional operations lead if the pallet contains controlled, "
            "high-value, or customer-critical freight."
        ),
    },
    {
        "title": "Driver check-in and handoff",
        "category": "Field operations",
        "summary": (
            "Standard handoff between linehaul and local drivers at staffed and "
            "unstaffed sites."
        ),
        "owner": "Marcus Bell",
        "updated_at": "Nov 21, 2026",
        "read_time": "5 min read",
        "body": (
            "Every handoff needs three things: a confirmed trailer number, a seal check, and "
            "a status change in the handheld. At a staffed site, the linehaul driver checks "
            "in with the dock lead before dropping the trailer. At an unstaffed site, the "
            "driver completes the check-in from the cab and calls dispatch.\n\n"
            "Inspect the seal in the presence of the receiving driver when possible. If the "
            "seal is broken, missing, or the number does not match the manifest, do not sign "
            "for the load. Photograph the latch and the seal number, note the time, and call "
            "the after-hours dispatch line before moving the trailer.\n\n"
            "The local driver confirms the trailer number before coupling and updates the "
            "status to in-transit. If a handheld will not sync, use the voice check-in "
            "process and write the trailer number on the paper route sheet. Never key a "
            "status change from memory after the fact; make the note while you are still at "
            "the trailer.\n\n"
            "At the end of the handoff, both drivers should agree on who has custody of the "
            "freight. If there is any disagreement, the trailer stays where it is and the "
            "dock lead makes the call. Safety and custody come before on-time performance."
        ),
    },
    {
        "title": "Reporting a handheld scanner outage",
        "category": "Systems",
        "summary": (
            "How to keep a dock moving when scanners lose connectivity or stop syncing."
        ),
        "owner": "Jordan Lee",
        "updated_at": "Nov 11, 2026",
        "read_time": "3 min read",
        "body": (
            "If one scanner stops syncing, restart the device and move it to a different "
            "access point before opening a ticket. If two or more scanners fail in the same "
            "area, treat it as a site outage and call the IT Service Desk immediately. Tell "
            "them the site code, how many devices are affected, and the last successful scan "
            "time.\n\n"
            "Switch the affected dock to paper exception sheets. Record trailer numbers, "
            "timestamps, and piece counts as work happens. Do not wait until the end of the "
            "shift to reconstruct events. Keep completed sheets in a folder at the dock and "
            "hand them to the site lead.\n\n"
            "When service returns, let the site lead decide the order for back-entering "
            "scans. Enter the oldest movement first and initial each entry. IT will post an "
            "update in the operations channel every 30 minutes until the outage is resolved."
        ),
    },
    {
        "title": "After-hours dispatch coverage",
        "category": "Field operations",
        "summary": (
            "Who to call and what to document when a route issue begins outside normal "
            "dispatch hours."
        ),
        "owner": "Sofia Martinez",
        "updated_at": "Aug 19, 2026",
        "read_time": "3 min read",
        "body": (
            "The after-hours line is staffed from 19:00 to 06:00 Pacific, including weekends "
            "and holidays. Call the line for accidents, road closures affecting a live load, "
            "equipment breakdowns, temperature alerts, or any driver who cannot reach a "
            "scheduled stop. Routine paperwork can wait until the next business day.\n\n"
            "Have the route number, driver name, tractor or trailer number, current location, "
            "and a callback number ready before you dial. If the issue involves an injury or "
            "a hazard, call 911 first, then the after-hours line. The dispatcher will open an "
            "incident record and stay on the line until the next action is clear.\n\n"
            "After the call, send a short summary to the regional distribution list. Include "
            "what happened, what was decided, who is responsible for the next step, and when "
            "the customer was last updated. Follow up the next morning if the issue is still "
            "open."
        ),
    },
    {
        "title": "Refund and credit approval matrix",
        "category": "Billing",
        "summary": (
            "Approval limits and documentation for service refunds, freight credits, and "
            "goodwill adjustments."
        ),
        "owner": "Daniel Okafor",
        "updated_at": "Nov 24, 2026",
        "read_time": "5 min read",
        "body": (
            "Credits fall into three buckets: service refunds, freight credits, and goodwill "
            "adjustments. A service refund returns money for a charge that should not have "
            "been billed. A freight credit offsets a validated service failure, such as a "
            "missed delivery window. Goodwill is a discretionary gesture and needs a short "
            "reason in the customer record.\n\n"
            "Customer service representatives may approve service refunds and freight credits "
            "up to $150 per shipment. Office managers may approve up to $750. Anything above "
            "$750, or any credit on a strategic account, needs the regional operations lead "
            "and a finance partner on the approval thread. Never split a credit into smaller "
            "amounts to stay under an approval limit.\n\n"
            "Attach the claim number and the customer's written request to the credit record. "
            "For a refund, note the original invoice number and the payment method. For "
            "goodwill, note what went wrong and why a credit is the right remedy instead of "
            "a replacement or a rate adjustment.\n\n"
            "Credits appear on the next invoice cycle unless Finance marks them urgent. Do "
            "not tell a customer that a refund has been issued until the credit record shows "
            "approved. If a request is declined, send the standard explanation and point the "
            "customer to their account manager for a commercial review."
        ),
    },
    {
        "title": "Incident reporting: first 30 minutes",
        "category": "Safety",
        "summary": (
            "The immediate actions a site lead takes after an injury, near miss, or "
            "equipment incident."
        ),
        "owner": "Elena Vasquez",
        "updated_at": "Oct 31, 2026",
        "read_time": "6 min read",
        "body": (
            "Make the scene safe before anything else. Stop equipment, isolate the area, and "
            "call 911 if anyone is hurt or in danger. Do not move a vehicle or piece of "
            "equipment involved in a serious incident until the safety team or emergency "
            "services say it is safe to do so.\n\n"
            "Account for everyone who was in the area. Get names, roles, and contact details "
            "for witnesses, and ask them to stay available until the site lead has taken "
            "their statements. Offer first aid or medical support, but do not ask an injured "
            "person to describe what happened before they have been treated.\n\n"
            "Notify the regional safety manager by phone within 30 minutes of any injury, "
            "hazardous material release, or equipment incident. Follow with a written "
            "incident report within four hours. Record only what you saw and what you were "
            "told; keep opinions and guesses out of the report.\n\n"
            "Photograph the scene from several angles once it is safe, and preserve any "
            "damaged equipment, labels, or packaging. Do not clean up or release a damaged "
            "unit before the investigation is complete. Before the end of the shift, send a "
            "brief status note to the site team that says what happened, who is handling it, "
            "and when the next update is due."
        ),
    },
]
