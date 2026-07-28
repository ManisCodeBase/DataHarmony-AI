"""SAP ERP seed data script."""
import asyncio
import os
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/mcp_demo")

VENDORS = [
    {"id": "VEN-001", "name": "Siemens AG", "code": "SIE-001", "contact_name": "Klaus Weber", "email": "procurement@siemens.de", "phone": "+49-89-636-00", "country": "Germany", "city": "Munich", "payment_terms": "NET30"},
    {"id": "VEN-002", "name": "Bosch GmbH", "code": "BOS-001", "contact_name": "Anna Mueller", "email": "orders@bosch.de", "phone": "+49-711-400-0", "country": "Germany", "city": "Stuttgart", "payment_terms": "NET45"},
    {"id": "VEN-003", "name": "3M Company", "code": "3MM-001", "contact_name": "John Smith", "email": "industrial@3m.com", "phone": "+1-651-733-1110", "country": "USA", "city": "St. Paul", "payment_terms": "NET30"},
    {"id": "VEN-004", "name": "Honeywell", "code": "HON-001", "contact_name": "Sarah Johnson", "email": "supply@honeywell.com", "phone": "+1-877-841-2840", "country": "USA", "city": "Charlotte", "payment_terms": "NET60"},
    {"id": "VEN-005", "name": "ABB Ltd", "code": "ABB-001", "contact_name": "Erik Lindqvist", "email": "orders@abb.com", "phone": "+41-43-317-7111", "country": "Switzerland", "city": "Zurich", "payment_terms": "NET30"},
    {"id": "VEN-006", "name": "Emerson Electric", "code": "EMR-001", "contact_name": "David Brown", "email": "procurement@emerson.com", "phone": "+1-314-553-2000", "country": "USA", "city": "St. Louis", "payment_terms": "NET45"},
    {"id": "VEN-007", "name": "Parker Hannifin", "code": "PAR-001", "contact_name": "Michael Davis", "email": "orders@parker.com", "phone": "+1-216-896-3000", "country": "USA", "city": "Cleveland", "payment_terms": "NET30"},
    {"id": "VEN-008", "name": "Schneider Electric", "code": "SCH-001", "contact_name": "Pierre Dupont", "email": "orders@schneider.com", "phone": "+33-1-41-29-70-00", "country": "France", "city": "Rueil-Malmaison", "payment_terms": "NET30"},
    {"id": "VEN-009", "name": "Yokogawa", "code": "YOK-001", "contact_name": "Kenji Tanaka", "email": "sales@yokogawa.com", "phone": "+81-422-52-5555", "country": "Japan", "city": "Tokyo", "payment_terms": "NET45"},
    {"id": "VEN-010", "name": "Rockwell Automation", "code": "ROC-001", "contact_name": "James Wilson", "email": "orders@rockwell.com", "phone": "+1-414-382-2000", "country": "USA", "city": "Milwaukee", "payment_terms": "NET30"},
]

COST_CENTERS = [
    {"id": "CC-001", "code": "CC-1000", "name": "Manufacturing Operations", "department": "Operations", "budget": 5000000.00, "spent": 1200000.00},
    {"id": "CC-002", "code": "CC-2000", "name": "R&D Engineering", "department": "Engineering", "budget": 3000000.00, "spent": 800000.00},
    {"id": "CC-003", "code": "CC-3000", "name": "Facilities Management", "department": "Facilities", "budget": 1500000.00, "spent": 450000.00},
    {"id": "CC-004", "code": "CC-4000", "name": "IT Infrastructure", "department": "IT", "budget": 2000000.00, "spent": 900000.00},
    {"id": "CC-005", "code": "CC-5000", "name": "Quality Assurance", "department": "Quality", "budget": 800000.00, "spent": 200000.00},
]

