# services/match/app.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import os, math, logging
from sqlalchemy import create_engine, MetaData, Table, select
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('match-service')

DATABASE_URL = os.getenv('DATABASE_URL','postgresql://vitalink:vitalinkpass@postgres:5432/vitalink')
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
metadata = MetaData(bind=engine)
SessionLocal = sessionmaker(bind=engine)

# reflect donors table if exists
try:
    donors = Table('donors', metadata, autoload_with=engine)
except Exception:
    donors = None

app = FastAPI(title='VitaLink Match Service')


class MatchResult(BaseModel):
    donor_id: str
    score: float
    reasons: dict


def simple_distance_score(loc1, loc2):
    # loc format: {"lat":.., "lon":..}
    try:
        lat1, lon1 = float(loc1.get('lat')), float(loc1.get('lon'))
        lat2, lon2 = float(loc2.get('lat')), float(loc2.get('lon'))
    except Exception:
        return 0.0
    # very rough haversine
    R = 6371.0
    phi1 = math.radians(lat1); phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1); dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    km = R * c
    # score decays with distance; within 10km = 1.0, 100km = 0.2
    if km <= 10:
        return 1.0
    if km >= 500:
        return 0.0
    return max(0.0, 1 - (km / 500))


@app.get('/healthz')
def health():
    return {'status':'ok'}


@app.post('/v1/match/{request_id}', response_model=List[MatchResult])
def run_match(request_id: str, request_body: dict = None):
    """Run a simple matching algorithm:
    - load donors from donors table
    - compute score based on blood group match and (optional) location distance
    - return top 10 matches
    The request body is for demo only and may include location {'lat', 'lon'} and 'blood_group'
    """
    db = SessionLocal()
    try:
        # crude: select all donors
        if donors is None:
            logger.warning('Donors table not found, returning empty result')
            return []
        rows = db.execute(select([donors.c.id, donors.c.blood_group, donors.c.location])).fetchall()
        candidates = []
        target_bg = None
        target_loc = None
        if request_body:
            target_bg = request_body.get('blood_group')
            target_loc = request_body.get('location')
        for r in rows:
            did = str(r.id)
            donor_bg = r.blood_group
            donor_loc = r.location or {}
            score = 0.0
            reasons = {}
            # blood group match
            if target_bg and donor_bg and donor_bg.strip().upper() == target_bg.strip().upper():
                score += 0.6
                reasons['blood_match'] = True
            else:
                reasons['blood_match'] = False
            # distance score
            if target_loc and donor_loc:
                dist_score = simple_distance_score(target_loc, donor_loc)
                score += 0.4 * dist_score
                reasons['distance_score'] = dist_score
            else:
                reasons['distance_score'] = None
            candidates.append({'donor_id': did, 'score': round(score, 4), 'reasons': reasons})
        # sort by score desc
        candidates.sort(key=lambda x: x['score'], reverse=True)
        top = candidates[:10]
        return top
    finally:
        db.close()