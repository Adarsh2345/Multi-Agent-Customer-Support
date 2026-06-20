"""
Generate a 50-question ground truth evaluation dataset (eval_dataset.json).

Covers: rephrased questions, multi-topic queries, edge cases,
and questions the KB cannot answer (to verify escalation fires).

Run once:
    python scripts/generate_eval_dataset.py

reference_contexts are populated by running a retrieval pass against Qdrant
so that NonLLMContextPrecisionWithReference has ground-truth chunks to rank against.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

EVAL_DATASET: list[dict[str, str]] = [

    # ── Shipping — core ──────────────────────────────────────────────────────
    {
        "question": "How long does standard shipping take?",
        "ground_truth": "Standard shipping takes 5–7 business days within the continental United States. Orders placed before 2 PM EST Monday through Friday are processed the same day. Orders placed after 2 PM EST or on weekends are processed the next business day.",
    },
    {
        "question": "Do you offer express or overnight shipping?",
        "ground_truth": "Yes. Express Shipping takes 2–3 business days at a $12.99 flat rate. Overnight Shipping delivers the next business day at $24.99 flat rate — orders must be placed before 1 PM EST Monday through Thursday. Orders placed Friday after 1 PM EST will arrive the following Monday. Overnight is not available to PO Boxes or military addresses.",
    },
    {
        "question": "Do you ship internationally?",
        "ground_truth": "Yes. Lumière ships to Canada, the United Kingdom, the European Union (all member states), Australia, New Zealand, Japan, Singapore, and the United Arab Emirates. Delivery times and rates vary by destination. Customs duties and import taxes are the recipient's responsibility.",
    },
    {
        "question": "My tracking number shows no updates. What should I do?",
        "ground_truth": "Tracking information typically updates within 24 hours of the shipment being picked up by the carrier. If your tracking shows no updates for more than 48 hours after the shipping confirmation, it may be due to carrier scanning delays. Contact our support team and we will investigate.",
    },
    {
        "question": "What happens if my package is lost or arrives damaged?",
        "ground_truth": "All Lumière orders are insured for the full purchase value during transit. For packages damaged in transit, contact us within 48 hours with photos of the packaging and contents. For packages lost in transit (no tracking movement for 5 or more business days), contact us and we will open a carrier trace. We will reship or issue a full refund.",
    },

    # ── Shipping — rephrased / edge cases ────────────────────────────────────
    {
        "question": "I placed my order on a Friday evening. When will it ship?",
        "ground_truth": "Orders placed after 2 PM EST on Friday are processed the next business day, which is Monday. Standard shipping from there takes 5–7 business days.",
    },
    {
        "question": "How much does shipping cost?",
        "ground_truth": "Standard shipping is free on orders over $75 and $5.99 for orders under $75. Express shipping is $12.99 flat rate and overnight shipping is $24.99 flat rate.",
    },
    {
        "question": "Can you deliver to a PO Box?",
        "ground_truth": "PO Box delivery is available for standard shipping only. Express and overnight shipping cannot be delivered to PO Boxes.",
    },
    {
        "question": "Do you ship to Alaska or Hawaii?",
        "ground_truth": "Yes. Lumière ships to Alaska and Hawaii, as well as Puerto Rico and US Virgin Islands. An additional transit time of 3–5 business days applies. Overnight shipping is not available to these locations.",
    },
    {
        "question": "What do I do if my package says delivered but I never received it?",
        "ground_truth": "Check around your property including side doors and garages, check with neighbours, and check if a building manager or reception signed for it. Wait 24 hours as carriers sometimes mark packages as delivered slightly early. If still missing after 24 hours, contact our support team and we will open a carrier investigation.",
    },
    {
        "question": "How much does international shipping to the UK cost?",
        "ground_truth": "Shipping to the United Kingdom costs $19.99 and takes 8–12 business days.",
    },
    {
        "question": "Will I have to pay customs duties on my international order?",
        "ground_truth": "International orders may be subject to customs duties, import taxes, and handling fees imposed by the destination country. These charges are entirely the responsibility of the recipient and are not included in the order total or shipping fee charged by Lumière.",
    },

    # ── Returns — core ───────────────────────────────────────────────────────
    {
        "question": "What is your return policy?",
        "ground_truth": "Items are eligible for return within 30 days of the delivery date. Items must be in their original, unworn, unwashed condition with all original tags attached and returned in the original packaging where possible. The following items are not eligible for return under any circumstances: items marked as Final Sale, customised or monogrammed products, intimate apparel and swimwear, earrings and pierced jewellery, and gift cards.",
    },
    {
        "question": "How do I start a return?",
        "ground_truth": "Log into your Lumière account and navigate to Order History. Select the order containing the item you wish to return and click Request Return. You will receive a confirmation email within 1 business day containing a prepaid return shipping label (domestic orders only). Returns must be shipped within 7 days of the return approval.",
    },
    {
        "question": "How long does a refund take?",
        "ground_truth": "Once your return is received at our warehouse, our quality team inspects the item within 2–3 business days. If the return is approved, your refund is issued within 3–5 business days of approval. Credit and debit card refunds typically appear within 5–10 business days depending on your bank.",
    },
    {
        "question": "Can I exchange an item for a different size?",
        "ground_truth": "Yes. We offer exchanges for a different size or colour of the same product, subject to stock availability. Follow the same process as a return and select Exchange rather than Refund. Exchanges are processed once the original item is received and inspected. If the requested size is out of stock, we will issue store credit for the full value instead.",
    },
    {
        "question": "I received the wrong item. What should I do?",
        "ground_truth": "If your item arrives damaged, defective, or different from what you ordered, contact our support team within 48 hours of delivery. Include your order number, a clear photo of the item showing the issue, and a photo of the packaging. We will review your case within 4 business hours and offer your choice of a full replacement shipped with expedited delivery at no cost, a full refund, or store credit for 110% of the purchase price.",
    },

    # ── Returns — rephrased / edge cases ─────────────────────────────────────
    {
        "question": "Can I return a sale item?",
        "ground_truth": "Seasonal sale items (such as those from our annual Summer Sale and Winter Clearance events) are eligible for store credit only — not cash refunds. Items marked Final Sale at the time of purchase are not eligible for return at all.",
    },
    {
        "question": "I received a gift and want to return it. Can I?",
        "ground_truth": "Yes. You will need the order number from the original purchase — ask the gift giver or check the packing slip. Gift returns are processed as store credit issued to the recipient, not as a refund to the original purchaser's payment method.",
    },
    {
        "question": "What happens if my return is rejected?",
        "ground_truth": "If a return is rejected because the item shows signs of wear, damage, or missing tags, we will email you explaining the reason. You may choose to have the item returned to you at your expense, or we will dispose of it after 30 days.",
    },
    {
        "question": "Can I return earrings?",
        "ground_truth": "Earrings and pierced jewellery are not eligible for return under any circumstances for hygiene reasons.",
    },
    {
        "question": "My item developed a defect after a few weeks of use. Is that covered?",
        "ground_truth": "If a defect appears within 60 days of purchase (for example, stitching coming undone), contact us with photos and we will assess it under our quality guarantee. Items showing signs of misuse or damage caused by the customer are not covered.",
    },
    {
        "question": "Can I return an item I bought on sale and get a full price refund?",
        "ground_truth": "Refunds are always issued at the price actually paid, not the original retail price. If you used a discount code, you receive the discounted amount you paid.",
    },

    # ── Payments — core ──────────────────────────────────────────────────────
    {
        "question": "What payment methods do you accept?",
        "ground_truth": "Lumière accepts Visa, Mastercard, American Express, and Discover credit and debit cards. We also accept PayPal (including PayPal Pay Later), Apple Pay, Google Pay, Shop Pay, Klarna (Pay in 4 or Pay in 30), Afterpay (Pay in 4), and Lumière gift cards and store credit. We do not accept bank transfers, cheques, money orders, or cryptocurrency.",
    },
    {
        "question": "My payment was declined. What should I do?",
        "ground_truth": "A declined payment does not mean you have been charged. Common reasons include incorrect card details, a billing address mismatch, insufficient funds, a bank security block, a reached daily spending limit, or a 3D Secure authentication failure. Double-check your card number, expiry date, CVV, and billing address. If the issue persists, call the number on the back of your card or try a different payment method.",
    },
    {
        "question": "Do you offer buy now pay later?",
        "ground_truth": "Yes. We offer Klarna (Pay in 4 or Pay in 30) and Afterpay (Pay in 4) at checkout, splitting your purchase into interest-free instalments. Available on orders between $35 and $1,500. Eligibility is determined by Klarna or Afterpay based on their own criteria.",
    },
    {
        "question": "Can I use multiple discount codes?",
        "ground_truth": "Only one discount code can be applied per order. Discount codes cannot be combined with each other, but they can be combined with store credit and gift cards — apply the code first, then the credit at checkout.",
    },
    {
        "question": "Is it safe to enter my card details on your site?",
        "ground_truth": "Yes. Lumière uses tokenised payment via Apple Pay, Google Pay, and Shop Pay, which are our most secure checkout options. Card payments are processed securely and we do not store your full card number on our servers.",
    },

    # ── Payments — rephrased / edge cases ────────────────────────────────────
    {
        "question": "I see a charge from you that I don't recognise.",
        "ground_truth": "First check if a family member or someone with access to your device placed an order, and check your email including spam for an order confirmation. The charge may appear under a slightly different name — common variations include LUMIERE, LUMIERE FASHION, or our payment processor name STRIPE. If you still do not recognise the charge, contact our support team immediately with your full name, email address, the last 4 digits of the card charged, the charge amount, and the date it appeared. We will investigate within 4 business hours.",
    },
    {
        "question": "I missed a Klarna payment. What happens?",
        "ground_truth": "If a scheduled instalment payment fails, Klarna will notify you and attempt to charge again. Late fees may apply depending on your agreement with Klarna. Contact Klarna directly to manage your payment schedule — we cannot modify BNPL payment plans on your behalf.",
    },
    {
        "question": "How do I check my gift card balance?",
        "ground_truth": "Visit our website and enter your gift card code in the balance checker. Alternatively, contact support and we can look it up for you. Lumière gift cards do not expire and carry no monthly fees.",
    },
    {
        "question": "My discount code is not working. Why?",
        "ground_truth": "Check that the code is entered exactly as provided (codes are case-sensitive), has not expired, applies to the items in your cart (some codes exclude sale items or specific categories), and that the minimum order value is met if one is required.",
    },
    {
        "question": "Can I get a price adjustment if an item I bought goes on sale?",
        "ground_truth": "Yes. If an item you purchased goes on sale within 7 days of your purchase, contact us and we will issue store credit for the price difference. This applies once per order and does not apply to flash sales or limited-time promotions under 24 hours.",
    },
    {
        "question": "I need a VAT invoice for my purchase.",
        "ground_truth": "Contact support with your order number and we will generate a VAT invoice within 1 business day. A digital receipt is also included in your original order confirmation email.",
    },

    # ── Orders & Account ─────────────────────────────────────────────────────
    {
        "question": "Can I cancel my order after placing it?",
        "ground_truth": "Order cancellation details are not specified in our available documentation. Please contact our support team immediately with your order number and we will do our best to assist you before the order enters fulfilment.",
    },
    {
        "question": "How do I track my order?",
        "ground_truth": "You will receive a shipping confirmation email with a tracking number once your order is dispatched. Click the link in the email to track your shipment on the carrier's website directly.",
    },
    {
        "question": "How do I reset my password?",
        "ground_truth": "Password reset instructions are not covered in our current documentation. Please contact our support team and we will assist you with regaining access to your account.",
    },
    {
        "question": "Can I change the shipping address after placing my order?",
        "ground_truth": "Address change details are not specified in our available documentation. Please contact our support team immediately with your order number and we will do our best to assist you before the order is dispatched.",
    },

    # ── Products ─────────────────────────────────────────────────────────────
    {
        "question": "How do I find my size?",
        "ground_truth": "Every Lumière product page includes a detailed size guide specific to that item. We recommend consulting the size guide for each product rather than assuming your size is consistent across our range, as cut and fit can vary between collections. If you are between sizes, we generally recommend sizing up for a more comfortable fit, particularly for structured pieces like blazers and trousers.",
    },
    {
        "question": "Are your products ethically sourced?",
        "ground_truth": "Yes. All Lumière manufacturing partners are audited annually against the Fair Labor Association (FLA) Workplace Code of Conduct, covering fair wages, safe working conditions, no child labour, and workers' rights to organise. We use GOTS-certified organic cotton across our core basics range and are working toward carbon-neutral shipping by 2026.",
    },
    {
        "question": "How do I wash a silk garment?",
        "ground_truth": "Dry clean is recommended for silk garments. If hand washing, use cold water and a specialist silk detergent. Never wring or twist silk. Roll in a clean towel to remove excess water, then lay flat to dry away from direct sunlight. Iron on the lowest setting with a pressing cloth between the iron and the fabric.",
    },
    {
        "question": "How should I care for wool or cashmere?",
        "ground_truth": "Dry clean or hand wash in cold water with a wool-specific detergent. Never machine wash wool or cashmere — it will felt and shrink irreversibly. Lay flat to dry — hanging wool causes it to stretch out of shape. Store folded, not on hangers. Use cedar blocks or lavender sachets to deter moths.",
    },
    {
        "question": "My knitwear is pilling. Is this a defect?",
        "ground_truth": "Pilling on natural fibre knitwear is a normal characteristic of the fabric and not a defect. Use a fabric shaver or lint roller to remove pills gently. Pilling typically reduces after the first few washes.",
    },
    {
        "question": "How do I verify my item is authentic?",
        "ground_truth": "Every Lumière product is accompanied by a certificate of authenticity card and features a unique QR code sewn into the care label. Scan this QR code with any smartphone camera to verify your product is genuine on our verification page.",
    },
    {
        "question": "Do you offer a repair service?",
        "ground_truth": "Yes. Lumière offers a complimentary repair service for manufacturing defects and normal wear within 2 years of purchase. This covers loose or missing buttons, minor seam repairs, and broken zips arising from normal use. To request a repair, contact support with your order number and photos of the issue.",
    },
    {
        "question": "Can I wash organic cotton in a washing machine?",
        "ground_truth": "Yes. Machine wash cold on a gentle cycle using a mild, pH-neutral detergent. Do not use bleach or fabric softener. Tumble dry on low heat or lay flat to dry. Iron on medium heat while slightly damp. Organic cotton may shrink slightly on first wash — this is normal and accounted for in our sizing.",
    },

    # ── Edge cases — questions KB cannot fully answer (should escalate) ───────
    {
        "question": "I want to file a formal complaint about a rude customer service agent.",
        "ground_truth": "Formal complaints about agent conduct are not covered in our standard documentation. Please contact our support team directly and request to speak with a supervisor or the customer experience team — they will review the interaction and follow up with you.",
    },
    {
        "question": "I placed an order 3 weeks ago and still have not received it despite tracking showing delivered.",
        "ground_truth": "If tracking shows delivered but the item is missing, check around your property, with neighbours, and with building reception. Wait 24 hours as carriers sometimes mark packages as delivered slightly early. If still missing after 24 hours, contact our support team immediately. We will open a carrier investigation — most investigations are resolved within 3–5 business days. If the package is confirmed lost, we will reship your order or issue a full refund.",
    },
    {
        "question": "I was charged twice for the same order.",
        "ground_truth": "A declined payment does not mean you have been charged — your bank may place a temporary authorisation hold that disappears within 3–5 business days without an actual charge being made. If you believe you have been genuinely charged twice, contact our support team immediately with your full name, email, the last 4 digits of the card, both charge amounts, and the dates they appeared. We will investigate within 4 business hours and issue a refund for any confirmed duplicate charge.",
    },
]


def _add_reference_contexts(samples: list[dict]) -> list[dict]:
    """Run a retrieval pass for each question and attach reference_contexts."""
    try:
        from app.rag.qdrant_store import retrieve
    except Exception as exc:
        print(f"[warn] Could not import retriever ({exc}). reference_contexts will be omitted.")
        return samples

    enriched = []
    for i, sample in enumerate(samples):
        q = sample["question"]
        print(f"  [{i + 1}/{len(samples)}] Retrieving contexts for: {q[:60]}")
        try:
            raw_chunks = retrieve(q)
            contexts = [doc.page_content for doc, _ in raw_chunks] if raw_chunks else []
        except Exception as exc:
            print(f"    [warn] Retrieval failed: {exc}")
            contexts = []
        enriched.append({**sample, "reference_contexts": contexts})
    return enriched


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--with-contexts",
        action="store_true",
        help="Run a retrieval pass to populate reference_contexts (requires Qdrant running)",
    )
    args = parser.parse_args()

    out = ROOT / "data" / "eval_dataset.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    dataset = EVAL_DATASET
    if args.with_contexts:
        print("Populating reference_contexts via Qdrant retrieval...")
        dataset = _add_reference_contexts(dataset)

    out.write_text(json.dumps(dataset, indent=2))
    print(f"Wrote {len(dataset)} evaluation samples to {out}")
