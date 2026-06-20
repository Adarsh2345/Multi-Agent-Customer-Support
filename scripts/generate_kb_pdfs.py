"""
Generate 4 rich knowledge base PDFs for Lumière customer support.

Run once:
    python scripts/generate_kb_pdfs.py

Produces:
    data/returns_policy.pdf
    data/shipping_guide.pdf
    data/payment_troubleshooting.pdf
    data/product_care.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Document content
# ---------------------------------------------------------------------------

RETURNS_POLICY = {
    "title": "Lumière — Returns, Exchanges & Refunds Policy",
    "subtitle": "Comprehensive guide to our return process, eligibility rules, and refund timelines",
    "sections": [
        {
            "heading": "Return Eligibility",
            "body": """
Items are eligible for return within 30 days of the delivery date. To qualify, items must be in their original, unworn, unwashed condition with all original tags attached and returned in the original packaging where possible.

The following items are not eligible for return under any circumstances: items marked as Final Sale at the time of purchase, customised or monogrammed products, intimate apparel and swimwear for hygiene reasons, earrings and pierced jewellery, and gift cards.

If an item arrives damaged, defective, or incorrect, it is eligible for return or replacement regardless of the above conditions. You must report such issues within 48 hours of delivery with photographic evidence.

Seasonal sale items (excluding Final Sale items) are eligible for store credit only — not cash refunds. This applies to items purchased during our annual Summer Sale and Winter Clearance events.
            """,
        },
        {
            "heading": "How to Initiate a Return",
            "body": """
To start a return, log into your Lumière account and navigate to Order History. Select the order containing the item you wish to return and click Request Return. Select the item(s), choose your reason from the dropdown, and submit.

You will receive a confirmation email within 1 business day containing a prepaid return shipping label (domestic orders only). Print the label and attach it securely to the outside of your package. Drop the package at any authorised carrier location — you will find the accepted carrier printed on your label.

If you do not have a printer, visit any carrier location and provide your return reference number — they can print the label for you at no charge.

International customers are responsible for return shipping costs. We recommend using a tracked service as we cannot process refunds for items lost in return transit. Our return address for international shipments is provided in the return confirmation email.

Returns must be shipped within 7 days of the return approval. Labels expire after 14 days.
            """,
        },
        {
            "heading": "Refund Processing",
            "body": """
Once your return is received at our warehouse, our quality team inspects the item within 2–3 business days. You will receive an email confirming receipt and inspection outcome.

If the return is approved, your refund is issued within 3–5 business days of approval. Refunds are always processed to the original payment method. If you paid by credit or debit card, the funds typically appear within 5–10 business days depending on your bank or card issuer. PayPal refunds usually appear within 24–48 hours.

If you paid using Klarna or Afterpay, the refund is applied to your outstanding installment balance first. Any excess is returned to your linked bank account or card.

We do not issue refunds in cash, by cheque, or to a different payment method than the one used for the original purchase.

If your return is rejected (item shows signs of wear, damage, or missing tags), we will email you explaining the reason. You may choose to have the item returned to you at your expense, or we will dispose of it after 30 days.
            """,
        },
        {
            "heading": "Exchanges",
            "body": """
We offer exchanges for a different size or colour of the same product, subject to stock availability. To request an exchange, follow the same process as a return and select Exchange rather than Refund as your resolution type.

Exchanges are processed once the original item is received and inspected. If your requested exchange item is out of stock at the time of processing, we will issue a store credit for the full value instead.

We do not offer exchanges for a different product. If you want a different item, return the original for a refund and place a new order.

Exchange items are shipped with standard free shipping. Expedited shipping for exchanges is available at the standard shipping rates.

During peak periods (November–January), exchange processing may take an additional 3–5 business days due to higher volume.
            """,
        },
        {
            "heading": "Store Credit",
            "body": """
Store credit is issued as a Lumière gift code that can be applied at checkout. Gift codes do not expire and can be used across multiple orders. They cannot be transferred, sold, or exchanged for cash.

