import React, { useState, useEffect, createContext, useContext } from 'react';
import { createRoot } from 'react-dom/client';
import { HashRouter, Routes, Route, Link, useNavigate, useLocation, Navigate } from 'react-router-dom';
import { HeartPulse, Activity, UserRound, ClipboardList, Printer, Trash2, ChevronLeft, CheckCircle2, AlertCircle, ArrowRight, Info, Stethoscope } from 'lucide-react';
import './index.css';
import { Language, Sidebar, Portal, useT } from './Portal';

const AppContext = createContext();
const useApp = () => useContext(AppContext);

async function api(path, method = 'GET', data) {
  const r = await fetch('/api/' + path, {
    method,
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    ...(data === undefined ? {} : { body: JSON.stringify(data) }),
  });
  let j;
  try { j = await r.json(); } catch { throw Error('We could not reach the server. Please try again in a moment.'); }
  if (!r.ok) throw Error(typeof j.detail === 'string' ? j.detail : 'Something went wrong. Please check your answers.');
  return j;
}

export const DISEASE = { diabetic: 'Diabetes', hypertensive: 'High blood pressure' };
const diseaseOf = model => model.split('_')[0];
const title = s => `${DISEASE[diseaseOf(s)]} · ${s.endsWith('quick') ? 'Quick' : 'Detailed'}`;
export const formatDate = s => {
  const d = new Date(String(s).replace(' ', 'T') + 'Z');
  return isNaN(d) ? s : d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
};
const FEATURE = {
  age: 'Age', gender: 'Sex', height: 'Height', weight: 'Weight',
  family_diabetes: 'Family history of diabetes', family_hypertension: 'Family history of high blood pressure',
  cardiovascular_disease: 'Heart disease history', stroke: 'Stroke history', pulse_rate: 'Pulse rate',
  glucose: 'Blood glucose', systolic_bp: 'Blood pressure (upper number)', diastolic_bp: 'Blood pressure (lower number)',
};

function Notice() {
  const t = useT();
  return (
    <div className="warning flex gap-3">
      <Info className="shrink-0" size={20} />
      <span>{t(
        'ShasthyaDrishti is an early screening service, not a medical diagnosis. Please talk to a doctor about your results.',
        'স্বাস্থ্যদৃষ্টি একটি প্রাথমিক স্ক্রিনিং সেবা, রোগ নির্ণয় নয়। ফলাফল সম্পর্কে অবশ্যই একজন চিকিৎসকের পরামর্শ নিন।'
      )}</span>
    </div>
  );
}
const ErrorBox = ({ error }) => error ? <div role="alert" className="error">{error}</div> : null;

function useData(path) {
  const [data, setData] = useState(null), [error, setError] = useState('');
  const refresh = () => { setError(''); return api(path).then(setData).catch(e => setError(e.message)); };
  useEffect(() => { refresh(); }, [path]);
  return { data, error, refresh };
}

