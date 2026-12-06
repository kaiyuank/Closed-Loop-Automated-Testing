/*
 * Automated and Closed-Loop Testing Platform for Analog ICs — ESE 4970 Capstone, Fall 2026
 * Capstone team: Sam Kang, Alson Yau, Simon He
 * Faculty advisor: Professor Shantanu Chakrabartty
 *
 * Based on the RCN Test Station independently developed by Kaiyuan (Sam) Kang
 * at AIMLAB, Washington University in St. Louis:
 * https://github.com/aimlab-wustl/RCNteststation
 *
 * Reused material retains its original CC BY-NC 4.0 attribution and license.
 * See the repository's LICENSE file for applicable terms and disclaimers.
 *
 * Homepage content follows the project poster, section by section.
 */

import React from 'react';
import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './index.module.css';

const projectParts = [
  {
    number: '01',
    title: 'Programmable hardware',
    description:
      'A custom test-station PCB with STM32 firmware: precision DACs for bias, precision and high-speed ADCs for acquisition.',
    link: '/docs/subsystems/subsystems-overview',
    linkText: 'Test-station hardware',
  },
  {
    number: '02',
    title: 'Python automation',
    description:
      'One Python layer runs the board and bench instruments through reusable test routines, a shared instrument library, and GUIs.',
    link: '/docs/automation/python-control',
    linkText: 'Unified Python control',
  },
  {
    number: '03',
    title: 'Adaptive characterization',
    description:
      'A Gaussian-process model picks each next test frequency from earlier results, concentrating measurements near the −3 dB crossing.',
    link: '/docs/automation/adaptive-ac',
    linkText: 'Adaptive testing',
  },
];

const pipelineSteps = ['Configure', 'Set bias + stimulus', 'Acquire', 'Analyze', 'Save data + plots'];

const testLibrary = [
  ['MOSFET', 'Transfer and output curves, Vth, gm, body diode', 'Implemented'],
  ['Op-amp DC', 'Gain, offset, output swing, common-mode range, input bias current, DC PSRR', 'Implemented'],
  ['Op-amp transient', 'Slew rate, rise time, overshoot, settling', 'Implemented'],
  ['Op-amp AC', 'Adaptive Bode sweep: gain, phase, bandwidth', 'Implemented'],
  ['Noise, AC PSRR', 'Noise density, supply rejection vs. frequency', 'In progress'],
];

const keyNumbers = [
  { value: '40', label: 'DAC bias outputs', detail: '16-bit, 0–5 V' },
  { value: '8', label: 'differential ADC inputs', detail: '24-bit, two ADS131A04' },
  { value: '2', label: 'current paths', detail: 'switchable TIA gain' },
  { value: '3.2', label: 'MSPS transient capture', detail: 'STM32 internal ADC' },
];

const mcpResults = [
  ['DC gain', '1.00044 V/V'],
  ['Tracking error', '4.12 mV RMS'],
  ['Slew rate', '+0.60 / −0.69 V/µs'],
  ['Overshoot', '1.34% (large step)'],
];

const adaptiveSteps = [
  'Measure passband, set −3 dB target',
  'Short coarse sweep',
  'GP adds points near the crossing',
  'Verify crossing with a local sweep',
];

const resultMetrics = [
  { value: '38 vs 100', label: 'measurements (adaptive vs. dense)' },
  { value: '60.9%', label: 'less acquisition time' },
  { value: '0.127%', label: 'difference in −3 dB bandwidth' },
];

const adaptiveTable = [
  ['Physical measurements', '100', '38'],
  ['Acquisition time', '43.75 s', '17.11 s'],
  ['Passband gain', '20.889 dB', '20.892 dB'],
  ['−3 dB bandwidth', '74.925 kHz', '75.020 kHz'],
];