If you received a store credit and later decide you would prefer a cash refund, contact our support team within 90 days of the credit issuance — we can convert it at that time.

Store credit from seasonal sale items is issued at the purchase price, not the original retail price.

If you use store credit for a purchase and later return that item, the refund is issued as store credit, not back to the original payment method.
            """,
        },
        {
            "heading": "Damaged or Defective Items",
            "body": """
If your item arrives damaged, defective, or different from what you ordered, we sincerely apologise and will make it right immediately.

Contact our support team within 48 hours of delivery. Include your order number, a clear photo of the item showing the damage or defect, and a photo of the packaging. We will review your case within 4 business hours.

For defective items, we offer your choice of: a full replacement shipped with expedited delivery at no cost, a full refund to your original payment method, or store credit for 110% of the purchase price.

If the defect appears after use (e.g. stitching comes undone within 60 days), contact us with photos and we will assess it under our quality guarantee. Items showing signs of misuse or damage caused by the customer are not covered.

We cover return shipping for all damaged or defective item claims.
            """,
        },
        {
            "heading": "Gift Returns",
            "body": """
If you received a Lumière item as a gift and would like to return it, you can do so using the gift return process. You will need the order number from the original purchase (ask the gift giver or check the packing slip).

Gift returns are processed as store credit issued to the recipient, not as a refund to the original purchaser's payment method. This protects the privacy of the gift giver.

If the item was purchased more than 30 days ago but within 60 days, we will consider a gift exchange on a case-by-case basis. Contact our support team directly.
            """,
        },
    ],
}

SHIPPING_GUIDE = {
    "title": "Lumière — Complete Shipping Guide",
    "subtitle": "Delivery options, timelines, tracking, international shipping, and carrier information",
    "sections": [
        {
            "heading": "Domestic Shipping Options",
            "body": """
We offer three domestic shipping tiers for orders within the continental United States:

Standard Shipping: 5–7 business days. Free on orders over $75. $5.99 for orders under $75. Orders are processed the same business day if placed before 2 PM EST Monday through Friday. Orders placed after 2 PM EST or on weekends are processed the next business day.

Express Shipping: 2–3 business days. $12.99 flat rate. Available on all domestic orders. Same processing cutoff applies — orders before 2 PM EST ship the same day.

Overnight Shipping: Next business day delivery. $24.99 flat rate. Orders must be placed before 1 PM EST Monday through Thursday. Orders placed Friday after 1 PM EST will arrive the following Monday. Overnight is not available to PO Boxes or military addresses.

All orders include a tracking number sent via email once shipped. You can also track your order through the carrier's website directly.
            """,
        },
        {
            "heading": "Order Processing",
            "body": """
Orders are processed Monday through Friday, excluding US public holidays. Processing means the order is picked, packed, and handed to the carrier — it does not include the transit time.

You will receive two emails: an order confirmation immediately after purchase, and a shipping confirmation with your tracking number once the order is dispatched. If you do not receive a shipping confirmation within 2 business days, check your spam folder or contact support.

During peak periods (Black Friday, Cyber Monday, Christmas) processing times may extend to 2–3 business days. We will notify customers via email and on our website when extended processing is in effect.

If an item in your order is out of stock after your purchase, we will contact you within 4 business hours with options: wait for restock, substitute with a similar item, or receive a full refund for the out-of-stock item.
            """,
        },
        {
            "heading": "Shipment Tracking",
            "body": """
Your tracking number is included in the shipping confirmation email. Click the link in the email to track your shipment on the carrier's website.

Tracking information typically updates within 24 hours of your shipment being picked up by the carrier. If your tracking shows no updates for more than 48 hours after the shipping confirmation, it may be due to carrier scanning delays — this is common during high-volume periods.

If tracking shows your package as delivered but you have not received it, check the following: look around your property including side doors and garages, check with neighbours, check if a building manager or reception signed for it, and wait 24 hours as carriers sometimes mark packages as delivered slightly early.