function App() {
  const [me, setMe] = useState(null), [ready, setReady] = useState(false), [last, setLast] = useState(null), [error, setError] = useState('');
  const [lang, setLang] = useState(() => localStorage.getItem('sd-lang') || 'en');
  const nav = useNavigate(), loc = useLocation();
  useEffect(() => { api('me').then(setMe).catch(e => setError(e.message)).finally(() => setReady(true)); }, []);
  useEffect(() => { window.scrollTo(0, 0); }, [loc.pathname]);
  useEffect(() => { localStorage.setItem('sd-lang', lang); document.documentElement.lang = lang; }, [lang]);
  async function logout() {
    try { await api('logout', 'POST'); setMe(null); setLast(null); nav('/'); } catch (e) { setError(e.message); }
  }
  const bn = lang === 'bn';
  return (
    <Language.Provider value={lang}>
      <AppContext.Provider value={{ me, setMe, ready, last, setLast }}>
        <div className="clinical-shell">
          <Sidebar me={me} logout={logout} />
          <div className="clinical-workspace">
            <header className="clinical-header no-print">
              <div>
                <h2>{me ? (bn ? `স্বাগতম, ${me.name}` : `Welcome, ${me.name}`) : (bn ? 'আমার স্বাস্থ্য ড্যাশবোর্ড' : 'My Health Dashboard')}</h2>
                <small>{bn ? 'ডায়াবেটিস ও উচ্চ রক্তচাপের প্রাথমিক স্ক্রিনিং' : 'Early screening for diabetes and high blood pressure'}</small>
              </div>
              <div className="flex items-center gap-3">
                <button className="secondary !py-1 !px-2" onClick={() => setLang(bn ? 'en' : 'bn')}>{bn ? 'English' : 'বাংলা'}</button>
                <Link className="font-semibold text-medical" to={me ? '/profile' : '/login'}>{me ? me.name : (bn ? 'সাইন ইন' : 'Sign in')}</Link>
              </div>
            </header>
            <main className="clinical-main">
              <ErrorBox error={error} />
              <Routes>
                <Route path="/" element={<PortalPage />} />
                <Route path="/quick" element={<Screen key="quick" mode="quick" />} />
                <Route path="/detailed" element={<Protected><Screen key="detailed" mode="detailed" /></Protected>} />
                <Route path="/login" element={<Auth key="login" />} />
                <Route path="/register" element={<Auth key="register" register />} />
                <Route path="/results" element={<Results />} />
                <Route path="/dashboard" element={<Protected><PortalPage /></Protected>} />
                <Route path="/history" element={<Protected><History /></Protected>} />
                <Route path="/profile" element={<Protected><Profile /></Protected>} />
                <Route path="/research" element={<Research />} />
                <Route path="/about" element={<About />} />
                <Route path="*" element={<Navigate to="/" />} />
              </Routes>
            </main>
          </div>
        </div>
      </AppContext.Provider>
    </Language.Provider>
  );
}

function PortalPage() {
  const { me, setLast } = useApp(), nav = useNavigate();
  const [records, setRecords] = useState([]), [err, setErr] = useState('');
  useEffect(() => { setRecords([]); if (me) api('history').then(setRecords).catch(e => setErr(e.message)); }, [me]);
  return <><ErrorBox error={err} /><Portal me={me} records={records} onView={r => { setLast(r); nav('/results'); }} notice={<Notice />} /></>;
}

function Protected({ children }) {
  const { me, ready } = useApp(); const loc = useLocation();
  if (!ready) return <p>Loading…</p>;
  return me ? children : <Navigate to="/login" state={{ next: loc.pathname }} replace />;
}