const guiWindows = [
  {
    title: 'External instruments',
    description:
      'Detects bench scopes, function generators, and multimeters over VISA and gives each one a tab, with a live scope view.',
    image: '/img/gui/instruments_scope.png',
    alt: 'External Instruments window with the oscilloscope tab and a live waveform',
    link: '/docs/gui/external-instruments',
    linkText: 'Instruments window',
  },
  {
    title: 'Amplifier Bode',
    description:
      'Runs the adaptive Bode sweep on the station itself (NI AO sine, NI AI output, DAC bias) and draws every point live.',
    image: '/img/gui/bode_window.png',
    alt: 'Amplifier Bode window after an adaptive sweep of an MCP6002',
    link: '/docs/gui/amplifier-bode',
    linkText: 'Amplifier Bode',
  },
  {
    title: 'Measurement Launcher',
    description:
      'Runs a registered test script with its parameters and output folder, so a full test runs without editing code.',
    image: '/img/capstone/gui_launcher.png',
    alt: 'Measurement Launcher window with script and output folder selection',
    link: '/docs/automation/measurement-launcher',
    linkText: 'Measurement Launcher',
  },
];

const instrumentTypes = ['Oscilloscope', 'Function generator', 'Multimeter', 'Power supply', 'SourceMeter'];

const nextSteps = [
  'Finish the noise and AC PSRR workflows.',
  'Integrate all tests into one closed-loop sequence, so earlier results set later test conditions.',
  'Add plotting and presets to the Measurement Launcher GUI.',
];

function Sub({children}) {
  return <sub>{children}</sub>;
}

function GuiCard({item}) {
  const src = useBaseUrl(item.image);
  return (
    <article className={styles.focusCard}>
      <div className={styles.cardShot}>
        <img src={src} alt={item.alt} loading="lazy" />
      </div>
      <h3>{item.title}</h3>
      <p>{item.description}</p>
      <Link to={item.link} className={styles.textLink}>
        {item.linkText} <span aria-hidden="true">→</span>
      </Link>
    </article>
  );
}