If the package still cannot be located after 24 hours, contact our support team. We will open a carrier investigation. Most investigations are resolved within 3–5 business days. If the package is confirmed lost, we will reship your order or issue a full refund.
            """,
        },
        {
            "heading": "International Shipping",
            "body": """
We currently ship to the following regions: Canada, United Kingdom, European Union (all member states), Australia, New Zealand, Japan, Singapore, and the United Arab Emirates.

International shipping rates and estimated delivery times vary by destination:

Canada: $15.99, 7–10 business days.
United Kingdom: $19.99, 8–12 business days.
European Union: $22.99, 10–14 business days.
Australia and New Zealand: $24.99, 12–16 business days.
Japan and Singapore: $27.99, 10–14 business days.
United Arab Emirates: $29.99, 12–16 business days.

All international shipments are tracked. A tracking number is provided in the shipping confirmation email.

International delivery timelines are estimates and may vary due to customs processing, local postal service capacity, and public holidays in the destination country.
            """,
        },
        {
            "heading": "Customs, Duties and Import Taxes",
            "body": """
International orders may be subject to customs duties, import taxes, and handling fees imposed by the destination country. These charges are entirely the responsibility of the recipient and are not included in the order total or shipping fee charged by Lumière.

We are unable to predict the exact amount of customs charges as they vary by country, product category, and order value. We recommend checking your country's customs authority website for guidance before placing an order.

Customs charges are collected by the carrier or customs authority at the time of delivery or clearance. If you refuse to pay customs charges and the package is returned to us, we will issue a refund for the product value minus the original shipping cost and any return customs fees incurred.

We declare the accurate purchase value on all customs forms. We do not falsify customs declarations or mark orders as gifts to reduce duties — this is illegal and puts both parties at risk.
            """,
        },
        {
            "heading": "Shipping Restrictions",
            "body": """
We are currently unable to ship to the following locations: Russia, Belarus, North Korea, Iran, Cuba, Syria, and any other countries subject to international trade sanctions.

Within the United States, we ship to all 50 states including Alaska and Hawaii, as well as Puerto Rico and US Virgin Islands. Additional transit time of 3–5 business days applies to Alaska, Hawaii, and US territories. Overnight shipping is not available to these locations.

We do not ship to freight forwarders or package consolidation services. Orders placed with a freight forwarding address will be cancelled and refunded.

PO Box delivery is available for standard shipping only. Express and overnight shipping cannot be delivered to PO Boxes.
            """,
        },
        {
            "heading": "Lost, Damaged or Stolen Packages",
            "body": """
All Lumière orders are insured for the full purchase value during transit. If your order is lost, damaged in transit, or stolen after delivery, we will resolve it at no cost to you.

Lost in transit: If your tracking has shown no movement for 5 or more business days, contact us. We will open a carrier trace. If the package cannot be located within 7 business days, we will reship or refund.

Damaged in transit: If your package arrives with visible damage to the contents, take photos of the packaging and the items before removing anything. Contact us within 48 hours with the photos. We will reship or refund promptly.

Stolen after delivery (porch piracy): If your tracking shows delivered but the item is missing and not located after 24 hours, contact us. We will file a carrier claim. We strongly recommend adding Route Package Protection at checkout for an additional layer of coverage — it expedites resolution for stolen packages.
            """,
        },
    ],
}

PAYMENT_TROUBLESHOOTING = {
    "title": "Lumière — Payment Help & Troubleshooting Guide",
    "subtitle": "Resolving payment issues, understanding charges, and managing billing",
    "sections": [
        {
            "heading": "Accepted Payment Methods",
            "body": """
Lumière accepts the following payment methods at checkout:

Credit and Debit Cards: Visa, Mastercard, American Express, and Discover. We accept both credit and debit cards bearing these logos. Prepaid cards are accepted but not recommended as they can cause issues with address verification.

