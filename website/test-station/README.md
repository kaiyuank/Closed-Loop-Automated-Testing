# Closed-Loop Automated Testing Website

This directory contains the Docusaurus website for the ESE 4970 capstone project **Automated and Closed-Loop Testing Platform for Analog ICs** (Sam Kang, Alson Yau, Simon He; advisor Prof. Shantanu Chakrabartty).

- **Public website:** https://kaiyuank.github.io/Closed-Loop-Automated-Testing/
- **Repository:** https://github.com/kaiyuank/Closed-Loop-Automated-Testing
- **Related project:** [RCN Test Station](https://aimlab-wustl.github.io/RCNteststation/), which shares the hardware, firmware, and Python drivers

## Requirements

- Node.js 20 or later
- npm

## Local development

From `website/test-station/`, install the dependencies:

```bash
npm ci
```

Start the local development server:

```bash
npm start
```

The website will normally open at `http://localhost:3000/Closed-Loop-Automated-Testing/`. Most documentation and style changes appear without restarting the server.

## Production build

```bash
npm run build
```

The generated static website is written to `build/`. The build process also checks for invalid internal links and documentation errors.

To preview the production build locally:

```bash
npm run serve
```

Do not commit `node_modules/`, `.docusaurus/`, or `build/`.

## Deployment

GitHub Actions builds and deploys the website when changes under `website/test-station/` are pushed to the `main` branch. The workflow is defined in `.github/workflows/`.

## Directory structure

| Path | Contents |
| --- | --- |
| `docs/` | Documentation pages |
| `docs/automation/` | Test pipeline, Python control, adaptive AC analysis, Measurement Launcher GUI |
| `src/pages/` | Custom homepage (follows the project poster) |
| `src/css/` | Global website styling |
| `static/img/` | Images, diagrams, plots, and other static assets |
| `static/img/capstone/` | Capstone figures: bench photo, GUI screenshots, MCP6241 plots, adaptive-sweep snapshot |
| `sidebars.js` | Documentation sidebar organization |
| `docusaurus.config.js` | Website metadata, navigation, and deployment configuration |