export default function Home() {
  const boardPhoto = useBaseUrl('/img/teststation_back.jpg');
  const benchPhoto = useBaseUrl('/img/capstone/conventional_bench.jpg');
  const pcbLayout = useBaseUrl('/img/pcblayout.png');
  const systemDiagram = useBaseUrl('/img/system-block-diagram.svg');
  const noisePlot = useBaseUrl('/img/adc/adc_noise_vs_speed.png');
  const stepPlot = useBaseUrl('/img/capstone/mcp6241_step_response.png');
  const gpSnapshot = useBaseUrl('/img/capstone/adaptive_gp_snapshot.png');
  const mainWindowShot = useBaseUrl('/img/gui/station_gui_main.png');

  return (
    <Layout
      title="Home"
      description="ESE 4970 Capstone: Automated and Closed-Loop Testing Platform for Analog ICs — programmable hardware, Python automation, and adaptive characterization."
    >
      <main className={styles.main}>
        {/* ── Hero ─────────────────────────────────────────────────────────── */}
        <section className={styles.hero}>
          <div className={styles.container}>
            <div className={styles.heroGrid}>
              <div className={styles.heroContent}>
                <p className={styles.eyebrow}>ESE 4970 CAPSTONE DESIGN · FALL 2026</p>
                <h1 className={styles.heroTitle}>
                  <span className={styles.heroTitleMain}>
                    Automated and Closed-Loop Testing
                  </span>
                  <span className={styles.heroTitleSub}>Platform for Analog ICs</span>
                </h1>
                <p className={styles.heroDescription}>
                  Testing an analog IC after tape-out usually takes a bench of standalone
                  instruments, rewired and reconfigured by hand for every device. This
                  project combines programmable hardware, Python automation, and adaptive
                  characterization in one reproducible workflow.
                </p>
                <p className={styles.teamNames}>Sam Kang · Alson Yau · Simon He</p>
                <p className={styles.advisorLine}>Advisor: Prof. Shantanu Chakrabartty</p>
                <div className={styles.heroActions}>
                  <Link className={styles.primaryButton} to="/docs/automation/adaptive-ac">
                    See the adaptive sweep <span aria-hidden="true">→</span>
                  </Link>
                  <Link className={styles.secondaryButton} to="/docs/intro">
                    Documentation
                  </Link>
                </div>
                <p className={styles.foundationNote}>
                  A natural extension of the{' '}
                  <a
                    href="https://aimlab-wustl.github.io/RCNteststation/"
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    RCN Test Station
                  </a>
                  , independently developed by Kaiyuan (Sam) Kang at AIMLAB. The hardware,
                  firmware, and Python drivers are shared between the two projects.
                </p>
              </div>

              <figure className={styles.heroFigure}>
                <div className={styles.heroImageFrame}>
                  <img
                    src={boardPhoto}
                    alt="Assembled V3 test-station motherboard used as the capstone measurement platform"
                    className={styles.heroImage}
                  />
                </div>
                <figcaption>Assembled V3 test-station motherboard</figcaption>
              </figure>
            </div>
          </div>
        </section>

        {/* ── Introduction ─────────────────────────────────────────────────── */}
        <section className={styles.section} id="introduction">
          <div className={styles.container}>
            <div className={styles.sectionHeading}>
              <p className={styles.kicker}>Introduction</p>
              <h2>From a bench of instruments to one workflow</h2>
              <p>
                Conventional characterization uses many instruments, each with its own
                software, and is slow and hard to reproduce. This project replaces much
                of that manual setup with one programmable board and one Python workflow,
                built from three parts.
              </p>
            </div>

            <div className={styles.approachStrip}>
              <figure>
                <img src={benchPhoto} alt="Conventional bench with many standalone instruments" loading="lazy" />
                <figcaption>Conventional bench</figcaption>
              </figure>
              <span className={styles.approachArrow} aria-hidden="true">→</span>
              <figure>
                <img src={boardPhoto} alt="Assembled test-station board" loading="lazy" />
                <figcaption>Assembled test-station board</figcaption>
              </figure>
              <figure>
                <img src={pcbLayout} alt="PCB layout of the V3 motherboard" loading="lazy" />
                <figcaption>PCB layout</figcaption>
              </figure>
            </div>

            <div className={styles.focusGrid}>
              {projectParts.map((item) => (
                <article className={styles.focusCard} key={item.number}>
                  <span className={styles.cardNumber}>{item.number}</span>
                  <h3>{item.title}</h3>
                  <p>{item.description}</p>
                  <Link to={item.link} className={styles.textLink}>
                    {item.linkText} <span aria-hidden="true">→</span>
                  </Link>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* ── Unified Python control ───────────────────────────────────────── */}
        <section className={styles.sectionMuted} id="python-control">
          <div className={styles.container}>
            <div className={styles.twoCol}>
              <div>
                <p className={styles.kicker}>Unified Python control</p>
                <h2 className={styles.colHeading}>One script drives the board and the bench</h2>
                <ul className={styles.bulletList}>
                  <li>
                    The board connects over USB (NI USB-6212 or STM32) and is fully scripted
                    in Python: bias, voltage and current readout, digital I/O, transient capture.
                  </li>
                  <li>
                    One board reduces the bench instruments a test needs, for example fewer
                    DMMs and bias sources, and makes setup faster.
                  </li>
                  <li>
                    For needs beyond the board, such as higher-frequency generation and
                    capture, a shared instrument library adds bench instruments to the
                    same script: one set of functions per type, for Tektronix, Keysight,
                    Rigol, Siglent, and Keithley.
                  </li>
                  <li>Connected instruments are detected automatically from their *IDN? reply.</li>
                </ul>
                <div className={styles.tagRow}>
                  {instrumentTypes.map((type) => (
                    <span className={styles.tag} key={type}>{type}</span>
                  ))}
                </div>
                <p className={styles.inlineLinks}>
                  <Link to="/docs/automation/python-control">How the control layer works →</Link>
                  <Link to="/docs/instruments/instruments-overview">External instruments →</Link>
                </p>
              </div>

              <div className={styles.flow} role="img" aria-label="Host PC runs Python test scripts that control the test-station PCB and external instruments, which both connect to the device under test">
                <div className={styles.flowBox}>
                  <strong>Host PC</strong>
                  <span>Python test scripts</span>
                </div>
                <span className={styles.flowArrow} aria-hidden="true">→</span>
                <div className={styles.flowStack}>
                  <div className={styles.flowBox}>
                    <strong>Test-station PCB</strong>
                    <span>USB · NI USB-6212 or STM32</span>
                  </div>
                  <div className={styles.flowBox}>
                    <strong>External instruments</strong>
                    <span>PyVISA · scope, AFG, DMM, PSU, SMU</span>
                  </div>
                </div>
                <span className={styles.flowArrow} aria-hidden="true">→</span>
                <div className={`${styles.flowBox} ${styles.flowDut}`}>
                  <strong>DUT</strong>
                  <span>analog IC under test</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── Automated test pipeline ──────────────────────────────────────── */}
        <section className={styles.section} id="pipeline">
          <div className={styles.container}>
            <div className={styles.sectionHeading}>
              <p className={styles.kicker}>Automated test pipeline</p>
              <h2>Every test follows the same structure</h2>
              <p>
                Each test is a reusable Python routine, so it can be re-run on a new device
                by changing parameters only.
              </p>
            </div>

            <ol className={styles.chevrons}>
              {pipelineSteps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>

            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Test</th>
                    <th>What it extracts</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {testLibrary.map(([test, extracts, status]) => (
                    <tr key={test}>
                      <th scope="row">{test}</th>
                      <td>{extracts}</td>
                      <td>
                        <span className={status === 'Implemented' ? styles.statusDone : styles.statusOpen}>
                          {status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className={styles.note}>
              <strong>Closed loop:</strong> each result guides the next step. Within an AC
              sweep, the points already measured choose the next frequency. Across tests, a
              DC sweep will set the AC bias and amplitude.
            </p>
            <Link to="/docs/automation/automation-overview" className={styles.textLink}>
              Pipeline and closed-loop testing <span aria-hidden="true">→</span>
            </Link>
          </div>
        </section>

        {/* ── Test station hardware ────────────────────────────────────────── */}
        <section className={styles.sectionMuted} id="hardware">
          <div className={styles.container}>
            <div className={styles.sectionHeading}>
              <p className={styles.kicker}>Test station hardware</p>
              <h2>Two control paths, one DUT interface</h2>
              <p>
                The V3 motherboard provides programmable bias, voltage and current
                measurement, digital I/O, fast transient capture, and a swappable DUT
                adapter. It is shared with the RCN Test Station.
              </p>
            </div>
            <div className={styles.keyNumbers}>
              {keyNumbers.map((item) => (
                <div className={styles.keyNumber} key={item.label}>
                  <strong>{item.value}</strong>
                  <span className={styles.keyLabel}>{item.label}</span>
                  <span className={styles.keyDetail}>{item.detail}</span>
                </div>
              ))}
            </div>
            <figure className={styles.diagramFigure}>
              <img
                src={systemDiagram}
                alt="System architecture: NI USB-6212 and STM32H743 control paths, DAC, ADC, TIA and DUT connections"
                loading="lazy"
              />
              <figcaption>
                System architecture: two control paths (NI USB-6212 and STM32H743) share one DUT interface.
                <Link to="/docs/subsystems/subsystems-overview">Explore subsystems →</Link>
              </figcaption>
            </figure>
          </div>
        </section>

        {/* ── Measured performance ─────────────────────────────────────────── */}
        <section className={styles.section} id="performance">
          <div className={styles.container}>
            <div className={styles.sectionHeading}>
              <p className={styles.kicker}>Measured performance</p>
              <h2>Board level and device level</h2>
            </div>

            <div className={styles.resultGrid}>
              <div className={styles.resultContent}>
                <h3 className={styles.subHeading}>Board level</h3>
                <ul className={styles.bulletList}>
                  <li>
                    <strong>DAC:</strong> 0.097 LSB maximum sampled interior best-fit residual,
                    with the ADR4525 reference and a 100 Ω / 1 µF output filter.
                  </li>
                  <li>
                    <strong>ADC:</strong> about 7.1 µV RMS noise at 7.8125 kS/s (ADS131A04).
                  </li>
                  <li>
                    <strong>Trade-off:</strong> the 24-bit ADS131A04 path is quietest at low
                    sample rates; the STM32 internal ADC has higher noise but reaches MSPS rates.
                  </li>
                </ul>
                <p className={styles.inlineLinks}>
                  <Link to="/docs/subsystems/dac/characterization">DAC characterization →</Link>
                  <Link to="/docs/subsystems/adc/characterization">ADC characterization →</Link>
                </p>
              </div>
              <figure className={styles.plotFigure}>
                <img src={noisePlot} alt="Measurement noise at 2.5 V versus sample rate for the acquisition paths" loading="lazy" />
                <figcaption>
                  Noise at a 2.5 V input vs. sample rate: ADS131A04, NI USB-6212, STM32
                  internal ADC, and a bench DAQ6510.
                </figcaption>
              </figure>
            </div>

            <div className={styles.deviceBlock}>
              <h3 className={styles.subHeading}>Device level: MCP6241 unity-gain follower</h3>
              <div className={styles.deviceGrid}>
                <figure className={styles.plotFigure}>
                  <img src={stepPlot} alt="MCP6241 follower large and small rising step responses" loading="lazy" />
                  <figcaption>Step response to 3.0 Vpp and 0.10 Vpp inputs centered at 2.5 V.</figcaption>
                </figure>
                <div>
                  <table className={styles.table}>
                    <thead>
                      <tr>
                        <th>Metric</th>
                        <th>Measured</th>
                      </tr>
                    </thead>
                    <tbody>
                      {mcpResults.map(([metric, value]) => (
                        <tr key={metric}>
                          <td>{metric}</td>
                          <td>{value}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className={styles.smallNote}>
                    Captured with Python-controlled bench instruments. DC values are after
                    correcting the oscilloscope channel mismatch. Slew rates repeated within
                    1% across runs; datasheet typical is 0.30 V/µs at 10 kΩ, 60 pF.
                  </p>
                  <Link to="/docs/measurements/opamp/mcp6241-follower" className={styles.textLink}>
                    MCP6241 test details <span aria-hidden="true">→</span>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── Adaptive testing ─────────────────────────────────────────────── */}
        <section className={styles.sectionMuted} id="adaptive-testing">
          <div className={styles.container}>
            <div className={styles.sectionHeading}>
              <p className={styles.kicker}>Adaptive testing</p>
              <h2>Measure where the information is</h2>
              <p>
                A fixed dense sweep spends most of its points where the response is flat.
                Here a Gaussian-process (GP) model of gain vs. log-frequency, built with Ax,
                concentrates new measurements around the −3 dB crossing.
              </p>
            </div>

            <ol className={styles.chevrons}>
              {adaptiveSteps.map((step, i) => (
                <li key={step}>
                  <span className={styles.stepNum}>{i + 1}</span> {step}
                </li>
              ))}
            </ol>

            <div className={styles.formula}>
              <p>
                <strong>Model:</strong> <i>g</i>(<i>u</i>) | <i>D</i><Sub>n</Sub> ~ N( μ<Sub>n</Sub>(<i>u</i>),
                σ<Sub>n</Sub><sup>2</sup>(<i>u</i>) ),&nbsp;&nbsp; <i>u</i> = log<Sub>10</Sub> <i>f</i>
              </p>
              <p>
                <strong>Next point:</strong> <i>u</i><Sub>n+1</Sub> = argmax<Sub>u</Sub> [ σ<Sub>n</Sub>(<i>u</i>) + λ·<i>c</i><Sub>n</Sub>(<i>u</i>) ],
                &nbsp; <i>u</i> near the −3 dB crossing
              </p>
              <p className={styles.formulaNote}>
                σ<Sub>n</Sub>: model uncertainty; <i>c</i><Sub>n</Sub>: local response change (both
                normalized). The −3 dB target sets where to search; uncertainty and response
                change pick the point within that region.
              </p>
            </div>

            <div className={styles.resultGrid}>
              <figure className={styles.plotFigure}>
                <img src={gpSnapshot} alt="Adaptive sweep in progress: measured points, GP mean and 95% interval, −3 dB target and next frequency" loading="lazy" />
                <figcaption>
                  Adaptive sweep in progress: measured points (orange) cluster at the −3 dB
                  target (dashed); GP mean and 95% interval in blue.
                </figcaption>
              </figure>
              <div className={styles.resultContent}>
                <div className={styles.metricGrid}>
                  {resultMetrics.map((metric) => (
                    <div className={styles.metric} key={metric.label}>
                      <strong>{metric.value}</strong>
                      <span>{metric.label}</span>
                    </div>
                  ))}
                </div>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th>LM741, gain 11 V/V, 100 Hz–1 MHz</th>
                      <th>Dense</th>
                      <th>Adaptive</th>
                    </tr>
                  </thead>
                  <tbody>
                    {adaptiveTable.map(([metric, dense, adaptive]) => (
                      <tr key={metric}>
                        <td>{metric}</td>
                        <td>{dense}</td>
                        <td>{adaptive}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <Link to="/docs/automation/adaptive-ac" className={styles.textLink}>
                  Method and full comparison <span aria-hidden="true">→</span>
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* ── GUIs ───────────────────────────────────────────────────────── */}
        <section className={styles.section} id="gui">
          <div className={styles.container}>
            <div className={styles.sectionHeading}>
              <p className={styles.kicker}>GUIs</p>
              <h2>Run the station from one window</h2>
              <p>
                The Station GUI connects to the board, sets any DAC or NI AO output as a
                stimulus (DC, sine, square, triangle, ramp, or steps), plots every ADC, TIA,
                and NI channel live, and reads and writes the digital I/O. Bench instruments
                and the adaptive Bode sweep open from the same window.
              </p>
            </div>
            <figure className={styles.plotFigure}>
              <img src={mainWindowShot} alt="Station GUI main window with stimulus blocks and a live plot of four ADC channels" loading="lazy" />
              <figcaption>
                Main window: DAC steps and an NI AO triangle as stimulus, four ADS131A04 channels plotted live.
              </figcaption>
            </figure>
            <div className={`${styles.focusGrid} ${styles.guiGrid}`}>
              {guiWindows.map((item) => (
                <GuiCard item={item} key={item.title} />
              ))}
            </div>
            <Link to="/docs/gui/gui-overview" className={styles.textLink}>
              Station GUI documentation <span aria-hidden="true">→</span>
            </Link>
          </div>
        </section>

        {/* ── Next steps + closing ─────────────────────────────────────────── */}
        <section className={styles.closing}>
          <div className={styles.container}>
            <div className={styles.closingInner}>
              <div>
                <h2>Next steps</h2>
                <ul className={styles.nextList}>
                  {nextSteps.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ul>
              </div>
              <div className={styles.closingActions}>
                <Link className={styles.primaryButton} to="/docs/intro">
                  View documentation
                </Link>
                <a
                  className={styles.secondaryButton}
                  href="https://github.com/kaiyuank/Closed-Loop-Automated-Testing"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  GitHub repository
                </a>
              </div>
            </div>
          </div>
        </section>

        {/* ── Acknowledgements ─────────────────────────────────────────────── */}
        <footer className={styles.credits}>
          <div className={styles.container}>
            <p>
              <strong>Capstone team:</strong> Sam Kang · Alson Yau · Simon He{' '}
              <span className={styles.creditDivider}>|</span>{' '}
              <strong>Advisor:</strong> Professor Shantanu Chakrabartty
            </p>
            <p>
              <strong>Acknowledgements:</strong> We thank our advisor, Prof. Shantanu
              Chakrabartty, and the AIM Lab. This project is a natural extension of the{' '}
              <a
                href="https://aimlab-wustl.github.io/RCNteststation/"
                target="_blank"
                rel="noopener noreferrer"
              >
                Automated Analog and Neuromorphic Integrated Circuits Test‑Station
              </a>{' '}
              by Kaiyuan (Sam) Kang at AIMLAB, Washington University in St. Louis, supported
              in part by NSF Research Coordination Network (NICE-RCN) grant 2332166.
            </p>
            <p>
              Reused source and documentation retain the original{' '}
              <a
                href="https://github.com/aimlab-wustl/RCNteststation/blob/main/LICENSE"
                target="_blank"
                rel="noopener noreferrer"
              >
                CC BY-NC 4.0 license
              </a>
              {' '}and attribution notices.
            </p>
          </div>
        </footer>
      </main>
    </Layout>
  );
}