Digital Wallets: Apple Pay (Safari and iOS only), Google Pay (Chrome and Android), and Shop Pay. These use tokenised payment and are our most secure checkout options.

PayPal: Full PayPal account or PayPal guest checkout using a card. PayPal Pay Later is also available for eligible customers.

Buy Now Pay Later: Klarna (Pay in 4 or Pay in 30) and Afterpay (Pay in 4). Available on orders between $35 and $1,500. Eligibility is determined by the BNPL provider at checkout based on their own criteria.

Gift Cards and Store Credit: Lumière gift cards and store credit codes can be applied at checkout. They can be combined with any other payment method for the remaining balance.

We do not accept bank transfers, cheques, money orders, or cryptocurrency.
            """,
        },
        {
            "heading": "Payment Declined — Common Causes",
            "body": """
A declined payment does not mean you have been charged. Your bank may place a temporary hold that disappears within 3–5 business days, but no actual charge is made unless the payment is approved.

The most common reasons for a payment decline are:

Incorrect card details: Double-check the card number, expiry date, and CVV. A single wrong digit will cause a decline.

Billing address mismatch: The billing address you enter must exactly match what your bank has on file. Even small differences (abbreviated street vs full street name) can trigger a decline.

Insufficient funds: Your card does not have enough available credit or balance to cover the order total.

Bank security block: Your bank's fraud prevention system flagged the transaction as unusual. This is common for first-time purchases at a new merchant, large orders, or purchases made from a different location than usual. Call the number on the back of your card to authorise the transaction.

Daily spending limit: You have reached your card's daily spending limit. Contact your bank to increase it or use a different payment method.

Card expired: Check that your card is not expired. Even if you have a renewed card, your bank needs to update the expiry date in their system.

3D Secure failure: Your bank requires additional authentication (like a one-time password sent to your phone) and the verification timed out or failed. Try again and complete the verification promptly.
            """,
        },
        {
            "heading": "I See a Charge I Did Not Authorise",
            "body": """
If you see a charge from Lumière that you do not recognise, check the following before contacting us:

Check if a family member or someone with access to your device placed an order. Check your email (including spam) for an order confirmation from us.

The charge may appear under a slightly different name on your statement depending on your bank. Common variations include LUMIERE, LUMIERE FASHION, or our payment processor name STRIPE.

If you still do not recognise the charge, contact our support team immediately with your full name, email address, the last 4 digits of the card charged, the charge amount, and the date it appeared. We will investigate within 4 business hours.

If we confirm the charge is unauthorised, we will issue an immediate refund and flag the account for security review. You should also contact your bank to report the unauthorised charge and request a new card.

Do not file a chargeback before contacting us — we can usually resolve unauthorised charge cases within 24 hours, and chargebacks create additional delays and costs for both parties.
            """,
        },
        {
            "heading": "Buy Now Pay Later — Klarna and Afterpay",
            "body": """
Klarna and Afterpay allow you to split your purchase into 4 equal interest-free instalments. The first instalment is due at checkout; the remaining 3 are charged automatically every 2 weeks.

Eligibility: Not everyone is approved for BNPL. Approval is determined by Klarna or Afterpay based on their own assessment — we have no influence over this decision. If you are declined, try a different payment method.

Available for orders: $35 minimum, $1,500 maximum. BNPL cannot be combined with store credit or gift cards.

Missed payments: If a scheduled instalment payment fails, Klarna or Afterpay will notify you and attempt to charge again. Late fees may apply depending on your agreement with the provider. Contact Klarna or Afterpay directly to manage your payment schedule — we cannot modify BNPL payment plans on your behalf.

Refunds with BNPL: If you return an order paid with Klarna or Afterpay, the refund is applied to your outstanding balance first. If the refund exceeds your remaining balance, the difference is returned to your linked bank account or card within 5–10 business days.

Cancelling BNPL: If you want to cancel a BNPL agreement, you must contact Klarna or Afterpay directly. We cannot cancel BNPL agreements from our side.
            """,
        },
        {
            "heading": "Gift Cards",
            "body": """
