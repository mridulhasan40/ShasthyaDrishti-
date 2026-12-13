import React from 'react';
import { Link, NavLink } from 'react-router-dom';
import { HeartPulse, Home, ClipboardList, Clock, BookOpen, BarChart3, UserRound, Droplets, ArrowRight, ShieldCheck, Stethoscope, LogOut, ListChecks, FileText } from 'lucide-react';

export const Language = React.createContext('en');
export function useT() {
  const l = React.useContext(Language);
  return (en, bn) => l === 'bn' ? bn : en;
}
const formatDate = s => {
  const d = new Date(String(s).replace(' ', 'T') + 'Z');
  return isNaN(d) ? s : d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
};

export function Sidebar({ me, logout }) {
  const t = useT();
  const links = [
    [me ? '/dashboard' : '/', Home, 'Dashboard', 'ড্যাশবোর্ড'],
    ['/quick', ClipboardList, 'Health Check', 'স্বাস্থ্য পরীক্ষা'],
    ['/history', Clock, 'My Results', 'আমার ফলাফল'],
    ['/about', BookOpen, 'About & Resources', 'তথ্য ও সহায়তা'],
    ['/research', BarChart3, 'How Accurate Is It?', 'কতটা নির্ভুল?'],
    [me ? '/profile' : '/login', UserRound, me ? 'My Account' : 'Sign In', me ? 'আমার অ্যাকাউন্ট' : 'সাইন ইন'],
  ];
  return (
    <aside className="clinical-sidebar no-print">
      <Link to="/" className="clinical-brand"><HeartPulse size={40} /><div>ShasthyaDrishti<small>{t('Preventive Healthcare', 'প্রতিরোধমূলক স্বাস্থ্যসেবা')}</small></div></Link>
      {links.map(([p, I, e, b]) => <NavLink end key={e} to={p}><I size={22} />{t(e, b)}</NavLink>)}
      {me && <button onClick={logout}><LogOut size={20} />{t('Sign out', 'সাইন আউট')}</button>}
      <div className="clinical-bottom">
        <img src="/monument.webp" alt="" />
        <p>🇧🇩 {t('A preventive health initiative for Bangladesh', 'বাংলাদেশের জন্য একটি প্রতিরোধমূলক স্বাস্থ্য উদ্যোগ')}</p>
      </div>
    </aside>
  );
}

