import React from 'react';
import { LegalPage, Section } from '../components/common/LegalPage';

const Privacy = () => (
  <LegalPage title="Privacy policy" updated="17 December 2026">
    <Section title="Who we are">
      <p>
        AgriSight is a food-security monitoring platform for eastern DR Congo. It combines
        satellite vegetation data, conflict and displacement data, and territory boundaries for
        humanitarian analysts and partner organisations. Questions about this policy go
        to <a href="mailto:support@agrisight.org">support@agrisight.org</a>.
      </p>
    </Section>

    <Section title="What we collect about you">
      <ul>
        <li><strong>Your account:</strong> email address, name, password (stored only as a one-way hash), organisation, role, and phone number if you add one.</li>
        <li><strong>Report requests:</strong> the territory and period you ask about, and the email address you ask us to send a report to.</li>
        <li><strong>Report feedback:</strong> the ratings and comments you choose to send about a report.</li>
        <li><strong>Technical logs:</strong> for each request to our servers, the time, the page or API address, the response, your IP address and your browser type. We use these to keep the service running and secure.</li>
      </ul>
      <p>We do not use advertising or analytics trackers, and we do not sell or rent personal data.</p>
    </Section>

    <Section title="What is not about you">
      <p>
        Most of what AgriSight shows is not personal data: satellite imagery, vegetation indices,
        territory boundaries, and aggregated conflict and displacement figures from public sources
        such as Copernicus Sentinel-2, ACLED, UNHCR, OCHA and the Humanitarian Data Exchange.
        AgriSight does not collect data about individual farmers or households.
      </p>
    </Section>

    <Section title="Cookies and browser storage">
      <ul>
        <li><strong>sessionid</strong> keeps you logged in.</li>
        <li><strong>csrftoken</strong> protects forms against cross-site request forgery.</li>
        <li>Your light or dark theme choice is saved in your browser.</li>
      </ul>
      <p>These are needed for the site to work. There are no tracking or advertising cookies.</p>
    </Section>

    <Section title="Who processes data for us">
      <ul>
        <li><strong>Railway</strong> hosts the application and database in its europe-west4 region (the Netherlands).</li>
        <li><strong>OpenStreetMap</strong> serves the map background: your browser requests map tiles directly from its servers, which see your IP address.</li>
        <li>If your organisation turns on email or single sign-on, the email provider or sign-in provider (Google, Facebook or GitHub) also receives the data needed for that.</li>
      </ul>
    </Section>

    <Section title="How long we keep it">
      <p>
        We keep your account while it is active and delete it, with your report requests and
        feedback, within 30 days of a deletion request. Technical logs are kept by our host for a
        limited period and then removed automatically.
      </p>
    </Section>

    <Section title="Your choices and rights">
      <p>
        You can ask to see, correct, export or delete your personal data, or object to how we use
        it, by writing to <a href="mailto:support@agrisight.org">support@agrisight.org</a>. We
        answer within 30 days. Your organisation's administrator can also update or remove your
        account.
      </p>
    </Section>

    <Section title="Security">
      <p>
        Traffic is encrypted with HTTPS, passwords are hashed, access is limited by role and
        organisation, and administrator actions are recorded. No system is perfectly secure; if we
        learn of a breach affecting your data we will tell you without undue delay.
      </p>
    </Section>

    <Section title="Changes">
      <p>
        If we change this policy we will update the date above, and tell account holders by email
        or in the app when the change matters.
      </p>
    </Section>
  </LegalPage>
);

export default Privacy;
