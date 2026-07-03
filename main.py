from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field
from typing import Literal, Optional

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]

@app.post("/carriers", status_code=status.HTTP_201_CREATED)
def create_carrier(payload: CarrierCreate):
    if any(c["code"] == payload.code for c in carriers):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="carrier_code_exists")
    
    new_id = max(c["id"] for c in carriers) + 1 if carriers else 1
    new_carrier = {"id": new_id, **payload.model_dump()}
    carriers.append(new_carrier)
    
    return {"status_code": 201, "data": new_carrier}

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = None, 
    status: Optional[str] = None, 
    min_weight: Optional[int] = None
):
    result = carriers
    
    if keyword:
        keyword_lower = keyword.lower()
        result = [c for c in result if keyword_lower in c["code"].lower() or keyword_lower in c["name"].lower()]
    
    if status:
        result = [c for c in result if c["status"] == status]
    
    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]
        
    return {"status_code": 200, "data": result}

@app.get("/carriers/{carrier_id}")
def get_carrier_detail(carrier_id: int):
    carrier_detail = next((c for c in carriers if c["id"] == carrier_id), None)
    
    if carrier_detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")
        
    return {"status_code": 200, "data": carrier_detail}

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, payload: CarrierCreate):
    if any(c["code"] == payload.code and c["id"] != carrier_id for c in carriers):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="carrier_code_exists")
        
    for index, current_carrier in enumerate(carriers):
        if current_carrier["id"] == carrier_id:
            carriers[index].update(payload.model_dump())
            carriers[index]["id"] = carrier_id
            return {"status_code": 200, "data": carriers[index]}
            
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")

@app.delete("/carriers/{carrier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_carrier(carrier_id: int):
    for index, current_carrier in enumerate(carriers):
        if current_carrier["id"] == carrier_id:
            carriers.pop(index)
            return
            
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")

@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(payload: ShipmentCreate):
    carrier_detail = next((c for c in carriers if c["id"] == payload.carrier_id), None)
    
    if carrier_detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="carrier_not_found")
        
    if carrier_detail["status"] != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="carrier_not_active")
        
    if payload.total_weight > carrier_detail["max_weight_capacity"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="weight_exceeds_capacity")
        
    for s in shipments:
        if s["carrier_id"] == payload.carrier_id and s["dispatch_date"] == payload.dispatch_date and s["shift"] == payload.shift:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="carrier_schedule_conflict")
            
    new_id = max(s["id"] for s in shipments) + 1 if shipments else 1
    new_shipment = {"id": new_id, **payload.model_dump()}
    shipments.append(new_shipment)
    
    return {"status_code": 201, "data": new_shipment}

@app.get("/shipments")
def get_shipments():
    return {"status_code": 200, "data": shipments}