export function Portal({ me, records, onView, notice }) {
  const t = useT(), latest = records?.[0];
  const flag = r => r ? (r.screening_flag ? t('Higher risk', 'ঝুঁকি বেশি') : t('No increased risk', 'বাড়তি ঝুঁকি নেই')) : '—';
  const cell = r => <span className={r?.screening_flag ? 'clinical-flag elevated' : 'clinical-flag'}>{flag(r)}</span>;
  const find = (r, k) => r?.results.find(x => x.model.startsWith(k));

  return (
    <div className="clinical-grid">
      <div className="clinical-left">
        <section className="clinical-hero">
          <div>
            <small>{t('PREVENTIVE HEALTHCARE', 'প্রতিরোধমূলক স্বাস্থ্যসেবা')}</small>
            <h1>{t('Your health, in focus.', 'আপনার স্বাস্থ্য, আমাদের লক্ষ্য।')}</h1>
            <p>{t('Check your risk of diabetes and high blood pressure in a few minutes. Free and private.', 'কয়েক মিনিটেই ডায়াবেটিস ও উচ্চ রক্তচাপের ঝুঁকি যাচাই করুন। বিনামূল্যে ও গোপনীয়।')}</p>
            <div className="flex flex-wrap gap-3">
              <Link className="hero-button" to="/quick">{t('Start Health Check', 'স্বাস্থ্য পরীক্ষা শুরু করুন')}</Link>
              <Link className="hero-outline" to="/about">{t('Learn More', 'আরও জানুন')}</Link>
            </div>
          </div>
          <img src="/doctor.webp" alt="" />
        </section>

        <h2>{t('Choose a Health Check', 'স্বাস্থ্য পরীক্ষা বেছে নিন')}</h2>
        <div className="clinical-services">
          {[
            ['quick', Droplets, 'Quick Check', 'দ্রুত পরীক্ষা', 'Age, weight and health history. About 2 minutes.', 'বয়স, ওজন ও স্বাস্থ্য ইতিহাস। প্রায় ২ মিনিট।', 'No account needed', 'অ্যাকাউন্ট লাগবে না'],
            ['detailed', ClipboardList, 'Detailed Check', 'বিস্তারিত পরীক্ষা', 'Adds blood pressure, pulse and blood sugar for a more accurate result.', 'রক্তচাপ, নাড়ি ও রক্তে শর্করা যোগ করে আরও নির্ভুল ফলাফল।', 'Free account', 'বিনামূল্যে অ্যাকাউন্ট'],
          ].map(([p, I, e, b, desc, bd, tag, bt]) => (
            <Link className="clinical-service" to={'/' + p} key={p}>
              <I size={34} />
              <div><h3>{t(e, b)}</h3><p>{t(desc, bd)}</p><small>{t(tag, bt)}</small></div>
              <ArrowRight size={20} />
            </Link>
          ))}
        </div>

        <h2>{t('How It Works', 'যেভাবে কাজ করে')}</h2>
        <div className="clinical-vitals">
          {[
            [ListChecks, '1. Answer a few questions', '১. কয়েকটি প্রশ্নের উত্তর দিন', 'About you and your health.', 'আপনার ও আপনার স্বাস্থ্য সম্পর্কে।'],
            [FileText, '2. Get your result', '২. ফলাফল দেখুন', 'Instantly, for both conditions.', 'সঙ্গে সঙ্গে, দুটি রোগের জন্যই।'],
            [Stethoscope, '3. Talk to a doctor', '৩. চিকিৎসকের পরামর্শ নিন', 'If a check-up is recommended.', 'যদি পরীক্ষার পরামর্শ দেওয়া হয়।'],
            [ShieldCheck, '4. Stay in control', '৪. নিয়ন্ত্রণ আপনার হাতে', 'Delete your data any time.', 'যেকোনো সময় তথ্য মুছুন।'],
          ].map(([I, e, b, de, db]) => (
            <div className="clinical-card" key={e}><I size={22} /><strong className="mt-2">{t(e, b)}</strong><small className="muted">{t(de, db)}</small></div>
          ))}
        </div>

        {me && <>
          <h2>{t('Recent Results', 'সাম্প্রতিক ফলাফল')}</h2>
          <div className="clinical-card overflow-auto">
            {records?.length ? (
              <table>
                <thead><tr>{[['Date', 'তারিখ'], ['Type', 'ধরন'], ['Diabetes', 'ডায়াবেটিস'], ['Blood pressure', 'উচ্চ রক্তচাপ'], ['', '']].map(([e, b]) => <th key={e}>{t(e, b)}</th>)}</tr></thead>
                <tbody>{records.slice(0, 5).map(r => (
                  <tr key={r.id}>
                    <td>{formatDate(r.created)}</td>
                    <td>{r.mode === 'quick' ? t('Quick', 'দ্রুত') : t('Detailed', 'বিস্তারিত')}</td>
                    <td>{cell(find(r, 'diabetic'))}</td>
                    <td>{cell(find(r, 'hypertensive'))}</td>
                    <td><button onClick={() => onView(r)}>{t('View report', 'রিপোর্ট দেখুন')}</button></td>
                  </tr>
                ))}</tbody>
              </table>
            ) : <p className="p-3">{t('No saved results yet. Take a health check to get started.', 'এখনো কোনো ফলাফল সংরক্ষিত নেই। শুরু করতে একটি স্বাস্থ্য পরীক্ষা দিন।')}</p>}
            <Link to="/history">{t('View all →', 'সব দেখুন →')}</Link>
          </div>
        </>}
      </div>

      <div className="clinical-right">
        <section className="clinical-card">
          <h2><Stethoscope />{t('Your Latest Result', 'আপনার সর্বশেষ ফলাফল')}</h2>
          {[['diabetic', Droplets, 'Diabetes', 'ডায়াবেটিস'], ['hypertensive', HeartPulse, 'High blood pressure', 'উচ্চ রক্তচাপ']].map(([k, I, e, b]) => (
            <div className="clinical-summary" key={k}><I /><strong>{t(e, b)}</strong>{cell(find(latest, k))}</div>
          ))}
          {me
            ? <small>{latest ? t(`Checked on ${formatDate(latest.created)}`, `পরীক্ষার তারিখ ${formatDate(latest.created)}`) : t('No saved results yet.', 'এখনো কোনো ফলাফল নেই।')}</small>
            : <small><Link to="/register">{t('Create a free account', 'বিনামূল্যে অ্যাকাউন্ট খুলুন')}</Link> {t('to save and track your results.', 'ফলাফল সংরক্ষণ ও অনুসরণ করতে।')}</small>}
        </section>

        <section className="clinical-card">
          <h2><ShieldCheck />{t('Why Screen Early?', 'কেন আগে স্ক্রিনিং?')}</h2>
          <p>{t('Diabetes and high blood pressure often have no symptoms at first. Early detection helps prevent heart disease, stroke and kidney problems.',
            'ডায়াবেটিস ও উচ্চ রক্তচাপের শুরুতে প্রায়ই কোনো লক্ষণ থাকে না। আগে শনাক্ত হলে হৃদরোগ, স্ট্রোক ও কিডনির সমস্যা প্রতিরোধ করা সহজ হয়।')}</p>
          <div className="clinical-info">{t('Screening is not a diagnosis. Only a doctor can confirm a condition.', 'স্ক্রিনিং রোগ নির্ণয় নয়। শুধুমাত্র একজন চিকিৎসক রোগ নিশ্চিত করতে পারেন।')}</div>
          <Link to="/research">{t('How accurate is it? →', 'কতটা নির্ভুল? →')}</Link>
        </section>

        <section className="clinical-card">
          <h2><BookOpen />{t('Health Resources', 'স্বাস্থ্যবিষয়ক তথ্য')}</h2>
          {[[Droplets, 'Understanding diabetes', 'ডায়াবেটিস সম্পর্কে জানুন'], [HeartPulse, 'High blood pressure', 'উচ্চ রক্তচাপ'], [ShieldCheck, 'Screening vs. diagnosis', 'স্ক্রিনিং ও রোগ নির্ণয়']].map(([I, e, b]) => (
            <Link key={e} className="clinical-resource" to="/about"><I />{t(e, b)}<ArrowRight size={15} /></Link>
          ))}
        </section>
      </div>
      <div className="col-span-full">{notice}</div>
    </div>
  );
}
