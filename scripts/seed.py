# scripts/seed.py
import os, requests, time, json

AUTH_URL = os.getenv('AUTH_SERVICE_URL', 'http://localhost:8001')
DONOR_URL = os.getenv('DONOR_URL','http://localhost:8002')
REQUEST_URL = os.getenv('REQUEST_URL','http://localhost:8003')

def create_operator(username='operator1', password='operatorpass'):
    url = AUTH_URL + '/signup'
    data = {'username': username, 'password': password, 'role': 'operator'}
    try:
        r = requests.post(url, json=data, timeout=5)
        print('auth signup ->', r.status_code, r.text)
        token = None
        if r.status_code == 200:
            token = r.json().get('access_token')
        return token
    except Exception as e:
        print('Failed to call auth service:', e)
        return None

def create_demo_donor(token, name='Demo Donor'):
    headers = {'Authorization': f'Bearer {token}'}
    files = {'file': ('dummy.txt', b'dummy', 'text/plain')}
    data = {'name': name, 'email': 'demo@example.com', 'phone': '9999999999', 'blood_group': 'A+'}
    try:
        r = requests.post(DONOR_URL + '/v1/donors', headers=headers, data=data, files=files, timeout=5)
        print('donor create ->', r.status_code, r.text)
    except Exception as e:
        print('Failed to call donor service:', e)

def create_demo_request(token):
    headers = {'Authorization': f'Bearer {token}'}
    payload = {'patient_info': {'name': 'Patient X'}, 'organ_type': 'kidney', 'blood_group': 'A+', 'urgency': 5}
    try:
        r = requests.post(REQUEST_URL + '/v1/requests', headers=headers, json=payload, timeout=5)
        print('request create ->', r.status_code, r.text)
    except Exception as e:
        print('Failed to call request service:', e)

if __name__ == '__main__':
    token = create_operator()
    if token:
        time.sleep(2)
        create_demo_donor(token)
        create_demo_request(token)
        print('Seed finished.')
    else:
        print('Could not obtain token from auth service.')