MATERIALS = [
    {"id": "MAT-001", "material_number": "M-100001", "description": "Industrial Servo Motor 5kW", "category": "Electrical", "unit_of_measure": "EA", "standard_price": 1250.00, "weight_kg": 12.5},
    {"id": "MAT-002", "material_number": "M-100002", "description": "Hydraulic Cylinder 100mm Bore", "category": "Mechanical", "unit_of_measure": "EA", "standard_price": 450.00, "weight_kg": 8.2},
    {"id": "MAT-003", "material_number": "M-100003", "description": "PLC Controller Module Siemens S7-1500", "category": "Electronics", "unit_of_measure": "EA", "standard_price": 3200.00, "weight_kg": 1.8},
    {"id": "MAT-004", "material_number": "M-100004", "description": "Stainless Steel Pipe 2 inch DN50", "category": "Piping", "unit_of_measure": "M", "standard_price": 45.00, "weight_kg": 3.1},
    {"id": "MAT-005", "material_number": "M-100005", "description": "Ball Bearing SKF 6204", "category": "Mechanical", "unit_of_measure": "EA", "standard_price": 18.50, "weight_kg": 0.1},
    {"id": "MAT-006", "material_number": "M-100006", "description": "Variable Frequency Drive 22kW", "category": "Electrical", "unit_of_measure": "EA", "standard_price": 2800.00, "weight_kg": 15.0},
    {"id": "MAT-007", "material_number": "M-100007", "description": "Pressure Sensor 0-100 bar", "category": "Instrumentation", "unit_of_measure": "EA", "standard_price": 380.00, "weight_kg": 0.3},
    {"id": "MAT-008", "material_number": "M-100008", "description": "Conveyor Belt 500mm Width", "category": "Mechanical", "unit_of_measure": "M", "standard_price": 85.00, "weight_kg": 4.5},
    {"id": "MAT-009", "material_number": "M-100009", "description": "Industrial Safety Gloves M", "category": "Safety", "unit_of_measure": "PK", "standard_price": 12.00, "weight_kg": 0.2},
    {"id": "MAT-010", "material_number": "M-100010", "description": "Gear Box 1:10 Ratio 1kW", "category": "Mechanical", "unit_of_measure": "EA", "standard_price": 620.00, "weight_kg": 6.8},
    {"id": "MAT-011", "material_number": "M-100011", "description": "Touch Screen HMI Panel 10 inch", "category": "Electronics", "unit_of_measure": "EA", "standard_price": 1800.00, "weight_kg": 1.5},
    {"id": "MAT-012", "material_number": "M-100012", "description": "Air Compressor 7.5kW 500L", "category": "Pneumatics", "unit_of_measure": "EA", "standard_price": 4500.00, "weight_kg": 120.0},
    {"id": "MAT-013", "material_number": "M-100013", "description": "Ethernet Switch 24-port", "category": "Networking", "unit_of_measure": "EA", "standard_price": 950.00, "weight_kg": 2.2},
    {"id": "MAT-014", "material_number": "M-100014", "description": "Welding Rod AWS E7018 5kg", "category": "Consumables", "unit_of_measure": "PK", "standard_price": 28.00, "weight_kg": 5.0},
    {"id": "MAT-015", "material_number": "M-100015", "description": "Flow Meter Electromagnetic DN80", "category": "Instrumentation", "unit_of_measure": "EA", "standard_price": 2200.00, "weight_kg": 4.2},
    {"id": "MAT-016", "material_number": "M-100016", "description": "Stainless Steel Valve Gate 3 inch", "category": "Piping", "unit_of_measure": "EA", "standard_price": 320.00, "weight_kg": 2.8},
    {"id": "MAT-017", "material_number": "M-100017", "description": "Industrial Paint Gray RAL7035 20L", "category": "Consumables", "unit_of_measure": "EA", "standard_price": 85.00, "weight_kg": 20.0},
    {"id": "MAT-018", "material_number": "M-100018", "description": "Safety Light Curtain Type 4", "category": "Safety", "unit_of_measure": "EA", "standard_price": 1450.00, "weight_kg": 1.1},
    {"id": "MAT-019", "material_number": "M-100019", "description": "Transformer 3-phase 100kVA", "category": "Electrical", "unit_of_measure": "EA", "standard_price": 8500.00, "weight_kg": 280.0},
    {"id": "MAT-020", "material_number": "M-100020", "description": "Cooling Tower Fan Motor 3.7kW", "category": "HVAC", "unit_of_measure": "EA", "standard_price": 750.00, "weight_kg": 9.5},
]


async def seed_database():
    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        await session.execute(text("CREATE SCHEMA IF NOT EXISTS sap"))
        await session.commit()

        for v in VENDORS:
            await session.execute(text("""
                INSERT INTO sap.vendors (id, name, code, contact_name, email, phone, country, city, is_active, payment_terms, created_at, updated_at)
                VALUES (:id, :name, :code, :contact_name, :email, :phone, :country, :city, true, :payment_terms, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), v)

        for cc in COST_CENTERS:
            await session.execute(text("""
                INSERT INTO sap.cost_centers (id, code, name, department, budget, spent, is_active, created_at, updated_at)
                VALUES (:id, :code, :name, :department, :budget, :spent, true, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), cc)

        for m in MATERIALS:
            await session.execute(text("""
                INSERT INTO sap.materials (id, material_number, description, category, unit_of_measure, standard_price, weight_kg, is_active, created_at, updated_at)
                VALUES (:id, :material_number, :description, :category, :unit_of_measure, :standard_price, :weight_kg, true, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), m)

        for i, m in enumerate(MATERIALS):
            qty = random.randint(10, 500)
            inv_id = f"INV-{str(i + 1).zfill(3)}"
            await session.execute(text("""
                INSERT INTO sap.inventory (id, material_id, warehouse, quantity_on_hand, quantity_reserved, reorder_point, last_movement_date, updated_at)
                VALUES (:id, :material_id, :warehouse, :qty_on_hand, :qty_reserved, :reorder, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": inv_id,
                "material_id": m["id"],
                "warehouse": "WH-MAIN",
                "qty_on_hand": qty,
                "qty_reserved": random.randint(0, qty // 4),
                "reorder": random.randint(5, 50),
            })

        statuses = ["draft", "approved", "sent", "received", "cancelled"]
        for i in range(15):
            po_id = f"PO-{str(i + 1).zfill(3)}"
            vendor = random.choice(VENDORS)
            cc = random.choice(COST_CENTERS)
            amount = round(random.uniform(5000, 150000), 2)
            order_date = datetime.utcnow() - timedelta(days=random.randint(1, 90))
            delivery_date = order_date + timedelta(days=random.randint(14, 60))
            await session.execute(text("""
                INSERT INTO sap.purchase_orders (id, po_number, vendor_id, cost_center_id, status, total_amount, currency, order_date, expected_delivery, created_at, updated_at)
                VALUES (:id, :po_number, :vendor_id, :cc_id, :status, :amount, 'USD', :order_date, :delivery, NOW(), NOW())
                ON CONFLICT (id) DO NOTHING
            """), {
                "id": po_id,
                "po_number": f"PO-2026-{str(i + 1001)}",
                "vendor_id": vendor["id"],
                "cc_id": cc["id"],
                "status": statuses[i % len(statuses)],
                "amount": amount,
                "order_date": order_date,
                "delivery": delivery_date,
            })

        await session.commit()

    await engine.dispose()
    print("SAP seed data inserted successfully")


if __name__ == "__main__":
    asyncio.run(seed_database())
