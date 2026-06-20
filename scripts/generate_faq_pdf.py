"""
Generate a mock D2C e-commerce FAQ PDF with 20 entries.

Run once before ingestion:
    python scripts/generate_faq_pdf.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 20-entry D2C e-commerce FAQ
# ---------------------------------------------------------------------------
FAQ_ENTRIES: list[dict[str, str]] = [
    # Shipping
    {
        "category": "Shipping",
        "question": "How long does standard shipping take?",
        "answer": (
            "Standard shipping typically takes 5–7 business days within the continental US. "
            "Orders placed before 2 PM EST on weekdays are processed the same day. "
            "You will receive a tracking number via email once your order ships."
        ),
    },
    {
        "category": "Shipping",
        "question": "Do you offer express or overnight shipping?",
        "answer": (
            "Yes! We offer Express Shipping (2–3 business days) for $12.99 and Overnight Shipping "
            "(next business day) for $24.99. These options are available at checkout. "
            "Orders must be placed before 1 PM EST for same-day processing."
        ),
    },
    {
        "category": "Shipping",
        "question": "Do you ship internationally?",
        "answer": (
            "We currently ship to Canada, the UK, Australia, and most EU countries. "
            "International orders typically arrive within 10–14 business days. "
            "Customs duties and import taxes are the responsibility of the recipient and are not included in our prices."
        ),
    },
    {
        "category": "Shipping",
        "question": "My tracking number shows no updates. What should I do?",
        "answer": (
            "Tracking information can take up to 24 hours to appear after your shipment is scanned. "
            "If there are no updates after 48 hours, please contact our support team with your order number "
            "and we will investigate with the carrier immediately."
        ),
    },
    {
        "category": "Shipping",
        "question": "What happens if my package is lost or damaged during shipping?",
        "answer": (
            "All orders are insured up to $100. If your package is lost or arrives damaged, contact us within "
            "7 days of the expected delivery date. We will file a carrier claim on your behalf and either "
            "reship your order or issue a full refund, at your preference."
        ),
    },
    # Returns & Refunds
    {
        "category": "Returns & Refunds",
        "question": "What is your return policy?",
        "answer": (
            "We accept returns within 30 days of delivery for items in their original, unused condition with tags "
            "attached. Sale items marked 'Final Sale' are not eligible for return. To initiate a return, visit "
            "our Returns Portal on the website or email support with your order number."
        ),
    },
    {
        "category": "Returns & Refunds",
        "question": "How do I start a return?",
        "answer": (
            "Go to our website, navigate to 'My Orders', select the order, and click 'Request Return'. "
            "You will receive a prepaid return label via email within 1 business day. "
            "Drop the package at any authorized carrier location. Refunds are processed within 5–7 business days "
            "after we receive the item."
        ),
    },
    {
        "category": "Returns & Refunds",
        "question": "Can I exchange an item instead of returning it?",
        "answer": (
            "Yes, exchanges are available for different sizes or colors of the same product, subject to stock "
            "availability. To request an exchange, contact our support team within 30 days of delivery. "
            "We will send the replacement once the original item is returned."
        ),
    },
    {
        "category": "Returns & Refunds",
        "question": "How long does it take to receive my refund?",
        "answer": (
            "Once we receive and inspect your return, refunds are issued within 3–5 business days. "
            "The credit will appear on your original payment method within 5–10 business days depending on "
            "your bank or card issuer. You will receive a refund confirmation email when processed."
        ),
    },
    {
        "category": "Returns & Refunds",
        "question": "I received the wrong item. What should I do?",
        "answer": (
            "We sincerely apologize for the mix-up! Please contact our support team within 48 hours of delivery "
            "with a photo of the item received and your order number. We will ship the correct item with "
            "expedited delivery at no cost and provide a prepaid return label for the wrong item."
        ),
    },
    # Payments
    {
        "category": "Payments",
        "question": "What payment methods do you accept?",
        "answer": (
            "We accept all major credit and debit cards (Visa, Mastercard, American Express, Discover), "
            "PayPal, Apple Pay, Google Pay, and Shop Pay. We also accept gift cards issued by our store. "
            "Payments are processed securely via Stripe."
        ),
    },
    {
        "category": "Payments",
        "question": "Is it safe to enter my credit card details on your site?",
        "answer": (
            "Absolutely. Our checkout is secured with 256-bit SSL encryption and is PCI-DSS Level 1 compliant. "
            "We never store your full card number — all payment data is handled directly by our payment processor, Stripe."
        ),
    },
    {
        "category": "Payments",
        "question": "Can I use multiple discount codes on the same order?",
        "answer": (
            "Only one discount code can be applied per order. If you have a store credit and a promotional code, "
            "you can apply the store credit at checkout after entering the promo code. "
            "Gift cards and loyalty points can be combined with a single discount code."
        ),
    },
    {
        "category": "Payments",
        "question": "My payment was declined. What should I do?",
        "answer": (
            "Payment declines are usually caused by incorrect billing information, insufficient funds, or "
            "your bank flagging an unfamiliar transaction. Please verify your card details and billing address, "
            "then try again. If the issue persists, contact your bank or try an alternate payment method. "
            "Our team cannot override payment declines."
        ),
    },
    {
        "category": "Payments",
        "question": "Do you offer buy now, pay later (BNPL) options?",
        "answer": (
            "Yes! We offer Klarna and Afterpay at checkout, allowing you to split your purchase into 4 "
            "interest-free installments. Eligibility is determined by Klarna/Afterpay and is not guaranteed. "
            "BNPL is available for orders between $35 and $1,500."
        ),
    },
    # Orders & Account
    {
        "category": "Orders & Account",
        "question": "Can I modify or cancel my order after placing it?",
        "answer": (
            "Orders can be modified or cancelled within 1 hour of placement, before they enter our fulfillment "
            "pipeline. Contact support immediately with your order number. After 1 hour, orders cannot be changed "
            "and must follow the standard return process once delivered."
        ),
    },
    {
        "category": "Orders & Account",
        "question": "How do I track my order?",
        "answer": (
            "Once your order ships, you'll receive a shipping confirmation email with a tracking number. "
            "Click the link in the email or visit our 'Track Order' page and enter your order number and "
            "email address. You can also track orders directly on the carrier's website."
        ),
    },
    {
        "category": "Orders & Account",
        "question": "I forgot my account password. How do I reset it?",
        "answer": (
            "On the login page, click 'Forgot Password' and enter your registered email address. "
            "You will receive a password reset link within 5 minutes. The link expires after 24 hours. "
            "If you don't see the email, check your spam folder or contact support."
        ),
    },
    # Products
    {
        "category": "Products",
        "question": "How do I find the right size?",
        "answer": (
            "Each product page includes a detailed size guide with measurements in both inches and centimeters. "
            "We recommend measuring yourself and comparing to the size chart rather than relying on your usual size, "
            "as sizing can vary between product lines. If you're between sizes, we suggest sizing up for a more "
            "comfortable fit."
        ),
    },
    {
        "category": "Products",
        "question": "Are your products ethically sourced?",
        "answer": (
            "Yes. We are committed to ethical and sustainable practices. All our manufacturers are audited annually "
            "against the Fair Labor Association (FLA) code of conduct. We use GOTS-certified organic cotton where "
            "possible and are working toward carbon-neutral shipping by 2026. "
            "You can read our full sustainability report on our website."
        ),
    },
]


def generate_faq_pdf(output_path: Path) -> None:
    """Write the FAQ entries to a PDF file using reportlab."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
        )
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
        "Title", parent=styles["Title"], fontSize=20, spaceAfter=6, textColor=colors.HexColor("#1a1a2e")
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"], fontSize=11, spaceAfter=20,
        textColor=colors.HexColor("#4a4a6a"), italic=True
    )
    category_style = ParagraphStyle(
        "Category", parent=styles["Heading2"], fontSize=13, spaceBefore=16, spaceAfter=6,
        textColor=colors.HexColor("#2563eb"), borderPad=4
    )
    question_style = ParagraphStyle(
        "Question", parent=styles["Normal"], fontSize=11, spaceBefore=10, spaceAfter=4,
        fontName="Helvetica-Bold", textColor=colors.HexColor("#111827")
    )
    answer_style = ParagraphStyle(
        "Answer", parent=styles["Normal"], fontSize=10, spaceAfter=8,
        textColor=colors.HexColor("#374151"), leading=15
    )

    story = []

    story.append(Paragraph("ShopEasy Customer Support", title_style))
    story.append(Paragraph("Frequently Asked Questions — D2C E-Commerce Help Center", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e5e7eb"), spaceAfter=10))

    current_category = None
    for entry in FAQ_ENTRIES:
        if entry["category"] != current_category:
            current_category = entry["category"]
            story.append(Paragraph(current_category, category_style))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#dbeafe"), spaceAfter=4))

        story.append(Paragraph(f"Q: {entry['question']}", question_style))
        story.append(Paragraph(f"A: {entry['answer']}", answer_style))

    doc.build(story)
    print(f"FAQ PDF generated: {output_path} ({len(FAQ_ENTRIES)} entries)")


if __name__ == "__main__":
    output = Path(__file__).parent.parent / "data" / "ecommerce_faq.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    generate_faq_pdf(output)
