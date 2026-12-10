import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Sun, Moon } from 'lucide-react';
import { Button } from '../components/ui/button';

// The territories loaded from the OCHA COD-AB admin-2 boundaries (see
// load_ocha_boundaries / seed_demo). Shown as-is: they are the real coverage.
const COVERAGE = [
  { province: 'Ituri', territories: ['Aru', 'Djugu', 'Irumu', 'Mahagi', 'Mambasa'] },
  {
    province: 'North Kivu',
    territories: ['Beni', 'Butembo', 'Goma', 'Lubero', 'Masisi', 'Nyiragongo', 'Oïcha', 'Rutshuru', 'Walikale'],
  },
  {
    province: 'South Kivu',
    territories: ['Bukavu', 'Fizi', 'Idjwi', 'Kabare', 'Kalehe', 'Mwenga', 'Shabunda', 'Uvira', 'Walungu'],
  },
];

const CAPABILITIES = [
  {
    title: 'Vegetation, every pass',
    body: 'NDVI, EVI, NDWI and SAVI from Sentinel-2 imagery, summarised for each territory and compared with its usual range for the season.',
  },
  {
    title: 'Conflict and displacement alongside',
    body: 'ACLED conflict events and UNHCR displacement figures appear in the same analytics and reports, so a failing harvest and the reason for it are read together.',
  },
  {
    title: 'Alerts when a territory slips',
    body: 'Crop stress is flagged when vegetation falls below what a territory normally shows, with the evidence attached.',
  },
  {
    title: 'Reports you can file',
    body: 'Generate an IPC-aligned risk summary for any territory as a PDF, with every data source and its limits stated on the page.',
  },
];

const AUDIENCES = [
  {
    title: 'Food security analysts',
    body: 'Evidence for monthly IPC early-warning reports, territory by territory.',
  },
  {
    title: 'Programme teams',
    body: 'Decide where distributions and field visits are needed before the harvest fails.',
  },
  {
    title: 'Coordination meetings',
    body: 'One shared picture of crop stress, conflict and displacement across partners.',
  },
];

const FAQ = [
  {
    q: 'Where does the data come from?',
    a: 'Territory boundaries from OCHA (COD-AB). Vegetation indices from Sentinel-2 imagery through Sentinel Hub. Conflict events from ACLED and displacement figures from UNHCR. The public demo runs simulated vegetation, conflict and alert data on the real territory boundaries, and says so on every page.',
  },
  {
    q: 'Which areas are covered?',
    a: 'The 23 territories and cities of Ituri, North Kivu and South Kivu. Other provinces can be added from the same OCHA boundary set.',
  },
  {
    q: 'Can a whole team or consortium use one workspace?',
    a: 'Yes. Organisations, roles and API keys let several teams work from the same data, each with the access it needs.',
  },
];

const NAV = [
  { id: 'capabilities', label: 'Capabilities' },
  { id: 'audiences', label: 'Who it is for' },
  { id: 'faq', label: 'Questions' },
];

const Landing = () => {
  const [active, setActive] = useState('');
  const [isDark, setIsDark] = useState(() => document.documentElement.classList.contains('dark'));

  // Highlight the nav item for the section in view.
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) setActive(entry.target.id);
        });
      },
      { rootMargin: '-40% 0px -50% 0px' }
    );
    NAV.forEach(({ id }) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    });
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDark);
    try {
      localStorage.setItem('agrisight-theme', isDark ? 'dark' : 'light');
    } catch {
      /* storage unavailable: the choice lasts for this visit only */
    }
  }, [isDark]);

  const handleNavClick = (e, id) => {
    e.preventDefault();
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      setActive(id);
      history.replaceState(null, '', `#${id}`);
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="sticky top-0 z-30 w-full border-b border-border bg-background/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/landing" className="font-display text-2xl font-light tracking-tight">
            AgriSight
          </Link>
          <nav className="hidden gap-6 text-sm md:flex" aria-label="Sections">
            {NAV.map(({ id, label }) => (
              <a
                key={id}
                href={`#${id}`}
                onClick={(e) => handleNavClick(e, id)}
                aria-current={active === id ? 'true' : undefined}
                className={`${active === id ? 'text-foreground' : 'text-muted-foreground'} hover:text-foreground`}
              >
                {label}
              </a>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setIsDark((prev) => !prev)}
              aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
            <Link to="/login">
              <Button variant="ghost">Log in</Button>
            </Link>
            <Link to="/register" className="hidden sm:block">
              <Button>Create account</Button>
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl gap-12 px-4 py-16 sm:px-6 lg:grid-cols-[3fr_2fr] lg:gap-16 lg:px-8 lg:py-24">
          <div>
            <h1 className="font-display text-4xl font-normal leading-[1.1] tracking-tight sm:text-6xl">
              Crop stress and conflict, territory by territory, across eastern DRC
            </h1>
            <p className="mt-6 max-w-xl text-lg text-muted-foreground">
              AgriSight puts satellite vegetation indices next to conflict events and displacement
              for every territory of Ituri, North Kivu and South Kivu, so analysts can see where
              harvests are failing early and back their IPC reports with evidence.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/register">
                <Button size="lg">Create account</Button>
              </Link>
              <Link to="/demo">
                <Button size="lg" variant="outline">
                  View the demo
                </Button>
              </Link>
            </div>
          </div>

          <div aria-labelledby="coverage-heading">
            <h2 id="coverage-heading" className="text-base text-muted-foreground">
              Monitoring 23 territories
            </h2>
            <div className="mt-4 grid grid-cols-3 gap-x-6 gap-y-2 border-t border-border pt-4 lg:grid-cols-1 lg:gap-y-6">
              {COVERAGE.map(({ province, territories }) => (
                <div key={province}>
                  <h3 className="font-display text-lg">{province}</h3>
                  <p className="mt-1 text-sm leading-6 text-muted-foreground">{territories.join(', ')}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="capabilities" className="border-t border-border">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
            <h2 className="font-display text-3xl">What it does</h2>
            <dl className="mt-10 grid gap-x-12 gap-y-10 md:grid-cols-2">
              {CAPABILITIES.map((c) => (
                <div key={c.title} className="max-w-prose">
                  <dt className="font-medium">{c.title}</dt>
                  <dd className="mt-2 text-muted-foreground">{c.body}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <section id="audiences" className="border-t border-border">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
            <h2 className="font-display text-3xl">Who it is for</h2>
            <div className="mt-10 grid gap-10 md:grid-cols-3">
              {AUDIENCES.map((a) => (
                <div key={a.title}>
                  <h3 className="font-medium font-sans">{a.title}</h3>
                  <p className="mt-2 text-muted-foreground">{a.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="faq" className="border-t border-border">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
            <h2 className="font-display text-3xl">Questions</h2>
            <dl className="mt-8 max-w-3xl space-y-8">
              {FAQ.map((f) => (
                <div key={f.q}>
                  <dt className="font-medium">{f.q}</dt>
                  <dd className="mt-2 text-muted-foreground">{f.a}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>
      </main>

      <footer className="border-t border-border py-10">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <p>
            <span className="font-display text-base text-foreground">AgriSight</span>{' '}
            <span>© {new Date().getFullYear()}</span>
          </p>
          <nav className="flex items-center gap-4" aria-label="Legal and support">
            <Link to="/privacy" className="hover:text-foreground">Privacy</Link>
            <Link to="/terms" className="hover:text-foreground">Terms</Link>
            <Link to="/support" className="hover:text-foreground">Support</Link>
          </nav>
        </div>
      </footer>
    </div>
  );
};

export default Landing;