Lumière gift cards are available in denominations of $25, $50, $100, $150, and $250. They are delivered digitally via email within 15 minutes of purchase.

Gift cards do not expire and carry no monthly fees. They can be used for multiple purchases until the balance is depleted. To check your gift card balance, visit our website and enter your gift card code in the balance checker, or contact support.

Gift cards cannot be redeemed for cash, transferred to another account, or used to purchase other gift cards.

If your gift card was lost, stolen, or the code is not working, contact support with the original purchase email. We can look up the card and reissue it.

If you received a gift card as a gift and the code is invalid, ask the gift giver to forward the original email from us — the code is only valid if it comes directly from our system.
            """,
        },
        {
            "heading": "Discount Codes and Promotions",
            "body": """
Only one discount code can be applied per order. Discount codes cannot be combined with each other.

Discount codes can be combined with store credit and gift cards — apply the code first, then the credit at checkout.

If a discount code is not working, check the following: the code is entered exactly as provided (codes are case-sensitive), the code has not expired, the items in your cart are eligible (some codes exclude sale items or specific categories), and the minimum order value is met if one is required.

Promotional discounts applied to orders that are later returned are refunded at the discounted price, not the full retail price. For example, if you used a 20% off code, you receive the amount you actually paid, not the original price.

Price adjustments: If an item you purchased goes on sale within 7 days of your purchase, contact us and we will issue a store credit for the price difference. This applies once per order and does not apply to flash sales or limited-time promotions under 24 hours.
            """,
        },
        {
            "heading": "Invoice and Receipt",
            "body": """
A digital receipt is included in your order confirmation email. If you need a VAT invoice or a more detailed receipt for expense purposes, contact support with your order number and we will generate one within 1 business day.

We do not provide paper invoices unless specifically requested. Paper invoices may take 5–7 business days to arrive by post.

If you need to update the billing address on a receipt for accounting purposes, contact support within 30 days of the purchase date.
            """,
        },
    ],
}

PRODUCT_CARE = {
    "title": "Lumière — Product Care, Sizing & Sustainability Guide",
    "subtitle": "How to care for your Lumière pieces, find the right size, and understand our sustainability commitments",
    "sections": [
        {
            "heading": "Finding Your Size",
            "body": """
Every Lumière product page includes a detailed size guide specific to that item. We strongly recommend consulting the size guide for each product rather than assuming your size is consistent across our range — cut and fit can vary between collections.

To measure yourself accurately: use a soft measuring tape, measure over your undergarments (not over clothing), and have someone assist you for the most accurate measurements.

Key measurements to take:

Chest or Bust: Measure around the fullest part of your chest, keeping the tape horizontal.
Waist: Measure around your natural waistline, the narrowest part of your torso.
Hips: Measure around the fullest part of your hips, approximately 8 inches below your waistline.
Inseam: Measure from your crotch to the bottom of your ankle along the inner leg.
Shoulder width: Measure from the edge of one shoulder to the other across your upper back.

If you are between sizes, we generally recommend sizing up for a more comfortable fit, particularly for structured pieces like blazers and trousers. For knitwear, sizing down is acceptable if you prefer a fitted look.

If you are unsure, contact our support team with your measurements and the specific item you are considering — our team will give you a personalised size recommendation.
            """,
        },
        {
            "heading": "Fabric Care by Material",
            "body": """
Proper care extends the life of your Lumière pieces significantly. Always check the care label inside the garment first — our general guidance below applies to most items but the label takes precedence.

Organic Cotton: Machine wash cold on a gentle cycle. Use a mild, pH-neutral detergent. Do not use bleach or fabric softener. Tumble dry on low heat or lay flat to dry. Iron on medium heat while slightly damp. Organic cotton may shrink slightly on first wash — this is normal and accounted for in our sizing.

