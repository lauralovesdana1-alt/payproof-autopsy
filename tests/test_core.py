import copy
import unittest

from payproof.core import InvoiceCase, stall_risk_score, proof_packet, verify_packet, fix_checklist


def case(**evidence):
    return InvoiceCase(vendor="V", client="C", invoice_id="INV-1",
                       amount_usd=1000, due_date="2027-01-01", evidence=evidence)


class TestCore(unittest.TestCase):
    def test_full_packet_zero_risk(self):
        full = {k: True for k in
                ["signed_sow", "purchase_order", "delivery_proof",
                 "written_acceptance", "original_invoice", "ap_contact_named"]}
        self.assertEqual(stall_risk_score(case(**full)), 0)

    def test_empty_packet_max_risk(self):
        self.assertEqual(stall_risk_score(case()), 100)

    def test_hash_chain_verifies_and_tamper_breaks(self):
        packet = proof_packet(case(delivery_proof=True))
        self.assertTrue(verify_packet(packet))
        tampered = copy.deepcopy(packet)
        tampered["chain"][3]["payload"]["amount_usd"] = 999999
        self.assertFalse(verify_packet(tampered))

    def test_checklist_sorted_by_weight(self):
        weights = [f["weight"] for f in fix_checklist(case())]
        self.assertEqual(weights, sorted(weights, reverse=True))


if __name__ == "__main__":
    unittest.main()
