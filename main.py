from fastapi import FastAPI, status, HTTPException, Request, Query, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Any, Optional
from datetime import datetime

desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]

app = FastAPI()

# ======================= PYDANTIC MODELS =======================
class DeskInformation(BaseModel):
    desk_number: str
    zone: str = Field(..., min_length=1)
    price_per_day: float = Field(..., gt=0.0)
    status: str = Field(..., pattern="^(AVAILABLE|UNAVAILABLE|MAINTENANCE)$")

class BookingInformation(BaseModel):
    desk_id: int
    customer_name: str = Field(..., min_length=1)
    booking_date: str
    payment_status: str = Field(..., pattern="^(PENDING|PAID|CANCELLED)$")

class APIResponse(BaseModel):
    status: str
    message: str
    data: Any | None
    error: str | None
    timestamp: str
    path: str

# ======================= API RESPONSE HELPER =======================
def create_response(status, message, path="", error=None, data=None):
    return {
        "status": status,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now().isoformat(),
        "path": path
    }

# ======================= EXCEPTION HANDLER =======================
@app.exception_handler(HTTPException)
def exception_handler(request: Request, exe: HTTPException):
    return JSONResponse(
        status_code=exe.status_code,
        content=create_response(
            status="fail",
            message=exe.detail,
            error=exe.detail,
            path=request.url.path
        )
    )

# ======================= DESKS ENDPOINTS (CRUD & FILTER) =======================
@app.get("/desks", status_code=status.HTTP_200_OK, tags=["Desks"], response_model=APIResponse)
def show_desks(
    request: Request,
    zone_keyword: Optional[str] = Query(None),
    max_price: Optional[float] = Query(None),
    status: Optional[str] = Query(None)
):
    filtered_desks = desks
    if zone_keyword:
        kw = zone_keyword.lower()
        filtered_desks = [d for d in filtered_desks if kw in d["zone"].lower()]
    if max_price is not None:
        filtered_desks = [d for d in filtered_desks if d["price_per_day"] <= max_price]
    if status:
        filtered_desks = [d for d in filtered_desks if d["status"] == status]

    return create_response(
        status="success",
        message="Lấy danh sách bàn làm việc thành công",
        data=filtered_desks,
        path=request.url.path
    )

@app.get("/desks/{desk_id}", status_code=status.HTTP_200_OK, tags=["Desks"], response_model=APIResponse)
def show_specific_desk(desk_id: int, request: Request):
    a_desk = next((desk for desk in desks if desk["id"] == desk_id), None)
    if a_desk:
        return create_response(
            status="success",
            message="Lấy thông tin chi tiết một bàn làm việc thành công",
            data=a_desk,
            path=request.url.path
        )
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")

@app.post("/desks", tags=["Desks"], status_code=status.HTTP_201_CREATED, response_model=APIResponse)
def add_desk(desk_request: DeskInformation, request: Request):
    if any(d["desk_number"] == desk_request.desk_number for d in desks):
        raise HTTPException(status_code=400, detail="Mã số bàn làm việc (desk_number) đã tồn tại")
    
    new_id = max([d["id"] for d in desks], default=0) + 1
    new_desk = {
        "id": new_id,
        "desk_number": desk_request.desk_number,
        "zone": desk_request.zone,
        "price_per_day": desk_request.price_per_day,
        "status": desk_request.status
    }
    desks.append(new_desk)
    
    return create_response(
        status="success",
        message="Thêm bàn làm việc mới thành công",
        data=new_desk,
        path=request.url.path
    )

@app.put("/desks/{desk_id}", tags=["Desks"], status_code=status.HTTP_200_OK, response_model=APIResponse)
def update_desk(desk_id: int, desk_request: DeskInformation, request: Request):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
    
    if any(d["desk_number"] == desk_request.desk_number and d["id"] != desk_id for d in desks):
        raise HTTPException(status_code=400, detail="Mã số bàn làm việc (desk_number) đã tồn tại trên một bàn khác")

    desk["desk_number"] = desk_request.desk_number
    desk["zone"] = desk_request.zone
    desk["price_per_day"] = desk_request.price_per_day
    desk["status"] = desk_request.status

    return create_response(
        status="success",
        message="Cập nhật thông tin bàn làm việc thành công",
        data=desk,
        path=request.url.path
    )

@app.delete("/desks/{desk_id}", tags=["Desks"], status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
    
    desks.remove(desk)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

# ======================= BOOKINGS ENDPOINTS =======================
@app.get("/bookings", status_code=status.HTTP_200_OK, tags=["Bookings"], response_model=APIResponse)
def show_bookings(request: Request):
    return create_response(
        status="success",
        message="Lấy danh sách lịch sử đặt chỗ thành công",
        data=bookings,
        path=request.url.path
    )

@app.post("/bookings", tags=["Bookings"], status_code=status.HTTP_201_CREATED, response_model=APIResponse)
def add_booking(booking_request: BookingInformation, request: Request):

    desk = next((d for d in desks if d["id"] == booking_request.desk_id), None)
    if not desk:
        raise HTTPException(status_code=400, detail="Bàn làm việc được chỉ định không tồn tại trong hệ thống")
    
    if desk["status"] != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Bàn làm việc hiện tại không sẵn sàng để đặt chỗ (MAINTENANCE/UNAVAILABLE)")
        
    is_overbooked = any(
        b["desk_id"] == booking_request.desk_id and b["booking_date"] == booking_request.booking_date
        for b in bookings
    )
    if is_overbooked:
        raise HTTPException(status_code=400, detail="Vị trí bàn làm việc này đã có người đặt trước trong ngày được chọn")

    new_id = max([b["id"] for b in bookings], default=0) + 1
    new_booking = {
        "id": new_id,
        "desk_id": booking_request.desk_id,
        "customer_name": booking_request.customer_name,
        "booking_date": booking_request.booking_date,
        "payment_status": booking_request.payment_status
    }
    bookings.append(new_booking)

    return create_response(
        status="success",
        message="Đăng ký đặt chỗ bàn làm việc thành công",
        data=new_booking,
        path=request.url.path
    )