Linen: Hand wash or machine wash on a delicate cycle in cold water. Linen is prone to shrinking in hot water. Do not wring — gently squeeze out water and lay flat to dry in shade. Linen naturally creases; iron while damp on a high setting for a crisp finish. Slight creasing is part of linen's natural character and considered acceptable.

Silk: Dry clean is recommended for silk garments. If hand washing, use cold water and a specialist silk detergent. Never wring or twist silk. Roll in a clean towel to remove excess water, then lay flat to dry away from direct sunlight. Iron on the lowest setting with a pressing cloth between the iron and the fabric.

Wool and Cashmere: Dry clean or hand wash in cold water with a wool-specific detergent. Never machine wash wool or cashmere — it will felt and shrink irreversibly. Lay flat to dry — hanging wool causes it to stretch out of shape. Store folded, not on hangers. Use cedar blocks or lavender sachets to deter moths.

Recycled Polyester: Machine wash cold on a gentle cycle. Wash in a Guppyfriend bag to capture microplastic fibres and prevent them entering the water system. Tumble dry on low or hang to dry. Do not iron directly — use a pressing cloth or steam.

Denim: Wash denim as infrequently as possible to preserve colour and shape. When washing, turn inside out and wash cold on a gentle cycle with similar colours. Air dry rather than tumble drying to preserve fit. Spot clean minor marks where possible.
            """,
        },
        {
            "heading": "Storage and Garment Care",
            "body": """
Proper storage protects your investment in quality garments.

Hanging vs folding: Hang structured pieces like blazers, coats, and dresses on padded or wooden hangers — wire hangers cause shoulder distortion. Fold knitwear, denim, and casual pieces — hanging these causes stretching.

Seasonal storage: Before storing pieces for the season, ensure they are clean — even invisible stains can attract moths and set permanently over time. Store in breathable garment bags, not plastic. Plastic traps moisture and can cause yellowing.

Leather and suede accessories: Apply a leather conditioner to leather pieces seasonally to prevent cracking. For suede, use a specialist suede protector spray. Store leather away from direct sunlight and heat sources. If leather gets wet, stuff with tissue paper and allow to dry naturally away from heat.

Pilling: Some natural fibre garments, particularly knitwear, may develop pilling with wear. This is a natural characteristic of the fabric and not a defect. Use a fabric shaver or lint roller to remove pills gently. Pilling typically reduces after the first few washes.

Jewellery: Store silver jewellery in anti-tarnish pouches or wrap in acid-free tissue paper. Remove jewellery before swimming, bathing, or applying perfume or lotions — chemicals cause tarnishing and can damage stones.
            """,
        },
        {
            "heading": "Sustainability and Ethics",
            "body": """
Lumière is committed to responsible fashion. We believe luxury and sustainability are not mutually exclusive — in fact, buying fewer, better-made pieces that last is the most sustainable choice a consumer can make.

Materials: We use GOTS-certified organic cotton across our core basics range. GOTS (Global Organic Textile Standard) certification ensures the entire supply chain from farming through to finished product meets rigorous environmental and social standards. We are transitioning our denim range to organic cotton by end of 2025.

Our outerwear and activewear lines use recycled polyester made from post-consumer plastic bottles. One Lumière outerwear piece uses approximately 30 recycled plastic bottles.

Manufacturing: All our manufacturing partners are audited annually against the Fair Labor Association (FLA) Workplace Code of Conduct. This covers fair wages, safe working conditions, no child labour, and workers' rights to organise. Audit reports are available on request.

Carbon footprint: We are working toward carbon-neutral shipping by 2026 through a combination of carrier partnerships with lower-emission vehicles, carbon offsetting for remaining emissions, and encouraging customers to consolidate orders.

Packaging: All Lumière packaging is made from recycled or FSC-certified materials. Our shipping boxes are 100% recyclable. We eliminated single-use plastic from our packaging in 2023. Our tissue paper is acid-free and recyclable.

