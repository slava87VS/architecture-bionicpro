from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
import clickhouse_connect
import os
from jose import jwt
import traceback

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CLICKHOUSE_HOST = os.getenv("CLICKHOUSE_HOST", "clickhouse")
CLICKHOUSE_PORT = int(os.getenv("CLICKHOUSE_PORT", 8123))

@app.get("/reports")
async def get_report(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    token = authorization.split(" ")[1]
    
    try:
        payload = jwt.get_unverified_claims(token)
        user_id = payload.get("preferred_username")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="No username in token")
            
    except Exception as e:
        print(f"Token error: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        client = clickhouse_connect.get_client(
            host=CLICKHOUSE_HOST, 
            port=CLICKHOUSE_PORT, 
            username='admin', 
            password='admin',
            database='reports_db'
        )
        
        query = f"SELECT date, total_minutes, average_response_ms FROM prothetic_reports WHERE user_id = '{user_id}'"
        
        result = client.query(query)
        
        reports = []
        for row in result.result_rows:
            reports.append({
                "date": str(row[0]),
                "total_minutes": row[1],
                "average_response_ms": row[2]
            })
            
        return {"user_id": user_id, "reports": reports}
        
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")