function Auth({ register = false }) {
  const { setMe } = useApp(), nav = useNavigate(), loc = useLocation();
  const [error, setError] = useState(''), [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      setMe(await api(register ? 'register' : 'login', 'POST', Object.fromEntries(new FormData(e.target))));
      nav(loc.state?.next || '/dashboard');
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  return (
    <div className="max-w-md mx-auto panel space-y-5">
      <HeartPulse className="text-medical" size={36} />
      <h2>{register ? 'Create your account' : 'Welcome back'}</h2>
      <p className="muted">{register
        ? 'A free account lets you take the detailed assessment and keep track of your results over time.'
        : 'Sign in to see your saved results and take the detailed assessment.'}</p>
      <form className="space-y-4" onSubmit={submit}>
        {register && <label>Full name<input name="name" required maxLength={80} autoComplete="name" /></label>}
        <label>Email<input name="email" type="email" required autoComplete="email" /></label>
        <label>Password<input name="password" type="password" required minLength={register ? 8 : 1} maxLength={128} autoComplete={register ? 'new-password' : 'current-password'} />
          {register && <span className="muted block mt-1">At least 8 characters.</span>}
        </label>
        <ErrorBox error={error} />
        <button disabled={busy} className="btn w-full">{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
      </form>
      <Link className="text-medical font-semibold" state={loc.state} to={register ? '/login' : '/register'}>
        {register ? 'Already have an account? Sign in' : 'New here? Create a free account'}
      </Link>
    </div>
  );
}

const FIELDS = {
  age: ['Age (years)', 21, 80, 1],
  height: ['Height (cm)', 120, 220, 1],
  weight: ['Weight (kg)', 25, 250, 0.1],
  pulse_rate: ['Pulse rate (beats per minute)', 30, 220, 1],
  glucose: ['Blood glucose (mmol/L)', 0.1, 60, 0.01],
  systolic_bp: ['Blood pressure – upper number (mmHg)', 1, 300, 1],
  diastolic_bp: ['Blood pressure – lower number (mmHg)', 1, 200, 1],
};
const HISTORY_FIELDS = {
  family_diabetes: 'Does anyone in your close family have diabetes?',
  family_hypertension: 'Does anyone in your close family have high blood pressure?',
  cardiovascular_disease: 'Have you ever been diagnosed with heart disease?',
  stroke: 'Have you ever had a stroke?',
};
function bmiCategory(bmi) {
  if (bmi < 18.5) return 'Underweight';
  if (bmi < 25) return 'Healthy weight';
  if (bmi < 30) return 'Overweight';
  return 'Obese';
}

function Screen({ mode }) {
  const { me, setLast } = useApp(), nav = useNavigate();
  const [step, setStep] = useState(0), [v, setV] = useState({});
  const [consent, setConsent] = useState(false), [confirmed, setConfirmed] = useState(false), [save, setSave] = useState(true);
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  const steps = mode === 'detailed'
    ? ['About you', 'Health history', 'Your measurements', 'Review']
    : ['About you', 'Health history', 'Review'];
  const update = (k, x) => setV(p => ({ ...p, [k]: x }));
  const bmi = Number(v.height) > 0 && Number(v.weight) > 0 ? Number(v.weight) / (Number(v.height) / 100) ** 2 : null;

  function num(k, hint) {
    const [label, min, max, st] = FIELDS[k];
    return (
      <label key={k}>{label}
        <input type="number" inputMode="decimal" required min={min} max={max} step={st} value={v[k] ?? ''}
          onChange={e => update(k, e.target.value)} onWheel={e => e.currentTarget.blur()} />
        {hint && <span className="muted block mt-1">{hint}</span>}
      </label>
    );
  }
  function select(k, label, options) {
    return (
      <label key={k}>{label}
        <select required value={v[k] ?? ''} onChange={e => update(k, e.target.value)}>
          <option value="">Choose…</option>
          {options.map(([a, b]) => <option key={a} value={a}>{b}</option>)}
        </select>
      </label>
    );
  }
  async function submit(e) {
    e.preventDefault(); setError('');
    if (step < steps.length - 1) { setStep(step + 1); return; }
    setBusy(true);
    try {
      const patient = Object.fromEntries(Object.entries(v).map(([k, x]) => [k, k === 'gender' ? x : k === 'height' ? Number(x) / 100 : Number(x)]));
      if (mode === 'detailed' && patient.systolic_bp <= patient.diastolic_bp) throw Error('The upper blood pressure number must be higher than the lower number.');
      setLast(await api('screen', 'POST', { mode, patient, consent, glucose_confirmed: confirmed, save: !!me && save }));
      nav('/results');
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  const display = (k, x) => k in HISTORY_FIELDS ? (x === '1' ? 'Yes' : 'No') : x;
  const reviewLabel = k => FIELDS[k]?.[0] || HISTORY_FIELDS[k] || 'Sex';

  return (
    <div className="max-w-3xl mx-auto space-y-5">
      <div className="eyebrow">{mode === 'quick' ? 'Quick assessment · about 2 minutes' : 'Detailed assessment · about 4 minutes'}</div>
      <h1>{mode === 'quick' ? 'Quick health check' : 'Detailed health check'}</h1>
      <div className="panel">
        <div className="flex justify-between text-sm font-semibold"><span>{steps[step]}</span><span>Step {step + 1} of {steps.length}</span></div>
        <div className="flex gap-2 my-4">{steps.map((s, i) => <div key={s} className={`h-2 flex-1 rounded-full ${i <= step ? 'bg-medical' : 'bg-slate-200'}`} />)}</div>
        <form onSubmit={submit} className="space-y-5">
          <h2>{steps[step]}</h2>
          {step === 0 && <>
            <div className="grid sm:grid-cols-2 gap-4">
              {num('age')}
              {select('gender', 'Sex', [['Female', 'Female'], ['Male', 'Male']])}
              {num('height')}
              {num('weight')}
            </div>
            {bmi && <div className="bg-mist p-4 rounded-xl">Your BMI is <b>{bmi.toFixed(1)}</b> · {bmiCategory(bmi)}</div>}
          </>}
          {step === 1 && <div className="grid sm:grid-cols-2 gap-4">{Object.entries(HISTORY_FIELDS).map(([k, l]) => select(k, l, [['0', 'No'], ['1', 'Yes']]))}</div>}
          {mode === 'detailed' && step === 2 && <>
            <p className="muted">Use your most recent readings from a clinic, pharmacy or home monitor.</p>
            <div className="grid sm:grid-cols-2 gap-4">
              {num('systolic_bp', 'e.g. 120 in “120/80”')}
              {num('diastolic_bp', 'e.g. 80 in “120/80”')}
              {num('pulse_rate')}
              {num('glucose', 'Blood sugar in mmol/L (not mg/dL).')}
            </div>
            <label className="flex gap-2"><input type="checkbox" required checked={confirmed} onChange={e => setConfirmed(e.target.checked)} /> I have entered my blood glucose in mmol/L.</label>
          </>}
          {step === steps.length - 1 && <>
            <dl className="grid sm:grid-cols-2 gap-3">
              {Object.entries(v).map(([k, x]) => <div className="bg-mist p-3 rounded-lg" key={k}><dt className="muted">{reviewLabel(k)}</dt><dd className="font-semibold">{display(k, x)}</dd></div>)}
            </dl>
            <label className="flex gap-2"><input type="checkbox" required checked={consent} onChange={e => setConsent(e.target.checked)} /> I understand this is a screening, not a medical diagnosis.</label>
            {me
              ? <label className="flex gap-2"><input type="checkbox" checked={save} onChange={e => setSave(e.target.checked)} /> Save this result to my account.</label>
              : <p className="muted"><Link className="text-medical font-semibold" to="/register">Create a free account</Link> to save your results.</p>}
          </>}
          <ErrorBox error={error} />
          <div className="flex justify-between">
            {step > 0
              ? <button type="button" className="secondary" onClick={() => setStep(step - 1)}><ChevronLeft size={18} /> Back</button>
              : <Link className="secondary" to="/">Cancel</Link>}
            <button className="btn" disabled={busy}>{busy ? 'Checking…' : step === steps.length - 1 ? 'See my results' : 'Continue'}<ArrowRight size={17} /></button>
          </div>
        </form>
      </div>
      <Notice />
    </div>
  );
}

function Results() {
  const { last, me } = useApp();
  const { data } = useData('research');
  if (!last) return (
    <div className="panel space-y-3"><h2>No results yet</h2><p className="muted">Take a quick health check to see your results here.</p><Link className="btn" to="/quick">Start a health check</Link></div>
  );
  const anyFlag = last.results.some(r => r.screening_flag);
  return (
    <div className="space-y-5">
      <div className="eyebrow">{last.mode === 'quick' ? 'Quick' : 'Detailed'} assessment{last.created ? ` · ${formatDate(last.created)}` : ''}</div>
      <h1>Your results</h1>
      <div className="grid md:grid-cols-2 gap-5">
        {last.results.map(r => {
          const disease = DISEASE[diseaseOf(r.model)];
          const factors = (data?.importance || []).filter(x => x.model === r.model && x.mean_abs_shap > 0).sort((a, b) => b.mean_abs_shap - a.mean_abs_shap).slice(0, 4);
          return (
            <section className="panel space-y-4" key={r.model}>
              <h2>{disease}</h2>
              <div className={`p-4 rounded-xl font-semibold flex gap-2 ${r.screening_flag ? 'bg-amber-50 text-amber-900' : 'bg-emerald-50 text-emerald-900'}`}>
                {r.screening_flag ? <AlertCircle /> : <CheckCircle2 />}
                {r.screening_flag ? 'Higher risk – check-up recommended' : 'No increased risk found'}
              </div>
              <p className="muted">{r.screening_flag
                ? `Your answers share patterns seen in people with ${disease.toLowerCase()}. Please see a doctor for a proper test – early care makes a big difference.`
                : `Your answers did not show the patterns we look for. This cannot rule out ${disease.toLowerCase()}, so keep up regular check-ups.`}</p>
              {factors.length > 0 && <>
                <h3>What matters most in this check</h3>
                {factors.map(f => (
                  <div key={f.feature}>
                    <div className="text-sm">{FEATURE[f.feature] || f.feature}</div>
                    <div className="h-2 rounded bg-slate-100 mt-1"><div className="h-2 rounded bg-medical" style={{ width: `${100 * f.mean_abs_shap / factors[0].mean_abs_shap}%` }} /></div>
                  </div>
                ))}
              </>}
            </section>
          );
        })}
      </div>
      <section className="panel space-y-2">
        <h2 className="flex items-center gap-2"><Stethoscope className="text-medical" /> Next steps</h2>
        {anyFlag
          ? <p>Book a check-up with a doctor or visit your nearest Upazila Health Complex or Community Clinic. Bring this report with you.</p>
          : <p>Stay active, eat a balanced diet, limit salt and sugar, and have your blood pressure and blood sugar checked at least once a year.</p>}
        {last.mode === 'quick' && <p className="muted">Know your blood pressure and blood sugar readings? {me ? <Link className="text-medical font-semibold" to="/detailed">Take the detailed check</Link> : <><Link className="text-medical font-semibold" to="/register">Create a free account</Link> to take the detailed check</>} for a more accurate result.</p>}
      </section>
      <Notice />
      <p className="muted">{last.saved ? 'Saved to your account.' : me ? 'This result was not saved.' : ''}</p>
      <div className="flex flex-wrap gap-3 no-print">
        <button className="btn" onClick={() => window.print()}><Printer size={18} /> Print or save as PDF</button>
        <Link className="secondary" to="/quick">New check</Link>
        <Link className="secondary" to={me ? '/dashboard' : '/'}>Back to dashboard</Link>
      </div>
    </div>
  );
}

function History() {
  const { me, setLast } = useApp(), nav = useNavigate();
  const { data, error, refresh } = useData('history');
  const [err, setErr] = useState('');
  async function remove(id) {
    if (!confirm('Delete this result?')) return;
    try { await api('history/' + id, 'DELETE'); refresh(); } catch (e) { setErr(e.message); }
  }
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap justify-between gap-3">
        <div><div className="eyebrow">My account</div><h1>My results</h1></div>
        <Link className="btn" to="/detailed">New health check</Link>
      </div>
      <div className="grid sm:grid-cols-3 gap-4">
        <div className="panel"><ClipboardList className="text-medical" /><p className="muted mt-3">Saved results</p><h1>{data?.length ?? '—'}</h1></div>
        <div className="panel"><Activity className="text-medical" /><p className="muted mt-3">Last check</p><h2>{data?.[0] ? formatDate(data[0].created) : 'None yet'}</h2></div>
        <div className="panel"><UserRound className="text-medical" /><h3 className="mt-3">{me.name}</h3><Link className="text-medical" to="/profile">Manage account →</Link></div>
      </div>
      <section className="panel space-y-4">
        <h2>History</h2>
        <ErrorBox error={error || err} />
        {!data && !error ? <p>Loading…</p> : data?.length === 0 ? <p className="muted">You have no saved results yet.</p> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr>{['Date', 'Type', 'Diabetes', 'High blood pressure', ''].map(x => <th key={x}>{x}</th>)}</tr></thead>
              <tbody>{data?.map(r => (
                <tr key={r.id}>
                  <td>{formatDate(r.created)}</td>
                  <td>{r.mode === 'quick' ? 'Quick' : 'Detailed'}</td>
                  {['diabetic', 'hypertensive'].map(d => { const x = r.results.find(y => diseaseOf(y.model) === d); return <td key={d}>{x ? (x.screening_flag ? 'Higher risk' : 'No increased risk') : '—'}</td>; })}
                  <td><div className="flex gap-2 justify-end">
                    <button className="secondary !p-2" onClick={() => { setLast(r); nav('/results'); }}>View</button>
                    <button className="secondary !p-2 text-red-700" aria-label="Delete result" onClick={() => remove(r.id)}><Trash2 size={17} /></button>
                  </div></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function Profile() {
  const { me, setMe, setLast } = useApp(), nav = useNavigate();
  const [name, setName] = useState(me.name), [error, setError] = useState(''), [msg, setMsg] = useState('');
  async function save(e) {
    e.preventDefault(); setError(''); setMsg('');
    try { setMe(await api('me', 'PATCH', { name })); setMsg('Your profile has been updated.'); } catch (e) { setError(e.message); }
  }
  async function remove() {
    if (!confirm('Permanently delete your account and all saved results?')) return;
    try { await api('me', 'DELETE'); setMe(null); setLast(null); nav('/'); } catch (e) { setError(e.message); }
  }
  return (
    <div className="max-w-xl mx-auto panel space-y-5">
      <h2>Profile & privacy</h2>
      <form onSubmit={save} className="space-y-4">
        <label>Full name<input required maxLength={80} value={name} onChange={e => setName(e.target.value)} /></label>
        <p className="muted">{me.email}</p>
        <button className="btn">Save changes</button>
      </form>
      <ErrorBox error={error} /><p role="status">{msg}</p>
      <hr />
      <h3>Delete account</h3>
      <p className="muted">This permanently removes your account and all saved results. It cannot be undone.</p>
      <button className="secondary text-red-700" onClick={remove}>Delete my account</button>
    </div>
  );
}

const pct = x => typeof x === 'number' ? Math.round(100 * x) + '%' : '—';
function Research() {
  const { data, error } = useData('research');
  const [tab, setTab] = useState('historical');
  return (
    <div className="space-y-6">
      <div className="eyebrow">Transparency</div>
      <h1>How accurate is it?</h1>
      <p className="muted max-w-3xl">Our models were trained and tested on health survey data from Bangladesh (the DiaBD dataset).
        <b> Recall</b> is the share of people who had the condition that the check correctly flagged. <b>Precision</b> is the share of flagged people who actually had it.
        The checks are tuned to catch as many cases as possible, so some people without the condition will also be flagged.</p>
      <ErrorBox error={error} />
      {data ? <>
        <div className="flex flex-wrap gap-2">
          {[['historical', 'Test results'], ['nested', 'Cross-validation'], ['fairness', 'Results by group'], ['importance', 'Key factors']].map(([k, l]) =>
            <button key={k} className={tab === k ? 'btn' : 'secondary'} onClick={() => setTab(k)}>{l}</button>)}
        </div>
        <div className="panel overflow-x-auto">
          {['historical', 'nested'].includes(tab) ? (
            <table className="w-full text-sm">
              <thead><tr>{['Check', 'Accuracy', 'Recall', 'Precision', 'F1'].map(x => <th key={x}>{x}</th>)}</tr></thead>
              <tbody>{data.metrics.map(r => <tr key={r.model}><td>{title(r.model)}</td>{['accuracy', 'recall', 'precision', 'f1'].map(k => <td key={k}>{pct(tab === 'historical' ? r[k] : data.nested_validation[r.model]?.[k]?.mean)}</td>)}</tr>)}</tbody>
            </table>
          ) : tab === 'fairness' ? (
            <table className="w-full text-sm">
              <thead><tr>{['Check', 'Group', 'People with the condition', 'Recall'].map(x => <th key={x}>{x}</th>)}</tr></thead>
              <tbody>{data.fairness.map((r, i) => <tr key={i}><td>{title(r.model)}</td><td className="capitalize">{r.label}</td><td>{r.positives}</td><td>{pct(r.recall)}</td></tr>)}</tbody>
            </table>
          ) : (
            <div className="grid md:grid-cols-2 gap-5">
              {data.metrics.map(r => (
                <div key={r.model} className="space-y-2">
                  <h3>{title(r.model)}</h3>
                  {data.importance.filter(x => x.model === r.model && x.mean_abs_shap > 0).sort((a, b) => b.mean_abs_shap - a.mean_abs_shap).map(f =>
                    <div key={f.feature} className="flex justify-between border-b py-1 text-sm"><span>{FEATURE[f.feature] || f.feature}</span><span>{f.mean_abs_shap.toFixed(3)}</span></div>)}
                </div>
              ))}
            </div>
          )}
        </div>
      </> : !error ? <p>Loading…</p> : null}
      <Notice />
    </div>
  );
}

function About() {
  return (
    <div className="max-w-3xl space-y-5">
      <h1>About ShasthyaDrishti</h1>
      <div className="panel space-y-4">
        <h2>What it does</h2>
        <p>ShasthyaDrishti helps you find out early whether you may be at higher risk of diabetes or high blood pressure. Both conditions are common in Bangladesh and often have no symptoms at first. Finding them early makes treatment easier.</p>
        <h2>How it works</h2>
        <p>The <b>quick check</b> uses your age, sex, height, weight and health history, with no account needed. The <b>detailed check</b> also uses your blood pressure, pulse and blood sugar readings for a more accurate result. Your answers are compared with patterns learned from health data collected in Bangladesh.</p>
        <h2>Screening is not diagnosis</h2>
        <p>A screening result tells you whether a check-up is a good idea. It cannot confirm or rule out a disease. Only a doctor, using proper tests, can diagnose diabetes or high blood pressure. Never start, stop or change any medicine based on this result.</p>
        <h2>Your privacy</h2>
        <p>If you use the quick check without an account, your answers are used only to calculate your result and are not stored. With an account, you can choose to save your results. We save only the result, not your measurements. You can delete any result, or your whole account, at any time.</p>
      </div>
      <div className="panel space-y-3" id="resources">
        <h2>Health resources</h2>
        <ul className="list-disc pl-5 space-y-1">
          <li><a className="text-medical underline" href="https://www.who.int/news-room/fact-sheets/detail/diabetes" target="_blank" rel="noreferrer">WHO – Diabetes fact sheet</a></li>
          <li><a className="text-medical underline" href="https://www.who.int/news-room/fact-sheets/detail/hypertension" target="_blank" rel="noreferrer">WHO – Hypertension fact sheet</a></li>
          <li>Government health helpline (Shasthya Batayon): <b>16263</b></li>
        </ul>
      </div>
      <Notice />
    </div>
  );
}

createRoot(document.getElementById('root')).render(<HashRouter><App /></HashRouter>);
