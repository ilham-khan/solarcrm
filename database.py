"""SolarCRM: validated CRUD, stage transitions, and payment accounting in SQLite."""
from pathlib import Path
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
import json, sqlite3

ROOT=Path(__file__).resolve().parent
STAGES={"Lead":{"Quoted","Cancelled"},"Quoted":{"Approved","Cancelled"},"Approved":{"Installing","Cancelled"},"Installing":{"Completed","Cancelled"},"Completed":set(),"Cancelled":set()}
TYPES={"Residential","Commercial","Institutional"}

def text(value,label,limit=100):
    v=str(value or "").strip()
    if not v or len(v)>limit: raise ValueError(f"{label} is required (maximum {limit} characters).")
    return v

def number(value,label,minimum=1,maximum=1_000_000_000,places=0):
    try:
        if isinstance(value,bool): raise ValueError()
        n=Decimal(str(value))
        if not n.is_finite() or not minimum<=n<=maximum or n!=n.quantize(Decimal(10)**-places): raise ValueError()
        return int(n) if places==0 else float(n)
    except (ValueError,InvalidOperation): raise ValueError(f"{label} must be a valid number from {minimum} to {maximum}.") from None

def valid_date(v):
    try:
        d=date.fromisoformat(str(v))
        if d.isoformat()!=v: raise ValueError()
        return v
    except (ValueError,TypeError): raise ValueError("Use a valid YYYY-MM-DD date.") from None

class Store:
    def __init__(self,path):
        self.path=str(path)
        with self.connection() as c:
            c.executescript((ROOT/"schema.sql").read_text())
            if not c.execute("SELECT 1 FROM customers LIMIT 1").fetchone(): self._seed(c)

    @contextmanager
    def connection(self):
        c=sqlite3.connect(self.path,timeout=5)
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            yield c
            c.commit()
        except:
            c.rollback()
            raise
        finally: c.close()

    def _seed(self,c):
        data=json.loads((ROOT/"sample_data.json").read_text())
        for t in ("payments","projects","customers"): c.execute(f"DELETE FROM {t}")
        c.executemany("INSERT INTO customers VALUES (:id,:name,:city,:type)",data["customers"])
        c.executemany("INSERT INTO projects VALUES (:id,:customerId,:name,:capacity,:quote,:stage,:due)",data["projects"])
        c.executemany("INSERT INTO payments VALUES (:id,:projectId,:amount,:date)",data["payments"])

    def _snapshot(self,c):
        queries={"customers":"SELECT id,name,city,type FROM customers ORDER BY id","projects":"SELECT id,customer_id AS customerId,name,capacity,quote,stage,due FROM projects ORDER BY CAST(SUBSTR(id,2) AS INTEGER)","payments":"SELECT id,project_id AS projectId,amount,date FROM payments ORDER BY CAST(SUBSTR(id,2) AS INTEGER)"}
        return {k:[dict(r) for r in c.execute(q)] for k,q in queries.items()}

    def snapshot(self):
        with self.connection() as c: return self._snapshot(c)

    @staticmethod
    def _id(c,table,prefix):
        assert table in ("customers","projects","payments")
        n=c.execute(f"SELECT COALESCE(MAX(CAST(SUBSTR(id,2) AS INTEGER)),0)+1 FROM {table}").fetchone()[0]
        return f"{prefix}{n:03d}"

    @staticmethod
    def _row(c,table,id):
        assert table in ("projects","customers")
        row=c.execute(f"SELECT * FROM {table} WHERE id=?",(id,)).fetchone()
        if not row: raise ValueError(f"{table[:-1].capitalize()} not found.")
        return row

    @staticmethod
    def _paid(c,id):
        return c.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE project_id=?",(id,)).fetchone()[0]

    def transact(self,action,p):
        if not isinstance(p,dict): raise ValueError("Payload must be an object.")
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")
            if action=="reset": self._seed(c)
            elif action=="customer":
                name=text(p.get("name"),"Customer name"); city=text(p.get("city"),"City",60); typ=p.get("type")
                if typ not in TYPES: raise ValueError("Choose a valid customer type.")
                if p.get("id"):
                    self._row(c,"customers",p["id"])
                    c.execute("UPDATE customers SET name=?,city=?,type=? WHERE id=?",(name,city,typ,p["id"]))
                else: c.execute("INSERT INTO customers VALUES (?,?,?,?)",(self._id(c,"customers","C"),name,city,typ))
            elif action=="project":
                customer=self._row(c,"customers",p.get("customerId"))["id"]
                name=text(p.get("name"),"Project name"); cap=number(p.get("capacity"),"Capacity",Decimal(".01"),1000,2)
                quote=number(p.get("quote"),"Quote"); due=valid_date(p.get("due"))
                if p.get("id"):
                    row=self._row(c,"projects",p["id"])
                    if row["stage"] in ("Completed","Cancelled"): raise ValueError("Closed projects cannot be edited.")
                    if quote<self._paid(c,row["id"]): raise ValueError("Quote cannot be less than received payments.")
                    c.execute("UPDATE projects SET customer_id=?,name=?,capacity=?,quote=?,due=? WHERE id=?",(customer,name,cap,quote,due,row["id"]))
                else: c.execute("INSERT INTO projects VALUES (?,?,?,?,?,?,?)",(self._id(c,"projects","P"),customer,name,cap,quote,"Lead",due))
            elif action=="stage":
                row=self._row(c,"projects",p.get("id")); target=p.get("stage")
                if target not in STAGES[row["stage"]]: raise ValueError("Invalid stage transition.")
                if target=="Cancelled" and self._paid(c,row["id"]): raise ValueError("A project with payments cannot be cancelled in this prototype.")
                c.execute("UPDATE projects SET stage=? WHERE id=?",(target,row["id"]))
            elif action=="payment":
                row=self._row(c,"projects",p.get("projectId"))
                if row["stage"] not in ("Approved","Installing","Completed"): raise ValueError("Payments require an approved project.")
                amount=number(p.get("amount"),"Payment")
                if amount>row["quote"]-self._paid(c,row["id"]): raise ValueError("Payment exceeds the outstanding balance.")
                c.execute("INSERT INTO payments VALUES (?,?,?,?)",(self._id(c,"payments","R"),row["id"],amount,valid_date(p.get("date"))))
            else: raise ValueError("Unknown operation.")
            return self._snapshot(c)
