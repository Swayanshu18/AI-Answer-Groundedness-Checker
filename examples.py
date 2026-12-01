"""Self-contained example scenarios for return/refund policy groundedness checks."""

RETURN_REFUND_POLICY = (
    "Customers may return unused items within 30 days of delivery for a full refund.\n"
    "Items must be in original packaging with all tags attached.\n"
    "Refunds are issued to the original payment method within 5 business days after we receive the returned item.\n"
    "Opened or used items are not eligible for return unless the product is defective.\n"
    "Shipping costs for returns are paid by the customer unless the return is due to our error.\n"
    "Contact support at returns@example.com to start a return; a prepaid label is not provided by default."
)

# 1. SUPPORTED: answer accurately reflects the policy.
ANSWER_SUPPORTED = (
    "Customers may return unused items within 30 days of delivery for a full refund."
)

# 2. NOT_SUPPORTED: information not present in the policy.
ANSWER_NOT_SUPPORTED = (
    "Customers receive a free replacement with overnight shipping on all returns."
)

# 3. PARTIALLY_SUPPORTED: mix of supported timing and unsupported payment detail.
ANSWER_PARTIALLY_SUPPORTED = (
    "Refunds are issued within 5 business days by bank transfer after we receive the return."
)