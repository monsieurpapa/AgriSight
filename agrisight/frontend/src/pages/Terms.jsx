import React from 'react';
import { Link } from 'react-router-dom';
import { LegalPage, Section } from '../components/common/LegalPage';

const Terms = () => (
  <LegalPage title="Terms of service" updated="17 December 2026">
    <Section title="About these terms">
      <p>
        These terms cover your use of AgriSight, a food-security monitoring platform for eastern
        DR Congo. By creating an account or using the site you agree to them. If you use AgriSight
        for an organisation, you confirm you may accept these terms on its behalf.
      </p>
    </Section>

    <Section title="Pilot and demo status">
      <p>
        AgriSight is in a pilot phase. Parts of it may change or be unavailable. The public demo
        shows <strong>simulated</strong> vegetation, conflict and alert data on real territory
        boundaries, and says so on every page. Do not use demo figures for real decisions.
      </p>
    </Section>

    <Section title="What the data can and cannot tell you">
      <p>
        AgriSight's indicators come from satellite imagery and third-party datasets. They can be
        affected by cloud cover, data delays, gaps in coverage and errors in the source data. They
        are evidence to support humanitarian analysis, not a substitute for it.
      </p>
      <p>
        Check important findings against field information and other sources before acting on
        them, especially decisions that affect people's safety, food or livelihoods.
      </p>
    </Section>

    <Section title="Data sources and attribution">
      <ul>
        <li>Contains modified Copernicus Sentinel data, processed through Sentinel Hub.</li>
        <li>Conflict event data from the Armed Conflict Location &amp; Event Data Project (ACLED), used under ACLED's terms of use.</li>
        <li>Administrative boundaries from OCHA (COD-AB), via the Humanitarian Data Exchange.</li>
        <li>Displacement figures from UNHCR, rainfall from CHIRPS, and map tiles from OpenStreetMap contributors.</li>
      </ul>
      <p>
        Each source keeps its own licence. If you reuse figures or exports outside AgriSight, you
        must follow the source's terms and keep its attribution.
      </p>
    </Section>

    <Section title="Your account">
      <ul>
        <li>Keep your password secret and tell us at once if you think someone else has used your account.</li>
        <li>Give accurate account details, and use only an email address that belongs to you.</li>
        <li>You are responsible for what happens under your account, including API keys you create.</li>
      </ul>
    </Section>

    <Section title="Acceptable use">
      <p>Do not use AgriSight to:</p>
      <ul>
        <li>target, track or harm people, communities or humanitarian workers;</li>
        <li>break the law or the terms of the data sources above;</li>
        <li>access accounts, data or systems you are not allowed to;</li>
        <li>overload, probe or disrupt the service, or scrape it beyond what your API access allows.</li>
      </ul>
      <p>We may suspend accounts that break these rules.</p>
    </Section>

    <Section title="Privacy">
      <p>
        How we handle personal data is described in the <Link to="/privacy">privacy policy</Link>.
      </p>
    </Section>

    <Section title="No warranty and limits of liability">
      <p>
        AgriSight is provided "as is" during the pilot, without warranties of accuracy,
        completeness or availability. To the extent the law allows, we are not liable for
        decisions made or losses arising from use of the platform or its data.
      </p>
    </Section>

    <Section title="Changes and ending use">
      <p>
        We may update these terms; the date above shows the latest version, and we will tell
        account holders about important changes. You can stop using AgriSight and ask us to
        delete your account at any time.
      </p>
    </Section>

    <Section title="Contact">
      <p>
        Questions about these terms go to <a href="mailto:support@agrisight.org">support@agrisight.org</a>.
      </p>
    </Section>
  </LegalPage>
);

export default Terms;
