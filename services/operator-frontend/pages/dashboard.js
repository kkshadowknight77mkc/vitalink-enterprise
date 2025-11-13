import { useState, useEffect } from 'react';

export default function Dashboard() {
  const [requests, setRequests] = useState([]);
  const [token, setToken] = useState(null);
  const [selectedReq, setSelectedReq] = useState(null);
  const [matches, setMatches] = useState([]);

  useEffect(()=>{
    const t = localStorage.getItem('token');
    setToken(t);
    fetchRequests(t);
  }, []);

  async function fetchRequests(t) {
    try {
      const res = await fetch('http://localhost:8003/v1/requests');
      if (res.ok) {
        const data = await res.json();
        setRequests([data]); // our request service returns single created object per create; for demo adapt
      }
    } catch (e) {
      console.error(e);
    }
  }

  async function runMatch(reqId) {
    try {
      const body = { blood_group: 'A+', location: {lat: 28.6, lon: 77.2} };
      const res = await fetch('http://localhost:8004/v1/match/' + reqId, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(body)
      });
      const data = await res.json();
      setMatches(data);
    } catch (e) {
      console.error(e);
    }
  }

  return (
    <main style={{padding:'2rem', fontFamily:'system-ui'}}>
      <h1>Operator Dashboard (demo)</h1>
      <div>
        <h2>Requests</h2>
        {requests.length===0 && <p>No requests (seed with scripts/seed.py)</p>}
        <ul>
          {requests.map((r, idx)=>(
            <li key={idx}>
              <b>Req:</b> {JSON.stringify(r)} <button onClick={()=>{ setSelectedReq(r); runMatch(r.get('id') || r.id || 'demo-request') }}>Run Match</button>
            </li>
          ))}
        </ul>
      </div>
      <div>
        <h2>Matches</h2>
        <pre>{JSON.stringify(matches, null, 2)}</pre>
      </div>
    </main>
  )
}