import sqlite3, time
import pytest
from fastapi.testclient import TestClient
import app as A

P = dict(age=45, gender='Female', height=1.6, weight=65, family_diabetes=0, family_hypertension=1, cardiovascular_disease=0, stroke=0)
D = dict(P, pulse_rate=75, glucose=7, systolic_bp=130, diastolic_bp=80)
PW = 'testpassword123'


@pytest.fixture(autouse=True)
def reset_rate_limit():
    A.FAILED.clear(); yield; A.FAILED.clear()


def client():
    return TestClient(A.app)


def quick(c, patient):
    return c.post('/api/screen', json=dict(mode='quick', patient=patient, consent=True))


def register(c, email):
    r = c.post('/api/register', json=dict(name='Demo', email=email, password=PW))
    assert r.status_code == 200, r.text
    return r


def test_health_and_metadata():
    c = client()
    h = c.get('/api/health').json()
    assert h['status'] == 'ok' and h['models_loaded'] == 4
    assert len(c.get('/api/models').json()['models']) == 4
    r = c.get('/api/research').json()
    assert {'metrics', 'importance', 'fairness', 'nested_validation'} <= set(r)


def test_full_user_flow():
    c = client()
    assert quick(c, P).status_code == 200
    assert c.post('/api/screen', json=dict(mode='detailed', patient=D, consent=True)).status_code == 401
    register(c, 'flow@example.com')
    r = c.post('/api/screen', json=dict(mode='detailed', patient=D, consent=True, glucose_confirmed=True, save=True))
    assert r.status_code == 200, r.text
    assert len(r.json()['results']) == 2
    assert len(c.get('/api/history').json()) == 1
    assert c.patch('/api/me', json={'name': 'Updated'}).status_code == 200
    assert c.delete(f"/api/history/{r.json()['id']}").status_code == 200
    assert c.post('/api/logout').status_code == 200
    assert c.get('/api/history').status_code == 401
    assert c.post('/api/login', json=dict(email='flow@example.com', password=PW)).status_code == 200
    assert c.delete('/api/me').status_code == 200
    assert c.get('/api/me').json() is None


def test_consent_and_glucose_confirmation_required():
    c = client()
    assert c.post('/api/screen', json=dict(mode='quick', patient=P)).status_code == 400
    register(c, 'consent@example.com')
    r = c.post('/api/screen', json=dict(mode='detailed', patient=D, consent=True))
    assert r.status_code == 400 and 'glucose' in r.json()['detail']


def test_invalid_inputs_give_readable_messages():
    c = client()
    r = quick(c, dict(P, gender='Other')); assert r.status_code == 400 and r.json()['detail'] == 'gender must be binary'
    r = quick(c, dict(P, age='forty')); assert r.status_code == 400 and r.json()['detail'] == 'age must be a number'
    r = quick(c, dict(P, weight=None)); assert r.status_code == 400 and r.json()['detail'] == 'weight must be a number'
    r = quick(c, dict(P, height=[1.6])); assert r.status_code == 400 and 'must be a number' in r.json()['detail']
    r = quick(c, dict(P, age=5)); assert r.status_code == 400 and 'must be between' in r.json()['detail']
    for bad in ['abc', [1, 2], 5, None]:
        r = c.post('/api/screen', json=dict(mode='quick', patient=bad, consent=True))
        assert r.status_code == 400
        assert 'object' not in r.json()['detail'] and 'float' not in r.json()['detail']


def test_valid_sex_values_accepted():
    c = client()
    for g in ('Female', 'Male', 1, 0):
        assert quick(c, dict(P, gender=g)).status_code == 200


def test_malformed_emails_rejected():
    c = client()
    for e in ['a@b', '@b.com', 'a b@c.com', 'abc', 'a@b.']:
        r = c.post('/api/register', json=dict(name='X', email=e, password=PW))
        assert r.status_code == 400


def test_duplicate_registration_rejected():
    c = client()
    register(c, 'dup@example.com')
    assert c.post('/api/register', json=dict(name='D', email='dup@example.com', password=PW)).status_code == 409


def test_login_rate_limit_and_reset():
    register(client(), 'limit@example.com')
    x = client()
    for _ in range(4):
        assert x.post('/api/login', json=dict(email='limit@example.com', password='wrongpassword1')).status_code == 401
    assert x.post('/api/login', json=dict(email='limit@example.com', password=PW)).status_code == 200  # success resets the count
    for _ in range(5):
        assert x.post('/api/login', json=dict(email='limit@example.com', password='wrongpassword1')).status_code == 401
    r = x.post('/api/login', json=dict(email='limit@example.com', password=PW))
    assert r.status_code == 429 and 'Too many failed sign-in attempts' in r.json()['detail']
    assert x.post('/api/login', json=dict(email='other@example.com', password='x')).status_code == 401  # other emails unaffected


def test_unknown_email_login_is_not_faster():
    register(client(), 'timing@example.com')
    def timed(email):
        s = time.perf_counter(); client().post('/api/login', json=dict(email=email, password='wrongpassword1')); return time.perf_counter() - s
    known = min(timed('timing@example.com') for _ in range(3))
    A.FAILED.clear()
    unknown = min(timed('nobody@example.com') for _ in range(3))
    assert unknown > 0.5 * known


def test_expired_sessions_cleaned_up():
    register(client(), 'expiry@example.com')
    con = sqlite3.connect(A.DB)
    uid = con.execute("SELECT id FROM users WHERE email='expiry@example.com'").fetchone()[0]
    con.execute('INSERT INTO sessions VALUES(?,?,?)', ('expired-test', uid, int(time.time()) - 10)); con.commit()
    assert client().post('/api/login', json=dict(email='expiry@example.com', password=PW)).status_code == 200
    assert con.execute('SELECT COUNT(*) FROM sessions WHERE expires<=?', (time.time(),)).fetchone()[0] == 0
    con.close()


def test_cross_site_post_blocked():
    r = client().post('/api/login', json={}, headers={'sec-fetch-site': 'cross-site'})
    assert r.status_code == 403


def test_password_minimum_length():
    c = client()
    assert c.post('/api/register', json=dict(name='X', email='short@example.com', password='1234567')).status_code == 400
    assert c.post('/api/register', json=dict(name='X', email='short@example.com', password='12345678')).status_code == 200
