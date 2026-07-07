import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

class Asset(BaseModel):
    serial_number: str
    model: str
    stock_available: int
    status: str

class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int
    start_date: str
    duration_months: int

@app.post("/assets")
def create_asset(asset: Asset):

    for a in assets:
        if a["serial_number"] == asset.serial_number:
            raise HTTPException(status_code=400, detail="Serial number already exists")

    if len(asset.model.strip()) < 2 or len(asset.model.strip()) > 255:
        raise HTTPException(status_code=400, detail="Invalid model")

    if asset.stock_available < 0:
        raise HTTPException(status_code=400, detail="Invalid stock")

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    new_asset = {
        "id": len(assets) + 1,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status
    }

    assets.append(new_asset)

    return {
        "message": "Create asset successfully",
        "data": new_asset
    }

@app.get("/assets")
def get_assets(keyword: str = "", status: str = "", min_stock: int = 0):

    result = []

    for a in assets:

        if keyword != "":
            if keyword.lower() not in a["serial_number"].lower() and keyword.lower() not in a["model"].lower():
                continue

        if status != "":
            if a["status"] != status:
                continue

        if min_stock != 0:
            if a["stock_available"] < min_stock:
                continue

        result.append(a)

    return result

@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            return a

    raise HTTPException(status_code=404, detail="Asset not found")

@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: Asset):

    for a in assets:
        if a["serial_number"] == asset.serial_number and a["id"] != asset_id:
            raise HTTPException(status_code=400, detail="Serial number already exists")

    if len(asset.model.strip()) < 2 or len(asset.model.strip()) > 255:
        raise HTTPException(status_code=400, detail="Invalid model")

    if asset.stock_available < 0:
        raise HTTPException(status_code=400, detail="Invalid stock")

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    for a in assets:
        if a["id"] == asset_id:
            a["serial_number"] = asset.serial_number
            a["model"] = asset.model
            a["stock_available"] = asset.stock_available
            a["status"] = asset.status

            return {
                "message": "Update successfully",
                "data": a
            }

    raise HTTPException(status_code=404, detail="Asset not found")

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            assets.remove(a)
            return {"message": "Delete successfully"}

    raise HTTPException(status_code=404, detail="Asset not found")

@app.post("/allocations")
def create_allocation(allocation: Allocation):

    check = False

    for a in assets:

        if a["id"] == allocation.asset_id:

            check = True

            if a["status"] != "READY":
                raise HTTPException(status_code=400, detail="Asset is not ready")

            if allocation.allocated_quantity <= 0:
                raise HTTPException(status_code=400, detail="Invalid quantity")

            if allocation.allocated_quantity > a["stock_available"]:
                raise HTTPException(status_code=400, detail="Not enough stock")

            email = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

            if re.match(email, allocation.employee_email) is None:
                raise HTTPException(status_code=400, detail="Invalid email")

            if allocation.duration_months < 1 or allocation.duration_months > 12:
                raise HTTPException(status_code=400, detail="Invalid duration")

            new_allocation = {
                "id": len(allocations) + 1,
                "asset_id": allocation.asset_id,
                "employee_email": allocation.employee_email,
                "allocated_quantity": allocation.allocated_quantity,
                "start_date": allocation.start_date,
                "duration_months": allocation.duration_months
            }

            a["stock_available"] -= allocation.allocated_quantity

            allocations.append(new_allocation)

            return {
                "message": "Create allocation successfully",
                "data": new_allocation
            }

    if check == False:
        raise HTTPException(status_code=404, detail="Asset not found")

@app.get("/allocations")
def get_allocations():
    return allocations