Longevity programme: We offer a free repair service for Lumière garments within 2 years of purchase. Minor repairs (loose buttons, seam repairs) are carried out by our in-house team. More complex repairs are assessed case by case. Contact support with photos of the repair needed and your order number.
            """,
        },
        {
            "heading": "Product Authenticity",
            "body": """
Every Lumière product is accompanied by a certificate of authenticity card and features a unique QR code sewn into the care label. Scan this QR code with any smartphone camera to verify your product is genuine.

If the QR code does not resolve to our verification page, or if the certificate of authenticity appears to be missing or tampered with, contact our support team immediately.

Lumière products are sold exclusively through our official website and authorised retail partners listed on our website. We are not responsible for counterfeit products purchased through third-party marketplaces such as Amazon, eBay, or Depop. If you purchased what you believe to be a Lumière product from a third-party seller and suspect it is counterfeit, contact us and we will advise.

Our authorised retail partners maintain the same quality and authenticity standards. If you purchased from an authorised retailer and have authenticity concerns, contact us with the retailer's name and your receipt.
            """,
        },
        {
            "heading": "Repairs and Alterations",
            "body": """
Lumière offers a complimentary repair service for manufacturing defects and normal wear within 2 years of purchase. This covers loose or missing buttons, minor seam repairs, broken zips (manufacturing fault), and similar issues arising from normal use.

To request a repair, contact support with your order number, photos of the issue, and a brief description. Our team will assess whether the issue qualifies for the free repair programme or falls outside its scope.

Items sent for repair should be clean. We reserve the right to return unclean items before carrying out repairs.

For alterations (hemming, taking in or letting out seams, altering sleeve length), we work with a network of recommended local tailors in major cities. Contact support with your location and we will provide the nearest partner tailor. Alteration costs are borne by the customer.

We do not recommend attempting repairs or alterations yourself as this may void any remaining warranty and can damage the garment.
            """,
        },
    ],
}


# ---------------------------------------------------------------------------
# PDF generator
# ---------------------------------------------------------------------------

def generate_pdf(content: dict, output_path: Path) -> None:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
    except ImportError:
        print("reportlab not installed. Run: pip install reportlab")
        sys.exit(1)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=1 * inch,
        rightMargin=1 * inch,
        topMargin=1 * inch,
        bottomMargin=1 * inch,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle", parent=styles["Title"],
        fontSize=18, spaceAfter=6,
        textColor=colors.HexColor("#1a1a2e"),
    )
    subtitle_style = ParagraphStyle(
        "DocSub", parent=styles["Normal"],
        fontSize=10, spaceAfter=24,
        textColor=colors.HexColor("#4a4a6a"), italic=True,
    )
    heading_style = ParagraphStyle(
        "SectionHead", parent=styles["Heading2"],
        fontSize=12, spaceBefore=18, spaceAfter=8,
        textColor=colors.HexColor("#1e3a5f"),
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontSize=9.5, spaceAfter=6,
        textColor=colors.HexColor("#2d2d2d"),
        leading=15,
    )

    story = []
    story.append(Paragraph(content["title"], title_style))
    story.append(Paragraph(content["subtitle"], subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e5e7eb"), spaceAfter=12))

    for section in content["sections"]:
        story.append(Paragraph(section["heading"], heading_style))
        for para in section["body"].strip().split("\n\n"):
            text = para.strip()
            if text:
                story.append(Paragraph(text, body_style))
        story.append(Spacer(1, 6))

    doc.build(story)
    print(f"Generated: {output_path}")


if __name__ == "__main__":
    out_dir = Path(__file__).parent.parent / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    generate_pdf(RETURNS_POLICY,        out_dir / "returns_policy.pdf")
    generate_pdf(SHIPPING_GUIDE,        out_dir / "shipping_guide.pdf")
    generate_pdf(PAYMENT_TROUBLESHOOTING, out_dir / "payment_troubleshooting.pdf")
    generate_pdf(PRODUCT_CARE,          out_dir / "product_care.pdf")

    print(f"\nAll 4 PDFs generated in {out_dir}")
