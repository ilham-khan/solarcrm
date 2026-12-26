import json, sqlite3, tempfile, unittest
from pathlib import Path
from database import Store
class SolarCRMTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.store=Store(Path(self.tmp.name)/"test.sqlite3")
    def tearDown(self): self.tmp.cleanup()
    def test_seed_integrity(self):
        s=self.store.snapshot(); self.assertEqual([len(s[k]) for k in ("customers","projects","payments")],[12,12,7])
        with self.store.connection() as c: self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(),[])
    def test_create_customer(self):
        s=self.store.transact("customer",dict(name="Test",city="Swat",type="Residential")); self.assertEqual(s["customers"][-1]["id"],"C013")
    def test_edit_customer(self):
        s=self.store.transact("customer",dict(id="C001",name="Test",city="Swat",type="Commercial")); self.assertEqual(s["customers"][0]["name"],"Test")
    def test_create_project(self):
        s=self.store.transact("project",dict(customerId="C001",name="Test",capacity=5.25,quote=5000,due="2026-12-30")); self.assertEqual(s["projects"][-1]["stage"],"Lead")
    def test_bad_customer(self):
        with self.assertRaises(ValueError): self.store.transact("project",dict(customerId="missing",name="Test",capacity=5,quote=5000,due="2026-12-30"))
    def test_transition(self):
        s=self.store.transact("stage",dict(id="P006",stage="Quoted"))
        self.assertEqual(s["projects"][5]["stage"],"Quoted")
        with self.assertRaises(ValueError): self.store.transact("stage",dict(id="P006",stage="Completed"))
    def test_payment(self):
        self.store.transact("payment",dict(projectId="P003",amount=100000,date="2026-12-23"))
        with self.store.connection() as c:
            r=c.execute("SELECT received,outstanding FROM project_balance WHERE id='P003'").fetchone()
            self.assertEqual(tuple(r),(450000,1400000))
    def test_overpayment_rolls_back(self):
        before=self.store.snapshot()
        with self.assertRaises(ValueError): self.store.transact("payment",dict(projectId="P003",amount=1500001,date="2026-12-23"))
        self.assertEqual(self.store.snapshot(),before)
    def test_lead_payment_rejected(self):
        with self.assertRaises(ValueError): self.store.transact("payment",dict(projectId="P006",amount=10,date="2026-12-23"))
    def test_invalid_calendar_date(self):
        with self.assertRaises(ValueError): self.store.transact("payment",dict(projectId="P003",amount=10,date="2026-02-30"))
    def test_cancel_with_payment_rejected(self):
        with self.assertRaises(ValueError): self.store.transact("stage",dict(id="P003",stage="Cancelled"))
    def test_quote_below_payments_fails(self):
        p=self.store.snapshot()["projects"][2]; p["quote"]=1
        with self.assertRaises(ValueError): self.store.transact("project",p)
    def test_reset(self):
        self.store.transact("customer",dict(name="Test",city="Swat",type="Residential")); self.assertEqual(len(self.store.transact("reset",{})["customers"]),12)
if __name__=="__main__": unittest.main()
