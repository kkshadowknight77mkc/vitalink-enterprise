import { useState } from 'react';
import { useRouter } from 'next/router';

export default function Home() {
  const [username, setUsername] = useState('operator1');
  const [password, setPassword] = useState('operatorpass');
  const router = useRouter();

  async function signup() {
    const res = await fetch('http://localhost:8001/signup', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username, password, role: 'operator'})
    });
    const data = await res.json();
    if (res.ok) {
      localStorage.setItem('token', data.access_token);
      router.push('/dashboard');
    } else {
      alert('Signup failed: ' + JSON.stringify(data));
    }
  }

  async function login() {
    const res = await fetch('http://localhost:8001/login', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username, password})
    });
    const data = await res.json();
    if (res.ok) {
      localStorage.setItem('token', data.access_token);
      router.push('/dashboard');
    } else {
      alert('Login failed: ' + JSON.stringify(data));
    }
  }

  return (
    <main style={{padding: '2rem', fontFamily: 'system-ui'}}>
      <h1>VitaLink Operator Dashboard — Login</h1>
      <div style={{marginTop: '1rem'}}>
        <input value={username} onChange={e=>setUsername(e.target.value)} placeholder="username" />
        <input value={password} onChange={e=>setPassword(e.target.value)} placeholder="password" type="password" />
      </div>
      <div style={{marginTop: '1rem'}}>
        <button onClick={signup}>Signup (create operator)</button>
        <button onClick={login} style={{marginLeft: '1rem'}}>Login</button>
      </div>
      <p style={{marginTop:'1rem'}}>After login you'll be taken to /dashboard where you can seed data and run match.</p>
    </main>
  )
}